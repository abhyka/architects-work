#!/bin/bash
# svg2png.sh in.svg out.png : headless Chrome at 2x, stopped (only this process) once the file is written
in="$1"; out="$2"; w=$(head -c 200 "$in" | grep -o "width='[0-9]*'" | head -1 | tr -dc 0-9); h=$(head -c 200 "$in" | grep -o " height='[0-9]*'" | head -1 | tr -dc 0-9)
p=$(mktemp -d); html=$p/a.html; tmp=$p/a.png
{ echo "<style>body{margin:0}svg{display:block}</style>"; cat "$in"; } > $html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-first-run --user-data-dir=$p/prof --hide-scrollbars --force-device-scale-factor=2 --window-size=$w,$h --screenshot=$tmp "file://$html" >/dev/null 2>&1 &
pid=$!; for i in $(seq 40); do sleep .5; [ -s $tmp ] && sleep .5 && break; done; kill $pid 2>/dev/null
[ -s $tmp ] && cp $tmp "$out" && echo "$out $w x $h" || echo "FAILED $in"
