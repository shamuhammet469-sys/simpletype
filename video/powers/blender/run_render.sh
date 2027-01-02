#!/bin/bash
# Renders all frames with N parallel Blender processes; restarts any process that dies (frames already on disk are skipped).
# usage: run_render.sh <out_dir> [N]
OUT=$1; N=${2:-2}; PY=${PY:-python}
cd "$(dirname "$0")"
TOTAL=$(python3 -c "import json;d=json.load(open('../audio/words.json'));print(int(d['duration']*12)+1)")
worker() { k=$1
  for attempt in $(seq 1 40); do
    $PY episode.py "$OUT" $k $N >> "$OUT/log_$k.txt" 2>&1
    grep -q "DONE shard $k" "$OUT/log_$k.txt" && return
    echo "restart shard $k (attempt $attempt)" >> "$OUT/log_$k.txt"
  done; }
mkdir -p "$OUT"
for k in $(seq 0 $((N-1))); do worker $k & done
wait
echo "frames: $(ls "$OUT"/f*.png | wc -l) / $TOTAL"
