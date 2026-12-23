"""Stream an entire conversation from one SQLite snapshot, independently of the UI."""
import csv
import datetime as dt
import html
import io
import json
import re
import zipfile
from pathlib import Path
from .database import stamp

FORMATS = ["html", "txt", "json", "jsonl", "csv"]
ESC = html.escape


def bounds(start="", end=""):
    def parse(day, plus):
        if not day:
            return None
        date = dt.date.fromisoformat(day) + dt.timedelta(days=plus)
        return int(dt.datetime.combine(date, dt.time.min).timestamp()*1000)
    low, high = parse(start, 0), parse(end, 1)
    if low is not None and high is not None and low >= high:
        raise ValueError("The start date must be on or before the end date.")
    return low, high


def safe(value, fallback="thread"):
    base = re.sub(r"[^\w. -]", "_", str(value)).strip(". ")[:90]
    return base or fallback


def cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "-", "+", "@")):
        return "'" + value
    return value


def archive_file(item, source, zf, folder, copied):
    path = source.media_path(item.pop("_path", None))
    if path is None:
        item["status"] = "missing"
        return
    # A .bin extension for unknown or executable content. Never extract into the source.
    key = item["id"]
    if key in copied:
        item.update(copied[key])
        return
    suffix = path.suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".tiff",
                      ".pdf", ".mp3", ".wav", ".mp4", ".mov", ".caf", ".m4a", ".txt", ".aac"}:
        suffix = ".bin"
    rel = f"media/{key}{suffix}"
    try:
        with path.open("rb") as src, zf.open(folder+rel, "w", force_zip64=True) as dest:
            while True:
                block = src.read(1024*1024)
                if not block:
                    break
                dest.write(block)
    except (PermissionError, FileNotFoundError):
        item["status"] = "missing"
        return
    copied[key] = dict(status="copied", file=rel)
    item.update(copied[key])


def transcript(reader, chat, fmt, low, high, zf=None, folder=""):
    title = chat["title"]
    if fmt not in FORMATS:
        raise ValueError("Unsupported output format")
    if fmt == "json":
        yield "[\n"
    elif fmt == "html":
        yield """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';img-src 'self'">
<title>""" + ESC(title) + """</title><style>
body{margin:3rem auto;padding:0 5%;max-width:48rem;color:#222338;font:16px/1.55 system-ui;overflow-wrap:anywhere}
article{padding:1rem 0;border-top:1px solid #e6e5ed;break-inside:avoid}p{white-space:pre-wrap;margin:.3rem 0}
time,small{font-size:.78rem;color:#56576b}b,a{color:#5641b1}time{margin-left:.65rem}
a{display:block}img{display:block;max-width:100%;max-height:24rem;border-radius:10px}
</style><body><small>THREADLINE / TRANSCRIPT</small><h1>""" + ESC(title) + "</h1>\n"
    elif fmt == "txt":
        yield title + "\n\n"
    elif fmt == "csv":
        buf = io.StringIO(newline="")
        writer = csv.writer(buf)
        fields = "chat_id chat_title id guid timestamp author handle service kind subject text edited reply associated reaction files".split()
        writer.writerow(fields)
        yield buf.getvalue()
    copied, count = {}, 0
    for msg in reader.messages(chat["id"], low, high, private=zf is not None):
        msg.update(timestamp=stamp(msg["time"]), chat_id=chat["id"], chat_title=title)
        if zf is not None:
            for item in msg["files"]:
                archive_file(item, reader.source, zf, folder, copied)
        if fmt in ("json","jsonl"):
            yield (",\n" if count and fmt=="json" else "") + json.dumps(msg, ensure_ascii=False) + ("\n" if fmt=="jsonl" else "")
        elif fmt == "csv":
            buf.seek(0)
            buf.truncate()
            msg["files"] = json.dumps(msg["files"], ensure_ascii=False)
            writer.writerow([cell(msg[k]) for k in fields])
            yield buf.getvalue()
        else:
            text = ((msg["subject"]+"\n") if msg["subject"] else "") + msg["text"]
            meta = (" · Edited" if msg["edited"] else "") + (" · Reply" if msg["reply"] else "")
            if msg["kind"] == "reaction":
                meta += " · Reaction"
            if fmt == "txt":
                yield f'[{msg["timestamp"]}] {msg["author"]}{meta}\n{text}\n'
            else:
                yield f'<article><b>{ESC(msg["author"])}</b><time>{msg["timestamp"]}{meta}</time><p>{ESC(text)}</p>'
            for f in msg["files"]:
                label = f["name"] + (" (unavailable)" if f.get("status")=="missing" else "")
                rel = f.get("file")
                if fmt=="txt":
                    yield f'[{label}]' + (" "+rel if rel else "") + "\n"
                elif rel:
                    thumb = f'<img loading="lazy" src="{rel}" alt="">' if Path(rel).suffix in (".jpg",".jpeg",".png",".gif",".webp") else ""
                    yield f'<a href="{rel}">{ESC(label)}{thumb}</a>'
                else:
                    yield f'<div>{ESC(label)}</div>'
            yield "\n" if fmt=="txt" else "</article>\n"
        count += 1
    if fmt == "json":
        yield "\n]\n"
    elif fmt == "html":
        yield f"<small>{count:,} records</small></body></html>\n"


def write(reader, chats, fmt, out, low=None, high=None, media=False, bulk=False):
    if not media and not bulk:
        for block in transcript(reader, chats[0], fmt, low, high):
            out.write(block.encode())
        return
    # Spooled per-thread text keeps RAM bounded when a ZIP also contains nested media.
    import tempfile
    import shutil
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2) as archive:
        for chat in chats:
            folder = f'{chat["id"]}-{safe(chat["title"])}/' if bulk else ""
            with tempfile.SpooledTemporaryFile(max_size=4*1024*1024) as tmp:
                for block in transcript(reader, chat, fmt, low, high, archive if media else None, folder):
                    tmp.write(block.encode())
                tmp.seek(0)
                with archive.open(folder+"transcript."+fmt, "w", force_zip64=True) as target:
                    shutil.copyfileobj(tmp, target)


def write_file(reader, chats, fmt, dest, low, high, media, bulk):
    """Create a private file exclusively. Remove it if the export fails."""
    with dest.open("xb") as out:
        try:
            write(reader, chats, fmt, out, low, high, media, bulk)
            out.flush()
        except BaseException:
            dest.unlink(missing_ok=True)
            raise
