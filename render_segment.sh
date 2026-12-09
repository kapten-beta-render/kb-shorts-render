#!/bin/sh
# Contract for the sharded film render.
#   render_segment.sh START COUNT WIDTH HEIGHT FPS OUT.mp4
# Must render exactly COUNT frames starting at frame START, at WIDTH x HEIGHT, FPS,
# with no audio track, and be frame-deterministic: frame N must not depend on any
# frame rendered before it in this process.
# This reference implementation drives render.py; the film renderer can replace the
# body as long as the six arguments keep their meaning.
set -e
START=$1; COUNT=$2; W=$3; H=$4; FPS=$5; OUT=$6
exec python render.py --start "$START" --frames "$COUNT" --size "${W}x${H}" \
  --fps "$FPS" --loop "${LOOP:-1}" --no-audio --out "$OUT"
