#!/usr/bin/env python3
"""Step-by-step proof of the newest Rust work, checked off automatically from each show zip (the one after_show.sh makes) or from plain log files.

    python3 tools/proof_steps.py add singws-show-20261210-2145.zip --label "show 2026-12-10 intel 1.0.4.8"
    python3 tools/proof_steps.py status          # every step PASSED / WAITING / FAILED and the NEXT one to prove

A step PASSES in a session when every piece of evidence it needs was seen in the logs and nothing disagreed. A step with a disagreement FAILS (and stays failed until a later
session passes it). WAITING means the show never exercised it: the text says what to do at the next show. Steps run in order; "ready to move on" = the step before is PASSED.
State is docs/gates/proof_steps.json (committed). Nothing here changes the app.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import time
import zipfile

LEDGER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "gates", "proof_steps.json")
LINE = re.compile(r"^\[(\d\d:\d\d:\d\d)\] \[[A-Z]+\] (?:\[([A-Z0-9-]+)\] )?(.*)$")
SONGEND_TIMING = ("prestart", "effective_duration", "audio_end")
SONGEND_RULES = ("resume_plan", "can_overlap", "auto_advance")


def read_session(paths):
    """-> (log_lines [(tag, msg)], settings dict, footprint rows [(iso, index, text)]) from zips, logs or a folder's files."""
    lines, settings, footprints = [], {}, []
    for path in paths:
        if path.lower().endswith(".zip"):
            with zipfile.ZipFile(path) as z:
                for info in z.infolist():
                    name = os.path.basename(info.filename)
                    data = z.read(info) if not info.is_dir() else b""
                    if re.fullmatch(r"singws_[0-9-]+\.log(\.[A-Za-z0-9]+)?", name):
                        lines += _parse(data.decode("utf-8", "replace"))
                    elif name == "settings.json":
                        try:
                            settings = json.loads(data.decode("utf-8", "replace"))
                        except ValueError:
                            pass
                    elif name == "footprint.csv":
                        footprints += list(csv.reader(io.StringIO(data.decode("utf-8", "replace"))))
        elif os.path.isfile(path):
            if os.path.basename(path) == "footprint.csv":
                with open(path, encoding="utf-8") as h:
                    footprints += list(csv.reader(h))
            else:
                with open(path, encoding="utf-8", errors="replace") as h:
                    lines += _parse(h.read())
    return lines, settings, footprints


def _parse(text):
    out = []
    for raw in text.splitlines():
        m = LINE.match(raw)
        if m:
            out.append((m.group(2) or "", m.group(3)))
    return out


def _mb(text):
    m = re.match(r"\s*([\d.]+)\s*([KMG])", text or "")
    return float(m.group(1)) * {"K": 1 / 1024, "M": 1, "G": 1024}[m.group(2)] if m else None


def _songend(lines, ops, want_owner_ok=True):
    seen, bad = set(), []
    for tag, msg in lines:
        if tag != "SONGEND-DRIVE":
            continue
        m = re.search(r"decision=([a-z_]+)", msg)
        if not m or m.group(1) not in ops:
            continue
        seen.add(m.group(1))
        if "disagreement=1" in msg:
            bad.append(msg[:120])
    return seen, bad


def check_songend(ops, label, need):
    def run(lines, settings, footprints):
        seen, bad = _songend(lines, ops)
        if bad:
            return "FAILED", f"{len(bad)} disagreement(s), first: {bad[0]}"
        missing = [o for o in ops if o not in seen]
        if missing:
            return "WAITING", f"not seen yet: {', '.join(missing)}. {need}"
        return "PASSED", f"{label}: {', '.join(sorted(seen))} all agreed"
    return run


def check_queue_shadow(lines, settings, footprints):
    tagged = [m for t, m in lines if t == "QUEUE-STATE-SHADOW"]
    mism = [m for m in tagged if m.startswith("MISMATCH")]
    if mism:
        return "FAILED", f"{len(mism)} mismatch(es), first: {mism[0][:140]}"
    if any(m.startswith("enabled") and "available=0" in m for m in tagged):
        return "FAILED", "the Rust queue helper was not found (available=0)"
    if any(m.startswith("first check clean") or m.startswith("clean:") for m in tagged):
        return "PASSED", "queue-state shadow compared the queue and agreed"
    return "WAITING", "no comparison ran: at the show let singers request songs and the host change the queue for a few minutes (one check per 30 s)"


def check_queue_driver(lines, settings, footprints):
    mode = str(settings.get("queue_state_driver", "")) if isinstance(settings, dict) else ""
    tagged = [m for t, m in lines if t == "QUEUE-STATE-SHADOW"]
    if mode and mode != "apply":
        return "WAITING", f"queue_state_driver is {mode!r}, not 'apply'"
    if any(m.startswith("MISMATCH") for m in tagged):
        return "FAILED", "a mismatch in the same session: the driver's removals cannot be trusted yet"
    removed = [m for m in tagged if m.startswith("driver removed")]
    if removed:
        return "PASSED", f"driver removed stale requests the host had deleted ({len(removed)} time(s)) with no mismatch"
    return "WAITING", "driver never had anything to remove: at the show, have the host delete a singer's request from the KaraFun/host queue while the app is up"


def check_memory(lines, settings, footprints):
    rows = [(r[2], _mb(r[2])) for r in footprints if len(r) >= 3 and _mb(r[2]) is not None]
    if len(rows) < 3:
        return "WAITING", f"{len(rows)} memory sample(s) in the zip, need 3+ (run_intel_checks.sh starts the sampler; leave SingWS up for 30+ minutes with songs playing)"
    first, last = rows[0][1], rows[-1][1]
    return "PASSED", f"{len(rows)} samples, footprint {first:.0f} MB -> {last:.0f} MB ({last - first:+.0f} MB): send this to be analysed, the step only proves the data exists"


def check_iina(lines, settings, footprints):
    slow = [m for t, m in lines if "bridge isPlaying took" in m and "calling thread" in m]   # the background poller's slow calls do not touch the GUI
    plays = sum(1 for t, m in lines if "[SONGEND-DRIVE]" in m or t == "SONGEND-DRIVE")
    if not plays:
        return "WAITING", "no songs played in these logs"
    return "PASSED", f"{len(slow)} slow isPlaying call(s) (>=80 ms) on the GUI thread over the show" + ("; the poller thread is not enough, look at the stall stacks" if len(slow) >= 5 else "; the background poller is keeping the GUI thread clear")


def check_crash(lines, settings, footprints):
    crashes = [m for t, m in lines if "CRASH" in m.upper() and "unhandled" in m.lower()]
    if crashes:
        return "FAILED", f"{len(crashes)} crash line(s); the probe's detail follows them in the log: {crashes[0][:120]}"
    if not lines:
        return "WAITING", "no log lines"
    return "PASSED", "no crash lines this session (the probe stays armed)"


STEPS = [
    ("songend_timing", "Song-end timing rules (prestart, effective duration, audio end)", check_songend(SONGEND_TIMING, "timing rules", "Play 3+ songs to the end with the song-end gates on.")),
    ("songend_rules", "Song-end follow-up rules (music resume, overlap, auto advance)", check_songend(SONGEND_RULES, "follow-up rules", "Let a song end with music resume and the next singer auto-advancing; use a duet/overlap song if you have one.")),
    ("queue_shadow", "Queue-state shadow agrees with the real queue", check_queue_shadow),
    ("queue_driver", "Queue-state driver applies host deletions", check_queue_driver),
    ("crash_probe", "No crashes, probe armed", check_crash),
    ("memory_samples", "Native memory samples collected", check_memory),
    ("iina_polls", "IINA slow-poll counts", check_iina),
]


def load(path=LEDGER):
    try:
        with open(path, encoding="utf-8") as h:
            d = json.load(h)
        if isinstance(d, dict) and isinstance(d.get("steps"), dict):
            return d
    except (OSError, ValueError):
        pass
    return {"steps": {}}


def save(data, path=LEDGER):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as h:
        json.dump(data, h, indent=2, sort_keys=True)
        h.write("\n")
    os.replace(path + ".tmp", path)


def evaluate(session):
    return {sid: fn(*session) for sid, _t, fn in STEPS}


def record(data, results, label, when=None):
    when = when or time.strftime("%Y-%m-%d")
    for sid, (state, note) in results.items():
        row = data["steps"].setdefault(sid, {"passed": None, "history": []})
        row["history"].append({"label": label, "date": when, "state": state, "note": note})
        if state == "PASSED":
            row["passed"] = {"label": label, "date": when, "note": note}
        elif state == "FAILED":
            row["passed"] = None   # a failure after a pass reopens the step until a later session passes it


def status_rows(data):
    rows, nxt = [], None
    for sid, title, _fn in STEPS:
        row = data["steps"].get(sid, {})
        passed, hist = row.get("passed"), row.get("history", [])
        last = hist[-1] if hist else None
        state = "PASSED" if passed else ("FAILED" if last and last["state"] == "FAILED" else "WAITING")
        if state != "PASSED" and nxt is None:
            nxt = sid
        rows.append({"id": sid, "title": title, "state": state, "note": (passed or last or {}).get("note", "no session recorded yet"), "when": (passed or last or {}).get("label", "")})
    return rows, nxt


def render(rows, nxt):
    out = []
    for i, r in enumerate(rows, 1):
        mark = {"PASSED": "[x]", "FAILED": "[!]", "WAITING": "[ ]"}[r["state"]]
        out.append(f"{mark} {i}. {r['title']}  -- {r['state']}" + (f" ({r['when']})" if r["when"] else ""))
        out.append(f"      {r['note']}")
    done = sum(1 for r in rows if r["state"] == "PASSED")
    if nxt:
        title = next(r["title"] for r in rows if r["id"] == nxt)
        out.append(f"NEXT: {title}")
    out.append(f"RESULT: {done} of {len(rows)} steps proven" + ("; ready to move on to flipping the Rust drives to owner" if done == len(rows) else ""))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("inputs", nargs="+")
    add.add_argument("--label", required=True)
    add.add_argument("--ledger", default=LEDGER)
    add.add_argument("--date", default=None)
    st = sub.add_parser("status")
    st.add_argument("--ledger", default=LEDGER)
    args = ap.parse_args(argv)
    if args.cmd == "status":
        rows, nxt = status_rows(load(args.ledger))
        print(render(rows, nxt))
        return 1 if any(r["state"] == "FAILED" for r in rows) else 0
    session = read_session(args.inputs)
    if not session[0]:
        print("no log lines found in the inputs", file=sys.stderr)
        return 2
    data = load(args.ledger)
    results = evaluate(session)
    record(data, results, args.label, args.date)
    save(data, args.ledger)
    rows, nxt = status_rows(data)
    print(f"recorded {args.label!r}")
    print(render(rows, nxt))
    return 1 if any(r["state"] == "FAILED" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
