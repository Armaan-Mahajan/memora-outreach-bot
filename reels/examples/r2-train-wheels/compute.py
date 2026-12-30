"""How a pair of wheels steers itself. A real one first: does it only slide a few millimeters in a gentle bend, so that the rims don't touch? Then the model of the
pictures, with a stronger cone: the bend in which it rolls without slipping."""
import json
r, half, cone, rim = .46, .75, 1 / 20, .009             # m: wheel radius, half the distance between the rails' middles, how much narrower per meter outwards, room before the rim touches
def slide(R): return r * half / (cone * R)              # from (r + cone d) / (r - cone d) = (R + half) / (R - half)
real = slide(1000); assert 0 < real < rim               # a bend with a radius of 1 km: "slides a little"
R0, H, C, D = 1.6, 2.4, .34, .42                        # the model: wheel radius, half track, cone, how far it slides
wide, narrow = R0 + C * D, R0 - C * D; bend = H * (wide + narrow) / (wide - narrow)
assert abs(wide / narrow - (bend + H) / (bend - H)) < 1e-9 and wide > narrow          # the right wheel goes exactly as much further as its rail is longer
json.dump({'real_slide_mm': round(real * 1000, 1), 'R0': R0, 'half': H, 'cone': C, 'slide': D, 'bend': round(bend, 3), 'wide': round(wide, 4), 'narrow': round(narrow, 4),
           'claims': ['both wheels of a railway axle are fixed to it and turn together', 'the running surface of a wheel is slightly cone-shaped, wider on the inner side (Wikipedia: Train wheel; Feynman, Fun to Imagine)', 'in a gentle bend the wheels move outwards, so the outer one rolls on a larger circle; the rims only touch in tight bends']}, open('data.json', 'w'), indent=1)
