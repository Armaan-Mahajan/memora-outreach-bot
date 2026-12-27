"""Why astronauts float, worked out: how strong gravity still is at the space station, and what happens to a ball thrown
sideways from a very tall mountain, faster and faster. In the paths the Earth has radius 1 and pulls with strength 1 at its surface."""
import json, math, os
EARTH, UP = 6371, 400                                # km: the Earth's radius, the space station's height
share = (EARTH / (EARTH + UP)) ** 2; percent = round(100 * share / 10) * 10
assert abs(100 * share - percent) < 2, share         # 88.5: "about ninety percent"

TOP = 1.2                                            # the mountain, drawn far too tall
round_it = math.sqrt(1 / TOP)                        # the speed that keeps a ball at the same height


def throw(speed, dt=.0005):
    """→ ([x, y] of the ball at even moments until it lands or is back at the mountain, whether it landed)"""
    x, y, vx, vy = 0., TOP, speed, 0.; path, t, turned = [[x, y]], 0, 0.
    a = lambda x, y: (-x / (x * x + y * y) ** 1.5, -y / (x * x + y * y) ** 1.5)
    while True:
        ax, ay = a(x, y); vx += ax * dt / 2; vy += ay * dt / 2; nx, ny = x + vx * dt, y + vy * dt; turned += math.atan2(nx * y - ny * x, nx * x + ny * y); x, y = nx, ny; ax, ay = a(x, y); vx += ax * dt / 2; vy += ay * dt / 2; t += 1
        if t % 60 == 0: path.append([x, y])
        if x * x + y * y <= 1: return path + [[x, y]], True
        if turned >= 2 * math.pi: return path + [[x, y]], False


slow, fast, full = throw(.62 * round_it), throw(.86 * round_it), throw(round_it); far = lambda p: math.degrees(math.atan2(*p[0][-1])) % 360
assert slow[1] and fast[1] and not full[1] and 20 < far(slow) < far(fast) < 180, (far(slow), far(fast))
assert max(abs(math.hypot(*q) - TOP) for q in full[0]) < 1e-3, 'the ball that goes round has to stay at its height'
r = lambda p: [[round(v, 4) for v in q] for q in p[0]]
out = {'percent': percent, 'height_km': UP, 'top': TOP, 'slow': r(slow), 'fast': r(fast), 'round': r(full)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json'), 'w')); print({k: v if isinstance(v, (int, float)) else len(v) for k, v in out.items()}, f'{100 * share:.1f} %', f'{far(slow):.0f} and {far(fast):.0f} degrees')
