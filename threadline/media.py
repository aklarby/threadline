"""Export original, local gallery media, without transcripts or contact details."""
import shutil
import stat
import sys
import time
import zipfile
from pathlib import Path

from .database import PHOTOS, VIDEOS
from .export import bounds, safe


def gallery_filters(data):
    low, high = bounds(data.get("start"), data.get("end"))
    return dict(chat=data["chat"], kind=data.get("kind", "all"), sort=data.get("sort", "newest"),
                direction=data.get("direction", "all"), low=low, high=high)


def plan(reader, data):
    """Resolve stable share keys in one read transaction, independent of the UI cursor."""
    selected = None
    if data.get("mode") == "selected":
        keys = data.get("selection")
        if not isinstance(keys, list) or not keys:
            raise ValueError("Select at least one item")
        selected = set()
        for key in keys:
            if not isinstance(key, list) or len(key) != 3 or any(type(i) is not int for i in key):
                raise ValueError("Invalid share")
            selected.add(tuple(key))
    elif data.get("mode") != "matches" or "selection" in data:
        raise ValueError("Invalid media export")
    files = []
    for item, _, filename in reader.media_rows(**gallery_filters(data)):
        if not item:
            continue
        if selected is not None:
            key = (item["chat"], item["message"], item["id"])
            if key not in selected:
                continue
            selected.remove(key)
        files.append((filename, item["name"]))
        if selected is not None and not selected:
            break
    # A selected message may have disappeared since the gallery opened.
    if selected:
        files.extend([(None, "")] * len(selected))
    return files


def open_original(source, filename):
    try:
        path = source.media_path(filename, require_local=False)
        if path is None or (path.suffix.lower() not in PHOTOS and path.suffix.lower() not in VIDEOS):
            return None
        info = path.stat()
        # SF_DATALESS (Darwin sys/stat.h) marks placeholders that a read may hydrate.
        if sys.platform == "darwin" and info.st_flags & 0x40000000:
            return None
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            return None
        return path.open("rb")
    except (OSError, ValueError):
        return None


def names(title, path, counters):
    # Use the verified media extension. Transfer names never supply directories.
    stem = safe(Path(title).stem, "Media").encode()[:190].decode(errors="ignore")
    suffix = Path(path).suffix.lower()
    # Repeated names like image.jpg should not rescan thousands of earlier copies.
    key = (stem.casefold(), suffix)
    while True:
        index = counters[key] = counters.get(key, 0) + 1
        yield stem + suffix if index == 1 else f"{stem} ({index}){suffix}"


class FolderExport:
    """Keep a private manifest between short batches, without holding SQLite open."""
    def __init__(self, source, folder, files):
        if not folder.is_absolute() or not folder.is_dir() or source.root is None:
            raise ValueError("Choose an available folder")
        self.folder = folder.resolve(strict=True)
        if self.folder == source.root or source.root in self.folder.parents:
            raise ValueError("Choose a folder outside Attachments")
        self.source = source
        self.files = iter(files)
        self.counters = {}
        self.total = len(files)
        self.saved = self.skipped = 0

    def copy(self, filename, title):
        original = open_original(self.source, filename)
        if original is None:
            return False
        with original:
            for name in names(title, original.name, self.counters):
                dest = self.folder / name
                try:
                    out = dest.open("xb")
                except FileExistsError:
                    continue
                try:
                    with out:
                        shutil.copyfileobj(original, out, length=1024*1024)
                except BaseException:
                    dest.unlink(missing_ok=True)
                    raise
                return True

    def step(self, stop=False):
        deadline = time.monotonic() + 0.2
        failed = False
        if not stop:
            for filename, title in self.files:
                try:
                    if self.copy(filename, title):
                        self.saved += 1
                    else:
                        self.skipped += 1
                except OSError:
                    failed = True
                    break
                if time.monotonic() >= deadline:
                    break
        return dict(saved=self.saved, skipped=self.skipped, total=self.total, failed=failed, stopped=stop,
                    done=stop or failed or self.saved + self.skipped == self.total)


def write_zip(source, files, out):
    """Browser downloads are streamed. The browser never supplies a disk destination."""
    used, counters, skipped = set(), {}, 0
    with zipfile.ZipFile(out, "w") as archive:
        for filename, title in files:
            original = open_original(source, filename)
            if original is None:
                skipped += 1
                continue
            with original:
                name = next(n for n in names(title, original.name, counters) if n.casefold() not in used)
                used.add(name.casefold())
                with archive.open(name, "w", force_zip64=True) as dest:
                    shutil.copyfileobj(original, dest, length=1024*1024)
        if skipped:
            archive.writestr("Unavailable.txt", f"{skipped} items were unavailable locally and could not be saved.\n")
