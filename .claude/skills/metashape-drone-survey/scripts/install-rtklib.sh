#!/bin/bash
# RTKLIB 2.4.2 p13 CLI, per user. Do not replace an existing installation.
set -eu
fail() { echo "[KUR] STOP RTKLIB $*" >&2; exit 1; }
verify_cli() {
  local usage
  usage=$("$1" '-?' 2>&1) || return 1
  [[ "$usage" == *"usage: rnx2rtkp"* ]]
}
dest="$HOME/.local/bin/rnx2rtkp"
existing="${MSD_RNX2RTKP:-}"
if [ -z "$existing" ]; then
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    existing="$dest"
  else
    existing="$(type -P rnx2rtkp || true)"
  fi
fi
if [ -n "$existing" ]; then
  [ -f "$existing" ] && [ -x "$existing" ] && verify_cli "$existing" || fail "çalıştırıcı doğrulanamadı: $existing"
  echo "[KUR] RTKLIB hazır: $existing"
  exit 0
fi
case "$(uname -s)" in
  Darwin) platform="-D_DARWIN_C_SOURCE" ;;
  Linux) platform="-D_DEFAULT_SOURCE" ;;
  *) fail "desteklenmeyen sistem" ;;
esac
for tool in cc make curl tar; do
  command -v "$tool" >/dev/null || fail "eksik araç: $tool"
done
revision=71db0ffa0d9735697c6adfd06fdf766d0e5ce807
expected=b4fb67cda6f622c932c2c7a70e93522dabc67a7b0fef9ea7481dd1046debd494
umask 077
work="$(mktemp -d "${TMPDIR:-/tmp}/msdrone-rtklib.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
archive="$work/rtklib.tar.gz"
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 2 --max-time 300 \
  "https://codeload.github.com/tomojitakasu/RTKLIB/tar.gz/$revision" -o "$archive" || fail "kaynak indirilemedi"
if command -v sha256sum >/dev/null; then
  hash=$(sha256sum < "$archive")
else
  hash=$(shasum -a 256 < "$archive")
fi
[ "${hash%% *}" = "$expected" ] || fail "SHA-256 uyuşmadı, derleme durduruldu"
tar -xzf "$archive" -C "$work"
src="$work/RTKLIB-$revision"
build="$src/app/rnx2rtkp/gcc"
if ! make -C "$build" rnx2rtkp CC=cc LDLIBS="-lm -lpthread" \
    CFLAGS="-O2 $platform -I../../../src -DENAGLO -DENAQZS -DENAGAL -DNFREQ=3" >"$work/build.log" 2>&1; then
  tail -20 "$work/build.log" >&2
  fail "derlenemedi. macOS için Xcode Command Line Tools, Linux için C derleyicisi ve make gereklidir."
fi
verify_cli "$build/rnx2rtkp" || fail "derlenen araç doğrulanamadı"
mkdir -p "$HOME/.local/bin" "$HOME/.metashape-drone-survey"
cp "$src/readme.txt" "$HOME/.metashape-drone-survey/RTKLIB-readme.txt"
cp -n "$build/rnx2rtkp" "$dest"
verify_cli "$dest" || fail "kurulum doğrulanamadı"
echo "[KUR] RTKLIB 2.4.2 p13 kuruldu: $dest"
