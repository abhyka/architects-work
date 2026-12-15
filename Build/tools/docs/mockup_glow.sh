#!/bin/bash
# soft bloom like the TD look: blur the highlights and screen them back over the image
# mockup_glow.sh <render folder>          only writes post_*.jpg next to the renders (to look at first)
# mockup_glow.sh <render folder> --copy   also replaces the images in docs/client/img
set -e
IN="${1:?render folder}"
OUT="$(cd "$(dirname "$0")/../.." && pwd)/docs/client/img/renders"
for f in "$IN"/*.jpg; do
  n=$(basename "$f" .jpg); case $n in post_*) continue;; esac
  ffmpeg -loglevel error -y -i "$f" -filter_complex "[0]format=gbrp,split[a][b];[b]curves=all='0/0 0.55/0 1/1',gblur=sigma=18[g];[a][g]blend=all_mode=screen:all_opacity=0.55,scale=1600:-2" -q:v 3 "$IN/post_$n.jpg"
done
[ "$2" = --copy ] || { echo "post_*.jpg written, nothing copied"; exit 0; }
for n in visual_idle visual_touch_one visual_touch_two visual_tracking; do
  [ -f "$IN/post_$n.jpg" ] && cp "$IN/post_$n.jpg" "$OUT/../mockups/$n.jpg"
done
for n in hall4_zone_edge hall4_zone_side hall4_stones hall4_hanging hall4_behind hall4_overview corridor_from_hall4 corridor_to_hall4 corridor_to_hall5 hall5_entrance hall5_screen hall5_overview hero zone_visitors; do
  dst=$n; [ $n = hero ] && dst=hero_visitors; [ $n = zone_visitors ] && dst=zone_walkers   # new names when an image changes, so viewers reload it
  [ -f "$IN/post_$n.jpg" ] && cp "$IN/post_$n.jpg" "$OUT/$dst.jpg"
done
[ -f "$IN/post_pulse_1.jpg" ] && ffmpeg -loglevel error -y -i "$IN/post_pulse_1.jpg" -i "$IN/post_pulse_2.jpg" -i "$IN/post_pulse_3.jpg" -filter_complex "[0]crop=1600:500:0:180[a];[1]crop=1600:500:0:180[b];[2]crop=1600:500:0:180[c];[a][b][c]vstack=3" -q:v 3 "$OUT/corridor_pulse_sequence.jpg"
echo done
