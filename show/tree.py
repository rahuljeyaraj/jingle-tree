"""All three joints at once: joint 1 (servos 1, 2, 3: lift and lean), joint 2 (servos 4, 5: lean), joint 3 (servo 6: turn).

  python tree.py status     where every joint is, supply, temperature. Moves nothing
  python tree.py slow       slowly: joint 1, then joint 2, then joint 3, then all three together
  python tree.py fast       all three together, back and forth, starting and stopping harder each round up to the servos'
                            top speed. A round that pushes the supply above 8.6 V (braking) ends the test: it parks
  python tree.py probe      each joint on its own, back and forth, 3 times at each of 200, 400, 700, 1000 deg/s2 (--reps, --accs,
                            --only 'joint 3'); prints the acceleration, speed and lag the servos really reached
  python tree.py dance      the five dances of the tree page, all joints, 8 s each, at --accs (deg/s2, default 2000; hop kept at 600, see ACC_CAP),
                            --reps times; --size 0.5 smaller. Full speed needs --force 100 --vmax 220
  python tree.py move NAME  one move of moves.py (the move catalogue, not in this repo yet), at --accs (deg/s2, default 600; a move's own
                            cap is kept), --size 0.5 smaller, --bpm 110 for a beat move, --secs 16 (default: its length, twice if it is short and loops).
                            Starts and ends in the middle, prints lag, speed, load and supply like dance.
  python tree.py off        motors off
         --leds: the LEDs follow the moves (XIAO bridge: servos and LEDs on one port, see leds.py)
Options: --port /dev/ttyACM0 (COM7 on Windows), --force 60 (motor strength, % of full; it also caps the speed),
         --vmax 140 (fast: top speed, deg/s, at most 2.4 x force), --dry (no servos: runs the
         moves on paper and prints the limits they reach)

Joint 1 needs joint1-level.json (joint1.py watch + level). Joints 2 and 3 count from joints23-home.json:
joint 2 straight there (both motors), joint 3 at 0 = the star looks to the front (servo 6 middle = 2048).
At the end it parks: joint 1 down to -40 mm, joint 2 straight, joint 3 back to its start; then the motors go off.
Every tick is written to tree-last-run.json: time, 6 told, 6 read (degrees), 6 load %, 6 volts.
"""
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
import joint1 as j1
from joint1 import Servos, Level, Stop, arms, STEPS, VOLT_MAX, ARM_MIN, ARM_MAX

HERE = Path(__file__).resolve().parent
HOME = HERE / 'joints23-home.json'
IDS = (1, 2, 3, 4, 5, 6)
J2_MAX = 10.0       # degrees each joint-2 motor may turn from straight. 7 (the dances' size) until 2026-12-21; the CAD check (stacked-joint/source/check2.py) had 10 all round
J2_LEAN = 10.0      # both together: the shells were drawn for 10 deg lean of joint 2 (1.2 to 3 mm left there)
J3_MAX = 120.0      # check3.py: no clash from -120 to 120. + = anticlockwise from above: the star goes to YOUR RIGHT
J3_SIGN = -1        # servo 6 turns the other way: its steps up took the star to your left
PER_FORCE = 2.4     # deg/s top speed per % of strength. 2026-12-19, 7.1 V: at --force 60 joint 3 topped out at 180 deg/s with load at 60 %,
                    # so the strength limit (register 48) also limits the speed (3.0 per %). 2.4 leaves 20 % to speed up and brake
PARK_H = -40.0      # joint 1 parks here (arms -55), so the plate drops only about 15 deg of arm onto its bottom stop
HZ = 50

class HighVolts(Stop): pass

def V(a, b, c): return np.array([a] * 3 + [b] * 2 + [c], float)
J1_TURN = 153.5     # deg. Joint 1 was leaned by hand to the true back, left, right and front (2026-12-21): the lean angles of joint1.py
                    # run the other way round, and joint1 angle = J1_TURN - real angle (146, 172, 147, 149: the average)
J1_TWIST, J1_TWIST_H = 0.0, -26.0   # deg per mm: turns the lean back to YOUR RIGHT as the tree rises. OFF: tried at 0.5 (13 deg at h 0) on 2026-12-21: no good,
                    # front and back both fell to the left. Without it the front is right for the twisted tree, the back still goes left
J1_RIGHT = 3.0      # deg to YOUR RIGHT added to every lean of joint 1: told to stand straight, the tree leaned a little to the left, at h 0 and at h 38.
                    # 3 was chosen by eye at h 38 (4.5 was too much). The dances' full leans to the right lose 3 deg (LEAN_MAX)
def j1pose(h, lx=0.0, ly=0.0):
    """arms for height h (mm) and a lean of lx deg to YOUR RIGHT, ly deg TOWARDS YOU, standing in front of the star"""
    lx = lx + J1_RIGHT
    L, a = math.hypot(lx, ly), math.radians(J1_TURN - J1_TWIST * (h - J1_TWIST_H)) - math.atan2(-ly, lx)
    return arms(*j1.inside(h, L * math.cos(a), L * math.sin(a)))

class Paper:
    """no servos (--dry): reads back what it was told"""
    misses = 0
    def __init__(self, p): self.p = np.array(p, float)
    def read(self): return self.p.copy(), np.zeros(6), np.full(6, 7.5), np.full(6, 30.0)
    def goals(self, pos, speed=0):
        for s, x in zip(IDS, pos):
            if not 0 <= round(x) <= 4095: raise Stop(f'servo {s}: goal {round(x)} is outside 0 to 4095')
        self.p = np.array(pos, float)
    def w1(self, *a): pass
    def w2(self, *a): pass
    def off(self): pass

class Tree(Level):
    """q: 6 angles in degrees: joint 1's arms of leg 1, 2, 3 (0 = level, + = up), joint 2's motors 4 and 5 (0 = straight), joint 3"""
    def __init__(self, port, force, dry=False):
        super().__init__()
        if not HOME.exists(): sys.exit('joints23-home.json is missing')
        h = json.loads(HOME.read_text()); self.home = np.array([h['4'], h['5'], h['6']], float)
        self.dry, self.force = dry, force
        self.s = Paper([2955, 2943, 2908, 3761, 1897, 2048]) if dry else Servos(port, IDS)
        self.trace, self.high, self.worst, self.late, self.passed = [], 0, 0.0, 0.0, None
        self.light = None                              # --leds: leds.MoveLight, sent after every servo read
        self.lag_max = np.full(6, 8.0)                 # deg a joint may fall behind the last 0.16 s of what it was told, for 0.2 s
    def to_steps(self, q): return np.r_[Level.to_steps(self, q[:3]), self.home + np.asarray(q[3:]) * STEPS * (1, 1, J3_SIGN)]
    def to_q(self, p): return np.r_[self.to_arms(p[:3]), ((p[3:] - self.home + 2048) % 4096 - 2048) / STEPS * (1, 1, J3_SIGN)]
    def start(self):
        p, _, v, c = self.s.read(); q = self.to_q(p)
        print(f'Joint 1 arms {np.round(q[:3], 1)}, joint 2 {np.round(q[3:5], 1)}, joint 3 {q[5]:.1f} deg | supply {v.min():.1f} V, {c.max():.0f} C', flush=True)
        if q[:3].min() < ARM_MIN - 18 or q[:3].max() > ARM_MAX + 8: raise Stop('a joint 1 arm is outside its range: run joint1.py watch and level again')
        if abs(q[3:5]).max() > J2_MAX + 5: raise Stop(f'joint 2 is {np.round(q[3:5], 1)} deg from straight: is joints23-home.json right?')
        if abs(q[5]) > J3_MAX: raise Stop(f'joint 3 is {q[5]:.0f} deg from its start')
        if v.min() < 6.2: raise Stop('supply too low')
        for s, x in zip(IDS, p):
            self.s.w2(s, 48, int(self.force * 10))
            self.s.w2(s, 42, int(x))                   # goal = where it is now, so nothing jumps when the motor comes on
        self.s.goals(p, 200); self.stiff()
        for s in IDS: self.s.w1(s, 40, 1)
        self.q, self.t = q, time.perf_counter()
        self.hist = [q] * 8; self.sag, self.extra, self.run = np.zeros(6), np.zeros(6), None
    def limits(self, q, was=None):
        """was: the pose before. A motor under load can stand a little past its limit (0.1 deg after a deep bow, 2026-12-22): from there it may move, but never further out"""
        w = np.zeros(6) if was is None else np.asarray(was, float); top = lambda full, now: max(full, now) + 1e-6
        if abs(q[3:5]).max() > top(J2_MAX, abs(w[3:5]).max()) or math.hypot(q[3], q[4]) > top(J2_LEAN, math.hypot(w[3], w[4])): raise Stop(f'program fault: joint 2 told {np.round(q[3:5], 1)}')
        if abs(q[5]) > top(J3_MAX, abs(w[5])): raise Stop(f'program fault: joint 3 told {q[5]:.0f}')
        if q[:3].max() > top(ARM_MAX, w[:3].max()): raise Stop(f'program fault: joint 1 told {np.round(q[:3], 1)}')
    AHEAD = .04         # s. See ahead in step()
    PUSH = np.array([.2, .2, .2, .1, .1, 0])          # deg. Dry friction holds a slow joint until its goal is this far away, then it jumps: so the goal is put that much further on, the way it moves
    STIFF = 64          # for the scenes. Slow sway on the tree, 2026-12-21, with 32 and no push / 64 and this push: motors standing still 18 / 6 % of the time (worst arm), no shaking
    def stiff(self, p=32):
        """how hard the servos pull towards their goal (register 21, from the factory 32). The settings stay locked (register 55 = 1), so this is gone when the power goes off"""
        for s in IDS[:5]:
            for a, v in ((55, 1), (21, int(p))):
                for k in range(4):
                    try: self.s.w1(s, a, v); break
                    except Stop:
                        if k == 3: raise
    def step(self, q, vmax, ahead=None):
        """one tick: towards q, no joint faster than its vmax (deg/s), then look at the servos.
        ahead: where q will be AHEAD s from now. Then each servo gets the speed it needs just now, and a goal a little further on the same way that it never reaches, so it glides.
        Without it they get a new goal every 20 ms at full speed: in slow moves they jump there and wait (measured 2026-12-21: standing still 20 % of the time)"""
        dt = 1 / HZ; d = np.asarray(q, float) - self.q; m = (abs(d) / (vmax * dt)).max()
        was = self.q; self.q = was + (d / m if m > 1 else d); self.limits(self.q, was)
        if ahead is None: self.extra, self.run = self.extra * .97, None; self.s.goals(self.to_steps(self.q + self.extra), 0)         # speed 0: no limit in the servo, the limit is here
        else:
            g = np.asarray(ahead, float); self.limits(g); way = (g - self.q) / self.AHEAD
            if hasattr(self, 'real'): self.sag = np.clip(self.sag - .6 * dt * np.clip(self.real - self.hist[-1], -3, 3), -1, 1)      # what the servos stay behind over a second or two: the tree's weight on the arms
            self.extra = self.PUSH * np.tanh(way / 2) + self.sag * (1, 1, 1, 1, 1, 0)
            if self.run is None: self.run = self.q.copy()
            u = way + 10 * (self.q + self.extra - self.run); goal = self.run + .1 * u; self.run = self.run + u * dt      # run: where the servos' own moving goal is by now
            sp = np.clip(abs(u) * STEPS, 12, 3400); self.s.goals(self.to_steps(goal), np.r_[sp[:3][self.order], sp[3:]])
        p, load, v, c = self.s.read(); real = self.to_q(p)
        if self.light and not self.dry: self.light(self.s.port, self.q, abs(d).max() / dt)
        self.hist = self.hist[1:] + [self.q]
        lo, hi = np.min(self.hist, 0), np.max(self.hist, 0)            # normal lag does not count, a blocked joint does
        off = np.maximum(np.maximum(lo - real, real - hi), 0)
        self.worst = max(self.worst, off.max()); self.late = self.late + dt if (off > self.lag_max).any() else 0.0
        if self.late > .2: raise Stop(f'servo {IDS[int(np.argmax(off - self.lag_max))]} is {off.max():.0f} deg behind: something blocks it, or the strength is too low')
        if c.max() >= 60: raise Stop(f'too hot: {c.max():.0f} C')
        if v.min() < 5.6: raise Stop(f'supply too low: {v.min():.1f} V')
        self.high = self.high + 1 if v.max() > VOLT_MAX else 0
        if self.high >= 2: raise HighVolts(f'servo supply {v.max():.1f} V, above {VOLT_MAX}: braking pushes current back into the supply')
        self.load, self.real = load, real
        self.trace.append([round(self.t if self.dry else time.perf_counter(), 4)] + [round(float(x), 2) for x in (*self.q, *real, *load, *v)])
        if self.dry: self.t += dt; return
        self.t += dt; w = self.t - time.perf_counter()
        if w > 0: time.sleep(w)
        else: self.t = time.perf_counter()
    def go(self, b, v, settle=.6, say=''):
        """to q = b, all joints arriving together, starting and stopping softly; v: deg/s per joint"""
        b, a = np.asarray(b, float), self.q.copy(); n = max(1, int(1.5 * (abs(b - a) / v).max() * HZ))
        for i in range(1, n + 1): x = i / n; self.step(a + (b - a) * x * x * (3 - 2 * x), 2 * v)
        for _ in range(int(settle * HZ)): self.step(b, 2 * v)
        if say: print(f'  {say:28s} off by {abs(self.real - b).max():4.1f} deg   load % {np.round(abs(self.load)).astype(int)}', flush=True)
    def park(self):
        self.high, self.late = 0, 0.0
        if hasattr(self, 'real'): self.q = self.real.copy(); self.hist = [self.q] * 8     # from where the joints are, not where they were told
        print('Parking: joint 1 low, joint 2 straight, joint 3 to its start', flush=True)
        self.go(np.r_[j1pose(PARK_H), 0, 0, 0], V(15, 8, 40), settle=.3)

def soften(P, amax, vmax):
    """the path as the servos can follow it: each joint's speed changes by at most amax deg/s2 and stays under vmax"""
    dt, x, v, out = 1 / HZ, P[0].copy(), np.zeros(P.shape[1]), [P[0].copy()]
    for target in P[1:]:
        e = target - x
        want = np.sign(e) * np.minimum(np.minimum(abs(e) / dt, np.sqrt(2 * amax * abs(e))), vmax)
        v = v + np.clip(want - v, -amax * dt, amax * dt)
        x = x + v * dt; out.append(x.copy())
    return np.array(out)

def slow(t):
    s1 = s2 = s3 = V(12, 6, 30)        # deg/s: joint 1 arms, joint 2, joint 3
    print('Joint 1 (joints 2 and 3 hold still):', flush=True)
    t.go(np.r_[j1pose(0), 0, 0, 0], s1, say='joint 1 to the middle')
    for h in (20, -20, 0): t.go(np.r_[j1pose(h), 0, 0, 0], s1, say=f'joint 1 h {h:+d} mm')
    for az in range(0, 361, 45):
        a = math.radians(az); t.go(np.r_[j1pose(0, 5 * math.cos(a), 5 * math.sin(a)), 0, 0, 0], s1, settle=.2)
    t.go(np.r_[j1pose(0), 0, 0, 0], s1, say='joint 1 lean 5 all round')
    print('Joint 2:', flush=True)
    for a, b in ((5, 0), (-5, 0), (0, 0), (0, 5), (0, -5), (0, 0)):
        t.go(np.r_[j1pose(0), a, b, 0], s2, say=f'joint 2 motors {a:+d} {b:+d}')
    for k in range(17):
        a = 2 * math.pi * k / 16; t.go(np.r_[j1pose(0), 5 * math.cos(a), 5 * math.sin(a), 0], s2, settle=.05)
    t.go(np.r_[j1pose(0), 0, 0, 0], s2, say='joint 2 lean 5 all round')
    print('Joint 3:', flush=True)
    for d in (90, -90, 0): t.go(np.r_[j1pose(0), 0, 0, d], s3, say=f'joint 3 to {d:+d}')
    print('All three together:', flush=True)
    for h, a, b, d in ((15, 4, 0, 60), (-15, -4, 0, -60), (10, 0, 4, 30), (-10, 0, -4, -30), (0, 0, 0, 0)):
        t.go(np.r_[j1pose(h, 3 * math.copysign(1, h) if h else 0, 0), a, b, d], V(10, 5, 25), say=f'h {h:+d}, joint 2 {a:+d} {b:+d}, joint 3 {d:+d}')

def fast(t, vmax):
    """back and forth, all joints at once: joint 1 up and down 20 mm, joint 2 leaning 7 deg each way (5 + 5), joint 3 turning 180 deg"""
    lo, hi = np.r_[j1pose(-10), -5, -5, -90], np.r_[j1pose(10), 5, 5, 90]
    t.go(np.r_[j1pose(0), 0, 0, 0], V(12, 6, 30), say='to the middle')
    t.go(lo, V(12, 6, 30), say='to the start')
    for acc in (330, 600, 1000, 1500, 2000):     # 2000: the most the tipping and strength checks of the base looked at (README 2026-12-19)
        n0 = len(t.trace); hold = int(2.2 * HZ)
        for a0, a1 in ((lo, hi), (hi, lo)):
            for q in soften(np.array([a0] + [a1] * hold), acc, vmax)[1:]: t.step(q, V(400, 400, 400))
        d = np.array(t.trace[n0:]); sp = abs(np.gradient(d[:, 7:13], d[:, 0], axis=0)).max(0) if not t.dry else abs(np.diff(d[:, 1:7], axis=0)).max(0) * HZ
        print(f'  {acc:4.0f} deg/s2: top speed joint 1 {sp[:3].max():3.0f}, joint 2 {sp[3:5].max():3.0f}, joint 3 {sp[5]:3.0f} deg/s | '
              f'supply {d[:, 19:25].min():.1f} to {d[:, 19:25].max():.1f} V | load up to {abs(d[:, 13:19]).max():.0f} %', flush=True)
        t.passed = acc

def stats(t, n0, k):
    """joint k (index into q) since trace row n0: most lag, top speed, top acceleration (both from the readings), load, supply"""
    d = np.array(t.trace[n0:]); tt = d[:, 0]; told, real = d[:, 1 + k], d[:, 7 + k]
    if t.dry: real = told
    v = (real[3:] - real[:-3]) / (tt[3:] - tt[:-3])                    # speed over 60 ms
    a = (v[5:] - v[:-5]) / (tt[6:-2] - tt[1:-7]) if len(v) > 5 else np.zeros(1)     # its change over 100 ms
    return abs(told - real).max(), abs(v).max(), abs(a).max(), abs(d[:, 13 + k]).max(), d[:, 19:25].min(), d[:, 19:25].max()

PROBES = (('joint 1 up/down 20 mm', [0, 1, 2], lambda x: np.r_[j1pose(10 * x), 0, 0, 0], 0),
          ('joint 2 motor 4 +-5', [3], lambda x: np.r_[j1pose(0), 5 * x, 0, 0], 3),
          ('joint 2 motor 5 +-5', [4], lambda x: np.r_[j1pose(0), 0, 5 * x, 0], 4),
          ('joint 3 turn +-60', [5], lambda x: np.r_[j1pose(0), 0, 0, 60 * x], 5))

def probe(t, reps, accs, vmax, only=None):
    """each joint on its own (the others hold still), back and forth, reps times at each acceleration; prints what the servos really did"""
    t.lag_max[5] = 30.0                                # joint 3 may lag more here: this test is to measure its lag
    t.go(np.r_[j1pose(0), 0, 0, 0], V(12, 6, 30), say='all to the middle')
    for name, ks, pose, k in PROBES:
        if only and only not in name: continue
        lo, hi = pose(-1), pose(1); D = abs(hi - lo).max()
        t.go(lo, V(12, 6, 30), settle=.4)
        print(f'{name}:', flush=True)
        for acc in accs:
            hold = int((2 * math.sqrt(D / acc) + D / vmax + .6) * HZ)
            for r in range(reps):
                n0 = len(t.trace)
                try:
                    for a0, a1 in ((lo, hi), (hi, lo)):
                        for q in soften(np.array([a0] + [a1] * hold), acc, vmax)[1:]: t.step(q, V(400, 400, 400))
                except HighVolts as e:
                    print(f'  {acc:4.0f} deg/s2 try {r + 1}: STOPPED, {e}', flush=True)
                    t.high = 0; t.go(lo, V(12, 6, 30), settle=1); break
                lag, vt, at, load, vlo, vhi = stats(t, n0, k)
                print(f'  told {acc:4.0f} deg/s2 try {r + 1}: real top acceleration {at:5.0f} deg/s2, top speed {vt:4.0f} deg/s, most lag {lag:4.1f} deg, '
                      f'load {load:3.0f} %, supply {vlo:.1f}-{vhi:.1f} V', flush=True)
            else: continue
            break
        t.go(np.r_[j1pose(0), 0, 0, 0], V(12, 6, 30), settle=.4)
    t.lag_max[5] = 8.0

# ---------- the dances, all three joints: heave 3.9 cm, lean 7 and 7 deg ----------
# t in s -> joint 1 heave mm, joint 1 lean side and front, joint 2 lean side and front (deg), joint 3 turn (deg).
# + side = the tree's right = your left, + front = towards you, + turn = anticlockwise from above, as on the page. Real directions checked on the tree 2026-12-21.
HV, DL, kf, sin, PI = 39.0, 7.0, j1.kf, math.sin, math.pi
def d_hop(t):
    c = t % 3
    return (HV * kf(c, [(0, 0), (.65, -1), (.75, -1), (1.25, 1), (1.35, 1), (1.8, -.6), (2.15, .15), (2.5, 0)]), 0, 2 * kf(c, [(0, 0), (.65, 1), (.75, 1), (1.25, -.3), (1.8, .4), (2.4, 0)]),
            0, 7 * kf(c - .08, [(0, 0), (.65, 1), (.75, 1), (1.2, -1), (1.35, -1), (1.8, .6), (2.3, 0)]), 0)
def d_peek(t):
    c = t % 6; e = kf(c, [(0, 0), (1.1, 1), (2.9, 1), (3.15, 0)])
    return (-.5 * HV * e + e * 1.2 * sin(2 * PI * 1.3 * c), -.75 * DL * e, .3 * DL * e, -1.1 * DL * e, .5 * DL * e, 35 * kf(c, [(.4, 0), (1.3, 1), (2.9, 1), (3.1, 0)]))
def d_sway(t):
    a = lambda k: sin(PI * t - .5 * k)
    return .6 * HV * (abs(a(0)) - .64), DL * a(0), 0, DL * a(1), 0, 10 * sin(PI * t - 1.2)
def d_look(t):
    tn = kf(t % 8, [(0, 0), (1, 60), (2.6, 60), (3.8, -60), (5.4, -60), (6.4, 0)])
    return .5 * HV * abs(tn) / 60, 0, 0, .4 * DL * tn / 60, .25 * DL * abs(tn) / 60, tn
def d_giggle(t):
    c = t % 3; on = sin(PI * c / 1.8) if c < 1.8 else 0
    return .15 * HV * on * sin(2 * PI * 3.5 * t), 0, 0, 3 * on * sin(2 * PI * 4 * t), 1.5 * on * sin(2 * PI * 3 * t + 1), 15 * on * sin(2 * PI * 3 * t)
DANCES = dict(look=d_look, peek=d_peek, sway=d_sway, giggle=d_giggle, hop=d_hop)    # the order of joint1.py's demo
ACC_CAP = dict(hop=600.0)   # deg/s2. 2026-12-19: hop's landing (joint 1 braking the whole tree from about 180 deg/s) pushed the supply to 8.8 V at 1000,
                            # 10.1 at 2000; 7.4 at 600. With 2000 uF at the servo board (2026-12-21, brake_test.py, arms +28 to -32):
                            # 7.4 V at 600, 8.7 at 800: the voltage climbs slower than before, but the cap stays 600

def j2clamp(a, b):
    a, b = max(-J2_MAX, min(J2_MAX, a)), max(-J2_MAX, min(J2_MAX, b)); L = math.hypot(a, b)
    return (a, b) if L <= J2_LEAN else (a * J2_LEAN / L, b * J2_LEAN / L)

J2_TURN = 156.0     # deg. By hand (2026-12-21): joint 2's true front is 65 deg in the plane of motors 4 and 5, true left -23: turned, not mirrored
J2_RIGHT = 3.0      # deg to YOUR RIGHT added to every lean of joint 2: told to stand straight, the top two tiers leaned to the left (2026-12-23, by eye).
                    # 3 is a first try, like joint 1's. A full lean to the right loses it (J2_LEAN)
def j2pose(lx=0.0, ly=0.0):
    """motors 4 and 5 for joint 2 leaning lx deg to YOUR RIGHT, ly deg TOWARDS YOU. A lean too big for a motor is made smaller, in the same direction"""
    lx = lx + J2_RIGHT
    L, a = min(J2_LEAN, math.hypot(lx, ly)), math.radians(J2_TURN) + math.atan2(-ly, lx)
    a, b = L * math.cos(a), L * math.sin(a); k = min(1.0, J2_MAX / max(abs(a), abs(b), 1e-9)); return a * k, b * k

def dance_path(f, secs, size=1.0):
    """q per tick; grows in and shrinks out over half a second, starts and ends in the middle"""
    out, n = [], int(secs * HZ)
    for i in range(n):
        g = min(1, i / HZ / .5, (n - i) / HZ / .5)
        u, s0, f0, s1, f1, tn = (x * size * g for x in f(i / HZ))
        out.append(np.r_[j1pose(u, -s0, f0), j2pose(-s1, f1), max(-J3_MAX, min(J3_MAX, tn))])     # + side of the page = the tree's right = YOUR LEFT
    return np.array(out + [out[-1]] * HZ)

def group_stats(t, n0):
    """per joint (1, 2, 3): most lag, top speed (from the readings), most load; supply: highest, and lowest seen by 2 or more servos at once"""
    d = np.array(t.trace[n0:]); tt = d[:, 0]; told, real = d[:, 1:7], (d[:, 1:7] if t.dry else d[:, 7:13])
    v = abs(real[3:] - real[:-3]) / (tt[3:] - tt[:-3])[:, None]; lag = abs(told - real); load = abs(d[:, 13:19]); V = d[:, 19:25]
    g = lambda x, red: [red(x[:, :3]), red(x[:, 3:5]), red(x[:, 5])]
    low = V[(V < 6.9).sum(1) >= 2]
    return g(lag, np.max), g(v, np.max), g(load, np.max), V.max(), (low.min() if len(low) else V.min())

def demo(t, acc, vmax, size=1.0):
    t.go(np.r_[j1pose(0), 0, 0, 0], V(12, 6, 30), settle=.3)
    for name, f in DANCES.items():
        n0 = len(t.trace)
        a = min(acc, ACC_CAP.get(name, acc))
        if t.light: t.light.mood(name)
        for q in soften(dance_path(f, 8, size), a, vmax)[1:]: t.step(q, V(400, 400, 400))
        for _ in range(HZ): t.step(t.q, V(60, 60, 60))
        lag, sp, load, vhi, vlo = group_stats(t, n0)
        print(f'  {name:7s} {a:4.0f} deg/s2 | lag {lag[0]:4.1f} {lag[1]:4.1f} {lag[2]:4.1f} deg | top speed {sp[0]:3.0f} {sp[1]:3.0f} {sp[2]:3.0f} deg/s | '
              f'load {load[0]:3.0f} {load[1]:3.0f} {load[2]:3.0f} % | supply {vlo:.1f}-{vhi:.1f} V   (joint 1, 2, 3)', flush=True)

def run_move(t, name, acc, vmax, size=1.0, bpm=None, secs=None, nocap=False):
    """one move of moves.py, through the same path as the dances: dance_path (limits, grow in and out), soften, step. nocap: ignore the move's own acceleration cap"""
    import moves
    if name not in moves.MOVES: raise Stop(f'no move called {name!r}: python moves.py list')
    m = moves.MOVES[name]; a = acc if nocap else min(acc, m.acc or acc)
    if t.light: t.light.mood(name)
    t.go(np.r_[j1pose(0), 0, 0, 0], V(12, 6, 30), settle=.3)
    n0 = len(t.trace)
    for q in soften(moves.path(m, secs, size, bpm), a, vmax)[1:]: t.step(q, V(400, 400, 400))
    for _ in range(HZ): t.step(t.q, V(60, 60, 60))
    lag, sp, load, vhi, vlo = group_stats(t, n0)
    print(f'  {name:12s} {a:4.0f} deg/s2, size {size} | lag {lag[0]:4.1f} {lag[1]:4.1f} {lag[2]:4.1f} deg | top speed {sp[0]:3.0f} {sp[1]:3.0f} {sp[2]:3.0f} deg/s | '
          f'load {load[0]:3.0f} {load[1]:3.0f} {load[2]:3.0f} % | supply {vlo:.1f}-{vhi:.1f} V   (joint 1, 2, 3)', flush=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=['status', 'slow', 'fast', 'probe', 'dance', 'move', 'off']); ap.add_argument('name', nargs='?')
    ap.add_argument('--bpm', type=float, default=None); ap.add_argument('--secs', type=float, default=None)
    ap.add_argument('--nocap', action='store_true', help="move: ignore a move's own acceleration cap (hop 600)")
    ap.add_argument('--size', type=float, default=1.0)
    ap.add_argument('--reps', type=int, default=None); ap.add_argument('--accs', default=None); ap.add_argument('--only', default=None)
    ap.add_argument('--port', default='COM7'); ap.add_argument('--force', type=float, default=60); ap.add_argument('--dry', action='store_true')
    ap.add_argument('--leds', action='store_true', help='light the LEDs with the moves (XIAO bridge on the same port)')
    ap.add_argument('--vmax', type=float, default=140, help='fast: top speed of every joint, deg/s')
    o = ap.parse_args()
    if not 0 < o.force <= 100: sys.exit('--force 1 to 100')
    if o.vmax > PER_FORCE * o.force: sys.exit(f'--vmax {o.vmax:.0f} is too fast for --force {o.force:.0f}: at most {PER_FORCE * o.force:.0f}')
    if o.what == 'off': return Servos(o.port, IDS).off()
    t = Tree(o.port, o.force, o.dry)
    if o.leds and not o.dry:
        import leds; t.light = leds.MoveLight()
    if o.what == 'status':
        p, load, v, c = t.s.read(); q = t.to_q(p)
        print(f'Joint 1 arms {np.round(q[:3], 1)} | joint 2 {np.round(q[3:5], 1)} | joint 3 {q[5]:.1f} deg | volts {v} | C {c}')
        return
    try:
        t.start()
        if o.what == 'slow': slow(t)
        elif o.what == 'probe': probe(t, o.reps or 3, [float(x) for x in (o.accs or '200,400,700,1000').split(',')], o.vmax, o.only)
        elif o.what == 'move':
            if not o.name: raise Stop('which move? python moves.py list')
            names, stops = o.name.split(','), 0       # several moves: one after another, no parking between them
            for i, name in enumerate(names):
                if len(names) > 1: print(f'== {i + 1}/{len(names)} {name}', flush=True)
                try:
                    for acc in [float(x) for x in (o.accs or '600').split(',')]:
                        for r in range(o.reps or 1): run_move(t, name, acc, o.vmax, o.size, o.bpm, o.secs, o.nocap)
                except Stop as e:                     # park, check, go on with the next move; two stops end the run
                    print('  STOPPED:', e); stops += 1; t.park()
                    if stops >= 2 or i == len(names) - 1: raise Stop('ended after two stops' if stops >= 2 else str(e))
                    t.s.off(); time.sleep(2); t.start()
        elif o.what == 'dance':
            for acc in [float(x) for x in (o.accs or '2000').split(',')]:
                for r in range(o.reps or 1):
                    print(f'Dances at {acc:.0f} deg/s2, size {o.size}, try {r + 1}:', flush=True)
                    try: demo(t, acc, o.vmax, o.size)
                    except HighVolts as e: print('  STOPPED:', e); t.park(); raise Stop('ended after the supply went too high')
        else:
            try: fast(t, o.vmax)
            except HighVolts as e: print('STOPPED:', e)
            print(f'Passed up to {t.passed} deg/s2.')
        t.park()
        print(f'Done. Largest lag {t.worst:.1f} deg, missed replies {t.s.misses}. Motors off.')
    except Stop as e:            # lower the tree before the motors go off, so it does not drop from the middle (2026-12-19 it did)
        print('STOPPED:', e)
        try: t.park()
        except Stop as e2: print('STOPPED while parking:', e2)
    except KeyboardInterrupt: print('Stopped by you.')
    finally:
        t.s.off()
        if t.light: import leds; leds.off(t.s.port)
        if t.trace and not o.dry: (HERE / 'tree-last-run.json').write_text(json.dumps(t.trace))

if __name__ == '__main__': main()
