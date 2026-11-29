"""The log pipeline cannot be flooded into the ground (2026-11-28: 2.1 GB written in three hours and 1 GB of memory growth on one Mac, every line through an UNBOUNDED
queue to one writer thread). The queue is bounded, one message template is capped per window with ONE summary line naming it, and a periodic line says which tags were busiest."""
import _test_profile  # noqa: F401
import logging
import logging.handlers
import queue
import unittest
from pathlib import Path
from unittest import mock

import test_show_critical_regressions as base

ROOT = Path(__file__).resolve().parent


class Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


class FloodGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = base.load_main_module()

    def pipeline(self, window=0.15, max_per_window=50, queue_max=20000):
        mod = self.mod
        guard = mod._LogFloodGuard()
        log_queue = queue.Queue(maxsize=queue_max)
        handler = logging.handlers.QueueHandler(log_queue)
        handler.addFilter(guard)
        handler.enqueue = mod._make_bounded_enqueue(log_queue, guard)
        sink = Capture()
        listener = logging.handlers.QueueListener(log_queue, sink)
        logger = logging.getLogger(f"flood-test-{id(guard)}")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        logger.addHandler(handler)
        patches = [mock.patch.object(mod, "_LOG_FLOOD_WINDOW_S", window), mock.patch.object(mod, "_LOG_FLOOD_MAX_PER_WINDOW", max_per_window)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        return logger, guard, log_queue, listener, sink

    def test_a_runaway_message_is_capped_and_named_once(self):
        logger, guard, q, listener, sink = self.pipeline()
        listener.start()
        for i in range(500):
            logger.info("[SPAM] the same line over and over %d", i)
        import time
        time.sleep(0.2)                                  # the window rolls over
        logger.info("[OTHER] a normal line")
        listener.stop()
        spam = [l for l in sink.lines if l.startswith("[SPAM]")]
        self.assertEqual(len(spam), 50)
        summary = [l for l in sink.lines if l.startswith("[LOG] flood guard")]
        self.assertEqual(len(summary), 1, sink.lines[-4:])
        self.assertIn("450 lines of", summary[0])
        self.assertIn("[SPAM]", summary[0])
        self.assertIn("[OTHER] a normal line", sink.lines)

    def test_different_messages_do_not_share_a_cap_and_a_normal_show_never_reaches_it(self):
        logger, guard, q, listener, sink = self.pipeline(window=10.0, max_per_window=1000)
        listener.start()
        for tag in ("[PERF-DIAG]", "[REQUEST-DIAG]", "[WIRE-SHADOW]", "[BG-AUDIO]"):
            for i in range(300):
                logger.info(tag + " line number %d", i)
        listener.stop()
        self.assertEqual(len(sink.lines), 1200)
        self.assertFalse([l for l in sink.lines if l.startswith("[LOG]")])

    def test_the_queue_is_bounded_and_a_full_queue_drops_and_counts_instead_of_growing(self):
        logger, guard, q, listener, sink = self.pipeline(window=0.1, max_per_window=10 ** 9, queue_max=100)
        for i in range(1000):                            # no listener running: nothing drains
            logger.info("[FILL] distinct message %d", i)
        self.assertLessEqual(q.qsize(), 100)
        self.assertGreaterEqual(guard._dropped, 900)
        import time
        time.sleep(0.15)
        listener.start()
        logger.info("[AFTER] the window rolled")
        listener.stop()
        self.assertTrue([l for l in sink.lines if l.startswith("[LOG] the log queue was full")], sink.lines[-3:])

    def test_the_volume_line_names_the_busiest_tags_only_when_volume_is_high(self):
        mod = self.mod
        logger, guard, q, listener, sink = self.pipeline(window=100.0, max_per_window=10 ** 9)
        with mock.patch.object(mod, "_LOG_VOLUME_EVERY_S", 0.2), mock.patch.object(mod, "_LOG_VOLUME_MIN_LINES", 300):
            listener.start()
            for i in range(400):
                logger.info("[LOUD] message %d", i)
            for i in range(50):
                logger.info("[QUIET] message %d", i)
            import time
            time.sleep(0.25)
            logger.info("[LOUD] one more")
            listener.stop()
        volume = [l for l in sink.lines if l.startswith("[LOG-VOLUME]")]
        self.assertEqual(len(volume), 1, sink.lines[-3:])
        self.assertIn("[LOUD]=401", volume[0])          # 400 plus the line that closed the stretch
        self.assertIn("[QUIET]=50", volume[0])

    def test_a_quiet_stretch_writes_no_volume_line(self):
        mod = self.mod
        logger, guard, q, listener, sink = self.pipeline(window=100.0, max_per_window=10 ** 9)
        with mock.patch.object(mod, "_LOG_VOLUME_EVERY_S", 0.1):
            listener.start()
            for i in range(20):
                logger.info("[LOUD] message %d", i)
            import time
            time.sleep(0.15)
            logger.info("[LOUD] one more")
            listener.stop()
        self.assertFalse([l for l in sink.lines if l.startswith("[LOG-VOLUME]")])

    def test_the_app_wires_the_guard_and_a_bounded_queue_into_its_logging(self):
        src = (ROOT / "0.2.18.1.py").read_text(encoding="utf-8")
        setup = src[src.index("def setup_logging():"):src.index("# Initialize logging")]
        self.assertIn("log_queue = queue.Queue(maxsize=_LOG_QUEUE_MAX)", setup)
        self.assertNotIn("SimpleQueue", setup)
        self.assertIn("queue_handler.addFilter(_flood_guard)", setup)
        self.assertIn("_make_bounded_enqueue(log_queue, _flood_guard)", setup)
        self.assertIn("logging.handlers.QueueHandler", setup)
        self.assertIn("logging.handlers.QueueListener", setup)


if __name__ == "__main__":
    unittest.main()
