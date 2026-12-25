# Part 21b: the layer 1 strut at the 45 deg bolt, foot at 22.5 (the mirror image of part 21: in the tree its bolt hole tilts the other way). Same shape as frames12.strut1(45, 22.5) in models/shells/source/led-frames/frames12.py.
# Tree axes, in place from the petal bolt at 135 deg down to the LED ring at 157.5 deg. A flat profile 8 thick: top block (bolt hole, nut pocket from below),
# the bar, a shoulder that sits on the ring and a tongue that goes through the ring's slanted hole. Glued.
import sys, os, importlib, math, json; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
S = json.load(open(os.path.join(FOLDER, 'geo', 'struts.json')))[0]
D = dict(t=8.0, ring_bot=25.0, plate=123.0, nut_w=5.8, nut_h=2.4)
C = dict(t='strut thickness (print height)', ring_bot="LED ring's underside", plate="joint 1 top plate's underside", nut_w='nut pocket across flats')
params('su_', D, C); p = type('p', (), D)
c, occ = component('21b layer 1 strut at 45')
b, u, sF = S['b'], S['u'], S['sF']; n = (-u[1], u[0]); Wp = lambda s, z: (b[0] + s * u[0], b[1] + s * u[1], z)
pl = plane3(c, (b[0], b[1], 0), (u[0], u[1], 0), (0, 0, 1), 'strut plane')
s = sketch(c, pl, 'strut profile'); poly(s, [Wp(*q) for q in S['bar']])
rect_ = lambda s0, s1, z0, z1: poly(s, [Wp(s0, z0), Wp(s1, z0), Wp(s1, z1), Wp(s0, z1)])
rect_(-5, 10, 117, 123); rect_(sF - 7, sF + 7, 30, 34)
body = extrude(c, profiles(s), 'su_t', NEW, 'strut', symmetric=True).bodies.item(0); body.name = 'strut'
s = sketch(c, plane_at(c, 'z', p.ring_bot, 'ring underside'), 'below the ring'); rect(s, -200, -200, 200, 200, p.ring_bot)
extrude(c, s.profiles.item(0), -40, CUT, 'tongue ends at the ring underside')
s = sketch(c, plane_at(c, 'z', p.plate, 'plate underside'), 'above the plate'); rect(s, -200, -200, 200, 200, p.plate)
extrude(c, s.profiles.item(0), 40, CUT, 'nothing above the plate')
s = sketch(c, plane_at(c, 'z', p.plate - 10, 'bolt hole start'), 'bolt hole'); circle(s, b[0], b[1], 1.7, p.plate - 10)
extrude(c, s.profiles.item(0), 30, CUT, 'bolt hole')
s = sketch(c, plane_at(c, 'z', p.plate - 6, 'nut pocket floor'), 'nut pocket'); R = p.nut_w / math.sqrt(3); a = math.atan2(u[1], u[0])
poly(s, [(b[0] + R * math.cos(a + j * math.pi / 3), b[1] + R * math.sin(a + j * math.pi / 3), p.plate - 6) for j in range(6)])
extrude(c, s.profiles.item(0), 'su_nut_h', CUT, 'nut pocket (from below)')
report(c); print(export_step(c, '21b-strut')); print(picture('21b-strut', only=occ)); save('part 21b layer 1 strut at 45')
