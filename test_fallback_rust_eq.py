"""The fallback player's EQ: the Rust library filters with the app's EQ settings, the same filter as the music engine."""
import unittest

import numpy as np

import rust_master_dsp
from singws_eq import GraphicEQ

GAINS = [6.0, 3.0, 0.0, -4.0, 0.0, 2.0, 0.0, -6.0, 3.0, 5.0]


@unittest.skipUnless(rust_master_dsp.available(), "Rust DSP library not built")
class FallbackRustEqTest(unittest.TestCase):
    def test_one_band_boosts_its_own_frequency_and_leaves_the_rest(self):
        settings = GraphicEQ(48000)
        settings.set_gain_db(5, 6.0)  # 1 kHz
        settings.set_enabled(True)
        for hz, want in ((1000.0, 6.0), (63.0, 0.0), (12000.0, 0.0)):
            x = np.repeat((0.05 * np.sin(2 * np.pi * hz * np.arange(48000) / 48000)).astype(np.float32)[:, None], 2, axis=1)
            native = rust_master_dsp.RustGraphicEq(48000)
            y = np.concatenate([native.process(settings, x[i:i + 512]) for i in range(0, len(x), 512)])
            rms = lambda a: float(np.sqrt(np.mean(np.square(a[24000:]))))
            self.assertAlmostEqual(20 * np.log10(rms(y) / rms(x)), want, delta=0.3, msg=f"{hz} Hz")

    def test_off_or_flat_leaves_the_audio_alone(self):
        x = np.ones((64, 2), dtype=np.float32) * 0.1
        native, settings = rust_master_dsp.RustGraphicEq(48000), GraphicEQ(48000)
        settings.set_enabled(True)
        self.assertIs(native.process(settings, x), x)
        settings.set_all_gains_db(GAINS)
        settings.set_enabled(False)
        self.assertIs(native.process(settings, x), x)


if __name__ == "__main__":
    unittest.main()
