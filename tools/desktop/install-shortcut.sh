#!/bin/bash
# Installs a Desktop launcher for the Threat-Level-Midnight Range tracker on macOS,
# with a bright-cyan King chess-piece icon. Builds the .app locally (no download,
# so Gatekeeper does not block it). Re-run any time to refresh it.
set -euo pipefail

URL="https://claude.ai/artifact/JtFa4dVSoG5zcBXzpGQuw5"
APP_NAME="Threat-Level-Midnight Range"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_ICON="$SCRIPT_DIR/icon.png"
APP="$HOME/Desktop/$APP_NAME.app"

if [[ ! -f "$SRC_ICON" ]]; then
  echo "Cannot find icon.png next to this script ($SRC_ICON)." >&2
  echo "Run this from the repo's tools/desktop folder after a git pull." >&2
  exit 1
fi

echo "Building the King icon..."
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
ICONSET="$TMP/King.iconset"
mkdir -p "$ICONSET"
for s in 16 32 128 256 512; do
  sips -z "$s" "$s"       "$SRC_ICON" --out "$ICONSET/icon_${s}x${s}.png"    >/dev/null
  d=$(( s * 2 ))
  sips -z "$d" "$d"       "$SRC_ICON" --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$TMP/King.icns"

echo "Assembling $APP ..."
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$TMP/King.icns" "$APP/Contents/Resources/King.icns"

cat > "$APP/Contents/MacOS/launcher" <<LAUNCH
#!/bin/bash
open "$URL"
LAUNCH
chmod +x "$APP/Contents/MacOS/launcher"

cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Threat-Level-Midnight Range</string>
  <key>CFBundleDisplayName</key><string>Threat-Level-Midnight Range</string>
  <key>CFBundleIdentifier</key><string>com.doncaswell.threatlevelmidnight</string>
  <key>CFBundleVersion</key><string>1.0</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>launcher</string>
  <key>CFBundleIconFile</key><string>King</string>
  <key>LSMinimumSystemVersion</key><string>10.13</string>
</dict>
</plist>
PLIST

# Nudge Finder/LaunchServices to pick up the new bundle and its icon.
touch "$APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister \
  -f "$APP" >/dev/null 2>&1 || true

echo
echo "Done. Launcher is on your Desktop:"
echo "  $APP"
echo "Double-click it to open the range. If the icon still looks generic,"
echo "it refreshes within a minute or after you log out and back in."
