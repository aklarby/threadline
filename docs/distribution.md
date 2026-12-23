# Distributing Threadline for Mac

[Back to Threadline](../README.md) · [Development and tests](development.md)

Publishing the source is enough for people to [build their own copy](../README.md#get-started)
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
`dist/Threadline-1.0.0-universal-local.dmg`. It leaves the development app alone.
This image has an ad hoc signature. Keep it for local testing. [Gatekeeper](https://support.apple.com/en-us/102445)
may block it if someone downloads it.

## Sign and notarize a release

Use a [Developer ID Application certificate](https://developer.apple.com/help/account/certificates/create-developer-id-certificates/)
and its private key in the signing Mac’s keychain. For a company team, first
get the organization’s permission to distribute Threadline under its name.
The team’s Account Holder can arrange signing. A team invitation alone does
not provide a signing identity. The commands below assume a local certificate
and an authorized [notarytool keychain profile](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).

1. Run the [tests](development.md#test-and-package) and build from a clean checkout
   in the packaging environment above. Review the bundled dependencies and notices
   when changing Python or PyInstaller.
2. Replace the placeholder with the full certificate name. The build signs the
   reader, app, and disk image. Only the disk image is submitted to Apple.

   ```sh
   ./build-macos.sh --dmg --identity "Developer ID Application: Organization (TEAMID)"
   dmg=dist/Threadline-1.0.0-universal.dmg
   xcrun notarytool submit "$dmg" --keychain-profile "threadline-notary" --wait
   ```

3. Continue only after Apple returns **Accepted**. Attach and verify the ticket,
   then calculate the checksum of the finished image.

   ```sh
   xcrun stapler staple "$dmg"
   xcrun stapler validate "$dmg"
   codesign --verify --strict --verbose=2 "$dmg"
   hdiutil verify "$dmg"
   shasum -a 256 "$dmg"
   ```

4. Test a downloaded copy on a clean Mac. Drag Threadline into Applications
   and open **Explore Sample Data**. Check search, media playback, and export
   on both Intel and Apple silicon before advertising support for both.

## Publish on GitHub

- Keep signing keys, certificates, keychain profiles, local libraries, exports,
  and real conversations out of the repository. Use the fictional demo for images.
- [Protect `main`](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
  after the first CI run. Require a pull request and the `verify` status check.
  For a solo project, you can require a pull request without requiring a second reviewer.
  Apply the rule to admins too if you want it to cover your own pushes.
- Tag the tested commit and attach only the notarized DMG and its checksum to a
  [GitHub Release](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).
  Link the release from the README once it’s available. Never upload the entire
  `dist` directory. The local Homebrew formula includes a path on the build Mac.
