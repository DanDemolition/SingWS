"""The stall-stack dump must not be able to crash the app. 2026-11-28: three SIGSEGVs on one Mac inside faulthandler's all-threads dump (tstate_is_freed / _PyFrame_SafeGetCode)
while the main thread was blocked on a lock. On Python 3.14.5 this reproduces on every run: all_threads=True under thread churn ends in a segmentation fault; the
main-thread-only dump the app uses now survives. This test keeps the app's mode honest by running the same stress with it."""
import _test_profile  # noqa: F401
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

STRESS = textwrap.dedent('''
    import faulthandler, signal, threading, time, sys, os
    all_threads = sys.argv[1] == "all"
    faulthandler.register(signal.SIGUSR2, file=open(os.devnull, "w"), all_threads=all_threads, chain=False)
    main_ident = threading.main_thread().ident
    stop = threading.Event()
    def churn():
        def work(n):
            s = 0
            for i in range(50): s += i * n
            return s
        while not stop.is_set():
            ts = [threading.Thread(target=work, args=(i,)) for i in range(40)]
            for t in ts: t.start()
            for t in ts: t.join()
    def signaller():
        while not stop.is_set():
            signal.pthread_kill(main_ident, signal.SIGUSR2)
            time.sleep(0.002)
    for _ in range(3): threading.Thread(target=churn, daemon=True).start()
    threading.Thread(target=signaller, daemon=True).start()
    lock = threading.Lock(); lock.acquire()
    deadline = time.monotonic() + float(sys.argv[2])
    while time.monotonic() < deadline:
        lock.acquire(timeout=0.05)
    stop.set()
    print("survived")
''')


def run(mode, seconds=4):
    return subprocess.run([sys.executable, "-c", STRESS, mode, str(seconds)], capture_output=True, text=True, timeout=120)


class DumpIsSafe(unittest.TestCase):
    def test_the_apps_main_thread_only_dump_survives_thread_churn_with_the_main_thread_blocked(self):
        for _ in range(2):
            r = run("main")
            self.assertEqual(r.returncode, 0, r.stderr[-400:])
            self.assertIn("survived", r.stdout)

    @unittest.skipUnless(os.environ.get("SINGWS_SHOW_THE_HAZARD"), "set SINGWS_SHOW_THE_HAZARD=1 to watch the old all-threads dump crash (it does, on 3.14.5)")
    def test_the_old_all_threads_dump_crashes_here(self):
        self.assertNotEqual(run("all").returncode, 0)

    def test_the_app_registers_the_main_thread_only_mode(self):
        src = (Path(__file__).parent / "0.2.18.1.py").read_text(encoding="utf-8")
        self.assertIn("_faulthandler.register(_signal.SIGUSR2, file=_dump_fh, all_threads=False, chain=False)", src)


if __name__ == "__main__":
    unittest.main()
