#!/bin/bash
# Native-memory sampler for the SingWS creep (malloc blocks grow ~3.7M per song while Python stays flat).
#   bash tools/native_memory_sample.sh [minutes_between_samples=10] [samples=12]
# Run while SingWS is up (a rehearsal with songs playing). Each sample writes vmmap -summary and heap -guessNonObjects (top allocation classes by size) into
# ~/Desktop/SingWS-memory-samples/<time>/. For call stacks launch SingWS once with MallocStackLogging=1 in its environment, then run this: it also writes
# malloc_history -callTree for the biggest-growing class at the end. Nothing here changes SingWS.
set -u
MIN=${1:-10}; N=${2:-12}
PID=$(pgrep -f "SingWS.app/Contents/MacOS/SingWS" | head -1)
[ -z "$PID" ] && { echo "SingWS is not running."; exit 1; }
OUT=~/Desktop/SingWS-memory-samples/$(date +%Y%m%d-%H%M%S); mkdir -p "$OUT"
echo "pid $PID -> $OUT"
for i in $(seq 1 "$N"); do
  T=$(date +%H%M%S)
  vmmap -summary "$PID" > "$OUT/vmmap-$i-$T.txt" 2>&1
  heap "$PID" -guessNonObjects -sortBySize > "$OUT/heap-$i-$T.txt" 2>&1
  echo "sample $i/$N at $T: $(grep -m1 'Physical footprint:' "$OUT/vmmap-$i-$T.txt")"
  [ "$i" -lt "$N" ] && sleep $((MIN*60))
done
if grep -q MallocStackLogging <(ps eww -p "$PID" 2>/dev/null); then
  malloc_history "$PID" -callTree -allBySize > "$OUT/malloc_history-calltree.txt" 2>&1 && echo "call tree written"
else
  echo "(no stack logging: relaunch SingWS with MallocStackLogging=1 to get allocation call stacks)"
fi
echo "done: $OUT"
