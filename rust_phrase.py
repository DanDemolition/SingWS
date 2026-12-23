"""The waveform editor's beat, suggested start and section analysis: `singws-phrase`, called through `singws_phrase_json` in libsingws_dsp_ffi.

Every function swallows its own errors and returns None when Rust cannot answer, so a missing library cannot affect the editor or a show.
Log lines: grep ``[PHRASE]``. No song names, nothing private.
"""

from __future__ import annotations

import ctypes
import json

_lib = None
_loaded = False
_log = lambda text: None  # noqa: E731
_OUT_CAP = 1 << 20


class _NoAnswer(Exception):
    pass


def configure(log) -> None:
    """Called once at launch with the app's diag function."""
    global _log
    _log = log if callable(log) else (lambda text: None)
    _say(f"rust analysis available={int(_library() is not None)}")


def tempo(pcm, sr: int):
    """{bpm, first_beat, confidence}, or None when there is no tempo to report."""
    try:
        return _ask({"op": "tempo", "sr": int(sr), "min": 70.0, "max": 180.0}, pcm)
    except Exception as exc:
        _say(f"tempo error: {type(exc).__name__}")
        return None


def waveform(pcm, sr: int, n_cols: int, bpm):
    """(peaks, bpm or 0.0, suggested or -1.0, sections), or None when Rust cannot answer."""
    try:
        import numpy as np

        def ask(request):
            return _ask(dict(request, sr=int(sr)), pcm)

        peaks = np.array(ask({"op": "peaks", "n_cols": int(n_cols)}), dtype=np.float32)
        if peaks.shape != (max(1, int(n_cols)), 2):
            return None
        if not bpm or float(bpm) <= 0:
            found = ask({"op": "tempo", "min": 70.0, "max": 180.0})
            bpm = found["bpm"] if found else None
        bpm = float(bpm) if bpm and float(bpm) > 0 else None
        suggested = ask({"op": "suggest_start", "bpm": bpm, "fraction": 0.35})
        sections = ask({"op": "sections", "bpm": bpm})
        return peaks, bpm or 0.0, -1.0 if suggested is None else float(suggested), list(sections)
    except Exception as exc:
        _say(f"waveform error: {type(exc).__name__}")
        return None


def _say(text: str) -> None:
    try:
        _log(f"[PHRASE] {text}")
    except Exception:
        pass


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
            fn = lib.singws_phrase_json          # AttributeError when this dylib predates the phrase analysis
            fn.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
            fn.restype = ctypes.c_int64
            _lib = lib
            return _lib
    except Exception:
        pass
    return None


def _rust(request: dict, pcm=None):
    """Run one op in Rust: returns (answer_value, milliseconds), or (None, 0) when it could not answer."""
    global _answered
    _answered = False
    lib = _library()
    if lib is None:
        return None, 0.0
    import numpy as np
    samples = np.ascontiguousarray(pcm if pcm is not None else np.zeros(0, dtype=np.float32), dtype=np.float32)
    out = ctypes.create_string_buffer(_OUT_CAP)
    started = time.monotonic()
    n = lib.singws_phrase_json(json.dumps(request).encode("utf-8"), samples.ctypes.data if samples.size else None, int(samples.size), out, _OUT_CAP)
    ms = (time.monotonic() - started) * 1000.0
    if n < 0:
        _say(f"rust could not answer op={request.get('op')} code={n}")
        return None, ms
    answer = json.loads(out.raw[:n].decode("utf-8"))
    if "err" in answer:
        _say(f"rust error op={request.get('op')}")
        return None, ms
    _answered = True
    return answer.get("v"), ms


def _ask(request: dict, pcm):
    """Run one op in Rust and return its answer (which may itself be None); raises when it could not answer."""
    lib = _library()
    if lib is None:
        raise _NoAnswer()
    import numpy as np
    samples = np.ascontiguousarray(pcm, dtype=np.float32)
    out = ctypes.create_string_buffer(_OUT_CAP)
    n = lib.singws_phrase_json(json.dumps(request).encode("utf-8"), samples.ctypes.data if samples.size else None, int(samples.size), out, _OUT_CAP)
    if n < 0:
        raise _NoAnswer()
    answer = json.loads(out.raw[:n].decode("utf-8"))
    if "err" in answer:
        raise _NoAnswer()
    return answer.get("v")
