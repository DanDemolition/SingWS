"""Every host window and right-click menu opens in the real app and nothing in it hangs or raises (tools/window_click_check.py)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))


class EveryWindowOpens(unittest.TestCase):
    def test_no_window_hangs_or_raises(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, SINGWS_HOME=home, QT_QPA_PLATFORM="offscreen", SINGWS_QUICK_SURFACES="off")
            done = subprocess.run([sys.executable, "tools/window_click_check.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
        lines = [line for line in done.stdout.splitlines() if line.startswith('{"ran"')]
        self.assertTrue(lines, f"exit {done.returncode}\n{done.stderr[-4000:]}")
        result = json.loads(lines[-1])
        self.assertEqual(result["crashes"], [])
        opened = sum(windows + items for _name, windows, items in result["ran"])
        self.assertGreater(opened, 20, result["ran"])


if __name__ == "__main__":
    unittest.main()
