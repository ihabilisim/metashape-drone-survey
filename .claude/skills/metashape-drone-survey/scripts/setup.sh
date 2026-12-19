#!/bin/bash
# Metashape'in yerini bulur ve kaydeder (macOS / Linux).
#   setup.sh                  bulunan yolları listeler, tek ise kaydeder
#   setup.sh --set "<yol>"    kullanıcının verdiği yolu kaydeder (.app ya da çalıştırılabilir dosya)
#   setup.sh --claude         skill'i ayrıca ~/.claude/skills altına kurar
CONF="$HOME/.metashape-drone-survey/metashape_path"
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
set -e
SET=""; CLAUDE=0; RTKLIB=1
while [ $# -gt 0 ]; do
  case "$1" in
    --set) [ -n "${2:-}" ] || { echo "[KUR] STOP --set için yol gerekli"; exit 2; }; SET="$2"; shift 2 ;;
    --skip-rtklib) RTKLIB=0; shift ;;
    --claude) CLAUDE=1; shift ;;
    *) echo "[KUR] ERROR bilinmeyen seçenek: $1"; exit 1 ;;
  esac
done

exe_of() {  # .app verilirse içindeki çalıştırılabilir dosya
  case "${1%/}" in
    *.app) echo "${1%/}/Contents/MacOS/$(basename "${1%/}" .app)" ;;
    *) echo "$1" ;;
  esac
}

find_all() {
  if [ "$(uname)" = "Darwin" ]; then
    for a in /Applications/MetashapePro.app /Applications/*/MetashapePro.app "$HOME"/Applications/MetashapePro.app; do
      [ -d "$a" ] && exe_of "$a"
    done
  else
    for f in /opt/metashape-pro/metashape.sh /opt/*/metashape-pro/metashape.sh "$HOME"/metashape-pro/metashape.sh; do
      [ -x "$f" ] && echo "$f"
    done
  fi
}

if [ "$RTKLIB" = 1 ]; then
  bash "$SKILL/scripts/install-rtklib.sh"
fi

if [ "$CLAUDE" = 1 ]; then
  DEST="$HOME/.claude/skills/metashape-drone-survey"
  if [ "$SKILL" != "$DEST" ]; then
    mkdir -p "$HOME/.claude/skills"
    if [ -e "$DEST" ]; then
      OLD="$HOME/.metashape-drone-survey/eski-skill-$(date +%Y%m%d-%H%M%S)"
      mkdir -p "$HOME/.metashape-drone-survey"; mv "$DEST" "$OLD"; echo "[KUR] eski sürüm taşındı: $OLD"
    fi
    cp -R "$SKILL" "$DEST"; echo "[KUR] skill kuruldu: $DEST"
  fi
fi

if [ -n "$SET" ]; then
  FOUND="$(exe_of "$SET")"
else
  FOUND="$(find_all || true)"
fi
N=$(printf '%s' "$FOUND" | grep -c . || true)
if [ "$N" = 0 ]; then
  echo "[KUR] STOP Metashape bulunamadı. Kullanıcıdan yolunu alıp: setup.sh --set \"<yol>\""; exit 2
fi
if [ "$N" -gt 1 ]; then
  echo "[KUR] STOP birden çok kurulum var; kullanıcıya seçtirin:"; echo "$FOUND"; exit 2
fi
if [ ! -x "$FOUND" ]; then
  echo "[KUR] STOP çalıştırılabilir dosya değil: $FOUND"; exit 2
fi
mkdir -p "$(dirname "$CONF")"; printf '%s\n' "$FOUND" > "$CONF"
SHOWN="${FOUND%/Contents/MacOS/*}"
echo "[KUR] OK işletim sistemi: $(uname) | Metashape: $SHOWN"
if [ "$(uname)" = "Darwin" ]; then
  V=$(/usr/libexec/PlistBuddy -c "Print :CFBundleVersion" "$SHOWN/Contents/Info.plist" 2>/dev/null || true)
  echo "[KUR] sürüm: ${V:-okunamadı} (scriptler 2.1.3 ile denendi; Professional lisansı gerekir)"
fi
