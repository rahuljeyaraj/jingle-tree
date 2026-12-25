# Part 15: layer 1 LED strip support (print 8, all the same). Same shape as frames12.support1() in models/shells/source/led-frames/frames12.py.
# Tree axes, in place in the fold at +x, in the plane of the strip's back (x across, y up the strip, z out to the LEDs):
# a back with a 5 mm wire shelf at each end, the strip channel's two sides, and a notch in each side that drops over the LED ring's keys.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(strip_w=10.0, strip_gap=0.35, side=1.2, tape=0.2, floor=1.2, lip=0.8, shelf=5.0, half_len=75.0, notch_d=0.8, notch_l=3.0, notch_y=6.0)
C = dict(strip_w='LED strip width', strip_gap='air beside the strip', side='channel side thickness', tape='strip tape', floor='back behind the tape', lip='channel sides stand out',
         shelf='wire shelf past the strip', half_len='half the strip length', notch_d='side notch depth', notch_l='side notch length', notch_y='notch along the support')
params('s1_', D, C); p = type('p', (), D)
c, occ = component('15 layer 1 strip support')
f = Frame(c, (110.695926, 0.0, 29.1), (0, 1, 0), (0.872781, 0.0, 0.488111), 'layer 1 strip plane')
w = p.strip_w / 2 + p.strip_gap; ws = w + p.side; z0, z1 = -p.tape - p.floor, -p.tape; hh = p.half_len
body = f.slab(-ws, ws, -hh - p.shelf, hh + p.shelf, z0, z1, NEW, 'back with wire shelves').bodies.item(0); body.name = 'strip support'
f.slab(0, 0, 0, 0, z1, p.lip, JOIN, 'channel sides', rects=[(-ws, -w, -hh, hh), (w, ws, -hh, hh)], bodies=[body])
f.slab(0, 0, 0, 0, -10, 10, CUT, 'side notches (over the ring keys)', rects=[(k * (ws - p.notch_d / 2 + .5) - (p.notch_d + 1) / 2, k * (ws - p.notch_d / 2 + .5) + (p.notch_d + 1) / 2, p.notch_y - p.notch_l / 2, p.notch_y + p.notch_l / 2) for k in (-1, 1)], bodies=[body])
report(c); print(export_step(c, '15-support1')); print(picture('15-support1', only=occ)); save('part 15 layer 1 strip support')
