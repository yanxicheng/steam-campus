import unittest

from scripts.watch import counters, increments, receiving


class WatchTests(unittest.TestCase):
    def test_domain_and_route(self):
        def row(i, host):
            return dict(id=i, metadata={"host": host}, chains=["DIRECT"], download=42)
        data = {"connections": [row(1, "DL.STEAM.CLNGAA.COM."),
                                row(2, "fake-steamcontent.com"), row(3, "")]}
        self.assertEqual(counters(data), {1: (("dl.steam.clngaa.com", "IP未知", "DIRECT"), 42)})

    def test_real_ip_and_fallback(self):
        meta = dict(host="dl.steam.clngaa.com", remoteDestination="2001:da8:2032:2000::5",
                    destinationIP="198.18.0.1")
        data = {"connections": [dict(id=1, metadata=meta, download=1)]}
        self.assertEqual(counters(data)[1][0][1:], ("2001:da8:2032:2000::5", "其他"))
        meta.pop("remoteDestination")
        self.assertEqual(counters(data)[1][0][1], "非公网或虚拟地址")
        meta["destinationIP"] = "210.38.3.52"
        self.assertEqual(counters(data)[1][0][1], "210.38.3.52")

    def test_new_reset_and_closed(self):
        before = {1: ("a", 100), 2: ("b", 30), 3: ("a", 10)}
        now = {1: ("a", 120), 2: ("b", 10), 4: ("a", 50)}
        self.assertEqual(increments(before, now), {"a": 70, "b": 0})
        self.assertEqual(receiving(before, now), {"a": 2})
