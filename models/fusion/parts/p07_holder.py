# Part 7: joint 2's motor holder (print 1). Same shape as plate2.holder() in models/arm-rod-joint/source/new-top-plate/plate2.py.
# Tree axes, z=0 joint 1's top plate (top face). A floor on layer 1's petal tabs, 4 low ribs, the servo stand, 4 bolt holes.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt); import stand; importlib.reload(stand)
from jt import *
D = dict(tab=1.0, floor=3.0, out_r=52.0, ribs=10.0, rib_t=3.0, bolt_r=40.0)
C = dict(tab='layer 1 petal tab under the floor', floor='floor thickness', out_r='floor radius', ribs='rib height', bolt_r='bolt circle (same as the top plate)')
params('hd_', D, C); p = type('p', (), D)
c, occ = component('07 joint 2 motor holder'); lift = p.tab + p.floor
s = sketch(c, plane_at(c, 'z', p.tab, 'on the petal tabs'), 'floor with round-cornered openings'); g = draw(s, '07-holder-floor', p.tab)
body = extrude(c, by_area(s, g[0]['area']), 'hd_floor', NEW, 'floor').bodies.item(0); body.name = 'motor holder'
A = math.radians(45 - 90)
s = sketch(c, plane3(c, (0, 0, 0), (math.cos(A), math.sin(A), 0), (0, 0, 1), 'rib plane'), 'rib')
poly(s, [(u * math.cos(A), u * math.sin(A), v + lift - .5) for u, v in ((17, 0), (36, 0), (36, 1), (22, p.ribs), (17, p.ribs))])
rib = extrude(c, s.profiles.item(0), 'hd_rib_t', JOIN, 'rib', symmetric=True)
pattern(c, [rib], 4, 'ribs x4')
s = sketch(c, plane_at(c, 'z', lift, 'floor top'), 'servo pocket (no rib inside)'); poly(s, [(-12.55, -15.5, lift), (12.55, -15.5, lift), (12.55, 16.8, lift), (-12.55, 16.8, lift)])
extrude(c, s.profiles.item(0), 40, CUT, 'servo pocket (no rib inside)')
st = stand.stand(c)
move(c, st, rot_z=-90, to=(0, 0, lift), name='stand onto the floor')
combine(c, c.bRepBodies.itemByName('motor holder'), st, JOIN, 'stand joined')
s = sketch(c, c.xYConstructionPlane, 'bolt holes')
for k in range(4): q = math.radians(45 + 90 * k); circle(s, p.bolt_r * math.cos(q), p.bolt_r * math.sin(q), 1.7)
extrude(c, profiles(s), '12 mm', CUT, 'bolt holes', symmetric=True)
report(c); print(export_step(c, '07-holder')); print(picture('07-holder', only=occ)); save('part 7 joint 2 motor holder')
