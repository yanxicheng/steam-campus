"""Temporary DNS policy, rollback and verification."""

import contextlib
import functools
import msvcrt
import subprocess
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import campus as c

NAMES = {
    "hygxbgd": "星布谷地",
    "yuanshen": "原神",
    "bhsr": "崩坏：星穹铁道",
    "juequling": "绝区零",
}
HOSTS = {key: "autopatchcn." + key + ".com" for key in NAMES}
OUT = Path(__file__).resolve().parent / "hyp-fast"


def retry_reads(api):
    """Mihomo uses a single-instance Windows pipe. Never retry an uncertain write."""

    @functools.wraps(api)
    def wrapped(path, body=None):
        if body is not None:
            return api(path, body)
        for delay in (0.04, 0.08, 0.16, 0.32, None):
            try:
                return api(path)
            except Exception as exc:
                if delay is None or getattr(exc, "winerror", None) not in (
                    231,
                    109,
                    232,
                    233,
                ):
                    raise
                time.sleep(delay)

    return wrapped


def precheck():
    try:
        c.settings()
        return c.current()
    except Exception:
        return False


def switch_payload(raw, host, ns):
    """Validate a one-key delta. Reject old or custom policies."""
    if host not in HOSTS.values() or not ns.startswith("udp://127.0.0.1:"):
        raise ValueError("scope")
    port = ns.rsplit(":", 1)[1]
    if not port.isdecimal() or not 1024 <= int(port) <= 65535:
        raise ValueError("port")
    before = c.yaml.safe_load(raw)
    if before["dns"]["nameserver-policy"].get(host) != "system":
        raise ValueError("not system")
    key = host + ": system"
    if raw.count(key) != 1:
        raise ValueError("ambiguous config")
    changed = raw.replace(key, host + ": " + json.dumps(ns))
    before["dns"]["nameserver-policy"][host] = ns
    if c.yaml.safe_load(changed) != before:
        raise ValueError("unexpected config change")
    return changed


@contextlib.contextmanager
def trial_policy(raw, host, ns, write, same):
    changed = switch_payload(raw, host, ns)
    if not same():
        raise RuntimeError("配置已更新，跳过临时优选")
    try:
        write(changed)
        yield
    finally:
        if not same():
            raise RuntimeError(
                "检测到配置更新，已停止回写。请在 Clash 中重新加载当前配置。"
            )
        for attempt in range(3):
            try:
                write(raw)
                break
            except Exception:
                if attempt == 2 or not same():
                    raise RuntimeError(
                        "恢复失败，请在 Clash 中重新加载当前配置。"
                    ) from None
                time.sleep(0.5)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


def backup(folder):
    root = folder / "before"
    root.mkdir()
    old = c.BACK
    try:
        c.BACK = root
        c.encrypted_backup()
    finally:
        c.BACK = old
    return [
        hashlib.sha256(
            c.win32crypt.CryptUnprotectData(
                (root / (src.name + ".dpapi")).read_bytes(), None, None, None, 1
            )[1]
        ).hexdigest()
        for src in (c.SCRIPT, c.RUN)
    ]


def same_profile(digests):
    return c.current() and digests == [
        hashlib.sha256(f.read_bytes()).hexdigest() for f in (c.SCRIPT, c.RUN)
    ]


def busy():
    return any(
        row["metadata"].get("host") in HOSTS.values()
        for row in c.api("/connections").get("connections") or []
    )


@contextlib.contextmanager
def exclusive():
    """Only one trial can own the temporary DNS policy."""
    OUT.mkdir(exist_ok=True)
    with (OUT / "trial.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError("已有一个试测窗口在运行。") from None
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def current_policy(host):
    raw = c.RUN.read_text(encoding="utf8")
    return c.yaml.safe_load(raw)["dns"]["nameserver-policy"].get(host)


def make_guard(folder, snapshot):
    # A detached child waits on the parent's real process handle, never an interval timer.
    marker = folder / "pending.json"
    save(marker, {"digests": snapshot, "parent": os.getpid()})
    guard = subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            str(OUT.parent / "hyp_guard.py"),
            str(folder),
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    for _ in range(65):
        if guard.poll() is not None:
            break
        if (folder / "ready").is_file():
            return guard
        time.sleep(0.05)
    (folder / "disarm").touch()
    raise RuntimeError("恢复保护未就绪，已跳过临时优选。")


def guarded(folder, snapshot, raw, host, ns):
    @contextlib.contextmanager
    def scope():
        guard = make_guard(folder, snapshot)

        def commit(payload):
            if guard.poll() is not None and payload != raw:
                raise RuntimeError("恢复保护已退出。")
            if payload != raw:
                (folder / "armed").touch()
            c.set_live(payload)
            if payload == raw:
                (folder / "restored").touch()

        try:
            with trial_policy(raw, host, ns, commit, lambda: same_profile(snapshot)):
                yield
        finally:
            if (folder / "restored").exists() or not (folder / "armed").exists():
                (folder / "disarm").touch()
                try:
                    guard.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    pass

    return scope()


def isolated_check(host, report, pick):
    import hyp_preflight as pf
    import hyp_lab as lab

    route = pf.Choice(host, pick)
    with pf.local_dns(route) as ns, lab.isolated(host, ns) as (port, api, cfg):
        info, limit = pf.sample_info(host)
        observed = lab.receive(host, port, api, info, limit=limit)
    return (
        observed["peer"] == pick[0]
        and observed["sha256"] == report["sha256"]
        and any(r[2] == pick[0] for r in route.log)
    )


def verify_h2(host, report, pick):
    """Reject a short HTTP/1.1 win that disappears in a separate HTTP/2 check."""
    import hyp_preflight as pf
    import hyp_protocol

    if not pick or pick[1] < time.monotonic() + 17:
        return False
    before = report["baseline"]
    info, limit = pf.sample_info(host)
    if not info or limit < 250000:
        return False
    comparisons = {}
    for addr in (pick[0], before):
        pool = pf.pools(host, 28 if ":" in addr else 1)
        end = min(pool.get(addr, 0), pick[1])
        if end < time.monotonic() + 9:
            return False
        samples = hyp_protocol.h2(host, addr, info, 4, end, window="large", limit=limit)
        if len(samples) != 4 or any(item[-1] != report["sha256"] for item in samples):
            return False
        comparisons[addr] = pf.score(samples)
    report["h2_MBps"] = comparisons
    return comparisons[before] > 0 and comparisons[pick[0]] >= max(
        comparisons[before] * 1.10, comparisons[before] + 2
    )


@contextlib.contextmanager
def provision(folder, host, report, pick):
    import hyp_preflight as pf
    import planet_select as p

    if not pick or pick[1] < time.monotonic() + 15 or busy():
        yield None
        return
    try:
        passed = isolated_check(host, report, pick)
    except Exception:
        passed = False
    if not passed or pick[1] < time.monotonic() + 13:
        yield None
        return
    snapshot = backup(folder)
    raw = c.RUN.read_text(encoding="utf8")
    if busy() or not same_profile(snapshot) or pick[1] < time.monotonic() + 10:
        yield None
        return
    route = pf.Choice(host, pick)
    with pf.local_dns(route) as ns:
        with guarded(folder, snapshot, raw, host, ns):
            p.HOST = host
            try:
                observed = p.peer()
            except Exception:
                observed = None
            if (
                observed == pick[0]
                and any(r[2] == observed for r in route.log)
                and time.monotonic() < pick[1] - 2
            ):
                yield observed
                return
    print("未确认优选连接，已恢复原策略。")
    yield None
