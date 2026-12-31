"""`history.delete_song` and `history.queue_song` from the new window."""
import _test_profile  # noqa: F401  (isolate SINGWS_HOME)
import importlib.util
import tempfile
import types
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("singws_app_history", Path(__file__).with_name("0.2.18.1.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class HistoryDeleteAndQueueTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = str(Path(folder.name) / "song.mp4")
        Path(path).write_bytes(b"x")
        self.path, self.added, self.saved, self.tombstones = path, [], [], []
        app = self.app = types.SimpleNamespace(
            karaoke_playing=False, queue=[],
            singer_history={"singers": {"ann": {"name": "Ann", "songs": {"k": {"artist": "Queen", "title": "Radio Ga Ga", "last_key": 2, "last_tempo_percent": 104}}}}},
        )
        app._resolve_history_song_track = lambda song, name: {"path": path}
        app._karafun_track_from_history_song = lambda song: None
        app._is_rotation_locked = lambda: False
        app._capitalize_singer_name = lambda n: n
        app._parse_duet_singer = lambda n: (n, "")
        app._duet_participants_from_display = lambda p, d: [p]
        app._queue_limit_name_key = str.lower
        app._check_queue_song_limit = lambda *a, **k: (True, "")
        app._live_song_counts_by_singer = dict
        app._add_song_to_queue = lambda name, data, **k: self.added.append((name, data)) or True
        app._schedule_save_data = lambda ms: None
        app._history_edit_backup = lambda reason: True
        app._record_singer_history_song_tombstone = lambda s, k, song: self.tombstones.append((s, k))
        app._commit_singer_history_change = self.saved.append
        app._waiting_for_add_song_data_from_track = types.MethodType(m.KaraokeApp._waiting_for_add_song_data_from_track, app)
        for name in ("_begin_undoable_action", "_commit_undoable_action"):
            self.addCleanup(setattr, m.KaraokeApp, name, getattr(m.KaraokeApp, name))
        m.KaraokeApp._begin_undoable_action = lambda *a: None
        m.KaraokeApp._commit_undoable_action = lambda *a: None

    def run_command(self, action, **args):
        return m.KaraokeApp.shell_history_delete_or_queue(self.app, action, {"singer_key": "ann", "song_key": "k", **args})

    def test_queue_keeps_the_last_key_and_tempo(self):
        self.assertEqual(self.run_command("history.queue_song", singer="Bo"), (True, "added"))
        self.assertEqual(self.added, [("Bo", (self.path, 2, 104))])
        self.assertEqual(self.saved, [], "the history itself is not changed")

    def test_queue_refuses_without_adding(self):
        self.assertEqual(self.run_command("history.queue_song", singer=" "), (False, "bad_singer"))
        self.app._resolve_history_song_track = lambda song, name: None
        self.assertEqual(self.run_command("history.queue_song", singer="Bo"), (False, "history_no_match"))
        self.app._resolve_history_song_track = lambda song, name: {"path": self.path + ".gone"}
        self.assertEqual(self.run_command("history.queue_song", singer="Bo"), (False, "file_missing"))
        self.assertEqual(self.added, [])

    def test_delete_removes_the_song_and_leaves_a_tombstone(self):
        self.assertEqual(self.run_command("history.delete_song"), (True, "history_song_deleted"))
        self.assertEqual(self.app.singer_history["singers"]["ann"]["songs"], {})
        self.assertEqual((self.tombstones, self.saved), ([("ann", "k")], ["history_song_delete"]))
        self.assertEqual(self.run_command("history.delete_song"), (False, "unknown_history_song"))

    def test_delete_is_refused_while_a_song_plays_or_without_a_backup(self):
        self.app.karaoke_playing = True
        self.assertEqual(self.run_command("history.delete_song"), (False, "playback_active"))
        self.app.karaoke_playing = False
        self.app._history_edit_backup = lambda reason: False
        self.assertEqual(self.run_command("history.delete_song"), (False, "backup_failed"))
        self.assertIn("k", self.app.singer_history["singers"]["ann"]["songs"])


if __name__ == "__main__":
    unittest.main()
