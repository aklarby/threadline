"""Read operations shared by the browser and the Mac window."""

from .database import PHOTOS, VIDEOS
from .media import gallery_filters


def query(reader, action, data):
    if action == "chats":
        return reader.chats(previews=True)
    if action == "search":
        return reader.search(data["query"], data.get("before"))
    if action == "gallery":
        return reader.gallery(**gallery_filters(data), before=data.get("before"))
    if action == "index":
        return reader.index(int(data["id"]))
    if action == "read":
        ids = data["ids"]
        if not isinstance(ids, list) or any(type(i) is not int for i in ids):
            raise ValueError("Invalid message IDs")
        return reader.batch(int(data["id"]), ids, include_kind=True)
    raise ValueError("Unknown read operation")


def preview(source, aid, *, video=False):
    with source.open() as reader:
        file = reader.get_file(int(aid))
    formats = VIDEOS if video else PHOTOS
    if not file or file.suffix.lower() not in formats or file.stat().st_size > (256 if video else 32)*1024*1024:
        return None
    return file, formats[file.suffix.lower()]
