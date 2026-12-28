#!/bin/sh
# Register Drishti as a Linux file-manager handler ("Open With Drishti").
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
BIN=${DRISHTI_BIN:-$ROOT/drishti}
PREFIX=${PREFIX:-$HOME/.local}
APPDIR="$PREFIX/share/applications"
MIME_DIR="$PREFIX/share/mime/packages"

if [ ! -x "$BIN" ]; then
    echo "build the viewer first: blood build -o ./drishti" >&2
    exit 1
fi

mkdir -p "$PREFIX/bin" "$APPDIR" "$MIME_DIR"
install -m 755 "$BIN" "$PREFIX/bin/drishti"

DESKTOP="$APPDIR/drishti.desktop"
sed "s|^Exec=drishti --gui %f|Exec=$PREFIX/bin/drishti --gui %f|" "$ROOT/packaging/drishti.desktop" > "$DESKTOP"
chmod 644 "$DESKTOP"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPDIR" >/dev/null 2>&1 || true
fi
if command -v xdg-mime >/dev/null 2>&1; then
    xdg-mime default drishti.desktop application/pdf >/dev/null 2>&1 || true
    xdg-mime default drishti.desktop application/vnd.openxmlformats-officedocument.spreadsheetml.sheet >/dev/null 2>&1 || true
    xdg-mime default drishti.desktop image/png >/dev/null 2>&1 || true
fi

echo "Installed $PREFIX/bin/drishti"
echo "Desktop entry: $DESKTOP"
echo "Open a file with: $PREFIX/bin/drishti --gui path/to/file"
