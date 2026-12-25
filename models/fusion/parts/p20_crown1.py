# Part 20: layer 1 LED ring (print 1, flat). Same shape as frames12.crown1() in models/shells/source/led-frames/frames12.py.
# Tree axes (world). A flat ring with 8 flat tabs out to the strip supports; each tab ends in a pad up the support's back with a wall each side and a key
# that drops into the support's side notches; 3 pads with slanted holes for the struts' tongues; 'UP' on top.
import sys, os, importlib, math, json; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(bot=25.0, top=30.0, r_in=90.0, r_out=95.0, gap=0.15, rib_w=1.2, pad_t=3.0, pad_top=14.0, key_y=6.0, notch_d=0.8, notch_l=3.0, strut_t=8.0)
C = dict(bot='ring underside', top='ring top', r_in='ring inside', r_out='ring outside', gap='fit gap a side', rib_w='side wall', pad_t='pad behind the support',
         pad_top='pad top, along the support', key_y='key, along the support', strut_t='strut thickness')
params('c1_', D, C); p = type('p', (), D)
c, occ = component('20 layer 1 LED ring')
t = p.top - p.bot; ws = 6.55; z0, z1 = -1.4, -0.2; e = ws + p.gap; f_ = e + p.rib_w; d, l = p.notch_d, p.notch_l
s = sketch(c, plane_at(c, 'z', p.bot, 'ring underside'), 'ring'); circle(s, 0, 0, p.r_out, p.bot); circle(s, 0, 0, p.r_in, p.bot)
ring = extrude(c, by_area(s, math.pi * (p.r_out ** 2 - p.r_in ** 2)), 'c1_top - c1_bot', NEW, 'ring').bodies.item(0); ring.name = 'LED ring'
a = math.radians(22.5); k = 0.872781; R2 = lambda x, y: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), p.bot)
fr = Frame(c, (110.695926 * math.cos(a), 110.695926 * math.sin(a), 29.1), (-math.sin(a), math.cos(a), 0), (k * math.cos(a), k * math.sin(a), 0.488111), 'strip plane at 22.5 deg')
s = sketch(c, plane_at(c, 'z', p.bot), 'tab'); poly(s, [R2(p.r_in + 1, -f_), R2(129, -f_), R2(129, f_), R2(p.r_in + 1, f_)])
tab = extrude(c, s.profiles.item(0), 'c1_top - c1_bot', NEW, 'tab').bodies.item(0); tab.name = 'tab'
fr.slab(-50, 50, -300, 300, z1, 50, CUT, 'tab ends flush with the support floor', bodies=[tab])
fr.slab(-f_, f_, -30, p.pad_top, z0 - p.pad_t, z1, JOIN, 'pad up the support back', bodies=[tab])
fr.slab(-e, e, -300, 300, z0, 30, CUT, 'slot for the support', bodies=[tab])
y0, y1 = p.key_y - l / 2 + p.gap, p.key_y + l / 2 - p.gap
fr.slab(0, 0, 0, 0, z0, z1, JOIN, 'keys into the side notches', rects=[(e - d, e + .1, y0, y1), (-e - .1, -e + d, y0, y1)], bodies=[tab])
tab = [b for b in c.bRepBodies if b.name == 'tab'][0]
pattern_bodies(c, [tab], 8, 'tabs x8')
S = json.load(open(os.path.join(FOLDER, 'geo', 'struts.json')))
s = sketch(c, plane_at(c, 'z', p.bot), 'pads under the struts')
for q in S:
    g = math.atan2(q['u'][1], q['u'][0]); fx, fy = q['f']; h0, h1 = 9, (p.strut_t + 4) / 2
    poly(s, [(fx + x * math.cos(g) - y * math.sin(g), fy + x * math.sin(g) + y * math.cos(g), p.bot) for x, y in ((-h0, -h1), (h0, -h1), (h0, h1), (-h0, h1))])
extrude(c, profiles(s), 'c1_top - c1_bot', JOIN, 'pads under the struts', bodies=[ring])
combine(c, c.bRepBodies.itemByName('LED ring'), [b for b in c.bRepBodies if b.name != 'LED ring'], JOIN, 'tabs joined to the ring')
s = sketch(c, plane_at(c, 'z', p.bot), 'below the ring'); rect(s, -200, -200, 200, 200, p.bot)
extrude(c, s.profiles.item(0), -60, CUT, 'nothing below the ring')
for i, q in enumerate(S):
    b, u = q['b'], q['u']; Wp = lambda s_, z: (b[0] + s_ * u[0], b[1] + s_ * u[1], z)
    sk = sketch(c, plane3(c, (b[0], b[1], 0), (u[0], u[1], 0), (0, 0, 1), f'strut {i + 1} plane'), f'slanted hole for strut {i + 1}'); poly(sk, [Wp(*v) for v in q['hole']])
    extrude(c, sk.profiles.item(0), f'c1_strut_t + 2 * c1_gap', CUT, f'slanted hole for strut {i + 1}', symmetric=True)
s = sketch(c, plane_at(c, 'z', p.top, 'ring top'), "'UP'")
ti = s.sketchTexts.createInput2('UP', mm(3.5 * 0.7)); ti.setAsMultiLine(pt(s, (-8, -96, p.top)), pt(s, (8, -89, p.top)), adsk.core.HorizontalAlignments.CenterHorizontalAlignment, adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
ti.fontName = 'Arial'; ti.textStyle = adsk.fusion.TextStyles.TextStyleBold; txt = s.sketchTexts.add(ti)
extrude(c, txt, 0.6, JOIN, "'UP' (which side is up)")
report(c); print(export_step(c, '20-crown1')); print(picture('20-crown1', only=occ)); save('part 20 layer 1 LED ring')
