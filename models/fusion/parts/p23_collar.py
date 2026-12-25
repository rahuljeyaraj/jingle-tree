# Part 23: layer 3 collar (print 1, upside down). Same shape as apart3.collar() in models/shells/source/layer-3/apart3.py.
# Tree axes (world). A 21 mm hex tube over the mast that drops into the hub's hex socket, a six-sided cone on top whose faces lie behind the six strip supports' backs,
# two guide ribs on each face (they step in above the support's shoulder, and their top ends are ramps so they print without supports), a cross hole for the bent wire.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(foot=295.7, cone_from=326.0, cone_to=348.7, af=21.0, face0=22.635638, face1=9.705259, hole_af=12.0, hole_gap=0.3, pin_z=299.7,
         rib_w=1.2, rib_h=1.0, rib_step=1.5, ramp=4.5, gap=0.15, pin_hole=1.6)
C = dict(foot='socket floor', cone_from='cone starts', cone_to='cone ends (the supports top)', af='hex across flats (fits the hub socket)', face0='cone face from the axis, bottom',
         face1='cone face from the axis, top', hole_af='mast hex', hole_gap='fit gap a side (0.15 was too tight)', pin_z='bent wire height', rib_w='guide rib width', rib_h='guide rib height',
         ramp='rib top ends slope down over this', pin_hole='hole for the bent 1.2 mm wire (was 2.2 for 2 mm wire)')
params('co_', D, C); p = type('p', (), D)
c, occ = component('23 layer 3 collar')
s = sketch(c, plane_at(c, 'z', p.foot, 'collar foot'), 'hex tube'); hexagon(s, 0, 0, p.af, p.foot)
collar = extrude(c, s.profiles.item(0), 'co_cone_from + 0.5 mm - co_foot', NEW, 'hex tube').bodies.item(0); collar.name = 'collar'
def hexes(name, extra):
    a = sketch(c, plane_at(c, 'z', p.cone_from, 'cone bottom'), name + ' bottom'); hexagon(a, 0, 0, 2 * (p.face0 + extra), p.cone_from)
    b = sketch(c, plane_at(c, 'z', p.cone_to, 'cone top'), name + ' top'); hexagon(b, 0, 0, 2 * (p.face1 + extra), p.cone_to)
    return [a.profiles.item(0), b.profiles.item(0)]
loft(c, hexes('cone', 0), JOIN, 'six-sided cone', bodies=[collar])
cone = loft(c, hexes('rib limit', 3), NEW, 'rib limit (helper)').bodies.item(0); cone.name = 'rib limit'
fr = Frame(c, (44.268987, 0.0, 290.85), (0, 1, 0), (0.868919, 0.0, 0.494954), 'layer 3 strip plane')
w, zb, h = 6.35, -1.4, 66.666667; s0 = h - 12.0; y0 = 39.542258; ys = s0 + p.rib_step; b, t = zb - .6, zb + p.rib_h
ribs = []
for m in (1, -1):
    side = None
    for (x0, x1), y_ in ((sorted((m * (w + p.gap), m * (w + p.gap + p.rib_w))), y0), (sorted((m * (5 + p.gap), m * (w + p.gap + .01))), s0 + p.gap)):
        xm = (x0 + x1) / 2; sk = sketch(c, plane3(c, fr.W(xm, 0, 0), fr.Y, fr.Z, 'rib plane'), 'guide rib' if side is None else 'step in above the shoulder')
        poly(sk, [fr.W(xm, yy, zz) for yy, zz in ((y_, b), (ys + p.ramp, b), (ys + p.ramp, zb), (ys, t), (y_, t))])
        if side is None: side = extrude(c, sk.profiles.item(0), f'{x1 - x0} mm', NEW, 'guide rib', symmetric=True).bodies.item(0); side.name = f'rib {m:+d}'
        else: extrude(c, sk.profiles.item(0), f'{x1 - x0} mm', JOIN, 'step in above the shoulder', symmetric=True, bodies=[side])
    side = c.bRepBodies.itemByName(f'rib {m:+d}'); combine(c, side, [cone], ISECT, 'rib ends where the cone ends', keep=True)
pattern_bodies(c, [b_ for b_ in c.bRepBodies if b_.name.startswith('rib ') and b_.name != 'rib limit'], 6, 'ribs on all six faces')
c.features.removeFeatures.add(c.bRepBodies.itemByName('rib limit')).name = 'helper removed'
combine(c, c.bRepBodies.itemByName('collar'), [b_ for b_ in c.bRepBodies if b_.name != 'collar'], JOIN, 'ribs joined')
s = sketch(c, plane_at(c, 'z', p.foot - 1), 'mast hole'); hexagon(s, 0, 0, p.hole_af + 2 * p.hole_gap, p.foot - 1)
extrude(c, s.profiles.item(0), 'co_cone_to - co_foot + 2 mm', CUT, 'hex hole for the mast')
s = sketch(c, c.yZConstructionPlane, 'wire hole'); dim_d(s, circle(s, 0, 0, p.pin_hole / 2, p.pin_z), 'co_pin_hole')
extrude(c, s.profiles.item(0), '40 mm', CUT, 'cross hole for the wire', symmetric=True)
report(c); print(export_step(c, '23-collar')); print(picture('23-collar', only=occ)); save('part 23 layer 3 collar')
