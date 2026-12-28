"""The pendulum wave, worked out and checked before anything is drawn: twelve balls, each on its own string, let go together from the
same angle. In 16 seconds the first makes exactly 10 swings, the next 11, and so on to 21: then all are back where they began."""
import json, math, os
G, WAIT, FIRST, BALLS, ANGLE = 9.81, 16, 10, 12, 24        # m/s² · seconds until they line up · swings of the slowest · balls · degrees at the start
A = math.radians(ANGLE); wide = 1 + A ** 2 / 16 + 11 * A ** 4 / 3072      # a wide swing takes this much longer than a tiny one
swings = [FIRST + i for i in range(BALLS)]; length = [G * (WAIT / n / wide / 2 / math.pi) ** 2 for n in swings]


def angle(L, t, steps=6000):
    """the real pendulum, step by step (Runge-Kutta): where is it after t seconds?"""
    h = t / steps; f = lambda a: -G / L * math.sin(a); a, w = A, 0.
    for _ in range(steps):
        k1, l1 = w, f(a); k2, l2 = w + h / 2 * l1, f(a + h / 2 * k1); k3, l3 = w + h / 2 * l2, f(a + h / 2 * k2); k4, l4 = w + h * l3, f(a + h * k3)
        a += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4); w += h / 6 * (l1 + 2 * l2 + 2 * l3 + l4)
    return math.degrees(a)


for n, L in zip(swings, length):
    assert abs(angle(L, WAIT) - ANGLE) < .1, 'it is not back after 16 s'
    assert abs(angle(L, WAIT / 2) - (ANGLE if n % 2 == 0 else -ANGLE)) < .1, 'half way every second ball is on the other side'
    for t in (1.3, 5.1, 11.7): assert abs(angle(L, t) - ANGLE * math.cos(2 * math.pi * n * t / WAIT)) < 1.2, 'the scene draws a cosine: it is not close enough'
assert all(a > b for a, b in zip(length, length[1:])), 'a longer string is slower'

UNIT = length[0] / 5.2                                      # the longest string is 5.2 units long in the scene
out = {'wait': WAIT, 'first': FIRST, 'balls': BALLS, 'angle': ANGLE, 'strings': [round(L / UNIT, 5) for L in length],
       'longest_cm': round(length[0] * 100), 'shortest_cm': round(length[-1] * 100)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json'), 'w'), indent=1); print(out)
