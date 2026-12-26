// Melotopia. © 2026 bee-17. Todos los derechos reservados.
const $ = id => document.getElementById(id);
const NOTES = { es: ["Do", "", "Re", "", "Mi", "Fa", "", "Sol", "", "La", "", "Si"], en: ["C", "", "D", "", "E", "F", "", "G", "", "A", "", "B"] };
const player = new Player();
const S = { library: [], instruments: [], path: null, song: null, instrument: null, layout: null, density: 0, shift: null, mode: "arreglo", result: null, band: [], me: 0, leader: 0, ratings: {} };
let request = 0;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}
function segment(box, options, value, choose) {
  box.replaceChildren(...options.map(([id, label]) => {
    const b = el("button", { textContent: label, onclick: () => choose(id) });
    b.setAttribute("aria-pressed", id === value);
    return b;
  }));
}
function toast(text) {
  $("toast").textContent = text; $("toast").classList.add("on");
  clearTimeout(toast.t); toast.t = setTimeout(() => $("toast").classList.remove("on"), 4500);
}
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

function drawLibrary() {
  $("library").replaceChildren(...S.library.map(song => {
    const open = el("button", { className: "open", textContent: song.title, disabled: song.missing, onclick: () => openSong(song.path) });
    if (song.missing) open.title = t("No encuentro este archivo; quizá lo moviste.");
    const del = el("button", { className: "del", textContent: "×", title: t("Quitar de la lista"), onclick: async () => {
      S.library = await pywebview.api.remove(song.path); drawLibrary();
    } });
    del.setAttribute("aria-label", t("Quitar {song} de la lista", { song: song.title }));
    return el("li", { className: song.path === S.path ? "on" : "" }, open, del);
  }));
}

function drawInstrument() {
  $("instruments").replaceChildren(...S.instruments.map(i => {
    const dot = el("i"); dot.style.background = i.color;
    const b = el("button", { onclick: () => chooseInstrument(i) }, dot, nameOf(i));
    const score = S.ratings[i.id];
    if (S.song) {
      const best = score != null && i.timbre !== "cajon" && score === bestScore() && tonalScores().filter(x => x === score).length < 4;
      b.append(el("small", { className: best ? "best" : "", textContent: score == null ? t("no") : i.timbre === "cajon" ? t("ritmo") : `${score}%` }));
      b.title = score == null ? t("Esta canción no trae notas para este instrumento") : best ? t("Donde más se parece a la original") : t("Parecido con la melodía original");
    }
    b.setAttribute("aria-pressed", i === S.instrument);
    return b;
  }));
  const { layouts, color, ink, timbre } = S.instrument;
  if (layouts.length > 1) segment($("layouts"), layouts.map(l => [l, nameOf(l)]), S.layout, l => { S.layout = l; keepMember(); drawInstrument(); update(); });
  else $("layouts").replaceChildren();
  $("keys").className = timbre;
  $("keys").replaceChildren(...S.layout.rows.map(row => el("div", { className: "krow" }, ...row.map(([key, pitch]) => {
    const name = pitch == null ? "" : NOTES[LANG][pitch % 12];
    const b = el("button", { className: "key" + (pitch != null && !name ? " sharp" : "") }, key);
    if (name) b.append(el("small", { textContent: name }));
    b.style.setProperty("--c", color); b.style.setProperty("--k", ink);
    b.dataset.key = key;
    b.onpointerdown = () => { player.context(); player.sound({ key, pitch, d: .4 }, player.ctx.currentTime, player.out); };
    return b;
  }))));
  keyNodes = new Map([...document.querySelectorAll(".key")].map(n => [n.dataset.key, n]));
}
let keyNodes = new Map();

function chooseInstrument(i) {
  S.instrument = i;
  S.layout = i.layouts.find(l => l.id === S.layout?.id) || i.layouts[0];
  S.density = i.density;
  keepMember();
  player.change(() => { player.timbre = i.timbre; });
  drawInstrument(); update();
}

async function openSong(path) {
  const song = await pywebview.api.open_song(path);
  if (song.error) return toast(t("No pude abrir la canción: {error}", { error: t(song.error) }));
  player.pause(); player.position = 0;
  Object.assign(S, { path, song, shift: null });
  $("title").textContent = song.title;
  $("arrange").hidden = false; $("play").disabled = $("toGame").disabled = false;
  $("share").disabled = false;
  drawLibrary(); drawPlay(); await update();
}

async function update() {
  drawModes();
  if (!S.song) return;
  drawParts();
  const mine = ++request;
  const roles = Object.fromEntries(S.song.parts.map(p => [p.id, p.role]));
  const band = S.mode === "banda";
  const [result, ratings] = await Promise.all([
    band ? pywebview.api.band(S.path, roles, memberList(), S.leader)
      : pywebview.api.arrange(S.path, roles, S.instrument.id, S.layout.id, S.density, S.shift),
    pywebview.api.ratings(S.path, roles)]);
  if (mine !== request) return;
  S.result = band ? bandResult(result) : result;
  S.ratings = ratings;
  drawInstrument(); drawBand();
  useEvents(); drawSummary();
  if (mini) await loadGame(false);
}

function useEvents() {
  player.change(() => {
    player.events = S.mode === "original"
      ? S.song.original.map(([t, d, pitch]) => ({ t, d, pitch, role: "original" })) : S.result.all || S.result.events;
    player.length = S.song.length;
  });
  drawRoll();
}

function drawModes() {
  segment($("mode"), [["original", t("Original")], ["arreglo", t("Mi arreglo")], ["banda", t("Banda")]], S.mode, m => {
    const refresh = (m === "banda") !== !!S.result?.all;
    S.mode = m;
    if (m === "banda") selectMember(S.me); else { drawBand(); drawModes(); if (S.result) refresh && m === "arreglo" ? update() : useEvents(); }
  });
  $("leadLabel").textContent = S.mode === "banda" ? t("Tu parte") : t("Melodía");
  $("backLabel").textContent = S.mode === "banda" ? t("La banda") : t("Fondo");
}

function drawParts() {
  $("parts").replaceChildren(...S.song.parts.map(p => {
    const label = el("span", {}, partName(p.name), el("small", { textContent: p.drum ? t("{n} golpes, para el cajón", { n: p.count }) : t("{n} notas", { n: p.count }) }));
    const row = el("div", { className: "row" }, label);
    if (!p.drum) {
      const seg = el("div", { className: "seg" });
      seg.setAttribute("role", "group"); seg.setAttribute("aria-label", partName(p.name));
      segment(seg, [["melodia", t("Melodía")], ["fondo", t("Fondo")], ["silencio", t("Silencio")]], p.role, r => { p.role = r; update(); });
      row.append(seg);
    }
    return row;
  }));
  segment($("density"), [[0, t("Ninguna")], [1, t("Pocas")], [2, t("Más")]], S.density, d => { S.density = d; update(); });
}

function drawSummary() {
  const r = S.result, drums = S.instrument.timbre === "cajon";
  $("shift").textContent = r.shift ? t("{n} semitonos", { n: `${r.shift > 0 ? "+" : "−"}${Math.abs(r.shift)}` }) : t("Original");
  $("auto").disabled = S.shift === null;
  document.querySelector("#arrange > div:last-child").hidden = drums || !!r.all;
  let text;
  if (r.all) {
    const n = r.events.length;
    $("summary").textContent = !n ? t("No queda una parte para este músico. Prueba con menos músicos.")
      : S.me === S.leader ? t("Llevas la melodía: se conserva el {n}%.", { n: r.kept }) : t("Acompañas con {n} notas.", { n });
    return;
  }
  if (drums) text = r.events.length ? t("{n} golpes de percusión en el cajón.", { n: r.events.length }) : t("Esta canción no trae percusión para el cajón.");
  else if (r.kept === null) text = t("Marca al menos una parte como melodía.");
  else {
    text = `${difficulty()}. `;
    text += r.kept === 100 ? t("La melodía entra completa") : t("Se conserva el {n}% de la melodía", { n: r.kept });
    text += r.exact === r.kept ? "." : t("; {n}% cambia de octava.", { n: r.kept - r.exact });
    if (r.kept < 85) text += t(" En el piano puede sonar mejor.");
  }
  $("summary").textContent = text;
}

let rollImage = null;
function drawRoll() {
  const canvas = $("roll"), ratio = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w) return;
  canvas.width = w * ratio; canvas.height = h * ratio;
  const g = canvas.getContext("2d"); g.scale(ratio, ratio);
  const pads = Object.keys(PAD_TONES);
  const pitched = player.events.filter(e => e.pitch != null).map(e => e.pitch);
  const level = e => e.pitch ?? (pitched.length ? Math.min(...pitched) - 3 : pads.indexOf(e.key));
  const all = player.events.map(level), low = Math.min(...all), span = Math.max(Math.max(...all) - low, 1);
  for (const role of ["fondo", "original", "melodia"]) {
    g.fillStyle = role === "melodia" ? "#a3263f" : role === "fondo" ? "#57aaa7" : "#6d4f9c";
    for (const e of player.events) if (e.role === role)
      g.fillRect(e.t / player.length * w, h - 9 - (level(e) - low) / span * (h - 16), Math.max(e.d / player.length * w, 1.5), 3.5);
  }
  rollImage = g.getImageData(0, 0, canvas.width, canvas.height);
  canvas.setAttribute("aria-valuemax", Math.round(player.length));
}

function drawPlay() {
  $("play").classList.toggle("on", player.playing);
  $("play").setAttribute("aria-label", player.playing ? t("Pausar") : t("Reproducir"));
}
function toggle() { if (!S.result) return; player.playing ? player.pause() : player.play(); drawPlay(); }
function seek(t) { player.change(() => { player.position = Math.max(0, Math.min(t, player.length)); }); }

function frame() {
  const now = player.now(), canvas = $("roll"), active = new Map();
  if (player.playing && S.mode !== "original") for (const e of player.events) {
    if (e.t > now) break;
    if (e.other) continue;
    if (now < e.t + Math.max(e.d, .1) && active.get(e.key) !== "melodia") active.set(e.key, e.role);
  }
  for (const [key, node] of keyNodes) {
    node.classList.toggle("hit", active.has(key)); node.classList.toggle("bg", active.get(key) === "fondo");
  }
  if (rollImage && player.length) {
    const g = canvas.getContext("2d");
    g.putImageData(rollImage, 0, 0);
    g.fillStyle = "#43355a"; g.fillRect(Math.min(now / player.length, 1) * canvas.clientWidth - 1, 0, 2, canvas.clientHeight);
    const label = `${clock(Math.min(now, player.length))} / ${clock(player.length)}`;
    if ($("time").textContent !== label) { $("time").textContent = label; canvas.setAttribute("aria-valuenow", Math.floor(now)); canvas.setAttribute("aria-valuetext", label); }
  }
  requestAnimationFrame(frame);
}

$("play").onclick = toggle;
player.onend = drawPlay;
$("roll").onclick = e => seek(e.offsetX / $("roll").clientWidth * player.length);
$("roll").onkeydown = e => { const d = { ArrowRight: 5, ArrowLeft: -5 }[e.key]; if (d) { e.preventDefault(); seek(player.now() + d); } };
$("speed").oninput = e => { player.change(() => { player.speed = +e.target.value; }); $("speedOut").textContent = `${player.speed}×`; };
$("up").onclick = () => { S.shift = S.result.shift + 1; update(); };
$("down").onclick = () => { S.shift = S.result.shift - 1; update(); };
$("auto").onclick = () => { S.shift = null; update(); };
$("add").onclick = async () => {
  const before = S.library.length, r = await pywebview.api.add_files();
  S.library = r.library; drawLibrary();
  if (r.errors.length) toast(t("No pude leer: {files}", { files: r.errors.join(", ") }));
  else if (S.library.length > before) openSong(S.library.at(-1).path);
};
addEventListener("keydown", e => { if (!mini && e.code === "Space" && !e.target.closest("button,input")) { e.preventDefault(); toggle(); } });
addEventListener("resize", drawRoll);

// --- Parecido y dificultad ---
const tonalScores = () => S.instruments.filter(i => i.timbre !== "cajon").map(i => S.ratings[i.id]).filter(x => x != null);
const bestScore = () => Math.max(...tonalScores());
function difficulty() {
  const small = S.ratings.violin; // 15 teclas: lo que tiene la mayoría de instrumentos
  return t("Dificultad en 15 teclas: {level}", { level: small >= 95 ? t("fácil") : small >= 80 ? t("media") : t("alta") });
}

// --- Banda ---
const memberList = () => S.band.map(m => [m.instrument.id, m.layout.id]);
function keepMember() { if (S.mode === "banda" && S.band[S.me]) S.band[S.me] = { instrument: S.instrument, layout: S.layout }; }
function selectMember(n) {
  S.me = n;
  Object.assign(S, S.band[n]);
  player.change(() => { player.timbre = S.instrument.timbre; });
  drawInstrument(); drawBand(); update();
}
function bandResult({ leader, members }) {
  S.leader = leader;
  const all = members.flatMap((m, n) => m.events.map(e => ({ ...e, other: n !== S.me, timbre: S.band[n].instrument.timbre,
    role: n === S.me ? "melodia" : "fondo", level: n === leader ? .2 : .1 }))).sort((a, b) => a.t - b.t);
  return { ...members[S.me], all };
}
function drawBand() {
  $("band").hidden = S.mode !== "banda";
  $("members").replaceChildren(...S.band.map((m, n) => {
    const dot = el("i"); dot.style.background = m.instrument.color;
    const what = n === S.leader ? t("Melodía") : m.instrument.timbre === "cajon" ? t("Ritmo") : t("Fondo");
    const b = el("button", { onclick: () => selectMember(n) }, dot, el("span", {}, nameOf(m.instrument), el("small", { textContent: n === S.me ? t("{role}, eres tú", { role: what }) : what })));
    b.setAttribute("aria-pressed", n === S.me);
    return b;
  }), el("button", { className: "plus", textContent: t("Agregar músico"), disabled: S.band.length > 5, onclick: () => {
    const i = S.instruments.find(x => !S.band.some(m => m.instrument === x)) || S.instruments[0];
    S.band.push({ instrument: i, layout: i.layouts[0] }); selectMember(S.band.length - 1);
  } }));
  $("giveLead").disabled = S.me === S.leader || S.instrument.timbre === "cajon";
  $("removeMember").disabled = S.band.length < 3;
}
$("giveLead").onclick = () => { S.leader = S.me; update(); };
$("removeMember").onclick = () => {
  S.band.splice(S.me, 1);
  if (S.leader === S.me) S.leader = 0; else if (S.leader > S.me) S.leader--;
  selectMember(Math.max(0, S.me - 1));
};
$("saveBand").onclick = async () => {
  if (!S.song) return toast(t("Primero elige una canción."));
  const roles = Object.fromEntries(S.song.parts.map(p => [p.id, p.role]));
  const saved = await pywebview.api.save_band(S.path, roles, memberList(), S.leader);
  if (saved) toast(t("Listo: guardé {n} partes para tu banda.", { n: saved.length }));
};
const nudge = async s => { $("offset").textContent = `${Math.round(await pywebview.api.game_nudge(s) * 1000)} ms`; };
$("sooner").onclick = () => nudge(-.05);
$("later").onclick = () => nudge(.05);

// --- Tarjeta ---
$("share").onclick = async () => {
  if (S.mode === "original") return toast(t("Elige «Mi arreglo» o «Banda» para crear la tarjeta."));
  const names = S.mode === "banda" ? S.band.map(m => m.instrument) : [S.instrument];
  const note = S.mode === "banda" ? t("Banda de {n}", { n: names.length }) : S.instrument.timbre === "cajon" ? t("Puro ritmo") : t("{n}% de parecido", { n: S.ratings[S.instrument.id] });
  const image = await drawCard({ title: S.song.title, names, note, events: player.events, length: player.length });
  if (await pywebview.api.save_card(image, S.song.title)) toast(t("Tarjeta guardada."));
};

// --- Miniatura para usar dentro del juego ---
let mini = false, poll = null;
const loadGame = keep => pywebview.api.game_load(S.result.events, S.song.length, player.speed, keep, S.mode === "banda");
async function setMini(on) {
  player.pause(); drawPlay();
  mini = on;
  document.body.classList.toggle("mini", on); $("mini").hidden = !on;
  clearInterval(poll);
  $("nudge").hidden = S.mode !== "banda";
  if (on) { await loadGame(false); poll = setInterval(drawMini, 200); drawMini(); }
  const hotkeys = await pywebview.api.set_mini(on, S.mode === "banda");
  if (on && !hotkeys) toast(t("Otro programa ya usa F8 o F9; usa los botones."));
  if (!on) drawRoll();
}
async function drawMini() {
  const { status, position, countdown } = await pywebview.api.game_state();
  $("miniTitle").textContent = `${S.song.title}, ${nameOf(S.instrument).toLowerCase()}`;
  $("miniBar").style.width = `${position / S.song.length * 100}%`;
  const time = `${clock(position)} / ${clock(S.song.length)}`;
  $("miniStatus").textContent = { detenido: t("{time}. F8 toca, F9 reinicia", { time }),
    esperando: countdown ? t("La banda entra en {n} s. Quédate en el juego", { n: Math.ceil(countdown) }) : t("Vuelve al juego para empezar"), tocando: t("Tocando {time}. F8 pausa", { time }) }[status];
  $("miniPlay").textContent = status === "detenido" ? (S.mode === "banda" ? t("Entrar juntos") : t("Tocar")) : t("Pausar");
}
async function step(by) {
  const songs = S.library.filter(s => !s.missing), i = songs.findIndex(s => s.path === S.path);
  if (songs.length) await openSong(songs[(i + by + songs.length) % songs.length].path);
}
$("toGame").onclick = () => S.mode === "original" ? toast(t("Elige «Mi arreglo» o «Banda» para tocar.")) : S.result?.events.length ? setMini(true) : toast(t("Este arreglo no tiene notas para tocar."));
$("toFull").onclick = () => setMini(false);
$("miniPlay").onclick = async () => { await pywebview.api.game_toggle(); drawMini(); };
$("rewind").onclick = async () => { await pywebview.api.game_rewind(); drawMini(); };
$("prev").onclick = () => step(-1);
$("nextSong").onclick = () => step(1);

// --- Idioma ---
async function setLanguage(lang) {
  LANG = lang;
  S.library = await pywebview.api.set_language(lang);
  translatePage();
  $("toast").classList.remove("on");  // un aviso abierto quedaría en el idioma anterior
  $("lang").textContent = lang === "en" ? "Español" : "English";
  $("lang").lang = lang === "en" ? "es" : "en";
  if (S.song) { S.song.title = S.library.find(s => s.path === S.path)?.title || S.song.title; $("title").textContent = S.song.title; }
  drawLibrary(); drawInstrument(); drawBand(); drawModes(); drawPlay();
  if (S.result) { drawParts(); drawSummary(); }
}
$("help").onclick = () => pywebview.api.open_help();
$("lang").onclick = () => setLanguage(LANG === "en" ? "es" : "en");

async function start() {
  const { language, ...state } = await pywebview.api.state();
  Object.assign(S, state);
  const find = id => S.instruments.find(i => i.id === id);
  S.band = ["violin", "piano", "cajon"].map(find).map(instrument => ({ instrument, layout: instrument.layouts[0] }));
  drawLibrary(); chooseInstrument(S.instruments[0]);
  await setLanguage(language || (navigator.language.startsWith("es") ? "es" : "en"));
  frame();
}
window.pywebview?.api?.state ? start() : addEventListener("pywebviewready", start);
