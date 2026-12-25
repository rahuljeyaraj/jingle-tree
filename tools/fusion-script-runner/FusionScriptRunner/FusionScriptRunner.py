# Fusion Script Runner: a small Fusion add-in that runs Python scripts dropped into a folder, inside Fusion, one at a time.
# Each .py put in <folder>/inbox runs on Fusion's main thread; what it prints, or its error, goes to <folder>/outbox/<name>.log,
# and the file moves to <folder>/done. It reads no other folder by itself.
# The folder: "folder" in settings.json next to this file, else ~/FusionScriptRunner.
# A script in the inbox gets adsk, app, ui and run_file(path): run_file runs a script where it lies (its own __file__, its folder on sys.path),
# so a project's scripts can find their data next to them. send.py (next to this add-in's folder) writes such a one-line script and prints the log.
# Anything written to the inbox runs with your rights in Fusion: stop the add-in when you are not using it
# (Utilities > Add-Ins > Scripts and Add-Ins > FusionScriptRunner > Stop).
import adsk.core, adsk.fusion, traceback, threading, os, sys, io, json, time, shutil, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
def folder():
    try:
        with open(os.path.join(HERE, 'settings.json'), encoding='utf8') as f: d = json.load(f).get('folder')
        if d: return os.path.expanduser(d)
    except FileNotFoundError: pass
    return os.path.join(os.path.expanduser('~'), 'FusionScriptRunner')
ROOT = folder()
INBOX, OUTBOX, DONE = (os.path.join(ROOT, d) for d in ('inbox', 'outbox', 'done'))
EVENT = 'FusionScriptRunnerRun'
app = ui = None; handlers = []; quit_ = threading.Event(); busy = threading.Event()

def run_file(path, name='__main__'):
    """runs a script where it lies: its own __file__ and its folder first on sys.path; modules loaded from that folder are loaded again"""
    path = os.path.abspath(path); d = os.path.dirname(path)
    for k, m in list(sys.modules.items()):
        f = getattr(m, '__file__', None) or ''
        if f and os.path.dirname(os.path.abspath(f)) == d: del sys.modules[k]
    if d in sys.path: sys.path.remove(d)
    sys.path.insert(0, d)
    with open(path, encoding='utf8') as f: src = f.read()
    g = {'__name__': name, '__file__': path, 'adsk': adsk, 'app': app, 'ui': ui}
    exec(compile(src, path, 'exec'), g)
    return g

class Handler(adsk.core.CustomEventHandler):
    def notify(self, args):
        path = args.additionalInfo; name = os.path.splitext(os.path.basename(path))[0]; buf = io.StringIO(); t = time.time()
        try:
            with open(path, encoding='utf8') as f: src = f.read()
            g = {'__name__': '__runner__', '__file__': path, 'adsk': adsk, 'app': app, 'ui': ui, 'run_file': run_file}
            with contextlib.redirect_stdout(buf):
                exec(compile(src, path, 'exec'), g)
            buf.write('\nOK in %.1f s\n' % (time.time() - t))
        except Exception:
            buf.write('\nERROR\n' + traceback.format_exc())
        finally:
            try: shutil.move(path, os.path.join(DONE, os.path.basename(path)))
            except Exception: pass
            log = os.path.join(OUTBOX, name + '.log')
            with open(log + '.tmp', 'w', encoding='utf8') as f: f.write(buf.getvalue())
            os.replace(log + '.tmp', log)     # whole, so a reader never sees half a log
            busy.clear()

def watch():
    while not quit_.wait(0.5):
        if busy.is_set(): continue
        try: files = sorted(f for f in os.listdir(INBOX) if f.endswith('.py'))
        except Exception: continue
        if files:
            busy.set(); app.fireCustomEvent(EVENT, os.path.join(INBOX, files[0]))

def run(context):
    global app, ui
    app = adsk.core.Application.get(); ui = app.userInterface
    for d in (INBOX, OUTBOX, DONE): os.makedirs(d, exist_ok=True)
    try: app.unregisterCustomEvent(EVENT)
    except Exception: pass
    quit_.clear(); busy.clear()
    ev = app.registerCustomEvent(EVENT); h = Handler(); ev.add(h); handlers.append(h)
    with open(os.path.join(OUTBOX, '_runner.log'), 'w', encoding='utf8') as f: f.write('started %s, watching %s\n' % (time.ctime(), INBOX))
    threading.Thread(target=watch, daemon=True).start()

def stop(context):
    quit_.set()
    try: app.unregisterCustomEvent(EVENT)
    except Exception: pass
    handlers.clear()
