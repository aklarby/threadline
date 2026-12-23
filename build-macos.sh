#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")"
export MACOSX_DEPLOYMENT_TARGET=13.0
export CLANG_MODULE_CACHE_PATH="$PWD/build/swift-cache"
mkdir -p build/AppIcon.iconset dist

# Build the normal development app in place. Stage the DMG separately so it
# can never pick up an old bundle, an export, or files dropped in the repo.
app="Threadline.app"
stage=""
identity="-"
case "${1:-}" in
  "") ;;
  --dmg)
    # Synced project folders can add Finder metadata that invalidates signing.
    stage="$(mktemp -d "${TMPDIR:-/tmp}/threadline-dmg.XXXXXXXX")"
    trap 'rm -rf -- "$stage"' EXIT
    app="$stage/image/Threadline.app"
    if [[ $# == 3 && "$2" == --identity && "$3" == "Developer ID Application: "* ]]; then
      identity="$3"
    elif [[ $# != 1 ]]; then
      echo 'Usage: ./build-macos.sh --dmg [--identity "Developer ID Application: …"]' >&2
      exit 2
    fi ;;
  *) echo "Usage: ./build-macos.sh [--dmg]" >&2; exit 2 ;;
esac

dest="$app/Contents"
assets="$dest/Resources/Viewer"
mkdir -p "$dest/MacOS" "$assets"
cp threadline/static/{index.html,style.css,app.js,gallery.js,icon.png} "$assets/"
cp macos/Info.plist "$dest/"
cp LICENSE "$dest/Resources/Threadline-LICENSE"
swiftc -target "$(uname -m)-apple-macosx13.0" macos/icon.swift -o build/IconGenerator
build/IconGenerator build/AppIcon.iconset
iconutil -c icns build/AppIcon.iconset -o "$dest/Resources/AppIcon.icns"

signature=(--sign "$identity")
if [[ -n "$stage" ]]; then
  # Both Swift slices and the reader must run natively on Intel and Apple silicon.
  for cpu in arm64 x86_64; do
    swiftc -O -target "$cpu-apple-macosx13.0" -D BUNDLED_READER -parse-as-library \
      macos/{main,Reader,Contacts}.swift -o "$stage/Threadline-$cpu"
  done
  lipo -create "$stage/Threadline-"{arm64,x86_64} -output "$dest/MacOS/Threadline"
  signing=()
  if [[ "$identity" != "-" ]]; then
    signature+=(--timestamp)
    signing+=(--codesign-identity "$identity")
  fi
  export PYINSTALLER_CONFIG_DIR="$stage/cache"
  python3 -I -m PyInstaller --onefile --name ThreadlineReader --target-architecture universal2 \
    --log-level WARN --noconfirm --specpath "$stage" --workpath "$stage/work" \
    --distpath "$dest/Helpers" --paths "$PWD" "${signing[@]}" \
    --add-data "$PWD/threadline/cabin.png:threadline" --add-data "$PWD/threadline/night.mp4:threadline" \
    --add-data "$PWD/threadline/sunset.mp4:threadline" tools/macos_reader.py
  python3 -I -B tools/check_reader.py "$dest"
  codesign --verify --strict "$dest/Helpers/ThreadlineReader"
  for exe in "$dest/MacOS/Threadline" "$dest/Helpers/ThreadlineReader"; do
    # Xcode 27.3's lipo treats a second architecture as another input file.
    lipo "$exe" -verify_arch arm64
    lipo "$exe" -verify_arch x86_64
  done
  codesign --force "${signature[@]}" --options runtime "$app"
else
  /usr/bin/python3 -I -B tools/build.py --out dist
  cp dist/threadline.pyz "$dest/Resources/"
  swiftc -target "$(uname -m)-apple-macosx13.0" -parse-as-library macos/{main,Reader,Contacts}.swift -o "$dest/MacOS/Threadline"
  codesign --force "${signature[@]}" "$app"
fi
codesign --verify --deep --strict "$app"
touch "$app"

if [[ -z "$stage" ]]; then
  echo "Built $PWD/$app"
  exit 0
fi

ln -s /Applications "$stage/image/Applications"
version="$(plutil -extract CFBundleShortVersionString raw -o - "$dest/Info.plist")"
name="Threadline-$version-universal"
if [[ "$identity" == "-" ]]; then
  name="$name-local"
  echo "Ad hoc test build only. This image has no Developer ID or notarization."
fi
hdiutil create -quiet -volname Threadline -srcfolder "$stage/image" -fs HFS+ -format UDZO "$stage/$name.dmg"
codesign --force "${signature[@]}" "$stage/$name.dmg"
codesign --verify --strict "$stage/$name.dmg"
hdiutil verify -quiet "$stage/$name.dmg"
mv "$stage/$name.dmg" dist/
echo "Built $PWD/dist/$name.dmg"
