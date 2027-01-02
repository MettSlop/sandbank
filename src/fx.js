// Loose sand, dust and treasures flying about, drawn over everything in screen pixels.
export class Fx {
  constructor() {
    const c = this.cv = document.createElement('canvas'); c.id = 'fx';
    c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:40'; document.body.append(c);
    this.ctx = c.getContext('2d'); this.p = []; this.fly = []; this.rain = []; this.size(); addEventListener('resize', () => this.size());
  }
  size() { this.d = Math.min(devicePixelRatio || 1, 2); this.cv.width = innerWidth * this.d; this.cv.height = innerHeight * this.d; }
  add(o) { if (this.p.length < 700) this.p.push(o); }
  spark(x, y, color, s = 1) {
    const a = Math.random() * 6.28, v = (20 + Math.random() * 150) * s;
    this.add({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 70 * s, g: 520, r: .5 + Math.random() * .7, life: .35 + Math.random() * .5, age: 0, color });
  }
  dust(x, y, w, color) {
    for (let i = 0; i < 14; i++) { const k = Math.random() * 2 - 1; this.add({ x: x + k * w / 2, y, vx: k * 70, vy: -Math.random() * 46, g: 60, r: 1 + Math.random() * 1.4, life: .35 + Math.random() * .35, age: 0, color }); }
  }
  // Sand running out of the vault's floor at x,y into a bucket's mouth.
  pour(x, y, m, tones, n) {
    for (let i = Math.min(5, 1 + n / 20); i > 0 && this.rain.length < 900; i--) this.rain.push({ x: x + (Math.random() - .5) * 9, y: y - Math.random() * 6, y0: y, tx: m.x + (Math.random() - .5) * m.w * .5, ty: m.y + 4, x0: x, v: 30 + Math.random() * 50, r: .8 + Math.random() * .7, color: tones[Math.random() * 3 | 0] });
  }
  // An image that sails from a to b on an arc, then calls done. show: first it pops up at a and shines for so many seconds.
  send(img, a, b, size, done, show = 0) { this.fly.push({ img, a, b, size, done, t: 0, show, age: 0 }); }
  // Light bursting out of a treasure
  rays(x, y, r, a, turn) { const c = this.ctx; c.save(); c.translate(x, y); c.rotate(turn); c.globalAlpha = a; c.globalCompositeOperation = 'lighter'; const g = c.createRadialGradient(0, 0, r * .1, 0, 0, r); g.addColorStop(0, '#fff3c4'); g.addColorStop(.35, '#ffc94d99'); g.addColorStop(1, '#ffb02e00'); c.fillStyle = g; c.beginPath(); for (let i = 0; i < 12; i++) { const q = i * Math.PI / 6, w = i % 2 ? .07 : .13, l = i % 2 ? r * .78 : r; c.moveTo(0, 0); c.lineTo(Math.cos(q - w) * l, Math.sin(q - w) * l); c.lineTo(Math.cos(q + w) * l, Math.sin(q + w) * l); } c.fill(); c.beginPath(); c.arc(0, 0, r * .5, 0, 6.3); c.fill(); c.restore(); }
  clear() { this.p.length = this.fly.length = this.rain.length = 0; }
  draw(dt) {
    const c = this.ctx, busy = this.p.length + this.fly.length + this.rain.length; if (!busy && !this.was) return; this.was = busy;
    c.setTransform(this.d, 0, 0, this.d, 0, 0); c.clearRect(0, 0, innerWidth, innerHeight);
    let k = 0; for (const q of this.rain) {
      q.v += 1500 * dt; q.y += q.v * dt; if (q.y >= q.ty) { if (Math.random() < .2) this.spark(q.tx, q.ty, q.color, .3); continue; } this.rain[k++] = q;
      const e = Math.max(0, Math.min(1, (q.y - q.y0) / (q.ty - q.y0 || 1))), f = e * e * (3 - 2 * e); q.px = q.x0 + (q.tx - q.x0) * f + (q.x - q.x0) * (1 - f); c.fillStyle = q.color; c.fillRect(q.px - q.r / 2, q.y, q.r, Math.min(7, 1.5 + q.v * dt * .5));
    } this.rain.length = k;
    let n = 0;
    for (const q of this.p) {
      q.age += dt; if (q.age >= q.life) continue; this.p[n++] = q;
      q.vy += q.g * dt; q.vx *= 1 - 1.2 * dt; q.x += q.vx * dt; q.y += q.vy * dt;
      const k = 1 - q.age / q.life; c.globalAlpha = Math.min(1, k * 1.6); c.fillStyle = q.color;
      const d = q.r * (1 + k); c.fillRect(q.x - d / 2, q.y - d / 2, d, d);
    }
    this.p.length = n; c.globalAlpha = 1;
    this.fly = this.fly.filter(f => {
      if (f.age < f.show) { // look what came out
        if (!f.age) for (let i = 0; i < 60; i++) this.spark(f.a.x, f.a.y, i % 3 ? '#ffd978' : '#fff6dc', 1.5); f.age += dt; const q = Math.min(1, f.age / .22), z = f.size * (1 + .75 * (1 - (1 - q) ** 3) + Math.sin(Math.min(1, f.age / .4) * 3.14) * .25); this.rays(f.a.x, f.a.y, f.size * 2.3 * q, Math.min(1, (f.show - f.age) * 4, q) * .9, f.age * .9);
        if (f.img?.complete && f.img.naturalWidth) { const k = f.img.naturalHeight / f.img.naturalWidth; c.drawImage(f.img, f.a.x - z / 2, f.a.y - z * k / 2, z, z * k); } return true;
      }
      f.t += dt / .75; const t = Math.min(1, f.t), e = t * t * (3 - 2 * t), s = f.size * (f.show ? 1.75 - t * 1.1 : 1 + Math.sin(t * 3.14) * .9 - t * .35);
      const x = f.a.x + (f.b.x - f.a.x) * e, y = f.a.y + (f.b.y - f.a.y) * e - Math.sin(t * 3.14) * 70;
      if (Math.random() < .7) this.spark(x, y, '#ffd978', .3);
      if (f.img?.complete && f.img.naturalWidth) { const k = f.img.naturalHeight / f.img.naturalWidth; c.save(); c.translate(x, y); c.rotate(Math.sin(t * 6.3) * .25); c.drawImage(f.img, -s / 2, -s * k / 2, s, s * k); c.restore(); }
      if (t >= 1) { f.done?.(); return false; } return true;
    });
  }
}
