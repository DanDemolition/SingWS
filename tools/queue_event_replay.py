#!/usr/bin/env python3
"""Stage B state-replay harness: feed an event stream through the app's REAL Python queue code, snapshot after every event.

A future Rust queue runs the same stream through the same ``Implementation`` interface and ``compare`` reports the first
step where the two disagree. Nothing here changes the app: the real ``KaraokeApp`` methods run on a bare instance (the same
way test_remote_request_tombstones.py / test_shell_queue_commands.py build one), with only the UI, network and disk seams
stubbed. Schema, snapshot fields, exclusions and known nondeterminism: docs/design/stage-b-queue-replay.md.

(tools/queue_replay.py is the older LOG-invariant checker; its ``parse_line`` is reused by the log extractor below.)

  python3 tools/queue_event_replay.py corpus [--seeds N] [--length N]      replay the generated + adversarial corpus twice (determinism)
  python3 tools/queue_event_replay.py play FILE.jsonl                       print the snapshots for a stream
  python3 tools/queue_event_replay.py extract LOG... [--out FILE.jsonl]     build a stream from real logs (read-only) and say what it covers
Run with the app's venv (needs PyQt6); SINGWS_HOME is forced to a scratch directory.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import io
import importlib.util
import json
import os
import random
import sys
import tempfile
import types
from pathlib import Path

SCHEMA_VERSION = 1
REPO = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------------------------------------------- app
_MODULE = None
_SCRATCH = None


def load_app_module():
    """Import 0.2.18.1.py once, with SINGWS_HOME pointed at a scratch directory (never ~/SingWS)."""
    global _MODULE, _SCRATCH
    if _MODULE is not None:
        return _MODULE
    home = os.environ.get("SINGWS_HOME", "")
    if not home or Path(home).expanduser().resolve() == (Path.home() / "SingWS").resolve():
        _SCRATCH = tempfile.mkdtemp(prefix="singws-queue-replay-")
        os.environ["SINGWS_HOME"] = _SCRATCH
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("SINGWS_SKIP_GSTREAMER_INIT_FOR_TESTS", "1")
    sys.path.insert(0, str(REPO))
    spec = importlib.util.spec_from_file_location("singws_main_queue_replay", str(REPO / "0.2.18.1.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _MODULE = module
    return module


def _quiet(*_a, **_k):
    return None


# ---------------------------------------------------------------------------------------------------------------- world
class World:
    """One bare app plus the alias tables that make snapshots comparable across runs and implementations."""

    def __init__(self, queue_mode="rotation", limit=20, accepting=True, waitlist=False, tombstone_dir=None, rotation_locked=False, defer=False, stale_hours=None):
        self.m = load_app_module()
        self.dir = Path(tombstone_dir or tempfile.mkdtemp(prefix="singws-replay-world-"))
        self.clock = 1_700_000_000.0
        self.settings = {"queue_mode": queue_mode, "limit_pending_max": limit, "requests_accepting": bool(accepting), "waitlist": bool(waitlist), "rotation_locked": bool(rotation_locked), "defer": bool(defer)}
        if stale_hours is not None:
            self.settings["waitlist_stale_hours"] = stale_hours
        self.singer_alias: dict[str, str] = {}   # real singer_id -> S<n>
        self.entry_alias: dict[str, str] = {}    # real entry id (remote:N / local:uuid) -> R<N> / L<n>
        self.seen_singer_keys: set[str] = set()
        self.seen_entry_keys: set[str] = set()
        self.log: list[str] = []
        self._build()

    # -- construction -------------------------------------------------------------------------------
    def _build(self, queue=None, waitlist=None, handled=None, removed_tonight=None, deferred=None):
        m = self.m
        m.REMOTE_REQUEST_TOMBSTONES_PATH = self.dir / "tombstones.json"
        m.WAITLIST_REMOVED_TONIGHT_PATH = self.dir / "waitlist_removed_tonight.json"
        m.DEFERRED_REMOTE_ADDS_PATH = self.dir / "deferred_remote_adds.json"
        base = m.KaraokeApp

        class ReplayApp(base):
            # An uninitialised QObject raises RuntimeError (not AttributeError) for a missing attribute, which would
            # break the app's own hasattr/getattr(default) idioms. The real app has been __init__'d, so make it behave so.
            def __getattribute__(self, name):
                try:
                    return base.__getattribute__(self, name)
                except RuntimeError:
                    raise AttributeError(name)

            def __getattr__(self, name):  # reached only after __getattribute__ failed; keeps sip's own fallback from raising RuntimeError
                raise AttributeError(name)

        app = ReplayApp.__new__(ReplayApp)
        self.app = app
        app.settings = {
            "requests_accepting": True, "base_url": "", "user": "venue", "api_key": "", "karaoke_normalize_enabled": False,
            "empty_rotation_slot_timeout_sec": 180, "defer_remote_adds_until_between_singers": False,
            "shell_commands": "apply", "queue_state_shadow": False,  # the harness drives the Rust side itself
        }
        app.settings.update(self.settings)
        app.settings["rotation_lock_insert_count"] = 0
        app.settings["defer_remote_adds_until_between_singers"] = bool(self.settings.get("defer", False))
        app.settings["use_waiting_for_add"] = bool(self.settings.get("waitlist", False))
        app.queue = queue if queue is not None else []
        app.singer_history = {"singers": {}, "deletions": {}}
        app._remote_request_tombstones = app._load_remote_request_tombstones()
        app._remote_removed_request_ids = set()
        app._unmatched_remote_request_ids = set()
        app._pending_remote_order_syncs = {}
        app._deferred_remote_adds = deferred if deferred is not None else []
        app._remote_request_intake_inflight = set()
        app._queue_revision = int(app._remote_request_tombstones.get("revision", 0) or 0) if isinstance(app._remote_request_tombstones, dict) else 0
        app._remote_attention_requests = {}
        app._waiting_for_add_requests = waitlist if waitlist is not None else {}
        app._waiting_for_add_handled_ids = handled if handled is not None else set()
        app._waiting_for_add_removed_tonight = removed_tonight if removed_tonight is not None else {}
        app._singer_rename_aliases = {}
        app._queue_update_batch_depth = 0
        app._queue_display_batch_dirty = False
        app._undo_stack = []
        app._undo_limit = 20
        app._undo_restoring = False
        app._undo_action = None
        app._pending_track_data = None
        app.karaoke_playing = False
        app._current_karaoke_singer_id = ""
        app._current_karaoke_request_id = ""
        app._current_playback_detached_from_rotation = False
        app._disable_accepting_watchdog = True
        app._disable_waitlist_state_pull = True
        app.queue_display = types.SimpleNamespace(count=lambda: 0, item=lambda r: None, setCurrentRow=_quiet)
        app.queue_display_model = types.SimpleNamespace(_rows=[])
        app.singer_input = types.SimpleNamespace(clear=_quiet)
        app.key_selector = types.SimpleNamespace(findText=lambda text: 0, setCurrentIndex=_quiet)
        for name in ("update_queue_display", "_request_queue_display_refresh", "_schedule_save_data", "save_data", "save_settings",
                     "_update_deferred_remote_add_status", "_refresh_header_status", "_apply_idle_background", "_select_queue_singer_for_host",
                     "_save_deferred_remote_adds", "_schedule_waiting_for_add_view_refresh", "_show_queue_limit_rejected",
                     "_report_remote_attention_request_async", "_set_processing_text", "_report_remote_limit_blocked_async",
                     "_refresh_queue_song_row_identities", "_update_queue_eta_label", "schedule_ticker_update",
                     "_update_undo_action", "_show_processing_notification", "_mark_waiting_for_add_delivered_async",
                     "_restore_waitlist_request_on_server_async", "_sync_remote_removal_tombstones_async", "_save_waitlist_removed_tonight",
                     "_notify_singer_waitlist_add_failed", "_cancel_pending_singer_start_for_queue_change", "_queue_item_kind"):
            setattr(app, name, _quiet)
        # the MP3 pair of a .cdg is a disk lookup: the stand-in pairs every .cdg whose name has no "nopair" in it
        app._find_mp3_pair_for_cdg = lambda cdg_path: "" if "nopair" in str(cdg_path) else str(cdg_path)[:-4] + ".mp3"
        app.lookup_display_name = lambda song_path, artist_title_only=False: "Artist • Title"
        app._get_duration_secs = lambda song_path: 180
        app.is_network_configured = lambda: False
        app._prepare_remote_request_add_payload = self._prepare_payload
        app._delete_rotation_singer_row = lambda idx, reason="cleanup": app.queue.pop(idx)
        self.m.QTimer.singleShot = staticmethod(_quiet) if hasattr(self.m, "QTimer") else None

    def _prepare_payload(self, req):
        """Stand-in for the library match only (no filesystem): a deterministic fake .zip path. The REAL process_external_request
        (limit check, waitlist/attention recording, deferral, dedup, tombstones) and _add_song_to_queue run around it."""
        req = dict(req or {})
        singer = str(req.get("singer") or "").strip()
        artist, title = str(req.get("artist") or "").strip(), str(req.get("title") or "").strip()
        if (artist.lower(), title.lower()) in getattr(self, "library_missing", ()):
            return {"_ok": False, "_failure_reason": "no_local_library_match", "request_id": req.get("request_id"), **req}
        if not singer or not title:
            return {"_ok": False, "_failure_reason": "no_local_library_match", "request_id": req.get("request_id"), **req}
        try:
            key = int(req.get("key", 0) or 0)
        except Exception:
            key = 0
        tempo = 100 + max(-30, min(30, int(req.get("tempo", 0) or 0)))
        return {"_ok": True, "request_id": int(req.get("request_id", 0) or 0), "request_time": float(self.clock), "singer": singer, "artist": artist,
                "title": title, "song_data": (f"/lib/{artist}-{title}.zip", key, tempo), "track": _track(artist, title), "remote_meta": req, "brand_info": {}}

    # -- aliases ------------------------------------------------------------------------------------
    def refresh_aliases(self):
        """Assign S<n>/L<n> aliases to ids generated by the app (uuid4, nondeterministic) in queue order, first seen first."""
        E = self.m.KaraokeApp
        for singer in self.app.queue:
            if not isinstance(singer, dict):
                continue
            sid = E._ensure_singer_id(singer)
            if sid not in self.singer_alias:
                self.singer_alias[sid] = f"S{len(self.singer_alias) + 1}"
            for entry in singer.get("songs", []) or []:
                eid = E._ensure_queue_entry_id(entry)
                if eid not in self.entry_alias:
                    if eid.startswith("remote:"):
                        self.entry_alias[eid] = "R" + eid.split(":", 1)[1]
                    else:
                        self.entry_alias[eid] = f"L{sum(1 for v in self.entry_alias.values() if v.startswith('L')) + 1}"

    def real_singer_id(self, ref):
        ref = str(ref or "")
        for real, alias in self.singer_alias.items():
            if alias == ref:
                return real
        for singer in self.app.queue:  # also accept a display name
            if isinstance(singer, dict) and str(singer.get("name", "")) == ref:
                return self.m.KaraokeApp._ensure_singer_id(singer)
        return ""

    def real_entry_id(self, ref):
        ref = str(ref or "")
        for real, alias in self.entry_alias.items():
            if alias == ref:
                return real
        return ""

    # -- events -------------------------------------------------------------------------------------
    def apply(self, event: dict) -> dict:
        """Apply one event; returns {"ok": bool, "code": str}. Never raises for app-level refusals; a real exception is reported as code=exception:<Type>."""
        import time as _time
        op = event.get("op")
        handler = getattr(self, f"op_{op}", None)
        if handler is None:
            return {"ok": False, "code": "unknown_op"}
        self.clock += 1.0
        orig_time = _time.time
        _time.time = lambda: self.clock
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):  # the app prints its diag lines
                result = handler(event)
        except Exception as exc:  # a crash in the app is itself a result worth comparing
            result = {"ok": False, "code": f"exception:{type(exc).__name__}"}
        finally:
            _time.time = orig_time
        if not isinstance(result, dict):
            result = {"ok": bool(result), "code": ""}
        self.refresh_aliases()
        return result

    def op_config(self, e):
        for k in ("queue_mode", "limit_pending_max", "requests_accepting", "rotation_locked"):
            if k in e:
                self.app.settings[k] = e[k]
        if "waitlist_stale_hours" in e:
            self.app.settings["waitlist_stale_hours"] = e["waitlist_stale_hours"]
        if "waitlist" in e:
            self.app.settings["use_waiting_for_add"] = bool(e["waitlist"])
        if "defer" in e:
            self.app.settings["defer_remote_adds_until_between_singers"] = bool(e["defer"])
        if "library_missing" in e:
            self.library_missing = {(str(a).strip().lower(), str(t).strip().lower()) for a, t in e["library_missing"]}
        return {"ok": True, "code": ""}

    def op_set_playing(self, e):
        """The only playback fact the deferral rule reads: whether a song is playing (the app's `karaoke_playing`). Nothing is started."""
        self.app.karaoke_playing = bool(e.get("playing", False))
        return {"ok": True, "code": f"playing={int(self.app.karaoke_playing)}"}

    def op_flush_deferred(self, e):
        """`_flush_deferred_remote_adds`: the end-of-song / 'add now' flush of requests held while a song played."""
        n = self.app._flush_deferred_remote_adds("manual", force=bool(e.get("force", False)))
        return {"ok": True, "code": f"flushed={int(n)}"}

    def op_rename_singer(self, e):
        """The rotation menu's Rename (shell_queue_rename_singer): refuses a name that already belongs to another singer."""
        sid = self.real_singer_id(e.get("singer"))
        if not sid:
            return {"ok": False, "code": "unknown_singer"}
        ok, text = self.app.shell_queue_rename_singer(sid, str(e.get("name", "")))
        return {"ok": bool(ok), "code": str(text)}

    def op_rename_merge(self, e):
        """A rename that merges into an existing singer (the host's confirmed merge, or a sync/remote rename): the real _rename_rotation_singer."""
        sid = self.real_singer_id(e.get("singer"))
        idx = self.app._queue_singer_index_by_id(sid) if sid else -1
        if idx < 0:
            return {"ok": False, "code": "unknown_singer"}
        ok = self.app._rename_rotation_singer(idx, str(e.get("name", "")), source="sync")
        return {"ok": bool(ok), "code": "renamed" if ok else "not_renamed"}

    def op_tick(self, e):
        self.clock += float(e.get("seconds", 1))
        return {"ok": True, "code": ""}

    def op_add_song(self, e):
        """Host-local add (no remote id): the operator's Add button path."""
        ok = self.app._add_song_to_queue(str(e["singer"]), (f"/lib/{e.get('artist', '')}-{e['title']}.zip", int(e.get("key", 0))),
                                        track=_track(e.get("artist", ""), e["title"]), remote_meta=None)
        return {"ok": bool(ok), "code": "added" if ok else "refused"}

    def op_remote_arrive(self, e):
        """A server poll / websocket delivery / reconnect resend of request rows, through the real reconcile."""
        reqs = [dict(r) for r in e.get("requests", [])]
        self.app._reconcile_remote_requests(reqs)
        return {"ok": True, "code": ""}

    def op_set_host_key(self, e):
        """Give an entry the permanent host key a host-created request carries once the server has echoed it (`host_request_key`, with `request_source`), so a stale
        terminal row that reuses its numeric id meets `_server_terminal_conflicts_with_live_host_request`. State injection: the key is normally made by the sync payload."""
        eid = self.real_entry_id(e.get("entry"))
        if not eid:
            return {"ok": False, "code": "unknown_entry"}
        for singer in self.app.queue:
            for entry in singer.get("songs", []) or []:
                if type(self.app)._ensure_queue_entry_id(entry) == eid:
                    entry["host_request_key"] = str(e.get("key", ""))
                    entry["request_source"] = "host_manual"
                    return {"ok": True, "code": ""}
        return {"ok": False, "code": "unknown_entry"}

    def op_remove_song(self, e):
        eid = self.real_entry_id(e.get("entry"))
        return self._shell_result(self.app.shell_queue_remove_song(eid) if eid else "unknown_entry")

    def op_remove_singer(self, e):
        sid = self.real_singer_id(e.get("singer"))
        return self._shell_result(self.app.shell_queue_remove_singer(sid) if sid else "unknown_singer")

    def op_move_singer(self, e):
        sid = self.real_singer_id(e.get("singer"))
        return self._shell_result(self.app.shell_queue_move_singer(sid, e.get("where", "")) if sid else "unknown_singer")

    def op_move_song(self, e):
        eid = self.real_entry_id(e.get("entry"))
        return self._shell_result(self.app.shell_queue_move_song(eid, e.get("where", "")) if eid else "unknown_entry")

    def op_skip_singer(self, e):
        sid = self.real_singer_id(e.get("singer"))
        return self._shell_result(self.app.shell_queue_set_singer_skipped(sid, bool(e.get("skipped", True))) if sid else "unknown_singer")

    def op_rotation_advance(self, e):
        """The singer `singer` just started: the real next-singer selection (marker/has_sung bookkeeping). Does not start playback."""
        sid = self.real_singer_id(e.get("singer"))
        if not sid:
            return {"ok": False, "code": "unknown_singer"}
        idx = self.app._select_next_rotation_after_start(sid)
        return {"ok": True, "code": f"next_index={idx}"}

    def op_complete_song(self, e):
        """Playback finished: the real completion tombstone, then the entry leaves the queue. The removal itself lives inside
        play_next_file/the media-end handler (out of scope), so it is modelled here as 'delete the entry', and documented as such."""
        eid = self.real_entry_id(e.get("entry"))
        si, sj = self.app._queue_entry_position_by_id(eid) if eid else (-1, -1)
        if si < 0:
            return {"ok": False, "code": "unknown_entry"}
        singer = self.app.queue[si]
        entry = singer["songs"].pop(sj)
        rid = self.app._queue_entry_remote_request_id(entry)
        if rid is not None:
            self.app._complete_remote_request(rid, entry=entry, singer_name=str(singer.get("name", "")), reason="song_completed")
        singer["has_sung"] = True
        return {"ok": True, "code": "completed"}

    def op_waitlist_add(self, e):
        rid = int(e["request_id"])
        req = self.app._waiting_for_add_requests.get(rid)
        if req is None:
            return {"ok": False, "code": "unknown_waitlist_request"}
        ok, code, _detail = self.app._waitlist_add_request(req, rid)
        return {"ok": bool(ok), "code": code}

    def op_waitlist_remove(self, e):
        rid = int(e["request_id"])
        req = self.app._waiting_for_add_requests.get(rid)
        if req is None:
            return {"ok": False, "code": "unknown_waitlist_request"}
        self.app._waitlist_remove_request(req, rid)
        return {"ok": True, "code": "removed"}

    def op_waitlist_restore(self, e):
        rid = int(e["request_id"])
        req = (self.app._waiting_for_add_removed_tonight or {}).get(rid)
        if not isinstance(req, dict):
            return {"ok": False, "code": "unknown_removed_request"}
        self.app._waitlist_restore_request(req)
        return {"ok": True, "code": "restored"}

    def op_playback_start(self, e):
        """The first step of play-next: a locked newcomer (or the marked singer) reaching the top ends the rotation lock."""
        self.app._rotation_clear_lock_when_next_rotation_starts()
        return {"ok": True, "code": f"lock={int(bool(self.app.settings.get('rotation_locked', False)))}"}

    def op_rotation_lock(self, e):
        """The host's Lock/Unlock button (toggle_rotation_lock_button): locks only while the marked singer is not already next."""
        self.app.toggle_rotation_lock_button()
        return {"ok": True, "code": f"lock={int(bool(self.app.settings.get('rotation_locked', False)))}"}

    def op_restart(self, e):
        """App restart: tombstones come back from disk, queue and waitlist from their persisted copies; every in-memory set is rebuilt."""
        app = self.app
        queue = copy.deepcopy(app.queue)
        waitlist = copy.deepcopy(app._waiting_for_add_requests)
        removed_tonight = copy.deepcopy(app._waiting_for_add_removed_tonight)
        handled = set(app._waiting_for_add_handled_ids)
        deferred = copy.deepcopy(app._deferred_remote_adds)  # persisted in deferred_remote_adds.json
        self._build(queue=queue, waitlist=waitlist, handled=handled, removed_tonight=removed_tonight, deferred=deferred)
        # startup restores the removed-id memory from the persisted tombstones
        try:
            for rid in (self.app._ensure_remote_request_tombstones().get("requests") or {}):
                self.app._remote_removed_request_ids.add(int(rid))
        except Exception:
            pass
        return {"ok": True, "code": "restarted"}

    @staticmethod
    def _shell_result(text):
        text = str(text)
        return {"ok": not text.startswith("unknown"), "code": text}

    # -- snapshot -----------------------------------------------------------------------------------
    def snapshot(self) -> dict:
        app = self.app
        self.refresh_aliases()
        sid_alias, eid_alias = self.singer_alias, self.entry_alias
        E = self.m.KaraokeApp
        singers = []
        in_queue = {}
        for singer in app.queue:
            sid = E._ensure_singer_id(singer)
            songs = []
            for entry in singer.get("songs", []) or []:
                eid = E._ensure_queue_entry_id(entry)
                rid = app._queue_entry_remote_request_id(entry)
                rec = {
                    "id": eid_alias[eid], "remote_request_id": rid, "artist": str(entry.get("artist", "")), "title": str(entry.get("title", "")),
                    "song_info": _jsonable(entry.get("song_info")), "key": entry.get("key", 0), "tempo_percent": entry.get("tempo_percent", 100),
                    "skipped": bool(entry.get("skipped", False)), "duet_display": entry.get("duet_display"),
                    "request_order": entry.get("request_order"), "singer_session_id": int(entry.get("singer_session_id", 0) or 0),
                }
                songs.append(rec)
                if rid is not None:
                    in_queue.setdefault(int(rid), []).append(rec["id"])
            singers.append({
                "id": sid_alias[sid], "name": str(singer.get("name", "")), "skipped": bool(singer.get("skipped", False)),
                "has_sung": bool(singer.get("has_sung", False)), "round_sung": bool(singer.get("round_sung", False)),
                "rotation_marker": bool(singer.get("rotation_marker", False)), "songs": songs,
                "temporary_empty_slot": bool(singer.get("temporary_empty_slot", False)),
                "rotation_lock_new": bool(singer.get("rotation_lock_new", False)), "rotation_lock_order": int(singer.get("rotation_lock_order", 0) or 0),
                "host_order_updated_at": int(singer.get("host_order_updated_at", 0) or 0), "singer_order_updated_at": int(singer.get("singer_order_updated_at", 0) or 0),
                "order_revision": int(singer.get("order_revision", 0) or 0), "last_order_source": str(singer.get("last_order_source", "") or ""),
                "server_singer_id": str(singer.get("server_singer_id", "") or ""), "server_singer_session_id": int(singer.get("server_singer_session_id", 0) or 0),
                "created_at": float(singer.get("created_at", 0) or 0),
            })
        tomb = {}
        data = app._ensure_remote_request_tombstones()
        for rid, t in sorted(((int(k), v) for k, v in (data.get("requests") or {}).items()), key=lambda kv: kv[0]):
            tomb[str(rid)] = {k: t.get(k) for k in ("status", "removal_reason", "removed_by", "singer_name", "artist", "title")}
        waitlist = {str(rid): _req_view(r) for rid, r in sorted(app._waiting_for_add_requests.items())}
        removed_tonight = {str(rid): _req_view(r) for rid, r in sorted((app._waiting_for_add_removed_tonight or {}).items())}
        lifecycle = {}
        for rid in sorted(set(in_queue) | {int(k) for k in tomb} | {int(k) for k in waitlist} | {int(k) for k in removed_tonight}):
            if rid in in_queue:
                state = "in_queue"
            elif str(rid) in tomb:
                state = {"completed": "completed", "sung": "completed"}.get(tomb[str(rid)]["status"], "removed")
            elif str(rid) in waitlist:
                state = "waitlisted"
            else:
                state = "removed_tonight"
            lifecycle[str(rid)] = {"state": state, "copies_in_queue": len(in_queue.get(rid, []))}
        return {
            "queue": singers,
            "rotation": {"mode": app.settings.get("queue_mode"), "locked": bool(app._is_rotation_locked()), "lock_setting": bool(app.settings.get("rotation_locked", False)),
                         "lock_insert_count": int(app.settings.get("rotation_lock_insert_count", 0) or 0)},
            "attention": {str(k): str((v or {}).get("attention_reason", "")) for k, v in sorted(app._remote_attention_requests.items(), key=lambda kv: str(kv[0]))},
            "unmatched_remote_ids": sorted(int(x) for x in getattr(app, "_unmatched_remote_request_ids", set()) or set()),
            "waitlist": waitlist, "removed_tonight": removed_tonight, "handled_waitlist_ids": sorted(app._waiting_for_add_handled_ids),
            "tombstones": tomb, "removed_ids": sorted(int(x) for x in app._remote_removed_request_ids),
            "rename_aliases": {str(k): str(v) for k, v in sorted((object.__getattribute__(app, "__dict__").get("_singer_rename_aliases") or {}).items())},
            "queue_revision": int(getattr(app, "_queue_revision", 0) or 0),
            "pending_order_syncs": {str(k): {f: v.get(f) for f in ("request_ids", "host_order_updated_at", "order_revision", "last_order_source")} for k, v in sorted((getattr(app, "_pending_remote_order_syncs", {}) or {}).items())},
            "terminal_titles": {str(k): str(v) for k, v in sorted(object.__getattribute__(app, "__dict__").get("_remote_terminal_titles", {}).items())},
            "deferred_remote_adds": len(app._deferred_remote_adds), "deferred": [int(x.get("request_id") or 0) for x in app._deferred_remote_adds], "lifecycle": lifecycle,
        }


def _track(artist, title):
    return {"artist": artist, "title": title, "display": f"{artist} • {title}", "duration": 180, "path": f"/lib/{artist}-{title}.zip"}


def _req_view(r):
    r = r if isinstance(r, dict) else {}
    return {"singer": str(r.get("singer", "")), "artist": str(r.get("artist", "")), "title": str(r.get("title", "")), "state": str(r.get("state", ""))}


def _jsonable(v):
    try:
        json.dumps(v)
        return v
    except TypeError:
        return str(v)


# ----------------------------------------------------------------------------------------------- implementations
class Implementation:
    """What the comparer needs from any queue implementation (Python today, Rust in Step 3)."""

    name = "implementation"

    def reset(self, config: dict | None = None) -> None:
        raise NotImplementedError

    def apply(self, event: dict) -> dict:
        raise NotImplementedError

    def snapshot(self) -> dict:
        raise NotImplementedError


class PythonImpl(Implementation):
    name = "python"

    def __init__(self):
        self.world = None

    def reset(self, config=None):
        cfg = dict(config or {})
        self.world = World(queue_mode=cfg.get("queue_mode", "rotation"), limit=cfg.get("limit_pending_max", 20), accepting=cfg.get("requests_accepting", True), waitlist=cfg.get("waitlist", False), rotation_locked=cfg.get("rotation_locked", False), defer=cfg.get("defer", False), stale_hours=cfg.get("waitlist_stale_hours"))
        self.world.op_config({"library_missing": cfg["library_missing"]}) if "library_missing" in cfg else None

    def apply(self, event):
        return self.world.apply(event)

    def snapshot(self):
        return self.world.snapshot()


def canonical(snapshot) -> str:
    return json.dumps(snapshot, sort_keys=True, separators=(",", ":"), default=str)


def run_stream(impl: Implementation, stream: list[dict]) -> list[dict]:
    """[{"result":..., "snapshot":...}, ...] one per event. The first event may be {"op":"config",...}; it also resets."""
    config = {}
    for ev in stream:
        if ev.get("op") == "config":
            config.update({k: v for k, v in ev.items() if k != "op"})
    impl.reset(config)
    out = []
    for ev in stream:
        result = impl.apply(ev)
        out.append({"result": result, "snapshot": impl.snapshot()})
    return out


def diff_paths(a, b, path="$", limit=8):
    """Up to ``limit`` JSON paths where a and b differ."""
    out = []

    def walk(x, y, p):
        if len(out) >= limit:
            return
        if type(x) != type(y):
            out.append(f"{p}: {x!r} != {y!r}")
        elif isinstance(x, dict):
            for k in sorted(set(x) | set(y), key=str):
                if k not in x or k not in y:
                    out.append(f"{p}.{k}: {'missing' if k not in x else 'present'} on a")
                else:
                    walk(x[k], y[k], f"{p}.{k}")
        elif isinstance(x, list):
            if len(x) != len(y):
                out.append(f"{p}: length {len(x)} != {len(y)}")
            for i, (xi, yi) in enumerate(zip(x, y)):
                walk(xi, yi, f"{p}[{i}]")
        elif x != y:
            out.append(f"{p}: {x!r} != {y!r}")

    walk(a, b, path)
    return out


def compare(stream: list[dict], impl_a: Implementation, impl_b: Implementation) -> dict:
    """Replay ``stream`` through both implementations. Returns {"equal": bool, "steps": n, "first_divergence": None | {...}}."""
    ra, rb = run_stream(impl_a, stream), run_stream(impl_b, stream)
    for i, (x, y) in enumerate(zip(ra, rb)):
        if canonical(x) != canonical(y):
            return {"equal": False, "steps": len(stream), "first_divergence": {
                "step": i, "event": stream[i], "a": impl_a.name, "b": impl_b.name, "diff": diff_paths(x, y)}}
    return {"equal": True, "steps": len(stream), "first_divergence": None}


class RustImpl(Implementation):
    """The Rust queue-state machine (rust/crates/singws-queue-state) behind a line protocol: --init <config json>, one event per line in,
    one {"result","snapshot"} line out."""
    name = "rust"

    def __init__(self, binary=None):
        self.binary = binary or find_rust_binary()
        self.proc = None
        self._last = None

    def reset(self, config=None):
        import subprocess
        self.close()
        self.proc = subprocess.Popen([str(self.binary), "--init", json.dumps(config or {})], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self._last = None

    def apply(self, event):
        self.proc.stdin.write(json.dumps(event) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("rust queue-state helper exited")
        self._last = json.loads(line)
        return self._last["result"]

    def snapshot(self):
        return self._last["snapshot"]

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except Exception:
                self.proc.kill()
            self.proc = None

    def __del__(self):
        self.close()


def find_rust_binary():
    cands = [os.environ.get("SINGWS_QUEUE_STATE_BIN", "")]
    for base in (os.environ.get("CARGO_TARGET_DIR", ""), str(Path.home() / ".cache" / "singws-rust-target"), str(REPO / "rust" / "target")):
        if base:
            cands.append(str(Path(base) / "release" / "singws-queue-state"))
    for c in cands:
        if c and Path(c).is_file():
            return Path(c)
    raise FileNotFoundError("singws-queue-state not built (cargo build --release -p singws-queue-state; or set SINGWS_QUEUE_STATE_BIN)")


# ----------------------------------------------------------------------------------------------- commuting orders
_COMMUTING_OPS = {"remove_song", "skip_singer", "waitlist_remove"}


def _touches(ev):
    return (ev.get("op"), ev.get("entry") or ev.get("singer") or ev.get("request_id"))


def equivalent_reordering(stream: list[dict], rng: random.Random) -> list[dict]:
    """A different ordering that must give the same FINAL state: adjacent commuting events on different targets are swapped,
    and the rows inside one ``remote_arrive`` batch are shuffled only where the singers differ (a singer's own rows keep order)."""
    out = [dict(e) for e in stream]
    for _ in range(len(out) * 2):
        if len(out) < 2:
            break
        i = rng.randrange(len(out) - 1)
        a, b = out[i], out[i + 1]
        if a.get("op") in _COMMUTING_OPS and b.get("op") in _COMMUTING_OPS and _touches(a) != _touches(b):
            out[i], out[i + 1] = b, a
    return out


# ------------------------------------------------------------------------------------------------------ corpus
SINGERS = ["Ada", "Bob", "Cy", "Dee", "Eve", "Flo"]
# duet spellings: every separator, odd spacing, case, a partner who is also a solo singer, "w/" inside a word, a third name
DUETS = ["Ada & Bob", "cy and dee", "Eve WITH Flo", "Ada/Bob", "Bob, Cy", "ada + Eve", "Dee /w Flo", "Snow/Joe", "Ada & Bob & Cy", "Flo &", "& Flo", "Andrea", "Sandy And Mandy", "Brand New", "Ada Andrea", "Bob Without Cy", "Zowith Joe"]
TITLES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliet"]


def _req(rid, singer, title, artist="Band", key=0, tempo=0):
    return {"request_id": rid, "singer": singer, "artist": artist, "title": title, "key": key, "tempo": tempo}


def _waiting(rid, singer, title):
    return dict(_req(rid, singer, title), state="waiting", pending_reason="rotation_full")


def adversarial_cases() -> dict[str, list[dict]]:
    """Hand-written AGENTS.md cases. Each is a complete stream."""
    cfg = {"op": "config", "queue_mode": "rotation", "limit_pending_max": 20}
    a1, a2, b1 = _req(1001, "Ada", "Alpha"), _req(1002, "Ada", "Bravo"), _req(1003, "Bob", "Charlie")
    return {
        "host_deletes_then_server_relists": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "remove_song", "entry": "R1001"},
                                              {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "remote_arrive", "requests": [a1, a2, b1]}],
        "duplicate_arrivals_keep_oldest": [cfg, {"op": "remote_arrive", "requests": [a1]}, {"op": "remote_arrive", "requests": [a1, a1]},
                                           {"op": "remote_arrive", "requests": [dict(a1, request_id=1005)]}],
        "restart_does_not_recreate_removed_song": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remove_song", "entry": "R1001"},
                                                   {"op": "restart"}, {"op": "remote_arrive", "requests": [a1, b1]}],
        "restart_keeps_ids_and_order": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "move_singer", "singer": "S2", "where": "top"},
                                        {"op": "restart"}, {"op": "remote_arrive", "requests": [a2, b1, a1]}],
        "completed_is_not_resurrected": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "complete_song", "entry": "R1001"},
                                         {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "restart"}, {"op": "remote_arrive", "requests": [a1, b1]}],
        "remove_singer_removes_all_their_requests": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "remove_singer", "singer": "S1"},
                                                     {"op": "remote_arrive", "requests": [a1, a2, b1]}],
        "id_reused_for_a_different_song": [cfg, {"op": "remote_arrive", "requests": [a1]}, {"op": "remove_song", "entry": "R1001"},
                                           {"op": "remote_arrive", "requests": [_req(1001, "Zed", "Different", "Other")]}],
        "skip_and_reorder_keep_ids": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "skip_singer", "singer": "S1", "skipped": True},
                                      {"op": "move_song", "entry": "R1002", "where": "up"}, {"op": "move_singer", "singer": "S2", "where": "top"},
                                      {"op": "remote_arrive", "requests": [a1, a2, b1]}],
        "rotation_advance_then_remove_current": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "rotation_advance", "singer": "S1"},
                                                 {"op": "remove_song", "entry": "R1001"}, {"op": "rotation_advance", "singer": "S2"}],
        "host_local_add_gets_stable_alias": [cfg, {"op": "add_song", "singer": "Cy", "title": "Local One"}, {"op": "add_song", "singer": "Cy", "title": "Local Two"},
                                             {"op": "move_song", "entry": "L2", "where": "top"}, {"op": "remove_song", "entry": "L1"}],
        "limit_blocked_never_waitlisted": [dict(cfg, limit_pending_max=1), {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "waitlist_add", "request_id": 1002}],
        "waitlist_add_with_a_replacement_track": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [
                                                      dict(_waiting(1002, "Ada", "Bravo"), replacement_track={"artist": "Zed", "title": "Swap", "path": "/lib/Zed-Swap.zip"}, key=2, tempo=5),
                                                      dict(_waiting(1003, "Bob", "Charlie"), replacement_track={"artist": "X", "title": "NoPath"}),
                                                      dict(_waiting(1004, "Ada", "Delta"), replacement_track={"artist": "Zed", "title": "Two", "path": "/lib/Zed-Two.zip"})]},
                                                  {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}, {"op": "waitlist_add", "request_id": 1004},
                                                  {"op": "waitlist_add", "request_id": 1002}],
        "replacement_track_that_is_a_cdg": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [
                                                dict(_waiting(1002, "Ada", "Bravo"), replacement_track={"artist": "Zed", "title": "Swap", "path": "/lib/Zed-Swap.cdg"}),
                                                dict(_waiting(1003, "Bob", "Charlie"), replacement_track={"artist": "X", "title": "Y", "path": "/lib/nopair.cdg"})]},
                                            {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}, {"op": "restart"}],
        "replacement_track_for_a_request_already_in_the_queue": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [_req(1001, "Ada", "Alpha")]},
                                                                 {"op": "remote_arrive", "requests": [_req(1001, "Ada", "Alpha"), dict(_waiting(1001, "Ada", "Alpha"), replacement_track={"artist": "Zed", "title": "Swap", "path": "/lib/Zed-Swap.zip"})]},
                                                                 {"op": "waitlist_add", "request_id": 1001}],
        "library_miss_then_same_request_again": [dict(cfg, waitlist=True, library_missing=[["A", "Lost"]]), {"op": "remote_arrive", "requests": [dict(_req(1001, "Ada", "Lost"), artist="A"), _req(1002, "Bob", "Found")]},
                                                 {"op": "remote_arrive", "requests": [dict(_req(1001, "Ada", "Lost"), artist="A"), _req(1002, "Bob", "Found")]},
                                                 {"op": "remote_arrive", "requests": [dict(_req(1003, "Ada", "Lost"), artist="a"), dict(_req(1004, "Cy", "Lost"), artist="A")]}],
        "library_miss_on_a_waitlist_add": [dict(cfg, waitlist=True, library_missing=[["A", "Lost"]]), {"op": "remote_arrive", "requests": [dict(_waiting(1002, "Ada", "Lost"), artist="A"), _waiting(1003, "Bob", "Fine")]},
                                           {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}],
        "waitlist_add_remove_restore": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo"), _waiting(1003, "Bob", "Charlie")]},
                                        {"op": "waitlist_add", "request_id": 1002}, {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo"), _waiting(1003, "Bob", "Charlie")]},
                                        {"op": "waitlist_remove", "request_id": 1003}, {"op": "remote_arrive", "requests": [_waiting(1003, "Bob", "Charlie")]},
                                        {"op": "waitlist_restore", "request_id": 1003}, {"op": "waitlist_add", "request_id": 1003}],
        "waitlist_removed_stays_removed_across_restart": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [_waiting(1001, "Ada", "Alpha")]},
                                                          {"op": "waitlist_remove", "request_id": 1001}, {"op": "restart"},
                                                          {"op": "remote_arrive", "requests": [_waiting(1001, "Ada", "Alpha")]}],
        "empty_slot_expires_at_exactly_180s": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remove_song", "entry": "R1001"}, {"op": "tick", "seconds": 177},
                                               {"op": "add_song", "singer": "Zed", "title": "Probe"}, {"op": "remote_arrive", "requests": [b1]}, {"op": "tick", "seconds": 200},
                                               {"op": "remote_arrive", "requests": [b1]}],
        "restart_resets_runtime_settings_to_the_initial_config": [{"op": "config", "queue_mode": "rotation", "requests_accepting": True}, {"op": "remote_arrive", "requests": [a1]},
                                                                  {"op": "restart"}, {"op": "remote_arrive", "requests": [a2]}, {"op": "config", "requests_accepting": True},
                                                                  {"op": "remote_arrive", "requests": [a2]}, {"op": "config", "requests_accepting": False}, {"op": "remote_arrive", "requests": [b1]},
                                                                  {"op": "restart"}, {"op": "remote_arrive", "requests": [b1]}],
        "limit_boundary_two": [dict(cfg, limit_pending_max=2), {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]}, {"op": "add_song", "singer": "Ada", "title": "HostOver"},
                               {"op": "remote_arrive", "requests": [_req(1005, "Ada", "Echo")]}, {"op": "remove_song", "entry": "R1001"}, {"op": "remote_arrive", "requests": [_req(1005, "Ada", "Echo")]}],
        "limit_above_twenty_is_clamped": [dict(cfg, limit_pending_max=25), {"op": "remote_arrive", "requests": [_req(2000 + i, "Ada", f"Song{i}") for i in range(22)]}],
        "intake_counts_inflate_on_duplicate_rows": [dict(cfg, limit_pending_max=2), {"op": "remote_arrive", "requests": [a1, a1, _req(1004, "Ada", "Delta")]},
                                                    {"op": "remote_arrive", "requests": [_req(1004, "Ada", "Delta")]}],
        "singer_name_case_and_spacing_share_one_row": [cfg, {"op": "remote_arrive", "requests": [_req(1001, "ada", "Alpha"), _req(1002, "ADA", "Bravo"), _req(1003, " Ada ", "Charlie")]},
                                                       {"op": "add_song", "singer": "aDA", "title": "Local"}],
        "relist_updates_key_and_tempo": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "remote_arrive", "requests": [dict(a1, key=3, tempo=10), dict(a2, key=-2, tempo=-40)]},
                                         {"op": "remote_arrive", "requests": [dict(a1, tempo=99)]}],
        "classic_mode_basics": [dict(cfg, queue_mode="classic"), {"op": "remote_arrive", "requests": [a1, b1, a2]}, {"op": "remove_song", "entry": "R1003"}, {"op": "remove_song", "entry": "R1001"},
                                {"op": "add_song", "singer": "Cy", "title": "Local"}, {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "rotation_advance", "singer": "S1"}],
        "rotation_lock_weaves_new_singers_into_the_next_rotation": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta"), _req(1005, "Dee", "Echo")]},
                                                                      {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "rotation_lock"},
                                                                      {"op": "remote_arrive", "requests": [_req(1006, "Eve", "Foxtrot"), _req(1007, "Flo", "Golf")]},
                                                                      {"op": "add_song", "singer": "Gus", "title": "Local"}, {"op": "remote_arrive", "requests": [_req(1008, "Bob", "Hotel")]},
                                                                      {"op": "rotation_lock"}, {"op": "remote_arrive", "requests": [_req(1009, "Hal", "India")]}],
        "playback_start_clears_the_lock_once_a_newcomer_is_on_top": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta"), _req(1005, "Dee", "Echo")]},
                                                                      {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "rotation_lock"},
                                                                      {"op": "remote_arrive", "requests": [_req(1006, "Eve", "Foxtrot")]}, {"op": "playback_start"},
                                                                      {"op": "move_singer", "singer": "Eve", "where": "top"}, {"op": "playback_start"}, {"op": "rotation_advance", "singer": "Eve"}, {"op": "playback_start"},
                                                                      {"op": "remote_arrive", "requests": [_req(1007, "Flo", "Golf")]}, {"op": "playback_start"}],
        "playback_start_without_a_lock_changes_nothing": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "playback_start"}, {"op": "rotation_lock"}, {"op": "playback_start"}],
        "rotation_lock_refused_while_the_marked_singer_is_next": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "rotation_lock"}, {"op": "remote_arrive", "requests": [_req(1004, "Cy", "Delta")]},
                                                                    {"op": "move_singer", "singer": "S2", "where": "top"}, {"op": "rotation_lock"}, {"op": "remote_arrive", "requests": [_req(1005, "Dee", "Echo")]},
                                                                    {"op": "move_singer", "singer": "S1", "where": "top"}, {"op": "remote_arrive", "requests": [_req(1006, "Eve", "Foxtrot")]}],
        "saved_lock_comes_and_goes_with_the_marker": [dict(cfg, rotation_locked=True), {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta")]},
                                                      {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "remote_arrive", "requests": [_req(1005, "Dee", "Echo")]},
                                                      {"op": "move_singer", "singer": "S1", "where": "top"}, {"op": "remote_arrive", "requests": [_req(1006, "Eve", "Foxtrot")]}, {"op": "restart"},
                                                      {"op": "remote_arrive", "requests": [_req(1007, "Flo", "Golf")]}],
        "lock_in_classic_mode_does_nothing": [dict(cfg, queue_mode="classic", rotation_locked=True), {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "rotation_lock"}, {"op": "add_song", "singer": "Cy", "title": "L"}],
        "duet_goes_under_the_first_name_and_counts_both": [dict(cfg, limit_pending_max=2), {"op": "add_song", "singer": "amber and delores", "title": "A"}, {"op": "add_song", "singer": "Delores", "title": "B"},
                                                           {"op": "add_song", "singer": "Delores", "title": "C"}, {"op": "remote_arrive", "requests": [_req(1001, "Delores", "D"), _req(1002, "Amber & Delores", "E")]}],
        "duet_partner_at_limit_fails_late_and_lands_in_attention": [dict(cfg, limit_pending_max=2, waitlist=True), {"op": "remote_arrive", "requests": [a1, a2]},
                                                                     {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]}, {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]},
                                                                     {"op": "waitlist_add", "request_id": 1010}, {"op": "remove_song", "entry": "R1001"}, {"op": "waitlist_add", "request_id": 1010},
                                                                     {"op": "restart"}, {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]}],
        "duet_separators_and_odd_names": [cfg, {"op": "add_song", "singer": "Snow/Joe", "title": "1"}, {"op": "add_song", "singer": "Ada, Bob", "title": "2"}, {"op": "add_song", "singer": "Flo &", "title": "3"},
                                          {"op": "add_song", "singer": "Sandy and Mandy", "title": "4"}, {"op": "add_song", "singer": "Ada /W Bob", "title": "5"}, {"op": "add_song", "singer": "Andrea", "title": "6"},
                                          {"op": "add_song", "singer": "Ada & Bob & Cy", "title": "7"}],
        # --- slice A: rows the server itself reports as terminal (completed / removed / sung / removed_at / completed_at)
        "server_terminal_removes_the_queued_copy": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="completed"), a2, b1]},
                                                    {"op": "remote_arrive", "requests": [dict(b1, state="removed")]}, {"op": "remote_arrive", "requests": [dict(a2, state="sung")]}],
        "server_terminal_by_timestamp_only": [cfg, {"op": "remote_arrive", "requests": [a1, a2, b1, _req(1004, "Cy", "Delta"), _req(1005, "Dee", "Echo")]},
                                              {"op": "remote_arrive", "requests": [dict(a1, removed_at=0), dict(a2, removed_at=5), dict(b1, completed_at="7.9"), dict(_req(1004, "Cy", "Delta"), removed_at="abc"),
                                                                                   dict(_req(1005, "Dee", "Echo"), completed_at=-3)]},
                                              {"op": "remote_arrive", "requests": [dict(a1, removed_at=-2), dict(_req(1004, "Cy", "Delta"), removed_at=0.5)]}],
        "skipped_state_is_not_server_terminal": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="skipped"), dict(b1, state="skipped")]}],
        "stale_pending_row_after_server_terminal_is_ignored": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="completed")]},
                                                               {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, title="Alpha (Live)")]}],
        "server_terminal_id_reused_for_a_new_song": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="removed")]},
                                                     {"op": "remote_arrive", "requests": [_req(1001, "Zed", "Different", "Other")]}, {"op": "remote_arrive", "requests": [dict(_req(1001, "Zed", "Different", "Other"), state="completed")]},
                                                     {"op": "remote_arrive", "requests": [a1]}],
        "server_terminal_without_a_title_remembers_nothing": [cfg, {"op": "remote_arrive", "requests": [a1]}, {"op": "remote_arrive", "requests": [{"request_id": 1001, "state": "removed"}]},
                                                              {"op": "remote_arrive", "requests": [_req(1001, "Zed", "Different", "Other")]}],
        "server_terminal_does_not_touch_the_tombstone": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remove_song", "entry": "R1001"},
                                                         {"op": "remote_arrive", "requests": [dict(a1, state="completed")]}, {"op": "remote_arrive", "requests": [a1]},
                                                         {"op": "remote_arrive", "requests": [_req(1001, "Zed", "Different", "Other")]}],
        "server_terminal_memory_is_lost_on_restart": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="completed")]},
                                                      {"op": "restart"}, {"op": "remote_arrive", "requests": [a1, b1]}],
        "server_terminal_empties_slots_in_rotation_mode": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta")]}, {"op": "remove_song", "entry": "R1003"}, {"op": "tick", "seconds": 150},
                                                           {"op": "remote_arrive", "requests": [dict(_req(9999, "Nobody", "Nothing"), state="completed")]}, {"op": "tick", "seconds": 100},
                                                           {"op": "remote_arrive", "requests": [dict(a1, state="completed")]}, {"op": "tick", "seconds": 100}, {"op": "remote_arrive", "requests": [b1]}],
        "server_terminal_in_classic_mode_keeps_the_row": [dict(cfg, queue_mode="classic"), {"op": "remote_arrive", "requests": [a1, b1, a2]}, {"op": "remote_arrive", "requests": [dict(b1, state="removed"), dict(a1, state="sung")]},
                                                          {"op": "tick", "seconds": 400}, {"op": "remote_arrive", "requests": [dict(a2, completed_at=3)]}],
        "server_terminal_copies_of_one_id_all_go": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="completed"), dict(a1, state="removed"), dict(a1)]}],
        "server_terminal_for_unknown_or_invalid_ids": [cfg, {"op": "remote_arrive", "requests": [dict(a1, state="completed"), dict(b1, request_id=0, state="completed"), dict(b1, request_id=-4, state="removed"), b1]},
                                                       {"op": "remote_arrive", "requests": [a1]}],
        "server_terminal_on_the_waitlist": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo"), _waiting(1003, "Bob", "Charlie")]},
                                            {"op": "remote_arrive", "requests": [dict(_waiting(1002, "Ada", "Bravo"), state="removed"), _waiting(1003, "Bob", "Charlie")]},
                                            {"op": "waitlist_add", "request_id": 1003}, {"op": "remote_arrive", "requests": [dict(b1, state="completed")]}, {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo")]}],
        "server_terminal_then_accepting_off": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "config", "requests_accepting": False}, {"op": "remote_arrive", "requests": [dict(a1, state="completed"), a2]},
                                               {"op": "config", "requests_accepting": True}, {"op": "remote_arrive", "requests": [a2]}],
        "attention_entry_of_a_handled_id_is_not_relisted": [dict(cfg, limit_pending_max=2, waitlist=True), {"op": "remote_arrive", "requests": [a1, a2]},
                                                            {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]}, {"op": "waitlist_remove", "request_id": 1010},
                                                            {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]}, {"op": "remote_arrive", "requests": [a1]},
                                                            {"op": "waitlist_restore", "request_id": 1010}, {"op": "remote_arrive", "requests": [a1]}],
        # --- slice B: sort_order, order timestamps, revisions, pending host orders
        "sort_order_resorts_a_singers_songs": [cfg, {"op": "remote_arrive", "requests": [dict(a1, sort_order=3), dict(a2, sort_order=1), dict(_req(1004, "Ada", "Delta"), sort_order=2)]},
                                               {"op": "remote_arrive", "requests": [dict(a1, sort_order=0), dict(a2, sort_order="2"), dict(_req(1004, "Ada", "Delta"), sort_order=1)]},
                                               {"op": "remote_arrive", "requests": [dict(a1, sort_order=""), dict(a2, sort_order=None), dict(_req(1004, "Ada", "Delta"), sort_order="x")]},
                                               {"op": "remote_arrive", "requests": [dict(a1, sort_order=5), a2, dict(_req(1004, "Ada", "Delta"), sort_order=2.5)]}],
        "sort_order_reaches_request_order_on_add_and_on_poll": [cfg, {"op": "remote_arrive", "requests": [dict(a1, sort_order=0, queue_position=7), dict(a2, sort_order="bad"), dict(b1, sort_order=True)]},
                                                                {"op": "remote_arrive", "requests": [dict(a1, sort_order=0), dict(a2, sort_order=4.5)]}, {"op": "add_song", "singer": "Ada", "title": "Local"},
                                                                {"op": "remote_arrive", "requests": [a1]}],
        "host_reorder_survives_a_stale_poll_until_echoed": [cfg, {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]}, {"op": "move_song", "entry": "R1004", "where": "top"},
                                                            {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]},
                                                            {"op": "remote_arrive", "requests": [_req(1004, "Ada", "Delta"), a1, a2]},
                                                            {"op": "remote_arrive", "requests": [a2, a1, _req(1004, "Ada", "Delta")]}],
        "echo_with_old_host_stamp_is_overridden": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "move_song", "entry": "R1002", "where": "top"},
                                                   {"op": "remote_arrive", "requests": [dict(a2, host_order_updated_at=1, last_order_source="host"), dict(a1, host_order_updated_at=1)]},
                                                   {"op": "remote_arrive", "requests": [dict(a2, host_order_updated_at=1700000999999, last_order_source="host"), a1]}],
        "newer_singer_order_beats_the_host": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "move_song", "entry": "R1002", "where": "top"}, {"op": "tick", "seconds": 5},
                                              {"op": "remote_arrive", "requests": [dict(a1, singer_order_updated_at=1700000001, last_order_source="singer"), dict(a2, singer_order_updated_at=1700000001, last_order_source="singer")]},
                                              {"op": "remote_arrive", "requests": [dict(a1, singer_order_updated_at=1700009999000, last_order_source="singer"), dict(a2, singer_order_updated_at=1700009999000, last_order_source="singer")]},
                                              {"op": "remote_arrive", "requests": [a2, a1]}],
        "newer_revision_beats_the_host": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "remove_song", "entry": "R1001"}, {"op": "remote_arrive", "requests": [a1, a2]},
                                          {"op": "move_song", "entry": "R1002", "where": "top"},
                                          {"op": "remote_arrive", "requests": [dict(a1, order_revision=1, host_order_updated_at=1700009999000), dict(a2, order_revision=1, host_order_updated_at=1700009999000)]},
                                          {"op": "remote_arrive", "requests": [dict(a1, order_revision=99, host_order_updated_at=1700009999000, last_order_source="server"), dict(a2, revision="99", host_order_updated_at=1700009999000)]}],
        "older_singer_order_is_ignored": [cfg, {"op": "remote_arrive", "requests": [dict(a1, singer_order_updated_at=1700000500, last_order_source="singer"), dict(a2, singer_order_updated_at=1700000500, last_order_source="singer")]},
                                          {"op": "remote_arrive", "requests": [dict(a2, singer_order_updated_at=1700000100, last_order_source="singer"), dict(a1, singer_order_updated_at=1700000100, last_order_source="singer")]},
                                          {"op": "remote_arrive", "requests": [dict(a2, singer_order_updated_at=1700000900, last_order_source="singer"), dict(a1, singer_order_updated_at=1700000900, last_order_source="singer")]},
                                          {"op": "remote_arrive", "requests": [dict(a1, last_order_source="other"), dict(a2, order_source="HOST", host_order_updated_at="abc")]}],
        "order_stamps_survive_a_restart_but_pending_does_not": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "move_song", "entry": "R1002", "where": "top"}, {"op": "restart"},
                                                                {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "move_song", "entry": "R1001", "where": "top"},
                                                                {"op": "remote_arrive", "requests": [dict(a2, order_revision=40, host_order_updated_at=1700009999000), a1]}],
        "host_adds_and_removes_record_the_order": [cfg, {"op": "add_song", "singer": "Cy", "title": "L1"}, {"op": "add_song", "singer": "Cy", "title": "L2"}, {"op": "remote_arrive", "requests": [_req(1004, "Cy", "Delta")]},
                                                   {"op": "remove_song", "entry": "L1"}, {"op": "remove_song", "entry": "R1004"}, {"op": "remove_song", "entry": "L2"}, {"op": "add_song", "singer": "Cy", "title": "L3"},
                                                   {"op": "complete_song", "entry": "L3"}],
        "sort_order_needs_a_newer_stamp_to_beat_the_hosts_order": [cfg, {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]},
                                                                   {"op": "remote_arrive", "requests": [dict(a1, sort_order=3, host_order_updated_at=1700009000000, last_order_source="host"), dict(a2, sort_order=1, host_order_updated_at=1700009000000), dict(_req(1004, "Ada", "Delta"), sort_order=2, host_order_updated_at=1700009000000)]},
                                                                   {"op": "remote_arrive", "requests": [dict(a1, sort_order=1, host_order_updated_at=1700009000000, last_order_source="host"), dict(a2, sort_order=1, host_order_updated_at=1700009000000), _req(1004, "Ada", "Delta")]},
                                                                   {"op": "remote_arrive", "requests": [dict(a1, sort_order=9, host_order_updated_at=1700009000001, last_order_source="host"), a2, dict(_req(1004, "Ada", "Delta"), sort_order=0)]}],
        "lock_reweave_after_a_moved_newcomer_when_an_existing_singer_adds": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta"), _req(1005, "Dee", "Echo")]},
                                                                             {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "rotation_lock"},
                                                                             {"op": "remote_arrive", "requests": [_req(1006, "Eve", "Foxtrot"), _req(1007, "Flo", "Golf"), _req(1008, "Gus", "Hotel")]},
                                                                             {"op": "move_singer", "singer": "S7", "where": "top"}, {"op": "move_singer", "singer": "S6", "where": "up"},
                                                                             {"op": "remote_arrive", "requests": [_req(1009, "Bob", "India")]}, {"op": "add_song", "singer": "Dee", "title": "L"}],
        "request_order_from_queue_position_on_a_waitlist_add": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [dict(_waiting(1002, "Ada", "Bravo"), sort_order=0, queue_position=7), dict(_waiting(1003, "Bob", "Charlie"), sort_order="bad")]},
                                                                {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}],
        "revision_key_alone_and_mid_range_stamps": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "remove_song", "entry": "R1001"}, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "restart"},
                                                    {"op": "remote_arrive", "requests": [dict(a2, revision=50, host_order_updated_at=500000000000), dict(a1, revision=50, host_order_updated_at=500000000000)]},
                                                    {"op": "remote_arrive", "requests": [a1, dict(a2, revision="70", host_order_updated_at=1700009999000)]}],
        "equal_sort_order_ties_break_by_request_id": [cfg, {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]}, {"op": "restart"},
                                                      {"op": "remote_arrive", "requests": [dict(a2, sort_order=1, host_order_updated_at=1700009000000), dict(_req(1004, "Ada", "Delta"), sort_order=1, host_order_updated_at=1700009000000), dict(a1, sort_order=1, host_order_updated_at=1700009000000, last_order_source="host")]}],
        "host_echo_with_an_equal_stamp_applies_but_a_stale_revision_does_not": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "restart"},
                                                                                 {"op": "remote_arrive", "requests": [dict(a2, host_order_updated_at=1700000002001), dict(a1, host_order_updated_at=1700000002001, last_order_source="host")]},
                                                                                 {"op": "remote_arrive", "requests": [dict(a1, singer_order_updated_at=1700009999000, last_order_source="singer"), dict(a2, singer_order_updated_at=1700009999000, last_order_source="singer")]},
                                                                                 {"op": "remote_arrive", "requests": [dict(a2, order_revision=99, host_order_updated_at=1700005000000), dict(a1, order_revision=99, host_order_updated_at=1700005000000)]}],
        "revision_key_alone_beats_the_local_revision": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "restart"}, {"op": "remote_arrive", "requests": [dict(a2, revision=50, host_order_updated_at=1700009999000), dict(a1, revision=50, host_order_updated_at=1700009999000)]}],
        "echo_with_the_pending_stamp_clears_the_pending_order": [cfg, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "move_song", "entry": "R1002", "where": "top"},
                                                                 {"op": "remote_arrive", "requests": [dict(a2, host_order_updated_at=1700000003000, last_order_source="host"), dict(a1, host_order_updated_at=1700000003000)]}],
        # --- slice C: server singer ids and sessions
        "session_ids_are_recorded_on_the_row_and_the_song": [cfg, {"op": "remote_arrive", "requests": [dict(a1, singer_session_id=7), dict(a2, session_id="9"), dict(b1, singer_session_id="x"), dict(_req(1004, "Bob", "Delta"), singer_session_id=3.9)]},
                                                             {"op": "remote_arrive", "requests": [dict(_req(1005, "Ada", "Echo"), singer_session_id=0, session_id=12), dict(_req(1006, "Bob", "Fox"), session_id=-4)]},
                                                             {"op": "add_song", "singer": "Ada", "title": "Local"}, {"op": "restart"}, {"op": "remote_arrive", "requests": [dict(_req(1007, "Ada", "Golf"), singer_session_id=21)]}],
        "singer_id_on_a_waitlist_row_attaches_to_a_differently_named_row": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [dict(_waiting(1001, "Ada", "Alpha"), singer_id="X"), dict(_waiting(1002, "Zed", "Zulu"), singer_id=" X "),
                                                                                                     dict(_waiting(1003, "Cy", "Charlie"), singer_uid="U1"), dict(_waiting(1004, "Dee", "Delta"), singer_id="", singer_uid="U1"), dict(_waiting(1005, "Eve", "Echo"), singer_id=5)]},
                                                                            {"op": "waitlist_add", "request_id": 1001}, {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}, {"op": "waitlist_add", "request_id": 1004},
                                                                            {"op": "waitlist_add", "request_id": 1005}],
        "singer_id_on_a_regular_arrival_is_ignored_by_the_reconcile": [cfg, {"op": "remote_arrive", "requests": [dict(a1, singer_id="X"), dict(_req(1002, "Zed", "Zulu"), singer_id="X")]}],
        "session_branch_prefers_the_row_with_the_same_session": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [dict(_waiting(1001, "Ada", "Alpha"), singer_session_id=5)]}, {"op": "waitlist_add", "request_id": 1001},
                                                                 {"op": "remote_arrive", "requests": [dict(_req(1002, "ada", "Bravo"), singer_session_id=6), dict(_req(1003, "Ada", "Charlie"), session_id=5)]},
                                                                 {"op": "remote_arrive", "requests": [dict(_waiting(1010, "Bob", "Echo"), singer_id="Q", singer_session_id=2)]}, {"op": "waitlist_add", "request_id": 1010},
                                                                 {"op": "remote_arrive", "requests": [dict(_waiting(1011, "Cy", "Fox"), singer_id="Q", singer_session_id=8)]}, {"op": "waitlist_add", "request_id": 1011}],
        "existing_server_singer_id_is_not_overwritten_and_singer_id_wins_over_uid": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [dict(_waiting(1001, "Ada", "Alpha"), singer_id="X"), dict(_waiting(1002, "Ada", "Bravo"), singer_id="Y"),
                                                                                                                dict(_waiting(1003, "Bob", "Charlie"), singer_id="P", singer_uid="Q"), dict(_waiting(1004, "Cy", "Delta"), singer_id="Q"),
                                                                                                                dict(_waiting(1005, "Dee", "Echo"), singer_session_id=5, session_id=6)]},
                                                                                       {"op": "waitlist_add", "request_id": 1001}, {"op": "waitlist_add", "request_id": 1002}, {"op": "waitlist_add", "request_id": 1003}, {"op": "waitlist_add", "request_id": 1004},
                                                                                       {"op": "waitlist_add", "request_id": 1005}],
        "attention_entries_do_not_survive_a_restart": [dict(cfg, limit_pending_max=2, waitlist=True), {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "remote_arrive", "requests": [_req(1010, "Bob & Ada", "Late")]},
                                                       {"op": "restart"}, {"op": "remote_arrive", "requests": [a1]}],
        "both_session_keys_on_a_regular_arrival_prefer_singer_session_id": [cfg, {"op": "remote_arrive", "requests": [dict(a1, singer_session_id=5, session_id=6), dict(_req(1003, "Bob", "Charlie"), singer_session_id=0, session_id=8)]}],
        # --- slice D: requests held while a song plays
        "deferred_adds_wait_for_the_flush": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "flush_deferred"},
                                             {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "flush_deferred", "force": True}, {"op": "set_playing", "playing": False}, {"op": "flush_deferred"}],
        "deferred_adds_count_against_the_cap_and_a_flush_double_counts": [dict(cfg, defer=True, limit_pending_max=2), {"op": "set_playing", "playing": True},
                                                                          {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]}, {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]},
                                                                          {"op": "set_playing", "playing": False}, {"op": "flush_deferred"}, {"op": "flush_deferred"}, {"op": "remote_arrive", "requests": [a1, a2, _req(1004, "Ada", "Delta")]}],
        "deferred_order_follows_request_time_and_a_relist_moves_to_the_back": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [b1]}, {"op": "remote_arrive", "requests": [a1]},
                                                                               {"op": "remote_arrive", "requests": [b1, a2]}, {"op": "remote_arrive", "requests": [_req(1004, "Cy", "Delta"), a1, a2, b1]}, {"op": "flush_deferred", "force": True}],
        "server_terminal_row_drops_a_deferred_request": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remote_arrive", "requests": [dict(a1, state="completed"), b1]},
                                                         {"op": "flush_deferred", "force": True}],
        "deferred_adds_survive_a_restart_but_playing_does_not": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "restart"},
                                                                 {"op": "flush_deferred"}, {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a2]}, {"op": "flush_deferred", "force": True}],
        "defer_setting_off_adds_at_once_and_deferred_ones_stay_held": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a1]}, {"op": "config", "defer": False},
                                                                       {"op": "remote_arrive", "requests": [a1, a2, b1]}, {"op": "flush_deferred", "force": True}],
        "deferred_duets_and_waitlist_rows": [dict(cfg, defer=True, waitlist=True, limit_pending_max=2), {"op": "set_playing", "playing": True},
                                             {"op": "remote_arrive", "requests": [_req(1001, "Amber & Delores", "A"), _waiting(1002, "Ada", "Bravo"), _req(1003, "Delores", "C"), _req(1004, "Delores", "D")]},
                                             {"op": "waitlist_add", "request_id": 1002}, {"op": "add_song", "singer": "Delores", "title": "Host"}, {"op": "flush_deferred", "force": True}],
        "host_remove_and_accepting_off_with_deferred": [dict(cfg, defer=True), {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [a1]}, {"op": "remote_arrive", "requests": [b1]},
                                                         {"op": "config", "requests_accepting": False}, {"op": "remote_arrive", "requests": [a1, a2]}, {"op": "flush_deferred", "force": True}],
        "waitlist_add_of_a_request_that_is_also_held_excludes_its_own_copy": [dict(cfg, defer=True, waitlist=True, limit_pending_max=2), {"op": "remote_arrive", "requests": [a1]}, {"op": "set_playing", "playing": True},
                                                                              {"op": "remote_arrive", "requests": [a2]}, {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo")]}, {"op": "waitlist_add", "request_id": 1002}],
        # --- slice E: rename and merge of singers
        "rename_refusals_and_plain_renames": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1004, "Cy", "Delta")]}, {"op": "rename_singer", "singer": "S1", "name": "bob"}, {"op": "rename_singer", "singer": "S1", "name": ""},
                                              {"op": "rename_singer", "singer": "S1", "name": "x" * 61}, {"op": "rename_singer", "singer": "S1", "name": "Bad\nName"}, {"op": "rename_singer", "singer": "S1", "name": " Ada "},
                                              {"op": "rename_singer", "singer": "S1", "name": "Ada Quinn"}, {"op": "rename_singer", "singer": "S9", "name": "Z"}, {"op": "rename_singer", "singer": "S2", "name": "BOB"},
                                              {"op": "rename_singer", "singer": "Cy", "name": "Cyrus"}, {"op": "remote_arrive", "requests": [_req(1005, "cy", "Echo"), _req(1006, "Ada", "Fox")]}],
        "rename_merge_keeps_the_oldest_row_and_appends_songs": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C"), _req(1004, "Bob", "D")]}, {"op": "rename_merge", "singer": "S3", "name": "bob"},
                                                                {"op": "remote_arrive", "requests": [_req(1005, "Cy", "E"), _req(1006, "Bob", "F")]}, {"op": "rename_merge", "singer": "S1", "name": "Ada"},
                                                                {"op": "rename_merge", "singer": "S1", "name": "ada"}, {"op": "rename_merge", "singer": "S7", "name": "Nobody"}],
        "merged_row_takes_the_later_slot_when_a_member_already_sang": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C"), _req(1004, "Dee", "D")]}, {"op": "complete_song", "entry": "R1023"},
                                                                       {"op": "rename_merge", "singer": "S1", "name": "Cy"}, {"op": "remote_arrive", "requests": [_req(1005, "Ada", "E")]}],
        "merge_keeps_the_marker_and_combines_flags": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C")]}, {"op": "skip_singer", "singer": "S2", "skipped": True}, {"op": "rotation_advance", "singer": "S1"},
                                                      {"op": "rename_merge", "singer": "S2", "name": "Ada"}, {"op": "rename_merge", "singer": "S2", "name": "ADA"}],
        "merge_with_a_locked_newcomer": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C")]}, {"op": "move_singer", "singer": "S3", "where": "top"}, {"op": "rotation_lock"},
                                         {"op": "remote_arrive", "requests": [_req(1004, "Eve", "E"), _req(1005, "Flo", "F")]}, {"op": "rename_merge", "singer": "S4", "name": "ada"}, {"op": "rename_merge", "singer": "S5", "name": "Bob"}],
        "retired_name_attaches_to_the_survivor_until_a_restart": [cfg, {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "rename_merge", "singer": "S2", "name": "Ada"}, {"op": "remote_arrive", "requests": [_req(1003, "Bob", "C"), _req(1004, "bob", "D")]},
                                                                  {"op": "restart"}, {"op": "remote_arrive", "requests": [_req(1005, "Bob", "E")]}],
        "alias_chains_collapse": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C")]}, {"op": "rename_merge", "singer": "S1", "name": "Alpha"}, {"op": "rename_merge", "singer": "S3", "name": "Cy2"},
                                  {"op": "rename_merge", "singer": "S1", "name": "Bob"}, {"op": "remote_arrive", "requests": [_req(1004, "Ada", "D"), _req(1005, "alpha", "E"), _req(1006, "Cy", "F")]}],
        "rename_rewrites_held_rows": [dict(cfg, defer=True, waitlist=True, limit_pending_max=3), {"op": "remote_arrive", "requests": [a1]}, {"op": "remote_arrive", "requests": [_waiting(1011, "Ada", "W"), _waiting(1012, "Bob", "X")]},
                                      {"op": "set_playing", "playing": True}, {"op": "remote_arrive", "requests": [_waiting(1011, "Ada", "W"), _waiting(1012, "Bob", "X"), _req(1013, "Ada", "H"), _req(1014, "Dee", "I")]},
                                      {"op": "rename_merge", "singer": "S1", "name": "Ada Q"}, {"op": "waitlist_add", "request_id": 1011}, {"op": "flush_deferred", "force": True}, {"op": "waitlist_add", "request_id": 1012}],
        "waitlist_rows_listed_under_a_retired_name_are_mapped": [dict(cfg, waitlist=True), {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "rename_merge", "singer": "S2", "name": "Ada"},
                                                                 {"op": "remote_arrive", "requests": [_waiting(1003, "Bob", "C"), _waiting(1004, "Zed", "Z")]}, {"op": "waitlist_add", "request_id": 1003}],
        "rotation_advance_for_a_singer_that_left_the_queue_still_selects": [cfg, {"op": "remote_arrive", "requests": [a1, b1, _req(1023, "Cy", "C")]}, {"op": "rename_merge", "singer": "S2", "name": "Ada"}, {"op": "rotation_advance", "singer": "S2"},
                                                                            {"op": "rotation_advance", "singer": "Ada"}, {"op": "rotation_advance", "singer": "S9"}],
        "a_held_waitlist_add_does_not_expire_empty_slots": [dict(cfg, defer=True, waitlist=True), {"op": "remote_arrive", "requests": [a1, b1]}, {"op": "remove_song", "entry": "R1003"}, {"op": "set_playing", "playing": True},
                                                            {"op": "remote_arrive", "requests": [_waiting(1002, "Ada", "Bravo")]}, {"op": "tick", "seconds": 400}, {"op": "waitlist_add", "request_id": 1002},
                                                            {"op": "set_playing", "playing": False}, {"op": "flush_deferred"}],
        "merge_moves_the_marker_onto_the_surviving_row": [cfg, {"op": "remote_arrive", "requests": [_req(1001, "Ada", "A"), _req(1002, "Bob", "B"), _req(1023, "Cy", "C"), _req(1004, "Dee", "D")]}, {"op": "move_singer", "singer": "S1", "where": "bottom"},
                                                          {"op": "rename_merge", "singer": "S3", "name": "Ada"}],
        "accepting_off_blocks_new_arrivals": [cfg, {"op": "config", "requests_accepting": False}, {"op": "remote_arrive", "requests": [a1]},
                                              {"op": "config", "requests_accepting": True}, {"op": "remote_arrive", "requests": [a1]}],
    }


def uses_waitlist(stream) -> bool:
    return any(e.get("op", "").startswith("waitlist_") or e.get("waitlist") or any(r.get("state") == "waiting" for r in e.get("requests", [])) for e in stream)


def core_cases() -> dict[str, list[dict]]:
    """The adversarial cases inside the Rust model's declared scope. The waitlist is modelled since Stage B step 2, so this is every case
    (``uses_waitlist`` is kept for callers that want to tell the two apart)."""
    return dict(adversarial_cases())


def generate_stream(seed: int, length: int = 40, profile: str = "full") -> list[dict]:
    """A seeded random stream that respects the lifecycle rules: it drives a scratch world while choosing, so it only names
    entities that exist (plus a few deliberate stale references, which must be refused identically by every implementation)."""
    rng = random.Random(seed)
    world = World(queue_mode=rng.choice(["rotation", "classic"]), limit=rng.choice([2, 3, 20]))
    wl = rng.random() < 0.5 and profile != "core"
    stream = [{"op": "config", "queue_mode": world.settings["queue_mode"], "limit_pending_max": world.settings["limit_pending_max"], "waitlist": wl}]
    if profile != "core" and rng.random() < 0.2:
        stream[0]["rotation_locked"] = True  # a lock saved from an earlier session: only counts while the marked singer is not next

    def who():
        return rng.choice(DUETS) if profile != "core" and rng.random() < 0.3 else rng.choice(SINGERS)
    world.apply(stream[0])
    next_rid = 5000
    arrived: list[dict] = []

    def emit(ev):
        stream.append(ev)
        world.apply(ev)

    for _ in range(length):
        snap = world.snapshot()
        entries = [s["id"] for q in snap["queue"] for s in q["songs"]]
        singers = [q["id"] for q in snap["queue"]]
        choices = ["arrive"] * 5 + ["relist"] * 3 + ["add_local"] * 2 + ["tick"]
        if entries:
            choices += ["remove_song", "move_song", "complete"] * 2
        if singers:
            choices += ["skip", "move_singer", "advance"] * 2 + ["remove_singer"]
        if snap["waitlist"] and profile != "core":
            choices += ["wl_add", "wl_remove"]
        if snap["removed_tonight"] and profile != "core":
            choices += ["wl_restore"]
        choices += ["restart", "stale_ref"]
        if profile != "core":  # waitlist pressure: re-lists in other shapes, toggling the setting, stale ids, id reuse
            choices += ["term", "term", "term_stale", "term_reuse", "ordr", "ordr", "ordr", "ordr", "ids", "ids", "ids", "play", "play", "flush", "flush", "defer_flip", "rename", "rename", "rename_merge", "rename_merge"]
            choices += ["lock", "lock", "lock", "wl_relist", "wl_relist", "wl_as_pending", "wl_flip", "wl_stale", "wl_reuse", "wl_flags", "wl_add_hot", "wl_both", "wl_both", "wl_old", "wl_old"]
            if snap["waitlist"]:
                choices += ["wl_add_hot"] * 2
        if profile == "keyed":  # entries that carry a permanent host key, and stale terminal rows that reuse their id with every kind of key/source/title/singer
            choices += ["hostkey"] * 3 + ["term_keyed"] * 5
        pick = rng.choice(choices)
        if pick == "arrive":
            batch = []
            for _i in range(rng.randint(1, 3)):
                next_rid += 1
                r = _req(next_rid, who(), rng.choice(TITLES), key=rng.choice([0, 0, 2, -3]), tempo=rng.choice([0, 0, 10, -20]))
                if profile == "core" and rng.random() < 0.2:
                    r["singer"] = rng.choice([r["singer"].lower(), r["singer"].upper()])
                if wl and rng.random() < 0.4:
                    r = dict(r, state="waiting", pending_reason="rotation_full")
                arrived.append(r)
                batch.append(r)
            emit({"op": "remote_arrive", "requests": batch})
        elif pick == "relist" and arrived:
            emit({"op": "remote_arrive", "requests": [dict(r, key=rng.choice([r["key"], 1]), tempo=rng.choice([r["tempo"], 5])) for r in rng.sample(arrived, min(len(arrived), rng.randint(1, 5)))]})
        elif pick == "add_local":
            emit({"op": "add_song", "singer": who(), "title": rng.choice(TITLES) + str(rng.randint(1, 3))})
        elif pick == "tick":
            emit({"op": "tick", "seconds": rng.choice([1, 30, 400])})
        elif pick == "remove_song" and entries:
            emit({"op": "remove_song", "entry": rng.choice(entries)})
        elif pick == "move_song" and entries:
            emit({"op": "move_song", "entry": rng.choice(entries), "where": rng.choice(["up", "down", "top", "bottom"])})
        elif pick == "complete" and entries:
            emit({"op": "complete_song", "entry": rng.choice(entries)})
        elif pick == "skip" and singers:
            emit({"op": "skip_singer", "singer": rng.choice(singers), "skipped": rng.random() < 0.6})
        elif pick == "move_singer" and singers:
            emit({"op": "move_singer", "singer": rng.choice(singers), "where": rng.choice(["up", "down", "top", "bottom"])})
        elif pick == "advance" and singers:
            emit({"op": "rotation_advance", "singer": rng.choice(singers)})
        elif pick == "remove_singer" and singers:
            emit({"op": "remove_singer", "singer": rng.choice(singers)})
        elif pick == "wl_add" and snap["waitlist"]:
            emit({"op": "waitlist_add", "request_id": int(rng.choice(sorted(snap["waitlist"])))})
        elif pick == "wl_remove" and snap["waitlist"]:
            emit({"op": "waitlist_remove", "request_id": int(rng.choice(sorted(snap["waitlist"])))})
        elif pick == "wl_restore" and snap["removed_tonight"]:
            emit({"op": "waitlist_restore", "request_id": int(rng.choice(sorted(snap["removed_tonight"])))})
        elif pick == "lock":
            emit({"op": "rotation_lock"} if rng.random() < 0.8 else {"op": "config", "rotation_locked": rng.random() < 0.5})
        elif pick == "wl_relist" and arrived:
            # any earlier row again, as a waiting row (the server keeps listing what the host has not decided)
            emit({"op": "remote_arrive", "requests": [dict(r, state="waiting", pending_reason=rng.choice(["rotation_full", "host_not_accepting", "singer_limit_waitlist"])) for r in rng.sample(arrived, min(len(arrived), rng.randint(1, 4)))]})
        elif pick == "wl_as_pending" and arrived:
            # the row stops being 'waiting' (server accepted it, or a pending_reason without a state)
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [dict(r, state=rng.choice(["pending", "accepted", "failed", "failed_needs_review", "", "delivered", "active"]), pending_reason=rng.choice(["", "x"]), **rng.choice([{}, {"sent": True}, {"added_at": 7}, {"queued_at": 3}]))]})
        elif pick == "wl_both" and arrived:
            # the same id twice in one poll: held as waiting AND offered as a normal row
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [dict(r, state="waiting", pending_reason="rotation_full"), dict(r)]})
        elif pick == "wl_flip":
            wl = not wl
            emit({"op": "config", "waitlist": wl})
        elif pick == "wl_old":
            # a waiting row whose request time is older than the stale cutoff, in each timestamp shape the app reads (number, ISO text with
            # and without an offset, a too-small number that is ignored), under several `waitlist_stale_hours` values
            if rng.random() < 0.4:
                emit({"op": "config", "waitlist_stale_hours": rng.choice([0, 1, 6, 24, 48, 168, 500, "bad"])})
            base = dict(rng.choice(arrived)) if arrived and rng.random() < 0.5 else _req(rng.randint(6000, 6030), rng.choice(SINGERS), rng.choice(TITLES))
            age = rng.choice([30, 4000, 90000, 200000, 700000])
            at = 1_700_000_000.0 + len(stream) - age
            iso = __import__("datetime").datetime.fromtimestamp(at, __import__("datetime").timezone.utc)
            field = rng.choice(["received_at_server", "waitlisted_at", "requested_at", "created_at", "ts", "time"])
            shape = rng.choice(["num", "z", "offset", "small", "str_num"])
            value = {"num": at, "z": iso.strftime("%Y-%m-%dT%H:%M:%SZ"), "offset": iso.astimezone(__import__("datetime").timezone(__import__("datetime").timedelta(hours=-5))).isoformat(), "small": 12345.0, "str_num": str(int(at))}[shape]
            base.pop("request_time", None)
            emit({"op": "remote_arrive", "requests": [dict(base, state="waiting", pending_reason="rotation_full", **{field: value})]})
        elif pick == "wl_stale":
            emit({"op": rng.choice(["waitlist_add", "waitlist_remove", "waitlist_restore"]), "request_id": rng.choice([999999, 5001])})
        elif pick == "wl_reuse" and arrived:
            # an old id comes back for a different song, as a waiting row
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [dict(r, title=rng.choice(TITLES) + "X", artist="Other", state="waiting", pending_reason="rotation_full")]})
        elif pick == "wl_flags" and arrived:
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [dict(r, state="waiting", pending_reason="rotation_full", **rng.choice([{"sent": True}, {"delivered": 1}, {"added_at": 7}, {}]))]})  # lifecycle state outranks transport flags
        elif pick == "wl_add_hot" and snap["waitlist"]:
            emit({"op": "waitlist_add", "request_id": int(rng.choice(sorted(snap["waitlist"])))})
        elif pick == "ordr" and arrived:
            base = 1_700_000_000 + rng.randint(0, 80)
            def stamp():
                return rng.choice([0, None, "", 500_000_000_000, base, base * 1000, base * 1000 + 500, str(base * 1000), "abc", -5, 1_700_000_000_000 + rng.randint(0, 80_000)])
            rows = []
            for r in rng.sample(arrived, min(len(arrived), rng.randint(1, 4))):
                row = dict(r)
                if rng.random() < 0.6:
                    row["sort_order"] = rng.choice([None, 0, 1, 2, 5, "3", "", "x", 2.5, True, -1])
                if rng.random() < 0.7:
                    row["host_order_updated_at"] = stamp()
                    row["singer_order_updated_at"] = stamp()
                    row["order_revision"] = rng.choice([0, 1, 2, 7, "5", "x", 3.7, None])
                    row[rng.choice(["last_order_source", "order_source"])] = rng.choice(["host", "singer", "server", "HOST", "other", "", " Singer "])
                rows.append(row)
            emit({"op": "remote_arrive", "requests": rows})
        elif pick == "rename" and singers:
            emit({"op": "rename_singer", "singer": rng.choice(singers), "name": rng.choice(SINGERS + ["Zed", " zed ", "ADA", "", "x" * 61, "Q\tR"])})
        elif pick == "rename_merge" and singers:
            emit({"op": "rename_merge", "singer": rng.choice(singers), "name": rng.choice(SINGERS + ["Zed", "ada", "BOB ", "Ada  Quinn"])})
        elif pick == "play":
            emit({"op": "set_playing", "playing": rng.random() < 0.6})
        elif pick == "flush":
            emit({"op": "flush_deferred", "force": rng.random() < 0.5})
        elif pick == "defer_flip":
            emit({"op": "config", "defer": rng.random() < 0.7})
        elif pick == "ids" and arrived:
            rows = []
            for r in rng.sample(arrived, min(len(arrived), rng.randint(1, 3))):
                row = dict(r)
                if rng.random() < 0.7:
                    row[rng.choice(["singer_session_id", "session_id"])] = rng.choice([0, 1, 2, 5, "5", "x", 3.9, -2, None, ""])
                if rng.random() < 0.7:
                    row[rng.choice(["singer_id", "singer_uid"])] = rng.choice(["X", "Y", " X ", 5, "", None])
                if wl and rng.random() < 0.6:
                    row = dict(row, state="waiting", pending_reason="rotation_full")
                rows.append(row)
            emit({"op": "remote_arrive", "requests": rows})
        elif pick == "term" and arrived:
            r = rng.choice(arrived)
            how = rng.choice([{"state": "completed"}, {"state": "removed"}, {"state": "sung"}, {"removed_at": 9}, {"completed_at": 9}, {"removed_at": 0}, {"state": "skipped"}])
            batch = [dict(r, **how)] + ([dict(rng.choice(arrived))] if rng.random() < 0.4 else [])
            emit({"op": "remote_arrive", "requests": batch})
        elif pick == "term_stale" and arrived:
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [r]})
        elif pick == "term_reuse" and arrived:
            r = rng.choice(arrived)
            emit({"op": "remote_arrive", "requests": [dict(r, state=rng.choice(["completed", "removed"]))]})
            emit({"op": "remote_arrive", "requests": [dict(r, title=rng.choice(TITLES) + "Z", artist="Other")]})
        elif pick == "hostkey" and entries:
            remote = [e for e in entries if str(e).startswith("R")]
            if remote:
                emit({"op": "set_host_key", "entry": rng.choice(remote), "key": rng.choice(["K1", "K2", " K1 ", "host:3"])})
        elif pick == "term_keyed" and arrived:
            r = rng.choice(arrived)
            row = dict(r, state=rng.choice(["completed", "removed", "sung"]))
            kind = rng.choice(["none", "idem_same", "idem_other", "hrk_same", "hrk_other", "both", "empty"])
            if kind == "idem_same":
                row["idempotency_key"] = rng.choice(["K1", "host:3"])
            elif kind == "idem_other":
                row["idempotency_key"] = "OTHER"
            elif kind == "hrk_same":
                row["host_request_key"] = rng.choice(["K1", "K2"])
            elif kind == "hrk_other":
                row["host_request_key"] = "NOPE"
            elif kind == "both":
                row["idempotency_key"] = "K2"
                row["host_request_key"] = "K1"
            elif kind == "empty":
                row["idempotency_key"] = "  "
            src = rng.choice([None, None, "host_manual", "phone", "Web", " HOST_MANUAL "])
            if src is not None:
                row[rng.choice(["request_source", "source"])] = src
            if rng.random() < 0.4:
                row["title"] = rng.choice(TITLES) + rng.choice(["", "Z", " (live)"])
            if rng.random() < 0.3:
                row["singer"] = rng.choice(SINGERS + [row["singer"].upper(), row["singer"] + "!"])
            emit({"op": "remote_arrive", "requests": [row]})
        elif pick == "restart":
            emit({"op": "restart"})
        elif pick == "stale_ref":
            emit({"op": "remove_song", "entry": "R999999"})
    return stream


# ------------------------------------------------------------------------------------------------- log extraction
# Which operations a real log can and cannot reconstruct (also in the doc).
LOG_RECONSTRUCTS = {
    "remote_arrive": "REQUEST-DIAG status=received (request id, singer, artist, title, key): the arrival, not the server's whole row list",
    "remove_song": "REMOTE-TOMBSTONE created reason=host_remove_song/waiting_for_add_cleared etc. (which request, not which UI action)",
    "complete_song": "REMOTE-TOMBSTONE created status=completed / REQUEST-LIFECYCLE completion queued",
    "remove_singer": "tombstones with reason=host_remove_singer (one per song; the singer removal itself is not logged by id)",
}
LOG_CANNOT = ["move_singer / move_song (only a QUEUE_SYNC_AUTHORITY order, not the host gesture)", "skip_singer", "add_song (host-local adds carry no request id and no title)",
              "rotation_advance (QUEUE-STATE shows the result only)", "waitlist_* (WAITING-FOR-ADD lines carry ids but not the full request)",
              "restart (visible as a new [LAUNCH]; reconstructed here from file boundaries only)",
              "the server's full row list at each poll (only the rows that were acted on are logged)", "wall-clock gaps between events"]


def extract_stream(paths: list[str]) -> tuple[list[dict], dict]:
    """Build a replay stream from real logs, read-only. Returns (stream, coverage)."""
    import re
    sys.path.insert(0, str(REPO / "tools"))
    import queue_replay as qr  # the log parser from Stage B0

    line_re = re.compile(r"\[REQUEST-DIAG\] request_id=(\d+) singer='([^']*)' artist='([^']*)' title='([^']*)'.*?status=received")
    stream: list[dict] = [{"op": "config", "queue_mode": "rotation", "limit_pending_max": 20}]
    seen_arrival: set[int] = set()
    counts = {"lines": 0, "arrive": 0, "arrive_repeat_skipped": 0, "remove": 0, "complete": 0, "remove_singer": 0, "unsupported_kinds": {}}
    for path in paths:
        p = Path(path)
        if stream and len(stream) > 1:
            stream.append({"op": "restart"})
        with open(p, encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                counts["lines"] += 1
                m = line_re.search(line)
                if m and int(m.group(1)) >= qr.REAL_ID_MIN:
                    rid = int(m.group(1))
                    if rid in seen_arrival:
                        counts["arrive_repeat_skipped"] += 1
                        continue
                    seen_arrival.add(rid)
                    stream.append({"op": "remote_arrive", "requests": [_req(rid, m.group(2), m.group(4), m.group(3))]})
                    counts["arrive"] += 1
                    continue
                ev = qr.parse_line(line, date="", seq=i)
                if ev is None:
                    continue
                kind = ev["kind"]
                if kind == "tombstone_created" and ev.get("id") and ev["id"] >= qr.REAL_ID_MIN:
                    ref = f"R{ev['id']}"
                    reason = ev.get("reason", "")
                    if ev["id"] not in seen_arrival:
                        continue
                    if reason == "song_completed" or "status=completed" in line:
                        stream.append({"op": "complete_song", "entry": ref}); counts["complete"] += 1
                    elif reason == "host_remove_singer":
                        stream.append({"op": "remove_song", "entry": ref}); counts["remove_singer"] += 1
                    else:
                        stream.append({"op": "remove_song", "entry": ref}); counts["remove"] += 1
                elif kind not in ("tombstone_poll_ignored", "tombstone_reuse", "dedup", "queue_insert"):
                    counts["unsupported_kinds"][kind] = counts["unsupported_kinds"].get(kind, 0) + 1
    removed_ids = {int(e["entry"][1:]) for e in stream if e["op"] in ("remove_song", "complete_song")}
    final = run_stream(PythonImpl(), stream)[-1]["snapshot"]["lifecycle"]
    arrived_ids = {r["request_id"] for e in stream if e["op"] == "remote_arrive" for r in e["requests"]}
    replay = {
        "arrived_requests": len(arrived_ids), "logged_removed_or_completed": len(removed_ids),
        "replay_final_removed_or_completed": sum(1 for r in removed_ids if final.get(str(r), {}).get("state") in ("removed", "completed")),
        "RESURRECTED_after_replay": sorted(r for r in removed_ids if final.get(str(r), {}).get("state") == "in_queue"),
        "arrived_not_in_final_state": sorted(r for r in arrived_ids if str(r) not in final)[:20],
    }
    coverage = {
        "replay": replay, "events": len(stream), **{k: v for k, v in counts.items() if k != "unsupported_kinds"}, "logged_but_not_replayable": counts["unsupported_kinds"],
        "reconstructs": LOG_RECONSTRUCTS, "cannot_reconstruct": LOG_CANNOT,
    }
    return stream, coverage


# ----------------------------------------------------------------------------------------------------- command line
def fingerprint(streams: list[list[dict]]) -> str:
    """sha256 over every snapshot of every stream: identical across processes (different PYTHONHASHSEED) iff nothing nondeterministic leaks in."""
    h = hashlib.sha256()
    for stream in streams:
        for step in run_stream(PythonImpl(), stream):
            h.update(canonical(step).encode())
    return h.hexdigest()


def determinism_check(stream: list[dict]) -> dict:
    return compare(stream, PythonImpl(), PythonImpl())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("corpus"); c.add_argument("--seeds", type=int, default=20); c.add_argument("--length", type=int, default=40)
    c.add_argument("--fingerprint", action="store_true", help="print only a hash of all snapshots (compare across PYTHONHASHSEED values)")
    q = sub.add_parser("parity", help="Python vs Rust over the in-scope corpus"); q.add_argument("--seeds", type=int, default=100); q.add_argument("--length", type=int, default=40)
    q.add_argument("--profile", default="full", choices=["core", "full", "keyed"]); q.add_argument("--stream", help="also compare this JSONL stream (e.g. from extract)")
    p = sub.add_parser("play"); p.add_argument("file")
    x = sub.add_parser("extract"); x.add_argument("logs", nargs="+"); x.add_argument("--out")
    args = ap.parse_args(argv)
    load_app_module()
    if args.cmd == "corpus" and args.fingerprint:
        print("FINGERPRINT", fingerprint(list(adversarial_cases().values()) + [generate_stream(i, args.length) for i in range(args.seeds)]))
        return 0
    if args.cmd == "corpus":
        bad = 0
        for name, stream in adversarial_cases().items():
            r = determinism_check(stream)
            print(f"{'ok ' if r['equal'] else 'BAD'} adversarial {name} ({r['steps']} steps)")
            bad += not r["equal"]
        for seed in range(args.seeds):
            stream = generate_stream(seed, args.length)
            r = determinism_check(stream)
            print(f"{'ok ' if r['equal'] else 'BAD'} seed {seed} ({r['steps']} steps)")
            bad += not r["equal"]
        return 1 if bad else 0
    if args.cmd == "parity":
        bad = 0
        streams = list(core_cases().items())
        streams += [(f"seed{i}", generate_stream(i, args.length, args.profile)) for i in range(args.seeds)]
        if args.stream:
            streams.append(("stream:" + args.stream, [json.loads(l) for l in Path(args.stream).read_text().splitlines() if l.strip()]))
        for name, stream in streams:
            r = compare(stream, PythonImpl(), RustImpl())
            if not r["equal"]:
                bad += 1
                print(f"DIFF {name}: {json.dumps(r['first_divergence'], default=str)[:600]}")
                if os.environ.get("QS_DUMP_DIFF_DIR"):
                    Path(os.environ["QS_DUMP_DIFF_DIR"], f"{name.replace(':', '_')}.jsonl").write_text("\n".join(json.dumps(e) for e in stream) + "\n")
        print(f"parity: {len(streams) - bad}/{len(streams)} identical")
        return 1 if bad else 0
    if args.cmd == "play":
        stream = [json.loads(l) for l in Path(args.file).read_text().splitlines() if l.strip()]
        for ev, step in zip(stream, run_stream(PythonImpl(), stream)):
            print(json.dumps({"event": ev, **step}, sort_keys=True, default=str))
        return 0
    stream, cov = extract_stream(args.logs)
    if args.out:
        Path(args.out).write_text("\n".join(json.dumps(e, sort_keys=True) for e in stream) + "\n")
    print(json.dumps(cov, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
