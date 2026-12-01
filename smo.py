"""Show Me Once, step 1: record clicks and typing in one app, then play them back.

    python smo.py record notes     # do the task, press F9 to stop
    python smo.py play notes       # click into the same app, it replays
    python smo.py list
    python smo.py hotkeys          # F8 = record, F8 again = stop + robot repeats it

Safety: playback only sends input while the app you recorded in is the window in
front. Switch away, or press F9, and it stops.
"""
import ctypes
import json
import sys
import threading
import time
from pathlib import Path

from pynput import keyboard, mouse

RECORDINGS = Path(__file__).parent / "recordings"
STOP_KEY = keyboard.Key.f9
COUNTDOWN = 3
REPLAY_DELAY = 1.0  # seconds between stopping a recording and the robot repeating it
# Apps where the robot presses Enter before retyping, so it starts on a new line.
# Kept to text editors: in a chat or a form, Enter could send or submit something.
NEW_LINE_APPS = {"Notepad"}
# Smallest pause between replayed events. Windows 11 Notepad drops keys that
# arrive within a few milliseconds of each other.
MIN_GAP = 0.015


def front_window_title():
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    return buf.value


def app_name(title):
    """'Untitled - Notepad' -> 'Notepad'. Windows puts the app name last."""
    return title.rsplit(" - ", 1)[-1].strip()


def key_to_dict(key):
    if isinstance(key, keyboard.Key):
        return {"name": key.name}
    if key.char is not None:
        return {"char": key.char}
    return {"vk": key.vk}


def dict_to_key(d):
    if "name" in d:
        return keyboard.Key[d["name"]]
    if "char" in d:
        return keyboard.KeyCode.from_char(d["char"])
    return keyboard.KeyCode.from_vk(d["vk"])


class Recorder:
    """Collects input events with their time since recording started.
    Pressing stop_key ends it; keys in `ignore` are never recorded."""

    def __init__(self, stop_key=STOP_KEY, ignore=()):
        self.events = []
        self.start = None
        self.app = None
        self.stopped = False
        self.stop_key = stop_key
        self.ignore = set(ignore) | {stop_key}
        self._kb = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._mouse = mouse.Listener(on_click=self._click, on_scroll=self._scroll)

    def _add(self, event):
        event["t"] = round(time.perf_counter() - self.start, 3)
        self.events.append(event)

    def _press(self, key):
        if self.stop_key is not None and key == self.stop_key:
            self.stop()
            return False
        if key not in self.ignore:
            self._add({"type": "key", "down": True, "key": key_to_dict(key)})

    def _release(self, key):
        if key not in self.ignore:
            self._add({"type": "key", "down": False, "key": key_to_dict(key)})

    def _click(self, x, y, button, pressed):
        self._add({"type": "click", "x": x, "y": y, "button": button.name, "down": pressed})

    def _scroll(self, x, y, dx, dy):
        self._add({"type": "scroll", "x": x, "y": y, "dx": dx, "dy": dy})

    def begin(self):
        self.app = app_name(front_window_title())
        self.start = time.perf_counter()
        self._kb.start()
        self._mouse.start()

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        self._mouse.stop()
        self._kb.stop()

    def wait(self):
        self._kb.join()
        self.stop()

    def to_dict(self):
        return {"app": self.app, "events": self.events}


def save(name, recording):
    RECORDINGS.mkdir(exist_ok=True)
    path = RECORDINGS / f"{name}.json"
    path.write_text(json.dumps(recording, indent=1), encoding="utf-8")
    return path


def load(name):
    return json.loads((RECORDINGS / f"{name}.json").read_text(encoding="utf-8"))


class NotInFront(Exception):
    pass


def play(recording, speed=1.0, on_step=None, new_line=False):
    """Replay events with their original timing. Raises NotInFront if the user
    switches to another app, and stops early if F9 is pressed. new_line presses
    Enter first, so retyped text starts on its own line."""
    kb, ms = keyboard.Controller(), mouse.Controller()
    if new_line:
        front = app_name(front_window_title())
        if front != recording["app"]:
            raise NotInFront(f"'{recording['app']}' is not in front (now: '{front}')")
        kb.press(keyboard.Key.enter)
        kb.release(keyboard.Key.enter)
        time.sleep(0.2)
    held_keys = []
    aborted = []

    def watch_stop(key):
        if key == STOP_KEY:
            aborted.append(True)
            return False

    stopper = keyboard.Listener(on_press=watch_stop)
    stopper.start()
    started = time.perf_counter()
    try:
        for i, ev in enumerate(recording["events"]):
            delay = ev["t"] / speed - (time.perf_counter() - started)
            if delay > 0:
                time.sleep(delay)
            if aborted:
                return False
            front = app_name(front_window_title())
            if front != recording["app"]:
                raise NotInFront(f"'{recording['app']}' is no longer in front (now: '{front}')")
            if ev["type"] == "key":
                key = dict_to_key(ev["key"])
                if ev["down"]:
                    kb.press(key)
                    held_keys.append(key)
                else:
                    kb.release(key)
                    if key in held_keys:
                        held_keys.remove(key)
            elif ev["type"] == "click":
                ms.position = (ev["x"], ev["y"])
                button = mouse.Button[ev["button"]]
                ms.press(button) if ev["down"] else ms.release(button)
            elif ev["type"] == "scroll":
                ms.position = (ev["x"], ev["y"])
                ms.scroll(ev["dx"], ev["dy"])
            if on_step:
                on_step(i, ev)
            time.sleep(MIN_GAP)
        return True
    finally:
        for key in held_keys:
            kb.release(key)
        stopper.stop()


def countdown(message):
    print(message)
    for n in range(COUNTDOWN, 0, -1):
        print(f"  {n}...")
        time.sleep(1)


def cmd_record(name):
    countdown("Click into the app you want to record. Recording starts in:")
    rec = Recorder()
    rec.begin()
    print(f"Recording in '{rec.app}'. Do the task, then press F9 to stop.")
    rec.wait()
    path = save(name, rec.to_dict())
    print(f"Saved {len(rec.events)} steps to {path}")


def cmd_play(name, speed):
    recording = load(name)
    countdown(f"Click into '{recording['app']}'. Playback starts in:")
    try:
        finished = play(recording, speed)
    except NotInFront as e:
        print(f"Stopped for safety: {e}")
        return
    print("Done." if finished else "Stopped (F9).")


def beep(freq):
    try:
        import winsound
        winsound.Beep(freq, 120)
    except Exception:
        pass


def newest_recording():
    paths = sorted(RECORDINGS.glob("*.json"), key=lambda p: p.stat().st_mtime)
    return paths[-1].stem if paths else None


class HotkeyMode:
    """F8 starts recording in whatever app is in front; F8 again stops, saves,
    and the robot immediately repeats it. F10 replays the newest recording again."""

    RECORD_KEY = keyboard.Key.f8
    PLAY_KEY = keyboard.Key.f10

    def __init__(self, say=print):
        self.say = say
        self.recorder = None
        self.playing = False
        self.last_saved = None
        self._listener = keyboard.Listener(on_press=self._press)

    def start(self):
        self._listener.start()

    def stop(self):
        if self.recorder:
            self._finish_recording()
        self._listener.stop()

    def join(self):
        while self._listener.is_alive():
            self._listener.join(0.5)

    def _press(self, key):
        if key == self.RECORD_KEY and not self.playing:
            if self.recorder is None:
                self._start_recording()
            else:
                self._finish_recording()
                self._start_playback(self.last_saved, delay=REPLAY_DELAY)
        elif key == self.PLAY_KEY and self.recorder is None and not self.playing:
            self._start_playback(newest_recording())

    def _start_playback(self, name, delay=0.0):
        if not name:
            self.say("Nothing recorded yet. Press F8 to record.")
            return
        self.playing = True
        threading.Thread(target=self._play, args=(name, delay), daemon=True).start()

    def _start_recording(self):
        self.recorder = Recorder(stop_key=None, ignore={self.RECORD_KEY, self.PLAY_KEY})
        self.recorder.begin()
        beep(880)
        self.say(f"● Recording in '{self.recorder.app}'... press F8 to stop.")

    def _finish_recording(self):
        rec, self.recorder = self.recorder, None
        rec.stop()
        name = time.strftime("rec-%Y%m%d-%H%M%S")
        save(name, rec.to_dict())
        self.last_saved = name
        beep(440)
        self.say(f"■ Saved '{name}' ({len(rec.events)} steps).")

    def _play(self, name, delay):
        try:
            time.sleep(delay)
            self.say(f"▶ Robot repeating '{name}'... (F9 or switch windows to stop)")
            recording = load(name)
            finished = play(recording, new_line=recording["app"] in NEW_LINE_APPS)
            self.say("Done. Press F8 to record something new." if finished else "Stopped (F9).")
        except NotInFront as e:
            self.say(f"Stopped for safety: {e}")
        finally:
            self.playing = False


def cmd_hotkeys():
    print("Show Me Once is listening.")
    print("  F8   start recording (in the app that's in front)")
    print("  F8   again: stop, and the robot repeats what you did")
    print("  F10  repeat the newest recording again")
    print("  F9   stop a playback")
    print("On many laptops you hold Fn with these keys. Close this window to quit.")
    mode = HotkeyMode()
    mode.start()
    try:
        mode.join()
    except KeyboardInterrupt:
        mode.stop()


LOG = Path(__file__).parent / "smo.log"
MUTEX_NAME = "ShowMeOnceBackground"


def cmd_background():
    """Hotkey mode with no window, for auto-start. Messages go to smo.log,
    and only one copy can run at a time."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        return

    def say(message):
        with LOG.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + message + "\n")

    say("Started in the background. F8 = record, F8 again = robot repeats.")
    mode = HotkeyMode(say=say)
    mode.start()
    mode.join()


def cmd_list():
    for path in sorted(RECORDINGS.glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        print(f"{path.stem:20} {rec['app']:20} {len(rec['events'])} steps")


def main(argv):
    if len(argv) >= 2 and argv[0] == "record":
        cmd_record(argv[1])
    elif len(argv) >= 2 and argv[0] == "play":
        speed = float(argv[2]) if len(argv) > 2 else 1.0
        cmd_play(argv[1], speed)
    elif argv[:1] == ["list"]:
        cmd_list()
    elif argv[:1] == ["hotkeys"]:
        cmd_hotkeys()
    elif argv[:1] == ["background"]:
        cmd_background()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
