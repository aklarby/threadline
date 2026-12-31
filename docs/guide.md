# Threadline user guide

[Back to Threadline](../README.md) · [Building and testing](development.md)

## Open a library

Launch **Threadline** and choose a source. The app waits for your choice
before it opens a library. The [build instructions](../README.md#build-from-source)
cover running from source.

- **Messages on This Mac** opens `~/Library/Messages/chat.db` directly.
  No path or file selection is necessary when access is already available.
- **Open Another Library…** lets you pick a `chat.db` file or its parent
  folder. Select the folder to enable local previews and attachment exports.
  If you select just the database, you can grant access to its Attachments
  folder later from an inline photo.
- **Explore Sample Data** opens 14 fictional conversations without accessing
  Messages or Contacts. Try **All Media** to see a cabin photo and two short
  animations. Searching for “observatory” finds a message in every thread.

Use **File → Close Library** (Shift-Command-W) to return to the welcome screen.
**View → Refresh** rereads the open library. Select the name above a conversation
to inspect its participants and original handles, or pin it for the current session.

### Folder access

If macOS blocks the first read, Threadline opens a picker at
`~/Library/Messages`. Click **Choose Messages**. You can also go straight
to this picker from **About access and privacy → Choose Messages Folder…**.
The folder includes SQLite’s write-ahead log, which can contain recent messages.
If the Attachments subfolder is unavailable, you can still read and export text.

If access is still blocked, click **Copy Path**, then **Open Privacy Settings…**.
In **Privacy & Security → Full Disk Access**, click **+** and select **Threadline**.
If macOS offers a folder-only option, select **Choose Folder**, press Shift-Command-G, paste the path
and select **Messages**. Leave **Bypass System Protections** off. Return to
Threadline and click **Try Again**, or reopen the app if prompted.

Full Disk Access is a broad permission. If macOS only offers that option and
you prefer to skip it, use an existing consistent SQLite backup in an accessible
folder or try the sample. Copying a live database without its write-ahead log
can omit recent changes.

### Contacts

When you open a library, Threadline automatically matches phone numbers and
email addresses to names from Contacts. If macOS asks, allow access to see
names, or decline to keep reading with phone numbers and email addresses.
Sample data never requests Contacts. You can search
by name or original handle, including members of named groups. Separate chat
IDs stay separate, even if they match the same person. Unmatched and shared
identifiers keep their original labels. When a matching card has a picture,
Threadline requests its thumbnail as needed. Pictures that appear only in
Messages may be unavailable. Select **Hide Names** to clear names and photos
for this session, or **Use Contacts** to turn them back on.

The Mac app passes names and handles to its local reader through a private
pipe. It never saves an address book file. Contact names are excluded from
desktop exports unless you check **Include names from Contacts**. Existing
group names and text in messages remain unchanged. Contact photos never appear
in exports.

### Search and shared media

Press **Command-K** or use the sidebar to search people, groups, phone numbers,
email addresses and message text across the open library. Conversation matches
appear first. Each matching message shows the conversation, date and an excerpt.
Select one to jump to it in context. Use **Show more messages** for more results.
**Command-F** searches just the open conversation.

Click the name at the top of a chat to browse the photos and videos sent and
received in that conversation. Choose **All Media** in the sidebar
(Shift-Command-G) to browse every chat’s photos and videos in the main pane.
Select a chat to open it, or press Escape to return to where you were.
Command-F searches the gallery and Command-K searches all messages.
Items appear newest first. Use the sort menu to see the
oldest, largest or smallest items first. Size comes from Messages metadata.
Files with an unknown size appear last when sorting by size.

Use the search field or magnifying glass (Command-F) to find a person, phone
number, email address or group. Results include groups that person belongs to.
Open **Filters** next to the sort menu to choose one conversation, show only
sent or received items, or select a date range. Choose the last 7 or 30 days,
this year, or **Custom Range**. Both dates are inclusive in local time.
Combine these with **Photos** or **Videos**. **Clear Filters** keeps the sort order.
The conversation picker searches names, numbers and email addresses.
With Contacts enabled, it shows matched names alongside the original handles.

In **All Media**, click **Select** or Command-click a thumbnail. Click individual
photos and videos or Shift-click to add a range, then click the download arrow
in the top right to save the selection. Sorting preserves the selection.
Changing the filters clears it. Outside selection mode the same arrow exports
every match, including pages you haven’t opened. With no filters it exports
the entire library.

Choose a folder on your Mac to save one original per share. Threadline adds
a number if the name is taken. It skips unavailable files and reports how many
were skipped. **Stop** keeps completed copies. **Show in Finder** opens the
destination. The browser viewer downloads a ZIP instead. Media exports include
the original files and their embedded metadata, without transcripts or contact cards.

The lower-left label identifies the other person in a direct chat.
In groups it identifies the sender when available or the group for your own
messages. Use the speech bubble on a thumbnail to jump to the original message.

The Mac app loads thumbnails as you scroll. Click a photo to enlarge it, or
click a video to play it in the native player. Photos support previews up to
32 MB. Video playback uses the original local file and depends on the Mac’s
supported codecs. The browser gallery previews local clips up to 16 MB.
Larger clips show a play button. Clicking a video in the browser loads a local
copy in memory up to 256 MB.

If you see **Choose Attachments…** or **Allow Access…**, select the Attachments directory beside
this library’s database. You can keep reading the text without granting access.

If macOS identifies an undownloaded iCloud file, click **Download** to have
macOS fetch it. Attachments stored only in Messages in iCloud may have no
downloadable file. In your Mac’s library, choose **Open Messages**, find the
item there and download it if available. Threadline checks again when you
return. You can also click **Retry**. A separate backup needs its own files.

## Browser and command line

Run `python3 run.py demo` for the fictional archive or `python3 run.py view`
and choose **Open Messages** to read local history. The browser version uses
your terminal’s file permissions. Use `--db /path/to/chat.db` for another
library or `--no-browser` to print a private session link. Stop the server
with Control-C when done. Closing the browser tab alone leaves it running.

### Optional installation

The following commands are alternatives. Neither reads Messages or exports any data.

- **Homebrew** — run `bash install.sh --brew`. This creates a local tap named
  `threadline/local`, builds a versioned archive and SHA-256 formula on your Mac,
  and installs `threadline/local/threadline`. Homebrew, Git and a configured Git
  identity are needed. This installation may fetch Python 3.13 from Homebrew.
  Re-run the script after updating the source. No public tap is required.
- **User install** — run `bash install.sh` with Python 3.9+ to place a single
  executable at `~/.local/bin/threadline`. It refuses to overwrite an existing
  file. Add `~/.local/bin` to PATH to use the short name.

After installing, run `threadline demo` or `threadline view`. For a source checkout
replace `threadline` with `python3 run.py` in the commands below.

### Navigation

| Action | Shortcut |
| --- | --- |
| Search people and messages across the library | Command-K |
| Open All Media | Shift-Command-G |
| Find text, sender or attachment name in this chat | Command-F |
| Next / previous result | Enter / Shift-Enter |
| First / latest message | Home / End, or Fn-Left / Fn-Right on Mac |
| Jump to the first record on or after a day | J |
| Export | E |
| Show keyboard shortcuts | ? |

Use the clock button to show the timeline. Longer bars mean more messages in the period.
Drag or click to seek, or focus it and use the up and down arrows. On narrow screens
use the date picker. Selecting a reply excerpt jumps to its original when present.
Click an inline photo to enlarge it. The browser reads local images only.

### Contact names in the CLI and browser

The CLI and browser can use a vCard you supply. Pass the file with `--contacts`
to apply those names to this command, including any exports it produces.

    threadline view --contacts ~/Downloads/people.vcf

A UTF-8 JSON object mapping identifiers to display names also works. The vCard
reader supports common plain FN, TEL and EMAIL properties. It ignores photos.
Country code +1 is normalized for US/Canadian phone numbers. No address book
is read automatically. Separate chat IDs stay separate, even for one person.

## Export

The **Export** button opens the native Save panel in the Mac app and uses the
download flow in a browser. Choose one conversation or all conversations,
then choose the date range and format. Use a new filename in the Mac app. Blank
dates mean all available history. Both dates are inclusive in the Mac's local
timezone. The export reads directly from a new database snapshot. A message
that arrived since the last refresh can appear in it.

The CLI lists conversation IDs and writes only to a new file. Replace 42 with an
ID from the list. The `chats` and `export` commands read the selected database
immediately. Add `--demo` to either command to restrict it to fictional data.

    threadline chats
    threadline chats --json
    threadline export --chat 42 --format html -o conversation.html
    threadline export --chat 42 --start 2020-01-01 --end 2024-12-31 --format txt -o history.txt
    threadline export --chat 42 --format jsonl -o records.jsonl
    threadline export --chat 42 --format html --media -o conversation.zip
    threadline export --all --format json -o archive.zip

HTML and TXT are for reading. JSON and JSONL include message IDs, GUIDs, sender,
timestamps, reaction and reply references, text and file metadata. For CSV,
cells that could be spreadsheet formulas receive a leading apostrophe. Choose JSON
for exact text. `--all` always writes a ZIP, with one folder per conversation.

Attachments are references by default. With `--media`, available files are copied
to a ZIP with numeric filenames. HTML links them relatively. Extract the whole ZIP
before browsing. Unavailable files are marked. Unknown extensions are saved as
.bin. Keep exported archives private. They are unencrypted, and your browser's
Downloads directory may be backed up or synced.

## Data and privacy

- Update checks contact GitHub for a signed version list. GitHub receives ordinary web request information, including your IP address and app version. The updater sends no library contents, filenames or selection history. Automatic checks are optional.
- The app opens `~/Library/Messages/chat.db` using SQLite read-only mode and
  query-only transactions. It never sends, edits or marks messages read. It can
  see pending committed changes in the local write-ahead log.
- The desktop app loads bundled assets in a nonpersistent WebKit view and sends
  requests to a local Python reader through pipes. It opens no listening port.
- Only the browser mode starts a server on 127.0.0.1. Its private session link
  includes a per-run access token. Keep it private. The viewer removes the token
  from the displayed address and keeps it in tab session storage for reloads.
  The token expires with the server. Requests require the correct Host, Origin
  and token. Assets ship with the app. The browser receives chat metadata and
  the latest preview for each chat, search results and the selected thread. Use a trusted
  browser profile and extensions.
- There is no permanent message index, telemetry or automatic export. Threadline
  never connects to an iCloud account. The Mac app can ask macOS to download
  an eligible file when you click **Download**. Exports with media or multiple chats may use
  temporary spool files while building a ZIP. Browser downloads and CLI
  outputs persist until you remove them.
- To read a different local Messages database use `--db /path/to/chat.db`.
  Provide `--attachments /path/to/Attachments` for relocated media. Only files
  under that directory can be previewed or bundled. If using a copy of a live
  database, use a consistent SQLite backup. A lone copy can omit recent WAL data.
- The viewer can only show locally available records. It cannot download iCloud
  history, recover deleted messages, or decrypt iPhone backups. Apple's internal
  schema is undocumented and varies by release. The decoder extracts plain text
  from common NSString typedstreams and a subset of keyed archives. Unsupported
  records are shown as placeholders. Effects, rich formatting, edit histories,
  stickers and some system events are not reproduced. Counts include reactions
  and event rows. The app has no background sync. Refresh to see newer records.

## Uninstall the command-line tool

To uninstall a Homebrew install run `brew uninstall threadline/local/threadline`.
If the tap is unused, `brew untap threadline/local` removes it. Its local source
archives are under `~/Library/Application Support/Threadline/releases`. For
the user install remove `~/.local/bin/threadline`. Neither removes exports.
