"""Live test of the already-running background copy: opens its own Notepad file,
presses F8, types, presses F8, and checks the robot typed it a second time.

    python test_background.py
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pynput import keyboard

import smo
from test_smo import guarded, shortcut, type_like_a_person, wait_for_front

TEXT = "no folder needed"


def main():
    before = set(smo.RECORDINGS.glob("rec-*.json"))
    target = Path(tempfile.mkdtemp(prefix="smo_")) / "smo_bg_test.txt"
    target.write_text("", encoding="utf-8")
    subprocess.Popen(["notepad.exe", str(target)])
    if not wait_for_front("smo_bg_test"):
        sys.exit(f"ABORT: Notepad didn't come to the front (front is '{smo.front_window_title()}')")
    time.sleep(1)
    kb = keyboard.Controller()

    guarded("smo_bg_test")
    shortcut(kb, keyboard.Key.f8)
    type_like_a_person(kb, TEXT)
    time.sleep(0.3)
    shortcut(kb, keyboard.Key.f8)
    time.sleep(smo.REPLAY_DELAY + 4)

    guarded("smo_bg_test")
    shortcut(kb, keyboard.Key.ctrl, "s")
    time.sleep(0.8)
    result = target.read_text(encoding="utf-8")
    print(f"file holds: {result!r}")
    guarded("smo_bg_test")
    shortcut(kb, keyboard.Key.ctrl, "w")

    for path in set(smo.RECORDINGS.glob("rec-*.json")) - before:
        path.unlink()

    if result == TEXT + "\n" + TEXT:
        print("PASS: background copy recorded on F8 and repeated it on a new line")
    else:
        sys.exit("FAIL")


if __name__ == "__main__":
    main()
