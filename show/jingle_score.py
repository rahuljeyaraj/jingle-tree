"""Jingle Bells, version 4: the SCORE. Read it like the song: which move lands on which word. The engine is choreo.py, the lights are jingle_dance.py's.

  python jingle_score.py            checks the dance on paper: limits, and how it compares with version 3
  python jingle_dance.py --new ...  dances it (on the Pi); without --new: version 3

Change the dance here. Every line is   MOVE(part, word, ...)   side 1 = to your right, -1 = left (a mirrored part swaps them by itself).
"""
import numpy as np
from choreo import Dance
sin, cos, PI = np.sin, np.cos, np.pi

BPM, START, LENGTH = 120, 4.02, 103.0
VERSE = {'dash': 0, 'snow': 2, 'one horse': 4, 'sleigh': 6, 'fields': 8, 'go': 10, 'laugh': 12, 'way': 14, 'bells': 16, 'bob': 17, 'ring': 18,
         'spirits': 20, 'bright': 22, 'fun': 24, 'sing': 26, 'song': 28, 'tonight': 30}
CHORUS = {'jingle': 0, 'BELLS': 1, 'jingle 2': 2, 'BELLS 2': 3, 'jingle 3': 4, 'all': 5, 'WAY': 6, 'oh': 8, 'fun': 9, 'ride': 11, 'one horse': 12, 'open': 13, 'SLEIGH': 14, 'HEY': 15}

# ---------- the moves ----------
def crouch(p, w, h=-14, way=1.1, **k): p.to(w, way, h=h, **k)
def throw(p, w, side, whip=False, turn=65, h=12, way=1.6):
    """the whole tree thrown to one side. whip: the body goes first with the head hanging back, and the head and star whip over a beat later"""
    p.hit(w, way, h=h, s1=.88 * side, f1=.1); b = p.beat(w)
    if whip: p.to(w, way, s2=-.45 * side); p.hit(b + 1, .95, wind=0, s2=.9 * side, f2=.15); p.to(b + 1, 2.3, t=turn * side, snap=1.1)
    else: p.hit(w, way, s2=.9 * side, f2=.15); p.to(w, 2.3, t=turn * side, snap=1.1)
def rise(p, w, h=32, way=2.2, back=.5): p.to(w, way, h=h, s1=0, s2=0, f1=-.6 * back, f2=-back)
def look(p, w, turn, way=2.4): p.to(w, way, t=turn)
def laugh(p, a, z):
    """ha ha ha: the head thrown back, two shakes a second, dying away"""
    p.wave(a, z, lambda b: dict(h=-4 * cos(2 * PI * b), f2=.3 * cos(2 * PI * (b - .2))), edge=.4)
def swing_like_a_bell(p, w, n=3, big=.8):
    """the body swings to and fro once a beat, smaller each time; the head hangs behind like the clapper; the star wags against it"""
    for i in range(n):
        k = big * (1, .85, .6, .4)[i] * (-1) ** i; b = p.beat(w) + i
        p.to(b, 1.0, s1=k, h=(4, 2, 0, 0)[i]); p.to(b + .3, 1.0, s2=-.75 * k); p.to(b, 1.0, t=45 * k)
    p.to(p.beat(w) + n, 1.0, s1=0, s2=0, t=0)
def roll(p, a, z, turns=1.0, big=.85):
    """a big circle; the head runs a quarter circle behind the body, so it winds like a snake; the star sweeps along"""
    a, z = p.beat(a), p.beat(z); w = 2 * PI * turns / (z - a); star = min(65, 74 / w)      # as far as the star's servo can go at this pace
    p.wave(a - .3, z + .4, lambda b: dict(s1=big * sin(w * (b - a)), f1=big * cos(w * (b - a)), s2=big * sin(w * (b - a) - 1.2), f2=big * cos(w * (b - a) - 1.2),
                                          t=star * sin(w * (b - a) + .4), h=9 * sin(w * (b - a))), edge=.9)
def bow(p, w, h=-35, way=2.2): p.to(w, way, h=h, s1=0, s2=0, f1=.35, f2=.85, t=0)
def bells(p, w, side, head=.85, h=26):
    """the hook of the chorus: jumps up and out to one side"""
    p.hit(w, 1.25, h=h, s1=.88 * side, f1=0, s2=head * side, f2=-.1); p.to(w, 1.6, t=58 * side, snap=1.15)
def stairs(p, side):
    """jingle all the way: climbs in three steps, one on each stressed word; the star clicks round, clicks, and then whips all the way"""
    p.to('jingle 3', .95, h=-16, s1=0, s2=0, f1=.15, f2=.35)
    for w, h, t, f in (('all', 2, -24, .1), ('WAY', 19, 8, -.2), (7, 35, None, -.5)):
        p.hit(w, .92, wind=0, over=.08, h=h, f2=f, f1=.5 * f)
        if t is not None: p.hit(w, .9, wind=0, over=.05, t=t * side)
    p.to(7.7, 1.65, t=100 * side, snap=1.1)
def gallop(p, a, z, mm=11):
    """riding the sleigh: up and down every two beats, the body rocks, the head a moment behind it"""
    p.wave(a, z, lambda b: dict(h=-mm * cos(PI * b), f1=.4 * cos(PI * b - .5), f2=.6 * cos(PI * b - 1.1)), edge=.7)
def swoosh(p, w, side, h=6):
    """down on one side, through the bottom, up on the other"""
    b = p.beat(w); p.to(b - 1.3, 1.3, h=-20, s1=.88 * side, s2=.6 * side, f1=.25, f2=.35, t=48 * side)
    p.hit(b, 1.3, h=h, s1=-.88 * side, s2=-.88 * side, f1=0, f2=0); p.to(b, 1.5, t=-48 * side)
def hey(p, w='HEY'): p.hit(w, 1.0, wind=0, over=.09, h=34, s1=0, s2=0, f1=-.25, f2=-.55, t=0)

# ---------- the parts ----------
def verse(p, r):
    whip = r == 1                                           # round 2: the head and the star answer a beat after the body
    p.groove(.8, 7.4)
    crouch(p, .5, s1=-.3, s2=-.3);         throw(p, 'snow', 1, whip)               # DASHING through the SNOW
    crouch(p, 4.5, f1=.45, f2=.5, s1=0);   throw(p, 'sleigh', -1, whip)            # in a one horse open SLEIGH
    rise(p, 'go');  look(p, 9.6, (55, 75, 95)[r], 3.0);  look(p, 12.4, -15)          # o'er the fields we GO: slow and tall, looking far (contrast)
    p.groove(10, 13, 1.5)
    p.hit('way', 1.5, h=12, f1=-.45, f2=-.65, t=0);  laugh(p, 'way', 16.2)          # LAUGHING all the WAY
    p.to(16, 1.3, h=2, f1=0, f2=0);  swing_like_a_bell(p, 'bob', 3)                 # bells on BOBtail RING
    crouch(p, 20.1, h=-29, way=1.3, f1=.3, f2=.6)
    p.hit('bright', 2.0, wind=0, h=34, f1=-.3, f2=-.6)                              # making spirits BRIGHT: from the floor to the top
    p.to('fun', 1.5, h=0, f1=0, f2=0);  roll(p, 'fun', 28, (1, 1, 1.5)[r])          # what FUN it is to ride and SING
    bow(p, 'tonight')                                                               # a sleighing song toNIGHT: sinks, and keeps quite still
def chorus(p, r, second, last):
    if second: crouch(p, .3, h=4, way=1.0, f1=0, f2=0)                             # the HEY hangs in the air first
    bells(p, 'BELLS', 1);  crouch(p, 'jingle 2', h=1, way=.9);  bells(p, 'BELLS 2', -1)       # jingle BELLS, jingle BELLS
    stairs(p, 1)                                                                    # jingle ALL the WAY
    p.to('oh', 1.2, h=-2, f1=0, f2=0);  gallop(p, 7.9, 12);  look(p, 'ride', 0, 3.2)  # oh what fun it is to ride
    swoosh(p, 'SLEIGH', 1, -16 if last else 6)                                      # in a one horse open SLEIGH
    if not last: hey(p)                                                             # HEY! (the last time it stays down there, for the last note)

# ---------- the song: intro, three rounds of verse, chorus, chorus the other way round, each round bigger; the last note ----------
def make():
    d = Dance(BPM, START)
    p = d.part(0); p.to(-6, 1.6, h=-34, f2=.8, f1=.3); p.to(-4.4, 1.2, t=45); p.to(-3, 1.4, t=-45); p.to(-1.4, 1.3, t=0); p.to(-.6, 1.4, h=0, f1=0, f2=0)   # asleep, looks about, wakes up
    for r in range(3):
        side, size, b = (1, -1, 1)[r], (.9, .95, 1.0)[r], 64 * r
        verse(d.part(b, VERSE, side, size), r)
        chorus(d.part(b + 32, CHORUS, side, size), r, False, False)
        chorus(d.part(b + 48, CHORUS, -side, size), r, True, r == 2)
    p = d.part(192); p.hit(0, 1.9, wind=0, h=36, f1=-.35, f2=-.7, s1=0, s2=0, t=0); p.to(4, 3, h=20, f1=0, f2=0)                                      # the last note: up to the star, then rests
    d.build(LENGTH); return d

def report(name, Q, HZ=50):
    v = np.gradient(Q, 1 / HZ, axis=0); a = np.gradient(v, 1 / HZ, axis=0); m, mv, ma = Q[:, :3].mean(1), v[:, :3].mean(1), a[:, :3].mean(1); f = lambda x: ' '.join(f'{y:5.0f}' for y in x)
    print(f'{name}: arms {Q[:, :3].min():.0f} to {Q[:, :3].max():.0f} | joint 2 {abs(Q[:, 3:5]).max():.1f} | turn {Q[:, 5].min():.0f} to {Q[:, 5].max():.0f}')
    print(f'   top speed {f(abs(v).max(0))} deg/s | top acceleration {f(abs(a).max(0))} deg/s2 | braking on the way down {ma[mv < -10].max():.0f} | nearly still {100 * (abs(v[250:4900]) < 8).all(1).mean():.0f} % of the time')
if __name__ == '__main__':
    import jingle_dance as old
    from tree import Tree
    d = make(); Q = d.servos(); t = Tree('', 100, True); [t.limits(q) for q in Q]; [t.to_steps(q) for q in Q]
    report('version 3', old.path()); report('version 4', Q)
    late = {}
    for land, c, way, need in d.moved:
        if need > 1.25 * way: late.setdefault(c, []).append(land)
    print('ways that start more than a quarter earlier than written, landing at beat:', {c: [float(x) for x in v] for c, v in late.items()})
    v = np.gradient(Q, .02, axis=0); a = np.gradient(v, .02, axis=0)
    for n, x, m in (('speed over 215', v, 215), ('acceleration over 1400', a, 1400)):
        i, j = np.nonzero(abs(x) > m); print(n, sorted({(round(float((k / 50 - START) * 2)), ('arm 1', 'arm 2', 'arm 3', 'motor 4', 'motor 5', 'star')[q]) for k, q in zip(i, j)}))
