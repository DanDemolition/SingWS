"""The launch timing line: each part's own duration, and the total."""
import _test_profile  # noqa: F401
import unittest

from test_recent_regressions import load_main_module


class StartupPhaseLineTest(unittest.TestCase):
    def test_each_part_is_timed_from_the_one_before(self):
        line = load_main_module()._startup_phase_line(10.0, [("settings", 10.25), ("load_data", 11.0)])
        self.assertEqual(line, "[STARTUP-PHASE] settings=250ms load_data=750ms total=1000ms")


if __name__ == "__main__":
    unittest.main()
