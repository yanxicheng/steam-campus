import contextlib, tempfile, time, unittest, subprocess, sys
from pathlib import Path
from unittest.mock import patch
import hyp_daily as d


class Daily(unittest.TestCase):
    def test_policy(self):
        host = d.s.HOSTS["hygxbgd"]
        raw = f"dns:\n  nameserver-policy:\n    {host}: system\n    example.org: system\n"
        ns = "udp://127.0.0.1:3456"
        writes = []
        with d.s.trial_policy(raw, host, ns, writes.append, lambda: True):
            self.assertEqual(len(writes), 1)
            self.assertIn("example.org: system", writes[0])
            self.assertIn(ns, writes[0])
        self.assertEqual(writes[-1], raw)
        writes.clear()
        checks = iter([True, False])
        with self.assertRaises(RuntimeError):
            with d.s.trial_policy(raw, host, ns, writes.append, lambda: next(checks)):
                pass
        self.assertEqual(len(writes), 1)
        with self.assertRaises(ValueError):
            d.s.switch_payload(raw, host, "udp://example.org:3456")

    def test_selection(self):
        choose = d.pf.choose
        fresh = {"base": 100, "other": 100}
        scores = {"base": [20, 20], "other": [25, 25]}
        self.assertEqual(choose(scores, "base", fresh, 0), "other")
        self.assertIsNone(choose(scores, "base", fresh, 99))
        scores["other"][1] = 21
        self.assertIsNone(choose(scores, "base", fresh, 0))

    def test_path(self):
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            exe = Path(tmp).resolve() / "launcher.exe"
            exe.touch()
            with patch.dict(d.os.environ, {"HYP_LAUNCHER": str(exe)}):
                self.assertEqual(d.launcher_path(), exe)
            with patch.dict(d.os.environ, {"HYP_LAUNCHER": "other.exe"}):
                with self.assertRaises(FileNotFoundError):
                    d.launcher_path()

    def test_flow(self):
        for key in d.s.NAMES:
            for failure in (False, True):
                events = []

                @contextlib.contextmanager
                def provision(*args):
                    events.append("apply")
                    try:
                        yield "verified"
                    finally:
                        events.append("restore")

                def start():
                    events.append("start")
                    if failure:
                        raise PermissionError(13, "denied", "launcher.exe")

                with (
                    tempfile.TemporaryDirectory(dir=".") as tmp,
                    patch.object(d.s, "OUT", Path(tmp)),
                    patch.object(
                        d,
                        "candidate",
                        return_value=({}, ("node", time.monotonic() + 60)),
                    ),
                    patch.object(d.s, "provision", provision),
                    patch.object(d, "launch", start),
                    patch.object(
                        d, "hold", side_effect=lambda *a: events.append("hold")
                    ),
                ):
                    self.assertEqual(d.run(key), int(failure))
                    self.assertEqual(
                        events,
                        ["apply", "start"]
                        + ([] if failure else ["hold"])
                        + ["restore"],
                    )

    def test_fallback(self):
        with (
            patch.object(d, "candidate", side_effect=PermissionError()),
            patch.object(d, "launch") as launch,
            patch.object(d.s, "provision") as apply,
        ):
            self.assertEqual(d.run("hygxbgd"), 0)
            launch.assert_called_once()
            apply.assert_not_called()

    def test_exit_guard(self):
        # Real parent exits without disarming. Fake config and writer in child only.
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            root = Path(tmp).resolve()
            (root / "hyp_guard.py").write_text(
                """import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import hyp_guard as g
p=Path(__file__).parent
g.trial.OUT=p/'runs'
g.trial.same_profile=lambda digest:True
g.c.RUN=p/'original'
g.c.set_live=lambda raw:(p/'reloaded').write_text(raw)
g.watch(Path(sys.argv[1]))
""",
                "utf8",
            )
            (root / "original").write_text("expected")
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import hyp_session as s,sys,os; s.OUT=s.Path(sys.argv[1])/'runs'; s.OUT.mkdir(); p=s.OUT/'run-sim'; p.mkdir(); s.make_guard(p,[]); (p/'armed').touch(); os._exit(0)",
                    str(root),
                ],
                check=True,
                timeout=10,
            )
            for _ in range(60):
                if (root / "runs/run-sim/guard-result.txt").exists():
                    break
                time.sleep(0.1)
            self.assertEqual((root / "reloaded").read_text(), "expected")
            self.assertTrue((root / "runs/run-sim/restored").exists())
