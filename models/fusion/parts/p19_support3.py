# Part 19: layer 3 LED strip support (print 6, all the same, lying flat). Same shape as apart3.support() in models/shells/source/layer-3/apart3.py.
# Tree axes, in place in the fold at +x, in the plane of the strip's back: a back with a wire shelf below, the channel's two sides, and a 10 mm wide neck at the top
# that is glued between the collar's guide ribs (no shelf and no sides at the top: the six supports meet there).
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(strip_w=10.0, strip_gap=0.35, side=1.0, tape=0.2, floor=1.2, lip=0.8, shelf=4.0, half_len=66.666667, neck=12.0, neck_w=10.0)
C = dict(strip_w='LED strip width', strip_gap='air beside the strip', side='channel side thickness', floor='back behind the tape', shelf='wire shelf past the strip (bottom)',
         half_len='half the strip length', neck='narrow top end (glued to the collar)', neck_w='neck width')
params('s3_', D, C); p = type('p', (), D)
c, occ = component('19 layer 3 strip support')
f = Frame(c, (44.268987, 0.0, 290.85), (0, 1, 0), (0.868919, 0.0, 0.494954), 'layer 3 strip plane')
w = p.strip_w / 2 + p.strip_gap; ws = w + p.side; z0, z1 = -p.tape - p.floor, -p.tape; h = p.half_len; n = p.neck
body = f.slab(-ws, ws, -h - p.shelf, h - n, z0, z1, NEW, 'back with wire shelf').bodies.item(0); body.name = 'strip support'
f.slab(-p.neck_w / 2, p.neck_w / 2, h - n - 1, h, z0, z1, JOIN, 'neck', bodies=[body])
f.slab(0, 0, 0, 0, z1, p.lip, JOIN, 'channel sides', rects=[(-ws, -w, -h, h - n), (w, ws, -h, h - n)], bodies=[body])
report(c); print(export_step(c, '19-support3')); print(picture('19-support3', only=occ)); save('part 19 layer 3 strip support')
