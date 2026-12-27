// The same post in the sea twice: plain, and with a beam that dives under water and a glow close to it (tools/test_drawn.mjs).
import { type Draw, type Scene, orbit } from '../../../src/scene';

const cam = orbit({ look: [0, 1.4, 0], size: 9, az: 90, el: 5 });
const post = (g: Draw) => g.pill([-1.5, -1, 0], [-1.5, 5, 0], .3, 'white');
export const scene: Scene = {
  plain: { cam, blur: 1, draw: g => post(g) },
  light: { cam, blur: 1, draw: g => { post(g); g.beam([-1.4, 4, 0], [2.6, -6, 0], .16, 'cream', .9); g.glow([1.6, 1.2, 0], .8, 'cream'); } },
};
