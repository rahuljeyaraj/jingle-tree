# Part 2: rod with its ball (print 3). Same shape as parts.rod() and parts.ball() in models/arm-rod-joint/source/parts.py.
# Bed frame: z=0 the flat face, hinge pin at (0, 0, pin_z) along x, ball centre at (0, len, ring_th/2) with its hole along z.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(len=80.0, w=10.0, pin_z=5.0, cheek=3.8, cheek_out=3.5, fork_ch=1.5, slot=7.4, slot_deep=26.0, col=10.0, pin_off=2.5, full_to=30.0, taper_to=36.0, hole=1.6, step_at=58.0,
         ring_r=8.0, ring_th=6.0, neck_fil=6.0, ball_r=5.57, ball_gap=0.30, mouth_r=5.15, bore_r=3.0)
C = dict(len='hinge pin to ball centre', w='rod height on the bed', pin_z='hinge pin height', slot='slot for the arm', slot_deep='slot depth', col='rod width',
         step_at='where the rod steps down to the socket', ring_r='socket ring radius', ring_th='socket ring height', ball_gap='ball to socket gap (test print: 0.30)',
         mouth_r='socket mouth radius', ball_r='printed ball radius', bore_r='ball hole radius', hole='hinge wire hole, 1.2 mm wire held by its bent ends (was 2.25 for 2 mm wire)')
params('rod_', D, C); p = type('p', (), D)
c, occ = component('02 rod with ball')
o = -p.pin_off; xi, xo = -(p.pin_off - p.slot / 2 - p.cheek), -(p.pin_off + p.slot / 2 + p.cheek_out); cc = p.col / 2; e = p.pin_z; h = p.w; L = p.len; k = p.ring_th
dy = math.sqrt(p.ring_r ** 2 - cc * cc)
s = sketch(c, c.xYConstructionPlane, 'rod outline')
poly(s, [(xi, -e), (xi, p.full_to), (cc, p.taper_to), (cc, L - dy), (-cc, L - dy), (-cc, p.taper_to), (xo, p.full_to), (xo, -e)])
extrude(c, s.profiles.item(0), 'rod_w', NEW, 'rod')
s = sketch(c, c.yZConstructionPlane, 'step down to the socket')
poly(s, [(0, p.step_at, h), (0, p.step_at + h - k, k), (0, L + 20, k), (0, L + 20, h + 1), (0, p.step_at, h + 1)])
extrude(c, s.profiles.item(0), '80 mm', CUT, 'step down', symmetric=True)
f = p.neck_fil; yc = L - math.sqrt((p.ring_r + f) ** 2 - (cc + f) ** 2); tx, ty = (cc + f) * p.ring_r / (p.ring_r + f), L - (L - yc) * p.ring_r / (p.ring_r + f)
def mid(sg):
    a0, a1 = math.atan2(0, -f), math.atan2(ty - yc, tx - (cc + f)); m = (a0 + a1) / 2 if a1 > 0 else a0
    return (sg * (cc + f + f * math.cos(m)), yc + f * math.sin(m))
s = sketch(c, c.xYConstructionPlane, 'neck and ring')
arc3(s, (cc, yc), mid(1), (tx, ty)); line(s, (tx, ty), (-tx, ty)); arc3(s, (-tx, ty), mid(-1), (-cc, yc)); line(s, (-cc, yc), (cc, yc))
circle(s, 0, L, p.ring_r)
extrude(c, profiles(s), 'rod_ring_th', JOIN, 'neck and ring')
s = sketch(c, c.xYConstructionPlane, 'slot')
poly(s, [(o - p.slot / 2, -e - 1), (o + p.slot / 2, -e - 1), (o + p.slot / 2, p.slot_deep), (o - p.slot / 2, p.slot_deep)])
extrude(c, s.profiles.item(0), 'all', CUT, 'slot for the arm')
s = sketch(c, c.yZConstructionPlane, 'hinge hole'); dim_d(s, circle(s, 0, 0, p.hole / 2, e), 'rod_hole')
extrude(c, s.profiles.item(0), '40 mm', CUT, 'hinge hole', symmetric=True)
t = e * math.tan(math.radians(22.5)); w = e * math.sqrt(.5)
s = sketch(c, c.yZConstructionPlane, 'round open end')
poly(s, [(0, 0, h), (0, 0, h + 1), (0, -e - 1, h + 1), (0, -e - 1, -1), (0, -t, -1), (0, -t, 0), (0, -w, e - w)], close=False)
arc3(s, (0, -w, e - w), (0, -e, e), (0, 0, h)) if False else (arc3(s, (0, -w, e - w), (0, -e * math.cos(math.radians(22.5)), e - e * math.sin(math.radians(22.5))), (0, -e, e)), arc3(s, (0, -e, e), (0, -e * math.sqrt(.5), e + e * math.sqrt(.5)), (0, 0, h)))
extrude(c, s.profiles.item(0), '80 mm', CUT, 'round open end', symmetric=True)
chamfer(c, edges(c, lambda a, b, n: abs(a[0] - xo) < 1e-3 and abs(b[0] - xo) < 1e-3 and abs(a[2] - b[2]) < 1e-3 and n > 20), 'rod_fork_ch', 'fork chamfer', chain=True)
R = p.ball_r + p.ball_gap
s = sketch(c, c.yZConstructionPlane, 'ball socket')
arc3(s, (0, L, k / 2 - R), (0, L + R, k / 2), (0, L, k / 2 + R)); ax = line(s, (0, L, k / 2 + R), (0, L, k / 2 - R))
revolve(c, s.profiles.item(0), ax, CUT, 'ball socket')
s = sketch(c, c.xYConstructionPlane, 'socket mouth'); dim_d(s, circle(s, 0, L, p.mouth_r), '2 * rod_mouth_r')
extrude(c, s.profiles.item(0), 'all', CUT, 'socket mouth')
rod = c.bRepBodies.item(0); rod.name = 'rod'
q = math.sqrt(p.ball_r ** 2 - (k / 2) ** 2)
s = sketch(c, c.yZConstructionPlane, 'ball')
poly(s, [(0, L + q, k / 2 + k / 2), (0, L + p.bore_r, k), (0, L + p.bore_r, 0), (0, L + q, 0)], close=False)
arc3(s, (0, L + q, 0), (0, L + p.ball_r, k / 2), (0, L + q, k)); ax = line(s, (0, L, -2), (0, L, k + 2), True)
revolve(c, s.profiles.item(0), ax, NEW, 'ball (prints inside the socket)')
for b in c.bRepBodies:
    if b != rod: b.name = 'ball'
report(c); print(export_step(c, '02-rod')); print(picture('02-rod', only=occ))
