"""Rule probes for tools/mutate_songend.py: questions asked straight to `singws-songend --ask` (the function behind singws_songend_json) with the answer
Python's own formula gives. The replay machine never calls these rules through the JSON entry point, so without probes a mutant there cannot be killed.
The formulas are copied from the app (0.2.18.1.py) and checked against it by test_songend_drive.py."""
import itertools
import random


def _flags(n):
    return list(itertools.product([False, True], repeat=n))


def probes():
    """[(request dict, expected "v")]"""
    out = []
    names = ["auto_advance", "crossfade", "prefired", "has_playlist", "bg_playing", "bg_enabled", "bg_autoplay"]
    for combo in _flags(7):  # every one of the 128 flag combinations: each flag position and polarity matters
        a, c, pre, pl, bp, be, ba = combo
        out.append((dict(op="verified_end_allowed", **dict(zip(names, combo))), (not a) and c and (not pre) and pl and (not bp) and be and ba))
    rng = random.Random(11)
    for enabled, cdg in itertools.product([False, True], repeat=2):
        for cue in (None, 10.0, 0.0):
            for delay, need in ((0.0, 0.0), (3.0, 4.0), (2.5, 0.5)):
                for elapsed, remain in ((0.0, 99.0), (9.9, 5.0), (10.0, 4.0), (13.0, 3.9), (13.0, 4.0), (12.9, 4.0), (60.0, 0.0), (2.5, 30.0), (3.0, 30.0)):
                    exp = bool(enabled and cdg and cue is not None and elapsed >= cue + delay and remain >= need)
                    out.append((dict(op="lyric_cue_ready", enabled=enabled, cdg_mode=cdg, cue=cue, delay=delay, need=need, elapsed=elapsed, remain=remain), exp))
    for _ in range(300):
        safe, conf = rng.choice([False, True]), rng.choice([0.0, 0.84, 0.85, 0.9, 1.0])
        ve = rng.choice([None, 0.0, 50.0, 120.0])
        out.append((dict(op="visual_end_trusted", safe=safe, visual_end=ve, confidence=conf), bool(safe and ve is not None and conf >= 0.85)))
        el = rng.choice([49.9, 50.0, 50.1, 120.0, 130.0])
        out.append((dict(op="visual_end_reached", visual_end=ve, confidence=conf, elapsed=el), bool(ve is not None and conf >= 0.85 and not (el < ve))))
        ov, tt, ae, e2 = rng.choice([0.0, 2.0]), rng.choice([False, True]), rng.choice([100.0]), rng.choice([97.9, 98.0, 99.0, 100.0, 101.0])
        out.append((dict(op="overlap_window", overlap_s=ov, trim_tail=tt, audio_end=ae, elapsed=e2), bool(ov > 0.0 and tt and ae - ov <= e2 < ae)))
        db, thr = rng.choice([None, -38.0, -37.9, -60.0]), -38.0
        e3, th = rng.choice([102.4, 102.5, 103.0]), 2.5
        out.append((dict(op="tail_cleared", elapsed=e3, audio_end=100.0, threshold_s=th, db=db, db_threshold=thr), bool(not (e3 < 100.0 + th) and not (db is not None and db > thr))))
    for accum, dt, db, thr in itertools.product([0.0, 1.25], [0.25, 0.5], [None, -38.0, -37.9, -90.0], [-38.0]):
        out.append((dict(op="silence_accum", accum=accum, dt=dt, db=db, db_threshold=thr), accum + dt if (db is None or db <= thr) else 0.0))
    for threshold, remain, elapsed, ve, cr, cm in itertools.product([2.5, 0.4], [4.0, 6.0, 6.1], [89.9, 90.0, 95.0], [90.0], [6.0], [0.7, 0.1, 1.5]):
        out.append((dict(op="confident_threshold", threshold=threshold, remain=remain, elapsed=elapsed, visual_end=ve, confident_remain_s=cr, confident_min_s=cm),
                    min(threshold, max(0.3, cm)) if (remain <= cr and elapsed >= ve) else threshold))
    for hb, hp, rp, ep, es in itertools.product([False, True], repeat=5):
        exp = ({"action": "schedule", "reset_stale": rp, "delay_ms": 60 if es else 120} if (hb and hp and not ep)
               else {"action": "verify" if (hb and hp) else "blocked", "reset_stale": False, "delay_ms": 0})
        out.append((dict(op="resume_plan", has_bg=hb, has_playlist=hp, raw_playing=rp, effective_playing=ep, end_silence=es), exp))
    for fl in itertools.product([False, True], repeat=9):
        names = ("crossfade", "early_auto", "end_silence", "early_reason", "has_bg", "has_playlist", "bg_playing", "bg_enabled", "bg_autoplay")
        d = dict(zip(names, fl))
        out.append((dict(op="can_overlap", **d), bool(d["crossfade"] and not d["early_auto"] and not d["end_silence"] and not d["early_reason"] and d["has_bg"] and d["has_playlist"]
                                                      and not d["bg_playing"] and d["bg_enabled"] and d["bg_autoplay"])))
    for ended, current, pt, nip in itertools.product([3, 4], [3, 4], [False, True], [False, True]):
        out.append((dict(op="auto_advance", ended=ended, current=current, pending_token=pt, next_in_progress=nip), "stale" if current != ended else ("yielded" if (pt or nip) else "play")))
    return out
