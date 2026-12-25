# The whole tree from the parts built in Fusion: every part placed where live_tree.py has it (fusion/geo/placements.json, from placements.py),
# copies added for the parts printed more than once (3 arms, 3 rods, 6 inserts, 8 + 8 + 6 strip supports, 4 + 4 petals, 2 brackets, 2 + 1 struts).
# The positions go into the timeline as one snapshot. Run again: the copies are made again, nothing doubles.
import sys, os, importlib, json; FOLDER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
P = json.load(open(os.path.join(FOLDER, 'geo', 'placements.json')))
root = design().rootComponent; tl = design().timeline; start = tl.count

def matrix(m):
    a = list(m); a[3], a[7], a[11] = mm(a[3]), mm(a[7]), mm(a[11])    # mm to cm
    x = adsk.core.Matrix3D.create(); x.setWithArray(a); return x

comps = {}
for o in root.occurrences: comps.setdefault(o.component.name.split(' ')[0], o.component)
n_occ, firsts = 0, []
for key, ms in sorted(P.items()):                                    # copies first: adding an occurrence drops moves not yet in a snapshot
    c = comps.get(key.split('-')[0])
    if c is None: print('no component for', key); continue
    occs = [o for o in root.occurrences if o.component == c]
    for o in occs[1:]: o.deleteMe()                                   # copies from an earlier run
    for m in ms[1:]: root.occurrences.addExistingComponent(c, matrix(m)); n_occ += 1
    firsts.append((occs[0], ms[0])); print(f'{c.name}: {len(ms)}')
for o, m in firsts: o.transform2 = matrix(m); n_occ += 1             # then the part as built moves into place
if design().snapshots.hasPendingSnapshot: design().snapshots.add()
bad = [o.component.name for o, m in firsts if max(abs(a - b) for a, b in zip(o.transform2.asArray(), matrix(m).asArray())) > 1e-6]
print('parts not where they should be:', bad or 'none')
if tl.count - 1 > start:
    g = tl.timelineGroups.add(start, tl.count - 1); g.name = 'assembly: every part in place'
print('placed', n_occ, 'parts')
b = root.boundingBox; print('tree size mm', [round((b.maxPoint.x - b.minPoint.x) * 10), round((b.maxPoint.y - b.minPoint.y) * 10), round((b.maxPoint.z - b.minPoint.z) * 10)],
                            'z', round(b.minPoint.z * 10, 1), 'to', round(b.maxPoint.z * 10, 1))
print(picture('tree-assembled', 'iso')); print(picture('tree-assembled-front', 'front'))
print(export_step(root, 'tree-assembled'))
ok = app.activeDocument.save('assembly: every part in place'); print('saved', ok)
