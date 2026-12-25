# The servo stand (side walls, front and rear posts, horn clearance, plug notch, M2 screw holes) as Fusion features: parts2.stand() in
# models/stacked-joint/source/parts2.py. Built in its own frame (z=0 where the servo stands, shaft along x, front +x) as a body of its own,
# so a part can move it into place and join it. Its sizes are the user parameters st_*.
import math
from jt import *
D = dict(pocket_w=25.1, wall=2.5, wall_h=10.0, post_t=2.5, post_top=29.7, post_in=7.2, rear_in=9.6, rear_gap=0.225, relief_r=10.8, f_face=15.5, r_face=16.575, shaft=35.2,
         m2_hole=2.2, m2_cb=4.5, m2_cb_deep=0.5, m2_y=10.25, m2_up=26.9, m2_low=6.2, ramp=13.0, plug_w=11.0, plug_a0=10.8, plug_a1=18.5)
C = dict(pocket_w='servo pocket width', wall='side wall', post_top='post height', f_face='centre to the front posts', r_face='centre to the servo rear face', shaft='servo shaft height',
         relief_r='clearance round the horn', m2_y='M2 screws from the middle', plug_w='cable plug notch', ramp='side wall ramp')
def stand(c, tag=''):
    """returns the stand's bodies (6: two walls, two front posts, two rear posts), all cut"""
    params('st_', D, C); p = type('p', (), D)
    w = p.pocket_w / 2; yo = w + p.wall; f0, f1 = p.f_face, p.f_face + p.post_t; r0 = p.r_face + p.rear_gap; r1 = r0 + p.post_t; body = None; feats = []
    def ex(sk, dist, op, name, **k):
        f = extrude(c, profiles(sk), dist, op, f'{name}{tag}', bodies=None if op == NEW else bs, **k); return f
    for sg in (-1, 1):
        y = sg * (w + p.wall / 2); s = sketch(c, plane_at(c, 'y', y), f'stand side wall{tag}')
        poly(s, [(x, y, z) for x, z in ((-r1, 0), (-r1, p.post_top), (-r1 + 5, p.post_top), (-r1 + p.ramp, p.wall_h), (f1 - p.ramp, p.wall_h), (f1 - 5, p.post_top), (f1, p.post_top), (f1, 0))])
        feats.append(ex(s, 'st_wall', NEW, 'stand side wall', symmetric=True))
    s = sketch(c, plane_at(c, 'x', f0), f'stand front posts{tag}')
    for sg in (-1, 1): poly(s, [(f0, sg * p.post_in, 0), (f0, sg * yo, 0), (f0, sg * yo, p.post_top), (f0, sg * p.post_in, p.post_top)])
    feats.append(ex(s, 'st_post_t', NEW, 'stand front posts'))
    s = sketch(c, plane_at(c, 'x', -r1), f'stand rear posts{tag}')
    for sg in (-1, 1): poly(s, [(-r1, sg * p.rear_in, 0), (-r1, sg * yo, 0), (-r1, sg * yo, p.post_top), (-r1, sg * p.rear_in, p.post_top)])
    feats.append(ex(s, 'st_post_t', NEW, 'stand rear posts'))
    bs = [f.bodies.item(k) for f in feats for k in range(f.bodies.count)]                 # the two sides only meet once joined to a floor or plate
    for k, b in enumerate(bs): b.name = f'servo stand {k + 1}{tag}'
    s = sketch(c, c.yZConstructionPlane, f'horn clearance{tag}'); circle(s, 0, 0, p.relief_r, p.shaft)
    ex(s, '80 mm', CUT, 'horn clearance', symmetric=True)
    xm = -r0 - p.post_t / 2; zc = p.shaft - (p.plug_a0 + p.plug_a1) / 2; hz = (p.plug_a1 - p.plug_a0) / 2
    s = sketch(c, plane_at(c, 'x', xm), f'cable plug notch{tag}'); poly(s, [(xm, -p.plug_w, zc - hz), (xm, p.plug_w, zc - hz), (xm, p.plug_w, zc + hz), (xm, -p.plug_w, zc + hz)])
    ex(s, f'{p.post_t + 1} mm', CUT, 'cable plug notch', symmetric=True)
    s = sketch(c, plane_at(c, 'x', f0 + p.post_t / 2), f'front M2 holes{tag}')
    for sg in (-1, 1):
        for z in (p.m2_low, p.m2_up): q = (f0 + p.post_t / 2, sg * p.m2_y, z); s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, q), mm(p.m2_hole / 2))
    ex(s, f'{p.post_t + 1} mm', CUT, 'front M2 holes', symmetric=True)
    s = sketch(c, plane_at(c, 'x', f1), f'front M2 heads{tag}')
    for sg in (-1, 1):
        for z in (p.m2_low, p.m2_up): s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (f1, sg * p.m2_y, z)), mm(p.m2_cb / 2))
    extrude(c, profiles(s, lambda m, A: A > math.pi * (p.m2_hole / 2) ** 2 + .1), '2 * st_m2_cb_deep', CUT, f'front M2 heads{tag}', symmetric=True, bodies=bs)
    s = sketch(c, plane_at(c, 'x', xm), f'rear M2 slots{tag}')
    for sg in (-1, 1):
        s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (xm, sg * p.m2_y, p.m2_up)), mm(p.m2_hole / 2))
        y0, y1 = sorted((sg * (p.m2_y - 4), sg * p.m2_y)); poly(s, [(xm, y0, p.m2_up - p.m2_hole / 2), (xm, y1, p.m2_up - p.m2_hole / 2), (xm, y1, p.m2_up + p.m2_hole / 2), (xm, y0, p.m2_up + p.m2_hole / 2)])
    ex(s, f'{p.post_t + 1} mm', CUT, 'rear M2 slots (open to the middle)', symmetric=True)
    s = sketch(c, plane_at(c, 'x', -r1), f'rear M2 heads{tag}')
    for sg in (-1, 1): s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (-r1, sg * p.m2_y, p.m2_up)), mm(p.m2_cb / 2))
    extrude(c, profiles(s), '2 * st_m2_cb_deep', CUT, f'rear M2 heads{tag}', symmetric=True, bodies=bs)
    return bs
