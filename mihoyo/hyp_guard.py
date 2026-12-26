"""A bounded companion for a single attended experiment. No startup or scheduled task."""

import json
import os
import sys
import time
from pathlib import Path
import win32api
import win32event
import win32con
import campus as c
import hyp_session as trial


def recovery(folder, profile, write):
    pending = json.loads((folder / "pending.json").read_text(encoding="utf8"))
    if (
        (folder / "disarm").exists()
        or (folder / "restored").exists()
        or not (folder / "armed").exists()
    ):
        return "inactive"
    if not profile(pending["digests"]):
        return "profile_changed"
    raw = c.RUN.read_text(encoding="utf8")
    if not profile(pending["digests"]):
        return "profile_changed"
    write(raw)
    (folder / "restored").touch()
    return "recovered"


def watch(folder):
    if folder.parent != trial.OUT.resolve() or not folder.name.startswith("run-"):
        raise ValueError("Unexpected run folder")
    task = json.loads((folder / "pending.json").read_text(encoding="utf8"))
    if task["parent"] != os.getppid():
        raise ValueError("Unexpected parent")
    handle = win32api.OpenProcess(win32con.SYNCHRONIZE, False, task["parent"])
    try:
        (folder / "ready").touch()
        while not (folder / "disarm").exists():
            if win32event.WaitForSingleObject(handle, 300) == win32event.WAIT_OBJECT_0:
                for _ in range(3):
                    try:
                        status = recovery(folder, trial.same_profile, c.set_live)
                        break
                    except Exception:
                        status = "failed"
                        time.sleep(0.4)
                (folder / "guard-result.txt").write_text(status, encoding="utf8")
                return
    finally:
        handle.Close()


if __name__ == "__main__":
    watch(Path(sys.argv[1]).resolve())
