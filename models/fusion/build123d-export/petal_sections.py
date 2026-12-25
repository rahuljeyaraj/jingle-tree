# Writes a petal's level slices (the loft's sections) and its tab outline to models/fusion/geo/<name>.json, for Fusion.
#   petal_sections.py 1|2
import sys, json, math; from pathlib import Path
M = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(M / 'fusion' / 'build123d-export'), str(M / 'shells/source/led-frames'), str(M / 'turn-joint/source/new-holder')]
import frames12 as F, holder3 as h, numpy as np
pt = F.pt; n = sys.argv[1]
if n == '1': L, v, dz, tabf = pt.L1, pt.V(), 0.0, pt.tab; v.bar_z = ()
else: L, v, dz, tabf = h.L2, F.vals2(), h.L2.dz, h.tab2
zs = pt.heights(L, v, L.top); secs = []
for z in zs:
    s = pt.body_sec(L, v, z); P = [[float(a), float(b)] for a, b in np.asarray(s)]; mids = set(s.mids); E = []; i = 0; m = len(P)
    while i < m:
        if i + 1 in mids: E.append(['arc', i, i + 1, (i + 2) % m]); i += 2
        else: E.append(['line', i, (i + 1) % m]); i += 1
    secs.append({'z': z + dz, 'pts': P, 'edges': E})
O = np.array(pt.outline(L, L.top)); tn = lambda a: np.array([-math.sin(a), math.cos(a)]); a = 2 * L.al
arc = [v.tab_in * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(a, -a, 25)]
O[0] += tn(-a) * v.seam; O[-1] -= tn(a) * v.seam; arc[0] = arc[0] - tn(a) * v.seam; arc[-1] = arc[-1] + tn(-a) * v.seam
tab = {'z': L.top + dz, 't': v.tab_t, 'outer': [[float(x), float(y)] for x, y in O], 'arc': [[float(x), float(y)] for x, y in arc], 'tab_in': v.tab_in}
out = M / 'fusion' / 'geo' / f'petal{n}.json'; out.write_text(json.dumps({'secs': secs, 'tab': tab}))
print('petal', n, len(secs), 'sections, z', round(zs[0] + dz, 2), 'to', round(zs[-1] + dz, 2), '| edges a section', sorted(set(len(s['edges']) for s in secs)), '| arcs', sorted(set(sum(e[0] == 'arc' for e in s['edges']) for s in secs)),
      '| tab z', tab['z'], 't', tab['t'], 'outline pts', len(O), '| phase', v.phase, 'hole_r', v.hole_r, 'hole_d', v.hole_d)
