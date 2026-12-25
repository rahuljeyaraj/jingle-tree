# Part 24: star with its cap (print 1). Same shape as cap3.star_c() in models/shells/source/layer-3/cap3.py.
# Tree axes (world). A hollow ten-point star (0.8 mm wall: each half a pyramid from the outline to a point), a neck with the slot for the blade and its LEDs,
# and a cap over layer 3's shell tip that blends from the shell's six folds into the neck (a smooth loft through 21 slices), a hole for the bent wire.
import sys, os, importlib, math, json; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
G = json.load(open(os.path.join(FOLDER, 'geo', 'star.json')))
D = dict(mid=G['C'] - G['DZ'], r_point=G['SR'], r_inner=G['SI'], half_t=G['SD'], wall=G['SW'], neck_x=G['NECK_X'], neck_y0=G['NECK_Y'][0], neck_y1=G['NECK_Y'][1], neck_top=G['NECK_TOP'],
         slot_x=G['SLOT_X'], slot_y0=G['SLOT_Y'][0], slot_y1=G['SLOT_Y'][1], tip=G['TIPZ'], pin_z=G['PIN_T'], pin_x=G['PIN_X1'], pin_hole=1.6)
C = dict(mid='star middle height', r_point='points from the middle', r_inner='inner corners from the middle', half_t='half the star thickness', wall='star wall',
         neck_x='neck half width', neck_top='neck top (inside the star)', slot_x='slot half width (blade 12 + 0.4)', tip='shell tip (the neck stands on it)', pin_z='bent wire height', pin_hole='hole for the bent 1.2 mm wire (was 2.2 for 2 mm wire)')
params('st3_', D, C); p = type('p', (), D)
c, occ = component('24 star')
def star(k, name):
    """the star k times its size: a ten-point outline, lofted to a point in front and one behind"""
    pts = [(math.sin(i * math.pi / 5) * (p.r_inner if i % 2 else p.r_point) * k, 0, p.mid + math.cos(i * math.pi / 5) * (p.r_inner if i % 2 else p.r_point) * k) for i in range(10)]
    tips = []
    for sg in (1, -1):
        y = sg * p.half_t * k; a = sketch(c, plane_at(c, 'y', y), f'{name} point {"back" if sg > 0 else "front"}'); a.sketchPoints.add(pt(a, (0, y, p.mid))); tips.append(a)
    s = sketch(c, c.xZConstructionPlane, f'{name} outline'); poly(s, pts); body = None
    for sg, a in zip((1, -1), tips):
        lf = c.features.loftFeatures; i = lf.createInput(NEW if body is None else JOIN); i.loftSections.add(s.profiles.item(0)); i.loftSections.add(a.sketchPoints.item(a.sketchPoints.count - 1)); i.isSolid = True
        if body is not None: i.participantBodies = [body]
        f = lf.add(i); f.name = f'{name} {"back" if sg > 0 else "front"} half'
        if body is None: body = f.bodies.item(0)
    return body
st = star(1, 'star'); st.name = 'star'
e = math.hypot(p.r_point - p.r_inner * math.cos(math.pi / 5), p.r_inner * math.sin(math.pi / 5)); s_ = p.r_point * p.r_inner * math.sin(math.pi / 5) / e; d0 = p.half_t * s_ / math.hypot(p.half_t, s_)
inner = star(1 - p.wall / d0, 'inside'); inner.name = 'inside'
combine(c, c.bRepBodies.itemByName('star'), [inner], CUT, 'hollow star (0.8 wall)')
s = sketch(c, plane_at(c, 'z', p.tip, 'shell tip'), 'neck'); rrect(s, 0, (p.neck_y0 + p.neck_y1) / 2, 2 * p.neck_x, p.neck_y1 - p.neck_y0, 2.5, p.tip)
extrude(c, s.profiles.item(0), 'st3_neck_top - st3_tip', JOIN, 'neck', bodies=[c.bRepBodies.itemByName('star')])
profs = []
for k, sec in enumerate(G['secs']):
    z = sec['z']; s = sketch(c, plane_at(c, 'z', z), f'cap slice {k + 1} at z {z:.1f}'); oc = adsk.core.ObjectCollection.create()
    for x, y in sec['pts']: oc.add(pt(s, (x, y, z)))
    oc.add(pt(s, (sec['pts'][0][0], sec['pts'][0][1], z))); sp = s.sketchCurves.sketchFittedSplines.add(oc); profs.append(s.profiles.item(0))
cap = loft(c, profs, NEW, 'cap: from the shell folds into the neck').bodies.item(0); cap.name = 'cap'
s1 = sketch(c, plane_at(c, 'z', G['TIP0'] - .01), 'tip room foot'); circle(s1, 0, 0, G['TIP_R0'] + G['CAP_GAP'] + .02, G['TIP0'] - .01)
s2 = sketch(c, plane_at(c, 'z', p.tip), 'tip room top'); circle(s2, 0, 0, G['PR'] + G['CAP_GAP'], p.tip)
room = loft(c, [s1.profiles.item(0), s2.profiles.item(0)], NEW, 'room for the shell tip').bodies.item(0)
combine(c, c.bRepBodies.itemByName('cap'), [room], CUT, 'room for the shell tip')
s = sketch(c, plane_at(c, 'z', G['Z0'] - .6), 'rim'); circle(s, 0, 0, G['TIP_R0'] + 1, G['Z0'] - .6)
extrude(c, s.profiles.item(0), 1.2, CUT, 'rim over the shell top', bodies=[c.bRepBodies.itemByName('cap')])
s = sketch(c, plane_at(c, 'z', p.tip - 1), 'cap slot'); rrect(s, 0, (p.slot_y0 + p.slot_y1) / 2, 2 * p.slot_x, p.slot_y1 - p.slot_y0, 1, p.tip - 1)
extrude(c, s.profiles.item(0), G['Z_RECT'] + 2 - p.tip, CUT, 'cap slot', bodies=[c.bRepBodies.itemByName('cap')])
combine(c, c.bRepBodies.itemByName('star'), [c.bRepBodies.itemByName('cap')], JOIN, 'cap joined')
s = sketch(c, plane_at(c, 'z', p.tip - 1), 'slot'); rrect(s, 0, (p.slot_y0 + p.slot_y1) / 2, 2 * p.slot_x, p.slot_y1 - p.slot_y0, 1, p.tip - 1)
extrude(c, s.profiles.item(0), 'st3_neck_top + 2 mm - st3_tip', CUT, 'slot for blade, LEDs and wires')
s = sketch(c, c.yZConstructionPlane, 'wire hole'); dim_d(s, circle(s, 0, 0, p.pin_hole / 2, p.pin_z), 'st3_pin_hole')
extrude(c, s.profiles.item(0), f'{2 * p.pin_x} mm', CUT, 'hole for the bent wire', symmetric=True)
report(c); print(export_step(c, '24-star')); print(picture('24-star', only=occ)); save('part 24 star')
