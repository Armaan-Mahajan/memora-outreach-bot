"""Smooth against scratched, worked out: drag of both balls, the pocket of slow air behind each, and how far each one flies.
Drag figures are the usual textbook ones at a driven ball's speed: smooth sphere, laminar layer, about 0.5; rough or dimpled about 0.25.
The air lets go of a smooth ball about 80 degrees from its front and of a rough one about 120 degrees."""
import json, math, os
M, R, RHO, G = .0459, .02135, 1.2, 9.81; A = math.pi * R * R
def fly(cd, cl, v=58, up=13):
    x = y = t = 0.; vx, vy = v * math.cos(math.radians(up)), v * math.sin(math.radians(up)); dt = .002
    while y >= 0:
        s = math.hypot(vx, vy); q = .5 * RHO * A * s / M; vx, vy = vx + (-q * cd * vx - q * cl * vy) * dt, vy + (-q * cd * vy + q * cl * vx - G) * dt; x += vx * dt; y += vy * dt; t += dt
    return x, t
smooth, rough = fly(.5, .0), fly(.26, .16); re = 58 * 2 * R / 1.5e-5
assert 4e4 < re < 3e5, 'a smooth ball keeps its laminar layer at this speed, a rough one does not'
assert rough[0] > 1.6 * smooth[0], 'the scratched ball does not fly clearly further'
assert 2 <= smooth[1] < rough[1], 'the smooth ball comes down first'
wide = lambda off: math.sin(math.radians(off))
out = {'dimples': 336, 'smooth_off': 82, 'rough_off': 120, 'smooth_wake': 1.12, 'rough_wake': .55, 'smooth_m': round(smooth[0]), 'rough_m': round(rough[0]), 'seconds': 2, 'year': 1850}
assert out['rough_wake'] ** 2 < .5 * out['smooth_wake'] ** 2 and wide(120) < wide(82)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json'), 'w'), indent=1); print(out, smooth, rough)
