# Part 22: layer 2 LED crown (print 1, upside down). Same shape as frames12.crown2() in models/shells/source/led-frames/frames12.py.
# Tree axes (world). A flat ring under joint 2's top plate (the nuts of its 4 bolts in pockets), 8 sloped pads, one behind the top end of each strip support,
# each with two guide ribs and a stop: push the support up between the ribs until it stops, glue.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(top=241.0, r_in=30.0, r_out=40.5, t=5.0, gap=0.15, rib_w=1.2, rib_h=1.0, pad_t=3.0, pad_m=1.5, pad_len=14.0, bolt_r=35.5, nut_w=5.8, nut_h=2.4)
C = dict(top="joint 2 top plate's underside", r_in='ring inside', r_out='ring outside', t='ring thickness', gap='fit gap a side', rib_w='guide rib width', rib_h='guide rib height',
         pad_t='pad behind the support', pad_m='pad margin past the ribs', pad_len='pad length along the support', nut_w='nut pocket across flats')
params('c2_', D, C); p = type('p', (), D)
Y2 = 84.279077; w = 5.35; ws = 6.55; z0 = -1.4; e = ws + p.gap; f_ = e + p.rib_w
c, occ = component('22 layer 2 LED crown')
zb = p.top - p.t
s = sketch(c, plane_at(c, 'z', zb, 'ring underside'), 'ring'); circle(s, 0, 0, p.r_out, zb); circle(s, 0, 0, p.r_in, zb)
ring = extrude(c, by_area(s, math.pi * (p.r_out ** 2 - p.r_in ** 2)), 'c2_t', NEW, 'ring').bodies.item(0); ring.name = 'LED crown'
a = math.radians(22.5); k = 0.845958
fr = Frame(c, (84.861089 * math.cos(a), 84.861089 * math.sin(a), 167.85), (-math.sin(a), math.cos(a), 0), (k * math.cos(a), k * math.sin(a), 0.53325), 'strip plane at 22.5 deg')
y0, y1 = Y2 - p.pad_len, Y2
pad = fr.slab(-f_ - p.pad_m, f_ + p.pad_m, y0, y1 + p.gap + 2, z0 - p.pad_t, z0, NEW, 'pad').bodies.item(0); pad.name = 'pad'
fr.slab(0, 0, 0, 0, z0, z0 + p.rib_h, JOIN, 'guide ribs and stop', rects=[(-f_, -e, y0, y1), (e, f_, y0, y1), (-f_, f_, y1 + p.gap, y1 + p.gap + 2)], bodies=[pad])
pad = [b for b in c.bRepBodies if b.name == 'pad'][0]
pattern_bodies(c, [pad], 8, 'pads x8')
combine(c, c.bRepBodies.itemByName('LED crown'), [b for b in c.bRepBodies if b.name != 'LED crown'], JOIN, 'pads joined to the ring')
s = sketch(c, plane_at(c, 'z', p.top, 'plate underside'), 'nothing above the plate'); rect(s, -100, -100, 100, 100, p.top)
extrude(c, s.profiles.item(0), 50, CUT, 'nothing above the plate')
room = fr.slab(-ws - p.gap, ws + p.gap, -300, Y2 + p.gap, z0, 30, CUT, "room for the support")
pattern(c, [room], 8, 'room for the 8 supports')
s = sketch(c, plane_at(c, 'z', zb), 'bolt holes and nut pockets'); R = p.nut_w / math.sqrt(3)
for b in (-45, 45, 135, 225):
    q = math.radians(b); cx, cy = p.bolt_r * math.cos(q), p.bolt_r * math.sin(q)
    poly(s, [(cx + R * math.cos(q + j * math.pi / 3), cy + R * math.sin(q + j * math.pi / 3), zb) for j in range(6)])
extrude(c, profiles(s), 'c2_nut_h', CUT, 'nut pockets (from below)')
s = sketch(c, plane_at(c, 'z', zb), 'bolt holes')
for b in (-45, 45, 135, 225): q = math.radians(b); circle(s, p.bolt_r * math.cos(q), p.bolt_r * math.sin(q), 1.7, zb)
extrude(c, profiles(s), '30 mm', CUT, 'bolt holes', symmetric=True)
s = sketch(c, plane_at(c, 'z', p.top - 30), "notches for the motor stand's walls")
for k2 in (-1, 1): rect(s, -33.5, k2 * 6.7, 33.5, k2 * 15.6, p.top - 30)
extrude(c, profiles(s), 30.01, CUT, "notches for the motor stand's walls")
report(c); print(export_step(c, '22-crown2')); print(picture('22-crown2', only=occ)); save('part 22 layer 2 LED crown')
