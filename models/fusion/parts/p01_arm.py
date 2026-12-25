# Part 1: arm (print 3). Same shape as parts.arm() in models/arm-rod-joint/source/parts.py.
# x from the servo shaft to the hinge pin, z=0 the flat outer face (on the bed), z up towards the servo.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(len=55.0, th=7.0, pad_h=1.5, pad_d=21.0, hub_r=13.0, eye_r=6.5, neck_x=28.0, horn_pcd=14.0, horn_hole=3.2, horn_cb=6.0, horn_left=3.5, horn_ctr=6.4, pin_hole=1.8)
C = dict(len='servo shaft to hinge pin', th='arm thickness', pad_h='raised pad under the servo horn', hub_r='round end at the shaft', eye_r='half the width at the pin end',
         neck_x='where the arm narrows', horn_pcd='servo horn screw circle', horn_cb='screw head pocket', horn_left='plastic left under the screw head', horn_ctr='hole for the horn boss',
         pin_hole='hole for the 1.2 mm wire pin (the arm turns on it; was 2.25 for 2 mm wire)')
params('arm_', D, C); p = type('p', (), D)
c, occ = component('01 arm')
# outline: round hub, two tangent lines, straight sides, round eye at the pin
R, r, n = p.hub_r, p.eye_r, p.neck_x
a = math.acos((R - r) / n)                                      # normal of the tangent line to both circles
t0 = (R * math.cos(a), R * math.sin(a)); t1 = (n + r * math.cos(a), r * math.sin(a))
k = (t1[1] - t0[1]) / (t1[0] - t0[0]); xm = t0[0] + (r - t0[1]) / k   # tangent line meets the straight side
s = sketch(c, c.xYConstructionPlane, 'arm outline')
arc3(s, (t0[0], t0[1]), (-R, 0), (t0[0], -t0[1]))
line(s, (t0[0], -t0[1]), (xm, -r)); line(s, (xm, -r), (p.len, -r)); arc3(s, (p.len, -r), (p.len + r, 0), (p.len, r)); line(s, (p.len, r), (xm, r)); line(s, (xm, r), t0)
extrude(c, s.profiles.item(0), 'arm_th', NEW, 'arm plate')
s2 = sketch(c, plane(c, 'xy', 'arm_th'), 'horn pad'); dim_d(s2, circle(s2, 0, 0, p.pad_d / 2), 'arm_pad_d')
extrude(c, s2.profiles.item(0), 'arm_pad_h', JOIN, 'horn pad')
s3 = sketch(c, c.xYConstructionPlane, 'horn holes'); dim_d(s3, circle(s3, 0, 0, p.horn_ctr / 2), 'arm_horn_ctr')
hs = [circle(s3, p.horn_pcd / 2 * math.cos(q), p.horn_pcd / 2 * math.sin(q), p.horn_hole / 2) for q in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
dim_d(s3, hs[0], 'arm_horn_hole'); dim_d(s3, circle(s3, p.len, 0, p.pin_hole / 2), 'arm_pin_hole')
extrude(c, profiles(s3), 'all', CUT, 'horn and pin holes')
s4 = sketch(c, c.xYConstructionPlane, 'screw head pockets')
for q in (0, math.pi / 2, math.pi, 1.5 * math.pi): circle(s4, p.horn_pcd / 2 * math.cos(q), p.horn_pcd / 2 * math.sin(q), p.horn_cb / 2)
extrude(c, profiles(s4, lambda m, A: A > math.pi * (p.horn_hole / 2) ** 2 + .5), 'arm_th + arm_pad_h - arm_horn_left', CUT, 'screw head pockets')
c.bRepBodies.item(0).name = 'arm'
report(c); print(export_step(c, '01-arm')); print(picture('01-arm', only=occ))
