// three.js geometry builders for the kit's 3D layer (three.tsx), kept free of React so node can test them
// (tools/test_geo3d.mjs). Units are world (plane) units.
import * as THREE from 'three';

/** A 2D outline extruded to `depth`, centred on z = 0, with bevelled edges that stay inside the outline. */
export const solidGeometry = (pts: [number, number][], depth: number, bevel: number) => {
  const sh = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
  const b = Math.min(bevel, depth / 3);
  const g = new THREE.ExtrudeGeometry(sh, { depth: depth - 2 * b, bevelEnabled: b > 0, bevelThickness: b, bevelSize: b, bevelOffset: -b,   // bevel grows inward, so the slab keeps its outline
    bevelSegments: 3, curveSegments: 4 });
  g.translate(0, 0, -(depth - 2 * b) / 2); return g; };
