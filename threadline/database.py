"""Schema-adaptive, read-only access to the local Messages database."""
import contextlib
import datetime as dt
import plistlib
import re
import sqlite3
from pathlib import Path

APPLE = 978307200
# Use one unit for date comparisons, preserving the nanoseconds that distinguish
# simultaneous shares. The thresholds match millis() for older Messages archives.
MEDIA_DATE_NS = """CASE WHEN abs(m.date)>10000000000000000 THEN m.date
                       WHEN abs(m.date)>10000000000000 THEN m.date*1000
                       WHEN abs(m.date)>10000000000 THEN m.date*1000000
                       ELSE coalesce(m.date,0)*1000000000 END"""
DEFAULT = Path.home() / "Library/Messages/chat.db"
TAPS = ["Loved", "Liked", "Disliked", "Laughed at", "Emphasized", "Questioned",
        "Reacted to", "Added a sticker to"]
PHOTOS = {".png":"image/png", ".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".webp":"image/webp",
          ".gif":"image/gif", ".heic":"image/heic", ".heif":"image/heif", ".avif":"image/avif"}
VIDEOS = {".mov":"video/quicktime", ".mp4":"video/mp4", ".m4v":"video/x-m4v",
          ".3gp":"video/3gpp", ".webm":"video/webm"}
# A cloud-only attachment can have a type identifier before it has a filename.
MEDIA_TYPES = {
    "public.jpeg": "image/jpeg", "public.png": "image/png", "public.heic": "image/heic",
    "public.heif": "image/heif", "org.webmproject.webp": "image/webp", "public.avif": "image/avif",
    "com.compuserve.gif": "image/gif", "com.apple.quicktime-movie": "video/quicktime",
    "public.mpeg-4": "video/mp4", "com.apple.m4v-video": "video/x-m4v", "public.3gpp": "video/3gpp",
    "org.webmproject.webm": "video/webm",
}


def attachment_info(aid, filename, title, mime, size, uti):
    if not mime or mime == "application/octet-stream":
        mime = MEDIA_TYPES.get(uti, mime)
    suffix = Path(filename or title or "").suffix.lower()
    form = PHOTOS.get(suffix) or VIDEOS.get(suffix) or mime or ""
    kind = "photo" if form in PHOTOS.values() else "video" if form in VIDEOS.values() else None
    fallback = kind.title() if kind else f"File {aid}"
    return dict(id=aid, name=Path(title or filename or fallback).name, mime=mime or "", size=size or 0), kind


def millis(value):
    """Apple epoch, accepting seconds, milliseconds, microseconds or nanoseconds."""
    raw = int(value or 0)
    a = abs(raw)
    ms = (raw // 1000000 if a > 10**16 else raw // 1000 if a > 10**13
          else raw if a > 10**10 else raw * 1000)
    return ms + APPLE * 1000


def stamp(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).astimezone().isoformat(timespec="milliseconds")


def body(blob):
    """Read only the root string. Never instantiate classes from message archives."""
    if not isinstance(blob, bytes) or not blob:
        return ""
    if blob.startswith(b"bplist"):
        try:
            data = plistlib.loads(blob)
            objects = data["$objects"]
            value = data["$top"]["root"]
            for _ in range(8):
                if isinstance(value, str):
                    return value
                if isinstance(value, plistlib.UID):
                    value = objects[value.data]
                elif isinstance(value, dict):
                    value = value.get("NSString", value.get("NS.string"))
                else:
                    break
        except (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError):
            pass
        return ""
    tag = blob.find(b"NSString", 0, 1024)
    if tag < 0:
        return ""
    pos = blob.find(b"\x01+", tag+8, tag+48)
    if pos < 0 or pos + 2 >= len(blob):
        return ""
    n = blob[pos+2]
    start = pos + 3
    width = {0x81: 2, 0x82: 4, 0x87: 8}.get(n, 0)
    if width:
        n = int.from_bytes(blob[start:start+width], "little")
        start += width
    if start+n > len(blob):
        return ""
    try:
        return blob[start:start+n].decode("utf-8")
    except UnicodeError:
        return ""


def message_text(row):
    text = (row["text"] or "").replace("\ufffc", "").strip("\x00")
    if not text.strip():
        text = body(row["attributedBody"]).replace("\ufffc", "").strip("\x00")
    return text


def phone_key(value):
    value = re.sub(r"(?i)^(tel|mailto):", "", value.strip())
    if re.fullmatch(r"[\s\d()+.\-\u2010-\u2015]+", value):
        digits = re.sub(r"\D", "", value)
        if len(digits) == 11 and digits.startswith("1"):
            return digits[1:]
        # Don't fold e.g. +44 numbers into unrelated domestic numbers.
        return ("+" if value.startswith("+") and digits else "") + digits
    return value.casefold()


def contact_matches(cards):
    """A name and its optional session portrait must match the same unique card."""
    matches = {}
    for card in cards:
        name = card["name"].strip()
        if not name:
            continue
        for key in {phone_key(value) for value in card["handles"]}:
            if key:
                matches[key] = (name, card.get("portrait")) if key not in matches else None
    return {key: match for key, match in matches.items() if match}


def contact_index(cards):
    return {key: match[0] for key, match in contact_matches(cards).items()}


def load_names(path):
    """Optional Contacts vCard export or an identifier-to-name JSON object."""
    import json
    if not path:
        return {}
    raw = Path(path).expanduser().read_text(encoding="utf-8-sig")
    if raw.lstrip().startswith("{"):
        return {phone_key(str(k)): str(v) for k, v in json.loads(raw).items()}
    names = {}
    for card in re.split("(?i)BEGIN:VCARD", re.sub(r"\n[ \t]", "", raw)):
        name, ids = "", []
        for line in card.splitlines():
            key, _, value = line.partition(":")
            kind = key.split(";")[0].split(".")[-1].upper()
            if kind == "FN":
                name = value.replace(r"\,", ",").strip()
            elif kind in ("TEL", "EMAIL"):
                ids.append(phone_key(re.sub(r"(?i)^(tel|mailto):", "", value.strip())))
        if name:
            names.update({i: name for i in ids if i})
    return names


class Source:
    def __init__(self, path=DEFAULT, contacts=None, attachments=None, demo=False, *, allow_media=True):
        self.path = Path(path).expanduser().resolve()
        root = Path(attachments or self.path.parent / "Attachments")
        self.root = root.expanduser().resolve() if allow_media else None
        self.names = load_names(contacts)
        self.demo = demo

    @contextlib.contextmanager
    def open(self, *, include_names=True):
        # No immutable=1: it would miss uncheckpointed changes in an active WAL.
        with contextlib.closing(sqlite3.connect(self.path.as_uri()+"?mode=ro", uri=True, timeout=4)) as db:
            db.row_factory = sqlite3.Row
            db.text_factory = lambda b: b.decode("utf-8", "replace")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("BEGIN")
            yield Reader(db, self, self.names if include_names else {})

    def media_path(self, filename, *, require_local=True):
        if not filename or self.root is None:
            return None
        prefix = "~/Library/Messages/Attachments/"
        try:
            file = (self.root / filename[len(prefix):] if filename.startswith(prefix)
                    else Path(filename) if Path(filename).is_absolute() else self.root / filename).resolve()
            file.relative_to(self.root)
            if not require_local or file.is_file():
                return file
        except (OSError, ValueError, RuntimeError):
            pass
        return None


class UnsupportedLibrary(ValueError):
    """A readable SQLite file without the required Messages tables."""


class Reader:
    def __init__(self, db, source, names):
        self.db, self.source, self.names = db, source, names
        tables = ["chat", "message", "chat_message_join", "handle", "chat_handle_join",
                  "attachment", "message_attachment_join"]
        self.cols = {t: {r[1].lower() for r in db.execute("pragma table_info("+t+")")} for t in tables}
        if not ({"date", "is_from_me"} <= self.cols["message"] and self.cols["chat"] and
                {"chat_id", "message_id"} <= self.cols["chat_message_join"]):
            raise UnsupportedLibrary("Unsupported database. Choose a macOS Messages chat.db.")
        self.files = bool("filename" in self.cols["attachment"] and self.cols["message_attachment_join"])
        self.handles = bool("id" in self.cols["handle"] and "handle_id" in self.cols["message"])
        self.has_join_date = "message_date" in self.cols["chat_message_join"]

    def col(self, alias, table, name, fallback="NULL"):
        return (alias+"."+name if name.lower() in self.cols[table] else fallback)+" AS "+name

    def name(self, value):
        return self.names.get(phone_key(value), value) if value else ""

    def chat_details(self):
        members = {}
        if self.handles and self.cols["chat_handle_join"]:
            for cid, val in self.db.execute("""SELECT j.chat_id,h.id FROM chat_handle_join j
                                             JOIN handle h ON h.ROWID=j.handle_id"""):
                if val:
                    members.setdefault(cid, []).append(val)
        info = {}
        cols = ",".join(self.col("c", "chat", x) for x in ("display_name","chat_identifier","service_name"))
        for cid, label, handle, service in self.db.execute(f"SELECT c.ROWID,{cols} FROM chat c"):
            ids = list(dict.fromkeys(members.get(cid, [])))
            participants = [{"handle": value, "name": self.name(value)} for value in ids]
            people = [person["name"] for person in participants]
            title = (label or "").strip() or ", ".join(people) or self.name(handle) or f"Chat {cid}"
            info[cid] = dict(id=cid, title=title, identifier=handle or "", members=ids,
                             participants=participants, service=service or "Messages", group=len(ids)>1)
        return info

    def chats(self, *, previews=False):
        info = self.chat_details()
        field = "j.message_date" if self.has_join_date else "m.date"
        join = "" if self.has_join_date else " JOIN message m ON m.ROWID=j.message_id"
        stats = f"""SELECT j.chat_id, count(*) AS total, min({field}) AS first, max({field}) AS last
                    FROM chat_message_join j {join} GROUP BY j.chat_id"""
        if previews:
            # Break ties exactly as index() does, then decode just the last message
            # per chat. The CLI and export paths never request sidebar previews.
            cols = ",".join(self.col("p", "message", x) for x in
                            ("text", "attributedBody", "date_retracted", "subject", "cache_has_attachments"))
            stats = f"""WITH stats AS ({stats}), latest AS (
                SELECT j.chat_id, max(j.message_id) AS mid FROM chat_message_join j {join}
                JOIN stats s ON s.chat_id=j.chat_id AND {field}=s.last GROUP BY j.chat_id
            )
            SELECT s.*, {cols} FROM stats s LEFT JOIN latest l ON l.chat_id=s.chat_id
            LEFT JOIN message p ON p.ROWID=l.mid"""
        result = []
        for row in self.db.execute(stats):
            cid = row["chat_id"]
            if cid not in info:
                continue
            chat = dict(info[cid], count=row["total"], first=millis(row["first"]), last=millis(row["last"]))
            if previews:
                if row["date_retracted"]:
                    preview = "Message unsent"
                else:
                    preview = row["subject"] or message_text(row) or (
                        "Attachment" if row["cache_has_attachments"] else "Message")
                chat["preview"] = " ".join(preview[:240].split())
            result.append(chat)
        result.sort(key=lambda x: -x["last"])
        return result

    def search(self, query, before=None):
        """Scan a bounded slice so navigation can run between search requests."""
        if not isinstance(query, str) or not 0 < len(query.strip()) <= 512:
            raise ValueError("Enter a search term")
        needle = query.strip().casefold()
        columns = ",".join(self.col("m", "message", key) for key in
                           ("text", "subject", "attributedBody", "date_retracted", "handle_id"))
        # Messages synced out of order can have high ROWIDs and old dates.
        # Seek by (date, ROWID) and pass nanoseconds as text through JavaScript.
        base = f"SELECT m.ROWID AS mid, m.date, m.is_from_me, {columns} FROM message m"
        sql, args = base, ()
        if before is not None:
            if not isinstance(before, list) or len(before) != 2 or type(before[1]) is not int:
                raise ValueError("Invalid search cursor")
            date, mid = before
            if date is None:
                sql += " WHERE m.date IS NULL AND m.ROWID < ?"
                args = (mid,)
            else:
                # The second range keeps undated rows reachable without forcing
                # a full scan on databases with a date index.
                sql += f" WHERE (m.date,m.ROWID) < (?,?) UNION ALL {base} WHERE m.date IS NULL"
                args = (int(date), mid)
        limit = 5000
        rows = self.db.execute(sql + " ORDER BY date DESC, mid DESC LIMIT ?", (*args, limit))
        matches = {}
        cursor = None
        for scanned, row in enumerate(rows, 1):
            mid = row["mid"]
            if scanned == limit:
                cursor = row
            if row["date_retracted"]:
                continue
            for text in (row["subject"] or "", message_text(row)):
                pos = text.casefold().find(needle)
                if pos >= 0:
                    start, end = max(0, pos - 25), pos + len(needle) + 82
                    snippet = ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")
                    matches[mid] = (row["date"], row["is_from_me"], row["handle_id"], snippet)
                    break
            if len(matches) == 32:
                cursor = row
                break
        if cursor is not None:
            date = cursor["date"]
            cursor = [str(date) if date is not None else None, cursor["mid"]]
        if not matches:
            return {"hits": [], "before": cursor}

        # Chat membership comes from the join table, never from a contact name.
        marks = ",".join("?" for _ in matches)
        links = self.db.execute(f"""SELECT DISTINCT j.message_id, j.chat_id FROM chat_message_join j
            JOIN chat c ON c.ROWID=j.chat_id WHERE j.message_id IN ({marks})
            ORDER BY j.chat_id""", tuple(matches))
        chats = {}
        for mid, cid in links:
            chats.setdefault(mid, []).append(cid)
        handles = {}
        if self.handles:
            handles = dict(self.db.execute(f"SELECT ROWID, id FROM handle WHERE ROWID IN ({marks})",
                                           [entry[2] for entry in matches.values()]))
        hits = []
        for mid, (date, me, handle, snippet) in matches.items():
            for cid in chats.get(mid, ()):
                hits.append(dict(id=mid, chat=cid, time=millis(date), text=snippet,
                                 author="You" if me else self.name(handles.get(handle)) or ""))
        return {"hits": hits, "before": cursor}

    def index(self, cid):
        if self.has_join_date:
            query = """SELECT message_id, message_date FROM chat_message_join
                       WHERE chat_id=? ORDER BY message_date,message_id"""
        else:
            query = """SELECT j.message_id, m.date FROM chat_message_join j
                       JOIN message m ON m.ROWID=j.message_id WHERE j.chat_id=? ORDER BY m.date,m.ROWID"""
        rows = [[mid, millis(date)] for mid,date in self.db.execute(query, (cid,))]
        if self.has_join_date and any(item[1] == APPLE*1000 for item in rows):
            rows = [[mid, millis(date)] for mid, date in self.db.execute("""
                SELECT m.ROWID,m.date FROM chat_message_join j JOIN message m ON m.ROWID=j.message_id
                WHERE j.chat_id=?""", (cid,))]
        rows.sort(key=lambda x: (x[1], x[0]))
        return rows

    def attachments(self, ids, *, include_kind=False):
        result = {}
        if not ids or not self.files:
            return result
        fields = ",".join(self.col("a","attachment",x) for x in ("transfer_name","mime_type","total_bytes","uti"))
        query = f"""SELECT j.message_id,a.ROWID,a.filename,{fields}
                 FROM message_attachment_join j JOIN attachment a ON a.ROWID=j.attachment_id
                 WHERE j.message_id IN ({','.join('?' for _ in ids)}) ORDER BY j.message_id,a.ROWID"""
        for mid, aid, filename, title, mime, size, uti in self.db.execute(query, ids):
            file, kind = attachment_info(aid, filename, title, mime, size, uti)
            if include_kind and kind:
                file["kind"] = kind
            result.setdefault(mid, []).append(dict(file, _path=filename))
        return result

    def gallery(self, chat, kind="all", before=None, **filters):
        """One item per share. Never send filenames with paths to the viewer."""
        rows = self.media_rows(chat, kind, before, paged=True, **filters)
        items, cursor = [], None
        for scanned, (item, key, _) in enumerate(rows, 1):
            if item:
                items.append(item)
            if len(items) == 72 or scanned == 2000:
                cursor = [*map(str, key[:-3]), *key[-3:]]
                break
        return {"items": items, "before": cursor}

    def media_rows(self, chat, kind="all", before=None, *, sort="newest", direction="all",
                   low=None, high=None, paged=False):
        """Share the gallery predicates with a single, unpaged export scan.

        Each row carries its private attachment path separately. Yield a key
        even for skipped formats so paged callers can resume a sparse scan.
        """
        if type(chat) is int:
            chat = [chat]
        if chat != "all" and (not isinstance(chat, list) or (paged and len(chat) > 500)
                              or any(type(c) is not int for c in chat)):
            raise ValueError("Invalid conversation selection")
        if kind not in ("all", "photo", "video"):
            raise ValueError("Invalid media filter")
        if sort not in ("newest", "oldest", "largest", "smallest"):
            raise ValueError("Invalid media sort")
        if direction not in ("all", "sent", "received"):
            raise ValueError("Invalid media direction")
        if not self.files or not chat:
            return
        conditions, args = [], []
        # A broad people search can exceed SQLite's host parameter limit.
        allowed = set(chat) if chat != "all" and len(chat) > 500 else None
        if chat != "all" and allowed is None:
            conditions.append("j.chat_id IN (" + ",".join("?" for _ in chat) + ")")
            args.extend(chat)
        if direction != "all":
            conditions.append("coalesce(m.is_from_me,0)=?")
            args.append(int(direction == "sent"))
        for bound, op in ((low, ">="), (high, "<")):
            if bound is not None:
                conditions.append(f"({MEDIA_DATE_NS}) {op} ?")
                args.append((bound - APPLE * 1000) * 1000000)
        if "date_retracted" in self.cols["message"]:
            conditions.append("coalesce(m.date_retracted,0)=0")
        for flag in ("is_sticker", "hide_attachment"):
            if flag in self.cols["attachment"]:
                conditions.append(f"coalesce(a.{flag},0)=0")
        # A share is unique by message, attachment and conversation. Seek using
        # the entire ordered tuple, including ties across pages. Pass 64-bit
        # keys through JavaScript as strings to preserve their exact values.
        ascending = sort in ("oldest", "smallest")
        keys = [MEDIA_DATE_NS, "m.ROWID", "a.ROWID", "j.chat_id"]
        if sort in ("largest", "smallest"):
            size = "a.total_bytes" if "total_bytes" in self.cols["attachment"] else "NULL"
            unknown = 9223372036854775807 if ascending else 0
            keys.insert(0, f"CASE WHEN {size}>0 THEN {size} ELSE {unknown} END")
        order = ",".join(keys)
        ordering = ",".join(f"{i} {'ASC' if ascending else 'DESC'}" for i in range(1, len(keys)+1))
        if before is not None:
            if (not isinstance(before, list) or len(before) != len(keys)
                    or any(not isinstance(v, str) for v in before[:-3])
                    or any(type(v) is not int for v in before[-3:])):
                raise ValueError("Invalid media cursor")
            marks = ",".join("?" for _ in keys)
            conditions.append(f"({order}) {'>' if ascending else '<'} ({marks})")
            args.extend(map(int, before))
        fields = ",".join(self.col("a","attachment",k) for k in ("transfer_name","mime_type","total_bytes","uti"))
        sender = "h.id" if self.handles else "NULL"
        join = "LEFT JOIN handle h ON h.ROWID=m.handle_id" if self.handles else ""
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        limit = "LIMIT 2000" if paged else ""
        rows = self.db.execute(f"""SELECT DISTINCT {order}, m.is_from_me, {sender}, a.filename, {fields}
            FROM message_attachment_join ma
            JOIN attachment a ON a.ROWID=ma.attachment_id
            JOIN message m ON m.ROWID=ma.message_id
            JOIN chat_message_join j ON j.message_id=m.ROWID
            JOIN chat c ON c.ROWID=j.chat_id {join} {where}
            ORDER BY {ordering} {limit}""", args)
        for row in rows:
            key = row[:len(keys)]
            date, mid, aid, cid = key[-4:]
            if allowed is not None and cid not in allowed:
                continue
            me, handle, *metadata = row[len(keys):]
            file, category = attachment_info(aid, *metadata)
            item = None
            if category and kind in ("all", category):
                item = dict(file, kind=category, chat=cid, message=mid, time=date//1000000 + APPLE*1000,
                            me=bool(me), handle=None if me else handle, author="You" if me else self.name(handle))
            yield item, key, metadata[0]

    def get_file(self, aid, *, require_local=True):
        if self.files:
            row = self.db.execute("SELECT filename FROM attachment WHERE ROWID=?", (aid,)).fetchone()
            if row:
                return self.source.media_path(row[0], require_local=require_local)
        return None

    def batch(self, cid, ids, private=False, *, include_kind=False):
        if not ids:
            return []
        if len(ids) > 500:
            raise ValueError("Request exceeds 500 records")
        cols = ",".join(self.col("m","message",name) for name in (
            "guid","text","attributedBody","associated_message_type","associated_message_guid",
            "thread_originator_guid","date_edited","date_retracted","service","subject",
            "item_type","associated_message_emoji"))
        who = "h.id" if self.handles else "NULL"
        join = "LEFT JOIN handle h ON h.ROWID=m.handle_id" if self.handles else ""
        marks = ",".join("?" for _ in ids)
        sql = f"""SELECT m.ROWID AS mid,m.date,m.is_from_me,{who} AS sender,{cols}
                  FROM message m {join} WHERE m.ROWID IN ({marks})
                  AND EXISTS (SELECT 1 FROM chat_message_join j
                              WHERE j.message_id=m.ROWID AND j.chat_id=?)"""
        messages = {}
        files = self.attachments(ids, include_kind=include_kind)
        for r in self.db.execute(sql, [*ids, cid]):
            mid = r["mid"]
            media = files.get(mid, [])
            if not private:
                for item in media:
                    item.pop("_path")
            text = message_text(r)
            kind = "message"
            tap = int(r["associated_message_type"] or 0)
            if r["date_retracted"]:
                kind, text, media = "unsent", "[Message unsent]", []
            elif 2000 <= tap < 2008 or 3000 <= tap < 3008:
                kind = "reaction"
                text = text or (("Removed reaction · " if tap >= 3000 else "") +
                                (r["associated_message_emoji"] or TAPS[tap % 1000]))
            elif r["item_type"]:
                kind = "event"
                text = text or "[Conversation event]"
            elif not text.strip() and not media and not r["subject"]:
                kind, text = "unavailable", "[Text unavailable]"
            me = bool(r["is_from_me"])
            messages[mid] = dict(id=mid, guid=r["guid"], time=millis(r["date"]), me=me,
                author="You" if me else self.name(r["sender"]) or "Other", handle=None if me else r["sender"],
                text=text, subject=r["subject"], files=media, kind=kind, service=r["service"],
                edited=bool(r["date_edited"]), reply=r["thread_originator_guid"],
                associated=r["associated_message_guid"], reaction=tap or None)
        return [messages[mid] for mid in ids if mid in messages]

    def messages(self, cid, start=None, end=None, private=False):
        ids = [mid for mid, date in self.index(cid)
               if (start is None or date >= start) and (end is None or date < end)]
        for i in range(0, len(ids), 400):
            yield from self.batch(cid, ids[i:i+400], private=private)
