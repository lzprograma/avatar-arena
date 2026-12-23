"""Inicializador local do Avatar Arena e da ponte do TikTok LIVE."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_PORTS = (8090, 8091, 8190, 8290, 8380)
BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 8765
BRIDGE_SCRIPT = ROOT / "bridge" / "tiktok_bridge.py"
BRIDGE_LOG = ROOT / "bridge" / "tiktok-bridge.log"

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
}

ORIENTATIONS = {
    "landscape": (1280, 820),
    "landscape-1080p": (1920, 1080),
    "portrait": (760, 1280),
    "portrait-1080p": (1080, 1920),
}

ACTIVE_PORT = 0
BRIDGE_PROC = None
BRIDGE_USERNAME = ""
_LOCAL_OPENER = None


def listening(port: int, host: str = "127.0.0.1", timeout: float = 0.25) -> bool:
    with socket.socket() as sock:
        sock.settimeout(timeout)
        return sock.connect_ex((host, port)) == 0


def normalize_tiktok_username(raw: str) -> str:
    """Normaliza @usuario, usuario ou URL pública do perfil/LIVE."""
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


def local_get(url: str, timeout_s: float = 1.5):
    """Faz requisições locais sem passar por proxy do sistema."""
    global _LOCAL_OPENER
    if _LOCAL_OPENER is None:
        import urllib.request
        _LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return _LOCAL_OPENER.open(url, timeout=timeout_s)


def dependencies_status() -> dict:
    try:
        tiktok = importlib.util.find_spec("TikTokLive") is not None
    except (ImportError, ValueError):
        tiktok = False
    try:
        websockets = importlib.util.find_spec("websockets") is not None
    except (ImportError, ValueError):
        websockets = False
    return {
        "tiktokLiveInstalled": tiktok,
        "websocketsInstalled": websockets,
        "ready": tiktok and websockets,
    }


def bridge_status() -> dict:
    port_open = listening(BRIDGE_PORT)
    process_running = bool(BRIDGE_PROC and BRIDGE_PROC.poll() is None)
    return {
        "ok": port_open,
        "url": f"ws://{BRIDGE_HOST}:{BRIDGE_PORT}",
        "port": BRIDGE_PORT,
        "username": BRIDGE_USERNAME,
        "processRunning": process_running,
        "state": "connecting" if port_open else "offline",
        "bridgeFound": BRIDGE_SCRIPT.exists(),
        "dependencies": dependencies_status(),
    }


def bridge_log_tail(lines: int = 12, max_chars: int = 1800) -> str:
    try:
        if not BRIDGE_LOG.exists():
            return ""
        with BRIDGE_LOG.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 12000))
            raw = handle.read().decode("utf-8", "replace")
        recent = [line for line in raw.splitlines() if line.strip()][-lines:]
        return "\n".join(recent)[-max_chars:]
    except OSError:
        return ""


def start_bridge(raw_username: str) -> dict:
    global BRIDGE_PROC, BRIDGE_USERNAME
    username = normalize_tiktok_username(raw_username)
    if not username:
        return {"ok": False, "error": "Informe um usuário válido, por exemplo @seucanal."}
    if not BRIDGE_SCRIPT.exists():
        return {"ok": False, "error": "O arquivo bridge/tiktok_bridge.py não foi encontrado."}

    deps = dependencies_status()
    if not deps["ready"]:
        return {
            "ok": False,
            "error": "Dependências ausentes. Execute: python -m pip install -r requirements.txt",
        }

    if BRIDGE_PROC and BRIDGE_PROC.poll() is None:
        if BRIDGE_USERNAME.lower() == username.lower():
            return {"ok": True, "already": True, **bridge_status()}
        stop_bridge()

    if listening(BRIDGE_PORT):
        return {
            "ok": False,
            "error": "A porta 8765 já está em uso por outro processo. Feche a outra instância do Avatar Arena.",
        }

    BRIDGE_LOG.parent.mkdir(parents=True, exist_ok=True)
    try:
        log = BRIDGE_LOG.open("ab")
        try:
            kwargs = {
                "cwd": str(ROOT),
                "stdout": log,
                "stderr": subprocess.STDOUT,
                "env": os.environ.copy(),
            }
            if os.name == "nt":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            BRIDGE_PROC = subprocess.Popen(
                [sys.executable, "-u", str(BRIDGE_SCRIPT), username],
                **kwargs,
            )
        finally:
            log.close()
    except OSError as exc:
        BRIDGE_PROC = None
        return {"ok": False, "error": f"Não foi possível iniciar a ponte: {exc}"}

    BRIDGE_USERNAME = username
    for _ in range(80):
        if BRIDGE_PROC.poll() is not None:
            BRIDGE_PROC = None
            return {"ok": False, "error": "A ponte foi encerrada ao iniciar:\n" + bridge_log_tail()}
        if listening(BRIDGE_PORT):
            return {
                "ok": True,
                "username": username,
                "url": f"ws://{BRIDGE_HOST}:{BRIDGE_PORT}",
                "state": "connecting",
            }
        time.sleep(0.15)

    stop_bridge()
    return {"ok": False, "error": "A ponte não abriu a porta WebSocket a tempo:\n" + bridge_log_tail()}


def kill_process_tree(proc) -> bool:
    if not proc:
        return False
    try:
        if proc.poll() is not None:
            return False
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                capture_output=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        else:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
        return True
    except Exception:
        try:
            proc.terminate()
            return True
        except Exception:
            return False


def stop_bridge() -> dict:
    global BRIDGE_PROC, BRIDGE_USERNAME
    proc = BRIDGE_PROC
    killed = kill_process_tree(proc)
    if proc and proc.poll() is None:
        try:
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    BRIDGE_PROC = None
    BRIDGE_USERNAME = ""
    return {"ok": True, "stopped": killed}


def build_diag() -> dict:
    status = bridge_status()
    return {
        "bridge": status,
        "bridgeRunning": bool(BRIDGE_PROC and BRIDGE_PROC.poll() is None),
        "username": BRIDGE_USERNAME,
        "portListening": listening(BRIDGE_PORT),
        "dependencies": dependencies_status(),
        "logTail": bridge_log_tail(),
    }


def work_area() -> tuple[int, int]:
    """Área útil da tela no Windows, sem a barra de tarefas."""
    try:
        import ctypes
        from ctypes import wintypes
        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            return max(640, rect.right - rect.left), max(480, rect.bottom - rect.top)
    except Exception:
        pass
    return 1280, 800


def window_size(area_w: int, area_h: int, orient: str = "landscape", margin: int = 40) -> tuple[int, int]:
    want_w, want_h = ORIENTATIONS.get(orient, ORIENTATIONS["landscape"])
    avail_w = max(320, area_w - margin)
    avail_h = max(320, area_h - margin)
    scale = min(1.0, avail_w / want_w, avail_h / want_h)
    width = max(320, int(want_w * scale))
    height = max(320, int(want_h * scale))
    if want_h > want_w and height <= width:
        height = max(320, min(avail_h, int(width * want_h / want_w)))
    elif want_w > want_h and width <= height:
        width = max(320, min(avail_w, int(height * want_w / want_h)))
    return min(width, avail_w), min(height, avail_h)


class ArenaHandler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **MIME_TYPES}

    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=directory or str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def _guard(self) -> bool:
        host = str(self.headers.get("Host", ""))
        return host.startswith("127.0.0.1:" + str(ACTIVE_PORT)) and self.headers.get(
            "Sec-Fetch-Site", ""
        ) in ("same-origin", "same-site", "")

    def do_GET(self):
        if self.path == "/__bridge-status":
            return self._json(200, json.dumps(bridge_status(), ensure_ascii=False))
        if self.path == "/__health":
            return self._json(200, json.dumps({"ok": True, "app": "avatar-arena"}, ensure_ascii=False))
        if self.path.startswith("/__diag"):
            return self._json(200, json.dumps(build_diag(), ensure_ascii=False))
        if self.path.startswith("/__start-bridge"):
            if not self._guard():
                return self._json(403, '{"ok":false,"error":"forbidden"}')
            query = parse_qs(urlparse(self.path).query)
            username = (query.get("username") or [""])[0]
            result = start_bridge(username)
            return self._json(200 if result.get("ok") else 400, json.dumps(result, ensure_ascii=False))
        if self.path.startswith("/__stop-bridge"):
            if not self._guard():
                return self._json(403, '{"ok":false,"error":"forbidden"}')
            return self._json(200, json.dumps(stop_bridge(), ensure_ascii=False))
        for header in ("If-Modified-Since", "If-None-Match"):
            if header in self.headers:
                del self.headers[header]
        return super().do_GET()

    def _json(self, code: int, body: str):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def ensure_server(port: int | None = None):
    global ACTIVE_PORT
    candidates = [port] if port else list(DEFAULT_PORTS)
    for candidate in candidates:
        if not candidate:
            continue
        if listening(candidate):
            try:
                with local_get(f"http://127.0.0.1:{candidate}/__health", 1.2) as response:
                    if json.load(response).get("app") == "avatar-arena":
                        ACTIVE_PORT = candidate
                        return f"http://127.0.0.1:{candidate}/", None
            except Exception:
                pass
            continue
        handler = partial(ArenaHandler, directory=str(ROOT))
        server = ThreadingHTTPServer(("127.0.0.1", candidate), handler)
        ACTIVE_PORT = candidate
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{candidate}/", server
    raise RuntimeError("Não há porta disponível. Feche programas que estejam usando as portas 8090 a 8380.")


def main():
    parser = argparse.ArgumentParser(description="Avatar Arena — jogo interativo para TikTok LIVE")
    parser.add_argument("--portrait", action="store_true", help="abre a janela vertical 9:16 para captura no OBS")
    parser.add_argument(
        "--orient",
        default="",
        choices=["", "landscape", "landscape-1080p", "portrait", "portrait-1080p"],
    )
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--server-only", action="store_true", help="inicia somente o servidor local")
    parser.add_argument("--browser", action="store_true", help="abre no navegador padrão, sem pywebview")
    args = parser.parse_args()

    orient = args.orient or ("portrait" if args.portrait else "landscape")
    url, server = ensure_server(args.port or None)
    page = url + "index.html" + ("?portrait=1" if orient.startswith("portrait") else "")
    try:
        if args.server_only:
            print(f"Servidor local iniciado em {url}", flush=True)
            threading.Event().wait()
        elif args.browser:
            print("Abrindo o Avatar Arena no navegador padrão.", flush=True)
            if not webbrowser.open(page, new=2):
                print(f"Abra este endereço manualmente: {page}", flush=True)
            print("Mantenha esta janela aberta. Pressione Ctrl+C para encerrar.", flush=True)
            threading.Event().wait()
        else:
            try:
                import webview
            except ImportError as exc:
                print(f"pywebview não está instalado ({exc}).", flush=True)
                print("Abrindo no navegador para que você possa usar o jogo sem instalar a janela desktop.", flush=True)
                if not webbrowser.open(page, new=2):
                    print(f"Abra este endereço manualmente: {page}", flush=True)
                print("Mantenha esta janela aberta. Pressione Ctrl+C para encerrar.", flush=True)
                threading.Event().wait()
            else:
                try:
                    area_w, area_h = work_area()
                    width, height = window_size(area_w, area_h, orient)
                    webview.create_window(
                        "Avatar Arena — Arena de avatares",
                        page,
                        width=width,
                        height=height,
                        min_size=(560, 420),
                        background_color="#080a0e",
                    )
                    webview.start(
                        gui="edgechromium",
                        private_mode=False,
                        storage_path=str(ROOT / ".arena-webview-profile"),
                    )
                except Exception as exc:
                    print(f"Não foi possível abrir a janela desktop: {exc}", flush=True)
                    print("Tentando abrir o Avatar Arena no navegador padrão.", flush=True)
                    if not webbrowser.open(page, new=2):
                        print(f"Abra este endereço manualmente: {page}", flush=True)
                    print("Mantenha esta janela aberta. Pressione Ctrl+C para encerrar.", flush=True)
                    threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        try:
            stop_bridge()
        except Exception:
            pass
        if server:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
