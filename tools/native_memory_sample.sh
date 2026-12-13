#!/bin/bash
# WARNING: NEVER run this during a show. vmmap and heap SUSPEND SingWS while they read it: the 2026-12-10 show froze 2-17 s at every 10-minute sample.
# Rehearsal only, started by hand. Native-memory sampler for the SingWS creep (malloc blocks grow ~3.7M per song while Python stays flat). Nothing here changes SingWS.
#   bash tools/native_memory_sample.sh --freezes-singws [minutes=10] [samples=12]
# Each sample writes vmmap -summary and heap -guessNonObjects -sortBySize into ~/SingWS/memory-samples/<time>/ plus footprint.csv (one line per sample).
# For call stacks launch SingWS once with MallocStackLogging=1 in its environment: the end of the run also writes malloc_history -callTree.
set -u
SAMPLES_DIR="${SINGWS_HOME:-$HOME/SingWS}/memory-samples"
pid_of() { pgrep -f "SingWS.app/Contents/MacOS/SingWS" | head -1; }
sample_once() {  # $1 pid  $2 dir  $3 index
  local T; T=$(date +%H%M%S)
  vmmap -summary "$1" > "$2/vmmap-$3-$T.txt" 2>&1
  heap "$1" -guessNonObjects -sortBySize > "$2/heap-$3-$T.txt" 2>&1
  local FP; FP=$(grep -m1 'Physical footprint:' "$2/vmmap-$3-$T.txt" | sed 's/.*: *//')
  echo "$(date +%Y-%m-%dT%H:%M:%S),$3,${FP:-?}" >> "$2/footprint.csv"
  echo "sample $3 at $T: ${FP:-?}"
}
finish() {  # $1 pid  $2 dir
  if grep -q MallocStackLogging <(ps eww -p "$1" 2>/dev/null); then malloc_history "$1" -callTree -allBySize > "$2/malloc_history-calltree.txt" 2>&1; fi
}
if [ "${1:-}" != "--freezes-singws" ]; then
  echo "This FREEZES SingWS for up to 17 seconds per sample. Rehearsals only:  bash tools/native_memory_sample.sh --freezes-singws [minutes] [samples]"; exit 1
fi
shift
MIN=${1:-10}; N=${2:-12}
PID=$(pid_of); [ -z "$PID" ] && { echo "SingWS is not running."; exit 1; }
OUT="$SAMPLES_DIR/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$OUT"; echo "pid $PID -> $OUT"
for i in $(seq 1 "$N"); do
  sample_once "$PID" "$OUT" "$i"
  [ "$i" -lt "$N" ] && sleep $((MIN*60))
done
finish "$PID" "$OUT"; echo "done: $OUT"
