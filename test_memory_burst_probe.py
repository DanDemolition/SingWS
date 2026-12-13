import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
import queue_event_replay as qr


class BurstProbe(unittest.TestCase):
    def test_reports_only_jumps_and_names_the_threads(self):
        m = qr.load_app_module()
        counts = iter([3_000_000, 3_100_000, 6_000_000, 9_000_000, 12_000_000])
        out = []
        probe = m._MemoryBurstProbe(blocks=lambda: next(counts), frames=lambda: {1: sys._getframe()}, emit=out.append)
        self.assertFalse(probe.tick(0))
        self.assertFalse(probe.tick(2))
        self.assertTrue(probe.tick(4))
        self.assertIn("test_reports_only_jumps", out[0])
        self.assertFalse(probe.tick(6))       # quiet period
        self.assertTrue(probe.tick(40))


if __name__ == "__main__":
    unittest.main()
