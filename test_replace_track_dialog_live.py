"""Opens the real Replace Track window and picks a .cdg song. Source-reading tests missed a lookup that looped for ever (1.0.4.2 to 1.0.5.1)."""
import os
import tempfile
import time
import unittest

import _test_profile  # noqa: F401
from PyQt6.QtWidgets import QApplication, QDialog, QListWidget, QWidget

from tools.queue_event_replay import load_app_module


class ReplaceWithACdgSong(unittest.TestCase):
    def test_picking_it_looks_for_the_mp3_once_and_replaces(self):
        q = QApplication.instance() or QApplication([])
        app = load_app_module()
        cls = app.KaraokeApp
        folder = tempfile.mkdtemp()
        for name in ("a.cdg", "a.mp3"):
            open(os.path.join(folder, name), "w").close()
        track = {"artist": "Abba", "title": "Fernando", "path": os.path.join(folder, "a.cdg")}
        calls = []

        class Host(QWidget):
            settings = {}
            _row_left_role, _row_right_role, _row_disc_role = 300, 301, 302
            queue = [{"name": "A", "songs": [{"artist": "Abba", "title": "Fernando", "path": "/old.mp4"}]}]

            def _build_search_row_text(self, t):
                return ("x", "", "x", "")

            def _effective_search_debounce_ms(self):
                return 60000

            def _find_track_by_path_ci(self, path):
                return dict(track)

            def _version_prefs(self):
                import song_version_prefs
                prefs = song_version_prefs.VersionPreferences(os.path.join(folder, "p.json"))
                prefs.set([("Abba", "Fernando")], track["path"])
                return prefs

            def save_settings(self):
                pass

            def _replace_queue_song_with_track(self, *a, **k):
                calls.append("replaced")
                return True

            def __getattr__(self, name):
                f = getattr(cls, name)
                return f.__get__(self) if hasattr(f, "__get__") else f

        real_exec, real_run = QDialog.exec, app._Mp3PairRelay.run

        def pick_first_row(dlg):
            rows = dlg.findChild(QListWidget)
            rows.setCurrentRow(0)
            rows.itemDoubleClicked.emit(rows.item(0))
            end = time.time() + 2
            while time.time() < end and "replaced" not in calls:
                q.processEvents()
                time.sleep(0.01)
            return 0

        def counted(relay, path):
            calls.append("lookup")
            real_run(relay, path)

        QDialog.exec, app._Mp3PairRelay.run = pick_first_row, counted
        try:
            cls.open_replace_track_dialog(Host(), 0, 0)
        finally:
            QDialog.exec, app._Mp3PairRelay.run = real_exec, real_run
        self.assertEqual(calls, ["lookup", "replaced"])


if __name__ == "__main__":
    unittest.main()
