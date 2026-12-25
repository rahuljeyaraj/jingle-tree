# Part 9: joint 2's U bracket (print 2, glued back to back a quarter turn apart). Same shape as parts2.bracket() in models/stacked-joint/source/parts2.py.
# Origin on the servo shaft, shaft along x, web above (+z), glue face at z = gap/2.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(total=114.0, shaft=35.2, up_t=3.0, horn=18.625, fit=0.125, pad_h=2.75, pad_r=9.6, leg_t=4.5, leg_w=24.0, leg_dn=10.0, leg_ch=6.0, web_t=5.0, horn_pc=14.0, horn_hole=3.2,
         horn_cb=6.0, horn_left=3.5, ctr_d=6.4, groove_w=6.2, groove_d=0.9, fil=2.5, out_ch=2.0, side_gap=0.15, side_t=3.0, side_h=3.0)
C = dict(total='joint 1 top plate to joint 2 top plate', horn='shaft centre to each horn face', fit='gap at the horn', pad_h='pad on the horn', leg_t='leg thickness', leg_w='leg width',
         leg_dn='leg below the shaft (cable plugs start 11.6 below)', leg_ch='leg corner chamfer', web_t='web thickness', side_gap='gap to the other bracket', side_t='glue guide wall',
         side_h='glue guide wall height')
params('br_', D, C); p = type('p', (), D)
S2 = p.total - p.up_t - p.shaft; gap = S2 - p.shaft; g = gap / 2; web0 = g - p.web_t; i = p.horn + p.fit + p.pad_h; o = i + p.leg_t; h = p.leg_w / 2; cc = p.horn_pc / 2 * math.sqrt(.5)
c, occ = component('09 joint 2 bracket')
s = sketch(c, c.xZConstructionPlane, 'U section')
poly(s, [(x, 0, z) for x, z in ((-o, -p.leg_dn), (-o, g - p.out_ch), (-o + p.out_ch, g), (o - p.out_ch, g), (o, g - p.out_ch), (o, -p.leg_dn), (i, -p.leg_dn), (i, web0 - p.fil))], close=False)
poly(s, [(i, 0, web0 - p.fil), (i - p.fil, 0, web0), (-i + p.fil, 0, web0), (-i, 0, web0 - p.fil), (-i, 0, -p.leg_dn), (-o, 0, -p.leg_dn)], close=False)   # 45 degree corners under the web
body = extrude(c, s.profiles.item(0), 'br_leg_w', NEW, 'U bracket', symmetric=True).bodies.item(0); body.name = 'bracket'
for sg in (-1, 1):
    x = sg * (i - p.pad_h / 2); s = sketch(c, plane_at(c, 'x', x), 'horn pad'); dim_d(s, circle(s, 0, 0, p.pad_r, 0) if False else s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (x, 0, 0)), mm(p.pad_r)), '2 * br_pad_r')
    extrude(c, s.profiles.item(0), 'br_pad_h', JOIN, 'horn pad', symmetric=True)
chamfer(c, edges(c, lambda a, b, n: abs(a[2] + p.leg_dn) < 1e-3 and abs(b[2] + p.leg_dn) < 1e-3 and abs(abs(a[1]) - h) < 1e-3 and abs(a[1] - b[1]) < 1e-3), 'br_leg_ch', 'leg corners')
s = sketch(c, c.yZConstructionPlane, 'horn holes')
s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (0, 0, 0)), mm(p.ctr_d / 2))
for y in (-cc, cc):
    for z in (-cc, cc): s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (0, y, z)), mm(p.horn_hole / 2))
extrude(c, profiles(s), '80 mm', CUT, 'horn holes', symmetric=True)
f = i - p.pad_h + p.horn_left
for sg in (-1, 1):
    x = sg * (f + 10); s = sketch(c, plane_at(c, 'x', x), 'screw head pockets')
    for y in (-cc, cc):
        for z in (-cc, cc): s.sketchCurves.sketchCircles.addByCenterRadius(pt(s, (x, y, z)), mm(p.horn_cb / 2))
    extrude(c, profiles(s), '20 mm', CUT, 'screw head pockets', symmetric=True)
s = sketch(c, c.xZConstructionPlane, 'horn grooves')
for sg in (-1, 1):
    x0, x1 = sorted((sg * (i - p.pad_h), sg * (i - p.pad_h + p.groove_d))); poly(s, [(x0, 0, -20), (x1, 0, -20), (x1, 0, 0), (x0, 0, 0)])
extrude(c, profiles(s), 'br_groove_w', CUT, 'horn grooves', symmetric=True)
zw = g + p.side_h / 2; s = sketch(c, plane_at(c, 'z', zw), 'glue guide walls')
for sg in (-1, 1):
    x0, x1 = sorted((sg * (h + p.side_gap), sg * (h + p.side_gap + p.side_t))); poly(s, [(x0, -h, zw), (x1, -h, zw), (x1, h, zw), (x0, h, zw)])
extrude(c, profiles(s), 'br_side_h', JOIN, 'glue guide walls', symmetric=True)
report(c); print(export_step(c, '09-bracket')); print(picture('09-bracket', only=occ)); save('part 9 joint 2 bracket')
