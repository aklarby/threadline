import csv
import datetime as dt
import hashlib
import http.client
import io
import json
import plistlib
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import zipfile
from pathlib import Path
from unittest.mock import patch

from threadline import database as db, demo, export, server


def msg_date(day):
    return (int(dt.datetime.fromisoformat(day+"T12:00:00").timestamp()) - db.APPLE)*10**9


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root/"seed #1?.db"
        self.media = self.root/"Attachments"
        self.media.mkdir()
        (self.media/"a.png").write_bytes(b"fictional image")
        (self.media/"link").symlink_to(self.file)
        conn = sqlite3.connect(self.file)
        conn.executescript(demo.SCHEMA)
        conn.executescript("""
            INSERT INTO chat VALUES('+12065550123', NULL, 'iMessage'),('test','Team','SMS');
            INSERT INTO handle VALUES('+12065550123'),('friend@example.com');
            INSERT INTO chat_handle_join VALUES(1,1),(2,1),(2,2);
            INSERT INTO attachment VALUES('~/Library/Messages/Attachments/a.png','photo.png','image/png',16),
                ('link','link','',0), ('../seed #1?.db','private','',0),('missing','old photo','',0);
            INSERT INTO message_attachment_join VALUES(3,1),(3,2),(3,3),(3,4);
        """)
        rows = [
            ("b",msg_date("2024-03-10"),1,0,None,demo.typed("café\n雪"),0,None,"a",1,"iMessage",0),
            ("a",msg_date("2018-08-01"),0,1,"<script>alert('x')</script>",None,0,None,None,0,"iMessage",0),
            ("c",msg_date("2024-03-10"),0,1,"\ufffc",None,0,None,None,0,"iMessage",0),
            ("d",msg_date("2024-03-11"),0,1,None,b"malformed",0,None,None,0,"iMessage",0),
            ("e",msg_date("2024-03-12"),0,1,"original",None,0,None,None,0,"iMessage",10),
            ("f",msg_date("2024-03-13"),0,1,None,None,2001,"p:0/a",None,0,"iMessage",0),
            ("g",msg_date("2024-03-14"),0,1,"=SUM(1,2)",None,0,None,None,0,"iMessage",0),
            ("h",msg_date("2024-03-15"),0,2,"private to team",None,0,None,None,0,"SMS",0)
        ]
        conn.executemany("INSERT INTO message VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",rows)
        conn.executemany("INSERT INTO chat_message_join VALUES(?,?,?)",
                         [(2 if i==8 else 1,i,x[1]) for i,x in enumerate(rows,1)])
        conn.commit()
        conn.close()
        self.source=db.Source(self.file)

    def test_typed_stream(self):
        for txt in ["","a"*127,"a"*128,"ø"*200,"long"*20000,"line one\nline two"]:
            self.assertEqual(db.body(demo.typed(txt)),txt)
        for data in [b"",b"junk",demo.typed("truncated")[:-5],b"NSString\x01+\x82\xff"]:
            self.assertEqual(db.body(data),"")
        plist = plistlib.dumps({"$top":{"root":plistlib.UID(1)},
            "$objects":["$null",{"NSString":plistlib.UID(2)},"test"]},fmt=plistlib.FMT_BINARY)
        self.assertEqual(db.body(plist),"test")

    def test_read_only_and_order(self):
        before = hashlib.sha256(self.file.read_bytes()).digest()
        with self.source.open() as r:
            with self.assertRaises(sqlite3.OperationalError):
                r.db.execute("DELETE FROM message")
            self.assertEqual([c["count"] for c in r.chats()],[1,7])
            self.assertTrue(r.chats()[0]["group"])
            rows=list(r.messages(1))
            self.assertEqual([x["id"] for x in rows],[2,1,3,4,5,6,7])
            self.assertEqual(rows[1]["text"],"café\n雪")
            self.assertTrue(rows[1]["edited"])
            self.assertEqual(rows[1]["reply"],"a")
            self.assertEqual(rows[2]["files"][0]["name"],"photo.png")
            self.assertEqual([x["kind"] for x in rows[3:6]],["unavailable","unsent","reaction"])
            self.assertEqual(r.batch(1,[8]),[])
            self.assertNotIn("_path",str(rows))
        self.assertEqual(before,hashlib.sha256(self.file.read_bytes()).digest())

    def test_dates(self):
        with self.source.open() as r:
            self.assertEqual(len(list(r.messages(1,*export.bounds("2024-03-10","2024-03-10")))),2)
        with self.assertRaises(ValueError):
            export.bounds("2025-01-02","2025-01-01")
        self.assertEqual(db.millis(600000000),db.millis(600000000000000000))

    def test_contact_lookup(self):
        vcf=self.root/"people.vcf"
        vcf.write_text("BEGIN:VCARD\nFN:Lee Smith\nitem1.TEL;TYPE=CELL:(206) 555-0123\nEND:VCARD\n")
        with db.Source(self.file,contacts=vcf).open() as r:
            self.assertEqual(r.chats()[1]["title"],"Lee Smith")
            self.assertEqual(r.batch(1,[2])[0]["author"],"Lee Smith")

    def test_older_schema_and_wal(self):
        f = self.root/"old.db"
        c=sqlite3.connect(f)
        self.addCleanup(c.close)
        c.executescript("""PRAGMA journal_mode=WAL;
        CREATE TABLE message(date INTEGER,text TEXT,is_from_me INTEGER);
        CREATE TABLE chat(chat_identifier TEXT);
        CREATE TABLE chat_message_join(chat_id INTEGER,message_id INTEGER);
        INSERT INTO chat VALUES('person');
        INSERT INTO message VALUES(600000000,'test',0);
        INSERT INTO chat_message_join VALUES(1,1);""")
        with db.Source(f).open() as reader:
            self.assertEqual(reader.chats()[0]["title"],"person")
            self.assertEqual(next(reader.messages(1))["text"],"test")
            self.assertEqual(reader.search("TesT")["hits"][0]["id"], 1)
            self.assertEqual(reader.gallery("all"), {"items": [], "before": None})

    def render(self,fmt,bulk=False,media=False):
        buf=io.BytesIO()
        with self.source.open() as r:
            export.write(r,r.chats() if bulk else [r.chats()[1]],fmt,buf,media=media,bulk=bulk)
        return buf.getvalue()

    def test_formats(self):
        js=json.loads(self.render("json"))
        self.assertEqual(len(js),7)
        self.assertEqual([json.loads(x) for x in self.render("jsonl").splitlines()],js)
        self.assertNotIn(b"<script>",self.render("html"))
        self.assertIn(b"&lt;script&gt;",self.render("html"))
        self.assertNotIn(b"original",self.render("txt"))
        self.assertNotIn(b"private to team",self.render("txt"))
        parsed=list(csv.DictReader(io.StringIO(self.render("csv").decode())))
        self.assertEqual(len(parsed),7)
        self.assertEqual(parsed[-1]["text"],"'=SUM(1,2)")

    def test_media_and_bulk(self):
        with zipfile.ZipFile(io.BytesIO(self.render("json",media=True))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(set(z.namelist()),{"media/1.png","transcript.json"})
            files=json.loads(z.read("transcript.json"))[2]["files"]
            self.assertEqual([f["status"] for f in files],["copied","missing","missing","missing"])
        with zipfile.ZipFile(io.BytesIO(self.render("txt",bulk=True))) as z:
            self.assertEqual(len(z.namelist()),2)
            self.assertTrue(all(x.endswith("/transcript.txt") for x in z.namelist()))

    def test_cli(self):
        dest=self.root/"out.json"
        cmd=[sys.executable,"-m","threadline","export","--db",str(self.file),"--chat","1",
             "--format","json","-o",str(dest)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
        self.assertEqual(len(json.loads(dest.read_text())),7)
        self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
        self.assertEqual(dest.stat().st_mode&0o077,0)

    def test_viewer_starts_without_reverse_dns(self):
        with patch("socket.gethostbyaddr", side_effect=AssertionError("unexpected reverse lookup")):
            with server.LocalServer(self.source) as viewer:
                self.assertEqual(viewer.server_name, "127.0.0.1")
                self.assertGreater(viewer.server_port, 0)
                self.assertEqual(viewer.host, f"127.0.0.1:{viewer.server_port}")

    def test_http(self):
        s=server.LocalServer(self.source)
        self.addCleanup(s.server_close)
        t=threading.Thread(target=s.serve_forever,daemon=True)
        t.start()
        self.addCleanup(s.shutdown)
        def req(path,data=None,form=False,**override):
            c=http.client.HTTPConnection(s.host,timeout=5)
            heads={"Origin":"http://"+s.host,"X-Threadline":s.secret,
                   "Content-Type":"application/x-www-form-urlencoded" if form else "application/json"}
            heads.update(override)
            raw=urllib.parse.urlencode(data) if form else json.dumps(data)
            c.request("POST" if data is not None else "GET",path,raw,heads)
            res=c.getresponse()
            body=res.read()
            self.assertEqual(res.getheader("Cache-Control"),"private, no-store")
            c.close()
            return res.status,body
        self.assertEqual(req("/")[0],200)
        self.assertEqual(req("/chats",{},Origin="https://example.com")[0],403)
        self.assertEqual(req("/chats",{},Host="example.com")[0],403)
        self.assertEqual(req("/chats",{},**{"X-Threadline":""})[0],403)
        self.assertEqual(req("/chats")[0],404)
        self.assertEqual(len(json.loads(req("/chats",{})[1])),2)
        self.assertEqual(len(json.loads(req("/index",{"id":1})[1])),7)
        self.assertEqual(len(json.loads(req("/read",{"id":1,"ids":[2,8]})[1])),1)
        self.assertEqual(req("/preview",{"id":1}),(200,b"fictional image"))
        self.assertEqual(req("/preview",{"id":2})[0],404)
        self.assertEqual(req("/imageLocation",{"id":1})[0],404)
        self.assertEqual(req("/videoLocation",{"id":1})[0],404)
        self.assertEqual(req("/video",{"id":1})[0],404)
        # A stale Messages size must not trigger an automatic large video read.
        with sqlite3.connect(self.file) as con:
            con.execute("INSERT INTO attachment VALUES('clip.mp4','clip.mp4','video/mp4',8)")
        clip = self.media/"clip.mp4"
        clip.write_bytes(b"test clip")
        self.assertEqual(req("/video",{"id":5,"poster":True}),(200,b"test clip"))
        with clip.open("wb") as f:
            f.truncate(16*1024*1024+1)
        self.assertEqual(req("/video",{"id":5,"poster":True})[0],413)
        self.assertEqual(req("/gallery",{"chat":"all"},**{"X-Threadline":""})[0],403)
        items = json.loads(req("/gallery", {"chat":1})[1])["items"]
        self.assertEqual([(x["kind"],x["id"]) for x in items], [("photo",1)])
        media = dict(options=json.dumps(dict(mode="matches",chat=1,kind="photo")))
        self.assertEqual(req("/media-export",media,True)[0],403)
        self.assertEqual(req("/exportMedia",{"destination":str(self.root)})[0],404)
        code,data=req("/media-export", dict(media,token=s.secret), True)
        self.assertEqual(code,200)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(archive.namelist(),["photo.png"])
            self.assertEqual(archive.read("photo.png"),b"fictional image")
        self.assertEqual(req("/search",{"query":"café"},**{"X-Threadline":""})[0],403)
        self.assertEqual(json.loads(req("/search",{"query":"CAFÉ"})[1])["hits"][0]["chat"],1)
        self.assertEqual(req("/export",{"id":"1","format":"txt"},True)[0],403)
        code,data=req("/export",{"id":"1","format":"json","token":s.secret,"media":"yes"},True)
        self.assertEqual(code,200)
        with zipfile.ZipFile(io.BytesIO(data)) as f:
            self.assertEqual(len(json.loads(f.read("transcript.json"))),7)
