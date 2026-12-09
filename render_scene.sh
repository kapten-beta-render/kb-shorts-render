#!/usr/bin/env bash
# Render one contiguous frame range of one scene as a silent mp4.
#   render_scene.sh SCENE START COUNT WIDTH HEIGHT FPS OUT.mp4
# SCENE is film.html, intro.html or outro.html. Same encoder settings as the film
# agent's render_segment.sh (libx264 crf 16, preset medium, yuv420p, no audio) and the
# same capture harness (tools/capture.mjs), just with the scene as a parameter.
set -euo pipefail
if [ "$#" -ne 7 ]; then echo "usage: $0 SCENE START COUNT W H FPS OUT" >&2; exit 2; fi
SCENE=$1; START=$2; COUNT=$3; WIDTH=$4; HEIGHT=$5; FPS=$6; OUT=$7
if [ "$WIDTH" -ge "$HEIGHT" ]; then MODE=land; else MODE=port; fi
ROOT=$(cd "$(dirname "$0")" && pwd)
CAP=${CAP:-"$ROOT/tools/capture.mjs"}
PORT=${PORT:-9500}
END=$((START + COUNT - 1))
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
node "$CAP" "file://$ROOT/$SCENE?mode=$MODE" "$TMP" "$FPS" "$START" "$END" "$PORT" "$WIDTH" "$HEIGHT"
GOT=$(find "$TMP" -name 'f*.jpg' | wc -l)
if [ "$GOT" -ne "$COUNT" ]; then echo "expected $COUNT frames, got $GOT" >&2; exit 1; fi
ffmpeg -hide_banner -loglevel error -y -framerate "$FPS" -start_number "$START" -i "$TMP/f%05d.jpg" \
  -frames:v "$COUNT" -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -an "$OUT"
echo "wrote $OUT scene=$SCENE frames $START..$END ($COUNT) ${WIDTH}x${HEIGHT}@${FPS} mode=$MODE"
