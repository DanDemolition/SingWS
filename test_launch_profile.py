import _test_profile  # noqa: F401  (isolate SINGWS_HOME before the app is loaded)
import importlib.util
import sys
import threading
import time
import unittest


def load_main_module():
    spec = importlib.util.spec_from_file_location("singws_main_launch_profile", "0.2.18.1.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class LaunchProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_main_module()

    def test_summary_splits_constructor_other_and_idle(self):
        init = ("0.2.18.1.py", 100, "KaraokeApp.__init__")
        samples = [
            [("rust_bgm_engine.py", 236, "RustBgm.__init__"), ("0.2.18.1.py", 5507, "KaraokeApp._init_bgm_engine"), init, ("0.2.18.1.py", 9, "main")],
            [("rust_bgm_engine.py", 236, "RustBgm.__init__"), ("0.2.18.1.py", 5507, "KaraokeApp._init_bgm_engine"), init, ("0.2.18.1.py", 9, "main")],
            [("0.2.18.1.py", 15024, "KaraokeApp._attach_show_vfx"), init, ("0.2.18.1.py", 9, "main")],
            [("0.2.18.1.py", 700, "KaraokeApp.paintEvent"), ("0.2.18.1.py", 9, "main"), ("x.py", 1, "<module>")],
            [("0.2.18.1.py", 9, "main"), ("x.py", 1, "<module>")],
            [],
        ]
        lines = self.m._launch_profile_summary(samples, 0.025)
        self.assertIn("constructor 0.08 s", lines[0])
        self.assertIn("other main-thread work 0.03 s", lines[0])
        self.assertIn("idle 0.03 s", lines[0])
        self.assertTrue(any("constructor 0.05 s in 0.2.18.1.py:5507 KaraokeApp._init_bgm_engine" in l for l in lines))
        self.assertTrue(any("constructor 0.03 s in 0.2.18.1.py:15024 KaraokeApp._attach_show_vfx" in l for l in lines))

    def test_the_sampler_logs_once_and_ends_by_itself(self):
        logged = []
        original = self.m._diag
        self.m._diag = logged.append
        try:
            self.m._start_launch_profile(duration_s=0.3, interval_s=0.01)
            deadline = time.monotonic() + 5
            while not logged and time.monotonic() < deadline:
                time.sleep(0.05)
        finally:
            self.m._diag = original
        self.assertTrue(logged and logged[0].startswith("[LAUNCH-PROFILE]"))
        time.sleep(0.2)
        self.assertFalse(any(t.name == "launch-profile" for t in threading.enumerate()))

    def test_setting_defaults_on_and_the_app_reads_it_before_building_the_window(self):
        self.assertTrue(self.m.DEFAULTS["launch_profile"])
        src = open("0.2.18.1.py", encoding="utf-8").read()
        self.assertLess(src.index("_start_launch_profile()\n    except Exception:\n        pass\n    window = KaraokeApp()"), src.index("    window = KaraokeApp()\n"))


if __name__ == "__main__":
    unittest.main()
