"""Makes sounds/showoff.wav, the music of Scene 2, at the times in showoff.py: the verse of Jingle Bells (J. L. Pierpont, 1857), very slow, in F, played by the orchestra
of orchestra.py. The orchestra grows like the dance: cellos and small bells for the head, violins join with the sway, harp, horn and sleigh bells with the hop.
"""
import numpy as np
import soundfile as sf
import orchestra, showoff as P
from orchestra import HERE, LIB, R, NM, add, bow, pluck, midi
orchestra.start(P.LENGTH)
U, at = P.UNIT, P.at
TUNE = 'C4 A4 G4 F4|C4:3 C4:.5 C4:.5|C4 A4 G4 F4|D4:4|D4 A#4 A4 G4|E4:4|C5 C5 A#4 G4|A4:4|C4 A4 G4 F4|C4:4|C4 A4 G4 F4|D4:3 D4:1|D4 A#4 A4 G4|C5 C5 C5 C5|D5 C5 A#4 G4|F4:4'
CHORDS = dict(F=('F2', 'A3 C4 F4'), Bb=('A#2', 'A#3 D4 F4'), Gm=('G2', 'A#3 D4 G4'), C7=('C3', 'A#3 C4 E4')); BARS = 'F F F Bb Gm C7 C7 F F F F Bb Gm F C7 F'.split()
notes = []                                                # (beat, length, pitch as a midi number)
for i, bar in enumerate(TUNE.split('|')):
    b = 4 * i
    for x in bar.split(): n, l = (x.split(':') + ['1'])[:2]; notes.append((b, float(l), midi(n))); b += float(l)
name = lambda m: NM[m % 12] + str(m // 12 - 1)
def tune(a, z, how):
    for b, l, m in notes:
        if a <= b < z: how(b, l, m)
def harp(up, g): return lambda b, l, m: pluck('harp', name(m + up), at(b), g, .15, stop=at(b + l) + .6)
def bells(up, g): return lambda b, l, m: pluck('glock', name(m + up), at(b), g, -.2, .6)
def sing(ins, up, g, pan): return lambda b, l, m: bow(ins, name(m + up), at(b) - .10, at(b + l) - .05, g, g * (.9 if l > 1 else 1), pan, up=.22, down=.35)
tune(0, 32, sing('cello', 0, .70, .35)); tune(0, 64, bells(24, .08))
tune(16, 64, sing('violin', 12, .60, -.4)); tune(32, 64, sing('viola', 0, .40, .35))
tune(32, 64, harp(12, .42))
# ---------- under the tune: the harp rocks through each chord, strings hold it ----------
for i, c in enumerate(BARS):
    low, high = CHORDS[c]; w = high.split(); b = 4 * i; full = i >= 8; end = at(b + 4)
    for k, (m, g) in enumerate(((low, .40), (w[0], .20), (w[1], .20), (w[2], .20))): pluck('harp', m, at(b + k), g * (1.15 if full else .9), -.3 + .15 * k, stop=end + .1)
    g = (.10, .16, .21, .25)[i // 4]
    for ins, m, pan in (('cello', low, .4), ('viola', w[0], .15), ('viola', w[1], .1), ('viola', w[2], .05)): bow(ins, m, at(b) - .25, end, g, g, pan, up=.7, down=.8)
    if full: bow('horn', w[0], at(b) - .15, end, .20, .20, -.2, up=.5, down=.7); bow('bass', {'F': 'F1', 'Bb': 'A#1', 'Gm': 'G1', 'C7': 'C2'}[c], at(b) - .2, end, .24, .24, .3, up=.5, down=.7)
# ---------- the beginning and the end ----------
for i, m in enumerate('F2 C3 F3 A3 C4 F4 A4 C5'.split()): pluck('harp', m, .7 + .5 * i, .30 + .02 * i, -.3 + .08 * i, stop=at(0))
for ins, m in (('cello', 'F2'), ('cello', 'C3'), ('viola', 'A3')): bow(ins, m, .6, at(0) - .2, .05, .16, .2, up=1.5, down=.6)
hey, top = at(P.HEY), P.LENGTH - .5                       # the HEY, by the same instruments that sing the song: they swell on the last chord ...
for ins, m, g in (('violin', 'F4', .5), ('violin', 'C5', .4), ('viola', 'A3', .4), ('viola', 'C4', .4), ('cello', 'F2', .4), ('horn', 'A3', .3)): bow(ins, m, at(62), hey - .08, .05, .7 * g, 0, up=.6, down=.10)
for ins, m, g, pan in (('violin', 'F5', .85, -.4), ('violin', 'A5', .80, -.35), ('violin', 'C6', .70, -.3), ('viola', 'C5', .60, .1), ('viola', 'F4', .55, .2), ('cello', 'F3', .50, .4), ('cello', 'F2', .50, .4), ('horn', 'A3', .45, -.2), ('bass', 'F1', .50, .3)): bow(ins, m, hey - .05, hey + .45, .72 * g, .40 * g, pan, up=.05, down=.35)      # ... and shout it together, short
for i, m in enumerate('F2 C3 F3 A3 C4 F4 A4 C5 F5 A5 C6'.split()): pluck('harp', m, hey + .006 * i, .36, -.3 + .06 * i, stop=hey + 1.0)
for m in ('F6', 'A6'): pluck('glock', m, hey, .24, .1, .6)
# ---------- sleigh bells: softly on every landing of a hop, none before the first hop ----------
SL = {}
def sleigh(k, t, g):
    if k not in SL: x, r = sf.read(LIB / f'sleighbell1_{k}.wav', always_2d=True); x = orchestra.resample_poly(x, R, r); a = abs(x).max(1); x = x[max(0, int(np.argmax(a > .15 * a.max())) - 200):]; SL[k] = x / np.sqrt((x[:int(.3 * R)] ** 2).mean()) * .1
    add(SL[k], t, g, .25, .4)
hits = ['hit_1', 'hit_2', 'hit_3']
for i, b in enumerate(range(P.HOP, 62, 2)): sleigh(hits[i % 3], at(b), .24)
sleigh('hit_1', hey, .45)
orchestra.finish(HERE / 'sounds' / 'showoff.wav', .5, 1.14)
