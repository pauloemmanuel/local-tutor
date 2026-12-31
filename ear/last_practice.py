"""The recordings of the last practice, to check the feedback with a real voice. Off by default: then there is no file at all.

Only in ~/english/last-practice/: one WAV for each try, and one line for each try in tries.jsonl. Nothing is sent anywhere.
Only files that were made here are ever deleted, and a link is never followed.
"""

import json
import os
import re
import stat
import threading
import uuid
import wave
from contextlib import suppress
from datetime import datetime
from pathlib import Path

import numpy as np

import store

TRIES, BYTES = 30, 20_000_000  # the oldest tries leave
SWITCH, LINES = "keep.on", "tries.jsonl"
OURS = re.compile(r"try-\d{3,}\.wav|tries\.jsonl(\.new)?|keep\.on")
_lock = threading.Lock()


def folder():
    return store.ROOT / "last-practice"


def _ours(path):
    try:
        return bool(OURS.fullmatch(path.name)) and stat.S_ISREG(path.lstat().st_mode)
    except OSError:
        return False


def on():
    return folder().is_dir() and not folder().is_symlink() and _ours(folder() / SWITCH)


def _create(name):
    """A new file, only for this user. An old file or a link with this name is an error."""
    return os.fdopen(os.open(folder() / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), "wb")


def _clear(but=()):
    if folder().is_symlink() or not folder().is_dir():
        return
    for path in folder().iterdir():
        if path.name not in but and _ours(path):
            path.unlink()


def turn(wanted):
    """Turning it off deletes everything at once."""
    with _lock:
        if not wanted:
            _clear()
            with suppress(OSError):  # not there, or there is something that is not ours
                if not folder().is_symlink():
                    folder().rmdir()
        elif not on():
            if folder().is_symlink():
                raise OSError(f"{folder()} is a link")
            folder().mkdir(mode=0o700, parents=True, exist_ok=True)
            _create(SWITCH).close()


def clear():
    with _lock:
        _clear(but={SWITCH})


def tries():
    """The lines of the last practice, the oldest first."""
    path, found = folder() / LINES, []
    if on() and _ours(path):
        for line in path.read_text(encoding="utf-8").splitlines():
            with suppress(ValueError):
                if isinstance(one := json.loads(line), dict) and {"id", "practice", "file"} <= set(one):
                    found.append(one)
    return found


def _save(lines):
    path = folder() / LINES
    if os.path.lexists(path) and not _ours(path):
        raise OSError(f"{path} is not a file of the tutor")
    new = folder() / f"{LINES}.new"
    if _ours(new):
        new.unlink()
    with _create(new.name) as out:
        out.write("".join(json.dumps(one, ensure_ascii=False) + "\n" for one in lines).encode())
    new.replace(path)


def _size():
    return sum(p.lstat().st_size for p in folder().iterdir() if _ours(p))


def keep(practice, waveform, sentence, margins, shown):
    """Save one try. A new ``practice`` deletes the old one first. Returns the id of the try, or "" when this is off."""
    with _lock:
        if not on():
            return ""
        lines = tries()
        if not lines or lines[-1]["practice"] != practice:
            _clear(but={SWITCH})
            lines = []
        number = int(re.search(r"\d+", lines[-1]["file"])[0]) + 1 if lines else 1
        while os.path.lexists(folder() / f"try-{number:03d}.wav"):
            number += 1
        name = f"try-{number:03d}.wav"
        with _create(name) as out, wave.open(out, "wb") as sound:
            sound.setnchannels(1)
            sound.setsampwidth(2)
            sound.setframerate(16000)
            sound.writeframes((np.clip(waveform, -1, 1) * 32767).astype("<i2").tobytes())
        lines.append({"id": uuid.uuid4().hex, "practice": practice, "file": name, "time": datetime.now().isoformat(timespec="seconds"),
                      "sentence": sentence, "margins": margins, "shown": shown, "said_right": []})
        _save(lines)
        while len(lines) > 1 and (len(lines) > TRIES or _size() > BYTES):
            old = folder() / Path(lines.pop(0)["file"]).name
            if _ours(old):
                old.unlink()
            _save(lines)
        return lines[-1]["id"]


def mark(id, position, right):
    """The student says that a red word was right. Only this mark changes, no score. False when the try is not kept any more."""
    with _lock:
        lines = tries()
        one = next((t for t in lines if t["id"] == id), None)
        if not one:
            return False
        marks = set(one.get("said_right", [])) - {position}
        one["said_right"] = sorted(marks | {position} if right else marks)
        _save(lines)
        return True


def info():
    with _lock:
        there = on()
        return {"on": there, "tries": len(tries()), "mb": round(_size() / 1e6, 1) if there else 0,
                "folder": str(folder()).replace(str(Path.home()), "~", 1)}
