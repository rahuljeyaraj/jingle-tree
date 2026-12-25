# Where every printed part sits in the assembled tree (as live_tree.py shows it): for each solid of the live tree, find the Fusion part (fusion/ref/NN-*.step,
# same frame as the Fusion component) with the same volume, take the solid's placement, and check it: the part moved there must have the same box.
# Writes fusion/geo/placements.json: {part: [[16 numbers, row major, mm], ...]}, and lists the solids no part matched.
#   run with models/arm-rod-joint/source/.venv
import sys, json; from pathlib import Path
MODELS = Path(__file__).resolve().parents[2]; NH = MODELS / 'turn-joint' / 'source' / 'new-holder'; sys.path.insert(0, str(NH))
src = (NH / 'live_tree.py').read_text(encoding='utf8')
src = src[:src.index('\nshow(*S')].replace("sys.path.insert(0, str(Path(__file__).resolve().parent))", '')
g = {'__file__': str(NH / 'live_tree.py'), '__name__': 'live_tree'}
exec(compile(src, str(NH / 'live_tree.py'), 'exec'), g)
from build123d import import_step, Location, Rot
refs = {}
for f in sorted((MODELS / 'fusion' / 'out').glob('*.step')):       # the build123d reference (same frame as the Fusion part, checked by compare.py), else Fusion's own export
    r = MODELS / 'fusion' / 'ref' / f.name                            # (thin lofted shells read back up to 8 % off from Fusion's STEP); a part of 2 bodies (rod + ball): its biggest
    s = max(import_step(str(r if r.exists() else f)).solids(), key=lambda q: q.volume); refs[f.stem] = (s, s.volume, s.center())

def mat(loc):
    t = loc.wrapped.Transformation(); return [t.Value(i, j) for i in (1, 2, 3) for j in (1, 2, 3, 4)] + [0, 0, 0, 1]
def box(s): b = s.bounding_box(); return [b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z]

out, miss = {}, []
def walk(c, path):
    kids = list(c.children or [])
    if kids:
        for k in kids: walk(k, path + [c.label or ''])
        return
    for sol in c.solids():
        v = sol.volume; hit = None
        sc = None
        for n, (r, rv, rc) in refs.items():
            if abs(v - rv) < .005 * rv:        
                sc = sol.center() if sc is None else sc
                import math
                L0 = sol.location * r.location.inverse()         # the reference carries its own placement: live = L0 * reference
                c0 = (L0 * Location(rc)).position
                turn = math.degrees(math.atan2(sc.Y, sc.X) - math.atan2(c0.Y, c0.X))   # struts are built in place, each its own: a turn about z
                cands = [L0, Rot(0, 0, turn) * L0]
                def flat(q):          # the direction of the biggest flat face (a flat part lying mirrored: turn about a vertical line)
                    f = max([f for f in q.faces() if f.geom_type.name == 'PLANE'], key=lambda f: f.area, default=None); return f and f.normal_at()
                nl, nr = flat(sol), flat(r.moved(L0))
                if nl is not None and nr is not None and abs(nl.Z) < .01 and abs(nr.Z) < .01:
                    for extra in (0, 180):
                        R = Rot(0, 0, math.degrees(math.atan2(nl.Y, nl.X) - math.atan2(nr.Y, nr.X)) + extra) * L0
                        cands.append(Location(sc - (R * Location(rc)).position) * R)
                for loc in cands:
                    if (loc * Location(rc)).position.sub(sc).length > .5: continue    # centre of mass first (cheap), then the box
                    if max(abs(x - y) for x, y in zip(box(r.moved(loc)), box(sol))) < .1: hit = (n, loc); break
                if hit: break
        if hit: out.setdefault(hit[0], []).append(mat(hit[1]))
        elif v > 50: miss.append((' / '.join(path[1:] + [c.label or '']), round(v, 1), [round(x) for x in box(sol)]))
for s in g['S']: walk(s, [])
(MODELS / 'fusion' / 'geo' / 'placements.json').write_text(json.dumps(out))
for n in refs: print(f'{n:28s}', len(out.get(n, [])))
print('\nnot matched (over 50 mm3):')
for m in miss: print(' ', m)
