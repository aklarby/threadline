"""The Mac app's private, serial request channel. No socket or session file."""
import base64
import errno
import json
import os
import sqlite3
import stat
import sys
import tempfile
from pathlib import Path

from . import demo, export, media as gallery_media, service
from .database import DEFAULT, PHOTOS, VIDEOS, Source, UnsupportedLibrary, contact_matches, phone_key


class EmptyLibrary(Exception):
    pass


def library_error(action, exc):
    """Only ask for access when it could help. Never display raw SQL or user data."""
    local = action in ("open", "authorize")
    if isinstance(exc, FileNotFoundError):
        if local:
            return {"error": "No chat.db was found. Open Messages and let it sync on this Mac, then try again."}
        return {"error": "Choose a chat.db file or the folder that contains it."}
    if isinstance(exc, UnsupportedLibrary):
        return {"error": "This database opened, but it doesn’t have the expected Messages tables."}

    # The system Python on some Macs predates sqlite_errorcode. Its SQLite
    # wrapper can surface authorization errors as DatabaseError, not OperationalError.
    if isinstance(exc, sqlite3.Error):
        code = getattr(exc, "sqlite_errorcode", 0) & 255
        detail = str(exc).lower()
        if code in (5, 6) or "locked" in detail or "busy" in detail:
            return {"error": "The database is busy. Wait a moment, then try again."}
        if code in (11, 26) or "not a database" in detail or "malformed" in detail:
            return {"error": "SQLite couldn’t read this database. Try a complete Messages library or backup."}
        denied = code in (3, 8, 14, 23) or any(msg in detail for msg in (
            "authorization denied", "not authorized", "permission denied", "access denied",
            "unable to open", "readonly database", "operation not permitted"))
        uncertain = code == 10 or "disk i/o" in detail
    else:
        denied = isinstance(exc, PermissionError) or getattr(exc, "errno", None) in (errno.EACCES, errno.EPERM)
        uncertain = isinstance(exc, OSError) and exc.errno == errno.EIO
    if denied or uncertain:
        if local:
            return {"needsAccess": True, "error": "Threadline couldn’t read the Messages database and its supporting files."}
        return {"error": "Threadline couldn’t read this library. Choose the folder containing chat.db and its supporting files."}
    return {"error": "Threadline couldn’t load conversations from this library. Try a different Messages library."}


def available_attachments(folder):
    """Messages text must still open if macOS protects Attachments separately."""
    root = folder / "Attachments"
    try:
        if root.resolve(strict=True) == root and os.access(root, os.R_OK | os.X_OK) and root.is_dir():
            return root
    except (OSError, RuntimeError):
        pass
    return None


class Session:
    def __init__(self):
        self.source = None
        self.sample = None
        self.media_export = None
        self.summaries = []
        self.portraits = {}

    def close(self):
        self.media_export = None
        self.source = None
        self.summaries = []
        self.portraits = {}
        if self.sample:
            self.sample.cleanup()
            self.sample = None

    def add_portraits(self, chats):
        # Only participant matches receive opaque, temporary thumbnail keys.
        # These labels never enter the database reader or any export.
        if self.portraits:
            for chat in chats:
                for person in chat["participants"]:
                    key = self.portraits.get(phone_key(person["handle"]))
                    if key:
                        person["portrait"] = key
                if not chat["participants"]:
                    key = self.portraits.get(phone_key(chat["identifier"]))
                    if key:
                        chat["portrait"] = key
        return chats

    def sidebar(self, reader):
        chats = reader.chats(previews=True)
        # Keep only the name-independent part of the current sidebar. Resolving
        # Contacts can then skip scanning the entire message history a second time.
        self.summaries = [{key: chat[key] for key in ("id", "count", "first", "last", "preview")}
                          for chat in chats]
        return self.add_portraits(chats)

    def open_library(self, action, data):
        self.close()
        if action == "sample":
            self.sample = tempfile.TemporaryDirectory()
            path = Path(self.sample.name) / "fictional.db"
            demo.make(path)
            source = Source(path, demo=True)
        else:
            # Only the native picker can provide alternate paths. The primary
            # command never consults a path from the page or a previous session.
            path = DEFAULT.parent if action == "open" else Path(data["path"])
            if not path.is_absolute():
                raise ValueError("An absolute path is required")
            folder = path.resolve() if action != "database" or path.is_dir() else None
            source = Source(folder / "chat.db" if folder else path, allow_media=False)
            if folder and source.path.parent != folder:
                raise ValueError("The database must be in the selected folder")
            if not stat.S_ISREG(source.path.stat().st_mode):
                raise UnsupportedLibrary("Expected a regular database file")
            # stat() can succeed even when privacy controls block an actual read.
            # Preserve the OS error before SQLite translates it into a generic one.
            with source.path.open("rb"):
                pass
            if folder:
                source.root = available_attachments(folder)
        with source.open() as reader:
            chats = self.sidebar(reader)
        if not chats:
            raise EmptyLibrary()
        self.source = source
        return {"chats": chats, "demo": source.demo, "media": source.root is not None}

    def request(self, action, data):
        if action == "close":
            self.close()
            return True
        if action in ("open", "database", "authorize", "sample"):
            return self.open_library(action, data)

        source = self.source
        if source is None:
            raise ValueError("No open conversation library")
        if action == "allowAttachments":
            expected = source.path.parent / "Attachments"
            if source.demo or Path(data["path"]).resolve() != expected:
                raise ValueError("Choose this library’s Attachments folder")
            root = available_attachments(source.path.parent)
            if root is None:
                raise PermissionError("Attachments unavailable")
            source.root = root
            return True
        if action in ("imageLocation", "videoLocation"):
            # Private native request. A missing path can represent a cloud
            # placeholder, but it must still be inside the selected media root.
            if source.root is None:
                if source.path != DEFAULT:
                    return {"state": "folder"}
                try:
                    (source.path.parent / "Attachments").stat()
                except FileNotFoundError:
                    return {"state": "missing"}
                except OSError:
                    pass
                return {"state": "folder"}
            with source.open() as reader:
                file = reader.get_file(int(data["id"]), require_local=False)
            if not file:
                return {"state": "missing"}
            if file.suffix.lower() not in (VIDEOS if action == "videoLocation" else PHOTOS):
                return {"state": "unsupported"}
            return {"path": str(file)}
        if action == "contacts":
            if source.demo:
                raise ValueError("Contacts are disabled for sample data")
            # The Mac window supplies these over stdin. Never return the directory
            # to WebKit. Only resolved labels on participants and senders leave here.
            matches = contact_matches(data["cards"])
            names = {key: pair[0] for key, pair in matches.items()}
            with source.open() as reader:
                reader.names = names
                details = reader.chat_details()
            chats = [dict(row, **details[row["id"]]) for row in self.summaries if row["id"] in details]
            if not chats:
                raise EmptyLibrary()
            source.names = names
            self.portraits = {key: pair[1] for key, pair in matches.items() if pair[1]}
            return self.add_portraits(chats)
        if action == "preview":
            result = service.preview(source, data["id"])
            if not result:
                raise ValueError("Preview unavailable")
            path, mime = result
            return dict(mime=mime, bytes=base64.b64encode(path.read_bytes()).decode("ascii"))
        if action in ("exportMedia", "mediaNext"):
            if action == "exportMedia":
                # Swift replaces any page-supplied destination with the confirmed folder.
                self.media_export = None
                with source.open(include_names=False) as reader:
                    files = gallery_media.plan(reader, data)
                self.media_export = gallery_media.FolderExport(source, Path(data["destination"]), files)
            if self.media_export is None:
                raise ValueError("No active media export")
            result = self.media_export.step(stop=action == "mediaNext" and data.get("stop") is True)
            if result["done"]:
                self.media_export = None
            return result
        if action == "export":
            # Only Swift can supply the destination, from a confirmed NSSavePanel.
            dest = Path(data["destination"])
            fmt = data["format"]
            bulk, media = data["id"] == "all", data.get("media") is True
            if media and source.root is None:
                raise ValueError("No attachment folder selected")
            if fmt not in export.FORMATS or not dest.is_absolute():
                raise ValueError("Invalid export")
            low, high = export.bounds(data.get("start"), data.get("end"))
            with source.open(include_names=data.get("names") is True) as reader:
                chats = reader.chats()
                if not bulk:
                    chats = [c for c in chats if c["id"] == int(data["id"])]
                if not chats:
                    raise ValueError("Chat unavailable")
                export.write_file(reader, chats, fmt, dest, low, high, media, bulk)
            return True
        with source.open() as reader:
            if action == "chats":
                return self.sidebar(reader)
            return service.query(reader, action, data)


def run():
    os.umask(0o077)
    session = Session()
    try:
        for line in sys.stdin.buffer:
            action = None
            try:
                request = json.loads(line)
                action = request["action"]
                reply = {"value": session.request(action, request["data"])}
            except EmptyLibrary:
                reply = {"error": "There are no local conversations in this library yet."}
            except FileExistsError:
                reply = {"error": "That file already exists. Choose a new filename."}
            except (sqlite3.Error, OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
                if action in ("open", "database", "authorize"):
                    reply = library_error(action, exc)
                elif action in ("exportMedia", "mediaNext"):
                    session.media_export = None
                    reply = {"error": "Couldn’t save media. Choose a writable folder outside Attachments."}
                elif action == "export":
                    reply = {"error": "Couldn’t save the export. Check the dates, folder permissions and free space."}
                else:
                    reply = {"error": "Couldn’t read the requested data. Try refreshing the conversation."}
            payload = json.dumps(reply, ensure_ascii=False, separators=(",", ":")).encode()
            sys.stdout.buffer.write(payload + b"\n")
            sys.stdout.buffer.flush()
            if action == "close" or (session.source is None and "error" in reply):
                break
    finally:
        session.close()
