// Turns a distance function into a mesh.
import * as THREE from 'three';
import type { Dist, Tint } from './sculpt.ts';
export const carve = (d: Dist, tint: Tint, lo: [number, number, number], hi: [number, number, number], h: number): THREE.BufferGeometry => {
  const B = 4, nb = [0, 1, 2].map(i => Math.ceil((hi[i] - lo[i]) / (h * B))), n = nb.map(q => q * B), X = n[0] + 1, Y = n[1] + 1, at = (i: number, j: number, k: number) => i + X * (j + Y * k), V = new Float32Array(X * Y * (n[2] + 1)).fill(NaN), id = new Int32Array(V.length).fill(-1);
  const val = (i: number, j: number, k: number) => { const q = at(i, j, k); let v = V[q]; if (v !== v) V[q] = v = d(lo[0] + i * h, lo[1] + j * h, lo[2] + k * h); return v; };
  const P: number[] = [], N: number[] = [], C: number[] = [], I: number[] = [], live: number[] = [], reach = h * B * 1.75;
  for (let c = 0; c < nb[2]; c++) for (let b = 0; b < nb[1]; b++) for (let a = 0; a < nb[0]; a++) if (Math.abs(d(lo[0] + (a + .5) * B * h, lo[1] + (b + .5) * B * h, lo[2] + (c + .5) * B * h)) < reach) live.push(a, b, c);
  const v = new Float64Array(8), cells: number[] = [];
  for (let q = 0; q < live.length; q += 3) for (let k = live[q + 2] * B; k < (live[q + 2] + 1) * B; k++) for (let j = live[q + 1] * B; j < (live[q + 1] + 1) * B; j++) for (let i = live[q] * B; i < (live[q] + 1) * B; i++) {
    let m = 0; for (let e = 0; e < 8; e++) { v[e] = val(i + (e & 1), j + (e >> 1 & 1), k + (e >> 2)); if (v[e] < 0) m |= 1 << e; } if (m === 0 || m === 255) continue;
    let sx = 0, sy = 0, sz = 0, s = 0; for (let e = 0; e < 8; e++) for (let b = 1; b < 8; b <<= 1) { const f = e | b; if (f === e || (m >> e & 1) === (m >> f & 1)) continue; const t = v[e] / (v[e] - v[f]); sx += (e & 1) + (b === 1 ? t : 0); sy += (e >> 1 & 1) + (b === 2 ? t : 0); sz += (e >> 2) + (b === 4 ? t : 0); s++; }
    const x = lo[0] + (i + sx / s) * h, y = lo[1] + (j + sy / s) * h, z = lo[2] + (k + sz / s) * h, w = h * .45, p1 = d(x + w, y - w, z - w), p2 = d(x - w, y - w, z + w), p3 = d(x - w, y + w, z - w), p4 = d(x + w, y + w, z + w); let nx = p1 - p2 - p3 + p4, ny = -p1 - p2 + p3 + p4, nz = -p1 + p2 - p3 + p4; const l = Math.hypot(nx, ny, nz) || 1;
    id[at(i, j, k)] = P.length / 3; P.push(x, y, z); N.push(nx / l, ny / l, nz / l); C.push(...tint(x, y, z)); cells.push(i, j, k); }
  const quad = (a: number, b: number, c: number, e: number, flip: boolean) => { if (a < 0 || b < 0 || c < 0 || e < 0) return; flip ? I.push(a, c, b, a, e, c) : I.push(a, b, c, a, c, e); };
  for (let q = 0; q < cells.length; q += 3) { const [i, j, k] = [cells[q], cells[q + 1], cells[q + 2]], s = val(i, j, k) < 0;
    if (j && k && val(i + 1, j, k) < 0 !== s) quad(id[at(i, j - 1, k - 1)], id[at(i, j, k - 1)], id[at(i, j, k)], id[at(i, j - 1, k)], !s);
    if (i && k && val(i, j + 1, k) < 0 !== s) quad(id[at(i - 1, j, k - 1)], id[at(i - 1, j, k)], id[at(i, j, k)], id[at(i, j, k - 1)], !s);
    if (i && j && val(i, j, k + 1) < 0 !== s) quad(id[at(i - 1, j - 1, k)], id[at(i, j - 1, k)], id[at(i, j, k)], id[at(i - 1, j, k)], !s); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); return g; };
