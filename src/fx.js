// Loose sand, dust and treasures flying about, drawn over everything in screen pixels.
export class Fx {
  constructor() {
    const c = this.cv = document.createElement('canvas'); c.id = 'fx';
    c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:40'; document.body.append(c);
    this.ctx = c.getContext('2d'); this.p = []; this.fly = []; this.size(); addEventListener('resize', () => this.size());
  }
  size() { this.d = Math.min(devicePixelRatio || 1, 2); this.cv.width = innerWidth * this.d; this.cv.height = innerHeight * this.d; }
  add(o) { if (this.p.length < 700) this.p.push(o); }
  spark(x, y, color, s = 1) {
    const a = Math.random() * 6.28, v = (40 + Math.random() * 190) * s;
    this.add({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 90 * s, g: 420, r: 1 + Math.random() * 1.8, life: .5 + Math.random() * .6, age: 0, color, glow: Math.random() < .35 });
  }
  dust(x, y, w, color) {
    for (let i = 0; i < 14; i++) { const k = Math.random() * 2 - 1; this.add({ x: x + k * w / 2, y, vx: k * 70, vy: -Math.random() * 46, g: 60, r: 1 + Math.random() * 1.4, life: .35 + Math.random() * .35, age: 0, color }); }
  }
  // An image that sails from a to b on an arc, then calls done.
  send(img, a, b, size, done) { this.fly.push({ img, a, b, size, done, t: 0 }); }
  clear() { this.p.length = 0; this.fly.length = 0; }
  draw(dt) {
    const c = this.ctx, busy = this.p.length + this.fly.length; if (!busy && !this.was) return; this.was = busy;
    c.setTransform(this.d, 0, 0, this.d, 0, 0); c.clearRect(0, 0, innerWidth, innerHeight);
    let n = 0;
    for (const q of this.p) {
      q.age += dt; if (q.age >= q.life) continue; this.p[n++] = q;
      q.vy += q.g * dt; q.vx *= 1 - 1.2 * dt; q.x += q.vx * dt; q.y += q.vy * dt;
      const k = 1 - q.age / q.life; c.globalAlpha = Math.min(1, k * 1.6); c.fillStyle = q.color;
      if (q.glow) { c.globalCompositeOperation = 'lighter'; c.globalAlpha *= .35; c.beginPath(); c.arc(q.x, q.y, q.r * 3.2, 0, 6.3); c.fill(); c.globalCompositeOperation = 'source-over'; c.globalAlpha = k; c.fillStyle = '#fff'; }
      c.beginPath(); c.arc(q.x, q.y, q.r * (.5 + k * .5), 0, 6.3); c.fill();
    }
    this.p.length = n; c.globalAlpha = 1;
    this.fly = this.fly.filter(f => {
      f.t += dt / .75; const t = Math.min(1, f.t), e = t * t * (3 - 2 * t), s = f.size * (1 + Math.sin(t * 3.14) * .9 - t * .35);
      const x = f.a.x + (f.b.x - f.a.x) * e, y = f.a.y + (f.b.y - f.a.y) * e - Math.sin(t * 3.14) * 70;
      if (Math.random() < .7) this.spark(x, y, '#ffd978', .3);
      if (f.img?.complete && f.img.naturalWidth) { const k = f.img.naturalHeight / f.img.naturalWidth; c.save(); c.translate(x, y); c.rotate(Math.sin(t * 6.3) * .25); c.drawImage(f.img, -s / 2, -s * k / 2, s, s * k); c.restore(); }
      if (t >= 1) { f.done?.(); return false; } return true;
    });
  }
}
