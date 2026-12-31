#!/bin/bash
# Prepare a notarized release locally. Publishing requires an explicit --publish.
set -euo pipefail
cd "$(dirname "$0")"
source ./sparkle.sh
repo=aklarby/threadline
fail() { echo "$*" >&2; exit 1; }

[[ $# == 2 && ( "$1" == --prepare || "$1" == --publish ) ]] ||
    fail "Usage: ./release-macos.sh --prepare|--publish RELEASE_NOTES.txt"
[[ -f "$2" && -s "$2" ]] || fail "Supply a nonempty plain-text release notes file."
: "${DEVELOPER_ID:?Set DEVELOPER_ID to the full Developer ID Application identity}"
: "${NOTARY_PROFILE:?Set NOTARY_PROFILE to a notarytool Keychain profile}"
[[ -z "$(git status --porcelain)" ]] || fail "Commit your changes before releasing."
commit=$(git rev-parse HEAD)
plist=macos/Info.plist
version=$(plutil -extract CFBundleShortVersionString raw "$plist")
build=$(plutil -extract CFBundleVersion raw "$plist")
account=$(plutil -extract CFBundleIdentifier raw "$plist")
name=$(plutil -extract CFBundleExecutable raw "$plist")
feed=$(plutil -extract SUFeedURL raw "$plist")
[[ "$feed" == "https://aklarby.github.io/${repo#*/}/appcast.xml" ]] || fail "Wrong update feed."
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$build" =~ ^[1-9][0-9]*$ ]] || fail "Invalid version or build."
tag=v$version
stage=$(mktemp -d "${TMPDIR:-/tmp}/mac-release.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
assets="$stage/assets"
mkdir "$assets" "$stage/source"
cp -X "$2" "$assets/$name.txt"
prepare_sparkle "$stage/sdk"
tools="$stage/sdk/bin"
key=$("$tools/generate_keys" --account "$account" -p)
[[ "$key" == "$(plutil -extract SUPublicEDKey raw "$plist")" ]] || fail "Wrong Sparkle signing key for $account."

if [[ "$1" == --publish ]]; then
    [[ "$(gh api "repos/$repo/commits/main" --jq .sha)" == "$commit" ]] || fail "Publish only the current GitHub main commit."
    previous=$(gh release view --repo "$repo" --json tagName --jq .tagName)
    gh api "repos/$repo/contents/$plist?ref=$previous" -H 'Accept: application/vnd.github.raw+json' > "$stage/previous.plist"
    previous_build=$(plutil -extract CFBundleVersion raw "$stage/previous.plist")
    [[ "$previous_build" =~ ^[1-9][0-9]*$ && "$build" -gt "$previous_build" &&
       "$(printf '%s\n' "$previous" "$tag" | sort -V | head -1)" == "$previous" && "$previous" != "$tag" ]] ||
        fail "Increase both version and build above $previous (build $previous_build)."
    existing=$(gh api "repos/$repo/git/matching-refs/tags/$tag" --jq ".[] | select(.ref == \"refs/tags/$tag\") | .ref")
    [[ -z "$existing" ]] || fail "Tag $tag already exists."
    has_pages=$(gh api "repos/$repo" --jq .has_pages)
    [[ "$has_pages" == true || "$has_pages" == false ]] || fail "Cannot determine GitHub Pages status."
    if [[ "$has_pages" == true ]]; then
        [[ "$(gh api "repos/$repo/pages" --jq .build_type)" == workflow ]] || fail "Pages uses another deployment source."
    fi
fi

# Build only tracked source from this exact commit, even if the checkout changes.
git archive "$commit" | tar -x -C "$stage/source"
mkdir -p "$stage/source/build"
cp "$sparkle_archive" "$stage/source/build/"
"$stage/source/build-macos.sh" --dmg --identity "$DEVELOPER_ID"
image="$assets/$name.dmg"
mv "$stage/source/dist/$name-$version-universal.dmg" "$image"
xcrun notarytool submit "$image" --keychain-profile "$NOTARY_PROFILE" --wait
xcrun stapler staple "$image"
xcrun stapler validate "$image"
codesign --verify --strict "$image"
hdiutil verify -quiet "$image"
spctl --assess --type open --context context:primary-signature "$image"

# Stapling changes the bytes. Both signatures and the checksum cover the final DMG.
prefix="https://github.com/$repo/releases/download/$tag/"
"$tools/generate_appcast" --account "$account" --embed-release-notes --maximum-deltas 0 \
    --download-url-prefix "$prefix" --link "https://github.com/$repo/releases/tag/$tag" "$assets"
xml="$assets/appcast.xml"
"$tools/sign_update" --account "$account" --verify "$xml"
field() { xmllint --nonet --xpath "string(/rss/channel/$1)" "$xml"; }
[[ "$(field '*[local-name()="bundleIdentifier"]')" == "$account" &&
   "$(field 'item/*[local-name()="version"]')" == "$build" &&
   "$(field 'item/*[local-name()="shortVersionString"]')" == "$version" &&
   "$(field 'item/enclosure/@url')" == "$prefix$name.dmg" ]] || fail "Appcast does not match this release."
signature=$(field 'item/enclosure/@*[local-name()="edSignature"]')
"$tools/sign_update" --account "$account" --verify "$image" "$signature"
(cd "$assets" && shasum -a 256 "$name.dmg" > "$name.dmg.sha256")
out="dist/$tag"
mkdir -p "$out"
cp "$image" "$image.sha256" "$xml" "$out/"
echo "Verified $name $version (build $build) in $out"
if [[ "$1" == --prepare ]]; then exit 0; fi

[[ "$(gh api "repos/$repo/commits/main" --jq .sha)" == "$commit" ]] || fail "GitHub main changed during the build."
if [[ "$has_pages" == false ]]; then
    gh api --method POST "repos/$repo/pages" -f build_type=workflow --silent
fi
gh release create "$tag" --repo "$repo" --target "$commit" --latest --title "$name $version" \
    --notes-file "$assets/$name.txt" "$image" "$image.sha256" "$xml"
gh workflow run updates.yml --repo "$repo" --ref main ||
    fail "Release published. Run the Publish signed update feed workflow from main."
for attempt in {1..30}; do
    if curl -fsL --proto '=https' --max-time 10 "$feed?build=$build&try=$attempt" -o "$stage/live.xml" &&
        cmp -s "$xml" "$stage/live.xml"; then
        echo "Live signed feed verified at $feed"
        exit 0
    fi
    sleep 10
done
fail "Release published. Check the Pages workflow and retry that workflow only."
