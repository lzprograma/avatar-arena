// Narração em português do Brasil usando a síntese de voz do navegador.
export const ARENA_LINES = {
  "pt-BR": {
    welcome: [
      "Bem-vindo, {name}! Mande uma curtida para entrar na arena.",
      "{name} chegou! Uma curtida coloca seu avatar no jogo.",
      "Atenção, {name}! Tem gente grande dominando a arena.",
      "{name} entrou na disputa. Quem será que leva essa rodada?",
      "Bem-vindo, {name}! Entre na arena e tente chegar ao topo."
    ],
    king: [
      "{name} é o campeão da rodada, com tamanho {mass}!",
      "{name} conquistou a coroa com tamanho {mass}. Quem vai desafiar?"
    ],
    title: ["{name} conquistou {title}!", "{title}! Essa conquista é de {name}!"],
    round: ["Rodada {round} encerrada. O campeão foi {name}. A próxima já começou!"],
    revive: ["{name} voltou para a arena. Dessa vez, fique esperto!"]
  }
};

export class ArenaSpeech {
  constructor({ lang = "pt-BR", onStatus = () => {} } = {}) {
    this.lang = "pt-BR";
    this.enabled = true;
    this.volume = 0.9;
    this.rate = 1.03;
    this.onStatus = onStatus;
    this.queue = [];
    this.speaking = false;
    this.previous = -1;
    this.generation = 0;
    this.ready = typeof globalThis.speechSynthesis !== "undefined";
  }

  setLang() { this.lang = "pt-BR"; }

  get lines() { return ARENA_LINES["pt-BR"]; }

  pick(list, values) {
    if (!list?.length) return "";
    let index = Math.floor(Math.random() * list.length);
    if (index === this.previous) index = (index + 1) % list.length;
    this.previous = index;
    return String(list[index]).replace(/\{(\w+)\}/g, (match, key) =>
      values[key] === undefined ? match : String(values[key])
    );
  }

  preferredVoice() {
    if (!this.ready) return null;
    const voices = speechSynthesis.getVoices() || [];
    return voices.find((voice) => /^pt-BR/i.test(voice.lang))
      || voices.find((voice) => /^pt/i.test(voice.lang))
      || null;
  }

  say(text) {
    if (!this.enabled || !this.ready) return false;
    const clean = String(text || "").replace(/[<>\n\r]/g, "").slice(0, 180);
    if (!clean) return false;
    if (this.queue.length >= 8) this.queue.shift();
    this.queue.push(clean);
    this.pump();
    return true;
  }

  welcome(name) { return this.say(this.pick(this.lines.welcome, { name })); }
  king(name, mass) { return this.say(this.pick(this.lines.king, { name, mass })); }
  title(name, title) { return this.say(this.pick(this.lines.title, { name, title })); }
  round(result) {
    return this.say(this.pick(this.lines.round, {
      round: result?.round ?? "",
      name: result?.winner?.name ?? "ninguém"
    }));
  }
  revive(name) { return this.say(this.pick(this.lines.revive, { name })); }

  pump() {
    if (!this.ready || !this.enabled || this.speaking || !this.queue.length) return;
    const text = this.queue.shift();
    const utterance = new SpeechSynthesisUtterance(text);
    const voice = this.preferredVoice();
    if (voice) utterance.voice = voice;
    utterance.lang = voice?.lang || "pt-BR";
    utterance.rate = this.rate;
    utterance.pitch = 1.04;
    utterance.volume = this.volume;
    const token = this.generation;
    this.speaking = true;
    this.onStatus(text);
    utterance.onend = () => {
      if (token !== this.generation) return;
      this.speaking = false;
      this.pump();
    };
    utterance.onerror = () => {
      if (token !== this.generation) return;
      this.speaking = false;
      this.queue = [];
    };
    try { speechSynthesis.speak(utterance); }
    catch { this.speaking = false; }
  }

  stop() {
    this.generation += 1;
    this.queue = [];
    this.speaking = false;
    if (this.ready) {
      try { speechSynthesis.cancel(); } catch { /* Ignora falhas do navegador. */ }
    }
  }
}
