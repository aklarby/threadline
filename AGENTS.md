# Threadline

Threadline reads Messages locally. The Mac app hosts the shared viewer. The Python reader owns the database model for the desktop, browser and CLI. Read [Development](docs/development.md) before changing the viewer or bridge.

## Where a Change Belongs

| Change | Start here |
| --- | --- |
| Window, menus, authorization, file panels | [macos/main.swift](macos/main.swift) owns AppKit and the allowed WebKit actions. |
| Native request or media preview | The [Reader actor](macos/Reader.swift) serializes requests to the private reader process and keeps resolved file paths on the native side. |
| Contacts and portraits | [Contacts.swift](macos/Contacts.swift) owns Contacts access and temporary portrait tokens. |
| Session or query | [desktop.py](threadline/desktop.py) owns the native session. [database.py](threadline/database.py) owns read-only connections, joins and ordering. |
| Viewer behavior and exports | [The shared viewer](threadline/static) renders records. [export.py](threadline/export.py) reads the requested conversation independently of the on-screen window. |

To trace a thumbnail, start at the `thumbnail` action in `userContentController`. It passes an attachment ID to `Reader.thumbnail`. The private `imageLocation` request resolves the file under the authorized root. Swift returns a thumbnail or a specific unavailable state. Keep the path out of JavaScript.

## Rules That Protect Messages

- Scope chat, message and attachment IDs to the open database. Use the join tables for membership. Display names and positions can change. Search uses date and row ID for ordering and carries nanosecond cursors as text across JavaScript.
- Keep the database read-only with `mode=ro` and `query_only`. Preserve older-schema handling. A native feature calls the existing reader. All SQL stays in Python.
- Check the main frame, current page, action and payload before dispatch. Native pickers authorize new paths. Keep private location requests out of the WebKit action list. Preserve one newline-delimited reply per request. Recheck the active reader after asynchronous work.
- Request Contacts and downloads only through their explicit actions. Keep raw contact cards and system identifiers out of WebKit. Clear portrait tokens and security-scoped access when closing a library. The fictional sample must never open personal Messages or Contacts.

### Follow One Rule

Why can two chats have the same title? [ContactNames.fetch](macos/Contacts.swift) supplies labels. [Session.request](threadline/desktop.py) matches them to handles while keeping each chat ID. [The contact label test](tests/test_desktop.py) gives two chats one display name, checks their membership and verifies that the default export omits that name.

```sh
python3 -m unittest discover -s tests -p test_desktop.py -k test_contacts_are_labels_not_identity -v
```

## Swift Conventions

Start a model change by naming the record, its stable ID, how it relates to other records and how long it lives. Say which values come from the source, which the user chose and which can be rebuilt. Test what happens on a repeat run and when opening state saved by an older build.

- **Keep one path through the code.** A view or App Intent collects input. The app coordinates the work. A named operation makes the decision. Keep database queries, permissions and file access with their owners. Two screens that need the same answer call the same operation.
- **Name the concept and the action.** Extend the existing feature first. Name a new file for the thing it owns and a function for what it does, as in `Reader.thumbnail(id:download:video:)`. Use UpperCamelCase for types and lowerCamelCase for functions and values, including `assetID` and `fileURL`. Comments explain why. Keep tickets and review history in the change description.
- **Model the outcomes.** Use a struct for a value and an enum when only one state can be true. Derive display labels from the model. Migrate persistent choices. Invalidate a cache only if its source can reproduce it.
- **Expose the smallest useful API.** Keep details `private`. Use the default `internal` within a module, `package` between targets of one Swift package and `public` for external callers. Add a protocol when there is a real alternative implementation, including a test double.
- **Own asynchronous work.** Publish UI state on `@MainActor`. Keep scans and decoding off it. A new `Task` can inherit the caller’s actor. Pass `Sendable` values between actors, limit concurrent work and check cancellation. After an `await`, confirm the result still belongs to the active operation.
- **Preserve failure information.** Use `throws` for errors a caller can handle. Distinguish cancellation, missing data and failure. Report completed writes separately. Reserve `try?` for cases where the fallback covers every error it hides.
- **Reuse native controls and nearby layouts.** Prefer system typography, semantic colors and familiar labels. Check keyboard access, dark appearance, long labels and the relevant empty and failure states.

## Verification

From the repository root, run `./check-swift.sh` with Xcode’s `swift-format` and SwiftParser. It checks formatting, size and restricted imports without editing source. Use four spaces and a 120-column target. To format one file, run `xcrun swift-format format -i path/to/File.swift`.

Keep Swift files within 1,000 lines and functions, initializers and computed properties within 150 lines, including SwiftUI `body`. Split by responsibility. The [import rules](tools/CheckSwift.swift) should change only when ownership moves.

Add a focused regression test beside the nearest test for the operation. Use generated fixtures, temporary directories and substitutes for system writes. Keep personal data, local paths and credentials out of logs, examples and commits. Update model documentation with behavior changes. Report the checks run and anything still unverified.

Run `python3 -m unittest discover -s tests -v`, `node --test tests/reader.test.cjs` and `./build-macos.sh`. Start with [desktop session tests](tests/test_desktop.py) for a new action. Exercise the generated sample when bridge behavior changes. If you add a native source, include it in both compile commands in [build-macos.sh](build-macos.sh).
