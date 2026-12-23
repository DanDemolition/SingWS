"""The editor's analysis (rust_phrase.py -> singws-phrase): tempo, suggested start and sections on synthetic songs."""
import unittest
from unittest import mock

import numpy as np

import rust_phrase

NEEDS_RUST = unittest.skipIf(rust_phrase._library() is None, "libsingws_dsp_ffi is not built here")
SECTION_TYPES = ("Intro", "Verse", "Chorus", "Bridge", "Instrumental", "Outro")


def suggest_start(pcm, sr, bpm=None, search_fraction=0.35):
    return rust_phrase._ask({"op": "suggest_start", "sr": sr, "bpm": bpm, "fraction": search_fraction}, pcm)


def detect_sections(pcm, sr, bpm=None):
    return rust_phrase._ask({"op": "sections", "sr": sr, "bpm": bpm}, pcm)


def estimate_tempo_and_beat(pcm, sr):
    return rust_phrase.tempo(pcm, sr)


def estimate_bpm(pcm, sr):
    found = rust_phrase.tempo(pcm, sr)
    return found["bpm"] if found else None


@NEEDS_RUST
class SuggestTests(unittest.TestCase):
    def _silence_then_tone(self, sr=8000, silence_s=10.0, tone_s=10.0):
        n_sil = int(sr * silence_s)
        n_tone = int(sr * tone_s)
        t = np.arange(n_tone) / sr
        tone = 0.6 * np.sin(2 * np.pi * 220 * t).astype(np.float32)
        return np.concatenate([np.zeros(n_sil, dtype=np.float32), tone]), sr

    def test_suggest_finds_boundary(self):
        pcm, sr = self._silence_then_tone(silence_s=10.0, tone_s=15.0)
        s = suggest_start(pcm, sr)  # search_fraction 0.35 of 25s ~= 8.75s -> won't see 10s boundary
        # widen search to include the 10s boundary
        s = suggest_start(pcm, sr, search_fraction=0.6)
        self.assertIsNotNone(s)
        self.assertAlmostEqual(s, 10.0, delta=0.6)

    def test_suggest_snaps_to_bar(self):
        pcm, sr = self._silence_then_tone(silence_s=10.0, tone_s=15.0)
        # 120 BPM -> 2.0 s/bar; nearest bar to ~10.0s is 10.0s exactly.
        s = suggest_start(pcm, sr, bpm=120, search_fraction=0.6)
        self.assertIsNotNone(s)
        spb = 4 * 60.0 / 120.0
        self.assertAlmostEqual(s / spb, round(s / spb), places=3)

    def test_suggest_none_on_silence(self):
        self.assertIsNone(suggest_start(np.zeros(8000 * 5, dtype=np.float32), 8000))

    def test_suggest_none_on_short(self):
        self.assertIsNone(suggest_start(np.zeros(100, dtype=np.float32), 8000))


@NEEDS_RUST
class DetectSectionsTests(unittest.TestCase):
    SR = 16000

    def _section(self, freq, amp, noise, secs):
        n = int(self.SR * secs)
        t = np.arange(n) / self.SR
        rng = np.random.RandomState(int(freq))  # deterministic per section type
        sig = amp * np.sin(2 * np.pi * freq * t)
        if noise > 0:
            sig = sig + noise * rng.randn(n).astype(np.float32)
        return sig.astype(np.float32)

    def _song(self):
        # Intro (quiet, low instrumental) → Verse → Chorus → Verse → Chorus.
        intro = self._section(110, 0.15, 0.0, 12)
        verse = self._section(220, 0.40, 0.20, 14)
        chorus = self._section(330, 0.85, 0.35, 14)
        pcm = np.concatenate([intro, verse, chorus, verse, chorus])
        seams = [12, 26, 40, 54]
        return pcm, seams

    def test_boundaries_near_seams(self):
        pcm, seams = self._song()
        secs = detect_sections(pcm, self.SR)
        self.assertGreaterEqual(len(secs), 2)
        # every detected boundary is time-ordered and well-formed
        times = [s["seconds"] for s in secs]
        self.assertEqual(times, sorted(times))
        for s in secs:
            self.assertIn(s["from_type"], SECTION_TYPES)
            self.assertIn(s["to_type"], SECTION_TYPES)
            self.assertTrue(0.0 <= s["confidence"] <= 1.0)
            self.assertEqual(s["label"], f"{s['from_type']}→{s['to_type']}")
        # at least half of the true seams have a detected boundary within 3.5s
        hits = sum(any(abs(t - seam) <= 3.5 for t in times) for seam in seams)
        self.assertGreaterEqual(hits, 2)

    def test_structural_labels(self):
        pcm, _ = self._song()
        secs = detect_sections(pcm, self.SR)
        # the quiet first section should read as Intro or Instrumental
        self.assertIn(secs[0]["from_type"], ("Intro", "Instrumental"))
        # the loud, repeated section should surface as a Chorus somewhere
        all_types = {s["from_type"] for s in secs} | {s["to_type"] for s in secs}
        self.assertIn("Chorus", all_types)

    def test_bar_snap(self):
        pcm, _ = self._song()
        secs = detect_sections(pcm, self.SR, bpm=120)  # 2.0 s/bar
        spb = 4 * 60.0 / 120.0
        for s in secs:
            self.assertAlmostEqual(s["seconds"] / spb, round(s["seconds"] / spb), places=3)

    def test_deterministic(self):
        pcm, _ = self._song()
        a = detect_sections(pcm, self.SR)
        b = detect_sections(pcm, self.SR)
        self.assertEqual([x["seconds"] for x in a], [x["seconds"] for x in b])
        self.assertEqual([x["label"] for x in a], [x["label"] for x in b])

    def test_short_and_silence(self):
        self.assertEqual(detect_sections(np.zeros(self.SR * 3, dtype=np.float32), self.SR), [])
        self.assertEqual(detect_sections(np.zeros(self.SR * 30, dtype=np.float32), self.SR), [])


@NEEDS_RUST
class EstimateBpmTests(unittest.TestCase):
    SR = 16000

    def _click_track(self, bpm, secs=20.0):
        n = int(self.SR * secs)
        sig = np.zeros(n, dtype=np.float32)
        period = int(self.SR * 60.0 / bpm)
        click = np.exp(-np.linspace(0, 8, int(self.SR * 0.03))).astype(np.float32)
        for start in range(0, n - click.size, period):
            sig[start:start + click.size] += click
        return sig

    def test_estimates_known_tempo(self):
        for bpm in (90, 120, 140):
            est = estimate_bpm(self._click_track(bpm), self.SR)
            self.assertIsNotNone(est)
            # accept the exact tempo or a clean octave (half/double), within 4%
            ratios = [est / bpm, est / (bpm / 2.0), est / (bpm * 2.0)]
            self.assertTrue(any(abs(r - 1.0) < 0.04 for r in ratios),
                            f"bpm={bpm} est={est}")

    def test_silence_and_short(self):
        self.assertIsNone(estimate_bpm(np.zeros(self.SR * 10, dtype=np.float32), self.SR))
        self.assertIsNone(estimate_bpm(np.zeros(self.SR * 2, dtype=np.float32), self.SR))

    def test_deterministic(self):
        ct = self._click_track(128)
        self.assertEqual(estimate_bpm(ct, self.SR), estimate_bpm(ct, self.SR))


@NEEDS_RUST
class TempoAndBeatTests(unittest.TestCase):
    SR = 16000

    def _click_track(self, bpm, secs=20.0, phase=0.0):
        n = int(self.SR * secs)
        sig = np.zeros(n, dtype=np.float32)
        period = int(self.SR * 60.0 / bpm)
        click = np.exp(-np.linspace(0, 8, int(self.SR * 0.03))).astype(np.float32)
        start0 = int(self.SR * phase)
        for start in range(start0, n - click.size, period):
            sig[start:start + click.size] += click
        return sig

    def test_returns_bpm_and_beat(self):
        res = estimate_tempo_and_beat(self._click_track(120), self.SR)
        self.assertIsNotNone(res)
        ratios = [res["bpm"] / 120.0, res["bpm"] / 60.0, res["bpm"] / 240.0]
        self.assertTrue(any(abs(r - 1.0) < 0.04 for r in ratios))
        self.assertIsNotNone(res["first_beat"])
        self.assertTrue(0.0 <= res["confidence"] <= 1.0)

    def test_bpm_is_precise(self):
        # Sub-BPM precision (parabolic interpolation) — critical so an N-bar loop
        # doesn't drift. Use tempos that don't land on integer autocorr lags.
        for bpm in (98.0, 117.3, 123.5, 140.7):
            est = estimate_tempo_and_beat(self._click_track(bpm, secs=24), self.SR)["bpm"]
            # accept the exact tempo or a clean octave, within 0.6 BPM
            cands = [est, est / 2.0, est * 2.0]
            self.assertTrue(any(abs(c - bpm) < 0.6 for c in cands), f"bpm={bpm} est={est}")

    def test_first_beat_tracks_phase(self):
        # A click track offset by ~0.25s: first_beat (mod beat) should sit near
        # the clicks, not at 0. (Downbeat phase is within one bar.)
        res = estimate_tempo_and_beat(self._click_track(120, phase=0.25), self.SR)
        self.assertIsNotNone(res)
        beat = 60.0 / res["bpm"]
        fb_mod = res["first_beat"] % beat
        # distance to the true 0.25s click phase (circular within a beat)
        d = min(abs(fb_mod - 0.25), beat - abs(fb_mod - 0.25))
        self.assertLess(d, 0.08)


class WithoutTheLibrary(unittest.TestCase):
    def test_no_library_means_no_answer(self):
        with mock.patch.object(rust_phrase, "_library", return_value=None):
            self.assertIsNone(rust_phrase.tempo(np.zeros(100, dtype=np.float32), 16000))
            self.assertIsNone(rust_phrase.waveform(np.zeros(100, dtype=np.float32), 16000, 10, None))


@NEEDS_RUST
class EditorShapes(unittest.TestCase):
    def test_answers_in_the_editors_shapes(self):
        t = np.arange(16000 * 12) / 16000
        pcm = (np.sin(2 * np.pi * 220 * t) * (np.mod(t, 0.5) < 0.1)).astype(np.float32)
        peaks, bpm, suggested, sections = rust_phrase.waveform(pcm, 16000, 100, None)
        self.assertEqual(peaks.shape, (100, 2))
        self.assertAlmostEqual(bpm, 120.0, delta=0.5)
        self.assertIsInstance(suggested, float)
        self.assertIsInstance(sections, list)
        self.assertEqual(set(rust_phrase.tempo(pcm, 16000)), {"bpm", "first_beat", "confidence"})


if __name__ == "__main__":
    unittest.main()
