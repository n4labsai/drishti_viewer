#!/bin/sh
# Build a clickable Drishti.app bundle for Finder "Open With".
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
BIN=${DRISHTI_BIN:-$ROOT/drishti}
APP=${1:-$ROOT/Drishti.app}

if [ ! -x "$BIN" ]; then
    echo "build the viewer first: blood build -o ./drishti" >&2
    exit 1
fi

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
cp "$ROOT/packaging/macos/Info.plist" "$APP/Contents/Info.plist"
cp "$BIN" "$APP/Contents/MacOS/drishti"
chmod +x "$APP/Contents/MacOS/drishti"
echo "Built $APP"
echo "Open a file with: open -a \"$APP\" fixtures/sample.pdf"
