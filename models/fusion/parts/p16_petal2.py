# Part 16: layer 2 petal (print 4). Same shape as frames12.petal2() (petals.petal, layer 2, no ledges, overlap as layer 1) in models/shells/source.
# Tree axes, in place, its middle towards +x (joint 2's frame; its 4 petals at -45 + 90 k deg there). A 0.5 mm folded wall lofted through 27 level slices
# (straight between neighbours, as the build123d loft is ruled), its edge bent in to overlap the next petal, a flat tab on joint 2's top plate with one bolt slot.
import sys, os, importlib, math, json; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
G = json.load(open(os.path.join(FOLDER, 'geo', 'petal2.json')))
D = dict(tab_t=G['tab']['t'], bolt_r=35.5, hole_d=3.6, slot=15.0)
C = dict(tab_t='tab under the motor holder', bolt_r='bolt circle', hole_d='slot width', slot='slot length (open to the middle)')
params('p2_', D, C); p = type('p', (), D)
c, occ = component('16 layer 2 petal')
profs = [section(c, sec, f'slice {k + 1} at z {sec["z"]:.1f}') for k, sec in enumerate(G['secs'])]
body = loft(c, profs[:2], NEW, 'wall 1').bodies.item(0); body.name = 'petal'
for k in range(1, len(profs) - 1): loft(c, profs[k:k + 2], JOIN, f'wall {k + 1}', bodies=[body])
T = G['tab']; z = T['z']
s = sketch(c, plane_at(c, 'z', z, 'plate top'), 'tab'); s.isComputeDeferred = True
poly(s, [(x, y, z) for x, y in T['outer'] + T['arc']]); s.isComputeDeferred = False
extrude(c, largest(s), 'p2_tab_t', JOIN, 'tab', bodies=[body])
s = sketch(c, plane_at(c, 'z', z), 'bolt slot'); circle(s, p.bolt_r, 0, p.hole_d / 2, z); rect(s, p.bolt_r - p.slot, -p.hole_d / 2, p.bolt_r, p.hole_d / 2, z)
extrude(c, profiles(s), '20 mm', CUT, 'bolt slot', symmetric=True, bodies=[body])
report(c); print(export_step(c, '16-petal2')); print(picture('16-petal2', only=occ)); save('part 16 layer 2 petal')
