# Working on Threadline

[Back to Threadline](../README.md) · [User guide](guide.md) · [Packaging a Mac download](distribution.md)

See the [Swift conventions and code map](../AGENTS.md) for data ownership and the path through the Mac app. Run `./check-swift.sh` from the repository root to check formatting, size and imports.

## Implementation

The desktop and browser viewers share a read-only SQLite reader. On opening
a chat, the viewer builds an ordered index of record IDs and timestamps. It
requests text near the destination first and reads the rest in the background
for in-conversation search. You can jump while that work is in progress.
Sidebar search reads message bodies and subjects in batches, skips unsent
messages, and uses the database’s chat and message IDs for navigation.
Changing the query stops further batches. The viewer keeps the selected chat's
decoded text in browser memory, so very large threads can use substantial RAM.

The reader renders a small moving window around the viewport. A Fenwick tree
maps measured variable row heights to offsets. A binary search over timestamps
finds the first record on a day. Exports stream in chronological order in their
own read transaction, independent of the current viewport.

## Test and package

All tests use generated data only. Python tests require no third-party packages.
The JavaScript test requires Node 20+ and uses a lightweight DOM stand-in.

    python3 -m unittest discover -s tests -v
    node --test tests/reader.test.cjs
    python3 tools/benchmark.py --count 100000
    python3 tools/build.py
    python3 -I dist/threadline.pyz demo

Use a virtual environment for the optional browser test.

    python3 -m venv .venv
    .venv/bin/python -m pip install playwright
    .venv/bin/python -m playwright install webkit
    .venv/bin/python tests/browser_smoke.py --engine webkit

Use `--engine chrome` to run the test with an installed copy of Chrome.
To run the full suite on a hosted Mac, open **Actions → Threadline checks →
Run workflow** on GitHub and select a branch. The workflow includes a native
build and a Homebrew installation test. It runs only when requested.

To generate a distributable formula after choosing a repository,
run `python3 tools/build.py --github OWNER/REPOSITORY`. Upload the generated
tar.gz to the corresponding v1.0.1 release and place `dist/threadline.rb` in
your tap's Formula directory. The default build uses a local file URL. Never
publish that local formula. Build output uses an explicit source allowlist.

## Refresh the README screenshots

The capture script runs the shared viewer in Chrome using only the generated
demo. It never takes a database path. With Chrome and the test environment
above installed, run the following from the repository root.

```sh
.venv/bin/python tools/screenshots.py
open build/screenshots
```

Review all four images for legibility and privacy before copying them into
`docs/images/`. The README selects the light or dark version to match the reader’s
theme. The icon comes from `build/AppIcon.iconset/icon_128x128@2x.png` after
building the app.

## Contributions

Please use a branch and open a pull request. Include a short description of
what changed and how you tested it. For database changes, include a small
synthetic fixture that exercises the relevant tables and relationships.

**Keep personal data out of GitHub.** Use the demo to reproduce problems.
Never attach a real Messages database, SQLite sidecar, address book, private
viewer URL, message export, crash report with local paths, or screenshot of
a personal conversation to an issue or pull request.
