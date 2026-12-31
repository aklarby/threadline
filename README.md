<p align="center">
  <img src="docs/images/threadline.png" width="104" height="104" alt="">
</p>

<h1 align="center">Threadline</h1>

<p align="center">
  Search your Mac’s Messages history, find shared photos and videos, and save conversations.
  <br>
  Read-only. Runs locally on macOS 13 and later.
</p>

<p align="center">
  <strong><a href="https://github.com/aklarby/threadline/releases/latest/download/Threadline.dmg">Download for Mac</a></strong> ·
  <a href="https://github.com/aklarby/threadline/releases/latest">Release notes</a> ·
  <a href="docs/guide.md">User guide</a> ·
  <a href="docs/guide.md#browser-and-command-line">Command line</a> ·
  <a href="docs/development.md">Contributing</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/conversation-dark.png">
  <img src="docs/images/conversation-light.png" width="100%" alt="A fictional conversation with Maya Chen about a weekend trip, with a lakeside cabin photo and a timeline spanning 2019 to 2026.">
</picture>

## Get started

[Download Threadline.dmg](https://github.com/aklarby/threadline/releases/latest/download/Threadline.dmg),
open it, and drag **Threadline** into **Applications**. Eject the disk image
and launch the app from Applications. The signed, notarized download runs on
Apple silicon and Intel Macs and includes the Python runtime.

Choose **Threadline → Check for Updates…** to see release notes and install a newer version.
You can opt into daily checks in the same menu. Installation always needs your approval.
If your copy has no update menu, install a release with Sparkle (1.0.1 or later) once from the download link above.

**Try it first.** Choose **Explore Sample Data** to open 14 fictional conversations
without granting access to Messages or Contacts. The screenshots show this sample.
Press **⌘K**, search for `trail map`, and select the
message to see what Maya sent next. Use **⌘F** to search just that conversation,
or pick a date on the timeline.

**Open your history.** Choose **Messages on This Mac** to open the default library.
If macOS asks for permission, follow the [folder access guide](docs/guide.md#folder-access).
**Open Another Library…** lets you browse an existing backup instead.

## Find a photo across conversations

Open **All Media** with **⇧⌘G**. Filter by person, group, date, file type, or
who sent it. Sort by size to find a large video, or jump from a photo back
to the message it came with.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/media-dark.png">
  <img src="docs/images/media-light.png" width="100%" alt="All Media showing a cabin photo from Maya Chen and two short videos, with names over each thumbnail.">
</picture>

Choose **Select** to save individual originals to a folder. Shift-click to
select a range. To save every match, use the download arrow without selecting
anything. Threadline reports any files that weren’t available on this Mac.

## Keep a copy

[Export](docs/guide.md#export) one conversation or your whole library by date.
Choose HTML or plain text for reading, CSV for a spreadsheet, or JSON and JSONL
for working with the records. Include local attachments in a ZIP if you want
to keep them with the transcript.

## Privacy

Threadline reads the local Messages database without changing it. The Mac app
opens no listening port and collects no analytics. Optional software updates contact GitHub.
[Contacts](docs/guide.md#contacts) can supply names and photos with your permission.
Contact names stay out of exports by default. **Exports are unencrypted.**
[See what Threadline reads and stores](docs/guide.md#data-and-privacy).

## Build from source

With the Xcode Command Line Tools and Python 3.9 or later installed, open
Terminal in the project folder and build the Mac app. The first build downloads and verifies [Sparkle](https://sparkle-project.org/).

```sh
./build-macos.sh
open Threadline.app
```

To try the fictional conversations in a browser, run `python3 run.py demo`.

---

[MIT License](LICENSE) · Curtis Carlson ([@aklarby](https://github.com/aklarby)) · [Packaging a Mac download](docs/distribution.md)
