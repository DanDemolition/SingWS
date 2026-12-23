#!/usr/bin/env python3
"""Compare the Rust beat/section analysis (singws-phrase) with phrase_detect.py on the songs in a real library, with the tolerances of tools/phrase_parity.py. Reads audio only.

  SINGWS_MPV_FRAMEWORKS=... python3 tools/phrase_real_songs.py [--limit N] [--tracks ~/SingWS/tracks.json]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import phrase_detect as pd  # noqa: E402

CLI = os.environ.get("CARGO_TARGET_DIR", os.path.expanduser("~/.cache/singws-rust-target-karafun")) + "/release/singws-phrase"
SR = 16000  # the rate the waveform editor decodes at


def audio_for(path: Path):
    if path.suffix.lower() == ".cdg":
        for ext in (".mp3", ".MP3", ".m4a", ".wav"):
            if path.with_suffix(ext).is_file():
                return path.with_suffix(ext)
        return None
    return path if path.suffix.lower() in (".mp3", ".mp4", ".m4a", ".wav") and path.is_file() else None


def same(kind, want, got) -> bool:
    if kind == "tempo":
        if want is None or got is None:
            return (want is None) == (got is None)
        beat = (want["first_beat"] is None) == (got["first_beat"] is None) and (want["first_beat"] is None or abs(want["first_beat"] - got["first_beat"]) <= 0.02)
        return abs(want["bpm"] - got["bpm"]) <= 0.05 and beat and abs(want["confidence"] - got["confidence"]) <= 0.02
    if kind == "suggest":
        return (want is None) == (got is None) and (want is None or abs(want - got) <= 0.06)
    return got is not None and len(want) == len(got) and all(abs(a["seconds"] - b["seconds"]) <= 0.26 and a["label"] == b["label"] for a, b in zip(want, got))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tracks", default=os.path.expanduser("~/SingWS/tracks.json"))
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    songs = [p for p in (audio_for(Path(t.get("path", ""))) for t in json.load(open(a.tracks, encoding="utf-8"))) if p]
    if a.limit:
        songs = songs[: a.limit]
    stats, worst, failed = {}, [], 0
    with tempfile.TemporaryDirectory(prefix="phrase_real_") as work:
        pcm_path = os.path.join(work, "song.f32")
        for n, song in enumerate(songs):
            try:
                pcm = pd.decode_pcm_mono(str(song), sr=SR)
                pcm.astype("float32").tofile(pcm_path)
                tempo = pd.estimate_tempo_and_beat(pcm, SR)
                bpm = tempo["bpm"] if tempo else None
                wants = [("tempo", tempo), ("suggest", pd.suggest_start(pcm, SR, bpm=bpm)), ("sections", pd.detect_sections(pcm, SR, bpm=bpm))]
                ops = [{"op": "tempo", "sr": SR, "pcm_path": pcm_path}, {"op": "suggest_start", "sr": SR, "pcm_path": pcm_path, "bpm": bpm},
                       {"op": "sections", "sr": SR, "pcm_path": pcm_path, "bpm": bpm}]
                out = subprocess.run([CLI], input=json.dumps({"batch": ops}), capture_output=True, text=True, check=True, timeout=300)
                answers = json.loads(out.stdout)
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"could not analyse song {n}: {type(exc).__name__}: {str(exc)[:120]}")
                continue
            for (kind, want), got in zip(wants, answers):
                ok = same(kind, want, got.get("v"))
                s = stats.setdefault(kind, [0, 0])
                s[0] += 1
                s[1] += int(ok)
                if not ok and len(worst) < 8:
                    worst.append((kind, n, str(want)[:110], str(got.get("v"))[:110]))
    print(f"songs: {len(songs)}, not analysed: {failed}")
    for kind, (n, good) in stats.items():
        print(f"{kind}: {good}/{n} within tolerance")
    for kind, n, want, got in worst:
        print(f" - {kind} song {n}: py={want} rs={got}")
    return 0 if stats and not failed and all(good == n for n, good in stats.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
