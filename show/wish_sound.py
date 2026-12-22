"""Makes sounds/wish.wav, the music of Scene 4 (wish.py): the first line of "We Wish You a Merry Christmas" (English, traditional), by the orchestra of orchestra.py.
In B flat, three beats to a bar: the last chord of scene 3, F, leads there by itself. It grows with the dance: strings, harp and bells; then horns and trumpets; then everybody.
"""
import wish as P, orchestra as O
from orchestra import add, bow, midi, pluck
from deck_sound import NM, TIMP, drum, short
name = lambda m: NM[m % 12] + str(m // 12 - 1); at = lambda b: P.START + P.Q * b
CHORD = dict(Bb=('A#3', 'D4', 'F4'), Eb=('A#3', 'D#4', 'G4'), C7=('A#3', 'C4', 'E4'), F=('A3', 'C4', 'F4'), D7=('A3', 'C4', 'F#4'), Gm=('A#3', 'D4', 'G4'), Cm=('C4', 'D#4', 'G4'), F7=('A3', 'C4', 'D#4'))
HARMONY = 'Bb Bb Bb Eb Eb Eb C7 C7 C7 F F F D7 D7 D7 Gm Gm Gm Eb Cm F7 Bb'.split()      # a chord for every beat
BASS = 'A#1 - - D#2 - - C2 - E2 F2 - - D2 - F#2 G2 - F2 D#2 C2 F2 A#1'.split()
def second(m, chord): return next(q for q in range(m - 3, m - 12, -1) if q % 12 in {midi(c) % 12 for c in CHORD[chord]})      # the second voice: the nearest note of the chord under the tune
O.start(P.LENGTH); Q = P.Q
TIMPANI = dict(F=TIMP['F'], Bb=(TIMP['C'][0], TIMP['C'][1] - 2))
def hit(w, b, g, stop=.55): drum(TIMPANI[w][0], at(b), g, .1, TIMPANI[w][1], stop=stop)
# ---------- the tune ----------
b = -1
for x in P.TUNE.split():
    n, l = (x.split(':') + ['1'])[:2]; l = float(l); m = midi(n); size = 0 if b < 5 else 1 if b < 11 else 2; last = b == 21; g = (1.14 if b % 3 == 0 else 1.0) * (.92, 1.05, 1.28)[size]; end = at(b + l) - (.09 if l < 1 else .06) + (.5 if last else 0); two = second(m, HARMONY[int(max(b, 0))])
    short('spic', m + 12, at(b), .46 * g, -.4); short('vspic', m, at(b), .34 * g, .2)
    bow('violin', name(m + 12), at(b) - .03, end, .54 * g, .46 * g, -.35, up=.06, down=.14 if not last else .9); bow('viola', n, at(b) - .03, end, .38 * g, .32 * g, .2, up=.06, down=.14 if not last else .9)
    pluck('glock', name(m + 24), at(b), .12, -.2, .6)
    if size < 2: pluck('harp', name(m + 12), at(b), .36, .2, stop=at(b + l) + .3)
    if size: bow('trumpet', n, at(b) - .01, end, (.34, .50)[size - 1] * g, (.28, .42)[size - 1] * g, .1, up=.03, down=.10 if not last else .5); bow('trumpet', name(two), at(b) - .01, end, (.20, .30)[size - 1] * g, .24 * g, .25, up=.03, down=.10 if not last else .5)
    if size == 2: bow('trumpet', name(m + 12), at(b) - .01, end, .16 * g, .13 * g, 0, up=.03, down=.10 if not last else .5) if m + 12 <= 86 else None
    b += l
tune = O.y.copy(), O.wet.copy()
# ---------- under it: ONE two three ----------
for b in range(21):
    c, low = HARMONY[b], BASS[b]; size = 0 if b < 5 else 1 if b < 11 else 2; g = (.8, .86, .88)[size]
    if low != '-':
        bow('cello', low if midi(low) >= 36 else name(midi(low) + 12), at(b) - .02, at(b) + .30, .62 * g, .42 * g, .4, up=.03, down=.12); bow('bass', low if midi(low) <= 42 else name(midi(low) - 12), at(b) - .02, at(b) + .30, .48 * g, .34 * g, .3, up=.03, down=.12)
        if size: short('tuba', low, at(b), .36 * g, .25, stop=.28)
        pluck('harp', name(midi(low) + 12), at(b), .28, -.2, stop=at(b + 1.5))
    if b % 3 or b >= 18:
        for k, m in enumerate(CHORD[c]): short('vspic', m, at(b), .22 * g, .3 - .1 * k); pluck('harp', m, at(b), .24, .1, stop=at(b + .9))
        if size: [short('trombone', midi(m), at(b), (.10, .11)[size - 1], .35, stop=.2) for m in CHORD[c][:2]]
    if size and b % 3 == 0 and b < 18: [bow('horn', m if midi(m) <= 62 else name(midi(m) - 12), at(b) - .03, at(b + 3) - .08, .22 * g, .17 * g, -.25, up=.06, down=.14) for m in CHORD[c][:2]]
    if b >= 18: [bow('horn', m if midi(m) <= 62 else name(midi(m) - 12), at(b) - .03, at(b + 1) - .06, .26, .20, -.25, up=.04, down=.12) for m in CHORD[c][:2]]
    drum(('sleighbell1_hit_1', 'sleighbell2_hit_1', 'sleighbell2_hit_2')[b % 3], at(b), .28 if b % 3 == 0 else .15, .35)
    if b % 3 == 0: drum('triangle1_hit_mp', at(b), .07, -.4, stop=.3)
for b, w, g in ((6, 'F', .35), (9, 'F', .45), (11, 'F', .35), (12, 'Bb', .42), (15, 'Bb', .42), (17, 'F', .28), (18, 'Bb', .32), (19, 'Bb', .32), (20, 'F', .38), (20.5, 'F', .36), (21, 'Bb', .85)): hit(w, b, g, 1.2 if b == 21 else .5)
for b, f, g in ((3, 'mp', .10), (9, 'mp', .14), (12, 'mp', .10), (15, 'ff', .17), (21, 'ff', .25)): drum(f'crash_hit_{f}_loose', at(b), g, -.2, stop=1.6 if b == 21 else .8)
# ---------- YEAR: all together ----------
for ins, ms, g in (('violin', 'D6 F5', .30), ('viola', 'D4 F4', .34), ('horn', 'A#3 D3', .30), ('cello', 'A#2 F3', .45), ('bass', 'A#1', .5)): [bow(ins, m, at(21) - .02, at(23.6), g, .7 * g, 0, up=.03, down=.9) for m in ms.split()]
short('tuba', 'A#1', at(21), .5, .2); [short('trombone', midi(m), at(21), .25, .3) for m in ('A#3', 'D4')]; [pluck('harp', m, at(21) + .03 * k, .35, .1) for k, m in enumerate(('A#2', 'F3', 'A#3', 'D4', 'F4', 'A#4', 'D5', 'F5'))]; drum('sleighbell1_hit_loud_1', at(21), .3, .3)
# ---------- before it: the harp climbs from the last chord of scene 3 to the first word ----------
for k, m in enumerate('F3 A3 C4 D#4 F4 A4 C5 D#5'.split()): pluck('harp', m, at(-1) - .125 * (8 - k), .22 + .025 * k, -.3 + .08 * k, stop=at(-.2))
for m, g in (('A3', .20), ('C4', .20), ('D#4', .18)): bow('viola', m, at(-1) - 1.0, at(-1) - .04, .05, g, .1, up=.4, down=.12)
bow('horn', 'F3', at(-1) - 1.0, at(-1) - .04, .05, .24, -.2, up=.4, down=.12); bow('cello', 'F2', at(-1) - 1.0, at(-1) - .04, .06, .26, .3, up=.4, down=.12)
for y, before in zip((O.y, O.wet), tune): y -= before; y *= .62; y += before      # everything else stays under the tune
O.finish(O.HERE / 'sounds' / f'{P.__name__}.wav', 1.2, 1.2)
