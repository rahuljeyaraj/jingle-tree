# Part 3: joint 1's top plate (print 1, upside down). Same shape as plate2.plate() in models/arm-rod-joint/source/new-top-plate/plate2.py.
# Tree axes, z=0 its underside. A disc with 3 ball brackets under it (two legs and a back wall each, square to the sloping ball wire),
# 4 bolt holes with nut pockets for layer 1's petals and joint 2's motor holder, and cutouts with round corners.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(r=65.5, th=4.0, bevel=0.8, ball_u=30.0, ball_t=47.0, ball_drop=10.0, wire_slope=7.0, leg_gap=16.2, leg_th=5.0, leg_w=12.0, leg_hole=1.6, ring_r=8.0, back_gap=1.0, back_th=3.0,
         bolt_r=40.0, bolt_hole=3.4, nut_w=5.8, nut_deep=2.2)
C = dict(r='disc radius', th='disc thickness', bevel='top edge (squashed on the bed)', ball_u='ball along the arm', ball_t='ball out from the centre', ball_drop='ball below the plate',
         wire_slope='ball wire slope', leg_gap='between the legs (insert pair is 15.2)', leg_hole='ball wire hole', bolt_r='petal bolts circle', nut_w='M3 nut pocket across flats', nut_deep='nut pocket depth')
params('tp_', D, C); p = type('p', (), D)
c, occ = component('03 top plate')
s = sketch(c, c.xYConstructionPlane, 'disc'); dim_d(s, circle(s, 0, 0, p.r), '2 * tp_r')
extrude(c, s.profiles.item(0), 'tp_th', NEW, 'disc'); plate = c.bRepBodies.item(0); plate.name = 'top plate'
chamfer(c, edges(c, lambda a, b, n: a[2] > p.th - .01 and n > 100), 'tp_bevel', 'top edge bevel')
# ball bracket of leg 0 (its arm points along -y); the other two are a pattern of it
t = math.radians(90); U = (math.cos(t), -math.sin(t), 0); T = (-math.sin(t), -math.cos(t), 0); a = math.radians(p.wire_slope)
w = (math.cos(a) * U[0], math.cos(a) * U[1], math.sin(a)); o = (U[0] * p.ball_u + T[0] * p.ball_t, U[1] * p.ball_u + T[1] * p.ball_t, -p.ball_drop)
X = T; Y = (w[1] * X[2] - w[2] * X[1], w[2] * X[0] - w[0] * X[2], w[0] * X[1] - w[1] * X[0])
L = lambda x, y, z=0.: tuple(o[k] + x * X[k] + y * Y[k] + z * w[k] for k in range(3))
pl = plane3(c, o, X, Y, 'ball bracket plane (square to the wire)')
r = p.leg_w / 2; back = -(p.ring_r + p.back_gap + p.back_th); po = p.leg_gap / 2 + p.leg_th
s = sketch(c, pl, 'ball bracket')
poly(s, [L(0, r), L(back, r), L(back, -25), L(r, -25), L(r, 0)], close=False); arc3(s, L(r, 0), L(r * math.sqrt(.5), r * math.sqrt(.5)), L(0, r))
br = extrude(c, s.profiles.item(0), f'{2 * po} mm', NEW, 'ball bracket', symmetric=True).bodies.item(0); br.name = 'ball bracket'
s = sketch(c, pl, 'gap between the legs'); x0 = -(p.ring_r + p.back_gap); poly(s, [L(x0, -40), L(x0 + 25, -40), L(x0 + 25, 40), L(x0, 40)])
extrude(c, s.profiles.item(0), 'tp_leg_gap', CUT, 'gap between the legs', symmetric=True, bodies=[br])
s = sketch(c, pl, 'ball wire hole'); q0 = L(0, 0); circle(s, q0[0], q0[1], p.leg_hole / 2, q0[2])
extrude(c, s.profiles.item(0), '60 mm', CUT, 'ball wire hole', symmetric=True, bodies=[br])
s = sketch(c, plane_at(c, 'z', 1, 'bracket top'), 'bracket stops 1 mm into the disc'); poly(s, [(-100, -100, 1), (100, -100, 1), (100, 100, 1), (-100, 100, 1)])
extrude(c, s.profiles.item(0), 30, CUT, 'bracket stops 1 mm into the disc', bodies=[br])
s = sketch(c, c.xYConstructionPlane, 'bracket ends at the disc edge'); circle(s, 0, 0, p.r); circle(s, 0, 0, 120)
extrude(c, profiles(s, lambda m, A: A > math.pi * p.r ** 2 * 1.05), '80 mm', CUT, 'bracket ends at the disc edge', symmetric=True, bodies=[br])
br = [b for b in c.bRepBodies if b.name == 'ball bracket'][0]; pattern_bodies(c, [br], 3, 'ball brackets x3')
combine(c, plate, [b for b in c.bRepBodies if b != plate], JOIN, 'brackets joined to the disc')
plate = c.bRepBodies.item(0)
s = sketch(c, c.xYConstructionPlane, 'bolt holes')
for k in range(4): q = math.radians(45 + 90 * k); dim_d(s, circle(s, p.bolt_r * math.cos(q), p.bolt_r * math.sin(q), 1.7), 'tp_bolt_hole')
extrude(c, profiles(s), '40 mm', CUT, 'bolt holes', symmetric=True)
s = sketch(c, c.xYConstructionPlane, 'nut pockets'); R = p.nut_w / math.sqrt(3)
for k in range(4):
    q = math.radians(45 + 90 * k); cx, cy = p.bolt_r * math.cos(q), p.bolt_r * math.sin(q)
    poly(s, [(cx + R * math.cos(q + j * math.pi / 3), cy + R * math.sin(q + j * math.pi / 3)) for j in range(6)])
extrude(c, profiles(s, lambda m, A: A > math.pi * 1.7 ** 2 + .1), 'tp_nut_deep', CUT, 'nut pockets')
s = sketch(c, plane_at(c, 'z', -1, 'below the plate'), 'cutouts with round corners'); draw(s, '03-top-plate-cutouts', -1)
extrude(c, profiles(s), 'tp_th + 2 mm', CUT, 'cutouts')
c.bRepBodies.item(0).name = 'top plate'
report(c); print(export_step(c, '03-top-plate')); print(picture('03-top-plate', only=occ)); save('part 3 top plate')
