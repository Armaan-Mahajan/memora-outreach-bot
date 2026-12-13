#!/usr/bin/env bash
# The example's "recording": cut from Armaan's 2026-12-13 reel 1 ("Orbit isn't zero gravity", rendered by the old outreach
# format from a real memora-web recording of the Agent building an "Orbits and Gravity" course). This session has no demo
# password, so the app could not be recorded afresh. Each cut is the app window of that reel, scaled to the capture size
# (2640×1720, 2× the 1320×860 page) so AppWindow can play it like a real capture; events.json marks the cuts by hand.
#   A  3.5–8.0 s   the prompt typed into Memora Agent   (that reel's zoomed shot: crop y 420)
#   B  9.0–19.0 s  the outline building (already sped up in that reel)
#   C 23.0–27.0 s  a flashcard from the course: the question, the flip, "About 90% … roughly 8.7 m/s²"
#   D 27.4–31.0 s  lesson 1.2 "Why Astronauts Float"
# Usage: bash make_footage.sh <that reel's mp4> <out dir>   → <out dir>/clip.mp4 + events.json
set -euo pipefail
SRC="$1"; OUT="$2"; mkdir -p "$OUT"; T=$(mktemp -d)
cut() { ffmpeg -y -loglevel error -ss "$1" -to "$2" -i "$SRC" -an -vf "crop=920:600:80:$3,scale=2640:1720:flags=lanczos,fps=30" -c:v libx264 -crf 16 -pix_fmt yuv420p "$T/$4.mp4"; }
cut 3.5 8.0 420 a; cut 9.0 19.0 650 b; cut 23.0 27.0 650 c; cut 27.4 31.0 650 d
printf "file '%s'\n" "$T/a.mp4" "$T/b.mp4" "$T/c.mp4" "$T/d.mp4" > "$T/list.txt"
# through raw frames: that reel carries an ICC colour profile, which makes ffprobe's csv output "2640," (resolve_plan reads it)
ffmpeg -loglevel error -f concat -safe 0 -i "$T/list.txt" -f rawvideo -pix_fmt yuv420p - \
  | ffmpeg -y -loglevel error -f rawvideo -pix_fmt yuv420p -s 2640x1720 -r 30 -i - -c:v libx264 -crf 16 -pix_fmt yuv420p "$OUT/clip.mp4"
cp "$(dirname "${BASH_SOURCE[0]}")/events.json" "$OUT/events.json"; rm -rf "$T"
echo "$OUT/clip.mp4: $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT/clip.mp4") s"
