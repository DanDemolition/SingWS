"""Song-end drive (Stage E): Rust answers one live song-end question, Python keeps the last word.

Three timing rules (pre-start, effective duration, audio end) are owned by Rust since 2026-12-21 (``own=True``, setting ``songend_rust_owns_timing``): Rust's answer
is used even when Python's differs (still logged), and Python's only when Rust cannot answer. The other rules except auto-advance are owned by Rust the same way (setting ``songend_rust_owns_rules``); auto-advance keeps the behaviour below.

OPT-IN (setting ``songend_drive_prestart``, default OFF). The question: at this 500 ms tick, should the background music start under the song now (the "pre-start"
of ``update_time_left``)? The app computes its own answer exactly as before; with the setting on, ``singws-songend``'s rule (``prestart_due``, called through
``singws_songend_json`` in libsingws_dsp_ffi) is asked the same question and the two are compared. They agree: the Rust answer is used. They differ, or Rust cannot
answer: the Python answer is used and the difference is logged (``[SONGEND-DRIVE] ... disagreement=1``). So a wrong or missing Rust can never change what a show does.

Only ticks inside the last 8.5 s of a song are asked (the window is at most 8 s, so both answers are False earlier: nothing is lost by not asking).
"""
from __future__ import annotations

import ctypes
import json

TAG = "SONGEND-DRIVE"
_OUT_CAP = 256
ASK_WITHIN_NS = 8_500_000_000
_lib = None
_loaded = False


def _library():
    global _lib, _loaded
    if _loaded:
        return _lib
    _loaded = True
    try:
        from rust_master_dsp import _candidate_paths
        for path in _candidate_paths():
            if not path.exists():
                continue
            lib = ctypes.CDLL(str(path))
            fn = lib.singws_songend_json          # AttributeError when this dylib predates the song-end drive
            fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
            fn.restype = ctypes.c_int64
            _lib = lib
            return _lib
    except Exception:
        pass
    return None


def rust_prestart_due(remaining_ns: int, lead_s: float, crossfade: bool, prefired: bool, has_playlist: bool, bg_playing: bool, bg_enabled: bool, bg_autoplay: bool):
    """Rust's answer (True/False), or None when it could not answer."""
    lib = _library()
    if lib is None:
        return None
    request = {"op": "prestart_due", "crossfade": bool(crossfade), "remaining_ns": int(remaining_ns), "lead_s": float(lead_s), "prefired": bool(prefired),
               "has_playlist": bool(has_playlist), "bg_playing": bool(bg_playing), "bg_enabled": bool(bg_enabled), "bg_autoplay": bool(bg_autoplay)}
    out = ctypes.create_string_buffer(_OUT_CAP)
    n = lib.singws_songend_json(json.dumps(request).encode("utf-8"), out, _OUT_CAP)
    if n < 0:
        return None
    answer = json.loads(out.raw[:n].decode("utf-8"))
    value = answer.get("v")
    return bool(value) if isinstance(value, bool) else None


def decide_prestart(python_due: bool, remaining_ns: int, lead_s: float, crossfade: bool, prefired: bool, has_playlist: bool, bg_playing: bool, bg_enabled: bool,
                    bg_autoplay: bool, log=None, own: bool = False):
    """(due, disagreed, owner): Rust's answer when it agrees with Python's (or when it owns the rule), Python's otherwise. Never raises."""
    import transport_shadow
    rust = None
    try:
        if remaining_ns <= ASK_WITHIN_NS:
            rust = rust_prestart_due(remaining_ns, lead_s, crossfade, prefired, has_playlist, bg_playing, bg_enabled, bg_autoplay)
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision=prestart fallback=python error={exc!r}")
        rust = None
    if remaining_ns > ASK_WITHIN_NS:
        return bool(python_due), False, "python"
    due, disagreed, owner = transport_shadow.select_drive_decision(python_due, rust, True)
    if own and rust is not None:
        due, owner = bool(rust), "rust"
    if log and (disagreed or due):
        log(f"[{TAG}] decision=prestart python={int(bool(python_due))} rust={'-' if rust is None else int(rust)} selected={int(due)} owner={owner} disagreement={int(disagreed)}")
    return due, disagreed, owner


_agreed_ops: set = set()


def _agreed(op: str, log) -> None:
    """One line the first time a rule agrees: agreement is otherwise silent, so the proof tool (tools/proof_steps.py) could not tell a proven rule from one never run."""
    if log and op not in _agreed_ops:
        _agreed_ops.add(op)
        log(f"[{TAG}] decision={op} first_agreement disagreement=0")


def _ask(request: dict):
    """One JSON question to Rust: the answer's "v" and True, or (None, False) when Rust could not answer."""
    lib = _library()
    if lib is None:
        return None, False
    out = ctypes.create_string_buffer(_OUT_CAP)
    n = lib.singws_songend_json(json.dumps(request).encode("utf-8"), out, _OUT_CAP)
    if n < 0:
        return None, False
    answer = json.loads(out.raw[:n].decode("utf-8"))
    if "err" in answer or "v" not in answer:
        return None, False
    return answer["v"], True


def decide_effective_duration(python_value, dur_ns, audio_s: float, log=None, own: bool = False):
    """The duration the song-end rules key off (`_effective_karaoke_duration_ns`): Rust's answer when it equals Python's, Python's otherwise. Never raises."""
    try:
        rust, ok = _ask({"op": "effective_duration", "dur_ns": None if dur_ns is None else int(dur_ns), "audio_s": float(audio_s)})
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision=effective_duration fallback=python error={exc!r}")
        return python_value
    if not ok:
        return python_value
    if rust != python_value:
        if log:
            log(f"[{TAG}] decision=effective_duration python={python_value} rust={rust} selected={rust if own else python_value} owner={'rust' if own else 'python-fallback'} disagreement=1")
        if not own:
            return python_value
    else:
        _agreed("effective_duration", log)
    return None if rust is None else int(rust)


def decide_audio_end(python_value, duration: float, trailing: float, runs_to_end: bool, log=None, own: bool = False):
    """The verified end of the audio in seconds (`_apply_audio_end_floor`): Rust's answer when it equals Python's, Python's otherwise. Never raises."""
    try:
        rust, ok = _ask({"op": "audio_end", "duration": float(duration), "trailing": float(trailing), "runs_to_end": bool(runs_to_end)})
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision=audio_end fallback=python error={exc!r}")
        return python_value
    if not ok:
        return python_value
    if rust != python_value:
        if log:
            log(f"[{TAG}] decision=audio_end python={python_value} rust={rust} selected={rust if own else python_value} owner={'rust' if own else 'python-fallback'} disagreement=1")
        if not own:
            return python_value
    else:
        _agreed("audio_end", log)
    return None if rust is None else float(rust)


def _decide_bool(op: str, python_value: bool, request: dict, log=None, own: bool = False) -> bool:
    """One yes/no rule: Rust's answer when it equals Python's, Python's otherwise (the difference is logged). Never raises."""
    try:
        rust, ok = _ask(dict(request, op=op))
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision={op} fallback=python error={exc!r}")
        return bool(python_value)
    if not ok or not isinstance(rust, bool):
        return bool(python_value)
    if rust != bool(python_value):
        if log:
            log(f"[{TAG}] decision={op} python={int(bool(python_value))} rust={int(rust)} selected={int(rust if own else bool(python_value))} owner={'rust' if own else 'python-fallback'} disagreement=1")
        return rust if own else bool(python_value)
    _agreed(op, log)
    return rust


def decide_verified_end_allowed(python_value, auto_advance, crossfade, prefired, has_playlist, bg_playing, bg_enabled, bg_autoplay, log=None, own: bool = False) -> bool:
    """May the music start under a verified dead audio tail (`_prefire_bgm_at_verified_audio_end`)?"""
    return _decide_bool("verified_end_allowed", python_value, {"auto_advance": bool(auto_advance), "crossfade": bool(crossfade), "prefired": bool(prefired),
                        "has_playlist": bool(has_playlist), "bg_playing": bool(bg_playing), "bg_enabled": bool(bg_enabled), "bg_autoplay": bool(bg_autoplay)}, log, own)


def decide_lyric_cue_ready(python_value, enabled, cdg_mode, cue, delay, need, elapsed, remain, log=None, own: bool = False) -> bool:
    """Is a CDG song past its last lyric wipe by the delay with enough left to start the end-of-song animation (`_lyric_end_cue_ready`)?"""
    return _decide_bool("lyric_cue_ready", python_value, {"enabled": bool(enabled), "cdg_mode": bool(cdg_mode), "cue": None if cue is None else float(cue), "delay": float(delay),
                        "need": float(need), "elapsed": float(elapsed), "remain": float(remain)}, log, own)


def decide_visual_end_trusted(python_value, safe, visual_end, confidence, log=None, own: bool = False) -> bool:
    """Is a scanned visual end trusted enough to end a song early (`_apply_visual_end_floor`)?"""
    return _decide_bool("visual_end_trusted", python_value, {"safe": bool(safe), "visual_end": None if visual_end is None else float(visual_end), "confidence": float(confidence)}, log, own)


def decide_overlap_window(python_value, overlap_s, trim_tail, audio_end, elapsed, log=None, own: bool = False) -> bool:
    """Is the song inside the pre-start overlap before its verified audio end (`_maybe_trim_end_silence`)?"""
    return _decide_bool("overlap_window", python_value, {"overlap_s": float(overlap_s), "trim_tail": bool(trim_tail), "audio_end": float(audio_end), "elapsed": float(elapsed)}, log, own)


def decide_tail_cleared(python_value, elapsed, audio_end, threshold_s, db, db_threshold, log=None, own: bool = False) -> bool:
    """Is the hold after the verified audio end over, with the meter (if any) quiet (`_maybe_trim_end_silence`)? `db` None = no meter."""
    return _decide_bool("tail_cleared", python_value, {"elapsed": float(elapsed), "audio_end": float(audio_end), "threshold_s": float(threshold_s),
                        "db": None if db is None else float(db), "db_threshold": float(db_threshold)}, log, own)


def _decide_float(op: str, python_value: float, request: dict, log=None, own: bool = False) -> float:
    """One numeric rule: Rust's answer when it equals Python's, Python's otherwise (the difference is logged). Never raises."""
    try:
        rust, ok = _ask(dict(request, op=op))
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision={op} fallback=python error={exc!r}")
        return python_value
    if not ok or isinstance(rust, bool) or not isinstance(rust, (int, float)):
        return python_value
    if float(rust) != float(python_value):
        if log:
            log(f"[{TAG}] decision={op} python={python_value} rust={rust} selected={rust if own else python_value} owner={'rust' if own else 'python-fallback'} disagreement=1")
        return float(rust) if own else python_value
    _agreed(op, log)
    return float(rust)


def decide_silence_accum(python_value, accum, dt, db, db_threshold, log=None, own: bool = False) -> float:
    """The seconds of confirmed silence after the visual end (`_maybe_trim_end_silence`, the legacy dwell). `db` None = no meter."""
    return _decide_float("silence_accum", python_value, {"accum": float(accum), "dt": float(dt), "db": None if db is None else float(db),
                         "db_threshold": float(db_threshold)}, log, own)


def decide_confident_threshold(python_value, threshold, remain, elapsed, visual_end, confident_remain_s, confident_min_s, log=None, own: bool = False) -> float:
    """The silence needed before the song ends, shortened once the track is demonstrably over (`_maybe_trim_end_silence`)."""
    return _decide_float("confident_threshold", python_value, {"threshold": float(threshold), "remain": float(remain), "elapsed": float(elapsed),
                         "visual_end": float(visual_end), "confident_remain_s": float(confident_remain_s), "confident_min_s": float(confident_min_s)}, log, own)


def decide_visual_end_reached(python_value, visual_end, confidence, elapsed, log=None, own: bool = False) -> bool:
    """Has the song reached a trusted visual end (`_maybe_trim_end_silence`)?"""
    return _decide_bool("visual_end_reached", python_value, {"visual_end": None if visual_end is None else float(visual_end), "confidence": float(confidence), "elapsed": float(elapsed)}, log, own)


def _decide_step(op: str, python_value: dict, request: dict, log=None, own: bool = False) -> dict:
    """One state-machine tick: Rust's new state and decision when they equal Python's, Python's otherwise (the difference is logged). Never raises."""
    try:
        rust, ok = _ask(dict(request, op=op))
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision={op} fallback=python error={exc!r}")
        return python_value
    if not ok or not isinstance(rust, dict):
        return python_value
    if rust != python_value:
        if log:
            log(f"[{TAG}] decision={op} python={python_value} rust={rust} selected={'rust' if own else 'python'} owner={'rust' if own else 'python-fallback'} disagreement=1")
        return rust if own and set(python_value) <= set(rust) else python_value
    _agreed(op, log)
    return rust


def decide_eos_step(python_result: dict, guard, near_end, audio_live, log=None, own: bool = False) -> dict:
    """The fallback end-of-stream detector's tick: {"guard": new count, "fire": end the song now}."""
    return _decide_step("eos_step", python_result, {"guard": int(guard), "near_end": bool(near_end), "audio_live": bool(audio_live)}, log, own)


def decide_stall_step(python_result: dict, last_pos, ticks, pos, paused, audio_live, playing, near_end, log=None, own: bool = False) -> dict:
    """The stalled-position detector's tick: {"last_pos": new last position, "ticks": new count, "fire": end the song now}."""
    return _decide_step("stall_step", python_result, {"last_pos": None if last_pos is None else int(last_pos), "ticks": int(ticks), "pos": int(pos), "paused": bool(paused),
                        "audio_live": bool(audio_live), "karaoke_playing": bool(playing), "near_end": bool(near_end)}, log, own)


def decide_resume_plan(python_plan: dict, has_bg, has_playlist, raw_playing, effective_playing, end_silence, log=None, own: bool = False) -> dict:
    """After a karaoke song's teardown: start the background music (after what delay, with a stale-flag reset or not), arm the verifier, or stay blocked."""
    return _decide_step("resume_plan", python_plan, {"has_bg": bool(has_bg), "has_playlist": bool(has_playlist), "raw_playing": bool(raw_playing),
                        "effective_playing": bool(effective_playing), "end_silence": bool(end_silence)}, log, own)


def decide_can_overlap(python_value, crossfade, early_auto, end_silence, early_reason, has_bg, has_playlist, bg_playing, bg_enabled, bg_autoplay, log=None, own: bool = False) -> bool:
    """End of a karaoke song: may the background music fade in under the end (a true overlap) instead of after the teardown?"""
    return _decide_bool("can_overlap", python_value, {"crossfade": bool(crossfade), "early_auto": bool(early_auto), "end_silence": bool(end_silence), "early_reason": bool(early_reason),
                        "has_bg": bool(has_bg), "has_playlist": bool(has_playlist), "bg_playing": bool(bg_playing), "bg_enabled": bool(bg_enabled), "bg_autoplay": bool(bg_autoplay)}, log, own)


def decide_auto_advance(python_value: str, ended, current, pending_token, next_in_progress, log=None, own: bool = False) -> str:
    """The early-end auto-advance timer: "play", "stale" (a newer song start won) or "yielded" (another play command is active)."""
    try:
        rust, ok = _ask({"op": "auto_advance", "ended": int(ended), "current": int(current), "pending_token": bool(pending_token), "next_in_progress": bool(next_in_progress)})
    except Exception as exc:
        if log:
            log(f"[{TAG}] decision=auto_advance fallback=python error={exc!r}")
        return python_value
    if not ok or not isinstance(rust, str):
        return python_value
    if rust != python_value:
        chosen = rust if own and rust in ("play", "stale", "yielded") else python_value
        if log:
            log(f"[{TAG}] decision=auto_advance python={python_value} rust={rust} selected={chosen} owner={'rust' if chosen == rust else 'python-fallback'} disagreement=1")
        return chosen
    _agreed("auto_advance", log)
    return rust
