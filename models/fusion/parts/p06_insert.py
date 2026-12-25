# Part 6: cone insert (print 6, two in each ball). Same shape as parts.insert() in models/arm-rod-joint/source/parts.py, standing as printed (small end down).
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(wide=15.2, hole=1.8, spig_r=2.85, base_r=3.6, tip_r=2.4, ring_th=6.0)
C = dict(wide='over the pair (legs are 16.2 apart)', hole='hole for the 1.2 mm ball wire', spig_r='end that goes into the ball (2.95 did not fit, 2.85 does)', base_r='cone base radius', tip_r='cone tip radius')
params('ins_', D, C); p = type('p', (), D)
c, occ = component('06 insert')
H = p.wide / 2; k = p.ring_th / 2; r = p.hole / 2; f = lambda z: H - z      # printed upside down: z here = H - z of the drawing
s = sketch(c, c.xZConstructionPlane, 'insert section')
poly(s, [(r, 0, f(.1)), (p.spig_r, 0, f(.1)), (p.spig_r, 0, f(k)), (p.base_r, 0, f(k)), (p.tip_r, 0, f(H)), (r, 0, f(H))])
ax = line(s, (0, 0, 0), (0, 0, H), True)
revolve(c, s.profiles.item(0), ax, NEW, 'insert')
c.bRepBodies.item(0).name = 'insert'
report(c); print(export_step(c, '06-insert')); print(picture('06-insert', only=occ)); save('part 6 insert')
