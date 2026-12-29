// Solid pieces from distance functions: features grow out of each other instead of sitting on top. carve.ts turns one into a mesh. Nothing here needs three.js.
export type Dist = (x: number, y: number, z: number) => number;
export type Tint = (x: number, y: number, z: number) => [number, number, number];
export const smin = (a: number, b: number, k: number) => { const h = k - Math.abs(a - b); return h > 0 ? Math.min(a, b) - h * h / (4 * k) : Math.min(a, b); };
export const smax = (a: number, b: number, k: number) => -smin(-a, -b, k);
export const egg = (x: number, y: number, z: number, a: number, b: number, c: number) => { const k0 = Math.hypot(x / a, y / b, z / c), k1 = Math.hypot(x / (a * a), y / (b * b), z / (c * c)); return k1 < 1e-6 ? -Math.min(a, b, c) : k0 * (k0 - 1) / k1; };
/** a rod with round ends, r0 thick at a and r1 at b */
export const rodd = (x: number, y: number, z: number, ax: number, ay: number, az: number, bx: number, by: number, bz: number, r0: number, r1: number) => { const dx = bx - ax, dy = by - ay, dz = bz - az, px = x - ax, py = y - ay, pz = z - az, h = Math.max(0, Math.min(1, (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz))); return Math.hypot(px - dx * h, py - dy * h, pz - dz * h) - r0 - (r1 - r0) * h; };

/** a colour as the renderer counts it */
export const lin = (hex: string): [number, number, number] => [1, 3, 5].map(i => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; }) as [number, number, number];
