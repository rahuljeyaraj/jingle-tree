# Laid-out view: one of each part lying flat in a 3:2 grid, for the Instructables Fusion step (2026-12-25).
# Moves occurrences, hides copies and the section, takes pictures, then puts everything back; never saves.
import math, os, adsk.core, adsk.fusion, jt
GAP = 45.0   # mm between parts (room for a name under each)
def bodies(o):
    out = list(o.bRepBodies)
    for c in o.childOccurrences: out += bodies(c)
    return out
def box(o):
    """exact world box (mm) from Fusion's measure tool; the occurrence box is loose once a part is turned"""
    mmgr = jt.app.measureManager; lo = [1e9] * 3; hi = [-1e9] * 3
    xa, ya = adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0)
    bs = bodies(o)
    if not bs:
        b = o.boundingBox; return [b.minPoint.x * 10, b.minPoint.y * 10, b.minPoint.z * 10], [b.maxPoint.x * 10, b.maxPoint.y * 10, b.maxPoint.z * 10]
    for b in bs:
        ob = mmgr.getOrientedBoundingBox(b, xa, ya); c = ob.centerPoint; h = (ob.length / 2, ob.width / 2, ob.height / 2)
        for i, v in enumerate((c.x, c.y, c.z)):
            lo[i] = min(lo[i], (v - h[i]) * 10); hi[i] = max(hi[i], (v + h[i]) * 10)
    return lo, hi
def dims(o):
    lo, hi = box(o); return [hi[i] - lo[i] for i in range(3)]
def rot(m, deg, axis):
    r = adsk.core.Matrix3D.create(); r.setToRotation(math.radians(deg), axis, adsk.core.Point3D.create(0, 0, 0)); m.transformBy(r)
X, Y, Z = (adsk.core.Vector3D.create(*v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
def lay_flat(o):
    m0 = o.transform2.copy(); best = None
    for ax in range(-90, 91, 15):            # tip about X and Y: lowest height wins
        for ay in range(-90, 91, 15):
            m = m0.copy(); rot(m, ax, X); rot(m, ay, Y); o.transform2 = m; dx, dy, dz = dims(o)
            k = (round(dz, 1), dx * dy)
            if best is None or k < best[0]: best = (k, m)
    m1 = best[1]; best = None
    for az in range(0, 180, 5):              # then turn about Z: smallest footprint, long side along X
        m = m1.copy(); rot(m, az, Z); o.transform2 = m; dx, dy, dz = dims(o)
        k = (round(dx * dy, -1), dy)
        if best is None or k < best[0]: best = (k, m)
    o.transform2 = best[1]
def shelves(items, width):
    rows, row, x = [], [], 0.0
    for it in items:
        w = it[1][0]
        if row and x + w > width: rows.append(row); row, x = [], 0.0
        row.append(it); x += w + GAP
    if row: rows.append(row)
    W = max(sum(i[1][0] for i in r) + GAP * (len(r) - 1) for r in rows); H = sum(max(i[1][1] for i in r) for r in rows) + GAP * (len(rows) - 1)
    return rows, W, H
def pack(items, aspect=1.5):
    best = None
    for width in range(300, 2000, 10):
        rows, W, H = shelves(items, width); score = abs(math.log((W + 2 * GAP) / (H + 2 * GAP) / aspect))
        if best is None or score < best[0] - 1e-9: best = (score, rows, W, H)
    return best[1:]
def move_to(o, x, y):
    lo, hi = box(o); m = o.transform2.copy(); v = m.translation
    v.x += jt.mm(x - lo[0]); v.y += jt.mm(y - lo[1]); v.z += jt.mm(-lo[2]); m.translation = v; o.transform2 = m
def run(folder, w=1800, h=1200, tilts=(90, 60)):
    d = jt.design(); root = d.rootComponent; vp = jt.app.activeViewport; os.makedirs(folder, exist_ok=True)
    saved = [(o, o.transform2.copy(), o.isLightBulbOn) for o in root.occurrences]
    secs = [(a, a.isLightBulbOn) for a in d.analyses]; cam0 = vp.camera; style0 = vp.visualStyle
    jt.app.userInterface.activeSelections.clear(); paths = []
    try:
        for a, _ in secs: a.isLightBulbOn = False
        first = {}
        for o in root.occurrences:
            if o.component.name in first: o.isLightBulbOn = False
            else: first[o.component.name] = o
        items = []
        for name, o in first.items():
            lay_flat(o); items.append((o, dims(o), name))
        items.sort(key=lambda i: (-i[1][1], -i[1][0]))
        rows, W, H = pack(items)
        y = H
        for r in rows:
            rh = max(i[1][1] for i in r); x = (W - (sum(i[1][0] for i in r) + GAP * (len(r) - 1))) / 2
            for o, (dx, dy, dz), _ in r:
                move_to(o, x, y - rh + (rh - dy) / 2); x += dx + GAP
            y -= rh + GAP
        adsk.doEvents(); vp.refresh(); vp.visualStyle = 2
        cx, cy = jt.mm(W / 2), jt.mm(H / 2)
        for el in tilts:
            cam = vp.camera; cam.isSmoothTransition = False; cam.cameraType = 0; e = math.radians(el); dist = jt.mm(3000)
            cam.target = adsk.core.Point3D.create(cx, cy, 0)
            cam.eye = adsk.core.Point3D.create(cx, cy - dist * math.cos(e), dist * math.sin(e))
            cam.upVector = adsk.core.Vector3D.create(0, 1, 0) if el < 89 else adsk.core.Vector3D.create(0, 1, 0)
            if el >= 89: cam.eye = adsk.core.Point3D.create(cx, cy, dist)
            vp.camera = cam; vp.fit(); adsk.doEvents()
            f = os.path.join(folder, f'layout-el{el}.png'); vp.saveAsImageFile(f, w, h); paths.append(f)
        print('rows', [[i[2] for i in r] for r in rows]); print('W x H mm', round(W), round(H))
    finally:
        for o, m, on in saved: o.transform2 = m; o.isLightBulbOn = on
        for a, on in secs: a.isLightBulbOn = on
        vp.visualStyle = style0; vp.camera = cam0; adsk.doEvents(); vp.refresh()
    return paths

# ---- grouped by tier (2026-12-25) ----
import json
GROUPS = [('Base', ['25', '05']),
          ('Tier 1: hips and layer 1', ['04', '01', '02', '06', '03', '14', '15', '20', '21']),
          ('Tier 2: waist and layer 2', ['07', '09', '10', '16', '17', '22']),
          ('Tier 3: head, layer 3 and star', ['11', '12', '13', '18', '19', '23', '24'])]
ROTS = os.path.join(os.path.dirname(__file__), 'geo', 'layout_rot.json')
LABEL = 45.0   # mm band above each group for its name
def lay_flat_cached(o, cache):
    k = o.component.name; m = o.transform2.copy()
    if k in cache:
        ax, ay, az = cache[k]; rot(m, ax, X); rot(m, ay, Y); rot(m, az, Z); o.transform2 = m; return
    m0 = m; best = None
    for ax in range(-90, 91, 15):
        for ay in range(-90, 91, 15):
            m = m0.copy(); rot(m, ax, X); rot(m, ay, Y); o.transform2 = m; dx, dy, dz = dims(o)
            kk = (round(dz, 1), dx * dy)
            if best is None or kk < best[0]: best = (kk, ax, ay)
    _, ax, ay = best; best = None
    for az in range(0, 180, 5):
        m = m0.copy(); rot(m, ax, X); rot(m, ay, Y); rot(m, az, Z); o.transform2 = m; dx, dy, dz = dims(o)
        kk = (round(dx * dy, -1), dy)
        if best is None or kk < best[0]: best = (kk, az)
    az = best[1]; m = m0.copy(); rot(m, ax, X); rot(m, ay, Y); rot(m, az, Z); o.transform2 = m; cache[k] = (ax, ay, az)
def run_tiers(folder, w=2400, h=1600, aspect=1.5):
    d = jt.design(); root = d.rootComponent; vp = jt.app.activeViewport; os.makedirs(folder, exist_ok=True)
    cache = json.load(open(ROTS)) if os.path.exists(ROTS) else {}
    LWF = os.path.join(os.path.dirname(__file__), 'geo', 'label_mm.json'); LW = json.load(open(LWF)) if os.path.exists(LWF) else {}
    saved = [(o, o.transform2.copy(), o.isLightBulbOn) for o in root.occurrences]
    secs = [(a, a.isLightBulbOn) for a in d.analyses]; cam0 = vp.camera; style0 = vp.visualStyle
    jt.app.userInterface.activeSelections.clear(); out = {}
    try:
        for a, _ in secs: a.isLightBulbOn = False
        for o in root.occurrences: o.isLightBulbOn = False
        servos = [o for o in root.occurrences if o.component.name.startswith('ST3215')]
        def find(code):
            if code == 'ST3215': return servos.pop(0)
            return [o for o in root.occurrences if o.component.name.split(' ')[0] == code][0]
        groups = []
        for title, codes in GROUPS:
            items = []
            for c in codes:
                o = find(c); o.isLightBulbOn = True; lay_flat_cached(o, cache); dd = dims(o)
                items.append((o, [max(dd[0], LW.get(c, 0)), dd[1], dd[2], dd[0]], o.component.name))   # slot as wide as the part or its name label
            items.sort(key=lambda i: (-i[1][1], -i[1][0])); groups.append((title, items))
        json.dump(cache, open(ROTS, 'w'), indent=1)
        import random
        def best_rows(items, wd, tries=1500):
            rnd = random.Random(1); best = None; order = list(items)
            for k in range(tries):
                if k: rnd.shuffle(order)
                rows, gw, gh = shelves(order, wd)
                key = (round(gh), len(rows), gw)
                if best is None or key < best[0]: best = (key, [list(r) for r in rows], gw, gh)
            rows = sorted(best[1], key=lambda r: -max(i[1][1] for i in r))   # tallest row first
            return rows, best[2], best[3]
        tables = []
        for _, items in groups:
            t = []; last = None
            for wd in range(int(max(i[1][0] for i in items)) + 1, 1500, 10):
                gh = best_rows(items, wd, 300)[2]
                if last is None or gh < last - 0.5: t.append((wd, gh)); last = gh
            tables.append(t)
        def width_for(gi, ht):
            for wd, gh in tables[gi]:
                if gh <= ht: return best_rows(groups[gi][1], wd)
            return None
        best = None
        for ht in range(250, 1600, 5):
            cols = [width_for(gi, ht) for gi in range(len(groups))]
            if None in cols: continue
            W = sum(c[1] for c in cols) + 2 * GAP * (len(cols) - 1); H = ht + LABEL
            asp = W / H; sc = (0 if 1.42 <= asp <= 1.58 else 1, W * H if 1.42 <= asp <= 1.58 else abs(math.log(asp / aspect)))
            if best is None or sc < best[0]: best = (sc, cols, W, H, ht)
        _, cols, W, H, ht = best
        x0 = 0.0; labels = []
        for (title, _), (rows, gw, gh) in zip(groups, cols):
            labels.append((title, x0, gw, H)); y = ht
            for r in rows:
                rh = max(i[1][1] for i in r); rw = sum(i[1][0] for i in r) + GAP * (len(r) - 1); x = x0 + (gw - rw) / 2
                for o, (dx, dy, dz, tdx), _ in r: move_to(o, x + (dx - tdx) / 2, y - rh + (rh - dy) / 2); x += dx + GAP
                y -= rh + GAP
            x0 += gw + 2 * GAP
        adsk.doEvents(); vp.refresh(); vp.visualStyle = 2
        lo = [1e9] * 2; hi = [-1e9] * 2
        for o in root.occurrences:
            if o.isLightBulbOn:
                a, b = box(o); lo = [min(lo[i], a[i]) for i in range(2)]; hi = [max(hi[i], b[i]) for i in range(2)]
        cam = vp.camera; cam.isSmoothTransition = False; cam.cameraType = 0
        cam.target = adsk.core.Point3D.create(jt.mm(W / 2), jt.mm(H / 2), 0); cam.eye = adsk.core.Point3D.create(jt.mm(W / 2), jt.mm(H / 2), jt.mm(3000))
        cam.upVector = adsk.core.Vector3D.create(0, 1, 0); vp.camera = cam; vp.fit(); adsk.doEvents()
        f = os.path.join(folder, 'tiers-top.png'); vp.saveAsImageFile(f, w, h)
        parts = []
        for o in root.occurrences:
            if o.isLightBulbOn: a, b = box(o); parts.append((o.component.name.split(' ')[0], a, b))
        out = {'image': f, 'W': W, 'H': H, 'parts_lo': lo, 'parts_hi': hi, 'labels': labels, 'parts': parts}
        json.dump(out, open(os.path.join(folder, 'tiers.json'), 'w'), indent=1)
        print('W x H mm', round(W), round(H)); print([[i[2] for i in it] for _, it in groups])
    finally:
        for o, m, on in saved: o.transform2 = m; o.isLightBulbOn = on
        for a, on in secs: a.isLightBulbOn = on
        vp.visualStyle = style0; vp.camera = cam0; adsk.doEvents(); vp.refresh()
    return out

if __name__ == '__main__':     # run as a file: the laid-out view by tier into out/layout (then label_tiers.py --names on the PC); puts everything back, does not save
    print(run_tiers(os.path.join(jt.OUT, 'layout')))
    print('pending snapshot:', jt.design().snapshots.hasPendingSnapshot)
