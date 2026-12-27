"""The twisted tower, worked out and checked before anything is drawn: straight sticks between two rings, the top ring turned.
Lengths in the scene's units; one unit is 2.5 cm on the desk's mat."""
import json, math, os
R, HALF, STICKS, CM = 1.8868, 3.0, 20, 2.5           # ring radius and half the finished height, with a waist of 1; sticks; cm a unit
END = 2 * math.acos(1 / R)                           # how far the top ring ends up turned
LONG = math.hypot(2 * HALF, 2 * R * math.sin(END / 2))
rise = lambda a: math.sqrt(LONG ** 2 - (2 * R * math.sin(a / 2)) ** 2)      # a stick keeps its length, so the rings come closer


def stick(i, a):
    b = 2 * math.pi * i / STICKS
    return (R * math.cos(b), 0, R * math.sin(b)), (R * math.cos(b + a), rise(a), R * math.sin(b + a))


mix = lambda p, q, k: tuple(x + (y - x) * k for x, y in zip(p, q)); axis = lambda p: math.hypot(p[0], p[2])
for step in range(21):                               # all the way through the turn
    a = END * step / 20
    for i in range(STICKS):
        p, q = stick(i, a); assert abs(math.dist(p, q) - LONG) < 1e-9, 'a stick changed its length'
        near = min(range(101), key=lambda k: axis(mix(p, q, k / 100))); assert a < 1e-9 or near == 50, 'the closest point is not the middle'
        assert abs(axis(mix(p, q, .5)) - R * math.cos(a / 2)) < 1e-9
for i in range(STICKS):                              # finished: every point of every stick is on x² + z² = 1 + (y/c)², a hyperboloid
    p, q = stick(i, END); c = HALF / math.sqrt(R * R - 1)
    for k in range(101): x = mix(p, q, k / 100); assert abs(axis(x) ** 2 - ((x[1] - HALF) / c) ** 2 - 1) < 1e-9
assert abs(rise(END) - 2 * HALF) < 1e-9

out = {'rings': 2, 'ring': R, 'half': HALF, 'sticks': STICKS, 'turn': round(math.degrees(END), 6), 'long': LONG,
       'ring_cm': round(R * CM, 1), 'waist_cm': round(CM, 1), 'stick_cm': round(LONG * CM)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json'), 'w'), indent=1); print(out)
