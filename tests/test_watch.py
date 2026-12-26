import unittest

from watch import counters, increments


class WatchTests(unittest.TestCase):
    def test_domain_and_route(self):
        def row(i, host):
            return dict(id=i, metadata={"host": host}, chains=["DIRECT"], download=42)
        data = {"connections": [row(1, "DL.STEAM.CLNGAA.COM."),
                                row(2, "fake-steamcontent.com"), row(3, "")]}
        self.assertEqual(counters(data), {1: (("dl.steam.clngaa.com", "DIRECT"), 42)})

    def test_new_reset_and_closed(self):
        before = {1: ("a", 100), 2: ("b", 30), 3: ("a", 10)}
        now = {1: ("a", 120), 2: ("b", 10), 4: ("a", 50)}
        self.assertEqual(increments(before, now), {"a": 70, "b": 0})
