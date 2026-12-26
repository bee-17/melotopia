// Melotopia. © 2026 bee-17. Todos los derechos reservados.
// Sintetizador y reloj de la escucha previa. No envía nada al juego.
const TIMBRES = {
  //        onda, ataque, caída (0 = sostiene), armónicos [múltiplo, volumen], filtro
  piano:   ["triangle", .004, 1.3, [[2, .22]], 5000],
  violin:  ["sawtooth", .06, 0, [[1.004, .5]], 2600],
  flauta:  ["sine", .04, 0, [[2, .18], [3, .06]], 6000],
  xiao:    ["triangle", .07, 0, [[2, .1]], 1800],
  ocarina: ["sine", .03, 0, [[2, .05]], 5000],
  laud:    ["triangle", .003, .7, [[2, .4], [3, .15]], 3600],
  lengua:  ["sine", .003, 1.7, [[2, .3], [3, .1]], 6000],
  concha:  ["triangle", .09, 0, [[2, .3]], 1300],
};
// Cajón, de grave a agudo: [tono, duración, brillo], aproximados a una grabación del juego.
const PAD_TONES = { i: [72, .3, .04], l: [80, .08, .01], u: [156, .18, .01], y: [140, .15, .3], o: [600, .09, .1], h: [348, .09, .25], k: [348, .09, .24], j: [360, .1, .4] };

class Player {
  constructor() { this.events = []; this.length = 0; this.position = 0; this.speed = 1; this.playing = false; this.timbre = "piano"; }

  context() {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.out = this.ctx.createDynamicsCompressor();
      this.out.connect(this.ctx.destination);
    }
    this.ctx.resume();
    return this.ctx;
  }

  noise() {
    if (!this.noiseBuffer) {
      this.noiseBuffer = this.ctx.createBuffer(1, this.ctx.sampleRate / 2, this.ctx.sampleRate);
      const data = this.noiseBuffer.getChannelData(0);
      for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    }
    return this.noiseBuffer;
  }

  sound(event, at, bus) {
    const ctx = this.ctx, gain = ctx.createGain();
    gain.connect(bus);
    if (event.pitch == null) {
      const osc = ctx.createOscillator(), [tone, decay, bright] = PAD_TONES[event.key];
      osc.frequency.setValueAtTime(tone * 1.4, at);
      osc.frequency.exponentialRampToValueAtTime(tone, at + .02);
      gain.gain.setValueAtTime(.5, at);
      gain.gain.exponentialRampToValueAtTime(.001, at + decay);
      const noise = ctx.createBufferSource(), high = ctx.createBiquadFilter(), volume = ctx.createGain();
      noise.buffer = this.noise(); high.type = "highpass"; high.frequency.value = 1500; volume.gain.value = bright;
      noise.connect(high).connect(volume).connect(gain); noise.start(at); noise.stop(at + decay);
      osc.connect(gain); osc.start(at); osc.stop(at + decay + .02);
      return;
    }
    const [wave, attack, decay, partials, cutoff] = TIMBRES[event.timbre || this.timbre] || TIMBRES.piano;
    const filter = ctx.createBiquadFilter();
    filter.frequency.value = cutoff;
    filter.connect(gain);
    const level = event.level ?? (event.role === "fondo" ? .09 : .2);
    const hold = decay || Math.max(event.d / this.speed, attack + .05), end = at + hold;
    gain.gain.setValueAtTime(.0001, at);
    gain.gain.linearRampToValueAtTime(level, at + attack);
    if (decay) gain.gain.exponentialRampToValueAtTime(.001, end);
    else { gain.gain.setValueAtTime(level, end); gain.gain.linearRampToValueAtTime(0, end + .06); }
    for (const [ratio, volume] of [[1, 1], ...partials]) {
      const osc = ctx.createOscillator(), part = ctx.createGain();
      osc.type = wave; part.gain.value = volume;
      osc.frequency.value = 440 * 2 ** ((event.pitch - 69) / 12) * ratio;
      osc.connect(part).connect(filter); osc.start(at); osc.stop(end + .08);
    }
  }

  now() { return this.playing ? Math.max(this.from, this.from + (this.ctx.currentTime - this.startedAt) * this.speed) : this.position; }

  play() {
    const ctx = this.context();
    if (this.position >= this.length) this.position = 0;
    this.from = this.position; this.startedAt = ctx.currentTime + .08;
    this.bus = ctx.createGain(); this.bus.connect(this.out);
    this.next = this.events.findIndex(e => e.t >= this.from - .001);
    if (this.next < 0) this.next = this.events.length;
    this.playing = true;
    this.timer = setInterval(() => this.schedule(), 40);
    this.schedule();
  }

  schedule() {
    const horizon = this.now() + .25 * this.speed;
    while (this.next < this.events.length && this.events[this.next].t < horizon) {
      const event = this.events[this.next++];
      this.sound(event, Math.max(this.startedAt + (event.t - this.from) / this.speed, this.ctx.currentTime), this.bus);
    }
    if (this.now() > this.length + .3) { this.pause(); this.position = 0; this.onend?.(); }
  }

  pause() {
    if (!this.playing) return;
    this.position = Math.min(this.now(), this.length);
    this.playing = false;
    clearInterval(this.timer);
    this.bus.gain.setTargetAtTime(0, this.ctx.currentTime, .02);
    const bus = this.bus; setTimeout(() => bus.disconnect(), 200);
  }

  // Aplica un cambio sin perder el punto de la canción.
  change(update) {
    const was = this.playing;
    this.pause(); update();
    this.position = Math.min(this.position, this.length);
    if (was) this.play();
  }
}
