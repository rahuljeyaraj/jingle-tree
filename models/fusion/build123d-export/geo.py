# Writes exact 2D outlines from the build123d parts to models/fusion/geo/<name>.json, for Fusion sketches (jt.draw).
# Each face: its loops (outer first), each loop a list of edges: line (2 points), arc (start, middle, end), circle (centre, radius, normal), spline (points).
import json; from pathlib import Path
from build123d import GeomType
OUT = Path(__file__).resolve().parents[1] / 'geo'
def edge(e):
    t = e.geom_type; P = lambda v: [round(v.X, 6), round(v.Y, 6), round(v.Z, 6)]
    if t == GeomType.LINE: return {'t': 'line', 'p': [P(e @ 0), P(e @ 1)]}
    if t == GeomType.CIRCLE:
        if e.is_closed: return {'t': 'circle', 'c': P(e.arc_center), 'r': e.radius}
        return {'t': 'arc', 'p': [P(e @ 0), P(e @ .5), P(e @ 1)]}
    n = max(12, int(e.length / .5)); return {'t': 'spline', 'p': [P(e @ (i / n)) for i in range(n + 1)]}
def dump(name, faces):
    OUT.mkdir(exist_ok=True); data = []
    for f in faces:
        loops = [f.outer_wire()] + list(f.inner_wires())
        data.append({'area': f.area, 'loops': [[edge(e) for e in w.order_edges()] for w in loops]})
    (OUT / (name + '.json')).write_text(json.dumps(data)); print('geo', name, len(data), 'faces', sum(len(l) for d in data for l in d['loops']), 'edges')
