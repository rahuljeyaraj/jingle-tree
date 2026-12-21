"""Moves joint 1: the bottom joint, 3 servos (IDs 1, 2, 3) with arms and push rods.

First time, and again after an arm was taken off its horn (motors are off, you move the plate by hand):
  python joint1.py watch            records while you push the plate right down, then lift it to its middle height, level
  python joint1.py level            saves that position in the servos as the middle, and which way is up
                                    (--h 10 if the plate is level 10 mm above the middle, a 129 mm gap)
Then:
  python joint1.py status           battery, temperature, where the plate is. Moves nothing
  python joint1.py test             slow and weak: up, down, a small lean all round
  python joint1.py brake            up and down 20 mm, braking harder each time; prints the servo supply (run it again for a new power supply)
  python joint1.py pose --h 20 --lean 5 --az 90 --hold 10
  python joint1.py dance hop        hop, peek, sway, look, giggle (joint 1's part of the dances in the tree page)
  python joint1.py demo             all five, one after another (DEMO)
  python joint1.py off              motors off
Options: --speed 0.5 (slower), --size 0.5 (smaller), --force 50 (motor strength, % of full), --secs 12, --port COM7
         --dry   no servos: works out the movement and prints the limits it reaches

Middle height: the top of the base plate to the underside of the top plate is 119 mm.
h: mm above the middle height, -40 to 40. lean: degrees, 10 at most (less near the bottom). az: where it leans to.
Seen from above, legs 1, 2, 3 run clockwise; their arms point to az 270, 150 and 30. LEGS says which servo is on which leg.
Before "level": the top plate must not be twisted. Each ball belongs between the servo shaft and the arm tip, not over the shaft (joint1-plate-twisted.png).
"""
import argparse, json, math, os, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CAL, LOG = HERE / 'joint1-level.json', HERE / 'joint1-hand.json'
IDS = (1, 2, 3)
LEGS = (1, 2, 3)              # the servo ID on leg 1, 2, 3. Swap two of them if the plate leans to the mirrored side

# ---------- geometry, mm: the same sizes as models/arm-rod-joint/source (parts.py, kin.py) ----------
ARM, ROD = 55.0, math.hypot(80, 2)
SHAFT_U, SHAFT_Z, BALL_U, BALL_T, BALL_REST = -5.0, 38.0, 30.0, 47.0, 113.0   # BALL_U 30: the new top plate (3-top-plate-x1, 2026-12-16); the first plate had 20
TH = [math.pi / 2 + i * 2 * math.pi / 3 for i in range(3)]
U = np.array([[math.cos(a), -math.sin(a), 0] for a in TH])
T = np.array([[-math.sin(a), -math.cos(a), 0] for a in TH])
BALLS = U * BALL_U + T * BALL_T
ARM_MIN, ARM_MAX = -57.0, 60.0    # degrees, the range the parts were checked for
VOLT_MAX = 8.6                    # servo supply. The servos are made for 8.0 (register 14); braking pushed it to 10.8 once (2026-12-16)
H_MAX, LEAN_MAX = 40.0, 10.0
STEPS = 4096 / 360

def rot(axis, a):
    x, y, z = axis; c, s = math.cos(a), math.sin(a); k = 1 - c
    return np.array([[c + x*x*k, x*y*k - z*s, x*z*k + y*s], [y*x*k + z*s, c + y*y*k, y*z*k - x*s], [z*x*k - y*s, z*y*k + x*s, c + z*z*k]])

def arms(h, lx=0.0, ly=0.0):
    """arm angles in degrees (0 = level, + = up) for the plate h mm above the middle, leaning lx, ly degrees. None if out of reach.
    The hinges let each ball move only in its own leg's plane, so the plate also shifts and turns a little: solved here."""
    lean, az = math.radians(math.hypot(lx, ly)), math.atan2(ly, lx)
    R0 = rot((-math.sin(az), math.cos(az), 0), lean)
    q = np.zeros(3)                                        # x, y, turn
    for _ in range(12):
        c, s = math.cos(q[2]), math.sin(q[2])
        R, dR = R0 @ [[c, -s, 0], [s, c, 0], [0, 0, 1]], R0 @ [[-s, -c, 0], [c, -s, 0], [0, 0, 0]]
        B = BALLS @ R.T
        e = np.einsum('ij,ij->i', B, T) + T[:, :2] @ q[:2] - BALL_T
        if abs(e).max() < 1e-9: break
        q -= np.linalg.solve(np.c_[T[:, :2], np.einsum('ij,ij->i', BALLS @ dR.T, T)], e)
    P = B + [q[0], q[1], BALL_REST + h]
    dx, dy = np.einsum('ij,ij->i', P, U) - SHAFT_U, P[:, 2] - SHAFT_Z
    r = np.hypot(dx, dy); k = (r * r + ARM * ARM - ROD * ROD) / (2 * ARM * r)
    if abs(k).max() > 1: return None
    return np.degrees(np.arctan2(dy, dx) - np.arccos(k))

def in_range(a): return a is not None and a.min() >= ARM_MIN and a.max() <= ARM_MAX

_HS = np.linspace(-H_MAX, H_MAX, 17)
_LEANS = None
def lean_limit(h):
    """the most the plate may lean at this height, any way, with every arm inside its range"""
    global _LEANS
    if _LEANS is None:
        def most(h):
            lo, hi = 0.0, LEAN_MAX
            ok = lambda L: all(in_range(arms(h, L * math.cos(a), L * math.sin(a))) for a in np.arange(24) * math.pi / 12)
            if ok(hi): return hi
            for _ in range(7):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if ok(m) else (lo, m)
            return lo
        _LEANS = [most(h) for h in _HS]
    return float(np.interp(h, _HS, _LEANS))

def inside(h, lx, ly):
    h = min(H_MAX, max(-H_MAX, h)); L, m = math.hypot(lx, ly), lean_limit(h)
    return (h, lx, ly) if L <= m else (h, lx * m / L, ly * m / L)

# ---------- the dances: joint 1's part. t in s -> h mm, lean x, lean y in degrees ----------
def kf(t, k):
    if t <= k[0][0]: return k[0][1]
    for (t0, a), (t1, b) in zip(k, k[1:]):
        if t <= t1:
            x = (t - t0) / (t1 - t0)
            return a + (b - a) * x * x * (3 - 2 * x)
    return k[-1][1]
HV, DL, sin, PI = 39.0, 7.0, math.sin, math.pi
def hop(t):
    c = t % 3
    return (HV * kf(c, [(0, 0), (.65, -1), (.75, -1), (1.25, 1), (1.35, 1), (1.8, -.6), (2.15, .15), (2.5, 0)]), 0,
            2 * kf(c, [(0, 0), (.65, 1), (.75, 1), (1.25, -.3), (1.8, .4), (2.4, 0)]))
def peek(t):
    c = t % 6; e = kf(c, [(0, 0), (1.1, 1), (2.9, 1), (3.15, 0)])
    return -.5 * HV * e + e * 1.2 * sin(2 * PI * 1.3 * c), -.75 * DL * e, .3 * DL * e
def sway(t): return .6 * HV * (abs(sin(PI * t)) - .64), DL * sin(PI * t), 0
def look(t): return .5 * HV * abs(kf(t % 8, [(0, 0), (1, 1), (2.6, 1), (3.8, -1), (5.4, -1), (6.4, 0)])), 0, 0
def giggle(t):
    c = t % 3; on = sin(PI * c / 1.8) if c < 1.8 else 0
    return .15 * HV * on * sin(2 * PI * 3.5 * t), 0, 0
DANCES = dict(hop=hop, peek=peek, sway=sway, look=look, giggle=giggle)
DEMO = (('look', 1), ('peek', 1), ('sway', 1), ('giggle', 1), ('hop', .6))   # 8 s each. Hop smaller until the new supply: at full size it brakes from 239 deg/s, too hard for the battery

# ---------- servos ----------
class Stop(Exception): pass

def holder():
    """the process that holds the tree up after a scene (jingle_dance.py's hold_up, whichever program called it), or None"""
    try:
        pid = int((Path(__file__).resolve().parent / 'holding.pid').read_text())
        return pid if pid != os.getpid() and b'python' in Path(f'/proc/{pid}/cmdline').read_bytes() else None
    except (OSError, ValueError): return None

class Servos:
    """the servos on the bus (joint 1's three unless told others). Registers: 40 torque, 41 acceleration, 42 goal, 46 speed, 48 strength, 56 position"""
    def __init__(self, port, ids=IDS):
        self.ids = tuple(ids)
        if holder(): sys.exit('The tree is being held up by the last scene. First: python jingle_dance.py --down')
        from scservo_sdk import PortHandler, PacketHandler, GroupSyncRead, GroupSyncWrite
        self.port, self.ph = PortHandler(port), PacketHandler(0)
        if not (self.port.openPort() and self.port.setBaudRate(1_000_000)): sys.exit(f'Cannot open {port}')
        self.gr = GroupSyncRead(self.port, self.ph, 56, 8)
        for s in self.ids: self.gr.addParam(s)
        self.gw = GroupSyncWrite(self.port, self.ph, 41, 7)
        self.misses = 0
        self.acc = 0          # acceleration sent with every goal, in 100 steps/s2 (8.8 deg/s2); 0: the servo's own setting (50, about 440 deg/s2)
    def w1(self, s, a, v): self.check(self.ph.write1ByteTxRx(self.port, s, a, v), s)
    def w2(self, s, a, v): self.check(self.ph.write2ByteTxRx(self.port, s, a, v), s)
    def check(self, r, s):
        if r[0] != 0: raise Stop(f'servo {s} did not answer')
    def read(self):
        """position (steps), load (% of full), volts, temperature for each servo"""
        why = []
        for _ in range(4):
            r = self.gr.txRxPacket()
            if r != 0: why.append(f'no reply ({r})')
            else:
                d = [self.gr.data_dict[s] for s in self.ids]
                if not all(len(b) == 8 for b in d): why.append('short reply')     # the library does not check the length of a reply
                else:
                    w = lambda b, i: b[i] | b[i + 1] << 8
                    sg = lambda v, bit: -(v & ((1 << bit) - 1)) if v >> bit & 1 else v
                    r = (np.array([sg(w(b, 0), 15) for b in d], float), np.array([sg(w(b, 4), 10) / 10 for b in d]),
                         np.array([b[6] / 10 for b in d]), np.array([b[7] for b in d], float))
                    w = self.plausible(*r)
                    if not w: self._rej = None; return r
                    if 'jumped' in w and self._rej is not None and self.same(r, self._rej):
                        # the same reading twice in a row is real: the one it jumped from was the broken one (2026-12-19: a broken 36 C
                        # got through, 4 above the real 32, and every true reading after it was thrown away until the program stopped)
                        self._last = (time.perf_counter(), r[0], r[3]); self._rej = None; return r
                    self._rej = r
                    why.append(w)
            self.port.clearPort(); self.misses += 1
        raise Stop('the servos stopped answering, or only gave impossible readings: ' + '; '.join(why))
    _last = _rej = None
    @staticmethod
    def same(r, q): return abs(r[3] - q[3]).max() <= 1 and abs((r[0] - q[0] + 2048) % 4096 - 2048).max() <= 30
    def plausible(self, p, load, v, c):
        """the reply's checksum is one byte, so now and then a broken reply gets through (2026-12-16: 64 C read from servos at 36 C).
        Throw away what cannot be: volts or temperature out of range, temperature jumping, an arm jumping further than a servo can turn. '' if fine, else why"""
        t = time.perf_counter()
        if not ((v > 4) & (v < 14)).all() or not ((c > 0) & (c < 90)).all() or (abs(load) > 100).any(): return f'volts {v}, C {c}, load {load}'
        if self._last is not None:
            t0, p0, c0 = self._last
            if t - t0 < 2 and abs(c - c0).max() > 4: return f'temperature jumped {c0} -> {c}'
            if t - t0 < .1 and abs((p - p0 + 2048) % 4096 - 2048).max() > 200: return f'position jumped {p0} -> {p}'      # 200 steps = 18 deg in 0.1 s at most
        self._last = (t, p, c)
        return ''
    def goals(self, pos, speed=0):
        self.gw.clearParam()
        for s, p, v in zip(self.ids, pos, np.broadcast_to(speed, len(self.ids))):      # speed: one for all, or one per servo (steps/s, 0 = no limit)
            p, v = int(round(p)), int(v)
            if not 0 <= p <= 4095: raise Stop(f'servo {s}: goal {p} is outside 0 to 4095')
            self.gw.addParam(s, [self.acc, p & 255, p >> 8, 0, 0, v & 255, v >> 8])
        self.gw.txPacket()
    def off(self):
        for s in self.ids:
            for _ in range(3):
                if self.ph.write1ByteTxRx(self.port, s, 40, 0)[0] == 0: break
            else: print(f'WARNING: servo {s} may still be ON. Switch the battery off.')

class Level:
    """servo counts <-> arm angles of leg 1, 2, 3 in degrees, from what "level" saved"""
    def __init__(self):
        if not CAL.exists(): sys.exit('Not set up yet: run "watch" and "level" first.')
        self.up = np.array(json.loads(CAL.read_text())['up'], float)      # per servo ID: +1 if the count grows when the arm goes up
        self.order = [LEGS.index(s) for s in IDS]                         # servo -> leg
        self.mid = arms(json.loads(CAL.read_text()).get('at_h', 0.0))[0]   # arm angle that count 2048 stands for
    def to_steps(self, a): return 2048 + self.up * (np.asarray(a)[self.order] - self.mid) * STEPS
    def to_arms(self, p):
        a = np.empty(3); a[self.order] = (p - 2048) / STEPS * self.up + self.mid
        return a

class Joint(Level):
    """the joint as a whole. Angles are arm angles of leg 1, 2, 3 in degrees"""
    HZ = 50
    def __init__(self, port, force):
        super().__init__()
        self.s, self.force, self.worst = Servos(port), force, 0.0
        self.trace = []                                # every tick: time, arms told (3), arms read (3), load % (3), volts (3); written to joint1-last-run.json
        self.high = 0
    def start(self):
        p, _, v, c = self.s.read(); a = self.to_arms(p)
        print(f'Arms at {np.round(a, 1)} deg, battery {v.min():.1f} V, {c.max():.0f} C')
        if a.min() < ARM_MIN - 18 or a.max() > ARM_MAX + 8: raise Stop(       # the real bottom stop is about -71 (2026-12-16), below the -57 the program uses
            'an arm is outside its range, so the saved middle is not right. Do "watch" and "level" again.')
        if v.min() < 6.2: raise Stop('the battery is nearly empty')
        for s, x in zip(IDS, p):
            self.s.w2(s, 48, int(self.force * 10))
            self.s.w2(s, 42, int(x))                   # goal = where it is now, so nothing jumps when the motor comes on
        self.s.goals(p, 200)
        for s in IDS: self.s.w1(s, 40, 1)
        self.a, self.late, self.t = a, 0.0, time.perf_counter()
        self.hist = [a] * 8
    def step(self, a, vmax):
        """one tick: send the arms towards a, never faster than vmax deg/s, then look at the servos"""
        dt = 1 / self.HZ; d = np.asarray(a) - self.a; m = abs(d).max() / (vmax * dt)
        self.a = self.a + (d / m if m > 1 else d)
        self.s.goals(self.to_steps(self.a), 0)         # speed 0: no limit in the servo, the limit is here
        p, load, v, c = self.s.read(); real = self.to_arms(p)
        self.hist = self.hist[1:] + [self.a]
        # how far the arm is from everywhere it was told to be in the last 0.16 s: normal lag does not count, a blocked arm does
        lo, hi = np.min(self.hist, 0), np.max(self.hist, 0)
        off = np.maximum(np.maximum(lo - real, real - hi), 0)
        self.worst = max(self.worst, off.max()); self.late = self.late + dt if off.max() > 8 else 0.0
        if self.late > .2: raise Stop(f'servo {IDS[int(np.argmax(off[self.order]))]} is {off.max():.0f} deg behind: something blocks it, or the strength is too low')
        if c.max() >= 60: raise Stop(f'too hot: {c.max():.0f} C')
        if v.min() < 5.6: raise Stop(f'battery too low: {v.min():.1f} V')
        self.high = self.high + 1 if v.max() > VOLT_MAX else 0
        if self.high >= 2: raise Stop(f'servo supply {v.max():.1f} V, above {VOLT_MAX} (the servos are made for 8.0): when they brake, the motors push current back')
        self.load = load; self.real = real
        self.trace.append([round(time.perf_counter(), 4)] + [round(float(x), 2) for x in (*self.a, *real, *load, *v)])
        self.t += dt; w = self.t - time.perf_counter()
        if w > 0: time.sleep(w)
        else: self.t = time.perf_counter()
        return m <= 1
    def go(self, h, lx=0, ly=0, v=30, settle=.6):
        """to a pose, all arms together, starting and stopping softly"""
        b, a = arms(*inside(h, lx, ly)), self.a.copy(); n = max(1, int(1.5 * abs(b - a).max() / v * self.HZ))
        for i in range(1, n + 1): x = i / n; self.step(a + (b - a) * x * x * (3 - 2 * x), 2 * v)
        for _ in range(int(settle * self.HZ)): self.step(b, 2 * v)
        e = abs(self.real - b).max()
        print(f'  h {h:+5.0f}  lean {math.hypot(lx, ly):4.1f}  arms {np.round(self.real, 1)}  off by {e:.1f} deg  load {np.round(abs(self.load)).astype(int)} %', flush=True)

ACC_MAX = 600.0     # deg/s2 the dances may speed up and slow down by. Brake test 2026-12-16 on the 2S battery (servo register 85 = 254): 600 kept the servo supply at 7.9 V,
                    # 1000 pushed it to 9.4 (servos made for 8.0). Run 'brake' again on a new supply before raising this
def soften(P, hz, amax=ACC_MAX):
    """the arms as the servos can follow them: each arm's speed changes by at most amax per second, and it brakes in time"""
    dt, x, v, out = 1 / hz, P[0].astype(float).copy(), np.zeros(P.shape[1]), [P[0].astype(float).copy()]
    for target in P[1:]:
        e = target - x
        want = np.sign(e) * np.minimum(abs(e) / dt, np.sqrt(2 * amax * abs(e)))
        v = v + np.clip(want - v, -amax * dt, amax * dt)
        x = np.clip(x + v * dt, ARM_MIN, ARM_MAX); out.append(x.copy())
    return np.array(out)

def brake(j):
    """up and down 20 mm, starting and stopping harder each time; prints the servo supply. Shows how hard the joint may brake on this supply"""
    j.go(-10, v=20); lo, hi = arms(-10), arms(10)
    for acc in (330, 600, 1000, 1500, 2000):
        n0 = len(j.trace)
        for a0, a1 in ((lo, hi), (hi, lo)):
            for a in soften(np.array([a0] + [a1] * int(1.2 * j.HZ)), j.HZ, acc)[1:]: j.step(a, 1000)
        d = np.array(j.trace[n0:]); sp = abs(np.gradient(d[:, 4:7], d[:, 0], axis=0)).max()
        print(f'  planned {acc:4.0f} deg/s2: top speed {sp:3.0f} deg/s, servo supply {d[:, 10:13].min():.1f} to {d[:, 10:13].max():.1f} V, load up to {abs(d[:, 7:10]).max():.0f} %', flush=True)
    j.go(0, v=20)

def path(f, speed, size, secs, hz):
    """a dance as arm angles per tick, with every limit applied; starts and ends in the middle"""
    out, a, n = [], arms(0), int(secs * hz)
    for i in range(n):
        g = min(1, i / hz / .5, (n - i) / hz / .5)                   # grow in and shrink out over half a second
        out.append(arms(*inside(*(x * size * g for x in f(i / hz * speed)))))
    return soften(np.array(out), hz)

def watch(port, minutes):
    """motors off; writes down how the arms move while the plate is moved by hand"""
    s = Servos(port); s.off()
    last = s.read()[0]; pos = last.copy(); track = [pos.tolist()]; saved = 0; end = time.time() + minutes * 60
    print('Motors are off. Recording. Start:', last, flush=True)
    while time.time() < end:
        for _ in range(10):
            p = s.read()[0]; pos = pos + (p - last + 2048) % 4096 - 2048; last = p     # counts on past 4095 / 0
            if abs(pos - track[-1]).max() > 5: track.append(pos.tolist())
            time.sleep(.05)
        if len(track) > saved: LOG.write_text(json.dumps(track)); saved = len(track)

def level(port, at_h=0.0):
    """the plate is level, at_h mm above its middle height (0: the 119 mm gap): make that count 2048 in each servo, and find which way is up from the recording"""
    s = Servos(port); p = s.read()[0]
    if not LOG.exists(): sys.exit('Run "watch" first.')
    tr = np.array(json.loads(LOG.read_text()))
    if abs((p - tr[-1] + 2048) % 4096 - 2048).max() > 40: sys.exit('The plate moved after the recording. Run "watch" again.')
    d = (tr - tr[-1]) / STEPS
    low = d[np.argmax(abs(d).sum(1))]                  # the point furthest from the middle: the plate right down
    print('From the middle down to the lowest point, degrees per servo:', np.round(low, 1), '| the parts allow about', round(ARM_MIN - arms(at_h)[0]))
    up = -np.sign(low)
    if abs(low).min() < 20 or abs(low).max() > 100 or abs(up.sum()) != 3 or np.ptp(abs(low)) > 15:
        sys.exit('This does not look like "right down, then up to the middle, level". Nothing saved. Run "watch" again.')
    for i in IDS:                                      # 128: the present position becomes 2048 (kept in the servo). The servo is busy saving it
        s.ph.write1ByteTxRx(s.port, i, 40, 128)        # and often answers too late, so no answer is not an error here: the read below checks it
        time.sleep(.5); s.port.clearPort(); s.ph.write1ByteTxRx(s.port, i, 40, 0)
    time.sleep(.2); q = s.read()[0]
    if abs(q - 2048).max() > 12: sys.exit(f'The servos did not take the new middle: {q}')
    CAL.write_text(json.dumps(dict(up=up.astype(int).tolist(), before=p.tolist(), at_h=at_h, made=time.strftime('%Y-%m-%d %H:%M'))))
    print('Saved. Servos now read', q, '| up is', up.astype(int).tolist())

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['watch', 'level', 'status', 'test', 'brake', 'pose', 'dance', 'demo', 'off']); ap.add_argument('name', nargs='?', choices=list(DANCES))
    ap.add_argument('--port', default='COM7')
    for n, d in (('h', 0), ('lean', 0), ('az', 0), ('hold', 5), ('speed', 1), ('size', 1), ('secs', 12), ('force', None), ('minutes', 30)): ap.add_argument('--' + n, type=float, default=d)
    ap.add_argument('--dry', action='store_true')
    o = ap.parse_args()
    if o.what == 'watch': return watch(o.port, o.minutes)
    if o.what == 'level': return level(o.port, o.h)
    if o.what == 'off': return Servos(o.port).off()
    if o.what == 'status':
        p, load, v, c = Servos(o.port).read(); print('servo position', p, '| load %', load, '| volts', v, '| C', c)
        if CAL.exists(): print('arms, degrees above level:', np.round(Level().to_arms(p), 1))
        else: print('Not set up yet: "watch" and "level" come first.')
        return
    lean_limit(0)
    if o.what == 'dance':
        if not o.name: sys.exit('Which dance? ' + ', '.join(DANCES))
        if not (0 < o.speed <= 1.5 and 0 < o.size <= 1): sys.exit('--speed up to 1.5, --size up to 1')
        P = path(DANCES[o.name], o.speed, o.size, o.secs, Joint.HZ)
        print(f'{o.name}: arms {P.min():.0f} to {P.max():.0f} deg, fastest {abs(np.diff(P, axis=0)).max() * Joint.HZ:.0f} deg/s')
    if o.dry: return
    j = Joint(o.port, o.force or (30 if o.what == 'test' else 60))
    try:
        j.start()
        if o.what == 'test':
            print('Slowly to the middle, up, down, then a small lean all round:'); j.go(0, v=12)
            for h in (10, 20, 0, -10, -20, 0): j.go(h, v=12)
            for az in range(0, 361, 45): j.go(0, 5 * math.cos(math.radians(az)), 5 * math.sin(math.radians(az)), v=12, settle=.3)
            j.go(0, v=12)
        elif o.what == 'demo':
            j.go(0, v=30)
            for name, size in DEMO:
                print(name, flush=True)
                for a in path(DANCES[name], o.speed, size * o.size, 8, j.HZ): j.step(a, 300)
                for _ in range(j.HZ): j.step(j.a, 60)
        elif o.what == 'brake':
            brake(j)
        elif o.what == 'pose':
            az = math.radians(o.az); j.go(o.h, o.lean * math.cos(az), o.lean * math.sin(az), v=30 * o.speed)
            for _ in range(int(o.hold * j.HZ)): j.step(j.a, 60)
        else:
            j.go(0, v=30)
            for a in P: j.step(a, 300)
            j.go(0, v=30)
        print(f'Done. Largest lag {j.worst:.1f} deg, missed replies {j.s.misses}. Motors off.')
    except Stop as e: print('STOPPED:', e); sys.exit(1)
    except KeyboardInterrupt: print('Stopped by you.')
    finally:
        j.s.off()
        if j.trace: (HERE / 'joint1-last-run.json').write_text(json.dumps(j.trace))

if __name__ == '__main__': main()
