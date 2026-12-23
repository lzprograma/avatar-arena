#!/usr/bin/env python3
"""Ponte local entre TikTok LIVE e Avatar Arena.

A biblioteca TikTokLive recebe os eventos da transmissão. Esta ponte converte
os eventos para o formato JSON esperado por arena-bridge.mjs e os publica por
WebSocket apenas em 127.0.0.1.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import sys
from typing import Any
from urllib.parse import urlparse

HOST = "127.0.0.1"
PORT = 8765
TORCIDA = "Torcida da live"


def normalize_username(raw: str) -> str:
    """Aceita @usuario, usuario ou a URL pública de perfil/live."""
    value = str(raw or "").strip()
    if not value:
        return ""
    if "://" in value:
        parsed = urlparse(value)
        if parsed.netloc.lower() not in {"tiktok.com", "www.tiktok.com", "m.tiktok.com"}:
            return ""
        match = re.match(r"^/@([A-Za-z0-9._]{1,24})(?:/live)?/?$", parsed.path, re.I)
        value = match.group(1) if match else ""
    else:
        value = value.removeprefix("@").strip()
    return value if re.fullmatch(r"[A-Za-z0-9._]{1,24}", value) else ""


def user_name(user: Any) -> str:
    """Nome de exibição do evento; evita criar jogadores sem identidade."""
    if user is None:
        return ""
    for attr in ("nickname", "display_id", "unique_id", "id"):
        value = getattr(user, attr, None)
        if value is not None and str(value).strip():
            name = str(value).strip()
            return name[:24]
    return ""


def avatar_url(user: Any) -> str:
    """Obtém a primeira URL de avatar disponível no objeto do TikTokLive."""
    if user is None:
        return ""
    for field in ("avatar_thumb", "avatar_medium", "avatar_large"):
        model = getattr(user, field, None)
        urls = getattr(model, "url_list", None) if model is not None else None
        if urls:
            candidate = str(urls[0]).strip()
            if candidate.startswith(("https://", "http://")):
                return candidate
    return ""


def like_event_payload(event: Any) -> dict[str, Any]:
    """Converte uma curtida; usa a Torcida quando o TikTok não identifica o autor."""
    user = getattr(event, "user", None)
    name = user_name(user) or TORCIDA
    count = getattr(event, "count", 1)
    try:
        count = max(1, min(100, int(count)))
    except (TypeError, ValueError):
        count = 1
    return {
        "type": "like",
        "name": name,
        "avatar": avatar_url(user),
        "count": count,
    }


def gift_payload(event: Any) -> dict[str, Any] | None:
    """Converte presentes e ignora etapas intermediárias de sequência."""
    if bool(getattr(event, "streaking", False)):
        return None
    user = getattr(event, "user", None)
    name = user_name(user)
    if not name:
        return None
    gift = getattr(event, "gift", None)
    raw = str(getattr(gift, "name", None) or "Presente")
    amount = getattr(event, "repeat_count", 1)
    try:
        amount = max(1, min(100, int(amount)))
    except (TypeError, ValueError):
        amount = 1
    return {
        "type": "gift",
        "name": name,
        "avatar": avatar_url(user),
        "raw": raw[:48],
        "gift": raw[:48],
        "count": amount,
    }


def event_payload(event_type: str, user: Any, **extra: Any) -> dict[str, Any] | None:
    name = user_name(user)
    if not name:
        return None
    return {
        "type": event_type,
        "name": name,
        "avatar": avatar_url(user),
        **extra,
    }


async def run_bridge(username: str) -> None:
    try:
        from websockets.asyncio.server import serve
    except ImportError:
        from websockets import serve

    from TikTokLive import TikTokLiveClient
    from TikTokLive.events import (
        CommentEvent,
        ConnectEvent,
        DisconnectEvent,
        FollowEvent,
        GiftEvent,
        JoinEvent,
        LikeEvent,
        LiveEndEvent,
    )

    signing_key = (
        os.environ.get("TIKTOK_SIGN_API_KEY", "").strip()
        or os.environ.get("SIGN_API_KEY", "").strip()
    )
    if signing_key:
        try:
            from TikTokLive.client.web.web_settings import WebDefaults
            WebDefaults.tiktok_sign_api_key = signing_key
        except Exception:
            logging.warning("Não foi possível aplicar TIKTOK_SIGN_API_KEY.")

    sockets: set[Any] = set()
    state: dict[str, Any] = {"state": "connecting", "username": username}
    last_people: dict[str, dict[str, str]] = {}

    async def broadcast(payload: dict[str, Any]) -> None:
        message = json.dumps(payload, ensure_ascii=False)
        stale = []
        for socket in tuple(sockets):
            try:
                await socket.send(message)
            except Exception:
                stale.append(socket)
        for socket in stale:
            sockets.discard(socket)

    async def websocket_handler(socket: Any) -> None:
        sockets.add(socket)
        try:
            await socket.send(json.dumps({
                "type": "hello",
                "status": state["state"],
                "room": username,
                "people": list(last_people.values())[-60:],
            }, ensure_ascii=False))
            await socket.wait_closed()
        finally:
            sockets.discard(socket)

    def remember(user: Any) -> None:
        name = user_name(user)
        if name:
            last_people[name] = {"name": name, "avatar": avatar_url(user)}
            if len(last_people) > 120:
                last_people.pop(next(iter(last_people)))

    async def announce_status(new_state: str, error: str = "") -> None:
        state["state"] = new_state
        payload = {"type": "status", "state": new_state, "username": username}
        if error:
            payload["error"] = error[:240]
        await broadcast(payload)

    async def connect_stream() -> None:
        # Cada tentativa recebe um cliente novo, mas a sessão HTTP é fechada
        # com client.web.close(); client.close() usa limpeza síncrona do loop.
        client = TikTokLiveClient(unique_id="@" + username)
        live_ended = asyncio.Event()
        stream_task = None
        live_end_waiter = None

        async def on_connect(event: ConnectEvent) -> None:
            state["room_id"] = str(getattr(event, "room_id", "") or "")
            logging.info("Conectado à LIVE @%s (sala %s)", username, state["room_id"])
            await announce_status("live")

        async def on_disconnect(_: DisconnectEvent) -> None:
            logging.info("Conexão com @%s encerrada.", username)
            await announce_status("offline")

        async def on_live_end(_: LiveEndEvent) -> None:
            logging.info("A LIVE de @%s terminou.", username)
            await announce_status("offline")
            live_ended.set()

        async def on_like(event: LikeEvent) -> None:
            payload = like_event_payload(event)
            if payload["name"] != TORCIDA:
                remember(getattr(event, "user", None))
            await broadcast(payload)

        async def on_comment(event: CommentEvent) -> None:
            user = getattr(event, "user", None)
            comment = str(getattr(event, "comment", "") or getattr(event, "content", "")).strip()
            payload = event_payload("comment", user, text=comment[:120])
            if payload and comment:
                remember(user)
                await broadcast(payload)

        async def on_gift(event: GiftEvent) -> None:
            payload = gift_payload(event)
            if payload:
                remember(getattr(event, "user", None))
                await broadcast(payload)

        async def on_join(event: JoinEvent) -> None:
            user = getattr(event, "user", None)
            payload = event_payload("join", user)
            if payload:
                remember(user)
                await broadcast(payload)

        async def on_follow(event: FollowEvent) -> None:
            user = getattr(event, "user", None)
            payload = event_payload("follow", user)
            if payload:
                remember(user)
                await broadcast(payload)

        client.add_listener(ConnectEvent, on_connect)
        client.add_listener(DisconnectEvent, on_disconnect)
        client.add_listener(LiveEndEvent, on_live_end)
        client.add_listener(LikeEvent, on_like)
        client.add_listener(CommentEvent, on_comment)
        client.add_listener(GiftEvent, on_gift)
        client.add_listener(JoinEvent, on_join)
        client.add_listener(FollowEvent, on_follow)

        try:
            await announce_status("connecting")
            logging.info("Conectando ao TikTok LIVE de @%s...", username)

            # start() entrega a tarefa do WebSocket sem usar o caminho de
            # cancelamento síncrono de connect(). shield permite que o bloco
            # finally encerre a conexão com disconnect() de forma assíncrona.
            stream_task = await client.start(
                process_connect_events=False,
                fetch_gift_info=True,
                fetch_live_check=True,
            )
            live_end_waiter = asyncio.create_task(live_ended.wait())
            done, _ = await asyncio.wait(
                {stream_task, live_end_waiter},
                return_when=asyncio.FIRST_COMPLETED,
            )

            if live_end_waiter in done and not stream_task.done():
                logging.info("Encerrando a conexão após o fim da LIVE.")
                await client.disconnect()

            await asyncio.shield(stream_task)
        finally:
            if live_end_waiter is not None:
                live_end_waiter.cancel()
                try:
                    await live_end_waiter
                except asyncio.CancelledError:
                    pass

            # disconnect() e web.close() são assíncronos e não tentam executar
            # run_until_complete dentro do event loop já ativo.
            try:
                await client.disconnect()
            except Exception:
                logging.debug("A conexão já estava encerrada.", exc_info=True)
            try:
                await client.web.close()
            except Exception:
                logging.debug("A sessão HTTP já estava encerrada.", exc_info=True)

    async with serve(
        websocket_handler,
        HOST,
        PORT,
        ping_interval=20,
        ping_timeout=20,
        max_size=2**20,
    ):
        logging.info("WebSocket local ativo em ws://%s:%s", HOST, PORT)
        while True:
            try:
                await connect_stream()
                await announce_status("offline", "A transmissão foi encerrada.")
                logging.info("Nova tentativa de conexão em 10 segundos.")
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logging.exception("Falha na conexão com @%s", username)
                await announce_status("error", str(exc))
                await asyncio.sleep(10)


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponte do TikTok LIVE para o Avatar Arena")
    parser.add_argument("username", help="Usuário do TikTok, com ou sem @")
    args = parser.parse_args()
    username = normalize_username(args.username)
    if not username:
        parser.error("Informe um usuário válido, como @seucanal.")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    try:
        asyncio.run(run_bridge(username))
    except KeyboardInterrupt:
        logging.info("Ponte encerrada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
