"""Fixes from the 2026-11-29 Intel show: freezes found in the stall stacks, and the per-song malloc probe."""
import re
import sys
import unittest
from pathlib import Path

SRC = (Path(__file__).parent / "0.2.18.1.py").read_text(encoding="utf-8")


class FreezeFixTests(unittest.TestCase):
    def test_turbo_cache_flush_runs_off_the_gui_thread(self):
        block = SRC[SRC.index("def _on_worker_finished(index, analyzed, subtotal):"):]
        block = block[:block.index("self._analyze_running = False")]
        self.assertIn("threading.Thread(target=_final_turbo_flush", block)
        self.assertNotIn("\n                _loudness_save_cache()", block)

    def test_terminal_rows_always_run_the_queue_removal(self):
        # An id check against the ids read at the start of the poll skipped removals the queue model (Rust) still performs: keep the full scan.
        self.assertNotIn("if request_id in local_remote_ids:\n                    removed_count", SRC)

    def test_native_window_ordering_is_timed(self):
        body = SRC[SRC.index("def _order_surface_above_output(self, host):"):]
        body = body[:body.index("def sync_surface_geometry")]
        self.assertIn("native window ordering took", body)

    def test_stall_stack_file_cap_is_one_megabyte(self):
        self.assertRegex(SRC, r"STALL_STACK_FILE_MAX_BYTES = 1 \* 1024 \* 1024")

    def test_malloc_probe_returns_numbers_on_macos(self):
        m = re.search(r"def _malloc_in_use\(\):.*?\n\n\n", SRC, re.S)
        ns = {"sys": sys}
        exec(m.group(0), ns)
        r = ns["_malloc_in_use"]()
        if sys.platform == "darwin":
            self.assertIsNotNone(r)
            self.assertGreater(r[0], 0)
        else:
            self.assertIsNone(r)

    def test_song_memory_line_carries_malloc_numbers(self):
        self.assertIn("malloc_mb=", SRC)


if __name__ == "__main__":
    unittest.main()
