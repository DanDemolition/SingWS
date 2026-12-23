import unittest
from unittest.mock import patch

import numpy as np

import phrase_detect as pd


class PeaksTests(unittest.TestCase):
    def test_peaks_shape_and_range(self):
        pcm = np.linspace(-1.0, 1.0, 8000, dtype=np.float32)
        p = pd.peaks(pcm, 100)
        self.assertEqual(p.shape, (100, 2))
        # min column <= max column everywhere
        self.assertTrue(np.all(p[:, 0] <= p[:, 1]))
        # overall extremes preserved
        self.assertAlmostEqual(float(p[:, 0].min()), -1.0, places=2)
        self.assertAlmostEqual(float(p[:, 1].max()), 1.0, places=2)

    def test_peaks_empty(self):
        p = pd.peaks(np.zeros(0, dtype=np.float32), 50)
        self.assertEqual(p.shape, (50, 2))


class AppUsesOnlyWhatExists(unittest.TestCase):
    def test_every_phrase_detect_name_the_app_reads_is_defined(self):
        import re
        from pathlib import Path
        app = (Path(__file__).parent / "0.2.18.1.py").read_text(encoding="utf-8")
        names = set(re.findall(r"\bphrase_detect\.([A-Za-z_]\w*)", app)) - {"py"}
        self.assertIn("ANALYSIS_VERSION", names)
        self.assertEqual(sorted(n for n in names if not hasattr(pd, n)), [])


class ToneWavFixture:
    """Builds stereo tone WAVs for the silence-scan tests."""

    SR = 16000

    def _write_wav(self, *segments):
        """Write a stereo WAV from (seconds, amplitude) tone segments."""
        import math
        import os
        import struct
        import tempfile
        import wave

        handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        self.addCleanup(lambda: os.unlink(handle.name))
        with wave.open(handle, "wb") as wav:
            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(self.SR)
            chunk = bytearray()
            for seconds, amp in segments:
                for i in range(int(self.SR * seconds)):
                    v = int(amp * 32767.0 * math.sin(2.0 * math.pi * 440.0 * i / self.SR))
                    chunk += struct.pack("<hh", v, v)
            wav.writeframes(bytes(chunk))
        handle.close()
        return handle.name


class DetectLeadSilenceTests(ToneWavFixture, unittest.TestCase):
    """FFmpeg-based lead-silence scan (replaces the GStreamer level scan)."""

    def test_measures_leading_silence(self):
        path = self._write_wav((1.2, 0.0), (1.0, 0.5))
        self.assertAlmostEqual(pd.detect_lead_silence(path), 1.2, delta=0.15)

    def test_short_lead_in_returns_zero(self):
        path = self._write_wav((0.3, 0.0), (1.0, 0.5))
        self.assertEqual(pd.detect_lead_silence(path), 0.0)

    def test_tone_from_start_returns_zero(self):
        path = self._write_wav((1.0, 0.5))
        self.assertEqual(pd.detect_lead_silence(path), 0.0)

    def test_fully_silent_scan_returns_zero(self):
        path = self._write_wav((2.0, 0.0))
        self.assertEqual(pd.detect_lead_silence(path), 0.0)

    def test_long_silence_clamps_to_ten_seconds(self):
        path = self._write_wav((12.0, 0.0), (1.0, 0.5))
        self.assertEqual(pd.detect_lead_silence(path), 10.0)

    def test_missing_file_returns_zero(self):
        self.assertEqual(pd.detect_lead_silence("/nonexistent/file.mp3"), 0.0)

    def test_quiet_noise_floor_counts_as_silence(self):
        # A -60 dBFS lead-in stays under the -50 dB threshold, so it is
        # measured as silence before the real content starts.
        path = self._write_wav((1.0, 0.001), (1.0, 0.5))
        self.assertAlmostEqual(pd.detect_lead_silence(path), 1.0, delta=0.15)


class DetectTrailingSilenceTests(ToneWavFixture, unittest.TestCase):
    """Tail scan that tells the end-of-song detector where audio really stops.

    Every ambiguous or failed case must report 0.0 ("no trailing silence"), so
    the caller plays the file out in full rather than clipping a final note.
    """

    def test_measures_trailing_silence(self):
        path = self._write_wav((2.0, 0.5), (1.5, 0.0))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 1.5, delta=0.15)

    def test_known_duration_rescues_missing_metadata(self):
        path = self._write_wav((2.0, 0.5), (1.5, 0.0))
        with patch.object(pd, "probe_duration_seconds", return_value=0.0):
            self.assertAlmostEqual(pd.detect_trailing_silence(
                path, duration_hint=3.5, raise_on_error=True), 1.5, delta=0.15)

    def test_metadata_duration_takes_precedence_over_library_hint(self):
        path = self._write_wav((2.0, 0.5), (1.5, 0.0))
        self.assertAlmostEqual(pd.detect_trailing_silence(
            path, duration_hint=300.0, raise_on_error=True), 1.5, delta=0.15)

    def test_strict_scan_exposes_decode_failure(self):
        path = self._write_wav((1.0, 0.5))
        with patch.object(pd, "_decode_pcm", side_effect=RuntimeError("decoder unavailable")):
            with self.assertRaisesRegex(RuntimeError, "decoder unavailable"):
                pd.detect_trailing_silence(path, raise_on_error=True)
            self.assertEqual(pd.detect_trailing_silence(path), 0.0)

    def test_strict_scan_exposes_unknown_duration(self):
        path = self._write_wav((1.0, 0.5))
        with patch.object(pd, "probe_duration_seconds", return_value=0.0):
            with self.assertRaisesRegex(ValueError, "duration unavailable"):
                pd.detect_trailing_silence(path, raise_on_error=True)

    def test_audible_through_end_true_when_music_runs_to_the_last_sample(self):
        path = self._write_wav((2.0, 0.5))
        self.assertTrue(pd.audible_through_end(path))

    def test_audible_through_end_false_for_silent_hiss_quiet_or_missing_tail(self):
        for tail in ((1.5, 0.0), (1.5, 0.001), (1.5, 0.005)):
            path = self._write_wav((2.0, 0.5), tail)
            self.assertFalse(pd.audible_through_end(path), tail)
        self.assertFalse(pd.audible_through_end("/nonexistent/file.mp3"))

    def test_tone_to_the_end_returns_zero(self):
        path = self._write_wav((2.0, 0.5))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 0.0, delta=0.15)

    def test_quiet_outro_is_not_counted_as_silence(self):
        # The case that clipped last notes: a -34 dBFS outro is quiet enough to
        # read as "silent" on the live meter, but it is still music and must
        # not be reported as trailing silence.
        path = self._write_wav((2.0, 0.5), (2.0, 0.02))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 0.0, delta=0.15)

    def test_fade_out_tail_stops_at_the_last_audible_moment(self):
        path = self._write_wav((1.0, 0.5), (1.0, 0.05), (1.0, 0.005), (1.0, 0.0))
        # 0.005 is ~-46 dBFS, still above the -55 dB floor, so only the true
        # digital-silence second counts.
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 1.0, delta=0.15)

    def test_fully_silent_scan_returns_zero(self):
        path = self._write_wav((2.0, 0.0))
        self.assertEqual(pd.detect_trailing_silence(path), 0.0)

    def test_missing_file_returns_zero(self):
        self.assertEqual(pd.detect_trailing_silence("/nonexistent/file.mp3"), 0.0)

    def test_noise_floor_above_threshold_reports_no_silence(self):
        # Analogue-sourced karaoke tracks often have a long, steady hissy tail.
        # It is dead air even though it sits above the strict -55 dBFS floor.
        path = self._write_wav((1.0, 0.5), (2.0, 0.01))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 0.0, delta=0.15)

    def test_long_stable_analogue_noise_floor_counts_as_dead_tail(self):
        path = self._write_wav((2.0, 0.5), (4.0, 0.003))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 4.0, delta=0.15)

    def test_a_long_steady_quiet_tone_at_minus_40_dbfs_is_music_not_dead_air(self):
        # 2026-10-29 show: "Disillusioned" ended in a quiet steady passage; the old -38 dBFS floor rule called it hiss and the
        # background music faded in over the last 18 seconds. Anything louder than -46 dBFS now counts as audio.
        path = self._write_wav((2.0, 0.5), (6.0, 0.01))
        self.assertEqual(pd.detect_trailing_silence(path), 0.0)

    def test_the_default_gate_is_more_sensitive_than_minus_55_dbfs(self):
        # 0.0015 is about -56 dBFS: audible to a careful listener, below the old gate, above the new one.
        path = self._write_wav((2.0, 0.5), (3.0, 0.0015), (1.0, 0.0))
        self.assertAlmostEqual(pd.detect_trailing_silence(path), 1.0, delta=0.15)

    def test_long_quiet_musical_outro_is_not_treated_as_dead_tail(self):
        path = self._write_wav((2.0, 0.5), (4.0, 0.02))
        self.assertEqual(pd.detect_trailing_silence(path), 0.0)


if __name__ == "__main__":
    unittest.main()
