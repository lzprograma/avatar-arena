// Recebe eventos reais do TikTok LIVE e eventos de demonstração.
// O formato de mensagens permanece simples para manter o motor do jogo independente
// da plataforma de transmissão.

export const DEMO_NAMES = [
  "Luna", "Rafa", "Nina", "Theo", "Duda", "Caio", "Bia", "Noah",
  "Maya", "Enzo", "Léo", "Cecília", "Gael", "Íris", "Vini", "Lia",
  "Zeca", "Yasmin", "Breno", "Sol", "Juju", "Téo"
];

const CHAT = [
  "Bora!", "Corre!", "Essa arena está pegando fogo!", "Não me engole!",
  "Cheguei!", "Quem vai vencer?", "Partiu!", "Olha o tamanho dele!"
];

const GIFTS = [
  { raw: "Coração", gift: "heart" },
  { raw: "Cerveja", gift: "beer" },
  { raw: "Pirulito", gift: "lollipop" },
  { raw: "Rosa", gift: "rose" },
  { raw: "Foguete", gift: "rocket" }
];

function pick(list) {
  return list[Math.floor(Math.random() * list.length) % list.length];
}

export class DemoFeed {
  constructor(arena, { rate = 3.2, onEvent = null } = {}) {
    this.arena = arena;
    this.rate = rate;
    this.acc = 0;
    this.onEvent = onEvent;
    this.quiet = false;
  }

  seedRoom() {
    for (let i = 0; i < 6; i++) this.arena.feed({ type: "like", name: pick(DEMO_NAMES), count: 1 });
  }

  tick(dt) {
    if (this.quiet) return;
    this.acc += dt * this.rate;
    let guard = 0;
    while (this.acc >= 1 && guard++ < 8) {
      this.acc -= 1;
      this.emitOne();
    }
  }

  emitOne() {
    const roll = Math.random();
    const name = pick(DEMO_NAMES);
    let ev;
    if (roll < 0.34) {
      ev = { type: "like", name, count: 1 + Math.floor(Math.random() * 12) };
    } else if (roll < 0.62) {
      ev = { type: "comment", name, text: pick(CHAT) };
    } else if (roll < 0.76) {
      const gift = pick(GIFTS);
      ev = { type: "gift", name, raw: gift.raw, gift: gift.gift, count: 1 };
    } else if (roll < 0.9) {
      ev = { type: "join", name };
    } else {
      ev = { type: "like", name, count: 10 };
    }
    try { this.onEvent?.(ev); } catch { /* Uma falha no painel não interrompe a simulação. */ }
    this.arena.feed(ev);
  }
}

export function connectBridge({ onEvent, onStatus, onPeople } = {}) {
  let socket = null;
  let stopped = false;
  let retryTimer = null;

  const status = (state, extra = {}) => {
    try { onStatus?.({ state, ...extra }); } catch { /* Ignora falhas do callback da interface. */ }
  };

  async function resolveUrl() {
    try {
      const response = await fetch("/__bridge-status", { signal: AbortSignal.timeout(4000) });
      const data = await response.json();
      if (data?.url) return data.url;
    } catch { /* A prévia simples pode não ter o servidor Python. */ }
    return "ws://127.0.0.1:8765";
  }

  async function connect() {
    if (stopped) return;
    const url = await resolveUrl();
    if (stopped) return;
    status("connecting", { url });
    try {
      socket = new WebSocket(url);
    } catch (error) {
      status("offline", { error: String(error) });
      schedule();
      return;
    }

    socket.onopen = () => {
      clearTimeout(retryTimer);
      status("connecting", { url });
    };
    socket.onmessage = (message) => {
      let data;
      try { data = JSON.parse(message.data); } catch { return; }

      if (data.type === "hello") {
        if (Array.isArray(data.people)) onPeople?.(data.people);
        status(data.status || "connecting", { url, username: data.room || "" });
        return;
      }
      if (data.type === "status") {
        status(data.state || "connecting", { url, username: data.username || "", error: data.error || "" });
        return;
      }
      if (["comment", "like", "gift", "join", "follow"].includes(data.type)) {
        onEvent?.(data);
      }
    };
    socket.onclose = () => {
      if (!stopped) {
        status("offline", { url });
        schedule();
      }
    };
    socket.onerror = () => status("error", { url, error: "Não foi possível receber os eventos da ponte local." });
  }

  function schedule() {
    clearTimeout(retryTimer);
    if (!stopped) retryTimer = setTimeout(connect, 3000);
  }

  connect();

  return {
    stop() {
      stopped = true;
      clearTimeout(retryTimer);
      try { socket?.close(); } catch { /* A conexão pode já estar fechada. */ }
    },
    reconnect() {
      if (stopped) return;
      clearTimeout(retryTimer);
      try { socket?.close(); } catch { /* Ignora. */ }
      connect();
    }
  };
}
