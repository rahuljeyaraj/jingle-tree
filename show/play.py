"""A window to play the scenes on the real tree again and again. Double-click "Play the tree.bat", or:  python play.py
The Pi does the work (play.sh); this only sends the commands, so the window can be closed at any time."""
import subprocess
SCENES = {'1': ('Scene 1, lighting up the tree', 'ceremony'), '2': ('Scene 2: head, sway, hop', 'showoff'), 'a': ('the whole show', 'show')}
MENU = '''
  1       play Scene 1: lighting up the tree
  2       play Scene 2: head, sway, hop
  a       play the whole show: all scenes, without a break
  Enter   play the same again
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

print('JINGLE TREE' + '\n' + MENU); last = '1'
while True:
    clear_keys()
    try: k = input('Type 1, 2 or a, then Enter > ').strip().lower() or last
    except (EOFError, KeyboardInterrupt): break
    try:
        if k in (*SCENES, 'g'): last = k
        if k in SCENES: r = play(k)
        elif k == 'g': print('Playing the star and the glow...'); r = pi('bash motion/play.sh ceremony --part 9 18')
        elif k == 'd': print('Lowering the tree...'); r = pi('bash motion/play.sh down')
        elif k.isdigit() and 5 <= int(k) <= 100: r = pi(f'cd motion && ~/venv/bin/python bright.py {int(k)}')
        elif k == 'q': break
        else: print(MENU); continue
        if r == 255: print('I cannot reach the tree. Is it switched on, and on the same Wi-Fi?')
    except KeyboardInterrupt: print('\nThe tree finishes the scene by itself.')
