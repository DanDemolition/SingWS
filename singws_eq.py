"""Settings of the 10-band graphic EQ: centre frequencies, presets, and the gains and on/off state the audio engines read.

No audio passes through here. The Rust engine and the mpv filters do the filtering; reference_dsp/eq.py is the Python reference they are tested against.
"""

from __future__ import annotations

import threading
from typing import Sequence


# Standard ISO 10-band centre frequencies used by every consumer graphic EQ.
DEFAULT_BANDS_HZ: tuple[float, ...] = (
    31.5, 63.0, 125.0, 250.0, 500.0,
    1000.0, 2000.0, 4000.0, 8000.0, 16000.0,
)

DEFAULT_Q = 1.4  # roughly one octave wide; the canonical graphic-EQ choice

PRESETS: dict[str, tuple[float, ...]] = {
    "Flat":         (0,   0,   0,   0,   0,   0,   0,   0,   0,   0),
    "Vocal Boost":  (-2, -2,  -1,   0,   2,   4,   5,   4,   2,   0),
    "Rock":         (5,   4,   3,   1,  -1,  -1,   1,   3,   4,   5),
    "Bass Boost":   (7,   6,   5,   3,   1,   0,   0,   0,   0,   0),
    "Treble Boost": (0,   0,   0,   0,   0,   1,   3,   5,   6,   7),
    "Loudness":     (5,   4,   1,   0,  -1,   0,   0,   2,   4,   6),
    "Karaoke Vocal":(-3, -3,  -2,  -1,   1,   3,   4,   3,   2,   0),
}


class GraphicEQ:
    """The gains and on/off state of one EQ."""

    def __init__(self, sample_rate: float = 44100.0, channels: int = 2, bands_hz: Sequence[float] = DEFAULT_BANDS_HZ, q: float = DEFAULT_Q):
        self._lock = threading.RLock()
        self._bands_hz = tuple(float(f) for f in bands_hz)
        self._gains_db = [0.0] * len(self._bands_hz)
        self._enabled = False
        self._is_flat_cached = True

    def set_enabled(self, enabled: bool):
        with self._lock:
            self._enabled = bool(enabled)

    def enabled(self) -> bool:
        return self._enabled

    def gains_db(self) -> list[float]:
        with self._lock:
            return list(self._gains_db)

    def set_gain_db(self, band_index: int, value_db: float):
        with self._lock:
            if not (0 <= band_index < len(self._gains_db)):
                return
            self._gains_db[band_index] = float(value_db)
            self._is_flat_cached = self._compute_is_flat()

    def set_all_gains_db(self, gains: Sequence[float]):
        with self._lock:
            n = min(len(gains), len(self._gains_db))
            for i in range(n):
                self._gains_db[i] = float(gains[i])
            self._is_flat_cached = self._compute_is_flat()

    def is_flat(self) -> bool:
        return self._is_flat_cached

    def _compute_is_flat(self) -> bool:
        return all(abs(g) < 0.05 for g in self._gains_db)
