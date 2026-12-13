#!/bin/bash
# Build a self-contained folder (+ zip) to render the Blender walkthrough on another machine
# (13 Dec 2026: the RTX 5060 workstation). Run after walkthrough_blender.py.
#   Build/tools/blender/make_render_package.sh [out_dir]
set -e
THESIS="$(cd "$(dirname "$0")/../../.." && pwd)"
SRC="$THESIS/Blender"
OUT="${1:-$THESIS/Blender/render_package/venue_walkthrough_render}"
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender

rm -rf "$OUT"; mkdir -p "$OUT/frames"
cp -R "$SRC/projection" "$SRC/textures" "$OUT/"
"$BLENDER" --background "$SRC/venue_walkthrough.blend" --python-expr "
import bpy
s = bpy.context.scene
s.render.filepath = '//frames/'
s.render.use_overwrite = False; s.render.use_placeholder = True
bpy.ops.wm.save_as_mainfile(filepath='$OUT/venue_walkthrough.blend', relative_remap=False)   # keep //textures/, //projection/ = the copies next to it
" >/dev/null 2>&1
test -f "$OUT/venue_walkthrough.blend"

cat > "$OUT/render_windows.bat" <<'EOF'
@echo off
rem Renders the 123 s walkthrough (7380 frames, 1920x1080, 60 fps) into frames\
rem Needs Blender 5.2 or newer. Safe to stop and run again: finished frames are skipped.
rem SAMPLES: 64 = the look in the .blend, 16 = about 3x faster, looked the same in tests.
set SAMPLES=64
set BLENDER="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
cd /d "%~dp0"
%BLENDER% -b venue_walkthrough.blend --python-expr "import bpy; bpy.context.scene.eevee.taa_render_samples=%SAMPLES%" -a
if exist "%ProgramFiles%\ffmpeg\bin\ffmpeg.exe" set FFMPEG="%ProgramFiles%\ffmpeg\bin\ffmpeg.exe"
where ffmpeg >nul 2>nul && set FFMPEG=ffmpeg
if defined FFMPEG %FFMPEG% -y -framerate 60 -i frames\%%04d.png -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart walkthrough_blender_123s.mp4
pause
EOF

cat > "$OUT/render_linux.sh" <<'EOF'
#!/bin/bash
# Same as render_windows.bat. SAMPLES=16 ./render_linux.sh for the faster setting.
cd "$(dirname "$0")"
blender -b venue_walkthrough.blend --python-expr "import bpy; bpy.context.scene.eevee.taa_render_samples=${SAMPLES:-64}" -a
command -v ffmpeg >/dev/null && ffmpeg -y -framerate 60 -i frames/%04d.png -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -movflags +faststart walkthrough_blender_123s.mp4
EOF
chmod +x "$OUT/render_linux.sh"

cat > "$OUT/README.txt" <<'EOF'
Organic Connections - venue walkthrough, Blender render package

1. Copy this whole folder to the render machine (keep projection\ and textures\ next to the .blend).
2. Install Blender 5.2 or newer. If it is not in C:\Program Files\Blender Foundation\Blender 5.2\,
   edit the BLENDER line in render_windows.bat.
3. Double-click render_windows.bat. Frames go to frames\0001.png ... frames\7380.png.
   Stopping and restarting is fine: finished frames are skipped.
4. With ffmpeg installed, the script also writes walkthrough_blender_123s.mp4 at the end.
   Without it, bring the frames\ folder back and make the video there.

Speed: on the MacBook a frame took ~9 s at 64 samples, ~3 s at 16 (SAMPLES line in the .bat).
EOF

perl -pi -e 's/\r?\n/\r\n/' "$OUT/render_windows.bat" "$OUT/README.txt"   # Windows line endings
(cd "$(dirname "$OUT")" && rm -f venue_walkthrough_render.zip && zip -qr venue_walkthrough_render.zip "$(basename "$OUT")")
echo "PACKAGE $OUT"; du -sh "$OUT" "$(dirname "$OUT")/venue_walkthrough_render.zip"
