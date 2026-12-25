# Where the 6 servos sit in the live tree: each is the ST3215 STEP (downloads/servo) placed by a Location. Prints them and writes geo/servos.json.
import sys, json; from pathlib import Path
MODELS = Path(__file__).resolve().parents[2]; NH = MODELS / 'turn-joint' / 'source' / 'new-holder'; sys.path.insert(0, str(NH))
src = (NH / 'live_tree.py').read_text(encoding='utf8')
src = src[:src.index('\nshow(*S')].replace("sys.path.insert(0, str(Path(__file__).resolve().parent))", '')
g = {'__file__': str(NH / 'live_tree.py'), '__name__': 'live_tree'}
exec(compile(src, str(NH / 'live_tree.py'), 'exec'), g)
from build123d import import_step
import numpy as np
def mat(loc):
    t = loc.wrapped.Transformation(); return [t.Value(i, j) for i in (1, 2, 3) for j in (1, 2, 3, 4)] + [0, 0, 0, 1]
def box(s): b = s.bounding_box(); return [round(v, 2) for v in (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)]
out = {}
def walk(c):
    if c.children and not (c.label or '').lower().endswith('servo') and 'servo' not in (c.label or '').lower(): [walk(k) for k in c.children]; return
    if 'servo' in (c.label or '').lower():
        # Fusion's servo (its own frame: horn face at the origin, shaft along +y) to the STEP's frame: x and z turned over, moved -25.5, +9.6
        T = np.array([[-1, 0, 0, -25.5], [0, 1, 0, 9.6], [0, 0, -1, 0], [0, 0, 0, 1]], float)
        out[c.label] = list((np.array(mat(c.location)).reshape(4, 4) @ T).ravel()); print(c.label, box(c), [round(v, 3) for v in out[c.label]])
for s in g['S']: walk(s)
(MODELS / 'fusion' / 'geo' / 'servos.json').write_text(json.dumps(out)); sys.exit()
st = import_step(str(MODELS.parent / 'downloads' / 'servo' / 'ST3215.step'))
print('STEP whole', box(st), 'loc', [round(v, 3) for v in mat(st.location)])
for c, so in zip(st.children, st.solids()): print('  ', c.label, round(so.volume, 1), box(so))
(MODELS / 'fusion' / 'geo' / 'servos.json').write_text(json.dumps(out))
