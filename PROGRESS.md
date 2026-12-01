# Show Me Once: progress

Pitch page: https://claude.ai/artifact/NtiyR327ZmSdSHPfKkbwjR (local copy: show-me-once.html)

## Step 1: record and replay (done, 2026-11-23)
- `smo.py`: `record <name>` / `play <name> [speed]` / `list`. F9 stops either one.
- Recordings are JSON in `recordings/`: the app name plus timed key, click and scroll events.
- Safety: playback only sends input while the recorded app is the window in front.
- `test_smo.py`: opens its own temp file in Notepad, records typing, wipes it, replays it, and checks the saved file. Passed on the first run.
- Python env: `.venv` in this folder (pynput 1.7.7).

Run it:
    .\.venv\Scripts\python smo.py record notes
    .\.venv\Scripts\python smo.py play notes

## Hotkey mode (done, 2026-11-23)
- Double-click `Show Me Once.bat` (or run `smo.py hotkeys`). F8 starts recording in the front app (high beep). F8 again stops (low beep) and, after 1 second (`REPLAY_DELAY`), the robot repeats it. F10 repeats the newest recording again. F9 stops a playback.
- Recordings are saved as `rec-YYYYMMDD-HHMMSS.json`. Hotkeys are never recorded.
- `test_hotkeys.py` passed. One run was stopped by the safety guard when the Claude window jumped in front after playback.

## Always-on background mode (done, 2026-11-23)
- `smo.py background` runs hotkey mode with no window (pythonw). It writes messages to `smo.log`, and a named mutex keeps it to one copy.
- `install_autostart.ps1` adds `Show Me Once.lnk` to the Windows Startup folder and starts the app. It is installed and running.
- `uninstall_autostart.ps1` stops the app and removes it from start-up.
- `test_background.py` passed against the running copy.

## New line before the robot retypes (done, 2026-11-23)
- In apps listed in `NEW_LINE_APPS` (only Notepad for now), the robot presses Enter before replaying. It's limited to text editors because Enter in a chat or a form could send or submit something.
- Found and fixed: Windows 11 Notepad drops keys sent within a few milliseconds of each other. Playback now waits at least `MIN_GAP` (15 ms) between events, and the tests type at about 40 ms per key, like a person.
- `test_background.py` passed 3 times in a row. Don't run `test_hotkeys.py` while the background copy is running, because both would react to F8.

## On GitHub (done, 2026-12-01)
- Public repo: https://github.com/mooose101123/show-me-once (MIT licence).
- Commits use GitHub's private no-reply email, set in this repo's git config only.
- `.gitignore` keeps `recordings/`, `smo.log` and `.venv/` out of git.
- Still to do for the CV: a demo GIF at the top of the README.

Known limits (step 2 fixes these): clicks are raw screen positions, so they break if a window moves.
Mouse movement between clicks isn't recorded.

## Next: step 2
Find buttons through the Windows accessibility tree (UI Automation) instead of screen positions.
