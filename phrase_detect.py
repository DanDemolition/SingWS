"""Audio reading for the app: decode to PCM, the lead and trailing silence scans, and the plain waveform envelope.

Beat, suggested start and section analysis are done in Rust (rust_phrase.py). peaks() stays so the editor can still draw a waveform when Rust cannot answer.
"""

from __future__ import annotations

import os
import wave
from typing import Dict, List, Optional, Tuple

import numpy as np


# Stored with each cached tempo; a different number means the song is analysed again.
ANALYSIS_VERSION = 3


def _decode_pcm(path: str, *, sr: int, channels: int, start_seconds=None,
                duration_seconds=None, timeout=60.0) -> np.ndarray:
    from libmpv_media_jobs import decode_audio_wav
    rendered = decode_audio_wav(
        path, sample_rate=sr, channels=channels, start_seconds=start_seconds,
        duration_seconds=duration_seconds, timeout=timeout)
    try:
        with wave.open(rendered, "rb") as handle:
            raw = handle.readframes(handle.getnframes())
        return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    finally:
        try:
            os.unlink(rendered)
        except OSError:
            pass


def decode_pcm_mono(path: str, sr: int = 8000, max_seconds: float = 720.0) -> np.ndarray:
    """Decode to mono float32 PCM through the bundled offline libmpv core."""
    return _decode_pcm(path, sr=int(sr), channels=1,
                       duration_seconds=float(max_seconds), timeout=60)


def detect_lead_silence(
    path: str,
    noise_db: float = -50.0,
    min_silence: float = 0.5,
    max_scan_seconds: float = 30.0,
    sr: int = 16000,
) -> float:
    """Length of the leading silence (seconds) at the start of `path`.

    FFmpeg/numpy replacement for the old GStreamer ``level``-element scan and
    a drop-in match for its semantics: the first `max_scan_seconds` are split
    into 100 ms windows, a window is silent when the louder channel's RMS is
    at or below `noise_db` dBFS, and the result is the time of the first
    non-silent window — but only when that leading run lasts at least
    `min_silence` seconds, clamped to 10 s. Returns 0.0 for shorter lead-ins,
    fully silent scans, or any decode error.
    """
    try:
        import os

        if not path or not os.path.exists(str(path)):
            return 0.0
        noise_db = float(noise_db)
        min_silence = max(0.0, float(min_silence))
        sr = max(1000, int(sr))
        samples = _decode_pcm(
            path, sr=sr, channels=2,
            duration_seconds=max(0.1, float(max_scan_seconds)), timeout=15)
        frames = samples.size // 2
        if frames <= 0:
            return 0.0
        stereo = samples[: frames * 2].reshape(-1, 2)
        window = max(1, sr // 10)  # 100 ms windows, like the level element
        n_windows = frames // window
        if n_windows <= 0:
            return 0.0
        blocks = stereo[: n_windows * window].reshape(n_windows, window, 2)
        # Per-channel RMS per window; a window counts as loud when its louder
        # channel clears the threshold (the level scan took max across channels).
        rms = np.sqrt(np.mean(np.square(blocks.astype(np.float64)), axis=1))
        rms_db = 20.0 * np.log10(np.maximum(rms.max(axis=1), 1e-9))
        loud = np.flatnonzero(rms_db > noise_db)
        if loud.size == 0:
            return 0.0
        silence_end = float(loud[0]) * (float(window) / float(sr))
        if silence_end >= min_silence:
            return max(0.0, min(10.0, silence_end))
        return 0.0
    except Exception:
        return 0.0


def probe_duration_seconds(path: str) -> float:
    """Duration of `path` from its metadata. 0.0 if unknown.

    Needed because the library database is keyed on the *zip* path for MP3+G
    tracks, while playback hands round the extracted mp3 -- so a DB lookup
    returns nothing for the very files that make up most of a library.
    """
    try:
        import os
        if not path or not os.path.exists(str(path)):
            return 0.0
        from media_helpers import probe_duration_seconds as probe
        return probe(path)
    except Exception:
        return 0.0


def detect_trailing_silence(
    path: str,
    noise_db: float = -65.0,
    max_scan_seconds: float = 60.0,
    sr: int = 16000,
    *,
    duration_hint: float = 0.0,
    raise_on_error: bool = False,
) -> float:
    """Length of the trailing silence (seconds) at the end of `path`.

    The mirror of :func:`detect_lead_silence`, and used for the opposite
    purpose: the live meter cannot tell a quiet outro from the end of a song,
    so the end-of-song detector needs to know where the audio *really* stops
    before it is allowed to cut. Same window/threshold shape as the lead scan
    -- 100 ms windows, RMS per channel, a window is silent when its louder
    channel sits at or below `noise_db` dBFS.

    Only the last `max_scan_seconds` are decoded by libmpv, so cost
    does not grow with song length.

    Uses duration_hint only if metadata cannot provide a duration. By default,
    errors return 0.0 for compatibility; raise_on_error lets playback distinguish
    a failed scan from verified absence of trailing silence and avoid caching it.
    Fully silent scans and tails above the threshold return 0.0 conservatively.
    """
    try:
        import os

        if not path or not os.path.exists(str(path)):
            raise FileNotFoundError(str(path))
        noise_db = float(noise_db)
        sr = max(1000, int(sr))
        scan = max(1.0, float(max_scan_seconds))
        duration = probe_duration_seconds(path)
        if duration <= 0:
            duration = max(0.0, float(duration_hint or 0.0))
        if not np.isfinite(duration) or duration <= 0:
            raise ValueError("audio duration unavailable")
        samples = _decode_pcm(
            path, sr=sr, channels=2,
            start_seconds=max(0.0, duration - scan), timeout=20)
        frames = samples.size // 2
        if frames <= 0:
            raise ValueError("tail decode produced no audio frames")
        stereo = samples[: frames * 2].reshape(-1, 2)
        window = max(1, sr // 10)  # 100 ms windows, matching the lead scan
        n_windows = frames // window
        if n_windows <= 0:
            raise ValueError("tail decode shorter than one analysis window")
        blocks = stereo[: n_windows * window].reshape(n_windows, window, 2)
        rms = np.sqrt(np.mean(np.square(blocks.astype(np.float64)), axis=1))
        rms_db = 20.0 * np.log10(np.maximum(rms.max(axis=1), 1e-9))
        loud = np.flatnonzero(rms_db > noise_db)
        if loud.size == 0:
            # Whole tail is below threshold. That usually means the scan window
            # opened after the music already stopped, and reporting the entire
            # window as silence would cut real audio on a long fade. Say
            # "unknown" and let the caller fall back to the live detector.
            return 0.0
        window_s = float(window) / float(sr)
        decoded_s = float(n_windows) * window_s
        # +1 window: silence starts at the END of the last loud window.
        trailing = decoded_s - ((float(loud[-1]) + 1.0) * window_s)
        if trailing > 0.0:
            return max(0.0, trailing)

        # Analogue-mastered karaoke discs commonly end in a steady encoded
        # hiss around -50..-40 dBFS.  A fixed -55 dBFS gate therefore calls
        # ten seconds of obvious dead air "audio" and defeats the handoff for
        # exactly the Sound Choice-era material that needs it most.
        #
        # Admit a second, deliberately narrow case: at least three seconds of
        # a stable terminal floor, itself no louder than -46 dBFS (was -38, which also took a steady quiet synth pad for hiss and cut the end of songs), following
        # materially louder programme audio.  The relative threshold stops at
        # the beginning of that floor.  Short pauses, quiet musical outros and
        # active fades do not satisfy all three conditions.
        floor_windows = max(1, int(round(2.0 / window_s)))
        minimum_tail_windows = max(1, int(round(3.0 / window_s)))
        if rms_db.size <= floor_windows + minimum_tail_windows:
            return 0.0
        terminal = rms_db[-floor_windows:]
        floor_db = float(np.median(terminal))
        floor_spread = float(np.percentile(terminal, 90) - np.percentile(terminal, 10))
        if floor_db > -46.0 or floor_spread > 3.0:
            return 0.0
        programme_peak = float(np.percentile(rms_db[:-floor_windows], 95))
        if programme_peak < floor_db + 12.0:
            return 0.0
        adaptive_threshold = min(-40.0, floor_db + 6.0)
        meaningful = np.flatnonzero(rms_db > adaptive_threshold)
        if meaningful.size == 0:
            return 0.0
        adaptive_trailing_windows = n_windows - (int(meaningful[-1]) + 1)
        if adaptive_trailing_windows < minimum_tail_windows:
            return 0.0
        return float(adaptive_trailing_windows) * window_s
    except Exception:
        if raise_on_error:
            raise
        return 0.0


def audible_through_end(
    path: str,
    window_seconds: float = 0.5,
    threshold_db: float = -40.0,
    sr: int = 16000,
    *,
    duration_hint: float = 0.0,
) -> bool:
    """True only when the LAST ``window_seconds`` of the file are clearly programme audio.

    detect_trailing_silence answers 0.0 for several different situations (music runs to the last sample, a fully silent tail, a quiet
    outro, steady hiss), so a 0.0 cannot be read as "the audio ends at the end of the file". This probe separates the first case: a
    loud-enough final window means the audio genuinely ends with the file. Any doubt (missing file, decode problem, short decode) is False.
    """
    try:
        import os

        if not path or not os.path.exists(str(path)):
            return False
        sr = max(1000, int(sr))
        window_seconds = max(0.1, float(window_seconds))
        duration = probe_duration_seconds(path)
        if duration <= 0:
            duration = max(0.0, float(duration_hint or 0.0))
        if not np.isfinite(duration) or duration <= 0:
            return False
        samples = _decode_pcm(
            path, sr=sr, channels=2,
            start_seconds=max(0.0, duration - (window_seconds + 1.5)), timeout=20)
        frames = samples.size // 2
        need = int(round(window_seconds * sr))
        if frames < need:
            return False
        tail = samples[: frames * 2].reshape(-1, 2)[-need:].astype(np.float64)
        rms = np.sqrt(np.mean(np.square(tail), axis=0))
        level_db = 20.0 * np.log10(max(float(rms.max()), 1e-9))
        return bool(level_db > float(threshold_db))
    except Exception:
        return False


def peaks(pcm: np.ndarray, n_cols: int) -> np.ndarray:
    """min/max envelope per output column for the waveform.
    Returns an (n_cols, 2) array of (min, max) in [-1, 1]."""
    n_cols = max(1, int(n_cols))
    pcm = np.asarray(pcm, dtype=np.float32)
    out = np.zeros((n_cols, 2), dtype=np.float32)
    if pcm.size == 0:
        return out
    # Trim to a whole number of columns so reshape is exact, then min/max per bin.
    bin_size = max(1, pcm.size // n_cols)
    usable = bin_size * n_cols
    if usable <= 0:
        out[:, 0] = pcm.min()
        out[:, 1] = pcm.max()
        return out
    block = pcm[:usable].reshape(n_cols, bin_size)
    out[:, 0] = block.min(axis=1)
    out[:, 1] = block.max(axis=1)
    return out
