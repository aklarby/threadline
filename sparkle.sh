# Sourced from the repository root by the macOS build and release scripts.
# Keep the compiler, embedded framework and signing tools on the same release.
sparkle_version=2.11.2
sparkle_archive="build/Sparkle-$sparkle_version.tar.xz"

prepare_sparkle() {
    local sdk="$1" version="$sparkle_version"
    local digest=5bf1bedbee125ed4de7fa2499969976ba5bd8e2a5bd0c2e3a6ad8757178ac528
    local archive="$sparkle_archive"
    mkdir -p build "$sdk"
    if [[ ! -f "$archive" ]]; then
        curl --fail --silent --show-error --location --proto '=https' --retry 3 \
            "https://github.com/sparkle-project/Sparkle/releases/download/$version/Sparkle-$version.tar.xz" \
            -o "$sdk/download"
        echo "$digest  $sdk/download" | shasum -a 256 --check --status
        mv "$sdk/download" "$archive"
    fi
    echo "$digest  $archive" | shasum -a 256 --check
    tar -xf "$archive" -C "$sdk" Sparkle.framework LICENSE bin
}

# All three components must be signed inside out. The app isn't sandboxed,
# so it needs neither the XPC services nor the development headers.
embed_sparkle() {
    local sdk="$1" contents="$2" identity="$3"
    local framework="$contents/Frameworks/Sparkle.framework"
    local sign=(--force --sign "$identity" --options runtime)
    if [[ "$identity" != - ]]; then sign+=(--timestamp); fi
    mkdir -p "$framework"
    rsync -a --exclude=Headers --exclude=PrivateHeaders --exclude=Modules --exclude=XPCServices \
        "$sdk/Sparkle.framework/" "$framework/"
    cp -X "$sdk/LICENSE" "$contents/Resources/Sparkle-LICENSE"
    codesign "${sign[@]}" "$framework/Versions/B/Autoupdate"
    codesign "${sign[@]}" "$framework/Versions/B/Updater.app"
    codesign "${sign[@]}" "$framework"
}

# Run for every local build and release, including the macOS CI job.
verify_sparkle() {
    local contents="$1" executable="$2" plist="$1/Info.plist"
    local key cpu
    [[ -s "$contents/Resources/Sparkle-LICENSE" ]]
    for key in SURequireSignedFeed SURequireFeedBundleIdentifier SUVerifyUpdateBeforeExtraction; do
        [[ "$(plutil -extract "$key" raw -expect bool "$plist")" == true ]] || {
            echo "Missing update verification option: $key" >&2; return 1
        }
    done
    [[ "$(plutil -extract SUFeedURL raw "$plist")" == https://*/appcast.xml ]]
    [[ "$(plutil -extract SUPublicEDKey raw "$plist" | base64 -D | wc -c)" -eq 32 ]]
    for cpu in $(lipo -archs "$executable"); do
        otool -arch "$cpu" -L "$executable" | grep -F '@rpath/Sparkle.framework/' >/dev/null
        otool -arch "$cpu" -l "$executable" | grep -F 'path @executable_path/../Frameworks ' >/dev/null
        lipo "$contents/Frameworks/Sparkle.framework/Sparkle" -verify_arch "$cpu"
        lipo "$contents/Frameworks/Sparkle.framework/Autoupdate" -verify_arch "$cpu"
        lipo "$contents/Frameworks/Sparkle.framework/Updater.app/Contents/MacOS/Updater" -verify_arch "$cpu"
    done
}
