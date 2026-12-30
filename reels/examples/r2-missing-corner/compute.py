"""One real equation behind every picture: its blocks have the right sizes, its curve crosses the axis at its two answers."""
import json, math
from fractions import Fraction as F
from pathlib import Path

a, b, c = F(5), F(16), F(-93)                              # 5x² + 16x − 93 = 0
strip = b / a; half = strip / 2; inside = b * b - 4 * a * c; claims = []


def claim(text, true):
    assert true, text
    claims.append(text)


root = F(math.isqrt(int(inside))); x = (-b + root) / (2 * a); other = (-b - root) / (2 * a)
claim('the formula gives two numbers, and both solve the equation', root * root == inside and all(a * q * q + b * q + c == 0 for q in (x, other)) and x != other)
claim('dividing by the first letter and moving the last part across keeps both answers', all(q * q + strip * q == -c / a for q in (x, other)))
claim('the square and the two halves of the strip cover as much as x squared and the whole strip', x * x + 2 * half * x == x * x + strip * x)
claim('the missing corner is a square whose sides are half the width of the strip', (x + half) ** 2 - (x * x + strip * x) == half * half)
claim('with the corner added, the left side is one full square', x * x + strip * x + half * half == (x + half) ** 2)
claim('the right side fits into one fraction', -c / a + half * half == inside / (4 * a * a))
claim('the square root can be plus or minus: both give an answer', (x + half) ** 2 == inside / (4 * a * a) == (other + half) ** 2)
for A in range(-6, 7):                                     # not only for this one
    for B in range(-6, 7):
        for C in range(-6, 7):
            if A: assert (F(B, 2 * A)) ** 2 - F(C, A) == F(B * B - 4 * A * C, 4 * A * A)
claim('the same steps work for every a that is not zero', True)

middle = (x + other) / 2; lowest = a * middle ** 2 + b * middle + c
json.dump({'x': float(x), 'other': float(other), 'strip': float(strip), 'half': float(half), 'share': .5, 'middle': float(middle), 'reach': float(x - middle), 'deep': float(-lowest), 'claims': claims}, open(Path(__file__).parent / 'data.json', 'w'), indent=1)
print('\n'.join(claims))
