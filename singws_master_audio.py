"""Settings of the master chain (gate, tilt EQ, exciter, compressor, limiter): the parameters and on/off state the audio engines read.

No audio passes through here. The Rust engine and the mpv filters do the processing; reference_dsp/master.py is the Python reference they are tested against.
"""

from __future__ import annotations

import threading


# ----------------------------------------------------------------------------
# Conservative defaults — "improve without overdoing it".
# ----------------------------------------------------------------------------
DEFAULT_PARAMS: dict[str, float] = {
    # Downward expander / gate. Off by default: music tails are easy to chew up,
    # so it only earns its keep on noisy sources. Very low threshold + gentle
    # ratio when enabled.
    "gate_enabled": 0.0,
    "gate_threshold_db": -58.0,
    "gate_ratio": 1.6,            # 1.0 = off; gentle downward expansion
    "gate_attack_ms": 5.0,
    "gate_release_ms": 140.0,
    "gate_floor_db": -18.0,       # max attenuation the expander may apply

    # Tilt / enhancement EQ (BBE-ish: tighten lows, add air + a little presence).
    "eq_enabled": 1.0,
    "low_shelf_hz": 90.0,
    "low_shelf_db": 1.0,
    "presence_hz": 3200.0,
    "presence_db": 1.0,
    "presence_q": 0.7,
    "high_shelf_hz": 9000.0,
    "high_shelf_db": 1.5,
    # Harmonic exciter mix (0..1). 0 by default — nonlinearity is the easiest way
    # to add distortion, so it stays opt-in. When >0, a high-passed, softly
    # saturated copy is blended in for "air".
    "exciter_mix": 0.0,
    "exciter_hz": 4000.0,

    # Compressor (soft-knee, gentle leveling — slow enough to avoid pumping).
    "comp_enabled": 1.0,
    "comp_threshold_db": -20.0,
    "comp_ratio": 2.0,
    "comp_knee_db": 6.0,
    "comp_attack_ms": 18.0,
    "comp_release_ms": 180.0,
    "comp_makeup_db": 4.0,

    # Brickwall-safety limiter. Catches the peaks the compressor lets through so
    # nothing clips, with a fast-but-smooth peak detector.
    "limiter_enabled": 1.0,
    "limiter_ceiling_db": -1.0,
    "limiter_detector_ms": 1.2,
    "limiter_release_ms": 80.0,

    # Final hard clip guard (true ceiling). Slightly below 0 dBFS.
    "output_ceiling_db": -0.1,
}


class MasterAudioProcessor:
    """The parameters and on/off state of one master chain."""

    def __init__(self, sample_rate: float = 44100.0, channels: int = 2, params: dict | None = None):
        self._lock = threading.RLock()
        self._enabled = False
        self._params = dict(DEFAULT_PARAMS)
        if params:
            self.set_params(params)

    def set_enabled(self, enabled: bool):
        with self._lock:
            self._enabled = bool(enabled)

    def enabled(self) -> bool:
        return self._enabled

    def params(self) -> dict:
        with self._lock:
            return dict(self._params)

    def set_params(self, params: dict):
        with self._lock:
            for k, v in (params or {}).items():
                if k in self._params:
                    try:
                        self._params[k] = float(v)
                    except Exception:
                        pass
