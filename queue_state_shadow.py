"""Queue-state shadow (Stage B M2): around each server reconcile, a separate low-priority process (Rust ``singws-queue-state``) is given the queue as it
was BEFORE the reconcile and the rows the server sent, and its resulting queue is compared with the one the app actually ended up with. A difference is logged.

SHADOW ONLY. Python's queue is always the one in use; nothing here changes it, sends anything or blocks the reconcile beyond two cheap snapshots. Setting
``queue_state_shadow`` (default True). Every failure is swallowed; a missing helper is skipped without a log line (apart from the one launch line).

Why it cannot cry wolf about operations the Rust model does not know: it resynchronises from the app's real state before EVERY checked reconcile (the helper
is told to ``load`` the pre-state), so edits made by drag/undo/rename/other code between two reconciles never count. A reconcile is not checked at all when
it touches something the model does not cover: the waitlist (setting on, a ``waiting``/failed row, or the waitlist/attention/unmatched sets changing while it
ran), deferred intake, rotation lock, duets, server-terminal rows, ``sort_order``, or a clear window (rows the background intake is adding, and new KaraFun rows, are left out of the comparison). Library-match failures show up as a
change of the waitlist/attention sets and are skipped the same way.

At most one check per ``INTERVAL_S``. Log lines (grep ``QUEUE-STATE-SHADOW``):
  ``enabled available=0/1``              once per launch
  ``first check clean (...)``            once per launch, the first comparison that ran and agreed
  ``MISMATCH <path>: app=<summary> rust=<summary>``   each distinct difference once per session, at most ``MAX_LOGGED``; values are lengths/hashes, never names or titles
  ``skipped: <reason>``                  the helper failed or answered nonsense
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

HELPER_NAME = "singws-queue-state"
TIMEOUT_S = 20.0
INTERVAL_S = 30.0
MAX_LOGGED = 20
MAX_SINGERS = 400
MAX_SONGS = 3000
_seen: set[str] = set()
_last_started = 0.0
_helper_cache: list = []
_clean_noted = False
_lock = threading.Lock()
_skip_counts: dict = {}
_LOG = None                     # the app's log function, remembered from announce()
_skips_logged_at = 0.0
SKIP_REPORT_EVERY = 25          # one summary line per this many skipped reconciles, at most one per ten minutes


def _skipped(reason: str, log=None) -> None:
    """Count why a reconcile was not checked (counts only, never names) and now and then say so: a shadow that checks nothing is invisible otherwise."""
    global _skips_logged_at
    _skip_counts[reason] = _skip_counts.get(reason, 0) + 1
    total = sum(_skip_counts.values())
    now = time.monotonic()
    if log is not None and total % SKIP_REPORT_EVERY == 0 and now - _skips_logged_at >= 600.0:
        _skips_logged_at = now
        _say(log, "not checked so far: " + ", ".join(f"{k}={v}" for k, v in sorted(_skip_counts.items(), key=lambda kv: -kv[1])[:8]))
    return None

# 2026-11-27: the Rust model now covers server-terminal rows (removed / completed / sung, removed_at / completed_at), sort_order and the order timestamps, rows that left host
# intake (sent / delivered / added_at / queued_at) and the "skipped" / "active" / "delivered" states (replay parity 239/239 on core, full and keyed streams). Real server lists
# always carry such rows, so skipping them meant a whole show of reconciles went unchecked. Still skipped: the waitlist's own states, duets, KaraFun rows.
_UNSUPPORTED_ROW_KEYS = ()
_UNSUPPORTED_STATES = {"waiting", "failed", "failed_needs_review"}


def waitlist_enabled(settings) -> bool:
    """Setting ``queue_state_shadow_waitlist`` (default ON since 2026-12-08): also check reconciles while the waitlist is on or holds rows. The model covers the waitlist since Stage B
    step 2, but this has only been proven offline against the replay, so a show's log is what proves it agrees: look for MISMATCH lines."""
    return bool((settings or {}).get("queue_state_shadow_waitlist", True))


def enabled(settings) -> bool:
    return bool((settings or {}).get("queue_state_shadow", True))


def driver_mode(settings) -> str:
    """Setting ``queue_state_driver``: ``"off"``, ``"dry_run"`` (the app default: log what it would do) or ``"apply"``. Anything else is off."""
    mode = str((settings or {}).get("queue_state_driver", "off") or "off").strip().lower()
    return mode if mode in ("dry_run", "apply") else "off"


def find_helper() -> Path | None:
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x86_64"
    candidates: list[Path] = []
    override = os.environ.get("SINGWS_QUEUE_STATE_BIN")
    if override:
        candidates.append(Path(override))
    for root in (getattr(sys, "_MEIPASS", None),
                 Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else None,
                 Path(__file__).resolve().parent):
        if root:
            root = Path(root)
            candidates += [root / HELPER_NAME, root / "Frameworks" / HELPER_NAME, root / "native" / "singws_queue_state" / arch / HELPER_NAME]
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def _helper() -> Path | None:
    if not _helper_cache:
        _helper_cache.append(find_helper())
    return _helper_cache[0]


def announce(settings, log) -> str:
    """One line per launch: on or off, and whether the helper is there (a quiet shadow otherwise says nothing when everything agrees)."""
    global _LOG
    _LOG = log
    try:
        text = f"enabled available={int(find_helper() is not None)}" if enabled(settings) else "off (queue_state_shadow=false)"
        if driver_mode(settings) != "off":
            text += f" driver={driver_mode(settings)}"
        log(f"[QUEUE-STATE-SHADOW] {text}")
        return text
    except Exception:  # noqa: BLE001
        return ""


class Unsnapshottable(Exception):
    """Skip this reconcile quietly."""


def _is_duet_name(name: str) -> bool:
    low = f" {name.lower()} "
    return any(t in low for t in ("&", "+", "/", ",", " and ", " with ", " w/", "/w "))


def check_rows(rows, allow_waitlist_states: bool = False) -> None:
    """Raises Unsnapshottable when a row uses something the Rust model does not cover."""
    if not isinstance(rows, list) or len(rows) > 500:
        raise Unsnapshottable("rows")
    for r in rows:
        if not isinstance(r, dict):
            continue
        state = str(r.get("state", "") or "").strip().lower()
        if state in _UNSUPPORTED_STATES and not allow_waitlist_states:
            raise Unsnapshottable("row state")
        if any(r.get(k) not in (None, "", 0, "0") for k in _UNSUPPORTED_ROW_KEYS):
            raise Unsnapshottable("row field")
        if _is_duet_name(str(r.get("singer", "") or "")):
            raise Unsnapshottable("duet")
        blob = " ".join(str(r.get(k) or "") for k in ("selected_source", "provider", "source_provider", "selected_version", "selected_brand", "brand", "version", "provider_track_id", "selected_disc_id")).lower()
        if "karafun" in blob or blob.strip().startswith("kf_"):
            raise Unsnapshottable("karafun row")


_PROVIDER_KEYS = ("selected_source", "provider", "source_provider", "selected_version", "selected_brand", "brand", "version", "provider_track_id", "selected_disc_id")


def _is_karafun_row(row: dict) -> bool:
    blob = " ".join(str(row.get(k) or "") for k in _PROVIDER_KEYS).lower()
    return "karafun" in blob or blob.strip().startswith("kf_")


def _inflight(app) -> set:
    ids = object.__getattribute__(app, "__dict__").get("_remote_request_intake_inflight")
    return set(ids) if isinstance(ids, set) else set()


def _queued_ids(queue) -> set:
    out = set()
    for singer in queue or []:
        for e in (singer.get("songs") or []) if isinstance(singer, dict) else []:
            try:
                out.add(int((e.get("remote_request_id") if "remote_request_id" in e else e.get("rid")) or 0))
            except (AttributeError, TypeError, ValueError):
                pass
    return out - {0}


def comparable_rows(rows: list, queued: set, inflight: set) -> list:
    """The rows this reconcile acted on by itself. The live app adds a NEW request on a background thread after the reconcile returns, so rows being added are
    left out, and so are new KaraFun rows (the model has no KaraFun add). Rows already queued, finished or waiting are kept, with the provider names blanked."""
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        state = str(r.get("state", "") or "").strip().lower()
        finished = state in {"removed", "completed", "sung"} or bool(r.get("removed_at")) or bool(r.get("completed_at"))
        rid = _rid_of(r)
        karafun = _is_karafun_row(r)
        if not finished and state not in _UNSUPPORTED_STATES and rid not in queued and (rid in inflight or karafun):
            continue
        out.append({k: v for k, v in r.items() if k not in _PROVIDER_KEYS} if karafun else dict(r))
    return out


def _guard(app) -> tuple:
    """What changes if the reconcile did something the model does not know (waitlist, attention, unmatched, deferred)."""
    d = object.__getattribute__(app, "__dict__")
    settings = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    waiting = None if waitlist_enabled(settings) else d.get("_waiting_for_add_requests")  # opt-in: the waitlist and attention sets are modelled and compared
    attention = None if waitlist_enabled(settings) else d.get("_remote_attention_requests")
    unmatched = d.get("_unmatched_remote_request_ids")
    deferred = d.get("_deferred_remote_adds")
    return (len(waiting) if isinstance(waiting, dict) else 0, len(attention) if isinstance(attention, dict) else 0,
            len(unmatched) if isinstance(unmatched, (set, dict, list)) else 0, len(deferred) if isinstance(deferred, list) else 0)


def snapshot_state(app) -> dict:
    """The app's queue and request memory as plain data (read only)."""
    cls = type(app)
    d = object.__getattribute__(app, "__dict__")
    settings = d.get("settings") if isinstance(d.get("settings"), dict) else {}
    queue = list(d.get("queue") or [])
    if len(queue) > MAX_SINGERS:
        raise Unsnapshottable("too many singers")
    total = 0
    singers = []
    for singer in queue:
        if not isinstance(singer, dict):
            raise Unsnapshottable("odd singer")
        songs = []
        for e in list(singer.get("songs") or []):
            if not isinstance(e, dict):
                raise Unsnapshottable("odd entry")
            total += 1
            rid = e.get("remote_request_id")
            try:
                rid = int(rid) if rid not in (None, "") else None
            except (TypeError, ValueError):
                raise Unsnapshottable("odd request id")
            tempo = e.get("tempo_percent")
            songs.append({"rid": rid if rid and rid > 0 else None, "artist": str(e.get("artist") or ""), "title": str(e.get("title") or ""),
                          "key": int(e.get("key") or 0), "tempo": int(tempo) if isinstance(tempo, (int, float)) and not isinstance(tempo, bool) else None,
                          "skipped": bool(e.get("skipped", False)), "host_key": str(e.get("host_request_key") or ""),
                          "duet_display": (str(e.get("duet_display")) if e.get("duet_display") else None),   # the partner names count against the song cap (found 2026-12-09: without it the model undercounted)
                          "request_order": float(e["request_order"]) if isinstance(e.get("request_order"), (int, float)) and not isinstance(e.get("request_order"), bool) else None})
        def _i(v):
            try:
                return int(v or 0)
            except (TypeError, ValueError):
                return 0
        singers.append({"host_order_updated_at": _i(singer.get("host_order_updated_at")), "singer_order_updated_at": _i(singer.get("singer_order_updated_at")),
                        "order_revision": _i(singer.get("order_revision")), "last_order_source": str(singer.get("last_order_source") or ""),
                        "server_singer_id": str(singer.get("server_singer_id") or ""), "server_singer_session_id": _i(singer.get("server_singer_session_id")),
                        "name": str(singer.get("name", "") or ""), "skipped": bool(singer.get("skipped", False)), "has_sung": bool(singer.get("has_sung", False)),
                        "round_sung": bool(singer.get("round_sung", False)), "rotation_marker": bool(singer.get("rotation_marker", False)),
                        "temp_empty": bool(singer.get("temporary_empty_slot", False)), "until": float(singer.get("empty_slot_until") or 0.0), "songs": songs})
    if total > MAX_SONGS:
        raise Unsnapshottable("too many songs")
    tombs = {}
    data = app._ensure_remote_request_tombstones()
    for rid, t in ((data or {}).get("requests") or {}).items():
        if isinstance(t, dict):
            tombs[str(int(rid))] = {"status": str(t.get("status") or ""), "reason": str(t.get("removal_reason") or ""), "singer": str(t.get("singer_name") or ""),
                                    "artist": str(t.get("artist") or ""), "title": str(t.get("title") or "")}
    removed = sorted(int(x) for x in (d.get("_remote_removed_request_ids") or set()))
    handled = sorted(int(x) for x in (d.get("_waiting_for_add_handled_ids") or set()))
    pending = {}
    for k, v in ((d.get("_pending_remote_order_syncs") or {}).items() if isinstance(d.get("_pending_remote_order_syncs"), dict) else []):
        try:
            pending[str(k)] = {"request_ids": [int(x) for x in (v.get("request_ids") or [])], "host_order_updated_at": int(v.get("host_order_updated_at") or 0),
                               "order_revision": int(v.get("order_revision") or 0)}
        except Exception:  # noqa: BLE001
            raise Unsnapshottable("odd pending order")
    terminal_titles = {str(int(k)): str(v or "") for k, v in (d.get("_remote_terminal_titles") or {}).items()} if isinstance(d.get("_remote_terminal_titles"), dict) else {}
    aliases = {str(k): str(v) for k, v in d["_singer_rename_aliases"].items()} if isinstance(d.get("_singer_rename_aliases"), dict) else {}
    state = {"queue_revision": int(d.get("_queue_revision", 0) or 0), "pending_order_syncs": pending, "terminal_titles": terminal_titles, "aliases": aliases,
             "settings": {"queue_mode": str(settings.get("queue_mode", "classic")), "limit_pending_max": int(settings.get("limit_pending_max", 2) or 2),
                          "requests_accepting": bool(settings.get("requests_accepting", True))},
             "queue": singers, "tombstones": tombs, "removed": removed, "handled": handled}
    if waitlist_enabled(settings):
        state["settings"]["waitlist"] = bool(settings.get("use_waiting_for_add", False))
        state["settings"]["waitlist_stale_hours"] = settings.get("waitlist_stale_hours", 24)
        def _rows(v):
            return [json.loads(json.dumps(r, default=str)) for r in (v.values() if isinstance(v, dict) else []) if isinstance(r, dict)]
        state["waitlist"] = _rows(d.get("_waiting_for_add_requests"))
        state["removed_tonight"] = _rows(d.get("_waiting_for_add_removed_tonight"))
        state["attention"] = _rows(d.get("_remote_attention_requests"))
        try:
            state["unmatched"] = sorted(int(x) for x in (d.get("_unmatched_remote_request_ids") or ()))
        except (TypeError, ValueError):
            raise Unsnapshottable("odd unmatched ids")
    return state


def project_app(state: dict) -> dict:
    """What is compared: structure only (no names of songs, paths or timestamps)."""
    return {"queue": [{"name": s["name"], "skipped": s["skipped"], "has_sung": s["has_sung"], "round_sung": s["round_sung"], "rotation_marker": s["rotation_marker"],
                       "temp_empty": s["temp_empty"], "songs": [[e["rid"], e["key"], e["tempo"], e["skipped"]] for e in s["songs"]]} for s in state["queue"]],
            "tombstones": {k: v["status"] for k, v in sorted(state["tombstones"].items(), key=lambda kv: int(kv[0]))}, "removed": state["removed"], "handled": state["handled"],
            **_waitlist_ids_app(state)}


def _rid_of(row) -> int:
    for k in ("request_id", "id"):
        try:
            v = int(row.get(k) or 0)
        except (TypeError, ValueError):
            v = 0
        if v > 0:
            return v
    return 0


def _waitlist_ids_app(state: dict) -> dict:
    if "waitlist" not in state:
        return {}
    return {"waitlist": sorted(_rid_of(r) for r in state["waitlist"]), "attention": sorted(_rid_of(r) for r in state["attention"])}


def project_rust(snap: dict, with_waitlist: bool = False) -> dict:
    return {"queue": [{"name": s["name"], "skipped": s["skipped"], "has_sung": s["has_sung"], "round_sung": s["round_sung"], "rotation_marker": s["rotation_marker"],
                       "temp_empty": s["temporary_empty_slot"], "songs": [[e["remote_request_id"], e["key"], e["tempo_percent"], e["skipped"]] for e in s["songs"]]} for s in snap["queue"]],
            "tombstones": {k: v["status"] for k, v in sorted(snap["tombstones"].items(), key=lambda kv: int(kv[0]))}, "removed": snap["removed_ids"], "handled": snap["handled_waitlist_ids"],
            **({"waitlist": sorted(int(k) for k in snap["waitlist"]), "attention": sorted(int(k) for k in snap["attention"])} if with_waitlist else {})}


def first_difference(a, b, path="$"):
    """(path, app_summary, rust_summary) of the first difference, or None. Values are summarised, never shown."""
    if type(a) != type(b):
        return path, _summ(a), _summ(b)
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                return f"{path}.{k}", "missing" if k not in a else "present", "missing" if k not in b else "present"
            d = first_difference(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return path, f"len={len(a)}", f"len={len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_difference(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if a == b else (path, _summ(a), _summ(b))


def _summ(v) -> str:
    if isinstance(v, (bool, int)) or v is None:
        return repr(v)
    h = hashlib.sha1(json.dumps(v, sort_keys=True, default=str).encode()).hexdigest()[:6]
    return f"{type(v).__name__}#{h}"


class Recorder:
    def __init__(self, pre: dict, rows: list, guard: tuple, now: float, inflight: set | None = None):
        self.pre, self.rows, self.guard, self.now = pre, rows, guard, now
        self.inflight = inflight or set()


def begin(app, rows, now: float | None = None, force: bool = False):
    """Called at the start of a reconcile. ``None`` = do nothing this time (off, no helper, not due, or the reconcile is outside the model; the reason is counted)."""
    global _last_started
    try:
        d = object.__getattribute__(app, "__dict__")
        settings = d.get("settings") if isinstance(d.get("settings"), dict) else {}
        if not force and (not enabled(settings) or _helper() is None):
            return None
        t = time.monotonic()
        if not force and t - _last_started < INTERVAL_S:
            return None
        wl = waitlist_enabled(settings)
        if settings.get("use_waiting_for_add") and not wl:
            return _skipped("waitlist setting", _LOG)
        if settings.get("rotation_locked"):
            return _skipped("rotation lock", _LOG)
        if d.get("_deferred_remote_adds"):
            return _skipped("deferred adds", _LOG)
        if settings.get("defer_remote_adds_until_between_singers"):
            return _skipped("hold-while-playing setting", _LOG)  # held-while-playing intake is modelled only in the replay (the shadow does not know when a song plays)
        if (d.get("_waiting_for_add_requests") or d.get("_remote_attention_requests")) and not wl:
            return _skipped("waitlist rows", _LOG)
        if float(d.get("_remote_clear_in_progress_until", 0.0) or 0.0) > time.time():
            return _skipped("clear in progress", _LOG)
        inflight = _inflight(app)
        queued = _queued_ids(d.get("queue"))
        try:
            check_rows(comparable_rows(rows if isinstance(rows, list) else [], queued, inflight), allow_waitlist_states=wl)
        except Unsnapshottable as why:
            return _skipped(f"rows: {why}", _LOG)
        pre = snapshot_state(app)
        if any(_is_duet_name(s["name"]) for s in pre["queue"]):
            return _skipped("duet in queue", _LOG)
        _last_started = t
        return Recorder(pre, [dict(r) for r in rows if isinstance(r, dict)], _guard(app), time.time() if now is None else now, inflight)
    except Unsnapshottable as why:
        return _skipped(f"state: {why}", _LOG)
    except Exception:  # noqa: BLE001
        return _skipped("error", _LOG)


def finish(rec, app, log, wait: bool = False):
    """Called when the reconcile returned. Takes the post-state on the calling thread (it reads live app state), then compares on a daemon thread."""
    if rec is None:
        return None
    try:
        if _guard(app) != rec.guard:
            return None  # the reconcile touched the waitlist / attention / unmatched / deferred state: outside the model
        post = snapshot_state(app)
        # rows the reconcile handed to (or left with) the background intake are not its own work
        rec.rows = comparable_rows(rec.rows, _queued_ids(post["queue"]) | _queued_ids(rec.pre["queue"]), rec.inflight | _inflight(app))
        thread = threading.Thread(target=run_check, args=(rec, post, log, None, app), name="queue-state-shadow", daemon=True)
        thread.start()
        if wait:
            thread.join(TIMEOUT_S + 5)
        return thread
    except Exception:  # noqa: BLE001
        return None


MAX_DRIVER_REMOVALS = 5


def _without(projected: dict, rids: list) -> dict:
    return dict(projected, queue=[dict(s, songs=[x for x in s["songs"] if x[0] not in rids]) for s in projected["queue"]])


def host_removed_ghosts(post: dict, rust_snapshot: dict) -> list:
    """Request ids that the app's queue still holds although the host removed them (tombstoned / in the removed set) and that the Rust queue rules do NOT keep.

    This is the one thing the driver may act on: AGENTS.md says the server must never recreate a song the host intentionally removed, and a stale copy that survived a
    reconcile is exactly that. The driver never adds, reorders or edits anything."""
    rust_ids = set()
    for singer in rust_snapshot.get("queue", []):
        for song in singer.get("songs", []):
            if song.get("remote_request_id") is not None:
                rust_ids.add(int(song["remote_request_id"]))
    removed = {int(x) for x in post.get("removed", [])}
    removed |= {int(k) for k, t in post.get("tombstones", {}).items() if t.get("status") in ("removed", "host_removed")}
    ghosts = []
    for singer in post.get("queue", []):
        for song in singer.get("songs", []):
            rid = song.get("rid")
            if rid and rid in removed and rid not in rust_ids and rid not in ghosts:
                ghosts.append(rid)
    return ghosts


def _apply_ghost_removal(app, ghosts: list, log) -> int:
    """On the UI thread: remove the stale local copies through the host's own song removal. Every request is re-checked first (still queued, still removed by the host,
    not the song that is playing)."""
    done = 0
    try:
        removed_now = {int(x) for x in (object.__getattribute__(app, "__dict__").get("_remote_removed_request_ids") or set())}
        data = app._ensure_remote_request_tombstones()
        tombs = {int(k) for k, t in ((data or {}).get("requests") or {}).items() if isinstance(t, dict) and t.get("status") in ("removed", "host_removed")}
        current = str(getattr(app, "_current_karaoke_request_id", "") or "").strip()
        for rid in ghosts[:MAX_DRIVER_REMOVALS]:
            if rid not in removed_now and rid not in tombs:
                continue
            for singer in list(getattr(app, "queue", []) or []):
                for entry in list(singer.get("songs", []) or []):
                    try:
                        if app._queue_entry_remote_request_id(entry) != rid:
                            continue
                        entry_id = app._ensure_queue_entry_id(entry)
                        if bool(getattr(app, "karaoke_playing", False)) and current and entry_id == current:
                            continue
                        if app.shell_queue_remove_song(entry_id) == "removed":
                            done += 1
                    except Exception:
                        continue
    except Exception:
        pass
    _say(log, f"driver removed {done} stale request(s) the host had removed")
    return done


def drive(app, ghosts: list, mode: str, log) -> str:
    """Act (or say what it would do) about stale requests. Returns what happened, for tests."""
    if not ghosts or mode == "off" or app is None:
        return "nothing"
    if mode == "dry_run":
        _say(log, f"driver (dry run) would remove {len(ghosts)} stale request(s) the host had removed")
        return "dry_run"
    try:
        app._run_on_ui_thread(lambda: _apply_ghost_removal(app, list(ghosts), log))
    except Exception:
        return "failed"
    return "scheduled"


def _say(log, text):
    try:
        log(f"[QUEUE-STATE-SHADOW] {text}")
    except Exception:
        pass


def run_helper(helper: Path, pre: dict, rows: list, now: float) -> dict:
    load = {"op": "load", "settings": pre["settings"], "queue": pre["queue"], "tombstones": pre["tombstones"], "removed": pre["removed"], "handled": pre["handled"],
            "queue_revision": pre["queue_revision"], "pending_order_syncs": pre["pending_order_syncs"], "terminal_titles": pre["terminal_titles"], "aliases": pre.get("aliases", {})}
    for extra in ("waitlist", "removed_tonight", "attention", "unmatched"):
        if extra in pre:
            load[extra] = pre[extra]
    arrive = {"op": "remote_arrive", "requests": rows, "now": now}
    payload = json.dumps(load) + "\n" + json.dumps(arrive) + "\n"
    proc = subprocess.run([str(helper)], input=payload, capture_output=True, text=True, timeout=TIMEOUT_S, preexec_fn=lambda: os.nice(10))
    lines = [l for l in proc.stdout.splitlines() if l.strip()]
    if proc.returncode != 0 or len(lines) != 2:
        raise RuntimeError(f"helper exit {proc.returncode}, {len(lines)} lines")
    return json.loads(lines[1])


def run_check(rec, post: dict, log, helper: Path | None = None, app=None) -> str:
    """One comparison. Returns clean / mismatch / skipped (for tests)."""
    global _clean_noted
    try:
        helper = helper or _helper()
        if helper is None:
            return "skipped"
        out = run_helper(helper, rec.pre, rec.rows, rec.now)
        if not out.get("result", {}).get("ok", False):
            _say(log, "skipped: the helper refused the reconcile")
            return "skipped"
        diff = first_difference(project_app(post), project_rust(out["snapshot"], with_waitlist="waitlist" in post))
        if diff is None:
            with _lock:
                first = not _clean_noted
                _clean_noted = True
            if first:
                _say(log, "first check clean (the Rust queue rules reproduce the app's reconcile)")
            return "clean"
        try:
            settings = (object.__getattribute__(app, "__dict__").get("settings") or {}) if app is not None else {}
            mode = driver_mode(settings)
            if mode != "off":
                ghosts = host_removed_ghosts(post, out["snapshot"])
                drive(app, ghosts, mode, log)
                if ghosts and first_difference(_without(project_app(post), ghosts), project_rust(out["snapshot"], with_waitlist="waitlist" in post)) is None:
                    return "ghost"   # the stale copies are the whole difference: the driver's job, not a disagreement about the rules
        except Exception:
            pass
        path, a, r = diff
        key = f"{path}|{a}|{r}"
        with _lock:
            fresh = key not in _seen and len(_seen) < MAX_LOGGED
            _seen.add(key)
        if fresh:
            _say(log, f"MISMATCH {path}: app={a} rust={r}")
        return "mismatch"
    except Exception as exc:  # noqa: BLE001
        _say(log, f"skipped: {type(exc).__name__}")
        return "skipped"


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Host edit commands (Move up/down/top/bottom, Remove singer, Remove song, Skip, Move song) from the rotation menu and the control channel.
#
# The same idea as the reconcile shadow, for the commands the host presses: the queue BEFORE the command is given to the Rust model, the command is
# played through it as the event the replay harness uses (`op_move_singer` ... in tools/queue_event_replay.py call these very `shell_queue_*`
# methods, and parity on core/full/keyed is identical), and the app's queue AFTER is compared with Rust's. SHADOW ONLY: the app's own code runs
# first and alone; this reads two snapshots and may log ``QUEUE-STATE-SHADOW MISMATCH cmd=<name> ...``. Every failure is swallowed. It is the live
# evidence needed before Rust may be the one that performs these edits (see docs/design/stage-e-no-python-gap.md, 1.1).
# ---------------------------------------------------------------------------------------------------------------------------------------------

COMMAND_LOG_MAX = 30
_command_checks = {"clean": 0, "mismatch": 0, "skipped": 0}


def command_stats() -> dict:
    return dict(_command_checks)


def _entry_ref(pre: dict, si: int, sj: int) -> str:
    """The Rust model's name for the sj-th song of the si-th singer: R<request id>, or L<n> for songs without one, numbered in load order."""
    local = 0
    for i, singer in enumerate(pre["queue"]):
        for j, song in enumerate(singer["songs"]):
            if song["rid"]:
                ref = f"R{song['rid']}"
            else:
                local += 1
                ref = f"L{local}"
            if (i, j) == (si, sj):
                return ref
    return ""


def begin_command(app, kind: str, singer_index: int = -1, entry_pos: tuple = (-1, -1), where: str = "", skipped: bool = True):
    """Called BEFORE a host edit runs. Returns a recorder or None (disabled, no helper, outside the model, or the command is not one the model knows)."""
    try:
        d = object.__getattribute__(app, "__dict__")
        settings = d.get("settings") if isinstance(d.get("settings"), dict) else {}
        if not enabled(settings) or _helper() is None:
            return None
        if settings.get("rotation_locked") or d.get("_deferred_remote_adds") or settings.get("use_waiting_for_add"):
            return None
        pre = snapshot_state(app)
        if any(_is_duet_name(s["name"]) for s in pre["queue"]):
            return None
        names = [s["name"] for s in pre["queue"]]
        if kind in ("move_singer", "remove_singer", "skip_singer"):
            if not (0 <= singer_index < len(names)) or names.count(names[singer_index]) != 1:
                return None
            if kind == "move_singer" and where not in ("up", "down", "top", "bottom"):
                return None
            event = {"op": kind, "singer": names[singer_index]}
            if kind == "move_singer":
                event["where"] = where
            if kind == "skip_singer":
                event["skipped"] = bool(skipped)
        elif kind in ("remove_song", "move_song"):
            si, sj = entry_pos
            if si < 0 or sj < 0:
                return None
            ref = _entry_ref(pre, si, sj)
            if not ref:
                return None
            event = {"op": kind, "entry": ref}
            if kind == "move_song":
                if where not in ("up", "down", "top", "bottom"):
                    return None
                event["where"] = where
        else:
            return None
        return {"pre": pre, "event": event, "guard": _guard(app), "now": time.time()}
    except Exception:  # noqa: BLE001
        return None


def run_command_helper(helper: Path, pre: dict, event: dict, now: float) -> dict:
    load = {"op": "load", "settings": pre["settings"], "queue": pre["queue"], "tombstones": pre["tombstones"], "removed": pre["removed"], "handled": pre["handled"],
            "queue_revision": pre["queue_revision"], "pending_order_syncs": pre["pending_order_syncs"], "terminal_titles": pre["terminal_titles"], "aliases": pre.get("aliases", {})}
    for extra in ("waitlist", "removed_tonight", "attention", "unmatched"):
        if extra in pre:
            load[extra] = pre[extra]
    payload = json.dumps(load) + "\n" + json.dumps(dict(event, now=now)) + "\n"
    proc = subprocess.run([str(helper)], input=payload, capture_output=True, text=True, timeout=TIMEOUT_S, preexec_fn=lambda: os.nice(10))
    lines = [l for l in proc.stdout.splitlines() if l.strip()]
    if proc.returncode != 0 or len(lines) != 2:
        raise RuntimeError(f"helper exit {proc.returncode}, {len(lines)} lines")
    return json.loads(lines[1])


def check_command(rec: dict, post: dict, app_result: str, log, helper: Path | None = None) -> str:
    """One comparison for a finished host edit. Returns clean / mismatch / skipped (for tests)."""
    try:
        helper = helper or _helper()
        if helper is None:
            return "skipped"
        out = run_command_helper(helper, rec["pre"], rec["event"], rec["now"])
        res = out.get("result", {})
        # the app refused or found nothing to do (a text like "unknown_singer"/"no_change"): then it must not have changed anything either
        diff = first_difference(project_app(post), project_rust(out["snapshot"], with_waitlist="waitlist" in post))
        if not res.get("ok", False) and diff is None:
            _command_checks["clean"] += 1
            return "clean"
        if not res.get("ok", False):
            _command_checks["skipped"] += 1
            return "skipped"
        if diff is None:
            _command_checks["clean"] += 1
            return "clean"
        path, a, r = diff
        _command_checks["mismatch"] += 1
        key = f"cmd={rec['event']['op']}|{path}|{a}|{r}"
        with _lock:
            fresh = key not in _seen and len(_seen) < MAX_LOGGED + COMMAND_LOG_MAX
            _seen.add(key)
        if fresh:
            _say(log, f"MISMATCH cmd={rec['event']['op']} {path}: app={a} rust={r} (app said {str(app_result)[:40]})")
        return "mismatch"
    except Exception as exc:  # noqa: BLE001
        _command_checks["skipped"] += 1
        _say(log, f"skipped: command check {type(exc).__name__}")
        return "skipped"


def finish_command(rec, app, app_result, log, wait: bool = False):
    """Called AFTER the edit returned: takes the post snapshot on the calling thread, compares on a daemon thread."""
    if rec is None:
        return None
    try:
        if _guard(app) != rec["guard"]:
            return None
        post = snapshot_state(app)
        thread = threading.Thread(target=check_command, args=(rec, post, app_result, log), name="queue-state-shadow-cmd", daemon=True)
        thread.start()
        if wait:
            thread.join(TIMEOUT_S + 5)
        return thread
    except Exception:  # noqa: BLE001
        return None
