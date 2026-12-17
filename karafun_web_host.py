"""KaraFun songs through KaraFun's web player (karafun_web.py) instead of the KaraFun Mac app: the part that knows SingWS's show.

Off unless Settings > KaraFun > "Use KaraFun's web player" (karafun_web_player). The hooks in 0.2.18.1.py are small and each begins with
"is the web player on and is this song its?": a song with no KaraFun song id, or the setting off, takes the KaraFun-app path exactly as before.

What this does, in the show's own terms:
  start      play the song's KaraFun id by search ("artist title") through the web player; the entry shows "Starting KaraFun..." and fails
             (with the notification the app path uses) if the player is not ready and signed in, or never starts within 30 s
  follow     the player's status (twice a second) keeps the entry's display clock, duration and pause state true, so the seek bar,
             time left and the end rules read it like any song; the song's real length replaces an estimate
  end        the song ends when KaraFun stopped at its end, the song is gone, another one is on, or it sat at its end 2.5 s: then the
             normal completion path runs (_finish_external_karafun_playback("complete"))
  controls   pause/resume, seek, key and tempo go to the player; stop (and any finish) stops it and takes the picture off the audience
  picture    the page is streamed as JPEG frames (about 30 a second are shown) to the audience window and the preview
The player's own queue is emptied before each song (karafun_bridge.js), so only SingWS's song is ever in it.
"""
from __future__ import annotations

import contextlib
import re
import sys
import threading
import time
from typing import Optional

NEVER_STARTED_AFTER_S = 60.0       # from the moment play is sent to the page
SIGN_IN_HOLD_S = 240.0             # a song asked for while the player is still starting / signing in waits this long for it (about 2 min on the Intel show Mac)
RECOVER_START_WITHIN_S = 150.0     # a restarted player may need to sign itself in again before it plays
MAX_RECOVERIES = 3
COUNTDOWN_HOLD_S = 3.5             # a fresh song's play is sent this long after the start: the countdown animation and the background music run first (KaraFun's own start was cut off by the animation)
SAT_AT_END_S = 2.5
END_MARGIN_S = 1.5
SEEK_END_GUARD_S = 8.0
KARAFUN_PAGE_WIDTH, KARAFUN_PAGE_HEIGHT = 1280, 720   # the page is drawn at 720p (the display program never goes above it); the window scales it up to the TV
PICTURE_REPLACE_MS = 200    # how often the picture windows are put back over their windows (moved, resized, or the window was clicked to the front)


def song_id_from_entry(entry, song_path: str = "") -> Optional[int]:
    """KaraFun's own id for a queue entry ("kf_3250037" in its provider id or its karafun_streaming: path), if it has one."""
    candidates = []
    if isinstance(entry, dict):
        candidates += [entry.get("provider_track_id"), entry.get("path")]
    candidates.append(song_path)
    for value in candidates:
        match = re.search(r"(?:^|[:/])kf_(\d+)$", str(value or "").strip())
        if match:
            return int(match.group(1))
    return None


class KaraFunWebHost:
    def __init__(self, app, service_factory=None, diag=None):
        self.app = app
        self._diag_fn = diag or (lambda text: None)
        self._factory = service_factory
        self.service = None
        self.state = ("idle", "")
        self.asked: Optional[dict] = None
        self.status: dict = {}
        self._picture_timer = None
        self._picture_placed = None
        self._picture_numbers = {}       # picture window id -> its NSWindow number (the display program says it when a window is placed)
        self._picture_targets = {}       # picture window id -> number of the SingWS window it sits over
        self._preview_placed = None
        self._frames_shown = False
        self._sat_at_end_since: Optional[float] = None
        self.countdown_hold_s = COUNTDOWN_HOLD_S
        self._song_open = False          # a song was handed to the web player and has not been finished by the app yet
        self._shadow = None

    # ---- settings and the service
    def enabled(self) -> bool:
        """The web player is the only way KaraFun songs play (macOS for now)."""
        return sys.platform == "darwin"


    def _diag(self, text: str) -> None:
        try:
            self._diag_fn(text)
        except Exception:
            pass



    def _log(self, text: str) -> None:
        self._diag(f"[KARAFUN-WEB] {text}")


    _browser_declined = False      # the user said no to downloading Chromium this session: songs fail at once instead of asking again
    _asking_browser = False


        # "sign_in" is also what the player says for the few seconds before it has logged itself in from its saved profile: wait for "ready"


    # ---- a song
    def _song_id(self, entry, song_path: str = "") -> Optional[int]:
        """The KaraFun id of the song, or 0 for a KaraFun song added by hand with no id (the page then finds it by title and artist); None if it is not a KaraFun song."""
        song_id = song_id_from_entry(entry, song_path)
        if song_id is not None:
            return song_id
        try:
            return 0 if self.app._is_external_karafun_entry(entry) else None
        except Exception:
            return None


    def _entry_current(self) -> Optional[dict]:
        asked = self.asked
        if asked is None:
            return None
        if self.app._karafun_active_entry() is not asked["entry"]:
            return None
        return asked["entry"]


    # ---- what the page says (reader thread -> UI thread)


    def _shadow_observe(self, kind: str, throttle_s: float = 0.0) -> None:
        """Tell the Rust transport machine (log-only shadow) what the player shows, BEFORE the app decides: 'playing' while it plays, 'end_clock' when the position reaches
        the end, 'idle' when nothing is playing. The machine then reaches its own answer about the song's end, which is compared with the app's (`app_auto_complete`).
        Before 2026-11-15 only the app's answer was sent, so every web song logged a MISMATCH."""
        asked = self.asked
        if asked is None:
            return
        try:
            if throttle_s:
                fed = asked.setdefault("_shadow_fed", {})
                now = time.monotonic()
                if now - fed.get(kind, -1e9) < throttle_s:
                    return
                fed[kind] = now
            shadow = self.app._transport_shadow()
            sid = (asked.get("active") or {}).get("_shadow_id")
            if shadow is not None and sid:
                shadow.observe(sid, kind)
        except Exception:
            pass


    # ---- controls


    # ---- the picture
    def _route_sound(self) -> None:
        """Play the player's sound on the output SingWS itself uses, not whatever macOS made the default: an AirPlay display flips the system default to
        the TV, and SingWS already resolves its output without following it (a pinned device, else the headphone jack / built-in speakers)."""
        name = ""
        try:
            name = str(self.app._safe_local_audio_output_name() or "")
        except Exception:
            settings = getattr(self.app, "settings", {}) or {}
            if str(settings.get("audio_output_id", "default") or "default") != "default":
                name = str(settings.get("audio_output_name", "") or "")
        try:
            self._log(f"player sound goes to: {name or 'the system default'}")
            self.service.web.output(name)
        except Exception:
            pass

    def _audience_rect(self):
        """The audience picture's place in global points from the top left of the main screen (Qt's own), and the number of the audience window so the
        picture window can sit directly over it (the ticker and QR windows above that stay over the picture). None without an audience window."""
        vw = getattr(self.app, "video_window", None)
        area = getattr(vw, "video_area", None) if vw is not None else None
        if area is None:
            return None
        try:
            if not vw.isVisible() or vw.isMinimized():
                return None                 # a hidden audience window keeps its old place: the picture must not be drawn there
        except Exception:
            pass
        from PyQt6.QtCore import QPoint
        top_left = area.mapToGlobal(QPoint(0, 0))
        return (top_left.x(), top_left.y(), area.width(), area.height()), _ns_window_number(vw)

    def _preview_rect(self):
        """The host preview pane's place in global points (same frame of reference as the audience's) and the main window's number, so a second picture window
        can sit directly over the main window, over that pane. None while the pane is not on screen (another tab, minimised, hidden)."""
        preview = getattr(self.app, "preview_window", None)
        area = getattr(preview, "video_area", None) if preview is not None else None
        if area is None:
            return None
        try:
            if not area.isVisible() or not self.app.isVisible() or self.app.isMinimized():
                return None
            if area.width() < 20 or area.height() < 20:
                return None
        except Exception:
            return None
        from PyQt6.QtCore import QPoint
        top_left = area.mapToGlobal(QPoint(0, 0))
        return (top_left.x(), top_left.y(), area.width(), area.height()), _ns_window_number(self.app)

    def _place_preview(self, force: bool = False) -> None:
        try:
            if self.service is None or self.service.web is None:
                return
            placed = self._preview_rect()
            if placed is None:
                if self._preview_placed is not None or force:
                    self._preview_placed = None
                    self._picture_targets.pop("preview", None)
                    self.service.web.window(False, id="preview")
                return
            if not force and placed == self._preview_placed:
                self.service.web.order("preview", placed[1])      # the main window comes to the front when clicked: put the picture over it again
                return
            (x, y, w, h), above = placed
            self._preview_placed = placed
            self._picture_targets["preview"] = above
            self.service.web.window(True, x, y, w, h, 0, above, id="preview")
        except Exception as error:
            self._log(f"could not place the preview picture: {error!r}")

    def _audience_screen_name(self) -> str:
        """The name of the screen the audience window is on (for the log: which display got the KaraFun picture)."""
        try:
            vw = getattr(self.app, "video_window", None)
            screen = vw.screen() if vw is not None else None
            return str(screen.name()) if screen is not None else "none"
        except Exception:
            return "unknown"

    def _audience_window_state(self) -> str:
        """For the placement log: whether the audience window is full screen, its own frame and its screen's frame (the picture's size jumped between
        placements while the window went in and out of full screen on 2026-11-22, and the log could not say which one was the settled rectangle)."""
        try:
            vw = getattr(self.app, "video_window", None)
            screen = vw.screen() if vw is not None else None
            g, sg = vw.geometry(), screen.geometry()
            return f" (audience window {'full screen' if vw.isFullScreen() else 'windowed'} {g.x()},{g.y()} {g.width()}x{g.height()}; screen {sg.x()},{sg.y()} {sg.width()}x{sg.height()})"
        except Exception:
            return ""

    def _place_picture(self, force: bool = False) -> None:
        self._place_preview(force)
        try:
            if self.service is None or self.service.web is None:
                return
            placed = self._audience_rect()
            if placed is None:
                if self._picture_placed is not None or force:
                    self._picture_placed = None
                    self._picture_targets.pop("audience", None)
                    self.service.web.window(False)      # the audience window is hidden or minimised: no loose picture over other windows
                    self._log("the picture is hidden: the audience window is hidden or minimised")
                return
            if not force and placed == self._picture_placed:
                self.service.web.order("audience", placed[1])
                return
            (x, y, w, h), above = placed
            self._picture_placed = placed
            self._picture_targets["audience"] = above
            self.service.web.window(True, x, y, w, h, 0, above)
            self._log(f"the picture is placed on screen {self._audience_screen_name()!r} at {x},{y} {w}x{h} over window {above}{self._audience_window_state()}")
        except Exception as error:
            self._log(f"could not place the picture: {error!r}")

    def _start_frames(self, show: bool = True) -> None:
        if self.service is None or self.service.web is None:
            return
        from PyQt6.QtCore import QTimer
        app = self.app
        web = self.service.web
        if not getattr(self, "_frames_flowing", False):
            self._frames_flowing = True
            web.audience(True)
            self._route_sound()
            web.start_screencast(KARAFUN_PAGE_WIDTH, KARAFUN_PAGE_HEIGHT)
            try:
                vw = getattr(app, "video_window", None)
                rate = int(round(float(vw.screen().refreshRate()))) if vw is not None and vw.screen() is not None else 0
                if rate > 0:
                    web.refresh(rate)           # the page is drawn at the audience screen's own pace
            except Exception:
                pass
        if not show:
            return
        try:
            app._set_mpv_hosts_visible(False)   # a retained mpv view can cover the picture
        except Exception:
            pass
        try:
            vw = getattr(app, "video_window", None)
            if vw is not None:
                vw.idle = False                 # the picture window covers it: no slideshow drawing underneath
        except Exception:
            pass
        self._place_picture(force=True)
        self._frames_shown = True
        if self._picture_timer is None:
            self._picture_timer = QTimer(app)
            self._picture_timer.setInterval(PICTURE_REPLACE_MS)
            self._picture_timer.timeout.connect(self._place_picture)
            try:
                # A click on SingWS's main or audience window brings it in front of the picture: put the picture back at once, not at the next tick.
                from PyQt6.QtGui import QGuiApplication
                gui = QGuiApplication.instance()
                if gui is not None:
                    gui.focusWindowChanged.connect(lambda _window: self._place_picture() if self._frames_shown else None)
                    gui.applicationStateChanged.connect(lambda _state: self._place_picture() if self._frames_shown else None)
            except Exception:
                pass
        self._picture_timer.start()

    def _restack_overlays(self) -> None:
        for name in ("video_window", "preview_window"):
            try:
                raise_surface = getattr(getattr(self.app, name, None), "_raise_ticker_surface", None)
                if callable(raise_surface):
                    raise_surface()
            except Exception:
                pass

    def stack_base(self, window_number: int) -> int:
        """The window a SingWS window (the ticker, a bar over the preview) should order itself directly above: the KaraFun picture window sitting over
        `window_number` while one is shown, else `window_number` itself. Ordering over the picture, not over the window under it, keeps the picture
        from swapping places with them every time either re-orders (the picture flickered behind the ticker, 2026-11-14)."""
        try:
            for pid, target in list(self._picture_targets.items()):
                number = self._picture_numbers.get(pid)
                if number and target == window_number:
                    return number
        except Exception:
            pass
        return window_number

    def _stop_frames(self) -> None:
        self._picture_targets.clear()
        self._restack_overlays()
        self._frames_flowing = False
        timer = self._picture_timer
        if timer is not None:
            timer.stop()
        self._picture_placed = None
        self._preview_placed = None
        try:
            if self.service is not None and self.service.web is not None:
                self.service.web.stop_screencast()
                self.service.web.window(False)
                self.service.web.window(False, id="preview")
        except Exception:
            pass
        if self._frames_shown:
            self._frames_shown = False
            vw = getattr(self.app, "video_window", None)
            if vw is not None:
                vw.idle = True


def _ns_window_number(widget) -> int:
    """The macOS window number of a Qt window (0 if it cannot be found): [[view window] windowNumber], so the picture window can be ordered directly over it."""
    try:
        import ctypes
        import ctypes.util
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        send = objc.objc_msgSend
        send.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        send.restype = ctypes.c_void_p
        window = send(int(widget.winId()), objc.sel_registerName(b"window"))
        if not window:
            return 0
        send.restype = ctypes.c_long
        return int(send(window, objc.sel_registerName(b"windowNumber")))
    except Exception:
        return 0
