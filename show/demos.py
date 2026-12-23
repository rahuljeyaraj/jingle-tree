"""Three short demos, one for each joint, for filming how the tree moves. No music: the sound files are silence.

  python demos.py                                     checks all three on paper, and writes their silent sounds/demo_*.wav
  python jingle_dance.py --scene demo_hips --music    plays one on the tree (on the Pi); also demo_waist, demo_head, and demo_all: all three in a row

  hips  (joint 1, 3 motors)  pumps up and down, four hops, punches its lean right, left, towards you, away, a corkscrew, ta-da
  waist (joint 2, 2 motors)  the top two tiers: side to side, nods, quick circles, a figure of eight; the body stands still
  head  (joint 3, 1 motor)   the top tier and the star: four quick looks, all the way round and back, a shake, a spin

The lights stay off. With LIT = True the tiers that move are lit gold and the ones that stand still are dimmed.
"""
import numpy as np
import ceremony
from choreo import Dance
from showoff import bounce

PI2, sin, cos = 2 * np.pi, np.sin, np.cos
BEAT = .5                                                 # s. Every move lands on a beat, as in the scenes
ZERO = dict(h=0, s1=0, f1=0, s2=0, f2=0, t=0)

def helpers(p):
    pose = lambda b, way=1.2, **x: p.to(b, way, snap=1.12, overlap=0, **x)          # quick, lands with a little snap
    def wave(a, z, f, edge=1.5): p.wave(a, z, f, edge)
    return pose, wave

def _hips(p):
    """the whole tree: pumps up and down, hops, punches its lean to four sides, then a corkscrew and a big finish"""
    pose, wave = helpers(p)
    for n in range(3): pose(2 + 4 * n, 1.7, h=26); pose(4 + 4 * n, 1.7, h=-20)        # up, down, three times
    pose(14, 1.4, h=-5)
    wave(14.3, 23.9, lambda b: dict(h=22 * bounce((b - 14.3) / 1.2)), edge=.6)       # four hops, as big and soft as in Scene 2: harder braking stops the tree
    pose(25, 1.0, h=0)
    for b, x in ((26.5, dict(s1=1, f1=0)), (28, dict(s1=-1, f1=0)), (29.5, dict(s1=0, f1=1)), (31, dict(s1=0, f1=-1))): pose(b, 1.45, **x)      # right, left, towards you, away
    pose(32.5, 1.4, s1=0, f1=0)
    wave(33, 45, lambda b: dict(s1=sin(PI2 * (b - 33) / 6), f1=cos(PI2 * (b - 33) / 6), h=14 * sin(PI2 * (b - 33) / 3)), edge=2)      # round and round, rising and sinking
    pose(47, 1.6, h=36, f1=-.6); pose(50, 2.2, h=0, f1=0)                              # tall, leaning back: ta-da

def _waist(p):
    """the top two tiers: a head bob side to side, nods, fast circles, a figure of eight"""
    pose, wave = helpers(p)
    for n, k in enumerate((1, -1, 1, -1, 1, -1)): pose(2 + 1.5 * n, 1.2, s2=k)       # side to side
    pose(11, 1.0, s2=0, f2=1); pose(12.5, 1.0, f2=-.7); pose(14, 1.0, f2=1); pose(15.5, 1.0, f2=-.7); pose(17, 1.0, f2=0)      # nods
    wave(17.5, 27.5, lambda b: dict(s2=sin(PI2 * (b - 17.5) / 4), f2=cos(PI2 * (b - 17.5) / 4)), edge=1.5)      # round and round, quick
    wave(28, 40, lambda b: dict(s2=sin(PI2 * (b - 28) / 6), f2=.8 * sin(2 * PI2 * (b - 28) / 6)), edge=1.5)    # a figure of eight

def _head(p):
    """the top tier and the star: snaps left and right, a full sweep, a shake, a spin and back"""
    pose, wave = helpers(p)
    for n, k in enumerate((1, -1, 1, -1)): pose(2 + 2 * n, 1.9, t=45 * k)         # look, look, look, look
    pose(10, 1.4, t=0)
    pose(13.2, 2.4, t=115); pose(18, 4.6, t=-115); pose(20.8, 2.4, t=0)          # all the way round, one side to the other
    wave(21.2, 27.2, lambda b: dict(t=18 * sin(PI2 * (b - 21.2) / 2)), edge=1)    # no, no, no
    pose(29.6, 2.3, t=115); pose(32.2, 2.3, t=0)                                   # a quick spin, and back

def _rise(p):
    """for filming joint 1's twist: down to the bottom, slowly all the way up, hold, slowly down; twice"""
    pose, wave = helpers(p)
    for n in range(2):
        b = 18 * n; pose(b + 4, 3.0, h=-36); pose(b + 12, 7.0, h=36); pose(b + 18, 4.5, h=-36)
    pose(40, 3.0, h=0)

RISE = 20.5
def rise(): return _build(RISE, (_rise, RISE))
HIPS, WAIST, HEAD = 26.5, 21.5, 17.5                      # s each lasts
ALL = HIPS + WAIST + HEAD                                 # all three, one after the other
def _build(length, *steps):
    d = Dance(60 / BEAT, 0); at = 0.0
    for step, n in steps: step(d.part(at / BEAT)); at += n
    d.build(length); return d
def hips(): return _build(HIPS, (_hips, HIPS))
def waist(): return _build(WAIST, (_waist, WAIST))
def head(): return _build(HEAD, (_head, HEAD))
def all_(): return _build(ALL, (_hips, HIPS), (_waist, WAIST), (_head, HEAD))
MOVING = {'all': ceremony.K >= 0, 'rise': ceremony.K >= 0, 'hips': ceremony.K >= 0, 'waist': ceremony.K >= 1, 'head': ceremony.K >= 2}      # the tiers each joint moves (K: 0 bottom, 1, 2 top, 3 star)
GOLD = ceremony.LENGTH + 10                               # the gold, twinkling tree that Scene 1 leaves behind

LIT = False                                               # 2026-12-23: filmed with the lights off
def lights(which):
    still = ~MOVING[which]
    def f(T):
        if not LIT: return np.zeros((len(ceremony.K), 3))
        c = ceremony.lights(T + GOLD); c[still] *= .3; return c
    return f

if __name__ == '__main__':
    import wave
    from pathlib import Path
    from tree import Tree
    for name, make, length in (('rise', rise, RISE), ('hips', hips, HIPS), ('waist', waist, WAIST), ('head', head, HEAD), ('all', all_, ALL)):
        d = make(); Q = d.servos(); t = Tree('', 100, True); [t.limits(q) for q in Q]; [t.to_steps(q) for q in Q]
        v = np.gradient(Q, .02, axis=0); a = np.gradient(v, .02, axis=0); g = lambda x: ' '.join(f'{y:4.0f}' for y in abs(x).max(0))
        print(f'{name:5} {length:4.1f} s | arms {Q[:, :3].min():.0f} to {Q[:, :3].max():.0f} deg | joint 2 up to {abs(Q[:, 3:5]).max():.1f} | joint 3 {Q[:, 5].min():.0f} to {Q[:, 5].max():.0f}')
        print(f'      top speed {g(v)} deg/s | acceleration {g(a)} deg/s2 | ways made longer: {d.moved or "none"}')
        with wave.open(str(Path(__file__).resolve().parent / 'sounds' / f'demo_{name}.wav'), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(bytes(4 * int(length * 48000)))
