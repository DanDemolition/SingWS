"""The external-drive keepalive: a sleeping USB drive froze James's GUI for 5-7 s at song start (2026-11-13), so a thread reads a few KB from every external
library volume every 25 s (uncached), and says so when a read was slow."""
import _test_profile  # noqa: F401  (isolate SINGWS_HOME before the app is loaded)
import importlib.util
import os
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock

os.environ.setdefault("SINGWS_SKIP_GSTREAMER_INIT_FOR_TESTS", "1")


def load_main_module():
    spec = importlib.util.spec_from_file_location("singws_main_keepalive", "0.2.18.1.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


M = load_main_module()


class VolumeRoot(unittest.TestCase):
    def test_only_external_volumes_count(self):
        self.assertEqual(M._volume_root("/Volumes/Transcend/KARAOKE LIBRARY/KV/song.cdg"), "/Volumes/Transcend")
        self.assertEqual(M._volume_root("/Volumes/Transcend/song.cdg"), "/Volumes/Transcend")
        self.assertEqual(M._volume_root("/Users/daniel/Music/song.cdg"), "")
        self.assertEqual(M._volume_root("/Volumes/Transcend"), "")
        self.assertEqual(M._volume_root(""), "")
        self.assertEqual(M._volume_root(None), "")


class Reads(unittest.TestCase):
    def test_a_small_read_returns_its_time_and_a_missing_file_raises(self):
        with tempfile.NamedTemporaryFile(delete=False) as fh:
            fh.write(os.urandom(100_000)); path = fh.name
        try:
            self.assertGreaterEqual(M._drive_keepalive_read(path), 0.0)
            with tempfile.NamedTemporaryFile(delete=False) as tiny:
                tiny.write(b"abc"); small = tiny.name
            self.assertGreaterEqual(M._drive_keepalive_read(small), 0.0)     # a file smaller than one block
            os.unlink(small)
        finally:
            os.unlink(path)
        with self.assertRaises(OSError):
            M._drive_keepalive_read(path)


class Loop(unittest.TestCase):
    def run_loop(self, candidates, reader, seconds=0.5, interval=0.05):
        stop = threading.Event()
        logs = []
        with unittest.mock.patch.object(M, "_drive_keepalive_read", reader):
            thread = threading.Thread(target=M._drive_keepalive_loop, args=(stop, candidates, interval, logs.append), daemon=True)
            thread.start()
            time.sleep(seconds)
            stop.set(); thread.join(2)
        self.assertFalse(thread.is_alive())
        return logs

    def test_it_reads_every_volume_repeatedly_and_stays_quiet_when_the_drive_answers_fast(self):
        seen = []
        logs = self.run_loop(lambda: {"/Volumes/A": "/Volumes/A/x.cdg", "/Volumes/B": "/Volumes/B/y.cdg"}, lambda p: (seen.append(p), 3.0)[1])
        self.assertIn("/Volumes/A/x.cdg", seen)
        self.assertIn("/Volumes/B/y.cdg", seen)
        self.assertGreater(seen.count("/Volumes/A/x.cdg"), 2)
        self.assertEqual(logs, [])

    def test_a_slow_answer_is_logged_as_the_drive_waking_up(self):
        logs = self.run_loop(lambda: {"/Volumes/A": "/Volumes/A/x.cdg"}, lambda p: 4200.0)
        self.assertTrue(logs and "/Volumes/A" in logs[0] and "asleep" in logs[0] and "4200" in logs[0])

    def test_an_unplugged_drive_is_dropped_and_the_loop_keeps_running(self):
        calls = {"n": 0}
        def reader(path):
            calls["n"] += 1
            raise OSError("gone")
        self.run_loop(lambda: {"/Volumes/A": "/Volumes/A/x.cdg"}, reader, seconds=0.4)
        self.assertGreater(calls["n"], 1)       # it asks the candidates again and tries a new file

    def test_a_failing_candidate_lookup_never_ends_the_thread(self):
        def boom():
            raise RuntimeError("tracks changing")
        self.run_loop(boom, lambda p: 1.0, seconds=0.3)


class Wiring(unittest.TestCase):
    def test_it_is_on_by_default_and_started_after_launch(self):
        self.assertTrue(M.DEFAULTS["keep_library_drives_awake"])
        self.assertEqual(M.DEFAULTS["drive_keepalive_seconds"], 8)
        src = open("0.2.18.1.py", encoding="utf-8").read()
        self.assertIn("QTimer.singleShot(12000, self._start_drive_keepalive)", src)

    def test_candidates_pick_one_track_per_external_volume(self):
        class App:
            tracks = [{"path": "/Users/d/a.cdg"}, {"path": "/Volumes/T/KV/a.cdg"}, {"path": "/Volumes/T/KV/b.cdg"}, {"path": "/Volumes/U/c.cdg"}, "junk"]
        found = M.KaraokeApp._drive_keepalive_candidates(App())
        self.assertEqual(found, {"/Volumes/T": "/Volumes/T/KV/a.cdg", "/Volumes/U": "/Volumes/U/c.cdg"})


if __name__ == "__main__":
    import unittest.mock
    unittest.main()


class PresentPathCacheTests(unittest.TestCase):
    """A hung drive made the main thread wait 10 s in os.path.exists at song start (2026-12-18) while the prewarm worker already had the file open."""

    def setUp(self):
        M._PRESENT_PATHS.clear()

    def test_a_path_a_worker_opened_is_answered_without_touching_the_disk(self):
        M._note_path_present("/Volumes/Gone/song.cdg")
        with unittest.mock.patch.object(M.os.path, "exists", side_effect=AssertionError("must not touch the disk")):
            self.assertTrue(M._path_exists_cached("/Volumes/Gone/song.cdg"))

    def test_an_unknown_path_is_really_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.cdg")
            self.assertFalse(M._path_exists_cached(p))
            open(p, "wb").close()
            self.assertTrue(M._path_exists_cached(p))

    def test_the_answer_expires_after_the_ttl(self):
        M._note_path_present("/x/y.mp3")
        M._PRESENT_PATHS["/x/y.mp3"] -= M._PRESENT_TTL_S + 1
        self.assertFalse(M._path_exists_cached("/x/y.mp3"))

    def test_prewarm_records_the_files_it_opened(self):
        with tempfile.TemporaryDirectory() as d:
            cdg, mp3 = os.path.join(d, "s.cdg"), os.path.join(d, "s.mp3")
            for p in (cdg, mp3):
                with open(p, "wb") as fh:
                    fh.write(b"x" * 100)
            M._prewarm_read_file(cdg)
            self.assertIn(cdg, M._PRESENT_PATHS)
            self.assertIn(mp3, M._PRESENT_PATHS)

    def test_the_cache_stays_small(self):
        for i in range(200):
            M._note_path_present(f"/p/{i}")
        self.assertLessEqual(len(M._PRESENT_PATHS), 64)


class DriveGateTests(unittest.TestCase):
    """A hung drive froze the screen for 10 s at song start (2026-12-18). If no worker has read the song's files lately, the start waits for a worker."""

    def setUp(self):
        M._WARM_PATHS.clear()

    def test_a_song_nobody_has_read_needs_the_gate_and_a_read_one_does_not(self):
        self.assertTrue(M._drive_gate_needed("/Volumes/T/a.cdg"))
        M._note_path_warm("/Volumes/T/a.cdg")
        self.assertTrue(M._drive_gate_needed("/Volumes/T/a.cdg"))   # its mp3 is still cold
        M._note_path_warm("/Volumes/T/a.mp3")
        self.assertFalse(M._drive_gate_needed("/Volumes/T/a.cdg"))

    def test_zips_and_relative_paths_never_gate(self):
        self.assertFalse(M._drive_gate_needed("/Volumes/T/a.zip"))
        self.assertFalse(M._drive_gate_needed("a.cdg"))
        self.assertFalse(M._drive_gate_needed(""))

    def test_the_warm_answer_expires(self):
        M._note_path_warm("/x/y.mp4")
        M._WARM_PATHS["/x/y.mp4"] -= M._WARM_TTL_S + 1
        self.assertTrue(M._drive_gate_needed("/x/y.mp4"))

    def test_the_worker_reads_the_files_marks_them_warm_and_reports_done(self):
        with tempfile.TemporaryDirectory() as d:
            cdg, mp3 = os.path.join(d, "s.cdg"), os.path.join(d, "s.mp3")
            for p in (cdg, mp3):
                with open(p, "wb") as fh:
                    fh.write(b"x" * 100)
            st = M._drive_gate_begin(cdg)
            self.assertTrue(st.done.wait(5))
            self.assertTrue(st.ok)
            self.assertFalse(M._drive_gate_needed(cdg))

    def test_a_missing_file_still_finishes_but_is_not_ok_or_warm(self):
        st = M._drive_gate_begin("/nonexistent-dir/none.mp4")
        self.assertTrue(st.done.wait(5))
        self.assertFalse(st.ok)
        self.assertTrue(M._drive_gate_needed("/nonexistent-dir/none.mp4"))

    def _fake_app(self):
        app = unittest.mock.MagicMock()
        app._mp3g_prepare_then_play_next = "/x/s.cdg"
        app._next_in_progress = True
        app._drive_gate_text = "Waiting"
        app.settings = {}
        return app

    def test_the_poll_resumes_the_start_once_the_worker_is_done(self):
        app = self._fake_app()
        st = M._DriveRead(); st.ok = True; st.done.set()
        with unittest.mock.patch.object(M.QTimer, "singleShot") as ss:
            M.KaraokeApp._drive_gate_poll(app, st, "/x/s.cdg", time.monotonic() + 30)
        self.assertEqual(app._mp3g_prepare_then_play_next, "")
        self.assertFalse(app._next_in_progress)
        self.assertEqual(app._drive_gate_pass, "/x/s.cdg")
        ss.assert_called_once()
        ss.call_args[0][1]()
        app.play_next_file.assert_called_once_with(skip_confirmation=True, command_source="drive_resume")

    def test_the_poll_keeps_waiting_without_blocking(self):
        app = self._fake_app()
        st = M._DriveRead()
        with unittest.mock.patch.object(M.QTimer, "singleShot") as ss:
            M.KaraokeApp._drive_gate_poll(app, st, "/x/s.cdg", time.monotonic() + 30)
        self.assertEqual(ss.call_args[0][0], 150)
        app.play_next_file.assert_not_called()
        self.assertEqual(app._mp3g_prepare_then_play_next, "/x/s.cdg")

    def test_the_poll_gives_up_after_the_deadline_and_releases_play(self):
        app = self._fake_app()
        st = M._DriveRead()
        with unittest.mock.patch.object(M.QMessageBox, "warning") as warn:
            M.KaraokeApp._drive_gate_poll(app, st, "/x/s.cdg", time.monotonic() - 1)
        warn.assert_called_once()
        self.assertEqual(app._mp3g_prepare_then_play_next, "")
        self.assertFalse(app._next_in_progress)
        app._set_play_control_starting.assert_called_with(False)
        app.play_next_file.assert_not_called()

    def test_the_resume_pass_skips_the_gate_once_and_the_setting_turns_it_off(self):
        app = self._fake_app()
        app._drive_gate_pass = "/x/s.cdg"
        self.assertFalse(M.KaraokeApp._drive_gate_applies(app, "/x/s.cdg"))
        self.assertEqual(app._drive_gate_pass, "")
        self.assertTrue(M.KaraokeApp._drive_gate_applies(app, "/x/s.cdg"))
        app.settings = {"drive_ready_gate": False}
        self.assertFalse(M.KaraokeApp._drive_gate_applies(app, "/x/s.cdg"))
