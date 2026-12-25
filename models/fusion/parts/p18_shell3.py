# Part 18: layer 3 shell (print 1, hem down). Same shape as tip3.shell_t() in models/shells/source/layer-3/tip3.py.
# Tree axes (world). 6 round folds, a 0.5 mm wall lofted through 14 level slices up to the cone's tip; a pipe hangs inside from the tip for the mast,
# 6 webs carry it, 45 degree notches at the pipe's foot (prints without supports), the mast's hex bore, the slot for the blade and the straight wire channel at the front.
import sys, os, importlib, math, json; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
G = json.load(open(os.path.join(FOLDER, 'geo', 'shell3.json')))
D = dict(pipe_r=G['PR'], pipe_foot=G['PIPE0'], tip=G['TIPZ'], web_t=G['WEB_T'], hex_af=G['AF'], hex_gap=G['GAP'], hex_top=G['HEX_T'], slot_w=G['SL'][0], slot_d=G['SL'][1],
         ch_w=G['CHS'][0], ch_out=-G['CHS'][1], ch_top_out=-G['CHS'][2])
C = dict(pipe_r='pipe outside radius', pipe_foot='pipe foot height', tip='cone tip height', web_t='web thickness', hex_af='mast hex across flats', hex_gap='fit gap a side',
         hex_top='mast hex top (the shell rests on it)', slot_w='slot for blade, LEDs and wires', ch_w='wire channel half width', ch_out='wire channel depth in the pipe')
params('sh_', D, C); p = type('p', (), D)
c, occ = component('18 layer 3 shell')
shell = loft_chain(c, G['outer'], 'outside'); shell.name = 'shell'
s1 = sketch(c, plane_at(c, 'z', 386.5), 'tip foot'); circle(s1, 0, 0, p.pipe_r + 1.4, 386.5)
s2 = sketch(c, plane_at(c, 'z', p.tip, 'cone tip'), 'tip'); circle(s2, 0, 0, p.pipe_r, p.tip)
loft(c, [s1.profiles.item(0), s2.profiles.item(0)], JOIN, 'cone tip', bodies=[shell])
a = math.radians(30); X = (math.cos(a), math.sin(a), 0); r0 = p.pipe_r - .5; P0 = p.pipe_foot
sk = sketch(c, plane3(c, (0, 0, 0), X, (0, 0, 1), 'web plane'), 'web')
poly(sk, [(u * X[0], u * X[1], z) for u, z in ((r0, P0), (r0 + 80, P0 - 80), (r0 + 80, 390), (r0, 390))])
web = extrude(c, sk.profiles.item(0), 'sh_web_t', NEW, 'web', symmetric=True).bodies.item(0); web.name = 'web'
pattern_bodies(c, [web], 6, 'webs x6')
for b in [b for b in c.bRepBodies if b.name.startswith('web')]: combine(c, b, [c.bRepBodies.itemByName('shell')], ISECT, 'web stays inside the shell', keep=True)
void = loft_chain(c, G['inner'], 'inside'); void.name = 'inside'
combine(c, c.bRepBodies.itemByName('shell'), [c.bRepBodies.itemByName('inside')], CUT, 'hollow: 0.5 mm wall')
s = sketch(c, plane_at(c, 'z', P0, 'pipe foot'), 'pipe'); circle(s, 0, 0, p.pipe_r, P0)
extrude(c, s.profiles.item(0), 'sh_tip - sh_pipe_foot', JOIN, 'pipe', bodies=[c.bRepBodies.itemByName('shell')])
combine(c, c.bRepBodies.itemByName('shell'), [b for b in c.bRepBodies if b.name != 'shell'], JOIN, 'webs joined')
shell = c.bRepBodies.itemByName('shell'); zc = P0 + 5.8 - 20 / math.sqrt(2); hd = 20 / math.sqrt(2)
s = sketch(c, plane_at(c, 'x', 9, 'notch middle'), 'notch at the pipe foot'); poly(s, [(9, 0, zc - hd), (9, hd, zc), (9, 0, zc + hd), (9, -hd, zc)])
nt = extrude(c, s.profiles.item(0), '12 mm', NEW, 'notch', symmetric=True).bodies.item(0); nt.name = 'notch'
s = sketch(c, plane_at(c, 'z', 300), 'notch only inside the pipe'); circle(s, 0, 0, p.pipe_r + .01, 300); circle(s, 0, 0, 60, 300)
extrude(c, by_area(s, math.pi * (60 ** 2 - (p.pipe_r + .01) ** 2)), 100, CUT, 'notch only inside the pipe', bodies=[nt])
s = sketch(c, plane_at(c, 'z', P0 - 10), 'notch only above'); rect(s, -60, -60, 60, 60, P0 - 10)
extrude(c, s.profiles.item(0), -60, CUT, 'notch only above the pipe foot - 10', bodies=[c.bRepBodies.itemByName('notch')])
pattern_bodies(c, [c.bRepBodies.itemByName('notch')], 6, 'notches x6')
combine(c, c.bRepBodies.itemByName('shell'), [b for b in c.bRepBodies if b.name != 'shell'], CUT, '45 degree notches at the pipe foot')
s = sketch(c, plane_at(c, 'z', P0 - 1), 'mast hex'); hexagon(s, 0, 0, p.hex_af + 2 * p.hex_gap, P0 - 1)
extrude(c, s.profiles.item(0), 'sh_hex_top - sh_pipe_foot + 1 mm', CUT, 'hex bore for the mast')
s = sketch(c, plane_at(c, 'z', p.hex_top - 1), 'slot'); rrect(s, 0, 0, p.slot_w, p.slot_d, 1, p.hex_top - 1)
extrude(c, s.profiles.item(0), 'sh_tip - sh_hex_top + 2 mm', CUT, 'slot for blade, LEDs and wires')
s = sketch(c, plane_at(c, 'z', P0 - 1), 'wire channel'); rect(s, -p.ch_w, -p.ch_out, p.ch_w, 0, P0 - 1)
extrude(c, s.profiles.item(0), 'sh_hex_top - sh_pipe_foot', CUT, 'wire channel in the bore')
s = sketch(c, plane_at(c, 'z', p.hex_top - 1.5), 'wire channel top'); rect(s, -p.ch_w, -p.ch_top_out, p.ch_w, 0, p.hex_top - 1.5)
extrude(c, s.profiles.item(0), 'sh_tip - sh_hex_top + 2.5 mm', CUT, 'wire channel under the neck')
report(c); print(export_step(c, '18-shell3')); print(picture('18-shell3', only=occ)); save('part 18 layer 3 shell')
