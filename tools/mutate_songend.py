#!/usr/bin/env python3
"""Mutation test for rust/crates/singws-songend/src/lib.rs. Mutants are generated mechanically (comparison operators, boolean connectives,
negations, numeric constants, true/false, min/max, +/-) on every code line from ``pub fn event`` onward, outside string literals and comments.
A mutant is KILLED when it changes the Rust answers on the tools/songend_parity.py corpus (the REAL Python code is the oracle, run ONCE).
Survivors must be listed in tools/mutants_songend.py NOTES (equivalent: reason, or GAP: a corpus gap), otherwise the run fails.
  .venv/bin/python tools/mutate_songend.py     (MUTATE_ONLY=3,7 runs some; MUTATE_SEEDS=N random scenarios, default 400; MUTATE_PROFILE=release|dev)
Restores the source afterwards. A mutant that does not compile is reported separately."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
REAL = ROOT / "rust/crates/singws-songend"
# mutants are built in a detached COPY of the crate: the repository source is never touched
WORK = Path(os.environ.get("MUTATE_WORKDIR") or os.path.expanduser("~/.cache/singws-songend-mut-work"))
SRC = WORK / "src/lib.rs"
TARGET = os.environ.get("CARGO_TARGET_DIR") or os.path.expanduser("~/.cache/singws-rust-target-songend-mut")
ENV = dict(os.environ, CARGO_TARGET_DIR=TARGET)
WORKERS = int(os.environ.get("MUTATE_WORKERS", "6"))
ONLY = {int(x) for x in os.environ.get("MUTATE_ONLY", "").split(",") if x}
SEEDS = int(os.environ.get("MUTATE_SEEDS", "400"))
PROFILE = os.environ.get("MUTATE_PROFILE", "dev")

from mutants_songend import NOTES, classify  # noqa: E402


def code_spans(line):
    """(start, end) pieces of the line that are code: not inside "..." and not after //."""
    spans, i, start, in_str = [], 0, 0, False
    while i < len(line):
        c = line[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str, start = False, i + 1
        else:
            if c == '"':
                spans.append((start, i))
                in_str = True
            elif line.startswith("//", i):
                spans.append((start, i))
                return spans
        i += 1
    if not in_str:
        spans.append((start, len(line)))
    return spans


PATTERNS = [
    (re.compile(r"<="), "<"), (re.compile(r">="), ">"),
    (re.compile(r" < "), " <= "), (re.compile(r" > "), " >= "),
    (re.compile(r"&&"), "||"), (re.compile(r"\|\|"), "&&"),
    (re.compile(r"==") , "!="), (re.compile(r"!="), "=="),
    (re.compile(r"(?<![=!<>])!(?=[a-z(])"), ""),
    (re.compile(r"\btrue\b"), "false"), (re.compile(r"\bfalse\b"), "true"),
    (re.compile(r"\.max\("), ".min("), (re.compile(r"\.min\("), ".max("),
    (re.compile(r" \+ "), " - "), (re.compile(r" - "), " + "), (re.compile(r"\+= "), "-= "),
    (re.compile(r"(?<![\w.\"])\d+\.\d+(?![\w\"])"), None), (re.compile(r"(?<![\w.\"])\d+(?![\w.\"])"), None),
]


def generate(text):
    lines = text.split("\n")
    first = next(i for i, l in enumerate(lines) if os.environ.get("MUTATE_FROM", "pub fn event") in l)
    out = []
    last = next((i for i, l in enumerate(lines) if l.startswith("#[cfg(test)]")), len(lines))   # production code only: never mutate the crate's own tests
    for ln in range(first, last):
        line = lines[ln]
        if line.strip().startswith(("//", "///")) or "fn " in line and "{" in line and "(" in line and "if " not in line and "match" not in line:
            continue
        for a, b in code_spans(line):
            seg = line[a:b]
            for pat, repl in PATTERNS:
                for m in pat.finditer(seg):
                    s, e = a + m.start(), a + m.end()
                    tok = line[s:e]
                    if repl is None:
                        if "." in tok:
                            new = repr(float(tok) + 1.0) if float(tok) < 100 else repr(float(tok) - 1.0)
                        else:
                            v = int(tok)
                            new = str(v + 1)
                    else:
                        new = repl
                    mutated = line[:s] + new + line[e:]
                    if mutated != line:
                        out.append((ln + 1, s, e, new, line.strip()[:90]))
    return out


def setup_workdir():
    import shutil
    (WORK / "src").mkdir(parents=True, exist_ok=True)
    toml = (REAL / "Cargo.toml").read_text() + "\n[workspace]\n"
    (WORK / "Cargo.toml").write_text(toml)
    shutil.copy(REAL / "src/main.rs", WORK / "src/main.rs")
    SRC.write_text((REAL / "src/lib.rs").read_text())


def build():
    cmd = ["cargo", "build"] + (["--release"] if PROFILE == "release" else [])
    return subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=WORK)


def main():
    import songend_parity as par
    import songend_scenarios as sc
    corpus = sc.scripted() + [sc.random_scenario(s) for s in range(SEEDS)]
    work = []
    for s in corpus:
        out = par.run_python(s)
        out["_bytes"] = json.dumps(out["replay"]).encode()
        work.append((s["name"], out))
    import songend_rule_probes as probes_mod
    probes = probes_mod.probes()
    print(f"oracle ready: {len(work)} scenarios + {len(probes)} rule probes", flush=True)
    setup_workdir()
    original = SRC.read_text()
    muts = generate(original)
    print(f"mutants: {len(muts)}", flush=True)
    binary = Path(TARGET) / ("release" if PROFILE == "release" else "debug") / "singws-songend"

    def check(item):
        name, out = item
        try:
            proc = subprocess.run([str(binary)], input=out["_bytes"], capture_output=True, timeout=300)
            if proc.returncode != 0:
                return name
            return name if par.compare(name, out, json.loads(proc.stdout)["results"]) else None
        except Exception:
            return name
    probe_input = ("\n".join(json.dumps(q) for q, _ in probes) + "\n").encode()

    def probes_differ():
        """The first probe whose answer differs from Python's formula, or None. The binary being absent or crashing counts as a difference."""
        try:
            proc = subprocess.run([str(binary), "--ask"], input=probe_input, capture_output=True, timeout=120)
            if proc.returncode != 0:
                return "rule_probe:crash"
            answers = [json.loads(l) for l in proc.stdout.decode().splitlines()]
            if len(answers) != len(probes):
                return "rule_probe:count"
            for (q, want), got in zip(probes, answers):
                if got.get("v") != want or (isinstance(want, float) and not isinstance(got.get("v"), float)):
                    return f"rule_probe:{q['op']}"
        except Exception:
            return "rule_probe:error"
        return None
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(WORKERS)
    survivors, noncompiling, killed_n = [], [], 0
    try:
        base = build()
        assert base.returncode == 0, base.stderr[-500:]
        bad = [r for r in pool.map(check, work) if r]
        assert not bad, f"baseline already differs: {bad[:3]}"
        assert probes_differ() is None, f"baseline rule probe differs: {probes_differ()}"
        lines = original.split("\n")
        for i, (ln, s, e, new, snippet) in enumerate(muts):
            if ONLY and i not in ONLY:
                continue
            mutated_lines = list(lines)
            mutated_lines[ln - 1] = lines[ln - 1][:s] + new + lines[ln - 1][e:]
            SRC.write_text("\n".join(mutated_lines))
            b = build()
            if b.returncode != 0:
                noncompiling.append(i)
                print(f"#{i} L{ln}: does not compile", flush=True)
                continue
            killed = probes_differ()
            # killers first: the scenario that killed the previous mutant is tried first; the rest in parallel batches
            for off in (range(0, len(work), WORKERS * 4) if not killed else []):
                batch = work[off:off + WORKERS * 4]
                hit = [r for r in pool.map(check, batch) if r]
                if hit:
                    killed = hit[0]
                    k = next(j for j, w in enumerate(work) if w[0] == killed)
                    work.insert(0, work.pop(k))
                    break
            if killed:
                killed_n += 1
                print(f"#{i} L{ln} {lines[ln-1][s:e]!r}->{new!r}: killed by {killed}", flush=True)
            else:
                key = f"L{ln}:{lines[ln-1][s:e]}->{new}"
                note = NOTES.get(key) or NOTES.get(f"S:{snippet[:70]}|{lines[ln-1][s:e]}->{new}") or classify(snippet, lines[ln-1][s:e], new)
                print(f"#{i} L{ln} {lines[ln-1][s:e]!r}->{new!r}: SURVIVED {note or '(UNDOCUMENTED)'}   [{snippet}]", flush=True)
                survivors.append((i, key, note, snippet))
    finally:
        SRC.write_text(original)
    undocumented = [x for x in survivors if not x[2]]
    gaps = [x for x in survivors if x[2].startswith("GAP")]
    equiv = [x for x in survivors if x[2].startswith("equivalent")]
    print(f"mutants={len(muts)} killed={killed_n} survivors={len(survivors)} documented-equivalent={len(equiv)} "
          f"open-GAPs={len(gaps)} undocumented={len(undocumented)} non-compiling={len(noncompiling)}")
    for i, key, note, snippet in undocumented:
        print(f"  UNDOCUMENTED #{i} {key} [{snippet}]")
    return 1 if undocumented else 0


if __name__ == "__main__":
    sys.exit(main())
