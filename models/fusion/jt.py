# Helpers for building the Jingle Tree in Fusion with a real timeline: user parameters, sketches, extrudes, revolves, cuts.
# Sizes are in mm here; Fusion's API works in cm, so every length goes through mm().
# Part scripts: models/fusion/parts/*.py. They run inside Fusion through the Fusion Script Runner add-in (tools/fusion-script-runner).
import adsk.core, adsk.fusion, math, os
app = adsk.core.Application.get()
V = adsk.core.ValueInput
F = adsk.fusion.FeatureOperations
NEW, JOIN, CUT, ISECT = F.NewBodyFeatureOperation, F.JoinFeatureOperation, F.CutFeatureOperation, F.IntersectFeatureOperation
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')

def design(): return adsk.fusion.Design.cast(app.activeProduct)
def mm(x): return x / 10.0
def P(x, y, z=0.0): return adsk.core.Point3D.create(mm(x), mm(y), mm(z))

def param(name, value, comment='', unit='mm'):
    """a user parameter, made once; a later run sets its value again"""
    ups = design().userParameters; e = f'{value} {unit}' if unit else str(value)
    p = ups.itemByName(name)
    if p: p.expression = e
    else: p = ups.add(name, V.createByString(e), unit, comment)
    return p
def params(prefix, d, comments=None):
    """many parameters at once: {name: mm}; names get the part's prefix"""
    for k, v in d.items(): param(prefix + k, v, (comments or {}).get(k, ''))
def val(name): return design().userParameters.itemByName(name).value * 10   # mm

def component(name):
    """a new, empty component under the root, replacing an older one of the same name (so a part can be built again)"""
    root = design().rootComponent
    for o in list(root.occurrences):
        if o.component.name == name: o.deleteMe()
    global _START, _COMP
    _START = design().timeline.count
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = name; _COMP = occ.component
    return occ.component, occ
_START = _COMP = None
def tidy():
    """the last part's steps in one collapsed timeline group named after it; its sketches and construction planes hidden"""
    tl = design().timeline
    if _COMP is None or tl.count - 1 <= _START: return
    g = tl.timelineGroups.add(_START, tl.count - 1); g.name = _COMP.name; g.isCollapsed = True
    for k in _COMP.sketches: k.isVisible = False
    for k in _COMP.constructionPlanes: k.isLightBulbOn = False

def plane(c, which='xy', offset=None):
    base = {'xy': c.xYConstructionPlane, 'xz': c.xZConstructionPlane, 'yz': c.yZConstructionPlane}[which] if isinstance(which, str) else which
    if offset is None: return base
    i = c.constructionPlanes.createInput(); i.setByOffset(base, V.createByString(str(offset) if isinstance(offset, str) else f'{offset} mm'))
    return c.constructionPlanes.add(i)

def sketch(c, pl, name):
    s = c.sketches.add(pl); s.name = name; return s
def pt(s, a):
    """a 2-tuple is in the sketch's own x, y; a 3-tuple is a point of the component (x, y, z), turned into the sketch's frame"""
    return s.modelToSketchSpace(P(*a)) if len(a) == 3 else P(*a)
def circle(s, x, y, r, z=None): return s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (x, y) if z is None else (x, y, z)), mm(r))
def line(s, a, b, construction=False):
    l = s.sketchCurves.sketchLines.addByTwoPoints(pt(s, a), pt(s, b)); l.isConstruction = construction; return l
def poly(s, pts, close=True):
    q = list(pts) + ([pts[0]] if close else []); L = s.sketchCurves.sketchLines; out = []
    for a, b in zip(q, q[1:]): out.append(L.addByTwoPoints(out[-1].endSketchPoint if out else pt(s, a), pt(s, b)))
    if close: out[-1].endSketchPoint.merge(out[0].startSketchPoint)
    return out
def arc3(s, a, m, b): return s.sketchCurves.sketchArcs.addByThreePoints(pt(s, a), pt(s, m), pt(s, b))
def arc_c(s, c, a, sweep_deg): return s.sketchCurves.sketchArcs.addByCenterStartSweep(pt(s, c), pt(s, a), math.radians(sweep_deg))
def edges(c, test, body=None):
    """edges of the component's bodies (mm): test(start, end, length) with start/end as (x, y, z)"""
    oc = adsk.core.ObjectCollection.create()
    for b in ([body] if body else c.bRepBodies):
        for e in b.edges:
            a, z = e.startVertex.geometry, e.endVertex.geometry
            if test((a.x * 10, a.y * 10, a.z * 10), (z.x * 10, z.y * 10, z.z * 10), e.length * 10): oc.add(e)
    return oc
def chamfer(c, es, d, name=None, chain=False):
    ch = c.features.chamferFeatures; i = ch.createInput2(); i.chamferEdgeSets.addEqualDistanceChamferEdgeSet(es, V.createByString(d if isinstance(d, str) else f'{d} mm'), chain)
    f = ch.add(i)
    if name: f.name = name
    return f
def fillet(c, es, r, name=None, chain=False):
    fi = c.features.filletFeatures; i = fi.createInput(); i.addConstantRadiusEdgeSet(es, V.createByString(r if isinstance(r, str) else f'{r} mm'), chain)
    f = fi.add(i)
    if name: f.name = name
    return f
def dim_d(s, circ, expr):
    """diameter dimension on a sketch circle, driven by a parameter expression"""
    c = circ.centerSketchPoint.geometry; d = s.sketchDimensions.addDiameterDimension(circ, adsk.core.Point3D.create(c.x + circ.radius, c.y + circ.radius, 0))
    d.parameter.expression = expr; return d

def profiles(s, keep=None):
    """the sketch's profiles in one collection; keep(centroid_mm, area_mm2) picks some"""
    oc = adsk.core.ObjectCollection.create()
    for p in s.profiles:
        a = p.areaProperties(adsk.fusion.CalculationAccuracy.HighCalculationAccuracy); c = a.centroid
        if keep is None or keep((c.x * 10, c.y * 10), a.area * 100): oc.add(p)
    return oc
def largest(s):
    return max(s.profiles, key=lambda p: p.areaProperties().area)

def extrude(c, prof, dist, op=NEW, name=None, start=None, symmetric=False, bodies=None):
    """dist: mm number or parameter expression; negative numbers go the other way; 'all' = through all"""
    ex = c.features.extrudeFeatures; i = ex.createInput(prof, op)
    if dist == 'all':
        i.setAllExtent(adsk.fusion.ExtentDirections.SymmetricExtentDirection if symmetric else adsk.fusion.ExtentDirections.PositiveExtentDirection)
    elif symmetric:
        i.setSymmetricExtent(V.createByString(dist if isinstance(dist, str) else f'{dist} mm'), True)
    else:
        neg = not isinstance(dist, str) and dist < 0
        d = adsk.fusion.DistanceExtentDefinition.create(V.createByString(dist if isinstance(dist, str) else f'{abs(dist)} mm'))
        i.setOneSideExtent(d, adsk.fusion.ExtentDirections.NegativeExtentDirection if neg else adsk.fusion.ExtentDirections.PositiveExtentDirection)
    if start is not None:
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(V.createByString(start if isinstance(start, str) else f'{start} mm'))
    if bodies is None and op != NEW: bodies = list(c.bRepBodies)          # a cut or join touches this part's own bodies only, never another part's
    if bodies is not None: i.participantBodies = bodies
    f = ex.add(i)
    if name: f.name = name
    return f

def revolve(c, prof, axis, op=NEW, name=None, angle='360 deg', bodies=None):
    rv = c.features.revolveFeatures; i = rv.createInput(prof, axis, op); i.setAngleExtent(False, V.createByString(angle))
    if bodies is None and op != NEW: bodies = list(c.bRepBodies)
    if bodies is not None: i.participantBodies = bodies
    f = rv.add(i)
    if name: f.name = name
    return f

def report(c, label=None):
    """volume (g in PLA, 1.24 g/cm3) and size of each body, as the build123d checks print them"""
    for b in c.bRepBodies:
        bb = b.boundingBox; v = b.physicalProperties.volume * 1000   # mm3
        print(f'{label or c.name} / {b.name}: {v * 1.24e-3:.2f} g, volume {v:.1f} mm3, min', [round(t * 10, 2) for t in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z)],
              'max', [round(t * 10, 2) for t in (bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)], '| timeline', design().timeline.count)

def export_step(c, name):
    os.makedirs(OUT, exist_ok=True); path = os.path.join(OUT, name + '.step')
    em = design().exportManager; em.execute(em.createSTEPExportOptions(path, c)); return path

def picture(name, view='iso', w=1200, h=900, only=None):
    """a PNG of the view; only = an occurrence: the others are hidden for the picture and shown again after"""
    os.makedirs(OUT, exist_ok=True); vp = app.activeViewport
    if only is not None:
        for k in only.component.sketches: k.isVisible = False
        for k in only.component.constructionPlanes: k.isLightBulbOn = False
        hid = [o for o in design().rootComponent.occurrences if o != only and o.isLightBulbOn]
        for o in hid: o.isLightBulbOn = False
        try: return picture(name, view, w, h)
        finally:
            for o in hid: o.isLightBulbOn = True
    vp.viewOrientation = {'iso': adsk.core.ViewOrientations.IsoTopRightViewOrientation, 'top': adsk.core.ViewOrientations.TopViewOrientation,
                          'front': adsk.core.ViewOrientations.FrontViewOrientation}[view]
    vp.fit(); path = os.path.join(OUT, name + '.png'); vp.saveAsImageFile(path, w, h); return path

def clear():
    """empties the design: every part and timeline item (the parameters stay)"""
    d = design()
    for o in list(d.rootComponent.occurrences): o.deleteMe()
    tl = d.timeline
    for i in reversed(range(tl.count)):
        try: tl.item(i).entity.deleteMe()
        except Exception: pass
    return tl.count

def save(note):
    """saves the open design (a new version in its Fusion project) with a note"""
    tidy(); ok = app.activeDocument.save(note); print('saved:', note, ok); return ok

def plane_at(c, axis, value, name=None):
    """a construction plane square to axis 'x', 'y' or 'z', at that coordinate (mm), whatever way Fusion's own plane faces"""
    base = {'x': c.yZConstructionPlane, 'y': c.xZConstructionPlane, 'z': c.xYConstructionPlane}[axis]; k = 'xyz'.index(axis)
    for sgn in (1, -1):
        i = c.constructionPlanes.createInput(); i.setByOffset(base, V.createByString(f'{sgn * value} mm')); pl = c.constructionPlanes.add(i)
        o = pl.geometry.origin; n = pl.geometry.normal; at = (o.x * n.x + o.y * n.y + o.z * n.z) * 10 * [n.x, n.y, n.z][k]
        if abs(at - value) < 1e-6 or value == 0:
            if name: pl.name = name
            return pl
        pl.deleteMe()
    raise ValueError('plane_at failed')

def pattern(c, feats, n=3, name=None, axis=None):
    """circular pattern of features about the component's z axis (or axis)"""
    oc = adsk.core.ObjectCollection.create()
    for f in feats: oc.add(f)
    cp = c.features.circularPatternFeatures; i = cp.createInput(oc, axis or c.zConstructionAxis)
    i.quantity = V.createByReal(n); i.totalAngle = V.createByString('360 deg'); i.isSymmetric = False; f = cp.add(i)
    if name: f.name = name
    return f

def draw(s, name, z=None):
    """draws the faces of models/fusion/geo/<name>.json in sketch s (points are in the component's axes; z overrides their height)"""
    import json
    data = json.load(open(os.path.join(os.path.dirname(OUT), 'geo', name + '.json')))
    Q = lambda p: tuple(p[:2]) + ((p[2] if z is None else z),)
    for f in data:
        for loop in f['loops']:
            for e in loop:
                if e['t'] == 'line': line(s, Q(e['p'][0]), Q(e['p'][1]))
                elif e['t'] == 'arc': arc3(s, *[Q(q) for q in e['p']])
                elif e['t'] == 'circle': circle(s, e['c'][0], e['c'][1], e['r'], Q(e['c'])[2])
                else:
                    oc = adsk.core.ObjectCollection.create()
                    for q in e['p']: oc.add(pt(s, Q(q)))
                    s.sketchCurves.sketchFittedSplines.add(oc)
    return data

def plane3(c, o, x, y, name=None):
    """a construction plane through point o (mm) with directions x and y in it (unit vectors), from a sketch of 3 points"""
    s = c.sketches.add(c.xYConstructionPlane); s.name = (name or 'plane') + ' points'
    pts = [s.sketchPoints.add(s.modelToSketchSpace(P(*q))) for q in (o, [o[k] + 10 * x[k] for k in range(3)], [o[k] + 10 * y[k] for k in range(3)])]
    i = c.constructionPlanes.createInput(); i.setByThreePoints(*pts); pl = c.constructionPlanes.add(i)
    if name: pl.name = name
    s.isVisible = False; return pl
def combine(c, target, tools, op=JOIN, name=None, keep=False):
    oc = adsk.core.ObjectCollection.create()
    for b in tools: oc.add(b)
    i = c.features.combineFeatures.createInput(target, oc); i.operation = op; i.isKeepToolBodies = keep; f = c.features.combineFeatures.add(i)
    if name: f.name = name
    return f
def pattern_bodies(c, bodies, n=3, name=None):
    oc = adsk.core.ObjectCollection.create()
    for b in bodies: oc.add(b)
    cp = c.features.circularPatternFeatures; i = cp.createInput(oc, c.zConstructionAxis)
    i.quantity = V.createByReal(n); i.totalAngle = V.createByString('360 deg'); f = cp.add(i)
    if name: f.name = name
    return f

def by_area(s, area, tol=.02):
    """the sketch's profile whose area (mm2) is closest to area"""
    best = min(s.profiles, key=lambda p: abs(p.areaProperties().area * 100 - area))
    a = best.areaProperties().area * 100
    if abs(a - area) > tol * area: raise ValueError(f'no profile of area {area:.1f} (closest {a:.1f})')
    return best
def move(c, bodies, rot_z=0, rot_x=0, to=(0, 0, 0), name=None):
    """a Move feature: turn the bodies about x (deg), then about z (deg), then shift them by to (mm)"""
    m = adsk.core.Matrix3D.create(); r = adsk.core.Matrix3D.create()
    if rot_x: r.setToRotation(math.radians(rot_x), adsk.core.Vector3D.create(1, 0, 0), adsk.core.Point3D.create(0, 0, 0)); m.transformBy(r)
    if rot_z: r = adsk.core.Matrix3D.create(); r.setToRotation(math.radians(rot_z), adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0)); m.transformBy(r)
    t = adsk.core.Matrix3D.create(); t.translation = adsk.core.Vector3D.create(mm(to[0]), mm(to[1]), mm(to[2])); m.transformBy(t)
    oc = adsk.core.ObjectCollection.create()
    for b in bodies: oc.add(b)
    i = c.features.moveFeatures.createInput2(oc); i.defineAsFreeMove(m); f = c.features.moveFeatures.add(i)
    if name: f.name = name
    return f

def mirror(c, feats, pl=None, name=None):
    """mirror features across a plane (default: the component's YZ plane)"""
    oc = adsk.core.ObjectCollection.create()
    for f in feats: oc.add(f)
    i = c.features.mirrorFeatures.createInput(oc, pl or c.yZConstructionPlane); f = c.features.mirrorFeatures.add(i)
    if name: f.name = name
    return f
def rect(s, x0, y0, x1, y1, z=None):
    """an axis-aligned rectangle; with z the points are in the component's axes"""
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return poly(s, [a + (z,) for a in q] if z is not None else q)

def hexagon(s, cx, cy, af, z=None, turn=30):
    """a six-sided outline, af across flats; turn 30: flats square to x (build123d's Rot(0, 0, 30) * RegularPolygon)"""
    R = af / math.sqrt(3); q = [(cx + R * math.cos(math.radians(turn + 60 * j)), cy + R * math.sin(math.radians(turn + 60 * j))) for j in range(6)]
    return poly(s, [a + (z,) for a in q] if z is not None else q)

def loft(c, profs, op=NEW, name=None, bodies=None):
    lf = c.features.loftFeatures; i = lf.createInput(op)
    for p in profs: i.loftSections.add(p)
    i.isSolid = True
    if bodies is None and op != NEW: bodies = list(c.bRepBodies)
    if bodies is not None: i.participantBodies = bodies
    f = lf.add(i)
    if name: f.name = name
    return f
def section(c, sec, name):
    """a level slice from petal_sections.py: a sketch on a plane at its height with its lines and arcs; returns its profile"""
    z = sec['z']; s = sketch(c, plane_at(c, 'z', z), name); s.isComputeDeferred = True; P = sec['pts']; pts = {}
    def sp(i):
        if i not in pts: pts[i] = pt(s, (P[i][0], P[i][1], z))
        return pts[i]
    first = {}
    for e in sec['edges']:
        if e[0] == 'line': g = s.sketchCurves.sketchLines.addByTwoPoints(sp(e[1]), sp(e[2])); a, b = g.startSketchPoint, g.endSketchPoint; ends = (e[1], e[2])
        else: g = s.sketchCurves.sketchArcs.addByThreePoints(sp(e[1]), pt(s, (P[e[2]][0], P[e[2]][1], z)), sp(e[3])); a, b = g.startSketchPoint, g.endSketchPoint; ends = (e[1], e[3])
        for k in ends:
            if isinstance(pts[k], adsk.core.Point3D):                     # later curves start from this sketch point, so the loop is closed (arcs may come out reversed)
                w = pts[k]; pts[k] = min((a, b), key=lambda q: q.geometry.distanceTo(w))
    s.isComputeDeferred = False
    return largest(s)

class Frame:
    """a tilted frame (origin o, unit x and z; y = z cross x), its plane in Fusion made from 3 points, and boxes ('slabs') drawn in it"""
    def __init__(s, c, o, x, z, name):
        s.c, s.o, s.X, s.Z = c, o, x, z; s.Y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
        s.pl = plane3(c, o, s.X, s.Y, name); n = s.pl.geometry.normal; s.sg = 1 if n.x * z[0] + n.y * z[1] + n.z * z[2] > 0 else -1
    def W(s, x, y, z=0.): return tuple(s.o[k] + x * s.X[k] + y * s.Y[k] + z * s.Z[k] for k in range(3))
    def slab(s, x0, x1, y0, y1, z0, z1, op, name, bodies=None, rects=None):
        """boxes from x0..x1, y0..y1 (or several: rects = [(x0, x1, y0, y1)]) and z0..z1 in the frame, as one sketch and one extrude"""
        sk = sketch(s.c, s.pl, name)
        for a0, a1, b0, b1 in (rects or [(x0, x1, y0, y1)]): poly(sk, [s.W(a0, b0), s.W(a1, b0), s.W(a1, b1), s.W(a0, b1)])
        ex = s.c.features.extrudeFeatures; i = ex.createInput(profiles(sk), op)
        i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(V.createByString(f'{z1 - z0} mm')), adsk.fusion.ExtentDirections.PositiveExtentDirection if s.sg > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(V.createByString(f'{s.sg * z0} mm'))
        if bodies is None and op != NEW: bodies = list(s.c.bRepBodies)
        if bodies is not None: i.participantBodies = bodies
        f = ex.add(i); f.name = name; return f

def rrect(s, cx, cy, w, h, r, z):
    """a rectangle with round corners (build123d's RectangleRounded), centred at cx, cy"""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2; k = r * (1 - math.sqrt(.5))
    line(s, (x0 + r, y0, z), (x1 - r, y0, z)); arc3(s, (x1 - r, y0, z), (x1 - k, y0 + k, z), (x1, y0 + r, z))
    line(s, (x1, y0 + r, z), (x1, y1 - r, z)); arc3(s, (x1, y1 - r, z), (x1 - k, y1 - k, z), (x1 - r, y1, z))
    line(s, (x1 - r, y1, z), (x0 + r, y1, z)); arc3(s, (x0 + r, y1, z), (x0 + k, y1 - k, z), (x0, y1 - r, z))
    line(s, (x0, y1 - r, z), (x0, y0 + r, z)); arc3(s, (x0, y0 + r, z), (x0 + k, y0 + k, z), (x0 + r, y0, z))
def loft_chain(c, secs, name, op_first=NEW, target=None):
    """a ruled loft through level slices: one straight loft between each two neighbours, all joined into one body"""
    profs = [section(c, sec, f'{name} slice {k + 1} at z {sec["z"]:.1f}') for k, sec in enumerate(secs)]
    body = loft(c, profs[:2], NEW, f'{name} 1').bodies.item(0)
    for k in range(1, len(profs) - 1): loft(c, profs[k:k + 2], JOIN, f'{name} {k + 1}', bodies=[body])
    return body
