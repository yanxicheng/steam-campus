import contextlib, tempfile, unittest, json
from pathlib import Path
from unittest.mock import patch
import hyp_pin as pin
import hyp_start as entry
import hyp_session as s


class Pin(unittest.TestCase):
    def test_public_setup_and_manifest_mismatch(self):
        host = s.HOSTS["hygxbgd"]
        with (
            patch.object(pin.links, "configure") as configure,
            patch.object(s, "precheck", return_value=True),
            patch.object(s, "current_policy", return_value="system"),
            patch.object(pin.pf, "pools", side_effect=[{"210.38.3.51": 1}, {}]),
            patch.object(pin.pf, "sample_info", return_value=(("sample", 32), 32)),
            patch.object(
                pin.pf.catalog,
                "fetch",
                side_effect=[[[0, 0, 0, "first"]], [[0, 0, 0, "different"]]],
            ),
        ):
            with self.assertRaisesRegex(ValueError, "manifest mismatch"):
                pin.candidate(host)
            configure.assert_called_once()

    def test_payload(self):
        for host in s.HOSTS.values():
            raw = (
                "hosts:\n  example.org: 127.0.0.1\ndns:\n  use-hosts: true\n  nameserver-policy:\n    "
                + host
                + ": system\n"
            )
            doc = pin.c.yaml.safe_load(pin.payload(raw, host, pin.KNOWN))
            self.assertEqual(
                doc["hosts"], {"example.org": "127.0.0.1", host: pin.TARGET}
            )
            with self.assertRaises(ValueError):
                pin.payload(raw + "sniffer: {}\n", host, pin.KNOWN)
            with self.assertRaises(ValueError):
                pin.payload(raw, "example.org", pin.KNOWN)
            excluded = [
                pin.ipaddress.ip_network(n) for n in doc["sniffer"]["skip-dst-address"]
            ]
            for ip in pin.KNOWN | {"1.1.1.1", "::1"}:
                self.assertEqual(
                    any(pin.ipaddress.ip_address(ip) in n for n in excluded),
                    ip not in pin.KNOWN,
                )

    def test_idle(self):
        base = ("58.205.220.237", 300, True, True, True)
        for row in (
            base,
            base[:3] + (False, True),
            base[:4] + (False,),
            ("58.205.220.237", 400, True, True, True),
        ):
            with (
                patch.object(pin, "flows", return_value={"id": row}),
                patch.object(pin, "close_idle") as close,
            ):
                if row == base:
                    pin.retire("host", set(), {"id": base})
                    close.assert_called_once()
                else:
                    with self.assertRaises(RuntimeError):
                        pin.retire("host", set(), {"id": base})
                    close.assert_not_called()

    def test_timeout(self):
        for active in [True, False]:
            with tempfile.TemporaryDirectory() as tmp:
                flow = {"x": (pin.TARGET, 2000000, True, True, True)} if active else {}
                with (
                    patch.object(pin, "flows", side_effect=[{}, flow, flow]),
                    patch.object(pin.time, "sleep"),
                    patch.object(
                        pin.time, "monotonic", side_effect=[0, 1, 22 if active else 301]
                    ),
                    patch.object(s, "same_profile", return_value=True),
                ):
                    pin.monitor(Path(tmp), "host", set(), [])
                content = (Path(tmp) / "transfer.jsonl").read_text()
                self.assertEqual(bool(content), active)
                if active:
                    self.assertEqual(json.loads(content)[1], pin.TARGET)

    def test_launch(self):
        for key in s.HOSTS:
            for fail in (True, False):
                events = []

                @contextlib.contextmanager
                def provision(folder, *args):
                    try:
                        events.append("apply")
                        yield []
                    finally:
                        events.append("restore")
                        (folder / "restored").touch()

                def launch():
                    events.append("launch")
                    if fail:
                        raise PermissionError()

                with (
                    tempfile.TemporaryDirectory() as tmp,
                    patch.object(s, "OUT", Path(tmp)),
                    patch.object(pin, "candidate", return_value={"ip"}),
                    patch.object(pin, "provision", provision),
                    patch.object(s, "same_profile", return_value=True),
                    patch.object(entry, "launch", launch),
                    patch.object(
                        pin, "monitor", side_effect=lambda *a: events.append("monitor")
                    ),
                ):
                    if fail:
                        with self.assertRaises(PermissionError):
                            entry.run(key)
                    else:
                        entry.run(key)
                    self.assertEqual(
                        events,
                        ["apply", "launch"]
                        + ([] if fail else ["monitor"])
                        + ["restore"],
                    )

    def test_fallback(self):
        with (
            patch.object(pin, "candidate", return_value=None),
            patch.object(entry, "launch") as launch,
            patch.object(pin, "provision") as provision,
        ):
            entry.run("bhsr")
            launch.assert_called_once()
            provision.assert_not_called()
