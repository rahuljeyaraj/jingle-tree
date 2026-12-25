# Checks a part built in Fusion against the build123d part it copies: volume, size, and the pieces that are in one and not the other.
#   compare.py <fusion step> <reference step>
import sys
from build123d import import_step
a, b = import_step(sys.argv[1]), import_step(sys.argv[2])
for n, s in (('fusion', a), ('build123d', b)):
    x = s.bounding_box(); print(f'{n:10s} volume {s.volume:10.1f} mm3  size', [round(v, 2) for v in (x.size.X, x.size.Y, x.size.Z)], ' min', [round(v, 2) for v in (x.min.X, x.min.Y, x.min.Z)])
try:
    tot = 0
    for n, d in (('only in fusion', a - b), ('only in build123d', b - a)):
        bits = [s for s in d.solids() if s.volume > .05]
        if any(s.volume > .5 * b.volume for s in bits): print(n, ': boolean failed, use the volumes above'); continue
        v = sum(s.volume for s in d.solids()); tot += v; print(f'{n}: {v:.2f} mm3')
        for s in sorted(bits, key=lambda s: -s.volume)[:6]: x = s.bounding_box(); print('   ', round(s.volume, 2), 'at', [round(t, 1) for t in (*x.min, *x.max)])
    print(f'differ by {100 * tot / b.volume:.3f} % of the part')
    common = (a & b).volume
    print(f'second check: shared {common:.1f} mm3, not shared {a.volume + b.volume - 2 * common:.2f} mm3 ({100 * (a.volume + b.volume - 2 * common) / b.volume:.3f} %)')
except Exception as ex: print("exact checks failed:", type(ex).__name__)
# third check, mesh booleans (manifold3d), not fooled by faces that touch
import numpy as np, manifold3d as mf
def man(s):
    v, t = s.tessellate(.005, .1); index, ids = {}, []
    for p in v: ids.append(index.setdefault((round(p.X, 4), round(p.Y, 4), round(p.Z, 4)), len(index)))
    f = [m for m in ((ids[i], ids[j], ids[k]) for i, j, k in t) if len(set(m)) == 3]
    return mf.Manifold(mf.Mesh(np.array(list(index), np.float32), np.array(f, np.uint32)))
A, B = man(a), man(b)
for n, d in (('only in fusion', A - B), ('only in build123d', B - A)):
    m = d.to_mesh(); v = d.volume(); print(f'mesh check, {n}: {v:.2f} mm3', ('at ' + str(np.asarray(m.vert_properties)[:, :3].min(0).round(1)) + ' to ' + str(np.asarray(m.vert_properties)[:, :3].max(0).round(1))) if v > .05 else '')
