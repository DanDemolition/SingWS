"""Open every host window and right-click menu in the real app, off-screen, and press what is in them. Prints one JSON line.
Run by test_every_window_opens.py. Catches hangs (the watchdog exits with the stack) and uncaught exceptions; message boxes are expected.

    SINGWS_HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen SINGWS_QUICK_SURFACES=off python tools/window_click_check.py
"""
import faulthandler, json, os, sys, tempfile, time, traceback
sys.path.insert(0, os.getcwd())
import _test_profile  # noqa
os.environ.setdefault("SINGWS_QUICK_SURFACES","off")
from unittest.mock import MagicMock
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt
from tools.queue_event_replay import load_app_module
q = QApplication.instance() or QApplication([])
app = load_app_module()
errors = []
sys.excepthook = lambda t, v, tb: errors.append("".join(traceback.format_exception(t, v, tb))[-600:])
for n in ("information", "warning", "critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, n=n, **k: (errors.append(f"(box {n}) {a[1:3]}") if n != "information" else None, QMessageBox.StandardButton.Ok)[1]))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.No)
QMessageBox.exec = lambda s: 0
QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ("", ""))
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
QInputDialog.getText = staticmethod(lambda *a, **k: ("", False))
QInputDialog.getInt = staticmethod(lambda *a, **k: (0, False))
QInputDialog.getDouble = staticmethod(lambda *a, **k: (0.0, False))
QInputDialog.getItem = staticmethod(lambda *a, **k: ("", False))
from PyQt6.QtGui import QColor, QFont
QColorDialog.getColor = staticmethod(lambda *a, **k: QColor())
QFontDialog.getFont = staticmethod(lambda *a, **k: (QFont(), False))
QMessageBox.about = staticmethod(lambda *a, **k: None)
d = tempfile.mkdtemp()
for n in ("a.cdg", "a.mp3"): open(os.path.join(d, n), "w").close()
track = {"artist": "Abba", "title": "Fernando", "path": os.path.join(d, "a.cdg"), "brand": "SC", "disc_id": "SC1"}
cls = app.KaraokeApp
cls._reassert_show_window_surface = lambda *a, **k: None
app.force_dark_palette(q); app.configure_app_font(q, point_bump=5)
win = cls(); win.show()
track["path"] = os.path.join(d, "a.cdg")
def reset():
    win.karaoke_playing = False
    win.queue = [{"name": "A", "songs": [dict(track), dict(track, title="Two", path=os.path.join(d,"b.cdg"))]}, {"name": "B", "songs": [dict(track)]}]
    win.update_queue_display()
def pump(sec=0.4):
    end = time.time() + sec
    while time.time() < end: q.processEvents(); time.sleep(0.01)
seen = []
def drive(dlg):
    dlg.show(); pump()
    lists = dlg.findChildren(QListWidget) + dlg.findChildren(QTreeWidget) + dlg.findChildren(QTableWidget)
    for l in lists:
        m = l.model()
        if m.rowCount():
            l.setCurrentIndex(m.index(0, 0))
            l.doubleClicked.emit(m.index(0, 0))
            if isinstance(l, QListWidget): l.itemDoubleClicked.emit(l.item(0))
            pump()
    clicked = 0
    for b in dlg.findChildren(QPushButton):
        try:
            if b.isEnabled(): b.click(); clicked += 1; pump(0.15)
        except RuntimeError: break
    pump(1.0)
    seen.append((dlg.windowTitle(), len(lists), clicked))
    return 0
QDialog.exec = drive
from PyQt6.QtCore import QPoint
menus = []
def run_menu(menu, *a, **k):
    acts = []
    def walk(m):
        for x in m.actions():
            if x.menu(): walk(x.menu())
            elif not x.isSeparator() and x.isEnabled(): acts.append(x)
    walk(menu)
    for x in acts:
        label = x.text()
        if any(w in label.lower() for w in ("quit", "restart", "open folder", "finder", "browser", "log")): continue
        before = len(errors)
        try: x.trigger(); pump(0.2)
        except RuntimeError: break
        except Exception: errors.append(traceback.format_exc()[-600:])
        for i in range(before, len(errors)): errors[i] = f"[{label}] " + errors[i]
        reset()
    menus.append([x.text() if True else "" for x in acts] if False else len(acts))
    return None
QMenu.exec = run_menu
pump(2.0); reset(); pump(0.5)
def itempos(w):
    it = w.item(0) if hasattr(w, "item") else None
    return w.visualItemRect(it).center() if it is not None else QPoint(5, 5)
SIMPLE = ["configure_eq", "configure_ticker", "configure_settings", "configure_backgrounds", "configure_network", "_show_audio_output_menu",
          "open_library_locations_dialog", "add_karafun_reference_to_queue", "open_rotation_view", "open_header_qr_preview"]
NAMES = SIMPLE + ["history", "waiting", "bgm", "duplicates", "queue_menu", "search_menu"]
crashes, boxes = [], []
for name in NAMES:
    errors.clear(); seen.clear(); menus.clear(); reset()
    faulthandler.dump_traceback_later(90, exit=True)
    try:
        if name in SIMPLE: getattr(win, name)()
        elif name == "history":
            song = {"artist": "Abba", "title": "Fernando", "path": track["path"], "count": 1}
            win.singer_history = {"singers": {"a": {"name": "A", "songs": {"s1": dict(song)}}}}
            win._selected_singer_history_key = lambda: "a"
            win._selected_singer_history_song_record = lambda: dict(song)
            win._edit_history_song_dialog("a", "s1"); pump()
            win._edit_history_song_dialog("a", None); pump()
            win._queue_selected_singer_history_song(); pump()
            win._edit_selected_singer_history_brand(); pump()
        elif name == "waiting":
            req = {"request_id": 5, "id": 5, "singer_name": "C", "artist": "Abba", "title": "Fernando"}
            win._selected_waiting_for_add_request = lambda: dict(req)
            win._edit_selected_waiting_for_add_metadata(); pump()
            win._find_song_for_selected_waiting_for_add("add"); pump()
            win._find_song_for_selected_waiting_for_add("replace"); pump()
        elif name == "bgm":
            mgr = win.bg_manager
            for n in ("one", "two", "three"):
                mgr.playlist_list.addItem(n)
            mgr.playlist_list.setCurrentRow(1); win.bg_music.playlist = [os.path.join(d, "a.mp3")] * 3
            mgr._show_playlist_context_menu(mgr.playlist_list.visualItemRect(mgr.playlist_list.item(1)).center()); pump()
            mgr._show_browser_context_menu(QPoint(5, 5)); pump()
        elif name == "duplicates":
            win.open_duplicate_song_manager(); pump(3.0)
        elif name == "queue_menu":
            for row in range(4):
                tree = [w for w in win.findChildren(QListWidget) + win.findChildren(QTreeWidget) if w.receivers(w.customContextMenuRequested) and "queue" in (w.objectName()+str(w is getattr(win, "queue_list", None))).lower() + ("queue" if w is getattr(win, "queue_display", None) else "")]
                w = getattr(win, "queue_list", None) or getattr(win, "queue_display", None)
                m = w.model(); idx = m.index(row, 0)
                if not idx.isValid(): break
                w.setCurrentIndex(idx); win.show_queue_context_menu(w.visualRect(idx).center()); pump()
        elif name == "search_menu":
            w = win.search_results if hasattr(win, "search_results") else win.results_list
            from PyQt6.QtWidgets import QListWidgetItem
            it = QListWidgetItem("x"); it.setData(Qt.ItemDataRole.UserRole, dict(track)); w.clear(); w.addItem(it); w.setCurrentItem(it)
            win.show_search_context_menu(w.visualItemRect(it).center())
        pump(1.0)
    except BaseException:
        errors.append(traceback.format_exc()[-900:])
    faulthandler.cancel_dump_traceback_later()
    crashes += [f"{name}: {e}" for e in errors if "Traceback (most recent call last)" in e]
    boxes.append([name, len(seen), sum(menus)])
os.write(1, (json.dumps({"ran": boxes, "crashes": crashes}) + "\n").encode())
os._exit(0)
