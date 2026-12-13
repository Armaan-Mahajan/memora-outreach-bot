// Pure mesh helpers for the kit's 3D layer (three.tsx). No imports, so node can test them (tools/test_mesh3d.mjs).

/** Share one normal between vertices that sit at the same place (a grid's seam), in place. Each twin is turned to agree
 *  with the first before averaging and keeps its own sign after, so a seam where the surface meets itself flipped (a
 *  Möbius strip's join) shades smoothly instead of showing a hard line. pos, nrm: flat xyz arrays of equal length. */
export const weldNormals = (pos: ArrayLike<number>, nrm: { [i: number]: number; length: number }) => {
  const groups = new Map<string, number[]>();
  for (let i = 0; i < pos.length / 3; i++) {
    const key = `${Math.round(pos[3 * i] * 1e6)},${Math.round(pos[3 * i + 1] * 1e6)},${Math.round(pos[3 * i + 2] * 1e6)}`;
    const g = groups.get(key); if (g) g.push(i); else groups.set(key, [i]); }
  for (const g of groups.values()) {
    if (g.length < 2) continue;
    const f = g[0], sum = [0, 0, 0], sign: number[] = [];
    for (const i of g) {
      const d = nrm[3 * i] * nrm[3 * f] + nrm[3 * i + 1] * nrm[3 * f + 1] + nrm[3 * i + 2] * nrm[3 * f + 2];
      const s = d < 0 ? -1 : 1; sign.push(s);
      for (let k = 0; k < 3; k++) sum[k] += s * nrm[3 * i + k]; }
    const l = Math.hypot(sum[0], sum[1], sum[2]); if (l < 1e-12) continue;
    g.forEach((i, j) => { for (let k = 0; k < 3; k++) nrm[3 * i + k] = (sign[j] * sum[k]) / l; }); }
};
