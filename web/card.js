// Melotopia. © 2026 bee-17. Todos los derechos reservados.
// Dibuja la tarjeta para compartir (1080 × 1350). Solo lleva la canción y los instrumentos.
async function drawCard({ title, names, note, events, length }) {
  await document.fonts.load("700 80px Quicksand");
  const canvas = Object.assign(document.createElement("canvas"), { width: 1080, height: 1350 }), g = canvas.getContext("2d");
  const box = (x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  const font = (size, weight = 700) => { g.font = `${weight} ${size}px Quicksand, "Segoe UI", sans-serif`; };
  box(0, 0, 1080, 1350, 0, "#6d4f9c");
  box(0, 1010, 1080, 340, 0, "#5a3f85");

  // título: hasta tres líneas, achicando si hace falta
  let size = 96, lines;
  do {
    font(size); lines = [""];
    for (const word of title.split(" ")) {
      const longer = `${lines.at(-1)} ${word}`.trim();
      if (g.measureText(longer).width <= 920 || !lines.at(-1)) lines[lines.length - 1] = longer; else lines.push(word);
    }
    size -= 6;
  } while (size > 40 && (lines.length > 3 || lines.some(l => g.measureText(l).width > 920)));
  g.fillStyle = "#fffaf2"; g.textBaseline = "top";
  lines.slice(0, 3).forEach((line, i) => g.fillText(line, 80, 90 + i * (size + 18)));

  let x = 80, y = 90 + Math.min(lines.length, 3) * (size + 18) + 36;
  font(34);
  for (const instrument of names) {
    const { color, ink } = instrument, name = nameOf(instrument);
    const w = g.measureText(name).width + 52;
    if (x + w > 1000) { x = 80; y += 78; }
    box(x, y, w, 62, 31, color);
    g.fillStyle = ink; g.fillText(name, x + 26, y + 13);
    x += w + 14;
  }

  // la canción dibujada, sobre un papel
  box(80, 640, 920, 420, 40, "#fffaf2");
  const pitched = events.filter(e => e.pitch != null).map(e => e.pitch);
  const low = pitched.length ? Math.min(...pitched) - 3 : 0, high = pitched.length ? Math.max(...pitched) : 8;
  const pads = Object.keys(PAD_TONES), row = e => e.pitch ?? (pitched.length ? low : pads.indexOf(e.key));
  for (const role of ["fondo", "melodia"]) for (const e of events) if (e.role === role)
    box(120 + e.t / length * 840, 1010 - (row(e) - low) / Math.max(high - low, 1) * 320, Math.max(e.d / length * 840, 5), 9, 4, role === "fondo" ? "#8fcfcb" : "#a3263f");

  // marca de agua sobre el papel
  g.save(); g.beginPath(); g.roundRect(80, 640, 920, 420, 40); g.clip();
  g.translate(540, 850); g.rotate(-.32); g.textAlign = "center"; g.fillStyle = "#43355a26"; font(30);
  for (let r = -4; r <= 4; r++) for (let c = -3; c <= 3; c++) g.fillText("bee-17", c * 260 + (r % 2) * 130, r * 92);
  g.restore();

  // gatito sentado en el papel
  g.save(); g.translate(770, 482); g.scale(4.4, 4.4);
  g.fillStyle = "#fffaf2"; g.fill(new Path2D("M8 20 10 6l10 7h8l10-7 2 14v10a16 13 0 0 1-32 0z"));
  g.fillStyle = "#4b3a63"; for (const cx of [17, 31]) { g.beginPath(); g.arc(cx, 26, 2.4, 0, 7); g.fill(); }
  g.strokeStyle = "#4b3a63"; g.lineWidth = 2; g.lineCap = "round"; g.stroke(new Path2D("M20 32q2 3 4 0 2 3 4 0"));
  g.restore();

  g.fillStyle = "#ffd978"; font(56); g.fillText(note, 80, 1110);
  g.fillStyle = "#fffaf2"; font(40, 600); g.fillText(t("Hecho con Melotopia"), 80, 1200);
  font(32, 600); g.fillStyle = "#d9c9f2"; g.fillText(t("Creado por bee-17"), 80, 1258);
  return canvas.toDataURL("image/png");
}
