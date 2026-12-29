#!/bin/bash
# Lets SingWS compare the Rust library scan with its own on a large library (normally skipped over 20,000 tracks).
#   bash tools/compare_scan.sh on      before the rescan (SingWS closed)
#   bash tools/compare_scan.sh off     afterwards (SingWS closed)
# "on" makes SingWS use its own scan and compare the Rust one; "off" goes back to using the Rust scan.
# Only scan_engine and scan_shadow_max_tracks in ~/SingWS/settings.json is changed; a backup is written next to it first.
set -euo pipefail
case "${1:-}" in on|off) ;; *) echo "usage: bash compare_scan.sh on|off"; exit 2;; esac
if pgrep -f "/SingWS.app/Contents/MacOS/SingWS" >/dev/null 2>&1; then
  echo "SingWS is open. Quit it first (it would overwrite the setting), then run this again."; exit 1
fi
F="$HOME/SingWS/settings.json"
[ -f "$F" ] || { echo "no settings file at $F"; exit 1; }
cp "$F" "$F.before-scan-compare-$(date +%Y%m%d-%H%M%S)"
python3 - "$F" "$1" <<'PY'
import json, os, sys
path, mode = sys.argv[1], sys.argv[2]
with open(path, encoding="utf-8") as fh:
    settings = json.load(fh)
if mode == "on":
    settings["scan_engine"] = "shadow"
    settings["scan_engine_rust_default_migrated"] = True      # or the next launch would move "shadow" back to "rust"
    settings["scan_shadow_max_tracks"] = 0
else:
    settings["scan_engine"] = "rust"
    settings.pop("scan_shadow_max_tracks", None)
with open(path + ".tmp", "w", encoding="utf-8") as fh:
    json.dump(settings, fh, indent=2)
os.replace(path + ".tmp", path)
print("Full-library scan comparison is now " + ("ON. Open SingWS and rescan the library." if mode == "on" else "OFF."))
PY
