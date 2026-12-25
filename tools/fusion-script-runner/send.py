# Runs a script in Fusion through the Fusion Script Runner add-in and prints what it printed.
#   python send.py models/fusion/parts/p01_arm.py
#   python send.py some_script.py --folder D:/runner --timeout 1200
# Writes a one-line script, run_file(<the script's full path>), into the runner's inbox, waits for its log in the outbox, prints it.
# Exit code 1 if the script raised an error or no log came in time (is the add-in running?).
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
def default_folder():
    s = os.path.join(HERE, 'FusionScriptRunner', 'settings.json')
    if os.path.exists(s):
        with open(s, encoding='utf8') as f: d = json.load(f).get('folder')
        if d: return os.path.expanduser(d)
    return os.path.join(os.path.expanduser('~'), 'FusionScriptRunner')

a = argparse.ArgumentParser(description=__doc__)
a.add_argument('script'); a.add_argument('--folder', default=default_folder()); a.add_argument('--timeout', type=float, default=600)
a = a.parse_args()
script = os.path.abspath(a.script)
if not os.path.isfile(script): sys.exit(f'no such file: {script}')
inbox, outbox = os.path.join(a.folder, 'inbox'), os.path.join(a.folder, 'outbox')
if not os.path.isdir(inbox): sys.exit(f'no inbox at {inbox}: start the add-in in Fusion first (it makes the folders)')

name = time.strftime('%Y%m%d-%H%M%S_') + os.path.splitext(os.path.basename(script))[0]
log = os.path.join(outbox, name + '.log')
tmp = os.path.join(inbox, name + '.tmp')
with open(tmp, 'w', encoding='utf8') as f: f.write(f'run_file({script!r})\n')
os.replace(tmp, os.path.join(inbox, name + '.py'))     # the runner only picks up .py files, so it never sees a half-written one
print('sent', os.path.basename(script), '- waiting for Fusion ...', flush=True)
t0 = time.time()
while not os.path.exists(log):
    if time.time() - t0 > a.timeout: sys.exit(f'no log after {a.timeout:.0f} s: is Fusion Script Runner running? (its inbox: {inbox})')
    time.sleep(0.5)
with open(log, encoding='utf8') as f: out = f.read()
print(out)
sys.exit(1 if '\nERROR\n' in out else 0)
