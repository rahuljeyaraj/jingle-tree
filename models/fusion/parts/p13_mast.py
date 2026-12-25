# Part 13: hex mast + blade (print 1, lying on a flat). Same shape as tip3.mast_t() in models/shells/source/layer-3/tip3.py.
# Tree axes (world). A 12 mm hex from the hub's socket floor up into the shell's tip, a blade for the star's 4 LEDs, a wire channel down the front, two cross holes.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(foot=295.7, hex_top=392.0, blade_top=440.3607, af=12.0, blade_w=12.0, blade_t=5.0, ch_x=3.5, ch_y=-2.5, ch_from=348.7, foot_open=356.0, pin_low=299.7, pin_high=401.0, pin_hole=1.6)
C = dict(foot='socket floor height', hex_top='hex top (the shell rests on it)', blade_top='blade top', af='hex across flats', blade_w='blade width', blade_t='blade thickness',
         ch_x='wire channel half width', ch_y='channel: from the blade front face', ch_from='channel starts at the collar top', foot_open='channel opens toward the strip up to here',
         pin_low='wire through hub, collar and mast', pin_high='wire through neck and blade', pin_hole='hole for the 1.2 mm wires (was 2.2 for 2 mm wire)')
params('ms_', D, C); p = type('p', (), D)
c, occ = component('13 mast')
s = sketch(c, plane_at(c, 'z', p.foot, 'mast foot'), 'hex'); hexagon(s, 0, 0, p.af, p.foot)
body = extrude(c, s.profiles.item(0), 'ms_hex_top - ms_foot', NEW, 'hex mast').bodies.item(0); body.name = 'mast'
s = sketch(c, plane_at(c, 'z', p.hex_top, 'hex top'), 'blade'); rect(s, -p.blade_w / 2, -p.blade_t / 2, p.blade_w / 2, p.blade_t / 2, p.hex_top)
extrude(c, s.profiles.item(0), 'ms_blade_top - ms_hex_top', JOIN, 'blade')
x, y = p.ch_x, p.ch_y
s = sketch(c, plane_at(c, 'z', p.ch_from, 'collar top'), 'wire channel'); poly(s, [(x, y, p.ch_from), (-x, y, p.ch_from), (-x - 8, y - 8, p.ch_from), (x, y - 8, p.ch_from)])
extrude(c, s.profiles.item(0), 'ms_hex_top + 1 mm - ms_ch_from', CUT, 'wire channel (one side at 45 deg, prints lying down)')
s = sketch(c, plane_at(c, 'z', p.ch_from), 'channel opening'); rect(s, -x, -10, 8, y, p.ch_from)
extrude(c, s.profiles.item(0), 'ms_foot_open - ms_ch_from', CUT, 'channel opens toward the strip')
s = sketch(c, c.yZConstructionPlane, 'wire holes'); dim_d(s, circle(s, 0, 0, p.pin_hole / 2, p.pin_low), 'ms_pin_hole'); dim_d(s, circle(s, 0, 0, p.pin_hole / 2, p.pin_high), 'ms_pin_hole')
extrude(c, profiles(s), '40 mm', CUT, 'cross holes for the wires', symmetric=True)
report(c); print(export_step(c, '13-mast')); print(picture('13-mast', only=occ)); save('part 13 mast')
