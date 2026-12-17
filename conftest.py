"""pytest session setup.

Records the REAL PyQt `QTimer.singleShot` before any test module can replace it. Some older tests (test_bgm_master.py) overwrite the shared
class attribute with a recorder and never restore it, and a few later tests (test_karafun_lifecycle.py) only pass because real timers never fire.
Tests that genuinely need a working timer take the real one from here for their own duration (see test_bgm_stop_fade.py)."""
from PyQt6.QtCore import QTimer

REAL_SINGLE_SHOT = QTimer.singleShot


# Queued slot calls a test leaves behind target objects that are gone by the time a later test pumps events: the whole run segfaulted there
# now and then (2026-12-17). Drop them after every test.
import sys  # noqa: E402

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _drop_leftover_queued_calls():
    yield
    core = sys.modules.get("PyQt6.QtCore")
    if core is not None and core.QCoreApplication.instance() is not None:
        core.QCoreApplication.removePostedEvents(None, core.QEvent.Type.MetaCall.value)
