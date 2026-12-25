# Exploding-view frames of the whole tree, for the Instructables GIF (2026-12-24). Moves occurrences, takes pictures, puts every part back; never saves.
import math, os, adsk.core, adsk.fusion, jt
Z0 = -153.0          # round base centre: stays put
KZ = 0.55            # vertical spread: each part rises KZ x its height above the base
RADIAL = {'14': 170, '16': 140, '15': 60, '17': 55, '19': 35, '21': 25, '21b': 25, '01': 15, '02': 25, '06': 25}   # mm out from the axis at full explode
def key(o): return o.component.name.split(' ')[0]
def plan():
    root = jt.design().rootComponent; out = []
    for o in root.occurrences:
        b = o.boundingBox; cx, cy, cz = [(a + c) * 5 for a, c in ((b.minPoint.x, b.maxPoint.x), (b.minPoint.y, b.maxPoint.y), (b.minPoint.z, b.maxPoint.z))]
        r = math.hypot(cx, cy); dr = RADIAL.get(key(o), 0) if r > 3 else 0
        dx, dy = (cx / r * dr, cy / r * dr) if dr else (0, 0)
        out.append((o, o.transform2.copy(), (dx, dy, KZ * (cz - Z0))))
    return out
def place(p, t):
    for o, m0, (dx, dy, dz) in p:
        m = m0.copy(); v = m.translation; v.x += jt.mm(dx * t); v.y += jt.mm(dy * t); v.z += jt.mm(dz * t); m.translation = v; o.transform2 = m
    adsk.doEvents(); jt.app.activeViewport.refresh()
EL, TZ = 18, 160
def ease(t): return t * t * (3 - 2 * t)
def frames(folder, ts, w=960, h=960, style=0):
    os.makedirs(folder, exist_ok=True); vp = jt.app.activeViewport; p = plan(); old = vp.visualStyle
    jt.app.userInterface.activeSelections.clear(); paths = []
    try:
        vp.visualStyle = style
        place(p, 1.0); cam = vp.camera; cam.isSmoothTransition = False
        el = math.radians(EL); tz = jt.mm(TZ); dist = jt.mm(1600)          # looks between two petals, a little from above
        cam.target = adsk.core.Point3D.create(0, 0, tz); cam.eye = adsk.core.Point3D.create(dist * math.cos(el), 0, tz + dist * math.sin(el))
        cam.upVector = adsk.core.Vector3D.create(0, 0, 1); vp.camera = cam; vp.fit(); cam = vp.camera; cam.isSmoothTransition = False
        for i, t in enumerate(ts):
            place(p, ease(t)); vp.camera = cam; f = os.path.join(folder, f'f{i:03d}.png'); vp.saveAsImageFile(f, w, h); paths.append(f)
    finally:
        place(p, 0.0); vp.visualStyle = old
    return paths

if __name__ == '__main__':     # run as a file: all frames of the exploding view (hold, apart, hold, together) into out/explode; puts every part back, does not save
    n = 28; ts = [0] * 6 + [i / n for i in range(n + 1)] + [1] * 10 + [1 - i / n for i in range(n + 1)]
    print(len(frames(os.path.join(jt.OUT, 'explode'), ts, w=1200, h=1200, style=0)), 'frames')
    print('pending snapshot:', jt.design().snapshots.hasPendingSnapshot)
