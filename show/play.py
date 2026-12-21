"""A window to play a scene on the real tree again and again. Double-click "Play Scene 1.bat", or:  python play.py [ceremony]
The Pi does the work (play.sh); this only sends the commands, so the window can be closed at any time."""
import subprocess, sys
SCENE = sys.argv[1] if len(sys.argv) > 1 else 'ceremony'
MENU = '''
  Enter   play Scene 1
  g       play only the star and the glow
  20      brightness: any number from 0 to 100
  d       lower the tree (do this before you switch the power off)
  q       close this window (the tree stays up)
'''
def pi(cmd): return subprocess.run(['ssh', '-o', 'ConnectTimeout=8', 'jingletree', cmd]).returncode
def clear_keys():
    """forget keys pressed while it was playing"""
    try:
        import msvcrt
        while msvcrt.kbhit(): msvcrt.getwch()
    except ImportError: pass

print('JINGLE TREE' + '\n' + MENU)
while True:
    clear_keys()
    try: k = input('Press Enter to play > ').strip().lower()
    except (EOFError, KeyboardInterrupt): break
    try:
        if k == '': print('Playing...'); r = pi(f'bash motion/play.sh {SCENE}')
        elif k == 'g': print('Playing the star and the glow...'); r = pi(f'bash motion/play.sh {SCENE} --part 9 18')
        elif k == 'd': print('Lowering the tree...'); r = pi('bash motion/play.sh down')
        elif k.isdigit() and int(k) <= 100: r = pi(f'cd motion && ~/venv/bin/python bright.py {int(k)}')
        elif k == 'q': break
        else: print(MENU); continue
        if r == 255: print('I cannot reach the tree. Is it switched on, and on the same Wi-Fi?')
    except KeyboardInterrupt: print('\nThe tree finishes the scene by itself.')
