"""The Mac reader protocol, using only a throwaway home and fabricated contacts."""
import datetime as dt
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from threadline import demo, desktop
from threadline.database import APPLE, contact_index


class DesktopTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.folder = self.home / "Library" / "Messages"
        self.folder.mkdir(parents=True)
        self.db = self.folder / "chat.db"
        (self.folder / "Attachments").mkdir()
        (self.folder / "Attachments" / "test.png").write_bytes(b"fictional")
        conn = sqlite3.connect(self.db)
        conn.executescript(demo.SCHEMA)
        conn.executescript("""
            INSERT INTO chat VALUES ('+12065550123',NULL,'iMessage'),
                ('team','Studio','iMessage'),('alex@example.com',NULL,'SMS');
            INSERT INTO handle VALUES ('+12065550123'),('alex@example.com');
            INSERT INTO chat_handle_join VALUES (1,1),(2,1),(2,2),(3,2);
            INSERT INTO message (guid,date,is_from_me,handle_id,text,date_retracted) VALUES
                ('a',700000000,0,1,'Earlier',0),('b',700000000,0,1,NULL,0),
                ('c',700000001,0,2,'Removed content',1),('d',700000002,0,2,'Hello',0);
            INSERT INTO chat_message_join VALUES
                (1,1,700000000),(1,2,700000000),(2,3,700000001),(3,4,700000002);
            INSERT INTO attachment VALUES ('test.png','test.png','image/png',9);
            INSERT INTO message_attachment_join VALUES(1,1);
        """)
        conn.execute("UPDATE message SET attributedBody=? WHERE ROWID=2", (demo.typed("Latest 🗓"),))
        conn.commit()
        conn.close()
        default = patch.object(desktop, "DEFAULT", self.db)
        default.start()
        self.addCleanup(default.stop)
        self.session = desktop.Session()
        self.addCleanup(self.session.close)
        self.call = self.session.request

    def test_one_click_and_previews(self):
        with self.assertRaises(ValueError):
            self.call("chats", {})
        result = self.call("open", {"path": "/ignored"})
        self.assertFalse(result["demo"])
        self.assertEqual(self.session.source.path, self.db)
        self.assertEqual([c["preview"] for c in result["chats"]], ["Hello", "Message unsent", "Latest 🗓"])
        self.assertNotIn("Removed content", str(result))
        self.assertEqual(self.call("index", {"id": 1})[-1][0], 2)
        self.call("close", {})
        self.assertIsNone(self.session.source)
        with self.assertRaises(ValueError):
            self.call("read", {"id": 1, "ids": [1]})

    def test_separate_file_and_folder_access(self):
        data = self.call("database", {"path": str(self.db)})
        self.assertFalse(data["media"])
        with self.assertRaises(ValueError):
            self.call("preview", {"id": 1})
        for action in ("database", "authorize"):
            data = self.call(action, {"path": str(self.folder)})
            self.assertTrue(data["media"])
            self.assertEqual(self.call("preview", {"id": 1})["mime"], "image/png")
        with self.assertRaises(FileNotFoundError):
            self.call("database", {"path": str(self.home / "missing.db")})
        self.assertIsNone(self.session.source)

    def test_photo_location_and_explicit_folder_grant(self):
        root = self.folder / "Attachments"
        self.call("database", {"path": str(self.db)})
        self.assertEqual(self.call("imageLocation", {"id": 1}), {"state": "folder"})
        with self.assertRaises(ValueError):
            self.call("allowAttachments", {"path": str(self.home)})
        self.assertTrue(self.call("allowAttachments", {"path": str(root)}))
        self.assertEqual(self.call("imageLocation", {"id": 1}), {"path": str(root / "test.png")})
        (root / "alias.jpg").symlink_to(self.home / "outside.jpg")
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                INSERT INTO attachment(filename) VALUES ('~/Library/Messages/Attachments/cloud.heic'),
                    ('alias.jpg'),('../private.jpg'),('report.pdf'),(NULL);
            """)
        self.assertEqual(self.call("imageLocation", {"id": 2}), {"path": str(root / "cloud.heic")})
        with self.assertRaises(ValueError):
            self.call("preview", {"id": 2})
        (root / "cloud.heic").write_bytes(b"fictional")
        self.assertEqual(self.call("preview", {"id": 2})["mime"], "image/heic")
        for aid in (3, 4, 6, 999):
            self.assertEqual(self.call("imageLocation", {"id": aid}), {"state": "missing"})
        self.assertEqual(self.call("imageLocation", {"id": 5}), {"state": "unsupported"})
        self.assertNotIn(str(root), str(self.call("read", {"id": 1, "ids": [1]})))

    def test_photo_before_a_filename_is_assigned(self):
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE attachment ADD COLUMN uti TEXT")
            db.execute("UPDATE attachment SET filename=NULL,transfer_name=NULL,mime_type=NULL,uti='public.heic'")
        self.call("open", {})
        photo = self.call("read", {"id": 1, "ids": [1]})[0]["files"][0]
        self.assertEqual((photo["name"], photo["mime"]), ("Photo", "image/heic"))
        self.assertEqual(self.call("imageLocation", {"id": 1}), {"state": "missing"})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE attachment SET filename='test.png'")
        self.assertEqual(self.call("preview", {"id": 1})["mime"], "image/png")

    def test_search_across_threads(self):
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE message ADD COLUMN subject TEXT")
            db.execute("UPDATE message SET subject='Shared trip' WHERE ROWID in (1,3,4)")
        self.call("open", {})
        self.call("contacts", {"cards": [{"name": "Alex", "handles": ["alex@example.com"]}]})
        hits = self.call("search", {"query": "shared TRIP"})["hits"]
        self.assertEqual([(h["chat"], h["id"]) for h in hits], [(3, 4), (1, 1)])
        self.assertEqual(hits[0]["author"], "Alex")
        self.assertEqual(self.call("search", {"query": "LATEST 🗓"})["hits"][0]["id"], 2)
        self.assertEqual(self.call("search", {"query": "removed"})["hits"], [])
        self.assertEqual(self.call("search", {"query": "earlier"})["hits"][0]["id"], 1)
        for query in ("", "  ", "a"*513, None):
            with self.assertRaises(ValueError):
                self.call("search", {"query": query})

    def test_search_advances_across_empty_pages_and_frequent_hits(self):
        with sqlite3.connect(self.db) as db:
            db.executemany("INSERT INTO message(date,is_from_me,text) VALUES(700000003,1,?)",
                           [("Earlier",)]*34 + [("Unrelated",)]*5000)
            db.execute("INSERT INTO chat_message_join SELECT 1,ROWID,date FROM message WHERE ROWID>4")
        self.call("open", {})
        first = self.call("search", {"query": "earlier"})
        self.assertEqual(first["hits"], [])
        self.assertIsNotNone(first["before"])
        page = self.call("search", {"query": "earlier", "before": first["before"]})
        end = self.call("search", {"query": "earlier", "before": page["before"]})
        self.assertIsNone(end["before"])
        self.assertEqual([h["id"] for h in page["hits"] + end["hits"]], [*range(38, 4, -1), 1])

    def test_search_orders_by_date_and_keeps_nanoseconds_and_undated_rows(self):
        stamp = 765432100000000001
        with sqlite3.connect(self.db) as db:
            dates = [stamp + 1, stamp - 1] + [stamp]*32 + [None]*33
            db.executemany("INSERT INTO message(date,is_from_me,text) VALUES(?,1,'trip')",
                           [(date,) for date in dates])
            db.execute("INSERT INTO chat_message_join SELECT 1,ROWID,date FROM message WHERE ROWID>4")
        self.call("open", {})
        first = self.call("search", {"query": "trip"})
        self.assertEqual(first["before"], [str(stamp), 8])
        middle = self.call("search", {"query": "trip", "before": first["before"]})
        self.assertIsNone(middle["before"][0])
        end = self.call("search", {"query": "trip", "before": middle["before"]})
        hits = first["hits"] + middle["hits"] + end["hits"]
        self.assertEqual([h["id"] for h in hits], [5, *range(38, 6, -1), 6, *range(71, 38, -1)])
        self.assertIsNone(end["before"])

    def test_contacts_are_labels_not_identity(self):
        initial = self.call("open", {})["chats"]
        cards = [
            {"name": "Alex Lee", "handles": ["(206) 555-0123", "ALEX@example.com"]},
            {"name": "Not a participant", "handles": ["nobody@example.com"]},
        ]
        chats = self.call("contacts", {"cards": cards})
        for before, after in zip(initial, chats):
            for field in ("id", "members", "identifier", "preview", "count", "first", "last"):
                self.assertEqual(before[field], after[field])
        self.assertEqual([(c["id"], c["title"]) for c in chats],
                         [(3, "Alex Lee"), (2, "Studio"), (1, "Alex Lee")])
        self.assertEqual(chats[1]["members"], ["+12065550123", "alex@example.com"])
        self.assertEqual(len(chats[1]["participants"]), 2)
        self.assertNotIn("nobody", str(chats))
        read = {"id": 1, "ids": [1]}
        row = self.call("read", read)[0]
        self.assertEqual((row["author"], row["handle"]), ("Alex Lee", "+12065550123"))
        dest = self.home / "test.json"
        options = {"format": "json", "id": "1", "destination": str(dest)}
        self.call("export", options)
        self.assertNotIn("Alex Lee", dest.read_text())
        with self.assertRaises(FileExistsError):
            self.call("export", options)
        named = self.home / "named.json"
        self.call("export", dict(options, names=True, destination=str(named)))
        self.assertEqual(json.loads(named.read_text())[0]["author"], "Alex Lee")
        self.call("contacts", {"cards": []})
        self.assertEqual(self.call("read", read)[0]["author"], "+12065550123")

    def test_contact_toggle_reuses_the_last_refresh(self):
        self.call("open", {})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE message SET text=? WHERE ROWID=4", ("After refresh",))
        refreshed = self.call("chats", {})
        self.assertEqual(refreshed[0]["preview"], "After refresh")
        with patch("threadline.database.Reader.chats", side_effect=AssertionError("rescanned messages")):
            named = self.call("contacts", {"cards": [{"name": "Alex", "handles": ["alex@example.com"]}]})
            self.assertEqual(named[0]["title"], "Alex")
            self.assertEqual(named[0]["preview"], "After refresh")
            self.assertEqual(self.call("contacts", {"cards": []}), refreshed)
        self.call("close", {})
        self.assertFalse(self.session.summaries)

    def test_ambiguous_numbers(self):
        cards = [
            {"name": "Alex", "handles": ["(206) 555-0123", "alex@example.com", "ALEX@example.com"]},
            {"name": "Kim", "handles": ["+1 206 555‑0123", "+44 20 7946 0000"]},
        ]
        self.assertEqual(contact_index(cards), {"alex@example.com": "Alex", "+442079460000": "Kim"})

    def test_portraits_match_only_unique_participants_and_stay_out_of_exports(self):
        self.call("open", {})
        cards = [
            {"name": "Alex", "handles": ["2065550123", "ALEX@example.com"], "portrait": "photo-matched"},
            {"name": "Shared", "handles": ["+12065550123"], "portrait": "photo-ambiguous"},
            {"name": "Unrelated", "handles": ["other@example.com"], "portrait": "photo-excluded"},
        ]
        named = self.call("contacts", {"cards": cards})
        self.assertEqual(named[0]["participants"][0]["portrait"], "photo-matched")
        self.assertNotIn("portrait", named[2]["participants"][0])
        self.assertNotIn("photo-ambiguous", str(named))
        self.assertNotIn("photo-excluded", str(named))
        self.assertEqual(self.call("chats", {}), named)
        dest = self.home / "named.json"
        self.call("export", {"format":"json", "id":"3", "names":True, "destination":str(dest)})
        self.assertIn("Alex", dest.read_text())
        self.assertNotIn("photo-matched", dest.read_text())
        self.assertNotIn("portrait", str(self.call("contacts", {"cards": []})))
        self.assertNotIn("portrait", str(self.call("chats", {})))

    def test_gallery_scopes_joins_and_treats_distinct_shares_separately(self):
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                ALTER TABLE attachment ADD COLUMN uti TEXT;
                ALTER TABLE attachment ADD COLUMN is_sticker INTEGER;
                INSERT INTO attachment(filename,transfer_name,uti,is_sticker) VALUES
                    ('sub/clip.MOV','clip.MOV',NULL,0), (NULL,NULL,'public.heic',NULL),
                    ('doc.pdf',NULL,NULL,0), ('sticker.png',NULL,NULL,1);
                INSERT INTO message_attachment_join VALUES(2,2),(2,2),(2,3),(2,4),(2,5),(3,1),(4,2);
                INSERT INTO chat_message_join VALUES(2,2,700000000);
                UPDATE message SET is_from_me=1 WHERE ROWID=4;
            """)
        self.call("open", {})
        self.call("contacts", {"cards":[{"name":"Fictional Alex", "handles":["2065550123"]}]})
        all_items = self.call("gallery", {"chat": "all"})["items"]
        self.assertEqual([(x["chat"], x["message"], x["id"]) for x in all_items],
                         [(3,4,2),(2,2,3),(1,2,3),(2,2,2),(1,2,2),(1,1,1)])
        self.assertEqual(all_items[0]["author"], "You")
        self.assertEqual(all_items[1]["author"], "Fictional Alex")
        self.assertNotIn("sub/", str(all_items))
        self.assertNotIn("Earlier", str(all_items))
        self.assertNotIn("_path", str(all_items))
        photos = self.call("gallery", {"chat": 1, "kind": "photo"})["items"]
        self.assertEqual([x["id"] for x in photos], [3,1])
        videos = self.call("gallery", {"chat": 1, "kind": "video"})["items"]
        self.assertEqual([x["id"] for x in videos], [2])
        self.assertEqual(self.call("gallery", {"chat": 999})["items"], [])
        self.assertEqual(self.call("videoLocation", {"id":1}), {"state":"unsupported"})
        self.assertEqual(self.call("imageLocation", {"id":2}), {"state":"unsupported"})
        for invalid in ({"chat":None}, {"chat":True}, {"chat":[1,False]}, {"chat":[1]*501},
                        {"chat":1,"kind":"all files"}, {"chat":1,"sort":"date DESC"},
                        {"chat":1,"direction":"either"}, {"chat":1,"start":"yesterday"},
                        {"chat":1,"start":"2026-01-02","end":"2026-01-01"},
                        {"chat":1,"sort":"largest","before":["1",2,3,4]}, {"chat":1,"before":[1,2,3,4]}):
            with self.assertRaises(ValueError):
                self.call("gallery", invalid)

    def test_gallery_combines_chat_direction_type_and_inclusive_local_dates(self):
        day = dt.datetime(2026, 3, 8)
        start = int(day.timestamp()) - APPLE
        end = int((day + dt.timedelta(days=1)).timestamp()) - APPLE
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                UPDATE message SET date_retracted=0, is_from_me=ROWID IN (2,4);
                INSERT INTO attachment VALUES ('two.mov',NULL,NULL,10), ('three.png',NULL,NULL,NULL);
                INSERT INTO message_attachment_join VALUES(2,2),(3,3),(4,2);
            """)
            # Seconds, milliseconds, nanoseconds and microseconds in a single archive.
            db.executemany("UPDATE message SET date=? WHERE ROWID=?",
                           [(start-1,1), (start*1000,2), (end*10**9-1,3), (end*10**6,4)])
        self.call("open", {})

        def messages(chat="all", **filters):
            return [x["message"] for x in self.call("gallery", dict(chat=chat, **filters))["items"]]

        date = dict(start="2026-03-08", end="2026-03-08")
        self.assertEqual(messages(), [4,3,2,1])
        self.assertEqual(messages(sort="oldest", **date), [2,3])
        self.assertEqual(messages([1,3], direction="sent", kind="video", **date), [2])
        self.assertEqual(messages([2], direction="received", kind="photo", **date), [3])
        self.assertEqual(messages(1, direction="received", **date), [])
        self.assertEqual(messages([], **date), [])
        self.assertEqual(messages(start="2026-03-08"), [4,3,2])
        self.assertEqual(messages(end="2026-03-08"), [3,2,1])
        self.assertEqual(messages(sort="largest"), [4,2,1,3])
        self.assertEqual(messages(sort="smallest"), [1,2,4,3])

    def test_media_cursor_handles_ties_and_filters(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE message SET date=765432100000000001 WHERE ROWID=1")
            db.executemany("INSERT INTO attachment(filename) VALUES(?)", [(f"{i}.heic",) for i in range(150)])
            db.execute("INSERT INTO message_attachment_join SELECT 1,ROWID FROM attachment WHERE ROWID>1")
        self.call("open", {})
        for sort, expected in (("newest", list(range(151,0,-1))), ("oldest", list(range(1,152))),
                               ("largest", [1,*range(151,1,-1)]), ("smallest", list(range(1,152)))):
            with self.subTest(sort=sort):
                items, cursor = [], None
                for _ in range(3):
                    page = self.call("gallery", {"chat":"all", "kind":"photo", "sort":sort, "before":cursor})
                    items.extend(x["id"] for x in page["items"])
                    cursor = page["before"]
                    if cursor:
                        self.assertEqual(cursor[-4],"765432100000000001")
                self.assertIsNone(cursor)
                self.assertEqual(items,expected)

    def test_size_order_without_recorded_sizes(self):
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE attachment RENAME COLUMN total_bytes TO legacy_size")
        self.call("open", {})
        for sort in ("smallest","largest"):
            files = self.call("gallery", {"chat":"all","sort":sort})["items"]
            self.assertEqual([(f["name"], f["size"]) for f in files], [("test.png", 0)])

    def test_media_export_uses_exact_shares_and_never_overwrites(self):
        out = self.home / "saved"
        out.mkdir()
        (out / "test.png").write_bytes(b"already here")
        (self.folder / "Attachments" / "video.mov").write_bytes(b"original video")
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                INSERT INTO attachment VALUES ('video.mov','../../clip.mov',NULL,14);
                INSERT INTO message_attachment_join VALUES(1,2),(2,1),(3,1),(4,2);
                INSERT INTO chat_message_join VALUES(2,1,700000000);
            """)
        self.call("open", {})
        options = dict(chat="all", destination=str(out), mode="selected",
                       selection=[[1,1,1],[1,1,1],[1,2,1],[3,4,2]])
        result = self.call("exportMedia", options)
        self.assertEqual((result["saved"],result["skipped"],result["total"]),(3,0,3))
        self.assertEqual({file.name:file.read_bytes() for file in out.iterdir()},
                         {"test.png": b"already here", "test (2).png": b"fictional",
                          "test (3).png": b"fictional", "clip.mov": b"original video"})
        self.assertNotIn(str(out), str(result))
        self.assertEqual(sorted(p.name for p in (self.folder/"Attachments").iterdir()), ["test.png","video.mov"])
        # Selected keys that don't match this chat or have been retracted never expand to all.
        result = self.call("exportMedia", dict(options,chat=2,selection=[[1,1,1],[2,3,1],[2,1,999]]))
        self.assertEqual((result["saved"],result["skipped"]),(0,3))
        for bad in (dict(selection=[]), dict(selection=[[1,True,1]]), dict(mode="matches"),
                    dict(mode="unknown"), dict(destination=str(self.folder / "Attachments"))):
            with self.assertRaises(ValueError):
                self.call("exportMedia", dict(options,**bad))

    def test_export_all_matches_beyond_last_loaded_page_and_broad_search(self):
        out = self.home/"saved"
        out.mkdir()
        with sqlite3.connect(self.db) as db:
            db.executemany("INSERT INTO attachment(filename,transfer_name) VALUES('test.png',?)",
                           [(f"Image {i}.png",) for i in range(154)])
            db.execute("INSERT INTO message_attachment_join SELECT 1,ROWID FROM attachment WHERE ROWID>1")
            db.executescript("""
                INSERT INTO attachment(filename) VALUES ('not-a-photo.txt'), ('discard.mov');
                INSERT INTO message_attachment_join VALUES (1,156),(1,157),(2,1),(3,1),(4,1);
                UPDATE message SET is_from_me=1 WHERE ROWID=2;
            """)
        self.call("open", {})
        first = self.call("gallery",dict(chat="all",kind="photo"))
        self.assertEqual(len(first["items"]),72)
        options = dict(mode="matches",destination=str(out),chat=[1,*range(10,600)],
                       kind="photo",direction="received",sort="smallest",before=first["before"])
        result = self.call("exportMedia", options)
        while not result["done"]:
            result = self.call("mediaNext", {})
        self.assertEqual((result["total"],result["saved"],result["skipped"]),(155,155,0))
        self.assertEqual({p.name for p in out.iterdir()},{"test.png",*(f"Image {i}.png" for i in range(154))})

    def test_media_export_skips_unavailable_files_and_stops_between_copies(self):
        out = self.home / "saved"
        out.mkdir()
        root = self.folder / "Attachments"
        (root / "outside.jpg").symlink_to(self.db)
        (root / "empty.mp4").touch()
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                INSERT INTO attachment(filename) VALUES ('outside.jpg'),('empty.mp4'),('missing.png');
                INSERT INTO message_attachment_join VALUES(1,2),(1,3),(1,4),(2,1);
            """)
        self.call("open", {})
        options = dict(mode="matches",chat="all",destination=str(out))
        with patch("threadline.media.time.monotonic", side_effect=[0,1]):
            batch = self.call("exportMedia", options)
        self.assertEqual((batch["done"],batch["saved"],batch["total"]),(False,1,5))
        stopped = self.call("mediaNext", {"stop":True})
        self.assertTrue(stopped["stopped"])
        self.assertEqual(len(list(out.iterdir())),1)
        self.assertIsNone(self.session.media_export)
        result = self.call("exportMedia",options)
        self.assertEqual((result["saved"],result["skipped"]),(2,3))
        with patch("threadline.media.shutil.copyfileobj", side_effect=OSError("No space left")):
            result = self.call("exportMedia",options)
        self.assertTrue(result["failed"])
        self.assertEqual([p.read_bytes() for p in out.iterdir()],[b"fictional"]*3)

    def test_sample_has_no_live_fallback(self):
        with patch.object(desktop, "DEFAULT", self.home / "missing" / "chat.db"):
            data = self.call("sample", {})
            self.assertTrue(data["demo"])
            self.assertEqual(len(data["chats"]), 14)
            self.assertEqual(data["chats"][0]["count"], 28461)
            self.assertTrue(data["media"])
            file = self.call("read", {"id": 1, "ids": [28458]})[0]["files"][0]
            self.assertEqual(file["name"], "Cabin.png")
            self.assertEqual(self.call("preview", {"id": file["id"]})["mime"], "image/png")
            clips = self.call("gallery", {"chat":"all","kind":"video"})["items"]
            self.assertEqual({item["chat"] for item in clips}, {1,3})
            self.assertNotIn("portrait", str(data))
            path = self.session.source.path
            with self.assertRaises(ValueError):
                self.call("contacts", {"cards": []})
            self.call("close", {})
            self.assertFalse(path.exists())

    def test_permission_error_offers_folder_picker(self):
        source, result = io.BytesIO(b'{"action":"open","data":{}}\n'), io.BytesIO()
        with patch.object(desktop, "sys") as streams, patch.object(desktop, "os"), \
             patch.object(desktop.Source, "open", side_effect=PermissionError()):
            streams.stdin.buffer = source
            streams.stdout.buffer = result
            desktop.run()
        self.assertTrue(json.loads(result.getvalue())["needsAccess"])

    def test_open_errors_are_specific_and_private(self):
        for failure in (PermissionError("sensitive path"), sqlite3.DatabaseError("authorization denied"),
                        sqlite3.OperationalError("unable to open database file"), sqlite3.OperationalError("disk I/O error")):
            for action in ("open", "authorize"):
                reply = desktop.library_error(action, failure)
                self.assertTrue(reply["needsAccess"])
                self.assertNotIn(str(failure), reply["error"])
            self.assertNotIn("needsAccess", desktop.library_error("database", failure))
        for failure, hint in ((FileNotFoundError(), "sync"), (sqlite3.OperationalError("database is locked"), "busy"),
                              (sqlite3.DatabaseError("file is not a database"), "SQLite"),
                              (desktop.UnsupportedLibrary(), "tables"), (ValueError("private data"), "conversations")):
            reply = desktop.library_error("open", failure)
            self.assertIn(hint, reply["error"])
            self.assertNotIn("needsAccess", reply)
            self.assertNotIn("private data", reply["error"])

    def test_denied_attachments_do_not_block_text(self):
        with patch.object(desktop.os, "access", return_value=False):
            result = self.call("open", {})
        self.assertFalse(result["media"])
        self.assertEqual(self.call("read", {"id": 1, "ids": [1]})[0]["text"], "Earlier")
        with self.assertRaises(ValueError):
            self.call("preview", {"id": 1})
        dest = self.home / "transcript.txt"
        self.call("export", {"id": "1", "destination": str(dest), "format": "txt"})
        self.assertIn("Earlier", dest.read_text())

    def test_folder_grant_cannot_follow_links_outside_it(self):
        alternative = self.home / "alternative"
        alternative.mkdir()
        db = alternative / "chat.db"
        db.symlink_to(self.db)
        with self.assertRaises(ValueError):
            self.call("authorize", {"path": str(alternative)})
        db.unlink()
        db.write_bytes(self.db.read_bytes())
        (alternative / "Attachments").symlink_to(self.folder / "Attachments", target_is_directory=True)
        data = self.call("authorize", {"path": str(alternative)})
        self.assertTrue(data["chats"])
        self.assertFalse(data["media"])
