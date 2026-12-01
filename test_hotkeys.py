"""Live test of hotkey mode: F8, type, F8 (robot repeats), check; wipe, F10, check.
Opens its own temp file in Notepad and deletes the recording it makes.

    python test_hotkeys.py
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from pynput import keyboard

import smo
from test_smo import guarded, shortcut, wait_for_front

TEXT = "one key to rule them"


def main():
    folder = Path(tempfile.mkdtemp(prefix="smo_"))
    target = folder / "smo_hotkey_test.txt"
    target.write_text("", encoding="utf-8")
    subprocess.Popen(["notepad.exe", str(target)])
    if not wait_for_front("smo_hotkey_test"):
        sys.exit(f"ABORT: Notepad didn't come to the front (front is '{smo.front_window_title()}')")
    time.sleep(1)
    kb = keyboard.Controller()
    messages = []
    mode = smo.HotkeyMode(say=lambda m: (messages.append(m), print("  app says:", m)))
    mode.start()
    time.sleep(0.3)

    guarded("smo_hotkey_test")
    shortcut(kb, keyboard.Key.f8)
    kb.type(TEXT)
    time.sleep(0.3)
    shortcut(kb, keyboard.Key.f8)
    time.sleep(0.3)
    name = mode.last_saved
    recording = smo.load(name)
    keys = [e["key"] for e in recording["events"] if e["type"] == "key"]
    has_hotkey = any(k.get("name") in ("f8", "f10") for k in keys)
    print(f"saved '{name}': app='{recording['app']}', {len(keys)} key events, hotkey leaked in: {has_hotkey}")

    def wait_and_read():
        deadline = time.time() + 15
        while mode.playing and time.time() < deadline:
            time.sleep(0.2)
        guarded("smo_hotkey_test")
        shortcut(kb, keyboard.Key.ctrl, "s")
        time.sleep(0.8)
        return target.read_text(encoding="utf-8")

    auto = wait_and_read()
    print(f"after second F8 (robot repeats), file holds: {auto!r}")

    guarded("smo_hotkey_test")
    shortcut(kb, keyboard.Key.ctrl, "a")
    shortcut(kb, keyboard.Key.delete)
    shortcut(kb, keyboard.Key.f10)
    result = wait_and_read()
    print(f"after F10, file holds: {result!r}")

    guarded("smo_hotkey_test")
    shortcut(kb, keyboard.Key.ctrl, "w")
    mode.stop()
    (smo.RECORDINGS / f"{name}.json").unlink()

    if auto == TEXT + "\n" + TEXT and result == "\n" + TEXT and not has_hotkey:
        print("PASS: second F8 made the robot repeat it, F10 replayed it again")
    else:
        sys.exit("FAIL")


if __name__ == "__main__":
    main()
