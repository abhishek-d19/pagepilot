#!/usr/bin/env bash
set -euo pipefail

# Resolve project root from this script's own location
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
JSX_PATH="$PROJECT_ROOT/indesign/pagepilot_import.jsx"
XML_PATH="$PROJECT_ROOT/data/xml/chapter.xml"
PDF_PATH="$PROJECT_ROOT/output/indesign_output.pdf"
LOG_PATH="$PROJECT_ROOT/reports/indesign_log.txt"

# 1. Ensure data/xml/chapter.xml exists
if [ ! -f "$XML_PATH" ]; then
  echo "[run_indesign] $XML_PATH missing — generating via cached pipeline..."
  "$PROJECT_ROOT/venv/bin/python" "$PROJECT_ROOT/run.py" --use-cache
fi

# 2. Find exact installed Adobe InDesign .app name
APP_PATH=""
for candidate in /Applications/Adobe\ InDesign*/*.app /Applications/Adobe\ InDesign*.app; do
  if [ -d "$candidate" ]; then
    APP_PATH="$candidate"
    break
  fi
done

if [ -z "$APP_PATH" ]; then
  echo "[run_indesign] ERROR: No Adobe InDesign .app found in /Applications"
  exit 1
fi

APP_NAME="$(basename "$APP_PATH" .app)"
echo "[run_indesign] Using application: $APP_NAME"

# 3. Pass project root cleanly via /tmp/pagepilot_root.txt and clear previous PDF
printf '%s\n' "$PROJECT_ROOT" > /tmp/pagepilot_root.txt
rm -f "$PDF_PATH"

# 4. Run ExtendScript in InDesign via AppleScript
echo "[run_indesign] Running $JSX_PATH..."
osascript <<EOF
tell application "$APP_NAME"
  do script (POSIX file "$JSX_PATH") language javascript
end tell
EOF

# 5. Wait up to 60s for output/indesign_output.pdf
echo "[run_indesign] Waiting for $PDF_PATH..."
WAITED=0
while [ ! -f "$PDF_PATH" ] && [ "$WAITED" -lt 60 ]; do
  sleep 1
  WAITED=$((WAITED + 1))
done

if [ -f "$PDF_PATH" ]; then
  echo "[run_indesign] SUCCESS: PDF created at $PDF_PATH (${WAITED}s)"
  open "$PDF_PATH"
else
  echo "[run_indesign] FAILURE: $PDF_PATH did not appear within 60s."
  if [ -f "$LOG_PATH" ]; then
    echo "--- reports/indesign_log.txt ---"
    cat "$LOG_PATH"
  fi
  exit 1
fi
