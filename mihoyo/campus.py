"""Clash Verge Rev runtime access and Windows user-scoped backups."""

import os, io, re, time, json, http.client
from pathlib import Path
import win32file, win32crypt, pywintypes, yaml

ROOT = Path(__file__).resolve().parent
APP = Path(os.environ["APPDATA"]) / "io.github.clash-verge-rev.clash-verge-rev"
RUN = APP / "clash-verge.yaml"

BACK = None


def active_script():
    profiles = yaml.safe_load((APP / "profiles.yaml").read_text(encoding="utf8"))
    profile = next(
        row for row in profiles["items"] if row["uid"] == profiles["current"]
    )
    uid = profile["option"]["script"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", uid):
        raise ValueError("Invalid script ID")
    return APP / "profiles" / (uid + ".js")


try:
    SCRIPT = active_script()
except Exception:
    SCRIPT = None


def current():
    return SCRIPT is not None and SCRIPT.is_file() and active_script() == SCRIPT


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def api(path, body=None):
    pipe = re.search(
        "(?m)^external-controller-pipe: (.*)", RUN.read_text(encoding="utf8")
    )[1].strip()
    pipe = pipe.replace("sidecar-release", "production")
    check(pipe.startswith("\\\\.\\pipe\\"), "Local controller pipe required")
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else b""
    method = "PUT" if body is not None else "GET"
    msg = (
        f"{method} {path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {len(data)}\r\n\r\n"
    ).encode() + data
    f = win32file.CreateFile(
        pipe,
        win32file.GENERIC_READ | win32file.GENERIC_WRITE,
        0,
        None,
        win32file.OPEN_EXISTING,
        0,
        None,
    )
    chunks = []
    try:
        for j in range(0, len(msg), 32768):
            win32file.WriteFile(f, msg[j : j + 32768])
        while True:
            try:
                b = win32file.ReadFile(f, 65536)[1]
            except pywintypes.error as e:
                if e.winerror == 109:
                    break
                raise
            if not b:
                break
            chunks.append(b)
    finally:
        f.Close()

    class Answer:
        def makefile(self, *args):
            return io.BytesIO(b"".join(chunks))

    r = http.client.HTTPResponse(Answer())
    r.begin()
    out = r.read()
    check(r.status in [200, 204], "Controller returned " + str(r.status))
    return json.loads(out) if out else {}


def encrypted_backup():
    check(current(), "Profile changed")
    for src in (SCRIPT, RUN):
        dest = BACK / (src.name + ".dpapi")
        raw = src.read_bytes()
        if not dest.exists():
            with dest.open("xb") as f:
                f.write(
                    win32crypt.CryptProtectData(
                        raw, "Campus DNS backup", None, None, None, 1
                    )
                )
        check(
            win32crypt.CryptUnprotectData(dest.read_bytes(), None, None, None, 1)[1]
            == raw,
            "Backup differs from current " + src.name,
        )
        print("已校验加密备份")


def settings():
    cfg = api("/configs")
    print("Live", api("/version"), cfg["mode"], cfg["mixed-port"], cfg["tun"]["enable"])
    check(
        cfg["mode"].lower() == "rule" and cfg["tun"]["enable"] and not cfg["allow-lan"],
        "Unexpected live settings",
    )


def set_live(raw):
    api("/configs?force=true", {"payload": raw})
    time.sleep(2)
    settings()
