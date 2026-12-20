import _test_profile  # noqa: F401  (isolate SINGWS_HOME before the app is loaded)
import importlib.util
import os
import sys
import tempfile
import unittest

from PyQt6.QtWidgets import QApplication


def load_main_module():
    spec = importlib.util.spec_from_file_location("singws_main_sb_deferred", "0.2.18.1.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _FakeChannel:
    def __init__(self):
        self.path = ""
        self.loads = 0

    def load(self, path, volume=1.0):
        self.path = path
        self.loads += 1

    def set_volume(self, volume):
        pass

    def stop(self, release=False):
        if release:
            self.path = ""


class DeferredClipLoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.m = load_main_module()

    def _strip(self):
        strip = self.m.SoundboardStrip(pad_count=2, pad_height=40)
        for pad in strip.pads:
            pad._channel = _FakeChannel()
        return strip

    def test_launch_keeps_the_assignment_but_does_not_decode_until_preload(self):
        with tempfile.TemporaryDirectory() as d:
            clip = os.path.join(d, "horn.wav")
            open(clip, "wb").close()
            strip = self._strip()
            strip.load_from_list([{"path": clip, "label": "Horn", "volume": 0.5}, None], preload=False)
            pad = strip.pads[0]
            self.assertEqual(strip.to_list()[0]["path"], clip)  # a save now would not lose it
            self.assertEqual(pad._channel.loads, 0)
            strip.preload_all()
            self.assertEqual(pad._channel.loads, 1)
            self.assertEqual(pad._channel.path, clip)
            strip.preload_all()  # already loaded: not decoded twice
            self.assertEqual(pad._channel.loads, 1)

    def test_default_load_still_decodes_at_once(self):
        with tempfile.TemporaryDirectory() as d:
            clip = os.path.join(d, "horn.wav")
            open(clip, "wb").close()
            strip = self._strip()
            strip.load_from_list([{"path": clip, "label": "Horn", "volume": 1.0}, None])
            self.assertEqual(strip.pads[0]._channel.loads, 1)

    def test_the_app_defers_it_after_launch(self):
        src = open("0.2.18.1.py", encoding="utf-8").read()
        self.assertIn('load_from_list(self.settings.get("soundboard_pads", []), preload=False)', src)
        self.assertIn("QTimer.singleShot(2000, self.soundboard_strip.preload_all)", src)


if __name__ == "__main__":
    unittest.main()
