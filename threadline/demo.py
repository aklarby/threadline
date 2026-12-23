"""Deterministic fictional archive, also used for load tests. No user data."""
import datetime as dt
import sqlite3
import random
from importlib.resources import files
from pathlib import Path
from .database import APPLE

PEOPLE = ["Maya Chen", "Weekend crew", "Julian Ross", "Sofia Patel", "Alex Morgan",
          "Theo Bennett", "Apartment 4B", "Isabel Park", "Leo Ortiz", "Noah Brooks",
          "Olivia Turner", "Elliot Walsh", "Cleo Martin", "Drew Williams"]
SCHEMA = """
CREATE TABLE chat (chat_identifier TEXT, display_name TEXT, service_name TEXT);
CREATE TABLE handle (id TEXT);
CREATE TABLE chat_handle_join (chat_id INTEGER, handle_id INTEGER);
CREATE TABLE message (guid TEXT, date INTEGER, is_from_me INTEGER, handle_id INTEGER,
 text TEXT, attributedBody BLOB, associated_message_type INTEGER, associated_message_guid TEXT,
 thread_originator_guid TEXT, date_edited INTEGER, service TEXT, date_retracted INTEGER);
CREATE INDEX message_date ON message(date);
CREATE TABLE chat_message_join (chat_id INTEGER,message_id INTEGER,message_date INTEGER,
 PRIMARY KEY(chat_id,message_id));
CREATE INDEX cmj_date ON chat_message_join(chat_id, message_date);
CREATE INDEX cmj_message ON chat_message_join(message_id);
CREATE TABLE attachment (filename TEXT, transfer_name TEXT, mime_type TEXT, total_bytes INTEGER);
CREATE TABLE message_attachment_join (message_id INTEGER, attachment_id INTEGER);
CREATE INDEX file_join ON message_attachment_join(message_id);
"""
SCENES = [
["I got the film back from the lab!", "How did the ones from the ferry turn out?",
 "A little grainy but I love them. The whole sky looks like peach ice cream.",
 "Send me the one of the lighthouse when you get a chance", "Just sent it. Check your email.",
 "That light is unreal. We need to go back in September."],
["Are you still going to the market?", "Yep. Want anything?", "A loaf of that rosemary sourdough if they have any left",
 "Got you the last one", "You're the best", "Coffee at mine in 20?"],
["Did you finish the book?", "Stayed up until 2 reading the last few chapters.",
 "Right? I couldn't put it down either.", "I have so many questions about the ending", "Call me after dinner?", "Deal."],
["Guess what I found in the back of my closet", "The missing tent poles?", "Even better. The map from our first road trip.",
 "No way. The one with all the little stars?", "Yeah. We made it to every stop except one.",
 "I think that means we owe the coast another visit."],
["Look at the forecast for Saturday", "Finally some sun. Bike ride?", "Let's do the trail by the water.",
 "I'm in. Early start?", "How about 9 at the old bridge?", "See you there!"],
["A table just opened up at the place with the wood oven", "For tonight?", "Tomorrow at 7. I grabbed it just in case.",
 "Perfect. I'll meet you there.", "Save room for the olive oil cake", "Already thinking about it."],
]
LAST = [(0, "I finally booked the cabin for the weekend."), (1, "The one by the lake?"),
 (0, "Yes! The little cedar one with the big windows. We get the whole place to ourselves."),
 (1, "That’s perfect. What time can we check in?"), (0, "Anytime after 3 on Friday."),
 (0, "I’ll send you the trail map too. There’s a loop that starts right behind the cabin."),
 (1, "Let’s do that Saturday morning. I’ll bring the camera."),
 (0, "Good call. Apparently the view at sunrise is worth waking up for."),
 (1, "I’ll make coffee if you’re in charge of breakfast."), (0, "Deal. Blueberry pancakes?"),
 (1, "Wouldn’t have it any other way.")]


PREVIEWS = [
    "Wouldn’t have it any other way.", "Julian’s bringing the cards. Who has the speaker?",
    "I’ll meet you outside the theater", "Look what came in the mail today! 🎞️",
    "Can you send the route when you get a chance?", "See you tomorrow morning.",
    "The package is next to the door", "Dinner was so good. Thank you for having us over!",
    "How was the drive?", "Perfect, I’ll book it.", "Just got home ❤️",
    "The show starts at 8, doors at 7", "Coffee this weekend?", "On my way!"
]


def typed(text):
    b = text.encode()
    n = len(b)
    size = bytes([n]) if n<128 else b"\x81"+n.to_bytes(2,"little") if n<32768 else b"\x82"+n.to_bytes(4,"little")
    return (b"\x04\x0bstreamtyped\x81\xe8\x03\x84\x01@\x84\x84\x84\x12NSAttributedString"
            b"\x00\x84\x84\x08NSObject\x00\x85\x92\x84\x84\x84\x08NSString\x01\x94\x84\x01+"+size+b+b"\x86\x86")


def make(path, count=28461):
    rng = random.Random(42)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    now = dt.datetime(2026, 12, 22, 18, 42).timestamp()-APPLE
    mid = 0
    media = []
    for cid, name in enumerate(PEOPLE,1):
        group = cid in (2,7)
        service = "SMS" if cid in (4, 9) else "iMessage"
        db.execute("INSERT INTO chat VALUES(?,?,?)", (name, name if group else None, service))
        db.execute("INSERT INTO handle VALUES(?)", (name,))
        for h in ([1,3,4] if group else [cid]):
            db.execute("INSERT INTO chat_handle_join VALUES(?,?)",(cid,h))
        n = count if cid == 1 else rng.randrange(60,1250)
        latest = now - (cid-1)**2 * 5300
        span = 86400*(2860 if cid==1 else rng.randrange(80,1500))
        times = sorted(rng.randrange(int(latest-span), int(latest-86400)) for _ in range((n+5)//6))
        rows, links = [], []
        for i in range(n):
            mid += 1
            if i%6 == 0:
                scene = rng.choice(SCENES)
            ts, me, txt = times[i//6]+i%6*50, i%2, scene[i%6]
            if i >= n-len(LAST):
                me, txt = LAST[i-n]
                ts = latest-(n-i-1)*170
            if i == n-1:
                txt = PREVIEWS[cid-1]
            if i == 0:
                txt = "Hey, it’s "+("Maya" if cid == 1 else name)+". I saved you a seat by the window."
            if i==n//2:
                txt = "The observatory is open late this Friday."
            date = int(ts)*10**9
            is_typed = i%4==0
            guid = "example-"+str(mid)
            reply = "example-"+str(mid-1) if i==n-4 or i%67==14 else None
            rows.append((guid,date,me,0 if me else rng.choice([1,3,4]) if group else cid,
                         None if is_typed else txt,typed(txt) if is_typed else None,0,None,reply,
                         date+10**9 if i%79==33 else None,service,0))
            links.append((cid,mid,date))
        db.executemany("INSERT INTO message VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",rows)
        db.executemany("INSERT INTO chat_message_join VALUES(?,?,?)",links)
        if cid == 1 and n >= len(LAST):
            media.append((mid-3, "Cabin.png", "image/png"))
            if n > len(LAST)+1:
                db.execute("""UPDATE message SET text=?, attributedBody=NULL, is_from_me=1, handle_id=0
                              WHERE ROWID=?""", ("I tried animating the sunset over the lake.", mid-len(LAST)))
                media.append((mid-len(LAST), "Sunset.mp4", "video/mp4"))
        if cid == 3:
            db.execute("UPDATE message SET text=?, attributedBody=NULL WHERE ROWID=?",
                       ("Here's the night version with the stars.", mid-3))
            media.append((mid-3, "Night.mp4", "video/mp4"))
    for message, name, mime in media:
        dest = Path(path).parent / "Attachments" / name
        dest.parent.mkdir(exist_ok=True)
        with dest.open("xb") as f:
            f.write(files("threadline").joinpath(name.lower()).read_bytes())
        aid = db.execute("INSERT INTO attachment VALUES(?,?,?,?)", (name, name, mime, dest.stat().st_size)).lastrowid
        db.execute("INSERT INTO message_attachment_join VALUES(?,?)", (message,aid))
    db.commit()
    db.close()
