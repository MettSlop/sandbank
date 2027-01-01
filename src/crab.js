// Pinch on the ledge: plays the sprite sheets from assets/crab.
const DIR = 'assets/crab/';
export class Crab {
  constructor(canvas) {
    this.cv = canvas; this.ctx = canvas.getContext('2d'); this.sheets = {}; this.now = 'idle'; this.t = 0; this.last = -1; this.base = 'idle';
    this.ready = fetch(DIR + 'crab.json').then(r => r.json()).then(async j => {
      this.info = j; canvas.width = j.w; canvas.height = j.h;
      const load = async k => { const im = new Image(); im.src = DIR + j.anims[k].file; await im.decode(); this.sheets[k] = im; };
      await load('idle'); Object.keys(j.anims).filter(k => k !== 'idle').forEach(k => load(k).catch(() => {}));
    }).catch(() => {});
  }
  // What he does when nothing special is going on: 'idle' or 'worry'.
  mood(name) { if (this.base === name) return; const was = this.base; this.base = name; if (this.now === was || this.now === 'idle') this.play(name); }
  play(name) { if (!this.sheets[name]) return; this.now = name; this.t = 0; this.last = -1; }
  tick(dt) {
    const im = this.sheets[this.now], a = this.info?.anims[this.now]; if (!im) return;
    this.t += dt; let f = Math.floor(this.t * a.fps);
    const rest = this.sheets[this.base] ? this.base : 'idle', from = a.from || 0; // from: where the loop starts, after a lead-in
    if (f >= a.frames) { if (this.now !== rest) { this.play(rest); return; } f = from + (f - from) % (a.frames - from); }
    if (f === this.last) return; this.last = f;
    const { w, h } = this.info; this.ctx.clearRect(0, 0, w, h); this.ctx.drawImage(im, (f % a.cols) * w, Math.floor(f / a.cols) * h, w, h, 0, 0, w, h);
  }
}
