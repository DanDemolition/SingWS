"""The Intel check still finds the launch line of a show that ran past midnight (2026-12-24 and 12-27 both warned instead)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools" / "intel_kit"))
import intel_selfcheck


class RotatedLogTest(unittest.TestCase):
    def test_the_part_before_midnight_is_read_too(self):
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "singws_2026-12-27.log"
            log.write_text("after midnight\n")
            (Path(td) / "singws_2026-12-27.log.2026-12-27").write_text('[LAUNCH] {"build_id":"1.0.5.6"}\n')
            self.assertEqual(intel_selfcheck.read_log(log), '[LAUNCH] {"build_id":"1.0.5.6"}\nafter midnight\n')


if __name__ == "__main__":
    unittest.main()
