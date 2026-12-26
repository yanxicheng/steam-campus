"""One attended launch. Only a verified, unexpired choice can change live DNS."""

import os
import sys
import time
import contextlib
from pathlib import Path
import hyp_session as s
import hyp_preflight as pf
import planet_select as planet

import links


def launcher_path():
    value = os.environ.get("HYP_LAUNCHER") or input(
        "请粘贴官方 launcher.exe 的完整路径："
    )
    exe = Path(value.strip().strip('"'))
    if not exe.is_absolute() or exe.name.lower() != "launcher.exe" or not exe.is_file():
        raise FileNotFoundError("请检查官方启动器路径")
    return exe


EXE = None


def error(step, exc):
    code = getattr(exc, "winerror", None) or getattr(exc, "errno", None)
    print(
        step,
        type(exc).__name__,
        code or "",
        getattr(exc, "filename", "") or "",
        flush=True,
    )


def launch():
    if not EXE.is_file():
        raise FileNotFoundError(2, "找不到米哈游启动器", str(EXE))
    os.startfile(str(EXE), "open", "", str(EXE.parent))


def candidate(host):
    if not s.precheck() or s.current_policy(host) != "system" or s.busy():
        return None
    links.configure()
    planet.HOST = host
    report, pick = pf.fresh(host, planet.peer())
    if pick and s.verify_h2(host, report, pick):
        return report, pick
    return None


def hold(host, expires):
    # New requests return to normal DNS at TTL. Never extend an answer.
    deadline = min(expires - 1, time.monotonic() + 180)
    previous = {}
    last = None
    while time.monotonic() < deadline:
        current = {
            r["id"]: int(r["download"])
            for r in s.c.api("/connections").get("connections") or []
            if r["metadata"].get("host") == host
        }
        now = time.monotonic()
        if any(value > previous.get(key, 0) for key, value in current.items()):
            last = now
        if last is not None and now - last >= 5:
            return
        previous = current
        time.sleep(0.5)


def run(game):
    host = s.HOSTS[game]
    print("正在检查", s.NAMES[game], "的校园网节点…", flush=True)
    try:
        choice = candidate(host)
    except Exception as exc:
        error("优选不可用，沿用当前网络。", exc)
        choice = None
    with contextlib.ExitStack() as stack:
        selected = None
        if choice:
            report, pick = choice
            folder = s.OUT / ("run-daily-" + str(time.time_ns()))
            try:
                folder.mkdir()
                selected = stack.enter_context(s.provision(folder, host, report, pick))
            except Exception as exc:
                if (folder / "armed").exists() and not (folder / "restored").exists():
                    raise
                error("跳过临时切换。", exc)
        print(
            "已临时优选，请开始下载。"
            if selected
            else "沿用当前网络，正在打开米哈游启动器。",
            flush=True,
        )
        try:
            launch()
        except OSError as exc:
            error("打开官方启动器失败。", exc)
            return 1
        if selected:
            print("节点到期或下载停止后自动复原。", flush=True)
            try:
                hold(host, pick[1])
            except Exception as exc:
                error("提前结束优选。", exc)
    if selected:
        print("已恢复原 DNS 策略。", flush=True)
    return 0


def main():
    print("米哈游校园网启动\n1 星布谷地    2 原神    3 崩坏：星穹铁道    4 绝区零")
    print("自动优选会在必要时临时重载 Clash。请先暂停下载。")
    print("仅限华工校园网。优选会消耗流量，可能覆盖未保存的运行时改动。")
    while True:
        key = input("选择游戏 [回车选星布谷地，0 退出]  ").strip() or "1"
        if key == "0":
            return 0
        if key in ("1", "2", "3", "4"):
            break
    global EXE
    EXE = launcher_path()
    s.c.api = s.retry_reads(s.c.api)
    with contextlib.ExitStack() as stack:
        try:
            stack.enter_context(s.exclusive())
        except RuntimeError:
            print("已有校园网启动窗口在运行。")
            return 1
        except OSError as exc:
            error("无法建立恢复保护，直接打开官方启动器。", exc)
            try:
                launch()
                return 0
            except OSError as problem:
                error("打开官方启动器失败。", problem)
                return 1
        return run(list(s.NAMES)[int(key) - 1])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit(0)
    except Exception as exc:
        error("临时策略处理失败。", exc)
        print("若配置已更换或恢复失败，请在 Clash 重新加载当前配置。")
        sys.exit(1)
