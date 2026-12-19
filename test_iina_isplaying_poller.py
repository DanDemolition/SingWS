"""isPlaying must not block the GUI thread: a background poller supplies a fresh answer, and a command makes the cache untrusted."""
import threading, time, unittest
from unittest import mock
import mpv_playback_iina as m


class FakeLib:
    def __init__(self, delay=0.0):
        self.state, self.delay, self.calls, self.threads, self.destroyed = 1, delay, 0, [], False
    def singws_bridge_is_playing(self, h):
        assert not self.destroyed, "polled a destroyed handle"
        self.calls += 1; self.threads.append(threading.current_thread().name); time.sleep(self.delay); return self.state
    def singws_bridge_destroy(self, h): self.destroyed = True
    def singws_bridge_play(self, h): self.state = 1
    def singws_bridge_pause(self, h): self.state = 0


_MADE = []


def stop_all_pollers():
    """Each test leaves a poller thread polling its FakeLib every 150 ms for as long as the process lives (the plugin stays 'loaded'). Those leaked threads were
    still running when test_rotation_rail_scroll segfaulted in the full suite (2026-12-19), so end them: a destroyed FakeLib makes its poll loop return."""
    while _MADE:
        p = _MADE.pop()
        try:
            p.api.lib.destroyed = True
            p._loaded = False
            t = p._poller
            if t is not None:
                t.join(2.0)
        except Exception:
            pass


def make(lib):
    p = m.MpvPlaybackPlugin.__new__(m.MpvPlaybackPlugin)
    _MADE.append(p)
    p.api = mock.Mock(lib=lib); p.log = lambda *_: None
    p._handle = object(); p._loaded = True
    p._lock = threading.RLock(); p._poll_lock = threading.Lock(); p._playing_cache = None; p._cmd_time = 0.0; p._poller = None
    return p


class PollerTests(unittest.TestCase):
    def tearDown(self):
        stop_all_pollers()

    def test_gui_thread_uses_fresh_cache_not_the_slow_call(self):
        lib = FakeLib(delay=0.2); p = make(lib)
        p.isPlaying()                         # first call: direct (no cache yet), starts the poller
        time.sleep(0.7)                       # poller fills the cache (each call takes 0.2 s)
        before = lib.calls; t0 = time.perf_counter()
        for _ in range(20): self.assertTrue(p.isPlaying())
        self.assertLess(time.perf_counter() - t0, 0.1)    # served from cache, never blocked on the 0.2 s native call
        self.assertNotIn(threading.current_thread().name, lib.threads[before:])   # only the poller touched the native call

    def test_command_makes_cache_stale(self):
        lib = FakeLib(); p = make(lib)
        p.isPlaying(); time.sleep(0.5)
        self.assertTrue(p.isPlaying())
        lib.state = 0; p.pauseMedia()
        self.assertFalse(p.isPlaying())       # direct read right after the command, not the cached True

    def test_destroy_waits_for_poller_and_clears_cache(self):
        lib = FakeLib(delay=0.1); p = make(lib)
        p.isPlaying(); time.sleep(0.4)
        p._destroy_bridge()
        self.assertTrue(lib.destroyed); self.assertIsNone(p._handle); self.assertIsNone(p._playing_cache)
        time.sleep(0.5)                       # the poller must not touch the destroyed handle (FakeLib asserts)
        self.assertFalse(p.isPlaying())


if __name__ == "__main__":
    unittest.main()
