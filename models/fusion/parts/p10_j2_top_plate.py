# Part 10: joint 2's top plate (print 1, upside down). Same shape as holder3.plate() in models/turn-joint/source/new-holder/holder3.py.
# Joint 2's frame (world angle = angle here - 90), z=0 the plate's top face. Servo 2 hangs below it in an upside-down stand; 4 nuts in pockets from below.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt); import stand; importlib.reload(stand)
from jt import *
D = dict(r=40.5, t=4.0, bevel=0.8, up_t=3.0, bolt_r=35.5, nut_w=5.8, nut_deep=2.2, ribs=10.0, rib_end=33.0)
C = dict(r='plate radius', t='plate thickness (a nut pocket fits)', up_t='the hanging motor sits t - up_t deep in the plate', bolt_r='petal bolt circle', ribs='rib height under the plate',
         rib_end='ribs run out to here')
params('j2p_', D, C); p = type('p', (), D)
c, occ = component('10 joint 2 top plate')
s = sketch(c, plane_at(c, 'z', -p.t, 'plate underside'), 'disc'); dim_d(s, circle(s, 0, 0, p.r, -p.t), '2 * j2p_r')
plate = extrude(c, s.profiles.item(0), 'j2p_t', NEW, 'disc').bodies.item(0); plate.name = 'joint 2 top plate'
chamfer(c, edges(c, lambda a, b, n: a[2] > -.01 and n > 100), 'j2p_bevel', 'top edge bevel')
s = sketch(c, plane_at(c, 'z', -p.t - 1), 'openings (same as joint 3 holder)'); draw(s, '10-openings', -p.t - 1)
extrude(c, profiles(s), 'j2p_t + 2 mm', CUT, 'openings')
s = sketch(c, plane_at(c, 'z', -p.t - 1), 'motor seat'); rect(s, -12.55, -16.8, 12.55, 15.5, -p.t - 1)
extrude(c, s.profiles.item(0), 'j2p_t - j2p_up_t + 1 mm', CUT, 'motor seat (1 deep)')
st = stand.stand(c)
move(c, st, rot_x=180, rot_z=90, to=(0, 0, -p.up_t), name='stand upside down under the plate')
combine(c, c.bRepBodies.itemByName('joint 2 top plate'), st, JOIN, 'stand joined')
s = sketch(c, plane_at(c, 'x', 13.8), 'ribs under the plate')
for y0, k in ((15.5 + 2.5 - .5, 1), (16.575 + .225 + 2.5 - .5, -1)):
    poly(s, [(13.8, k * y, -p.t + .5 - v) for y, v in ((y0, 0), (y0, p.ribs + .5), (y0 + 2, p.ribs + .5), (p.rib_end, 1.5), (p.rib_end, 0))])
rib = extrude(c, profiles(s), 'st_wall', JOIN, 'ribs', symmetric=True)
mirror(c, [rib], name='ribs mirrored')
s = sketch(c, c.xYConstructionPlane, 'bolt holes')
for k in range(4): q = math.radians(45 + 90 * k); dim_d(s, circle(s, p.bolt_r * math.cos(q), p.bolt_r * math.sin(q), 1.7), '3.4 mm')
extrude(c, profiles(s), '12 mm', CUT, 'bolt holes', symmetric=True)
s = sketch(c, plane_at(c, 'z', -p.t), 'nut pockets'); R = p.nut_w / math.sqrt(3)
for k in range(4):
    q = math.radians(45 + 90 * k); cx, cy = p.bolt_r * math.cos(q), p.bolt_r * math.sin(q)
    poly(s, [(cx + R * math.cos(q + j * math.pi / 3), cy + R * math.sin(q + j * math.pi / 3), -p.t) for j in range(6)])
extrude(c, profiles(s), 'j2p_nut_deep', CUT, 'nut pockets (from below)')
report(c); print(export_step(c, '10-j2-top-plate')); print(picture('10-j2-top-plate', only=occ)); save('part 10 joint 2 top plate')
