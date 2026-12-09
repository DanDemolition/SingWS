#!/bin/bash
# Native-memory sampler for the SingWS creep (malloc blocks grow ~3.7M per song while Python stays flat). Nothing here changes SingWS.
#   bash tools/native_memory_sample.sh --auto            # background mode: waits for SingWS, samples every 10 min while it runs, stops when it quits (run_intel_checks.sh starts this for you)
#   bash tools/native_memory_sample.sh [minutes=10] [samples=12]   # manual: that many samples now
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
if [ "${1:-}" = "--auto" ]; then
  mkdir -p "$SAMPLES_DIR"; LOCK="$SAMPLES_DIR/.sampler.pid"
  if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then echo "sampler already running (pid $(cat "$LOCK"))"; exit 0; fi
  echo $$ > "$LOCK"; trap 'rm -f "$LOCK"' EXIT
  END=$(( $(date +%s) + 16*3600 ))             # gives up after 16 hours
  while [ "$(date +%s)" -lt "$END" ]; do
    PID=$(pid_of); [ -z "$PID" ] && { sleep 10; continue; }
    OUT="$SAMPLES_DIR/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$OUT"; echo "pid=$PID" > "$OUT/info.txt"; I=0
    while kill -0 "$PID" 2>/dev/null; do
      I=$((I+1)); sample_once "$PID" "$OUT" "$I" >/dev/null
      for _ in $(seq 1 60); do kill -0 "$PID" 2>/dev/null || break; sleep 10; done    # 10 minutes, but notices a quit within 10 s
    done
  done
  exit 0
fi
MIN=${1:-10}; N=${2:-12}
PID=$(pid_of); [ -z "$PID" ] && { echo "SingWS is not running."; exit 1; }
OUT="$SAMPLES_DIR/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$OUT"; echo "pid $PID -> $OUT"
for i in $(seq 1 "$N"); do
  sample_once "$PID" "$OUT" "$i"
  [ "$i" -lt "$N" ] && sleep $((MIN*60))
done
finish "$PID" "$OUT"; echo "done: $OUT"
