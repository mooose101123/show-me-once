# Show Me Once

**Show it a boring task once. It does it for you from then on.**

Show Me Once is a Windows automation tool. Press **F8** and do a task: type a note, fill in a form, copy something from one app to another. Press **F8** again, and a robot repeats exactly what you did in the same app.

> Status: early prototype (step 1 of 5). It records keystrokes, clicks and scrolls, and replays them with your original timing.

## Why it exists

Millions of people repeat the same computer task every day. Big companies buy RPA (robotic process automation) tools for this, but those need setup and consultants. Show Me Once aims to be the version anyone can use: no flowcharts and no scripting, just show it once.

The long-term design uses AI **once**, to understand a recording, and turns it into a plain script that runs locally with no AI calls. The AI only comes back if something breaks, for example when an app moves a button. That keeps runs fast, free and predictable.

## Safety first

A tool that watches your keyboard has to earn trust, so these rules are built in:

- **Only types into the app you recorded in.** Before every replayed key or click, it checks which window is in front. If you switch to another app, playback stops immediately.
- **F9 stops a playback at any time.**
- **Recordings stay on your computer.** They're plain JSON files in `recordings/`, which git ignores, and nothing is sent anywhere.
- **Only one copy runs at a time**, so you never get double input.
- **Enter is only added in text editors.** The robot starts each replay on a new line in Notepad, but never presses an extra Enter in other apps, where it could send a message or submit a form.

Planned: skip password boxes completely while recording. The Windows accessibility tree says which fields are password fields.

## Quick start

Requires Windows and Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pynput==1.7.7
.\.venv\Scripts\python smo.py hotkeys
```

Then:

1. Click into Notepad and press **F8**. A high beep means it's recording.
2. Type something.
3. Press **F8** again. After a low beep, the robot types it all again on a new line.
4. Press **F10** to repeat the latest recording once more.

On many laptops you hold **Fn** with the F-keys.

### Run it all the time

```powershell
powershell -ExecutionPolicy Bypass -File .\install_autostart.ps1     # start hidden at every login
powershell -ExecutionPolicy Bypass -File .\uninstall_autostart.ps1   # stop it and undo
```

### Other commands

```powershell
.\.venv\Scripts\python smo.py record notes     # record with a countdown, F9 to stop
.\.venv\Scripts\python smo.py play notes 2     # replay at 2x speed
.\.venv\Scripts\python smo.py list
```

## How it works

| Part | What it does |
|---|---|
| `Recorder` | Listens to global keyboard and mouse events (via `pynput`) and stores each one with its time offset and the app that was in front. |
| `play()` | Replays the events with their original timing. Before every event it checks the front window and stops if it changed. |
| `HotkeyMode` | Runs the F8 / F10 / F9 controls. Playback runs on its own thread so the hotkeys stay responsive. |
| `background` | Runs hotkey mode with no window, logs to `smo.log`, and uses a Windows named mutex to stay a single copy. |

### A bug worth knowing about

The new Windows 11 Notepad **drops keystrokes** that arrive within a few milliseconds of each other. A recording made by fast automated input replayed with missing letters. The fix is a minimum gap (`MIN_GAP`, 15 ms) between replayed events, which a person never notices.

## Tests

The tests are **live**. Each one opens its own temporary file in Notepad, drives it with real keystrokes, saves it, and checks the file on disk. They only touch the Notepad tab they opened, and they stop if any other window comes to the front.

```powershell
.\.venv\Scripts\python test_smo.py          # record, wipe, replay, compare
.\.venv\Scripts\python test_hotkeys.py      # F8 / F8 / F10 flow (stop the background copy first)
.\.venv\Scripts\python test_background.py   # against the running background copy
```

## Roadmap

1. ~~Record and replay keystrokes and clicks~~ (done)
2. Find buttons by **name** through the Windows accessibility tree (UI Automation) instead of screen positions, so moving a window doesn't break anything
3. A small window that lists your robots and shows each step in plain words
4. "For each row": run a recording once per row of an Excel or CSV file
5. AI layer: name each step, spot what changes between runs, and repair a robot when an app changes

## Licence

MIT. See [LICENSE](LICENSE).
