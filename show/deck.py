"""Scene 3: Christmas is here, let's celebrate! One verse of "Deck the Halls", 32 s, straight after the HEY of scene 2 (showoff.py), which leaves the tree tall.

  python deck.py                                checks it on paper
  python deck_sound.py                          makes sounds/deck.wav from the same times
  python jingle_dance.py --scene deck --music   plays it on the tree (on the Pi)

Every move lands on a sung word, all parts of the tree together, and stays there a moment; nothing goes against the beat. The same plan four times, so that people soon know what comes:
  the words     1 to one side, to the other    2 towards the people, back    3 turns to one side, to the other, higher every time    4 the twist: body one way, head and star the other, every beat
  fa la la la la    up in steps, one a beat; stay      la la la LA    one side, other side, and up tall (line 3: three jumps, each bigger; line 4: one more, the highest, on the last chord)
The light pulses with every note of the tune.
The light follows the dance: on every strip one bright spot stands as high as the tree does, and higher on the side it leans to; green low, orange in the middle, red at the top.
"""
import numpy as np
import showoff
from ceremony import ANG, K, Y, body, rgb, soft
from choreo import R1, R2, Dance
FROM = showoff.at(showoff.HEY) + 1.0                       # this scene begins here in scene 2: the HEY has rung for a second
Q = .42; LINE = 16 * Q; START = 1.75; LENGTH = START + 4 * LINE + 3; FULL = [(True, True), (False, False), (False, True), (True, True)]         # s: a beat, the line, the first note
sin, cos, PI = np.sin, np.cos, np.pi
TITLE = 'Scene 3: Deck the Halls'; at = lambda line, b: round(START + (line - 1) * LINE + b * Q, 2); PLACES = [(0, 'Deck the halls'), (at(2, -.5), "'Tis the season"), (at(3, -.5), 'Don we now'), (at(4, -.5), 'Troll the ancient')]; CREDIT = showoff.CREDIT.split('Melody')[0] + 'Melody: Deck the Halls, traditional. Played by the VSCO 2 Community Edition orchestra, CC0.'
TEXT = [('Deck the halls with boughs of holly', 'fa la la la la, la la la la'), ("'Tis the season to be jolly", 'fa la la la la, la la la la'), ('Don we now our gay apparel', 'fa la la, la la la, la la la'), ('Troll the ancient Yuletide carol', 'fa la la la la, la la la la')]
WORDS = [(at(n + 1, 8 * k), at(n + 1, 8 * k + 8) + (3 if (n, k) == (3, 1) else 0), w) for n, x in enumerate(TEXT) for k, w in enumerate(x)]
D = None
TWIST_WAY = [2.0] + [1.0] * 7                                    # beats: each way of the twist. Longer where it comes down a lot, so joint 1 brakes softly
def make():
    global D
    d = Dance(60 / Q, START); d.standing = True; p = d.part(0); p.to(-99, 1, h=showoff.TALL, f1=-.2, f2=-.45)
    p.to(-1.6, 1.9, h=-20, f1=.15, f2=.3)                                                           # gets ready
    def pose(b, way=1.2, **x): p.to(b, way, snap=1.12, overlap=0, **dict(dict(s1=0, f1=0, s2=0, f2=0, t=0), **x))
    side = lambda k, z=1.0: dict(s1=.72 * k * z, s2=.8 * k * z, t=22 * k * z)
    bounce = lambda a, z: p.wave(a, z, lambda b: dict(h=8 * cos(PI * b)), edge=1.1)                 # highest on the word, low between two words
    def falala(k, top=20):                                                                          # 8 low, 9 and 10 up a step each, stay, 12 and 13 to the sides, 14 tall
        pose(8, 1.3, h=-12); pose(9, 1.0, h=2, **side(k, .6)); pose(10, 1.05, h=top, **side(-k, .6)); pose(12, 1.3, h=2, **side(k, .7)); pose(13, 1.0, h=-8, **side(-k, .45)); pose(14, 1.12, h=18, f2=-.2)
    p.to(0, 1.6, h=8); bounce(-.9, 7.6)                                                             # 1 DECK the HALLS with BOUGHS of HOLly
    for b, k in ((0, 1), (2, -1), (4, 1), (6, -1)): pose(b, 1.3, **side(k))
    falala(1)
    p = d.part(16); p.to(0, 1.6, h=6); bounce(-.9, 7.6)                                             # 2 TIS the SEAson TO be JOLly
    for b, k in ((0, 1), (2, -1), (4, 1), (6, -1)): pose(b, 1.3, f1=.75 * k, f2=.85 * k, t=18 * (1 if b < 4 else -1))
    falala(-1)
    p = d.part(32); bounce(-.9, 7.6)                                                                # 3 DON we NOW our GAY apPArel
    for n, (b, k) in enumerate(((0, 1), (2, -1), (4, 1), (6, -1))): pose(b, 1.4, h=-2 + 3 * n, t=36 * k, s1=.35 * k, s2=.75 * k)
    for b, x in ((8, dict(h=-9)), (9, dict(h=6, **side(1, .5))), (10, dict(h=-8)), (11, dict(h=12, **side(-1, .5))), (12.6, dict(h=-10, f2=.2)), (14, dict(h=26, f2=-.3))): pose(b, 1.0 if b < 12 else 1.4, **x)
    p = d.part(48)                                                                                  # 4 TROLL the AN-cient YULE-tide CA-rol: the twist (2026-12-22, chosen from art/scene3_options.html)
    for b in range(8): j = 1 if b % 2 else -1; pose(b, TWIST_WAY[b], h=-10 + 3 * b, s1=.55 * j, s2=-.75 * j, t=-20 * j)     # on every beat the body one way, head and star the other, low and rising
    falala(1); pose(15, 1.0, h=2, f2=.2); pose(16, 1.05, h=22, f2=-.3)                              # and the last chord
    for n in range(3): pose(18 + 2 * n, 1.3, h=26 - 2 * n, **side((-1) ** n, .5 - .15 * n))         # it goes on in small, until the sound is gone
    d.build(LENGTH); D = d; return d
LOW, MIDDLE, TOP = rgb(2, 200, 12), rgb(255, 72, 0), rgb(255, 0, 5)
N = np.where(K < 2, 9, np.where(K == 2, 8, 1)); J = np.where(body, Y * (N - 1), 0)                 # how many lamps a strip has, and which one this is, from the bottom
PLACE = np.where(body, Y, 1.0); COLOUR = np.where(PLACE[:, None] < .4, LOW, np.where(PLACE[:, None] < .75, MIDDLE, TOP))
def notes():                                              # when every note of the tune begins, s
    L = [1.5, .5, 1, 1, 1, 1, 1, 1]; F = [.5] * 4 + [1.5, .5, 1, 1, 2]; G = [1.5, .5, 1, 1, 1.5, .5, 1, 1]; H = [.5, .5, 1, .5, .5, 1, 1, 1, 2]
    return np.r_[START + Q * np.r_[0, np.cumsum(L + F + L + F + G + H + L + F)], 1e9]
NOTES = notes()
def lights(T):
    if D is None: make()
    x = np.clip(T * 50, 0, len(D.Y) - 1.001); i = int(x); h, s1, f1, s2, f2, t = D.Y[i] + (D.Y[i + 1] - D.Y[i]) * (x - i)
    up = K >= 1; a = ANG + np.radians(t) * (K >= 2)                                                 # the two upper layers lean with the head, the top one turns with it
    side = (R1 * s1 + up * R2 * s2) * cos(a) - (R1 * f1 + up * R2 * f2) * sin(a)                    # deg this strip leans outwards
    level = N * np.clip(.5 + .42 * h / 39 + .045 * side, .1, 1)
    now = T - NOTES[max(0, np.searchsorted(NOTES, T + .02) - 1)]; pulse = .38 + .62 * float(np.exp(-max(0, now) / .20)) if now > -.03 else .6      # the light pulses with the tune
    k = .22 * np.clip(level - J, 0, 1) + np.clip(1.25 - abs(level - .5 - J), 0, 1); c = COLOUR * (np.clip(k, 0, 1) * pulse)[:, None]
    c[192:] = rgb(255, 205, 165) * (.25 + .75 * np.clip((h + 10) / 36, 0, 1) * pulse)                          # the star: brighter the higher it stands
    go = float(soft((T - .1) / .7)); c = c * go + (showoff.lights(FROM + T) * (1 - go) ** 4 if go < 1 else 0); z = c.sum(); return np.clip(c * min(1, 196 * 255 / max(z, 1)), 0, 255)
if __name__ == '__main__':
    from tree import Tree
    d = make(); Q6 = d.servos(); t = Tree('', 100, True); [t.limits(q) for q in Q6]; [t.to_steps(q) for q in Q6]; v = np.gradient(Q6, .02, axis=0); a = np.gradient(v, .02, axis=0); m = lambda x: abs(x).max(0).round()
    ma, mv = a[:, :3].mean(1), v[:, :3].mean(1); print('arms', Q6[:, :3].min().round(), Q6[:, :3].max().round(), '| speed', m(v), '| acceleration', m(a), 'hardest at beat', round((abs(a[:, :3]).max(1).argmax() / 50 - START) / Q, 1), '| braking down', ma[mv < -10].max().round(), '| late ways', [(float(x[0]), x[1], round(float(x[3] / x[2]), 1)) for x in d.moved[1:]])
    print('level of light', round(min(lights(x).sum() for x in np.arange(0, LENGTH, .04))), 'to', round(max(lights(x).sum() for x in np.arange(0, LENGTH, .04))), 'of', 196 * 255)
