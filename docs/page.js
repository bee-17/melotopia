// Melotopia. © 2026 bee-17. Todos los derechos reservados.
const $ = id => document.getElementById(id);
const EN = document.documentElement.lang === "en";
const NAMES = EN ? ["C", "", "D", "", "E", "F", "", "G", "", "A", "", "B"] : ["Do", "", "Re", "", "Mi", "Fa", "", "Sol", "", "La", "", "Si"];
const TEXT = EN
  ? { raw: "All notes at once", good: "With Melotopia", rhythm: "The cajon keeps the beat.", rawHint: "This is how it sounds when every note is forced onto the same keys.", goodHint: "The melody comes first. Press the keys to play along.", play: "Play", pause: "Pause" }
  : { raw: "Todo junto", good: "Con Melotopia", rhythm: "El cajón lleva el ritmo.", rawHint: "Así suena si todas las notas se meten en las mismas teclas.", goodHint: "La melodía va primero. Pulsa las teclas para tocar tú.", play: "Tocar", pause: "Pausar" };
const player = new Player();
let song = DEMO.songs[0], instrument = DEMO.instruments.find(i => i.id === (innerWidth < 560 ? "violin" : "piano")), version = "good", nodes = new Map();

function group(box, items, current, choose) {
  box.replaceChildren(...items.map(({ value, label, disabled }) => {
    const b = Object.assign(document.createElement("button"), { textContent: label, disabled: !!disabled, onclick: () => choose(value) });
    b.setAttribute("aria-pressed", value === current);
    return b;
  }));
}
function draw() {
  const rhythm = instrument.layout === "pads8", shown = rhythm ? "good" : version;
  group($("songs"), DEMO.songs.map(s => ({ value: s, label: EN ? s.title_en : s.title })), song, s => { song = s; player.pause(); player.position = 0; draw(); player.play(); state(); });
  group($("instruments"), DEMO.instruments.map(i => ({ value: i, label: EN ? i.name_en : i.name })), instrument, i => { instrument = i; draw(); });
  group($("compare"), [{ value: "raw", label: TEXT.raw, disabled: rhythm }, { value: "good", label: TEXT.good }], shown, v => { version = v; draw(); });
  $("hint").textContent = rhythm ? TEXT.rhythm : shown === "raw" ? TEXT.rawHint : TEXT.goodHint;
  const rows = DEMO.layouts[instrument.layout];
  $("keys").className = instrument.timbre;
  $("keys").style.setProperty("--n", instrument.layout === "piano37" ? 12 : Math.max(...rows.map(r => r.length)));
  nodes = new Map();
  $("keys").replaceChildren(...rows.map(row => {
    const line = Object.assign(document.createElement("div"), { className: "krow" });
    line.append(...row.map(([key, pitch]) => {
      const name = pitch == null ? "" : NAMES[pitch % 12], b = document.createElement("button");
      b.className = "key" + (pitch != null && !name ? " sharp" : "");
      b.append(key);
      if (name) b.append(Object.assign(document.createElement("small"), { textContent: name }));
      b.style.setProperty("--c", instrument.color); b.style.setProperty("--t", instrument.ink);
      b.onclick = () => { player.context(); player.sound({ key, pitch, d: .4 }, player.ctx.currentTime, player.out); };
      nodes.set(key, b);
      return b;
    }));
    return line;
  }));
  player.change(() => {
    player.timbre = instrument.timbre; player.length = song.length;
    player.events = song[shown][instrument.layout].map(([t, d, key, pitch, lead]) => ({ t, d, key, pitch, role: lead ? "melodia" : "fondo", level: shown === "raw" ? .13 : undefined }));
  });
}
const state = () => { $("play").textContent = player.playing ? TEXT.pause : TEXT.play; };
$("play").onclick = () => { player.playing ? player.pause() : player.play(); state(); };
player.onend = state;

function frame() {
  const now = player.now(), active = new Map();
  if (player.playing) for (const e of player.events) {
    if (e.t > now) break;
    if (now < e.t + Math.max(e.d, .1) && active.get(e.key) !== "melodia") active.set(e.key, e.role);
  }
  for (const [key, node] of nodes) { node.classList.toggle("hit", active.has(key)); node.classList.toggle("back", active.get(key) === "fondo"); }
  $("progress").style.width = `${Math.min(now / player.length, 1) * 100}%`;
  requestAnimationFrame(frame);
}
draw(); frame();
if (matchMedia("(prefers-reduced-motion: reduce)").matches) $("clip").pause();
