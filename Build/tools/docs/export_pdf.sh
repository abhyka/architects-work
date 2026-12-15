#!/bin/bash
# Markdown -> PDF for the client documents: pandoc to a styled HTML page, Chrome prints it (A4).
#   tools/docs/export_pdf.sh docs/client/installation-document.md   -> docs/client/installation-document.pdf
#   --flow as second argument: sections follow each other instead of each starting a new page
set -e
MD="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
DIR="$(dirname "$MD")"; NAME="$(basename "$MD" .md)"
CSS="$(cd "$(dirname "$0")" && pwd)/pdf.css"
HTML="$DIR/.$NAME.print.html"
EXTRA=(--css "file://$CSS"); [ "$2" = --flow ] && EXTRA=(--css "file://$(dirname "$CSS")/pdf_flow.css")
TITLE="$(grep -m1 '^# ' "$MD" | sed 's/^# //')"
pandoc "$MD" -f markdown+lists_without_preceding_blankline -t html5 --standalone --metadata title="$TITLE" --variable title= \
  --css "file://$CSS" "${EXTRA[@]}" --resource-path "$DIR" -o "$HTML"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer \
  --allow-file-access-from-files --virtual-time-budget=20000 --print-to-pdf="$DIR/$NAME.pdf" "file://$HTML" 2>/dev/null
rm -f "$HTML"
echo "$DIR/$NAME.pdf"
