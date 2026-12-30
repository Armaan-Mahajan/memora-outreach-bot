"""The two waves of a ship with a bulb: a sine wave with its crest at the bow, and a second one half a wavelength out of step. What is left is their sum."""
import json, math
from pathlib import Path
G=9.81; V=9.0                                  # m/s, about 17.5 knots: a usual service speed for a big cargo ship
lam=2*math.pi*V*V/G                            # a wave that keeps up with the ship is this long (m)
second=.86                                     # the second wave is a little smaller, so the two cancel almost, not fully
left=1-second
xs=[i/200*3 for i in range(601)]; a=[math.cos(2*math.pi*x) for x in xs]; b=[second*math.cos(2*math.pi*(x+.5)) for x in xs]; s=[p+q for p,q in zip(a,b)]
assert abs(max(s)-left)<1e-6 and max(s)>0      # "almost cancel out": something is left
assert all(q<=1e-9 for p,q in zip(a,b) if p>0) # "where one goes up, the other goes down"
energy=left**2; assert energy<.05              # a wave's energy goes with its height squared
json.dump({'made_up':{'ships':2,'age':90},'wavelength_m':round(lam,1),'second':second,'left':round(left,2),'claims':['at low speed the bulb adds drag, at cruising speed large ships with one use 12 to 15 percent less fuel (Wikipedia: Bulbous bow)','the bulb makes a trough where the bow wave has its crest']},open(Path(__file__).with_name('data.json'),'w'),indent=1); print('ok',round(lam,1))
