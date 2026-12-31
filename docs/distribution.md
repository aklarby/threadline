# Distributing Threadline for Mac

[Back to Threadline](../README.md) · [Development and tests](development.md)

Publishing the source is enough for people to [build their own copy](../README.md#build-from-source)
with the Xcode Command Line Tools. That route requires no paid Apple membership.
The desktop app runs locally. It needs neither an App Store listing nor a hosted backend.

For a download that people can drag to Applications, build the universal DMG.
It bundles a Swift app and a standalone Python reader for Intel and Apple silicon.
The recipient doesn't need Python, Xcode, or a Terminal session.

## Test the disk image locally

Use a Mac with the Xcode Command Line Tools and a **universal2** build of
[Python 3.14 from python.org](https://www.python.org/downloads/macos/).
The Python installation must include both architectures. From the repository root, run

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: pyinstaller==6.22.3
./build-macos.sh --dmg
```

The build stages a new app, checks the reader with fictional messages and
no Python on its search path, verifies both architectures, and creates
`dist/Threadline-1.0.1-universal-local.dmg`. It leaves the development app alone.

Before a release, run the [synthetic tests](development.md#test-and-package). Use the sample to check search, playback and export. The browser viewer, CLI and Homebrew formula remain separate from Sparkle. Keep the Python virtual environment active during packaging and publishing.

## Software updates

The build verifies the pinned [Sparkle](https://sparkle-project.org/documentation/) archive in `build/` and signs the embedded helpers, framework and app in that order. Local previews are ad hoc signed. Keep them out of public downloads.

The first updater build is 1.0.1 (build 2). Install it once by hand over 1.0.0. On the second launch, Sparkle asks about automatic checks. **Threadline → Automatically Check for Updates** changes this preference. When enabled, Sparkle checks about once a day while the app is running. Users approve each installation. Profiling and package installers are disabled.

The app reads [appcast.xml](https://aklarby.github.io/threadline/appcast.xml) from GitHub Pages. The feed contains the app identifier, build number, display version, minimum macOS version, plain-text notes and a signed DMG URL for a specific release tag. Sparkle verifies the feed and the download before unpacking it. The first publication activates the feed.

## Prepare the signing Mac

- Use an authorized Developer ID Application certificate and a [notarytool Keychain profile](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution). Set `DEVELOPER_ID` to the full certificate name and `NOTARY_PROFILE` to the profile name. The certificate holder and team are visible on the download. Use the same identity for subsequent versions.
- Sparkle uses the login Keychain account `local.threadline.desktop`. Its public key is `SUPublicEDKey` in `macos/Info.plist`. Keep a protected backup of the private key outside the repository. On a replacement Mac, restore the same key with Sparkle’s `generate_keys --account local.threadline.desktop` tool and its import option. Never upload signing material to GitHub. The release script stops if the public keys differ.
- For publication, sign in to the GitHub CLI with release, workflow and Pages permissions on `aklarby/threadline`. The Pages site is dedicated to the update feed. The first publish enables Actions-based Pages if needed.

## Release

Increase both `CFBundleShortVersionString` and the integer `CFBundleVersion` in `macos/Info.plist` for each new release. Keep `threadline/__init__.py` in sync with the displayed version. Changes to main go through a pull request, including administrator changes. Start from a clean checkout. Save public release notes as a plain-text file outside the checkout.

To build, sign, submit the DMG to Apple for notarization and verify the signed release locally, run

```sh
./release-macos.sh --prepare /path/to/notes.txt
```

This leaves the DMG, checksum and signed feed under `dist/v<version>/`. Verify the app from a writable Applications folder on a clean Mac. Test an upgrade from the previous Sparkle build, relaunch and check again. Check both Intel and Apple silicon before advertising support.

To run the full process and publish the current GitHub main commit in one command, run

```sh
./release-macos.sh --publish /path/to/notes.txt
```

This builds from the commit, notarizes, staples and signs the final image for Sparkle, then creates a GitHub Release with exactly `Threadline.dmg`, `Threadline.dmg.sha256` and `appcast.xml`. The stable download name keeps the README link working. The command starts **Publish signed update feed** on main and checks that the live feed matches the signed file byte for byte.

If Pages deployment fails after publication, rerun only that workflow on main. It fetches the latest stable release’s feed without modifying it. Never edit a signed XML file or replace a published DMG. Use a higher build number and a new tag to correct a release.
