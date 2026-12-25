# Part 11: joint 3's motor holder (print 1, as it stands). Same shape as holder3.holder() in models/turn-joint/source/new-holder/holder3.py.
# Joint 2's frame, z=0 the top face of joint 2's top plate. The tip servo lies on two rails, rear face down; 4 M2 screws from below.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(tab=2.0, floor=3.0, out_r=41.0, rear=9.0, lip_t=2.5, lip_h=6.0, side=0.2, rail_in=7.2, head=10.11, foot=35.11, pocket_w=25.1, idle_r=10.5,
         plug_w=11.0, plug_a0=10.8, plug_a1=18.5, cap_w=9.6, cap_a0=17.0, cap_a1=30.2, m2_x=10.25, m2_a0=8.3, m2_a1=32.7, m2_hole=2.2, m2_cb=4.5, bolt_r=35.5)
C = dict(tab='layer 2 petal tab under the floor', floor='floor thickness', out_r='holder radius', rear='servo rear face above the plate', lip_t='rail lip', lip_h='lip above the rails',
         head='shaft to the servo head end', foot='shaft to the servo foot end', idle_r='idle horn clearance', plug_w='cable plug opening half width', cap_w='end cap opening half width',
         m2_x='rear M2 screws from the middle', bolt_r='petal bolt circle')
params('j3h_', D, C); p = type('p', (), D)
c, occ = component('11 joint 3 motor holder')
a0, a1 = -p.head - p.side, p.foot + p.side; w = p.pocket_w / 2; xo = w + p.lip_t; z = p.rear
s = sketch(c, plane_at(c, 'z', p.tab, 'on the petal tabs'), 'floor'); circle(s, 0, 0, p.out_r, p.tab); g = draw(s, '10-openings', p.tab)
body = extrude(c, by_area(s, 3311.8), 'j3h_floor', NEW, 'floor').bodies.item(0); body.name = 'joint 3 motor holder'
s = sketch(c, plane_at(c, 'z', p.tab), 'rail'); rect(s, p.rail_in, -a1, xo, -a0, p.tab)
rail = extrude(c, s.profiles.item(0), 'j3h_rear - j3h_tab', JOIN, 'rail')
s = sketch(c, plane_at(c, 'z', p.tab), 'lip'); rect(s, w, -(a1 - 6), xo, -(a0 + 6), p.tab)
lip = extrude(c, s.profiles.item(0), 'j3h_rear + j3h_lip_h - j3h_tab', JOIN, 'lip')
s = sketch(c, plane_at(c, 'x', w + p.lip_t / 2), 'rib from the rail to the edge')
poly(s, [(w + p.lip_t / 2, y, zz) for y, zz in ((-a0 - 7, p.tab), (30, p.tab), (30, p.tab + p.floor), (-a0, z), (-a0 - 7, z))])
rib = extrude(c, s.profiles.item(0), 'j3h_lip_t', JOIN, 'rib', symmetric=True)
mirror(c, [rail, lip, rib], name='rail, lip and rib mirrored')
s = sketch(c, plane_at(c, 'z', z - 1.5), 'idle horn'); circle(s, 0, 0, p.idle_r, z - 1.5)
extrude(c, s.profiles.item(0), '3.01 mm', CUT, 'idle horn clearance', symmetric=True)
s = sketch(c, plane_at(c, 'z', p.tab - 1), 'openings'); draw(s, '10-openings', p.tab - 1)
extrude(c, profiles(s), z + 2, CUT, 'openings')
s = sketch(c, plane_at(c, 'z', p.tab + 1.5), 'cable plugs'); rect(s, -p.plug_w, -p.plug_a1, p.plug_w, -p.plug_a0, p.tab + 1.5)
extrude(c, s.profiles.item(0), z + 1 - p.tab - 1.5, CUT, 'cable plug opening')
s = sketch(c, plane_at(c, 'z', z - 2.4), 'motor end cap'); rect(s, -p.cap_w, -p.cap_a1, p.cap_w, -p.cap_a0, z - 2.4)
extrude(c, s.profiles.item(0), 3.4, CUT, 'end cap opening')
s = sketch(c, c.xYConstructionPlane, 'M2 screws from below')
for sg in (-1, 1):
    for b in (p.m2_a0, p.m2_a1): dim_d(s, circle(s, sg * p.m2_x, -b, p.m2_hole / 2), 'j3h_m2_hole')
extrude(c, profiles(s), '60 mm', CUT, 'M2 holes', symmetric=True)
s = sketch(c, c.xYConstructionPlane, 'M2 screw heads')
for sg in (-1, 1):
    for b in (p.m2_a0, p.m2_a1): circle(s, sg * p.m2_x, -b, p.m2_cb / 2)
extrude(c, profiles(s), z - 2, CUT, 'M2 head pockets')
s = sketch(c, c.xYConstructionPlane, 'bolt holes')
for k in range(4): q = math.radians(45 + 90 * k); circle(s, p.bolt_r * math.cos(q), p.bolt_r * math.sin(q), 1.7)
extrude(c, profiles(s), '12 mm', CUT, 'bolt holes', symmetric=True)
report(c); print(export_step(c, '11-j3-holder')); print(picture('11-j3-holder', only=occ)); save('part 11 joint 3 motor holder')
