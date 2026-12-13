"""r1-orbit-falling: every number and path the teach part shows is computed here, checked, and written to data.json.

Run: python3 compute.py   (exits non-zero if any claim fails; data.json is only written when all pass)
Newton's cannon from the space station's height (400 km): shots fired sideways at 3, 5 and 6.5 km/s curve down and land,
further round each time; at the circular-orbit speed (7.7 km/s, "about eight kilometres a second") the ball falls as fast as
the ground curves away, and never lands. Plane units: the Earth's radius is 1, its centre the origin, the cannon straight up.
"""
import json, math, os, sys

GM = 398600.4418          # km^3/s^2, Earth (WGS 84)
R = 6371.0                # km, mean radius
H = 400.0                 # km, the space station's height (ISS ≈ 400–420 km)
r0 = R + H
g0 = GM / R ** 2 * 1000   # m/s^2 at the surface
gH = GM / r0 ** 2 * 1000  # m/s^2 at the station
v_c = math.sqrt(GM / r0)  # km/s, circular orbit at r0
T_orbit = 2 * math.pi * r0 / v_c / 60   # minutes


def fly(v, dt=1.0):
    """fired horizontally (+x) from (0, r0): RK4 under gravity, until it hits the ground or goes once round"""
    s = [0.0, r0, v, 0.0]
    def f(s):
        x, y, vx, vy = s; r3 = (x * x + y * y) ** 1.5
        return [vx, vy, -GM * x / r3, -GM * y / r3]
    pts, ang, t = [(0.0, r0)], 0.0, 0.0
    while True:
        k1 = f(s); k2 = f([a + dt / 2 * b for a, b in zip(s, k1)]); k3 = f([a + dt / 2 * b for a, b in zip(s, k2)]); k4 = f([a + dt * b for a, b in zip(s, k3)])
        s = [a + dt / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(s, k1, k2, k3, k4)]; t += dt
        ang = math.atan2(s[0], s[1]) % (2 * math.pi)       # clockwise from straight up
        pts.append((s[0], s[1]))
        if math.hypot(s[0], s[1]) <= R: return pts, True, t, ang
        if t > 120 and ang < 0.02: return pts, False, t, 2 * math.pi
        if t > 20000: sys.exit('runaway')


claims, shots = [], []
def claim(ok, what):
    claims.append(what)
    if not ok: sys.exit(f'CLAIM FAILS: {what}')

claim(round(gH / g0 * 100, -1) == 90, f'gravity at 400 km is about 90% of the surface value ({gH / g0:.1%})')
claim(round(gH, 1) == 8.7, f'g at 400 km rounds to 8.7 m/s² ({gH:.3f})')
claim(round(v_c) == 8, f'orbital speed at 400 km is about 8 km/s ({v_c:.2f})')
for v in (3.0, 5.0, 6.5, v_c):
    pts, lands, t, ang = fly(v)
    shots.append({'v': round(v, 2), 'lands': lands, 'range_km': round(ang * R), 'flight_s': round(t),
                  # every 2nd point, in Earth radii: what the scene draws
                  'path': [[round(x / R, 4), round(y / R, 4), 0] for x, y in pts[::max(1, len(pts) // 140)]]})
for a, b in zip(shots, shots[1:3]):
    claim(a['lands'] and b['lands'] and b['range_km'] > a['range_km'], f'{b["v"]} km/s lands further round than {a["v"]} km/s')
o = shots[-1]
claim(not o['lands'], 'at orbital speed the ball never lands (it goes all the way round)')
rs = [math.hypot(p[0], p[1]) for p in o['path']]
claim(max(rs) - min(rs) < 0.001 * r0 / R, 'and it stays at the same height: the orbit is a circle')
claim(88 <= T_orbit <= 95, f'one lap takes about an hour and a half ({T_orbit:.0f} min)')

data = {'g_ratio_pct': 90, 'g_ratio_exact': round(gH / g0, 4), 'g_station': 8.7, 'g_surface': round(g0, 2), 'v_orbit_kms': 8,
        'v_orbit_exact': round(v_c, 2), 'height_km': int(H), 'r0': round(r0 / R, 4), 'lap_min': round(T_orbit),
        'shots': shots, 'labels': {'v': [f'{s["v"]:g} km/s' if i < 3 else f'{s["v"]:.1f} km/s' for i, s in enumerate(shots)],
                                   'g': '8.7 m/s²', 'pct': '90%', 'height': '400 km'}, 'claims': claims}
json.dump(data, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json'), 'w'))
print('\n'.join('  ok  ' + c for c in claims))
