# Part 4: joint 1's base plate (print 1). Same shape as parts.base_plate() in models/arm-rod-joint/source/parts.py.
# Tree axes, z=0 the top face (bed face at z = -bp_th). One leg is built (the servo seat with its two posts and side walls), then patterned 3 times.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(r=50.0, th=5.0, rec=1.1, rec_w=25.1, rec_t0=9.0, lab_t=43.0, seat_t=41.3, post_th=2.5, post_in=7.2, wall=2.5, post_h=28.5, wall_h=10.0, wall_t0=12.0, relief_r=10.5,
         m2_hole=2.2, m2_u=10.25, m2_h0=5.0, m2_h1=25.7, flat_t=45.0, notch_u=13.0, notch_t=34.0, m2_cb=4.5, m2_cb_deep=0.5, trunk_u=25.0, trunk_t=22.0, ctr_d=12.0, shaft_u=-5.0, shaft_h=34.0)
C = dict(r='plate radius', th='plate thickness', rec='servo recess depth', rec_w='servo recess width', seat_t='servo seat: shaft side from the centre', post_th='front post thickness',
         post_h='front post height', relief_r='clearance round the servo horn', m2_hole='M2 servo screw hole', flat_t='flat edge from the centre', ctr_d='centre cable hole')
params('bp_', D, C); p = type('p', (), D)
c, occ = component('04 base plate')
def W(x, y, z=0., i=0):
    """leg i's frame (x along the arm, y = -outward) to the tree's axes"""
    t = math.radians(90 + 120 * i); return (x * math.cos(-t) - y * math.sin(-t), x * math.sin(-t) + y * math.cos(-t), z)
zb = -p.th
s = sketch(c, plane_at(c, 'z', zb, 'plate underside'), 'plate outline')
circle(s, 0, 0, p.r, zb)
for i in range(3):
    line(s, W(-70, -p.flat_t, zb, i), W(70, -p.flat_t, zb, i))
    line(s, W(p.notch_u, -p.notch_t, zb, i), W(p.notch_u, -100, zb, i)); line(s, W(p.notch_u, -p.notch_t, zb, i), W(100, -p.notch_t, zb, i))
extrude(c, largest(s), 'bp_th', NEW, 'plate')
su, w = p.shaft_u, p.rec_w / 2; legf = []
s = sketch(c, c.xYConstructionPlane, 'front posts')
for sg in (-1, 1):
    x0, x1 = su + sg * p.post_in, su + sg * (w + p.wall); y0, y1 = -p.seat_t, -(p.seat_t + p.post_th)
    poly(s, [W(x0, y0), W(x1, y0), W(x1, y1), W(x0, y1)])
legf.append(extrude(c, profiles(s), 'bp_post_h', JOIN, 'front posts'))
for sg in (-1, 1):
    xm = su + sg * (w + p.wall / 2); pl = plane_at(c, 'y', W(xm, 0)[1])
    s = sketch(c, pl, 'side wall ' + ('left' if sg < 0 else 'right'))
    poly(s, [W(xm, y, z) for y, z in ((-p.wall_t0, 0), (-p.wall_t0, p.wall_h), (-(p.seat_t - 14), p.wall_h), (-(p.seat_t - 5), p.post_h), (-(p.seat_t + p.post_th), p.post_h), (-(p.seat_t + p.post_th), 0))])
    legf.append(extrude(c, s.profiles.item(0), 'bp_wall', JOIN, 'side wall', symmetric=True))
pl = plane_at(c, 'x', W(0, -p.seat_t)[0], 'servo seat face')
s = sketch(c, pl, 'horn clearance'); circle(s, *W(su, -p.seat_t, p.shaft_h)[:2], p.relief_r, p.shaft_h)
legf.append(extrude(c, s.profiles.item(0), '20 mm', CUT, 'horn clearance', symmetric=True))
s = sketch(c, pl, 'M2 screw holes')
for sg in (-1, 1):
    for h in (p.m2_h0, p.m2_h1): dim_d(s, circle(s, *W(su + sg * p.m2_u, -p.seat_t)[:2], p.m2_hole / 2, h), 'bp_m2_hole')
legf.append(extrude(c, profiles(s), '12 mm', CUT, 'M2 screw holes', symmetric=True))
s = sketch(c, plane_at(c, 'x', W(0, -(p.seat_t + p.post_th))[0]), 'M2 screw heads')
for sg in (-1, 1):
    for h in (p.m2_h0, p.m2_h1): circle(s, *W(su + sg * p.m2_u, -(p.seat_t + p.post_th))[:2], p.m2_cb / 2, h)
legf.append(extrude(c, profiles(s, lambda m, A: A > math.pi * (p.m2_hole / 2) ** 2 + .1), '2 * bp_m2_cb_deep', CUT, 'M2 screw head seats', symmetric=True))
s = sketch(c, c.xYConstructionPlane, 'servo recess')
poly(s, [W(su - w, -p.rec_t0), W(su + w, -p.rec_t0), W(su + w, -p.seat_t), W(su + p.post_in, -p.seat_t), W(su + p.post_in, -p.lab_t), W(su - p.post_in, -p.lab_t), W(su - p.post_in, -p.seat_t), W(su - w, -p.seat_t)])
legf.append(extrude(c, s.profiles.item(0), '-bp_rec', CUT, 'servo recess'))
pattern(c, legf, 3, 'servo seats x3')
s = sketch(c, c.xYConstructionPlane, 'centre and trunk holes'); dim_d(s, circle(s, 0, 0, p.ctr_d / 2), 'bp_ctr_d')
for i in range(3):
    t = math.radians(90 + 120 * i); U = (math.cos(t), -math.sin(t)); T = (-math.sin(t), -math.cos(t))
    circle(s, p.trunk_u * U[0] + p.trunk_t * T[0], p.trunk_u * U[1] + p.trunk_t * T[1], 1.7)
extrude(c, profiles(s), -p.th - 1, CUT, 'centre and trunk holes')
c.bRepBodies.item(0).name = 'base plate'
report(c); print(export_step(c, '04-base-plate')); print(picture('04-base-plate', only=occ)); save('part 4 base plate')
