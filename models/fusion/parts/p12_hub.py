# Part 12: hub on joint 3's servo horn (print 1, disc down). Same shape as apart3.hub8() in models/shells/source/layer-3/apart3.py.
# Tree axes (world), z = horn face. A disc and socket in one, a 21 mm hex socket the collar drops into, 4 M3 screws into the horn, a cross hole for the bent wire.
import sys, os, importlib, math; FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, FOLDER); import jt; importlib.reload(jt)
from jt import *
D = dict(horn_z=289.2, r=15.0, t=6.5, sock_h=8.0, hex_af=21.0, hex_gap=0.15, horn_ctr=6.4, horn_pcd=14.0, horn_hole=3.2, horn_cb=6.0, horn_left=3.5, pin_hole=1.6, pin_z=4.0)
C = dict(horn_z='horn face height in the tree', r='hub radius', t='disc thickness (M3 heads flush)', sock_h='socket depth', hex_af='collar hex across flats', hex_gap='fit gap a side',
         pin_hole='hole for the bent 1.2 mm wire (was 2.25 for 2 mm wire)', pin_z='wire above the socket floor')
params('hub_', D, C); p = type('p', (), D)
c, occ = component('12 hub'); z0 = p.horn_z; H = p.t
s = sketch(c, plane_at(c, 'z', z0, 'horn face'), 'hub'); dim_d(s, circle(s, 0, 0, p.r, z0), '2 * hub_r')
body = extrude(c, s.profiles.item(0), 'hub_t + hub_sock_h', NEW, 'hub').bodies.item(0); body.name = 'hub'
s = sketch(c, plane_at(c, 'z', z0 + H, 'socket floor'), 'hex socket'); hexagon(s, 0, 0, p.hex_af + 2 * p.hex_gap, z0 + H)
extrude(c, s.profiles.item(0), 'hub_sock_h + 1 mm', CUT, 'hex socket')
s = sketch(c, plane_at(c, 'z', z0), 'horn holes'); circle(s, 0, 0, p.horn_ctr / 2, z0)
for k in range(4): q = math.radians(90 * k); circle(s, p.horn_pcd / 2 * math.cos(q), p.horn_pcd / 2 * math.sin(q), p.horn_hole / 2, z0)
extrude(c, profiles(s), 'hub_t + hub_sock_h', CUT, 'horn holes')
s = sketch(c, plane_at(c, 'z', z0 + p.horn_left), 'screw heads')
for k in range(4): q = math.radians(90 * k); circle(s, p.horn_pcd / 2 * math.cos(q), p.horn_pcd / 2 * math.sin(q), p.horn_cb / 2, z0 + p.horn_left)
extrude(c, profiles(s), 'hub_t - hub_horn_left', CUT, 'screw head pockets')
s = sketch(c, c.yZConstructionPlane, 'wire hole'); dim_d(s, circle(s, 0, 0, p.pin_hole / 2, z0 + H + p.pin_z), 'hub_pin_hole')
extrude(c, s.profiles.item(0), '60 mm', CUT, 'cross hole for the wire', symmetric=True)
report(c); print(export_step(c, '12-hub')); print(picture('12-hub', only=occ)); save('part 12 hub')
