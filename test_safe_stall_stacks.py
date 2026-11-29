"""Stall stacks are written by faulthandler's signal handler running on the main thread, never by walking the main thread's frames from the watchdog thread
(that crashed the app on 2026-08-09). A real watchdog is installed in a child process, the GUI thread is blocked, and the dump file is read back."""
import _test_profile  # noqa: F401  (isolate SINGWS_HOME)
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT / "0.2.18.1.py").read_text(encoding="utf-8")

CHILD = textwrap.dedent('''
    import importlib.util, os, sys, time
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["SINGWS_SKIP_GSTREAMER_INIT_FOR_TESTS"] = "1"
    spec = importlib.util.spec_from_file_location("singws_stall_child", "0.2.18.1.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    from PyQt6.QtWidgets import QApplication, QWidget
    app = QApplication.instance() or QApplication(sys.argv)
    lines = []
    mod._diag = lambda text, *a, **k: lines.append(str(text))
    if os.environ.get("KEEP_QUIET") != "1":
        mod.STALL_STACK_QUIET_AFTER_LAUNCH_S = 0.0          # the first-minute quiet period would hide the dump this test looks for
    if os.environ.get("PRE_MARKER") == "1":
        mod.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        (mod.LOGS_DIR / mod.STALL_STACK_MARKER_NAME).write_text("7")      # the last run "died while dumping"
    if os.environ.get("WORKER") == "1":
        import threading
        stop = threading.Event()
        def idle_worker_function_for_the_test():
            stop.wait(30)
        threading.Thread(target=idle_worker_function_for_the_test, name="the-test-worker", daemon=True).start()
    owner = QWidget()
    owner.settings = {"performance_debug_enabled": True, "stall_stack_capture": %(capture)s, "stall_stack_capture_tenant_off": not %(capture)s, "stall_system_snapshot": False, "stall_event_attribution": False}
    mod._install_main_thread_watchdog(owner, threshold_ms=150)
    t0 = time.monotonic()
    while time.monotonic() - t0 < 0.6:
        app.processEvents(); time.sleep(0.01)
    def blocked_in_this_function_for_the_test():
        time.sleep(1.0)
    blocked_in_this_function_for_the_test()
    t0 = time.monotonic()
    while time.monotonic() - t0 < 0.6:
        app.processEvents(); time.sleep(0.01)
    owner._mt_watch_stop = True
    print("\\n".join(lines))
    print("SETTINGS tenant_off=%%s capture=%%s" %% (owner.settings.get("stall_stack_capture_tenant_off"), owner.settings.get("stall_stack_capture")))
''')


class SafeStallStacks(unittest.TestCase):
    def run_child(self, capture, **extra_env):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, SINGWS_HOME=home, QT_QPA_PLATFORM="offscreen", SINGWS_SKIP_GSTREAMER_INIT_FOR_TESTS="1", **extra_env)
            out = subprocess.run([sys.executable, "-c", CHILD % {"capture": "True" if capture else "False"}], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
            dump = Path(home) / "logs" / "singws_stall_stacks.log"
            self.marker_left = (Path(home) / "logs" / ".stall_dump_inflight").exists()
            return out, (dump.read_text(encoding="utf-8", errors="replace") if dump.exists() else "")

    def test_a_blocked_gui_thread_gets_its_own_stack_in_the_dump_file(self):
        out, dump = self.run_child(True)
        self.assertEqual(out.returncode, 0, out.stderr[-600:])
        self.assertIn("GUI thread blocked", out.stdout)
        self.assertRegex(out.stdout, r"main-thread stack written to singws_stall_stacks\.log as dump #1")
        self.assertIn("stall dump #1", dump)
        self.assertIn("blocked_in_this_function_for_the_test", dump)
        self.assertRegex(dump, r"Stack \(most recent call first\):")                   # the frozen thread only (all_threads=False prints no thread id)

    def test_the_dump_holds_only_the_frozen_main_thread_never_another_threads_frames(self):
        # 2026-11-28: faulthandler walking ALL threads from the signal handler crashed the app three times on one Mac (tstate_is_freed / _PyFrame_SafeGetCode)
        out, dump = self.run_child(True, WORKER="1")
        self.assertEqual(out.returncode, 0, out.stderr[-600:])
        self.assertIn("blocked_in_this_function_for_the_test", dump)
        self.assertNotIn("idle_worker_function_for_the_test", dump)          # the worker's frame is not walked
        self.assertIn("the-test-worker", dump)                                 # but its NAME is listed (a GIL-protected read that touches no frames)
        self.assertEqual(len(re.findall(r"^Thread 0x", dump, re.M)), 0, dump[:600])
        body = SOURCE[SOURCE.index("def _install_main_thread_watchdog"):SOURCE.index("# Settings defaults")]
        self.assertIn("_faulthandler.register(_signal.SIGUSR2, file=_dump_fh, all_threads=False, chain=False)", body)
        self.assertNotIn("all_threads=True, chain", body)

    def test_no_dump_is_written_in_the_first_minute_after_launch(self):
        out, dump = self.run_child(True, KEEP_QUIET="1")
        self.assertEqual(out.returncode, 0, out.stderr[-600:])
        self.assertIn("GUI thread blocked", out.stdout)
        self.assertIn("the first minute after launch", out.stdout)
        self.assertNotIn("stall dump #", dump)

    def test_the_in_flight_marker_is_gone_after_a_dump(self):
        out, dump = self.run_child(True)
        self.assertIn("stall dump #1", dump)
        self.assertFalse(self.marker_left)

    def test_a_run_that_died_while_dumping_switches_capture_off_by_itself_next_launch(self):
        out, dump = self.run_child(True, PRE_MARKER="1")
        self.assertEqual(out.returncode, 0, out.stderr[-600:])
        self.assertIn("the last run ended while a stack dump was being written: stack capture is now switched off", out.stdout)
        self.assertIn("SETTINGS tenant_off=True capture=False", out.stdout)
        self.assertNotIn("stall dump #", dump)                               # and nothing is dumped this run
        self.assertFalse(self.marker_left)

    def test_with_the_setting_off_nothing_is_dumped_and_the_app_survives(self):
        out, dump = self.run_child(False)
        self.assertEqual(out.returncode, 0, out.stderr[-600:])
        self.assertIn("stack capture off", out.stdout)
        self.assertNotIn("stall dump #", dump)

    def test_the_old_cross_thread_frame_walk_is_gone(self):
        start = SOURCE.index("def _install_main_thread_watchdog")
        end = SOURCE.index("# Settings defaults", start)
        body = SOURCE[start:end]
        self.assertNotIn("_current_frames", body)
        self.assertNotIn("format_stack", body)
        self.assertIn("faulthandler.register", body)
        self.assertIn("pthread_kill(main_ident", body)

    def test_the_signal_is_only_sent_after_the_handler_is_registered(self):
        start = SOURCE.index("def _request_stall_dump")
        body = SOURCE[start:start + 4000]
        self.assertLess(body.index('if not stall_dump["ready"]'), body.index("pthread_kill"))

    def test_capture_defaults_off_and_a_one_time_migration_turns_it_off_for_old_profiles(self):
        # 2026-10-30 23:09: the all-thread faulthandler dump was cut off mid-write and the app died. Opt-in only.
        self.assertIn('"stall_stack_capture": False,', SOURCE)
        migration = SOURCE[SOURCE.index('if not bool(self.settings.get("stall_stack_capture_off_migrated", False))'):]
        self.assertIn('self.settings["stall_stack_capture"] = False', migration[:700])
        self.assertIn('self.settings["stall_stack_capture_off_migrated"] = True', migration[:700])
        old = SOURCE[SOURCE.index('if not bool(self.settings.get("show_safe_stall_diagnostics_migrated", False))'):][:900]
        self.assertNotIn('self.settings["stall_stack_capture"] = False', old)


if __name__ == "__main__":
    unittest.main()


class StackCaptureDefault(unittest.TestCase):
    """Operator-approved 2026-11-22: stall stacks are on for every tenant unless stall_stack_capture_tenant_off is set, and the show zip script carries the file."""

    def test_capture_is_on_for_any_tenant_and_the_opt_out_stays(self):
        src = SOURCE[SOURCE.index("def _stack_capture_enabled"):][:1400]
        self.assertIn('stall_stack_capture_tenant_off', src)
        self.assertNotIn('in {"kwj"}', src)
        self.assertIn("return True", src)

    def test_the_after_show_zip_takes_the_stacks_and_the_display_log(self):
        for path in ("tools/intel/after_show.sh", "tools/intel_kit/after_show.sh"):
            text = open(path, encoding="utf-8").read()
            self.assertIn('-name "singws_*.log*"', text)           # includes singws_stall_stacks.log
            self.assertIn("karafun_display_stderr.log", text)
