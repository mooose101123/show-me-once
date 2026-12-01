"""Live test: opens its own file in Notepad, records typing, wipes it, replays it,
saves, and checks the file on disk. Only touches the Notepad tab it opened.

    python test_smo.py
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pynput import keyboard

import smo

TEXT = "hello from the robot"


def wait_for_front(fragment, seconds=10):
    end = time.time() + seconds
    while time.time() < end:
        if fragment in smo.front_window_title():
            return True
        time.sleep(0.2)
    return False


def guarded(fragment):
    title = smo.front_window_title()
    if fragment not in title:
        sys.exit(f"ABORT: expected '{fragment}' in front, found '{title}'")


def type_like_a_person(kb, text, gap=0.04):
    for ch in text:
        kb.type(ch)
        time.sleep(gap)


def shortcut(kb, *keys):
    for k in keys:
        kb.press(k)
    for k in reversed(keys):
        kb.release(k)
    time.sleep(0.3)


def main():
    folder = Path(tempfile.mkdtemp(prefix="smo_"))
    target = folder / "smo_test.txt"
    target.write_text("", encoding="utf-8")
    subprocess.Popen(["notepad.exe", str(target)])
    if not wait_for_front("smo_test"):
        sys.exit(f"ABORT: Notepad didn't come to the front (front is '{smo.front_window_title()}')")
    time.sleep(1)
    kb = keyboard.Controller()

    # 1. Record: type the text while the recorder listens.
    guarded("smo_test")
    rec = smo.Recorder()
    rec.begin()
    kb.type(TEXT)
    time.sleep(0.5)
    rec.stop()
    recording = rec.to_dict()
    smo.save("test_hello", recording)
    downs = [e for e in recording["events"] if e.get("down")]
    print(f"recorded app='{recording['app']}', {len(recording['events'])} events, {len(downs)} key presses")

    # 2. Wipe the text and save the empty file.
    guarded("smo_test")
    shortcut(kb, keyboard.Key.ctrl, "a")
    shortcut(kb, keyboard.Key.delete)
    shortcut(kb, keyboard.Key.ctrl, "s")
    time.sleep(0.5)
    print(f"after wipe, file holds: {target.read_text(encoding='utf-8')!r}")

    # 3. Play the recording back, then save.
    guarded("smo_test")
    smo.play(recording)
    time.sleep(0.3)
    guarded("smo_test")
    shortcut(kb, keyboard.Key.ctrl, "s")
    time.sleep(0.8)
    result = target.read_text(encoding="utf-8")
    print(f"after replay, file holds: {result!r}")

    # 4. Close the tab we opened.
    guarded("smo_test")
    shortcut(kb, keyboard.Key.ctrl, "w")

    if result == TEXT:
        print("PASS: replay typed exactly what was recorded")
    else:
        sys.exit("FAIL: replayed text doesn't match")


if __name__ == "__main__":
    main()
