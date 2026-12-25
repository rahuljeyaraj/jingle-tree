# Part 17: layer 2 LED strip support (print 8, all the same). Same shape as frames12.support2() in models/shells/source/led-frames/frames12.py.
# Tree axes (joint 2 frame turned to the fold at +x), in the plane of the strip's back: a back with a wire shelf below and up to the crown's stop at the top, the channel's two sides.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(strip_w=10.0, strip_gap=0.35, side=1.2, tape=0.2, floor=1.2, lip=0.8, shelf=5.0, half_len=75.0, top=84.279077)
C = dict(strip_w='LED strip width', strip_gap='air beside the strip', side='channel side thickness', floor='back behind the tape', shelf='wire shelf past the strip (bottom)',
         half_len='half the strip length', top='top end, up to the crown stop')
params('s2_', D, C); p = type('p', (), D)
c, occ = component('17 layer 2 strip support')
f = Frame(c, (84.861089, 0.0, 167.85), (0, 1, 0), (0.845958, 0.0, 0.53325), 'layer 2 strip plane')
w = p.strip_w / 2 + p.strip_gap; ws = w + p.side; z0, z1 = -p.tape - p.floor, -p.tape; hh = p.half_len
body = f.slab(-ws, ws, -hh - p.shelf, p.top, z0, z1, NEW, 'back with wire shelf').bodies.item(0); body.name = 'strip support'
f.slab(0, 0, 0, 0, z1, p.lip, JOIN, 'channel sides', rects=[(-ws, -w, -hh, hh), (w, ws, -hh, hh)], bodies=[body])
report(c); print(export_step(c, '17-support2')); print(picture('17-support2', only=occ)); save('part 17 layer 2 strip support')
