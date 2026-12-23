"""Optional real-browser test. Uses a throwaway generated archive exclusively."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("--engine", choices=("webkit", "chromium", "chrome"), default="webkit")
parser.add_argument("--app", default="dist/threadline.pyz")
args = parser.parse_args()
with tempfile.TemporaryDirectory() as directory, sync_playwright() as pw:
    proc = subprocess.Popen([sys.executable, args.app, "view", "--demo", "--no-browser"],
                            stdout=subprocess.PIPE, text=True)
    try:
        link = next(line.strip() for line in proc.stdout if line.startswith("http://127.0.0.1:"))
        browser = (pw.chromium.launch(channel="chrome") if args.engine == "chrome"
                   else getattr(pw, args.engine).launch())
        page = browser.new_page(viewport={"width":1300,"height":840}, accept_downloads=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(link)
        expect(page.locator("#details")).to_contain_text("28,461")
        expect(page.locator("#rows").get_by_text("Wouldn’t have it any other way.",exact=True)).to_be_in_viewport()
        expect(page.locator("#list .chat").first).to_contain_text("Wouldn’t have it any other way.")
        photo = page.get_by_role("button", name="View Cabin.png")
        expect(photo).to_be_in_viewport()
        expect(page.locator("#rows img")).to_have_count(1)
        photo.click()
        expect(page.locator("#photo")).to_be_visible()
        expect(page.locator("#picture")).to_have_js_property("complete", True)
        assert page.locator("#picture").evaluate("img => img.naturalWidth") > 0
        page.keyboard.press("Escape")
        expect(page.locator("#photo")).to_be_hidden()
        expect(page.locator("#timeline")).to_be_hidden()
        page.locator("#showTimeline").click()
        expect(page.locator("#rail")).to_be_visible()
        page.locator("#person").click()
        expect(page.locator("#members")).to_have_text("MCMaya Chen")
        gallery = page.locator("#peopleDialog")
        expect(gallery.locator("#peopleTitle")).to_have_text("Maya Chen")
        expect(gallery.locator("#mediaSort")).to_be_hidden()
        expect(gallery.locator(".mediaItem")).to_have_count(2)
        expect(gallery.locator(".mediaCaption")).to_have_count(0)
        expect(gallery.locator(".enlarge:not(.videoTile) img")).to_be_visible()
        gallery.get_by_role("button", name="Videos", exact=True).click()
        expect(gallery.locator(".mediaItem")).to_have_count(1)
        gallery.locator(".videoTile").click()
        expect(page.locator("#movie")).to_be_visible()
        expect(page.locator("#movie")).to_have_js_property("duration", 4)
        page.keyboard.press("Escape")
        expect(page.locator("#photo")).to_be_hidden()
        expect(gallery).to_be_visible()
        gallery.get_by_role("button", name="Photos", exact=True).click()
        expect(gallery.locator(".enlarge img")).to_be_visible()
        gallery.locator(".enlarge").click()
        expect(page.locator("#mediaSource")).to_contain_text("Maya Chen")
        page.locator("#goToMessage").click()
        expect(gallery).to_be_hidden()
        expect(page.locator(".message.chosen .photoTile img")).to_be_in_viewport()
        # All Media replaces the reader while the contact gallery stays a sheet.
        gallery = page.locator("main #mediaPane")
        before = page.locator("#scroll").evaluate("s=>s.scrollTop")
        page.locator("#allMedia").click()
        expect(page.locator("dialog[open]")).to_have_count(0)
        expect(page.locator("#sidebar")).to_be_visible()
        expect(page.locator("#allMedia")).to_have_attribute("aria-current","true")
        expect(page.locator(".chat[aria-current=true]")).to_have_count(0)
        expect(page.locator("#reader")).to_be_hidden()
        expect(page.locator("#timeline")).to_be_hidden()
        expect(gallery).to_be_visible()
        assert gallery.bounding_box() == page.locator("main").bounding_box()
        page.locator("#list .chat").filter(has_text="Maya Chen").first.click()
        expect(gallery).to_be_hidden()
        expect(page.locator("#timeline")).to_be_visible()
        expect(page.locator(".message.chosen .photoTile img")).to_be_in_viewport()
        assert abs(page.locator("#scroll").evaluate("s=>s.scrollTop")-before) < 2
        page.locator("#allMedia").click()
        expect(gallery.locator("#peopleTitle")).to_have_text("All Media")
        expect(gallery.locator(".mediaCaption")).to_have_text(["Maya Chen","Julian Ross","Maya Chen"])
        expect(gallery.locator(".videoTile")).to_have_count(2)
        expect(gallery.locator(".videoTile img")).to_have_count(2)
        expect(gallery.locator(".playBadge")).to_have_text(["0:04","0:04"])
        items = gallery.locator(".mediaItem")
        sort = gallery.get_by_label("Sort media")
        search = gallery.get_by_label("Search people or groups")
        options = gallery.locator("#toggleMediaFilters")
        clear = gallery.locator("#clearMedia")
        save = gallery.locator("#saveMedia")

        def download_media(names):
            with page.expect_download(timeout=15000) as event:
                save.click()
            with zipfile.ZipFile(event.value.path()) as archive:
                assert set(archive.namelist()) == set(names)
                assert all(archive.getinfo(name).file_size > 1000 for name in names)
                assert archive.testzip() is None

        gallery.locator("#selectMedia").click()
        expect(save).to_be_disabled()
        picks = gallery.locator(".pickMedia")
        picks.first.click()
        picks.last.click(modifiers=["Shift"])
        expect(gallery.locator("#galleryScope")).to_have_text("3 selected")
        picks.nth(1).click()
        expect(gallery.locator("#galleryScope")).to_have_text("2 selected")
        page.locator("#allMedia").click()
        expect(gallery.locator("#galleryScope")).to_have_text("2 selected")
        sort.select_option("largest")
        expect(gallery.locator(".pickMedia[aria-pressed=true]")).to_have_count(2)
        download_media(["Cabin.png","Sunset.mp4"])
        page.keyboard.press("Escape")
        expect(gallery).to_be_visible()
        expect(picks.first).to_be_hidden()
        gallery.locator(".enlarge").first.click(modifiers=["Meta"])
        expect(gallery.locator("#galleryScope")).to_have_text("1 selected")
        gallery.locator("#selectMedia").click()
        for order, expected in [
            ("oldest", ["Sunset.mp4", "Night.mp4", "Cabin.png"]),
            ("largest", ["Cabin.png", "Sunset.mp4", "Night.mp4"]),
            ("smallest", ["Night.mp4", "Sunset.mp4", "Cabin.png"]),
        ]:
            sort.select_option(order)
            expect(items).to_have_count(3)
            for i, name in enumerate(expected):
                expect(items.nth(i)).to_have_attribute("title", re.compile(re.escape(name)+"$"))
        expect(gallery.locator(".mediaSize")).to_have_count(3)
        expect(gallery.locator("#galleryGrid h3")).to_have_count(0)
        search.fill("julian")
        expect(items).to_have_count(1)
        expect(items).to_contain_text("Julian Ross")
        search.fill("Maya")
        expect(items).to_have_count(2)
        options.click()
        expect(options).to_have_attribute("aria-expanded","true")
        # Focusing a parent between a button's pointerdown and click must not close filters.
        gallery.dispatch_event("focusin")
        expect(gallery.locator("#galleryOptions")).to_be_visible()
        gallery.locator("#mediaChat").click()
        gallery.locator("#pickerBack").click()
        expect(gallery.locator("#galleryOptions")).to_be_visible()
        gallery.locator("#mediaChat").click()
        gallery.locator("#conversationSearch").fill("maya")
        expect(gallery.locator("#conversationList [role=option]").first).to_have_accessible_name("Maya Chen")
        gallery.locator("#conversationSearch").press("Enter")
        expect(gallery.locator("#mediaChat")).to_contain_text("Maya Chen")
        gallery.locator("#mediaDirection").select_option("sent")
        expect(items).to_have_count(1)
        expect(items.first).to_have_attribute("title", re.compile("Sunset.mp4$"))
        gallery.get_by_role("button", name="Photos", exact=True).click()
        expect(gallery.locator("#galleryStatus")).to_contain_text("No photos")
        expect(save).to_be_disabled()
        expect(options).to_have_attribute("aria-expanded","false")
        options.click()
        clear.click()
        expect(sort).to_have_value("smallest")
        expect(search).to_have_value("")
        expect(items).to_have_count(3)
        sort.select_option("newest")
        expect(gallery.locator("#galleryGrid h3")).to_have_text("December 2026")
        options.click()
        dates = gallery.locator("#mediaDate")
        dates.select_option("7")
        expect(gallery.locator("#mediaStart")).to_be_hidden()
        assert page.evaluate("() => mediaStart.value === iso(localDay(iso(Date.now()),-6)) && mediaEnd.value === iso(Date.now())")
        dates.select_option("custom")
        gallery.locator("#mediaStart").fill("2026-12-22")
        gallery.locator("#mediaEnd").fill("2026-12-21")
        expect(gallery.locator("#mediaDateError")).to_be_visible()
        expect(gallery.locator("#galleryStatus")).to_contain_text("Check the date range")
        expect(items).to_have_count(0)
        gallery.locator("#mediaEnd").fill("2026-12-22")
        expect(gallery.locator("#mediaDateError")).to_be_hidden()
        expect(items).to_have_count(2)
        gallery.locator("#mediaDirection").select_option("received")
        gallery.locator("#mediaChat").click()
        gallery.get_by_role("option", name="Julian Ross", exact=True).click()
        options.click()
        expect(gallery.locator("#galleryOptions")).to_be_hidden()
        expect(gallery.locator("#mediaFilterCount")).to_have_text("3")
        expect(gallery.locator("#galleryScope")).to_contain_text("1 item")
        expect(items).to_have_count(1)
        expect(save).to_contain_text("Export Matches")
        page.locator("#libraryMenu").click()
        page.locator("#reload").click()
        expect(page.locator("#allMedia")).to_be_enabled()
        expect(gallery).to_be_visible()
        expect(gallery.locator("#mediaChat")).to_contain_text("Julian Ross")
        expect(items).to_have_count(1)
        download_media(["Night.mp4"])
        other = gallery.locator(".mediaItem").filter(has_text="Julian Ross")
        other.hover()
        other.locator(".locate").click()
        expect(page.locator("#name")).to_have_text("Julian Ross")
        expect(page.locator(".message.chosen .videoTile")).to_be_in_viewport()
        page.keyboard.press("Control+Shift+g")
        expect(gallery).to_be_visible()
        expect(items).to_have_count(3)
        expect(clear).to_be_hidden()
        expect(sort).to_have_value("newest")
        gallery.locator(".mediaItem").first.locator(".enlarge").click()
        page.locator("#goToMessage").click()
        expect(page.locator("#name")).to_have_text("Maya Chen")
        page.locator("#person").click()
        expect(page.locator("#peopleDialog[open] #galleryView")).to_be_visible()
        page.locator("#pin").click()
        expect(page.locator("#pinned .chat")).to_have_count(1)
        page.locator("#first").click()
        expect(page.get_by_text("I saved you a seat",exact=False)).to_be_in_viewport()
        page.locator("#day").click()
        page.locator("#date").fill("2021-04-01")
        page.get_by_role("button",name="Jump to message").click()
        expect(page.locator("#day")).to_contain_text("2021")
        page.locator("#allMedia").click()
        page.locator("#pinned .chat").click()
        expect(gallery).to_be_hidden()
        expect(page.locator("#day")).to_contain_text("2021")
        page.locator("#find").click()
        page.locator("#query").fill("observatory")
        expect(page.locator("#results")).to_have_text("1 of 1",timeout=30000)
        expect(page.locator("mark")).to_be_in_viewport()
        assert page.locator(".row").count() < 60
        page.locator("#export").click()
        page.locator("#format").select_option("json")
        with page.expect_download(timeout=30000) as event:
            page.locator("#download").click()
        file = Path(directory)/"synthetic.json"
        event.value.save_as(file)
        records = json.loads(file.read_bytes())
        assert len(records)==28461
        assert records[-1]["text"]=="Wouldn’t have it any other way."
        page.locator("#closeFind").click()
        page.locator("#allMedia").click()
        page.keyboard.press("Control+f")
        expect(search).to_be_focused()
        page.keyboard.press("Control+k")
        expect(page.locator("#filter")).to_be_focused()
        page.locator("#filter").fill("OBSERVATORY")
        expect(page.locator("#hits .hit")).to_have_count(14)
        expect(page.locator("#hits .hit").first).to_contain_text("Sofia Patel")
        expect(page.locator("#list .chat")).to_have_count(0)
        expect(gallery).to_be_visible()
        page.locator("#hits .hit").filter(has_text="Julian Ross").click()
        expect(gallery).to_be_hidden()
        expect(page.locator("#name")).to_have_text("Julian Ross")
        expect(page.locator(".message.chosen mark")).to_have_text("observatory")
        expect(page.locator(".message.chosen mark")).to_be_in_viewport()
        page.locator("#allMedia").click()
        expect(page.locator("#hits [aria-current=true]")).to_have_count(0)
        page.keyboard.press("Escape")
        expect(page.locator("#hits [aria-current=true]")).to_contain_text("Julian Ross")
        page.locator("#filter").fill("cabin for the weekend")
        expect(page.locator("#hits .hit")).to_have_count(14)
        page.locator("#hits .hit").filter(has_text="Julian Ross").click()
        expect(page.locator(".message.chosen mark")).to_have_text("cabin for the weekend")
        expect(page.locator(".message.chosen mark")).to_be_in_viewport()
        page.locator("#filter").fill("coffee")
        expect(page.locator(".message.chosen")).to_have_count(0)
        expect(page.locator("#moreMessages")).to_be_visible()
        initial = page.locator("#hits .hit").count()
        page.locator("#moreMessages").click()
        expect(page.locator("#hits .hit").nth(initial)).to_be_attached()
        page.locator("#filter").fill("no match in this archive")
        expect(page.locator("#searchState")).to_have_text("No matching messages")
        page.locator("#filter").fill("blueberry pancakes")
        page.locator("#filter").press("Enter")
        expect(page.locator(".message.chosen mark")).to_have_text("Blueberry pancakes")
        page.locator("#filter").press("Escape")
        expect(page.locator("#messageResults")).to_be_hidden()
        page.locator("#filter").fill("Julian Ross")
        page.locator("#list .chat").filter(has_text="Julian Ross").click()
        expect(page.locator("#name")).to_have_text("Julian Ross")
        page.locator("#filter").fill("Sofia Patel")
        page.locator("#list .chat").filter(has_text="Sofia Patel").click()
        expect(page.locator(".mine.sms").first).to_be_attached()
        page.locator("#allMedia").click()
        page.locator("#filter").fill("")
        page.locator("#list .chat").filter(has_text="Julian Ross").click()
        expect(gallery).to_be_hidden()
        expect(page.locator("#name")).to_have_text("Julian Ross")
        page.locator("#list .chat").filter(has_text="Sofia Patel").click()
        expect(page.locator("#name")).to_have_text("Sofia Patel")
        # Near the breakpoint the sidebar uses part of the window's width.
        page.set_viewport_size({"width":761,"height":710})
        page.locator("#allMedia").click()
        expect(page.locator("#sidebar")).to_be_visible()
        expect(search).to_be_hidden()
        expect(gallery.locator("#findMedia")).to_be_visible()
        gallery.locator("#mediaSidebar").click()
        expect(page.locator("#sidebar")).to_be_hidden()
        expect(search).to_be_visible()
        gallery.locator("#mediaSidebar").click()
        expect(page.locator("#sidebar")).to_be_visible()
        page.keyboard.press("Escape")
        expect(gallery).to_be_hidden()
        page.set_viewport_size({"width":390,"height":790})
        expect(page.locator("#last")).to_be_in_viewport()
        page.locator("#person").click()
        expect(page.locator("#galleryStatus")).to_contain_text("No photos or videos")
        page.keyboard.press("Escape")
        page.keyboard.press("Control+Shift+g")
        expect(gallery.locator(".mediaCaption")).to_have_count(3)
        expect(page.locator("#sidebar")).to_be_hidden()
        gallery.locator("#mediaSidebar").click()
        expect(page.locator("#allMedia")).to_be_visible()
        page.locator("#allMedia").click()
        expect(page.locator("#sidebar")).to_be_hidden()
        expect(search).to_be_hidden()
        gallery.locator("#findMedia").click()
        expect(search).to_be_focused()
        search.fill("Maya")
        search.press("Enter")
        expect(search).to_be_hidden()
        expect(items).to_have_count(2)
        options.click()
        clear.click()
        expect(items).to_have_count(3)
        sort.select_option("largest")
        options.click()
        gallery.locator("#mediaDirection").select_option("received")
        expect(items).to_have_count(2)
        assert gallery.evaluate("d => d.scrollWidth === d.clientWidth")
        expect(dates).to_be_in_viewport()
        gallery.locator("#mediaChat").click()
        expect(gallery.locator("#conversationMenu")).to_be_in_viewport()
        assert gallery.locator("#conversationMenu").evaluate("m=>m.clientWidth<=350 && m.scrollWidth===m.clientWidth")
        page.keyboard.press("Escape")
        expect(gallery).to_be_visible()
        page.keyboard.press("Escape")
        expect(gallery.locator("#galleryOptions")).to_be_hidden()
        expect(gallery.locator("#galleryScope")).to_have_text("2 items · Received")
        assert gallery.evaluate("""d => {
            const grid = d.querySelector("#galleryGrid").getBoundingClientRect();
            const pane = d.getBoundingClientRect();
            return grid.top - pane.top <= 112 && pane.width === innerWidth && pane.height === innerHeight;
        }""")
        page.keyboard.press("Escape")
        expect(gallery).to_be_hidden()

        # Exercise the packaged welcome screen with a fake native bridge.
        # No actual picker, system settings, clipboard or user database is used.
        desktop = browser.new_page(viewport={"width":720,"height":424})
        desktop.on("pageerror", lambda e: errors.append(str(e)))
        desktop.add_init_script("""
            window.actions = [];
            window.replies = [];
            window.contactRequests = [];
            Object.defineProperty(window, "webkit", {value: {messageHandlers: {threadline: {
                postMessage: async ({action, data}) => {
                    window.actions.push(action);
                    if (action === "contacts") window.contactRequests.push(data.enabled);
                    return JSON.stringify(window.replies.shift());
                }
            }}}});
        """)
        desktop.goto(link)
        denied = {"error":"No permission", "needsAccess":True}
        desktop.evaluate("items => window.replies.push(...items)", [denied, {"value":None}])
        desktop.locator("#open").click()
        expect(desktop.locator("#open")).to_be_enabled()
        expect(desktop.locator("#accessDialog")).to_be_hidden()
        assert desktop.evaluate("window.actions") == ["open", "authorize"]
        desktop.evaluate("items => window.replies.push(...items)", [denied, denied])
        desktop.locator("#open").click()
        expect(desktop.locator("#settingsNotes")).to_be_visible()
        expect(desktop.locator("#settings")).to_be_visible()
        assert desktop.evaluate("window.actions") == ["open", "authorize"] * 2
        desktop.evaluate("window.replies.push({error:'Database is busy'})")
        desktop.locator("#retry").click()
        expect(desktop.locator("#explain")).to_have_text("Database is busy")
        expect(desktop.locator("#settings")).to_be_hidden()
        expect(desktop.locator("#authorize")).to_be_visible()
        desktop.keyboard.press("Escape")
        desktop.locator("#privacy").click()
        expect(desktop.locator("#privacyNotes")).to_be_visible()
        desktop.evaluate("window.replies.push({value:null})")
        desktop.locator("#authorize").click()
        expect(desktop.locator("#open")).to_be_enabled()
        assert desktop.evaluate("window.actions") == ["open", "authorize"] * 3
        assert desktop.evaluate("window.contactRequests") == []

        # An allowed lookup should label the very first sidebar and conversation.
        desktop.set_viewport_size({"width":1100,"height":720})
        phone = "+12065550123"
        now = 1741000000000

        def chat_rows(name):
            return [dict(id=1, title=name, members=[phone], identifier=phone, service="iMessage",
                         participants=[dict(handle=phone, name=name)], count=1, first=now, last=now,
                         preview="Fictional greeting", group=False)]

        def thread(name, files=None):
            return [{"value":[[1, now]]}, {"value":[dict(id=1, time=now, me=False, handle=phone,
                    author=name, text="Fictional greeting", kind="message", files=files or [])]}]

        def queue(*items):
            desktop.evaluate("items => window.replies.push(...items)", list(items))

        opened = {"value":{"chats":chat_rows(phone), "demo":False, "media":False}}
        contacts = chat_rows("Alex Lee")
        contacts += [dict(contacts[0],id=2,title=", ".join(["Very Long Group"]*50),group=True,
                          participants=[dict(handle="+12065550987",name="Robin Chen")],members=["+12065550987"],
                          identifier="group-conversation"),
                     dict(contacts[0],id=3,title="+12065550000",members=["+12065550000"],
                          identifier="+12065550000",participants=[dict(handle="+12065550000",name="+12065550000")])]
        queue(denied, opened, {"value":contacts}, *thread("Alex Lee"))
        desktop.locator("#open").click()
        expect(desktop.locator("#name")).to_have_text("Alex Lee")
        expect(desktop.locator("#list")).to_contain_text("Alex Lee")
        expect(desktop.locator("#contacts")).to_have_text("Hide Names")
        expect(desktop.locator("#contacts")).to_have_attribute("aria-pressed", "true")
        queue({"value":{"items":[],"before":None}}, {"value":{"items":[],"before":None}})
        desktop.locator("#allMedia").click()
        desktop.locator("#toggleMediaFilters").click()
        desktop.locator("#mediaChat").click()
        expect(desktop.locator("#conversationList [role=option]").nth(1)).to_contain_text("Alex Lee")
        assert desktop.locator("#conversationMenu").evaluate("m=>m.offsetWidth<=350 && m.scrollWidth===m.clientWidth")
        desktop.locator("#conversationSearch").fill("206-555-0123")
        named = desktop.locator("#conversationList [role=option]")
        expect(named).to_have_count(1)
        expect(named).to_contain_text("Alex Lee")
        expect(named).to_contain_text(phone)
        desktop.keyboard.press("Enter")
        expect(desktop.locator("#mediaChat")).to_contain_text("Alex Lee · "+phone)
        desktop.keyboard.press("Escape")
        desktop.keyboard.press("Escape")
        desktop.locator("#export").click()
        expect(desktop.locator("#names")).not_to_be_checked()
        desktop.keyboard.press("Escape")
        for button in ("contacts", "reload"):
            queue({"value":chat_rows(phone)}, *thread(phone))
            if button == "reload":
                desktop.locator("#libraryMenu").click()
            desktop.locator("#"+button).click()
            expect(desktop.locator("#contacts")).to_be_enabled()
            expect(desktop.locator("#name")).to_have_text(phone)
        assert desktop.evaluate("window.contactRequests") == [True, False]

        # Simulate an unavailable Messages attachment, then a downloadable
        # placeholder. No Messages app or cloud storage is involved in this test.
        desktop.reload()
        files = [dict(id=2, name="Weekend.jpg", mime="image/jpeg")]
        desktop.evaluate("""window.photoState = "missing";
            const api = window.webkit.messageHandlers.threadline;
            const post = api.postMessage;
            api.postMessage = async request => {
                const {action} = request;
                if (!["openMessages","thumbnail","downloadPhoto"].includes(action))return post(request);
                window.actions.push(action);
                if(action === "openMessages") return JSON.stringify({value:true});
                if(action === "downloadPhoto") {
                    window.photoState = "ready";
                    return JSON.stringify({value:{state:"downloading"}});
                }
                return JSON.stringify({value:{state:window.photoState,mime:"image/png",
                  bytes:"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="}});
            }; void 0;""")
        queue({"value":dict(opened["value"], media=True)}, {"value":chat_rows("Alex")}, *thread("Alex", files))
        desktop.locator("#open").click()
        expect(desktop.locator(".photoTile")).to_contain_text("Photo not on this Mac")
        desktop.get_by_role("button", name="Open Messages", exact=True).click()
        desktop.evaluate("window.photoState='cloud'; window.dispatchEvent(new Event('focus'))")
        download = desktop.locator(".photoTile").get_by_role("button", name="Download")
        expect(download).to_be_visible()
        assert "downloadPhoto" not in desktop.evaluate("window.actions")
        download.click()
        expect(desktop.locator(".photoTile")).to_contain_text("Downloading")
        expect(desktop.locator(".photoTile img")).to_be_visible()
        assert desktop.evaluate("window.actions").count("downloadPhoto") == 1

        # Large galleries request only visible thumbnails. Scrolling fetches
        # another page, then closing releases the gallery’s DOM and its work.
        desktop.evaluate("""() => {
            const api = window.webkit.messageHandlers.threadline;
            const post = api.postMessage;
            window.thumbnailCount = 0;
            window.galleryRequests = [];
            window.exportRequests = [];
            api.postMessage = async req => {
                if(req.action==="thumbnail")window.thumbnailCount++;
                if(req.action==="exportMedia"){
                    window.exportRequests.push(req.data);
                    return JSON.stringify({value:null});
                }
                if(req.action!=="gallery")return post(req);
                window.galleryRequests.push(req.data);
                if(window.galleryRequests.length===1)await new Promise(resolve=>window.loaded=resolve);
                const second = !!req.data.before;
                const items = Array.from({length:second?2:72}, (_,i)=>({
                  chat:1, message:1, time:1741000000000, name:"Sample.jpg", kind:"photo",
                  id:i+(second?75:3), author:"Alex", me:false
                }));
                return JSON.stringify({value:{items,before:second?null:["1741000000000",1,1,1]}});
            };
        }""")
        desktop.locator("#allMedia").click()
        expect(desktop.locator("#gallerySkeleton .shimmer").first).to_be_visible()
        expect(desktop.locator("#galleryStatus")).to_be_empty()
        expect(desktop.locator("#saveMedia")).to_be_disabled()
        desktop.evaluate("window.loaded()")
        expect(desktop.locator("#galleryGrid .mediaItem")).to_have_count(72)
        expect(desktop.locator("#gallerySkeleton")).to_be_hidden()
        expect(desktop.locator("#galleryGrid .enlarge").first).to_be_visible()
        assert 0 < desktop.evaluate("window.thumbnailCount") < 72
        desktop.locator("#saveMedia").click()
        expect(desktop.locator("#mediaSaving")).to_be_hidden()
        export_request = desktop.evaluate("window.exportRequests[0]")
        assert export_request["mode"] == "matches" and "before" not in export_request
        assert "selection" not in export_request and "destination" not in export_request
        desktop.locator("#selectMedia").click()
        desktop.locator(".pickMedia").first.click()
        desktop.locator("#galleryViewport").evaluate("v => v.scrollTop = v.scrollHeight")
        expect(desktop.locator("#galleryGrid .mediaItem")).to_have_count(74)
        expect(desktop.locator("#galleryGrid .mediaItem").last.locator(".enlarge")).to_be_visible()
        desktop.locator(".pickMedia").last.click()
        desktop.locator("#saveMedia").click()
        expect(desktop.locator("#mediaSaving")).to_be_hidden()
        assert desktop.evaluate("window.exportRequests[1].selection") == [[1,1,3],[1,1,76]]
        expect(desktop.locator("#galleryScope")).to_have_text("2 selected")
        desktop.locator("#selectMedia").click()
        desktop.locator("#mediaSort").select_option("oldest")
        expect(desktop.locator("#galleryGrid .mediaItem")).to_have_count(72)
        assert desktop.evaluate("window.galleryRequests.at(-1).before") is None
        assert desktop.evaluate("window.galleryRequests.at(-1).sort") == "oldest"
        assert desktop.locator("#galleryViewport").evaluate("v => v.scrollTop") == 0
        desktop.locator("#galleryViewport").evaluate("v => v.scrollTop = v.scrollHeight")
        expect(desktop.locator("#galleryGrid .mediaItem")).to_have_count(74)
        assert desktop.evaluate("window.galleryRequests.at(-1).sort") == "oldest"
        assert desktop.evaluate("window.galleryRequests.at(-1).before") == ["1741000000000",1,1,1]
        desktop.locator("#list .chat").first.click()
        expect(desktop.locator("#galleryGrid .mediaItem")).to_have_count(0)
        expect(desktop.locator("#reader")).to_be_visible()

        # Contacts denial never blocks library access, and sample data stays isolated.
        desktop.reload()
        queue(opened, {"error":"Contacts unavailable"}, *thread(phone))
        desktop.locator("#database").click()
        expect(desktop.locator("#rows")).to_contain_text("Fictional greeting")
        expect(desktop.locator("#name")).to_have_text(phone)
        expect(desktop.locator("#contacts")).to_have_text("Use Contacts")
        expect(desktop.locator("#accessDialog")).to_be_hidden()
        assert desktop.evaluate("window.contactRequests") == [True]
        desktop.reload()
        queue({"value":{"chats":chat_rows("Sample"), "demo":True, "media":False}}, *thread("Sample"))
        desktop.locator("#sample").click()
        expect(desktop.locator("#rows")).to_contain_text("Fictional greeting")
        expect(desktop.locator("#contacts")).to_be_hidden()
        assert desktop.evaluate("window.contactRequests") == []
        assert not errors,errors
        browser.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)
