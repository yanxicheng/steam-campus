"""Temporary node selection for one game per launch."""

import contextlib
import sys
import time
import hyp_session as s
import hyp_daily


def launch():
    hyp_daily.launch()


def run(game, check=False):
    host = s.HOSTS[game]
    folder = s.OUT / ("run-pin-" + str(time.time_ns()))
    print("正在验证", s.NAMES[game], "的清单和直连路径…", flush=True)
    with contextlib.ExitStack() as stack:
        try:
            import hyp_pin as pin

            addresses = pin.candidate(host)
            if not addresses:
                raise RuntimeError("网络条件不符合要求")
            folder.mkdir()
            snapshot = stack.enter_context(pin.provision(folder, host, addresses))
        except Exception as exc:
            if (folder / "armed").exists() and not (folder / "restored").exists():
                raise
            if check:
                raise
            print(
                "本次未固定节点，使用原网络。",
                str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__,
                flush=True,
            )
            launch()
            return
        print("直连验证通过", pin.TARGET, flush=True)
        if not check:
            print(
                "请在 5 分钟内开始下载。保持窗口开启，停止传输 20 秒后恢复。",
                flush=True,
            )
            launch()
            pin.monitor(folder, host, addresses, snapshot)
    if not (folder / "restored").exists() or not s.same_profile(snapshot):
        raise RuntimeError("未确认恢复")
    print("已恢复原 Clash 配置。", flush=True)


def main():
    s.c.api = s.retry_reads(s.c.api)
    print("米哈游启动器校园网启动  ·  222.200.254.73")
    print("1 星布谷地    2 原神    3 崩坏：星穹铁道    4 绝区零")
    print("请先暂停下载。仅临时指定所选游戏，切换时会重载 Clash。")
    print("仅限华工校园网。重载可能打断连接并覆盖未保存的运行时改动。")
    while True:
        key = input("选择游戏 [回车选星布谷地，0 退出]  ").strip() or "1"
        if key == "0":
            return
        if key in ("1", "2", "3", "4"):
            break
    hyp_daily.EXE = hyp_daily.launcher_path()
    with s.exclusive():
        run(list(s.NAMES)[int(key) - 1])


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    except Exception as exc:
        print(
            "启动或恢复异常。",
            type(exc).__name__,
            str(exc) if isinstance(exc, RuntimeError) else "",
        )
        print("如提示配置变化或恢复失败，请在 Clash 重新加载当前订阅。")
        if sys.stdin.isatty():
            input("按回车关闭")
        sys.exit(1)
