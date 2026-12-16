#!/bin/bash
# Kullanım: msdrone.sh <komut> <config.json> [seçenek]
# Metashape'i komut satırından çalıştırır; yalnız [MSD] satırlarını gösterir, tam log dosyaya gider.
CONF="$HOME/.metashape-drone-survey/metashape_path"
APP="${METASHAPE_BIN:-$(head -n 1 "$CONF" 2>/dev/null)}"
APP="${APP:-/Applications/MetashapePro.app/Contents/MacOS/MetashapePro}"
[ -x "$APP" ] || { echo "[MSD] STOP Metashape bulunamadı: $APP (önce setup.sh çalıştırın)"; exit 1; }
DIR="$(cd "$(dirname "$0")" && pwd)"
LOGDIR="$(cd "$(dirname "$2")" && pwd)/logs"; mkdir -p "$LOGDIR"
LOG="$LOGDIR/$(date +%Y%m%d-%H%M%S)-$1.log"
"$APP" -r "$DIR/msdrone.py" "$@" > "$LOG" 2>&1
awk '/^\[MSD\]/{p=1; print; next} p && /^( |Traceback|[A-Za-z]*Error)/{print; next} {p=0}' "$LOG"
echo "log: $LOG"
grep -q "^\[MSD\] OK" "$LOG"
