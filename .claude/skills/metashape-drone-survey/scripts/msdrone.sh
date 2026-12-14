#!/bin/bash
# Kullanım: msdrone.sh <komut> <config.json> [seçenek]
# Metashape'i komut satırından çalıştırır; yalnız [MSD] satırlarını gösterir, tam log dosyaya gider.
APP="${METASHAPE_BIN:-/Applications/MetashapePro.app/Contents/MacOS/MetashapePro}"
DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="$(cd "$(dirname "$2")" && pwd)/logs"; mkdir -p "$LOGDIR"
LOG="$LOGDIR/$(date +%Y%m%d-%H%M%S)-$1.log"
"$APP" -r "$DIR/msdrone.py" "$@" > "$LOG" 2>&1
awk '/^\[MSD\]/{p=1; print; next} p && /^( |Traceback|[A-Za-z]*Error)/{print; next} {p=0}' "$LOG"
echo "log: $LOG"
grep -q "^\[MSD\] OK" "$LOG"
