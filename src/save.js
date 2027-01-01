// The ledger: stars and best scores, in localStorage. Works (for one visit) without it too.
const KEY = 'sandbank';
let d = { stars: [], best: [], night: [], marks: {}, last: 0 };
try { d = { ...d, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch {}
const write = () => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };
const AHEAD = 2; // this many unfinished levels may be skipped

export const save = {
  stars: i => d.stars[i] || 0,
  best: i => d.best[i] || 0,
  done: i => !!d.stars[i],
  get count() { return d.stars.filter(Boolean).length; },
  get total() { return d.stars.reduce((a, b) => a + (b || 0), 0); },
  open: i => !!d.stars[i] || i <= save.count + AHEAD,
  // the first level not done yet
  get next() { let i = 0; while (d.stars[i]) i++; return i; },
  get last() { return d.last; },
  win(i, stars, score) {
    const r = { first: !d.stars[i], more: stars > (d.stars[i] || 0), record: score > (d.best[i] || 0) };
    d.stars[i] = Math.max(stars, d.stars[i] || 0); d.best[i] = Math.max(score, d.best[i] || 0); d.last = i; write(); return r;
  },
  nightBest: w => d.night[w] || 0,
  night(w, score) { const record = score > (d.night[w] || 0); if (record) { d.night[w] = score; write(); } return { record }; },
  seen: k => !!d.marks[k], mark(k) { d.marks[k] = 1; write(); },
  // for tests: look at, or replace, everything
  get data() { return d; }, set data(v) { d = { stars: [], best: [], night: [], marks: {}, last: 0, ...v }; write(); },
};
