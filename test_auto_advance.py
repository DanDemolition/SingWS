"""2026-12-24 rehearsal: "Auto-play the next song when one ends" never advanced after a normal end, only after the silent-tail skip."""
import _test_profile  # noqa: F401
import unittest
from unittest import mock

from test_recent_regressions import load_main_module, make_app

WAITING = [{"name": "Two", "songs": [{"path": "/x.cdg"}]}]


class AutoAdvanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_main_module()

    def decide(self, trigger="eos", early=False, on=True, queue=WAITING):
        app = make_app(self.m)
        app.settings["karaoke_auto_advance"] = on
        app.queue = queue
        return app._auto_advance_after_end(trigger, early)

    def test_a_normal_end_advances_only_when_the_setting_is_on(self):
        self.assertTrue(self.decide())
        self.assertFalse(self.decide(on=False))

    def test_an_error_end_does_not_advance(self):
        self.assertFalse(self.decide(trigger="error"))

    def test_nobody_waiting_keeps_the_background_music(self):
        for queue in ([], [{"name": "One", "songs": []}], [{"name": "S", "skipped": True, "songs": [{"path": "/x"}]}]):
            self.assertFalse(self.decide(queue=queue))
            self.assertFalse(self.decide(queue=queue, early=True))

    def test_the_song_end_handler_uses_the_rule(self):
        import inspect
        source = inspect.getsource(self.m.KaraokeApp._handle_media_end_safe)
        self.assertIn("early_auto_advance = self._auto_advance_after_end(trigger, early_auto_advance)", source)


if __name__ == "__main__":
    unittest.main()
