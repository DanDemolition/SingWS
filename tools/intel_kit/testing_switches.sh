#!/bin/bash
# Turns on everything meant for testing, in ~/SingWS/settings.json. SingWS must be closed; a backup is written first.
#   bash tools/testing_switches.sh on    every Rust shadow/driver switch and engine, the missing-file KaraFun fallback, and auto-play next
#   bash tools/testing_switches.sh off   puts auto-play next back to what it was before "on" (the Rust switches are the normal defaults and stay on)
set -euo pipefail
case "${1:-}" in on|off) ;; *) echo "usage: bash testing_switches.sh on|off"; exit 2;; esac
if pgrep -f "/SingWS.app/Contents/MacOS/SingWS" >/dev/null 2>&1; then
  echo "SingWS is open. Quit it first (it would overwrite the settings), then run this again."; exit 1
fi
F="$HOME/SingWS/settings.json"
[ -f "$F" ] || { echo "no settings file at $F"; exit 1; }
cp "$F" "$F.before-testing-$(date +%Y%m%d-%H%M%S)"
python3 -I - "$F" "$1" "$(cd "$(dirname "$0")" && pwd)/intel_selfcheck.py" <<'PY'
import ast, json, os, sys
path, mode, check = sys.argv[1:4]
with open(path, encoding="utf-8") as fh:
    settings = json.load(fh)
memo = path + ".auto-play-before-testing"
if mode == "on":
    with open(check, encoding="utf-8") as fh:  # the same list the Intel check reports on
        tree = ast.parse(fh.read())
    names = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "EXPECTED_ON")
    want = {name: True for name in names}
    want.update({"songend_rust_owns_rules": True, "songend_rust_owns_timing": True, "start_rust_owns_rules": True, "queue_state_driver": "apply",
                 "shell_commands": "apply", "karafun_web_engine": "rust", "scan_engine": "rust", "analysis_engine": "rust", "karaoke_audio_engine": "rust",
                 "karafun_fallback_for_missing": True, "karaoke_auto_advance": True})
    changed = sorted(k for k, v in want.items() if k in settings and settings[k] != v or k == "karaoke_auto_advance" and not settings.get(k))
    if not os.path.exists(memo):
        with open(memo, "w", encoding="utf-8") as fh:
            json.dump(bool(settings.get("karaoke_auto_advance", False)), fh)
    settings.update(want)
    for flag in ("scan_engine_rust_default_migrated", "karafun_web_engine_rust_default_migrated"):
        settings[flag] = True
    print("Turned on. Changed: " + (", ".join(changed) if changed else "nothing, it was all on already"))
else:
    if not os.path.exists(memo):
        print("'on' was not run on this Mac, so nothing was changed."); sys.exit(0)
    with open(memo, encoding="utf-8") as fh:
        settings["karaoke_auto_advance"] = bool(json.load(fh))
    os.remove(memo)
    print("Auto-play next is back to " + ("ON." if settings["karaoke_auto_advance"] else "OFF."))
with open(path + ".tmp", "w", encoding="utf-8") as fh:
    json.dump(settings, fh, indent=2)
os.replace(path + ".tmp", path)
PY
