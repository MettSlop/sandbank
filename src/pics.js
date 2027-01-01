// Sand pictures: assets/pics/<world>.json, packed as base64 pairs of (value, run length).
import { GW, PH } from './data.js';
export function unpack(rle) {
  const b = typeof atob === 'function' ? Uint8Array.from(atob(rle), c => c.charCodeAt(0)) : Buffer.from(rle, 'base64'), out = new Uint8Array(GW * PH); let k = 0;
  for (let i = 0; i < b.length; i += 2) { out.fill(b[i], k, k + b[i + 1]); k += b[i + 1]; } return out;
}
const got = {};
export const loadPics = world => got[world] ??= fetch(`assets/pics/${world}.json`).then(r => r.json()).catch(e => { delete got[world]; throw e; });
