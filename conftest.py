"""pytest session setup.

Records the REAL PyQt `QTimer.singleShot` before any test module can replace it. Some older tests (test_bgm_master.py) overwrite the shared
class attribute with a recorder and never restore it, and a few later tests (test_karafun_lifecycle.py) only pass because real timers never fire.
Tests that genuinely need a working timer take the real one from here for their own duration (see test_bgm_stop_fade.py)."""
from PyQt6.QtCore import QTimer

REAL_SINGLE_SHOT = QTimer.singleShot


# The cyclic garbage collector is switched off for the test session (2026-12-19). Several test files load a copy of the app module and connect Qt slots/timers from it;
# when the collector frees such a module or object while the slot is still queued, the next processEvents() calls a dead Python function and the whole run dies with
# EXC_BAD_ACCESS at 0x20 in PyQtSlot::call (test_rotation_rail_scroll, then test_replace_track_mp3_pair when the collection moved: the file that crashes is only the one
# running when the collector fires). The same 39 files passed twice with the collector off and crashed with it on; collecting at file boundaries only moved the crash.
# The app itself is unaffected: it loads one module for its whole life. Reference counting still frees everything that is not in a cycle.
import gc

gc.disable()
