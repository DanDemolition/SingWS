"""Launch must not import scipy on the main thread: wire_shadow and the Rust wrapper import singws_master_audio only for DEFAULT_PARAMS, and its
top-level `from scipy.signal import ...` froze the window ~2-3 s at every start (2026-12-17 Intel show)."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


class StartupImportsStayLight(unittest.TestCase):
    def test_master_audio_and_rust_wrapper_do_not_load_scipy(self):
        code = ("import sys; import singws_master_audio, rust_master_dsp, wire_shadow; "
                "sys.exit(1 if 'scipy.signal' in sys.modules else 0)")
        r = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {HERE!r}); " + code],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, "scipy.signal was imported at module import time: " + r.stderr[-300:])

    def test_the_python_fallback_filters_still_run(self):
        import numpy as np
        import singws_master_audio as m
        y = m.lfilter([0.5], [1.0, -0.5], np.ones(8))
        self.assertEqual(len(y), 8)
        sos = np.array([[1.0, 0.0, 0.0, 1.0, 0.0, 0.0]])
        self.assertEqual(len(m.sosfilt(sos, np.ones(8))), 8)


if __name__ == "__main__":
    unittest.main()
