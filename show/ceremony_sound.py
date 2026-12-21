"""Makes sounds/ceremony.wav, the sound of Scene 1, at the times in ceremony.py. Real instruments only: see orchestra.py.
A harp climbs with the light while strings and horn swell; the cymbal opens into the star; two glockenspiel notes, as the star comes on and at its brightest;
then the harp comes down with the star's light. F major, like the song that follows.
"""
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import ceremony as C
import orchestra
from orchestra import HERE, LIB, R, add, bow, pluck
orchestra.start(C.LENGTH)

S = C.STAR; F0 = C.FALL[0]
# ---------- strings and horn: four soft chords, each a little fuller, then home at the star ----------
CH = [(1.2, 3.4, 'cello F2 cello C3 viola A3', .10, .20), (3.4, 5.8, 'cello D2 cello A3 viola D4 viola F4 violin C5', .20, .28),
      (5.8, 7.8, 'bass A#1 cello F3 viola D4 violin F4 violin A4', .26, .36), (7.8, S - .05, 'bass C2 cello G3 viola A#3 violin D4 violin F4 violin C5 horn G3', .34, .62),
      (S - .05, F0 + 1.8, 'bass F1 cello F2 cello C3 cello A3 viola C4 violin F4 violin A4 violin C5 violin F5 horn F3 horn C4', .62, .42), (F0 + 1.8, 15.9, 'bass A#1 cello F2 viola D4 cello A#3 violin F4 violin A#4 horn F3', .40, .34),
      (15.9, 18.5, 'bass F1 cello F2 cello C3 viola A3 viola C4 violin F4 violin A4 horn C4', .34, .26), (18.5, 20.3, 'bass C2 cello G3 viola A#3 violin D4 violin F4', .25, .22),
      (20.3, 21.9, 'bass F1 cello F2 cello C3 viola A3 violin F4 violin C5', .24, .14)]
PAN = dict(violin=-.45, viola=.15, cello=.4, bass=.3, horn=-.2)
for a, b, names, g0, g1 in CH:
    w = names.split()
    for ins, m in zip(w[::2], w[1::2]): k = {'horn': .7, 'violin': .85}.get(ins, 1); bow(ins, m, max(0, a - .25), b, g0 * k, g1 * k, PAN[ins], up=.45 if a == S - .05 else .9)
# ---------- harp: climbs with the light, comes down with the star's light ----------
def harp(names, t0, dt, g0, g1, stop=None):
    w = names.split()
    for i, m in enumerate(w): u = i / max(1, len(w) - 1); pluck('harp', m, t0 + i * dt, g0 + (g1 - g0) * u, .35 * (2 * u - 1), stop=stop)
harp('F2 C3 F3 A3 C4 F4', 1.0, .4, .42, .42, 3.3); harp('D3 A3 D4 F4 A4 C5', 3.4, .4, .45, .48, 5.7); harp('A#2 F3 D4 F4 A4', 5.8, .4, .5, .52, 7.7)
harp('C3 G3 A#3 D4 F4 G4 A#4 D5 F5 G5', 7.8, .19, .5, .62, S)
for m in 'F2 C3 A3 F4 C5'.split(): pluck('harp', m, S, .5, stop=F0 + 1.8)
for i, m in enumerate('C6 A5 F5 C5 A4 F4 D5 A#4 F4 D4 A#3 F3'.split()): t = F0 + C.FALL[1] / 12 * i; pluck('harp', m, t, (.22, .30, .36)[min(i, 2)] - .06 * i / 12, .3 - .05 * i, stop=F0 + 1.8 if i < 6 else 15.9)      # down together with the glow, calmly: at 2.2 s it felt rushed
for t, m, g in ((16.3, 'C6', .19), (17.2, 'F5', .21), (18.0, 'A5', .18), (19.0, 'G5', .19), (19.7, 'D5', .20)): pluck('harp', m, t, g, .5 * np.sin(9 * t))      # single soft notes among the twinkles
harp('F3 C4 A4 F5', 20.3, .42, .32, .26)
# ---------- the star: the cymbal opens into its flare, one glockenspiel note as it comes on, one at its brightest ----------
x, r = sf.read(LIB / 'susp_hit_softmall_roll2_cresc.wav', always_2d=True); x = resample_poly(x, R, r); e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(R // 10) / (R // 10), 'same')); p = int(e.argmax()); x = x / e.max() * .1
add(x[max(0, p - int(2.6 * R)):] * np.minimum(1, np.arange(len(x) - max(0, p - int(2.6 * R))) / (1.5 * R))[:, None], C.FLARE + .1 - min(2.6, p / R), .55, .1, .4)
pluck('glock', 'C6', S + .03, .60, -.1, .6); pluck('glock', 'F6', C.FLARE + .03, .85, .1, .6); pluck('glock', 'F6', 21.9, .10, .1, .6)
# (at .2 the bells were buried, and the harp's first C6 at the glow's start was heard as the second bell: 2026-12-21)
orchestra.finish(HERE / 'sounds' / 'ceremony.wav')
