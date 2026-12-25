# Writes layer 3's shell slices (outside and inside lofts, as tip3.shell_t builds them) to models/fusion/geo/shell3.json, for Fusion.
import sys, json; from pathlib import Path
M = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(M / 'shells/source/layer-3')]
import tip3 as t, layer3 as l3, numpy as np
L = l3.L
def dump(sec, z):
    P = [[float(a), float(b)] for a, b in np.asarray(sec)]; mids = set(sec.mids); E = []; i = 0; m = len(P)
    while i < m:
        if i + 1 in mids: E.append(['arc', i, i + 1, (i + 2) % m]); i += 2
        else: E.append(['line', i, (i + 1) % m]); i += 1
    return {'z': float(z), 'pts': P, 'edges': E}
zs = list(np.linspace(L.hem, 387, 14)); zi = [L.hem - .01, *np.linspace(L.hem, 385, 14)[1:]]
out = {'outer': [dump(l3.ring(z), z) for z in zs], 'inner': [dump(l3.inner(max(z, L.hem), l3.WALL), z) for z in zi],
       'PR': t.PR, 'PIPE0': t.PIPE0, 'TIPZ': t.TIPZ, 'WEB_T': t.WEB_T, 'AF': t.AF, 'GAP': t.GAP, 'HEX_T': t.HEX_T, 'SL': t.SL, 'CHS': t.CHS}
(M / 'fusion/geo/shell3.json').write_text(json.dumps(out)); print('outer', len(out['outer']), 'inner', len(out['inner']), 'edges', len(out['outer'][0]['edges']), {k: v for k, v in out.items() if k not in ('outer', 'inner')}, 'hem', L.hem)
