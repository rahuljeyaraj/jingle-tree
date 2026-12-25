# Part 25: the round base (no pot). Same shape as base_plate.plate('round', tape_pads.spoke_pads()) in models/base/source.
# z=0 on the table: 3 mm top at z 9..12, ribs under every spoke and round the edge, 8 tape pads under the spokes, 3 M3 bolts up into the stem.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(side=215.0, skin=3.0, ph=12.0, frame=10.0, spoke=10.0, rib=2.4, hub_r=44.0, hole_r=15.0, bolt_r=31.0, round=8.0, cb=3.5,
         boss_r=6.0, bolt_d=3.4, head_d=6.4, tape_w=12.0, pad_r0=56.0, pad_r1=106.5)
C = dict(side='across (K1C bed is 220)', skin='top thickness', ph='height with the ribs', frame='outer frame width', spoke='spoke width', rib='rib width',
         hub_r='hub under the stem', hole_r='wire hole in the middle', bolt_r='stem bolts from the centre', round='cutout corner radius', cb='bolt heads sunk this far',
         tape_w='tape pad width', pad_r0='tape pads start', pad_r1='tape pads end')
params('bb_', D, C); p = type('p', (), D)
c, occ = component('25 round base')
R = p.side / 2; zt = p.ph - p.skin; A = lambda r: math.pi * r * r

s = sketch(c, c.xYConstructionPlane, 'top outline')
circle(s, 0, 0, R); circle(s, 0, 0, p.hole_r)
top = extrude(c, by_area(s, A(R) - A(p.hole_r)), 'bb_skin', NEW, 'top', start='bb_ph - bb_skin').bodies.item(0); top.name = 'round base'

s = sketch(c, c.xYConstructionPlane, 'cutout'); h = p.spoke / 2; ri, ro = p.hub_r, R - p.frame
u = (math.cos(math.pi / 4), math.sin(math.pi / 4)); n = (math.sin(math.pi / 4), -math.cos(math.pi / 4))
ti, to = math.sqrt(ri ** 2 - h ** 2), math.sqrt(ro ** 2 - h ** 2)
a0, a1 = (ti, h), (to, h); b0, b1 = (ti * u[0] + h * n[0], ti * u[1] + h * n[1]), (to * u[0] + h * n[0], to * u[1] + h * n[1])
m = math.radians(22.5)
line(s, a0, a1); line(s, b0, b1); arc3(s, a0, (ri * math.cos(m), ri * math.sin(m)), b0); arc3(s, a1, (ro * math.cos(m), ro * math.sin(m)), b1)
cut = extrude(c, s.profiles.item(0), 'bb_skin', CUT, 'cutout', start='bb_ph - bb_skin')
pattern(c, [cut], 8, 'cutouts x8')
fillet(c, edges(c, lambda a, b, L: abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6 and 40 < math.hypot(a[0], a[1]) < 100), 'bb_round', 'cutout corners')

s = sketch(c, c.xYConstructionPlane, 'ring ribs')
for r in (R, R - p.rib, p.hub_r, p.hub_r - p.rib, p.hole_r + p.rib, p.hole_r): circle(s, 0, 0, r)
rings = adsk.core.ObjectCollection.create()
for a in (A(R) - A(R - p.rib), A(p.hub_r) - A(p.hub_r - p.rib), A(p.hole_r + p.rib) - A(p.hole_r)): rings.add(by_area(s, a, .005))
extrude(c, rings, 'bb_ph - bb_skin', JOIN, 'ring ribs')
s = sketch(c, c.xYConstructionPlane, 'spoke rib'); rect(s, p.hole_r + 1, -p.rib / 2, R - 1.5, p.rib / 2)
pattern(c, [extrude(c, s.profiles.item(0), 'bb_ph - bb_skin', JOIN, 'spoke rib')], 8, 'spoke ribs x8')
BA = [math.radians(a) for a in (30, 150, 270)]; BP = [(p.bolt_r * math.cos(a), p.bolt_r * math.sin(a)) for a in BA]
s = sketch(c, c.xYConstructionPlane, 'bolt bosses')
for x, y in BP: circle(s, x, y, p.boss_r)
extrude(c, profiles(s), 'bb_ph - bb_skin', JOIN, 'bolt bosses')

s = sketch(c, c.xYConstructionPlane, 'M3 bolt holes')
for x, y in BP: dim_d(s, circle(s, x, y, p.bolt_d / 2), 'bb_bolt_d')
extrude(c, profiles(s), 'bb_ph', CUT, 'M3 bolt holes')
s = sketch(c, c.xYConstructionPlane, 'bolt heads')
for x, y in BP: dim_d(s, circle(s, x, y, p.head_d / 2), 'bb_head_d')
extrude(c, profiles(s, lambda m, a: a > A(p.bolt_d / 2) + .1), 'bb_cb', CUT, 'bolt head pockets')

hw, rb = p.tape_w / 2, p.rib / 2; flare = (hw - rb) / math.tan(math.radians(40)); x0 = p.pad_r0
s = sketch(c, plane_at(c, 'x', x0, 'tape pad start'), 'tape pad')
poly(s, [(x0, y, z) for y, z in ((-hw, 0), (hw, 0), (hw, 1), (rb, 1 + flare), (rb, zt), (-rb, zt), (-rb, 1 + flare), (-hw, 1))])
pad = extrude(c, s.profiles.item(0), 'bb_pad_r1 - bb_pad_r0', JOIN, 'tape pad')
pattern(c, [pad], 8, 'tape pads x8')

report(c); print(export_step(c, '25-round-base')); print(picture('25-round-base', only=occ)); save('part 25 round base')
