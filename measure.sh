#!/bin/bash
# Measure glare at the current seat.
# usage: ./measure.sh <label> [camera_index]
# Output: results/<label>/<label>.json and <label>_annotated.jpg
set -u
label=${1:?usage: ./measure.sh <label> [camera_index]}
cam=${2:-0}
repo=$(cd "$(dirname "$0")" && pwd)
py="$repo/.venv/bin/python"
[ -x "$py" ] || py=python3
out="$repo/results/$label"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"

# ALS sampling (~4.5 s) runs alongside the camera capture
"$py" -I "$repo/glare_meter/als.py" 15 > "$tmp/als.txt" 2>/dev/null &
als_pid=$!

# 90 frames (~3 s) so auto-exposure can settle. passthrough avoids the
# avfoundation timestamp issue that makes ffmpeg duplicate frames forever.
ffmpeg -hide_banner -loglevel error -f avfoundation -framerate 30 -i "$cam" \
  -fps_mode passthrough -frames:v 90 -y "$tmp/f_%03d.png" > "$tmp/ffmpeg.log" 2>&1 &
ff_pid=$!
for _ in $(seq 1 20); do
  kill -0 $ff_pid 2>/dev/null || break
  sleep 1
done
if kill -0 $ff_pid 2>/dev/null; then
  # a stuck avfoundation capture can ignore SIGTERM and keep the camera on
  kill $ff_pid; sleep 1
  kill -0 $ff_pid 2>/dev/null && kill -9 $ff_pid
  echo "camera capture timed out; check camera permission for your terminal" >&2
fi
wait $als_pid

if [ ! -s "$tmp/als.txt" ]; then
  echo "note: no ambient light sensor reading; camera metrics only" >&2
fi
"$py" -I "$repo/glare_meter/analyze.py" "$tmp" "$out" "$label" "$tmp/als.txt"
