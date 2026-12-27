// Why astronauts float: gravity still pulls up there, and they fall round the Earth. compute.py worked out the ball's paths
// (data.json: x to the side, y up, in Earth radii, a point every few moments from the throw to the landing).
import { type Draw, type Frame, type Scene, type V3, add, astronaut, io, lerp, mountain, noise, orbit, out3, person, polar, prog, smooth, station } from '../../scene';
import data from './data.json';

/** the astronaut turned about their own middle, drifting a little */
const float = (g: Draw, at: V3, T: number, turn: Frame['turn'], size = 1, pose: Parameters<typeof astronaut>[2] = {}) => g.group({ at: add(at, [0, .25 * noise(3, T * .8) * size, 0]), size, turn }, () => astronaut(g, { at: [0, -3.4, 0] }, { arms: [38 + 14 * noise(1, T), 66 + 16 * noise(2, T)], legs: [22 + 10 * noise(4, T), -6 + 10 * noise(5, T)], ...pose }));
/** the big Earth below: its surface passes by, the way it does under the station */
const below = (g: Draw, T: number, at: V3 = [0, -27, -9], r = 24) => g.planet('earth', at, r, { spin: 40 + T * 5, tilt: 62, sun: [.5, .75, .6] });

// ---- the small Earth with a mountain far too tall on top, and balls thrown from it
const E = 2.35, way = (path: number[][], k: number): V3 => { const n = k * (path.length - 1), i = Math.min(path.length - 2, Math.floor(n)); return [lerp(path[i][0], path[i + 1][0], n - i) * E, lerp(path[i][1], path[i + 1][1], n - i) * E, 0]; };
const globe = (g: Draw, T: number) => { g.planet('earth', [0, 0, 0], E, { spin: 150 + T * 4, sun: [.4, .6, .8] }); const h = data.top * E; g.turned([[.5, E - .09], [.3, E + .12], [.13, h - .1], [.06, h - .04], [0, h - .03]], 'stone'); g.turned([[.17, h - .16], [.13, h - .1], [.06, h - .035], [0, h - .025]], 'matte white'); };
/** a ball on its path, k from 0 (thrown) to 1 (landed), with the way it came */
const ball = (g: Draw, path: number[][], k: number, color = 'red', from = 0) => { if (k <= 0) return; const n = Math.max(2, Math.round((k - from) * 90)); g.tube(Array.from({ length: n + 1 }, (_, i) => way(path, lerp(from, k, i / n))), .026, `glow ${color}`); g.ball(way(path, k), .12, `plastic ${color}`); g.glow(way(path, k), .4, color, .5); };

export const scene: Scene = {
  drift: { cam: orbit({ look: [[.4, .5, 0], [0, .75, 0]], size: [6.9, 5.9], az: [34, 62], el: [9, 3], fov: 42, roll: [-7, 0] }), draw: (g, s) => { below(g, s.T); float(g, [0, 0, 0], s.T, [['z', -16 + 16 * s.k], ['x', 10 - 12 * s.k], ['y', 14]]); } },
  visor: { cam: orbit({ look: [[.2, 1.5, 0], [.2, 1.9, 0]], size: [4.2, 2.9], az: [6, 34], el: [-6, 2], fov: 36, roll: [6, -3] }), draw: (g, s) => { below(g, s.T, [-20, -22, -6], 24); float(g, [0, 0, 0], s.T, [['z', -4 + 8 * s.k], ['x', -6]]); } },
  // the guess: arrows of gravity that end a little above the ground
  edge: { cam: orbit({ look: [[0, .9, 0], [0, .7, 0]], size: [5.6, 6.7], az: [76, 98], el: [10, 5] }),
    draw: (g, s) => { g.planet('earth', [0, 0, 0], E, { spin: 60 + s.T * 6, sun: [.4, .6, .8] }); const k = s.on('gravity', .7), x = s.on('stops', .35); g.ball([0, 0, 0], E * 1.42, { mat: 'glass', color: 'sky', opacity: .1 * k + .1 * x });
      for (let i = 0; i < 16; i++) { const q = out3(prog(k, i / 40, .6 + i / 40)), d = polar(i * 22.5 + 11, 1), p = (r: number): V3 => [d[0] * r, d[2] * r, 0], beat = .06 * Math.sin(s.T * 9 + i); if (q > .05) g.arrow(p(E * 1.4), p(E * lerp(1.36, 1.1, q) + beat), .06, x > 0 ? 'glow red' : 'glow amber'); } float(g, polar(-58, E * 1.86).map((v, i, a) => i === 1 ? -a[2] : i === 2 ? .4 : v) as V3, s.T, [['z', 25 + 30 * s.k], ['y', -60]], .2); } },
  // the truth: the pull is still there
  pull: { cam: orbit({ look: [[0, .4, 0], [0, -.4, 0]], size: [6.4, 7.4], az: [30, 58], el: [14, 8], fov: 40 }),
    draw: (g, s) => { below(g, s.T, [0, -28.5, -6], 24); station(g, { at: [.1, 1.35, 0], turn: [['x', 54 + 2 * noise(6, s.T)], ['y', 34 + 6 * s.k]], size: .5 }); const k = s.on('still', .5), n = s.on('ninety', .3); if (k > 0) g.arrow([-1.75, .2, .4], [-1.75, lerp(.1, -3.1, k), .4], .17, 'glow amber'); if (n > 0) g.label(`${data.percent}%`, [-1.4, -1.75, .4], { side: 'right', gap: 24, size: 96, k: n, color: '#ffd84a', sub: 'of the pull on the ground' }); } },
  // the app window stands in front of this one
  behind: { cam: orbit({ look: [[-1, .4, 0], [1, .2, 0]], size: [7.4, 6.8], az: [96, 70], el: [6, 12], fov: 42 }), draw: (g, s) => { below(g, s.T); station(g, { at: [0, 3, -2], turn: [['x', 58], ['y', 6 + 10 * s.k]], size: .6 }); float(g, [.6, -2.5, 1], s.T, [['z', 20 + 40 * s.k], ['y', 40]], .42); } },
  // a ball thrown from a mountain
  peak: { cam: orbit({ look: [[-.1, 4.9, 0], [1.1, 3.5, 0]], size: [3.6, 7.6], az: [104, 84], el: [4, 7], fov: 40 }), blur: 2,
    draw: (g, s) => { mountain(g, { turn: [['y', 40]] }, { h: 4.36, r: 3.9 }); const t = s.said('throw'), wind = smooth(prog(t, -.5, -.05)), go = out3(prog(t, .02, .22)); person(g, { at: [-.05, 4.36, 0], size: .2 }, { shirt: 'blue', arms: [10, lerp(lerp(20, -130, wind), 110, go)], legs: [-12, 14] });
      const u = Math.max(0, t - .1) * 1.05, p = (q: number): V3 => [.2 + 2.6 * q, 5.55 + .7 * q - 2.35 * q * q, 0], end = 1.72; if (t < .1) { const a = lerp(-130, 110, go) * Math.PI / 180; if (wind > 0) g.ball([-.05 + .42 * Math.sin(a), 5.3 - .42 * Math.cos(a), .17], .09, 'plastic red'); } else { const q = Math.min(u, end); g.tube(Array.from({ length: 25 }, (_, i) => p(q * i / 24)), .025, 'glow red'); g.ball(p(q), .12, 'plastic red'); } } },
  // faster throws land further away
  further: { cam: orbit({ look: [[.5, 1.7, 0], [.5, .8, 0]], size: [3.6, 5.8], az: [94, 86], el: [6, 5] }), draw: (g, s) => { globe(g, s.T); ball(g, data.slow, prog(s.k, .03, .42), 'amber'); ball(g, data.fast, prog(s.k, .46, .92), 'orange'); } },
  // fast enough, and the ground curves away as quickly as the ball falls
  loop: { cam: orbit({ look: [0, 0, 0], size: [5.8, 6.7], az: [78, 104], el: [4, 14] }), draw: (g, s) => { globe(g, s.T); ball(g, data.slow, 1, 'amber'); ball(g, data.fast, 1, 'orange'); ball(g, data.round, io(prog(s.t, .02, s.dur - .15)) * .97 + .03, 'red'); } },
  // the astronaut and the ball fall side by side
  same: { cam: orbit({ look: [[.4, .5, 0], [.7, 0, 0]], size: [7.4, 6.6], az: [58, 84], el: [12, 5], fov: 42 }),
    draw: (g, s) => { below(g, s.T * 2.2, [0, -27.5, -7], 24); float(g, [-.9, .2, 0], s.T, [['z', -22 + 10 * s.k], ['y', 25]], .82); const b: V3 = [2.7, .7 + .2 * noise(9, s.T), .4]; g.ball(b, .55, 'plastic red'); const k = out3(prog(s.t, .45, .9)); for (const [x, y] of [[-.9, -3], [2.7, -.2]]) if (k > 0) g.arrow([x, y, .4], [x, y - 1.6 * k, .4], .12, 'glow amber'); } },
  both: { cam: orbit({ look: [0, 0, 0], size: [6, 7], az: [70, 96], el: [6, 16] }),
    draw: (g, s) => { g.planet('earth', [0, 0, 0], E, { spin: 150 + s.T * 6, sun: [.4, .6, .8] }); const turn = 40 + 95 * s.t, r = E * 1.36, on = (deg: number): V3 => { const p = polar(deg, r); return [p[0], -p[2], 0]; }; g.tube(Array.from({ length: 61 }, (_, i) => on(turn - 9 - i * 2.6)), .03, 'glow amber'); g.tube(Array.from({ length: 41 }, (_, i) => on(turn + 32 - i * .85)), .026, 'glow red'); const a = on(turn), b = on(turn + 34); float(g, a, s.T, [['z', -turn - 60], ['y', 20]], .24); g.ball(b, .17, 'plastic red'); g.glow(b, .5, 'red', .5); } },
};
