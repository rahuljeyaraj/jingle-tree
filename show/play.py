"""A window to play the scenes on the real tree again and again. Double-click "Play the tree.bat", or:  python play.py
The Pi does the work (play.sh); this only sends the commands, so the window can be closed at any time."""
import os, subprocess, sys
MADE = os.path.getmtime(__file__)
SCENES = {'1': ('Scene 1, lighting up the tree', 'ceremony'), '2': ('Scene 2: head, sway, hop, hey', 'showoff'), '3': ('Scene 3: Deck the Halls', 'deck'), '4': ('Scene 4: We Wish You a Merry Christmas', 'wish'), 'a': ('everything, all four scenes, 110 seconds', 'show'),
          'h': ('the hips demo (joint 1), 27 s', 'demo_hips'), 'w': ('the waist demo (joint 2), 22 s', 'demo_waist'), 't': ('the head demo (joint 3), 18 s', 'demo_head'),
          'r': ('the slow rise of joint 1, 21 s', 'demo_rise'), 'j': ('all three demos: hips, waist, head, 66 s', 'demo_all')}
MENU = '''
  a       play everything: all the scenes, one after the other, without a break
  1       play Scene 1: lighting up the tree
  2       play Scene 2: head, sway, hop, hey
  3       play Scene 3: Deck the Halls
  4       play Scene 4: We Wish You a Merry Christmas
  h       demo, the hips (joint 1, 3 motors): pump, hop, lean punches, corkscrew, ta-da. 27 s, no music
  w       demo, the waist (joint 2, 2 motors): side to side, nods, circles, figure of eight. 22 s
  t       demo, the head (joint 3, 1 motor): quick looks, all the way round, a shake, a spin. 18 s
  r       joint 1 rises slowly from the bottom to the top and back, twice (to film its twist). 21 s
  j       all three demos one after another: hips, waist, head. 66 s
  n       play only the newest part: the end of Scene 3, and Scene 4
  Enter   play the same again (the first time: everything)
  g       play only the star and the glow of Scene 1
  20      brightness: any number from 5 to 100
  d       lower the tree (do this before you switch the power off)
  q       close this window (the tree stays up)
'''
def pi(cmd): return subprocess.run(['ssh', '-o', 'ConnectTimeout=8', 'jingletree', cmd]).returncode
def play(n):
    print(f'Playing {SCENES[n][0]}...'); return pi(f'bash motion/play.sh {SCENES[n][1]}')
def clear_keys():
    """forget keys pressed while it was playing"""
    try:
        import msvcrt
        while msvcrt.kbhit(): msvcrt.getwch()
    except ImportError: pass

print('JINGLE TREE' + '\n' + MENU); last = 'a'; first = sys.argv[1:2]
while True:
    clear_keys()
    try: k = first.pop() if first else input('Type a (everything), 1, 2, 3, 4, n, or h w t j (demos), then Enter > ').strip().lower() or last
    except (EOFError, KeyboardInterrupt): break
    try:
        if os.path.getmtime(__file__) != MADE: print('(updated)'); subprocess.run([sys.executable, __file__, k]); break      # this file has changed: carry on with the new one
        if k in (*SCENES, 'g', 'n'): last = k
        if k in SCENES: r = play(k)
        elif k == 'n': print('Playing the newest part...'); r = pi('bash motion/play.sh show --part 87 999')
        elif k == 'g': print('Playing the star and the glow...'); r = pi('bash motion/play.sh ceremony --part 9 18')
        elif k == 'd': print('Lowering the tree...'); r = pi('bash motion/play.sh down')
        elif k.isdigit() and 5 <= int(k) <= 100: r = pi(f'cd motion && ~/venv/bin/python bright.py {int(k)}')
        elif k == 'q': break
        else: print(MENU); continue
        if r == 255: print('I cannot reach the tree. Is it switched on, and on the same Wi-Fi?')
    except KeyboardInterrupt: print('\nThe tree finishes the scene by itself.')
