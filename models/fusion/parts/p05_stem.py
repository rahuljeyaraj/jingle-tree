# Part 5: stem (print 1), under joint 1's base plate. Same shape as parts.stem() in models/arm-rod-joint/source/parts.py.
# Tree axes: z=0 the top face of the base plate, so the stem's top is at z = -bp_th. Printed upside down (flange on the bed).
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(bp_th=5.0, table_h=149.0, pot_floor=3.0, d=50.0, wall=3.0, flange_r=37.0, flange_th=5.0, flange_hole=3.4, fil=3.0, foot_r=37.0, foot_th=6.0,
         foot_ins_r=31.0, foot_ins_deep=7.0, ins_d=4.8, ins_lead_d=5.2, ins_lead=1.0, wire_d=16.0, wire_up=30.0, trunk_u=25.0, trunk_t=22.0)
C = dict(table_h='table to the underside of the base plate', d='outside diameter', wall='wall', flange_r='flange radius (bolts to the base plate)', foot_r='foot radius',
         ins_d='brass insert hole (tested: 4.8)', ins_lead_d='insert lead-in (tested: 5.2 for 1 mm)', wire_d='cable hole', wire_up='cable hole height above the foot')
params('stem_', D, C); p = type('p', (), D)
c, occ = component('05 stem')
zt = -p.bp_th; zb = zt - (p.table_h - p.pot_floor); r = p.d / 2; ri = r - p.wall; z1 = zt - p.flange_th; k = p.fil; cf = p.foot_r - r
s = sketch(c, c.xZConstructionPlane, 'stem section')
poly(s, [(r + k, 0, z1), (p.flange_r, 0, z1), (p.flange_r, 0, zt), (ri, 0, zt), (ri, 0, zb), (p.foot_r, 0, zb), (p.foot_r, 0, zb + p.foot_th), (r, 0, zb + p.foot_th + cf), (r, 0, z1 - k)], close=False)
arc3(s, (r, 0, z1 - k), (r + k - k * math.sqrt(.5), 0, z1 - k + k * math.sqrt(.5)), (r + k, 0, z1))
ax = line(s, (0, 0, zt), (0, 0, zb), True)
revolve(c, s.profiles.item(0), ax, NEW, 'stem')
s = sketch(c, plane(c, 'xy', zt), 'flange bolt holes')
for i in range(3):
    t = math.radians(90 + 120 * i); U = (math.cos(t), -math.sin(t)); T = (-math.sin(t), -math.cos(t))
    dim_d(s, circle(s, p.trunk_u * U[0] + p.trunk_t * T[0], p.trunk_u * U[1] + p.trunk_t * T[1], p.flange_hole / 2, zt), 'stem_flange_hole')
extrude(c, profiles(s), -p.flange_th - .01, CUT, 'flange bolt holes')
s = sketch(c, plane(c, 'xy', zb), 'insert holes in the foot')
for a in (30, 150, 270): dim_d(s, circle(s, p.foot_ins_r * math.cos(math.radians(a)), p.foot_ins_r * math.sin(math.radians(a)), p.ins_d / 2, zb), 'stem_ins_d')
extrude(c, profiles(s), 'stem_foot_ins_deep', CUT, 'brass insert holes')
s = sketch(c, plane(c, 'xy', zb), 'insert lead-in')
for a in (30, 150, 270): circle(s, p.foot_ins_r * math.cos(math.radians(a)), p.foot_ins_r * math.sin(math.radians(a)), p.ins_lead_d / 2, zb)
extrude(c, profiles(s, lambda m, A: A > math.pi * (p.ins_d / 2) ** 2 + .1), 'stem_ins_lead', CUT, 'insert lead-in')
s = sketch(c, plane(c, 'yz', r), 'cable hole'); circle(s, r, 0, p.wire_d / 2, zb + p.wire_up)
extrude(c, s.profiles.item(0), '20 mm', CUT, 'cable hole', symmetric=True)
c.bRepBodies.item(0).name = 'stem'
report(c); print(export_step(c, '05-stem')); print(picture('05-stem', only=occ)); save('part 5 stem')
