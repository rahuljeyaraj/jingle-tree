# Fusion Script Runner

A small Autodesk Fusion add-in that runs Python scripts you drop into a folder, inside Fusion, one at a time.
It is how the [Jingle Tree Fusion model](../../models/fusion/README.md) was built: an editor, a terminal or an AI assistant writes a script, and Fusion runs it without anyone clicking through the Scripts dialog.

It is not Autodesk's own Fusion connector for Claude, and not the ClaudeBridge project on GitHub. It is about 80 lines of plain Python with no dependencies.

## How it works

The add-in watches a folder (default `~/FusionScriptRunner`, so `C:\Users\<you>\FusionScriptRunner` on Windows):

| Folder | What happens there |
|---|---|
| `inbox/` | Put a `.py` file here. The add-in runs it on Fusion's main thread, oldest name first, one at a time. |
| `outbox/` | `<name>.log`: everything the script printed, then `OK in 2.3 s` or `ERROR` and the traceback. |
| `done/` | The script moves here after it runs. |

A script in the inbox can use `adsk`, `app` and `ui` without importing them, and `run_file(path)`.
`run_file` runs a script where it lies: with its own `__file__` and its folder first on `sys.path`, so it finds the files next to it.
Modules from that folder are loaded fresh each time, so edits show up without restarting Fusion.

## Install

1. Copy the `FusionScriptRunner` folder (the one holding `FusionScriptRunner.py` and `FusionScriptRunner.manifest`) into Fusion's add-ins folder:
   - Windows: `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\`
   - macOS: `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`
2. In Fusion: **Utilities > Add-Ins > Scripts and Add-Ins** (Shift+S), tab **Add-Ins**, pick **FusionScriptRunner**, click **Run**.
   It makes the three folders and writes `outbox/_runner.log`.
3. To stop it: same dialog, **Stop**. It does not start with Fusion unless you tick **Run on Startup**.

To use another folder, put a `settings.json` next to `FusionScriptRunner.py`:

```json
{"folder": "D:/fusion-runner"}
```

## Run a script

From a terminal, with any Python 3:

```
python tools/fusion-script-runner/send.py models/fusion/parts/p01_arm.py
```

`send.py` drops a one-line script, `run_file(r'<full path>')`, into the inbox, waits for its log and prints it.
It exits with code 1 if the script failed or no log came back (`--timeout`, default 600 s).

Or by hand: save any `.py` into `inbox/` and read `outbox/<name>.log`.

## Safety

The add-in runs every `.py` that lands in its inbox, with your rights, inside Fusion, and a script can change or save your open design.

- Keep the folder somewhere only you write to (the default is your home folder).
- Stop the add-in when you are not using it.
- Read a script before you send it.

## Licence

MIT, like the rest of this repository.
