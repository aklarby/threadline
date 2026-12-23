"""Loopback only. Every private endpoint requires the per-run secret."""
import hmac
import json
import secrets
import shutil
import sqlite3
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from socketserver import TCPServer
from urllib.parse import parse_qs, quote
from . import export, media as gallery_media, service

ASSETS = files("threadline").joinpath("static")
ROUTES = {"/": ("index.html","text/html"), "/app.js": ("app.js","text/javascript"),
          "/gallery.js": ("gallery.js","text/javascript"),
          "/style.css": ("style.css","text/css"), "/icon.png": ("icon.png","image/png")}
ACCESS = ("Can't open the Messages database. Check the file path and your terminal’s permission "
          "to read the Messages folder. You can also open a saved database with --db.")


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, source):
        self.source = source
        self.secret = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", 0), Handler)
        self.host = f"{self.server_name}:{self.server_port}"
        self.url = "http://"+self.host+"/#"+self.secret

    def server_bind(self):
        # HTTPServer normally performs a reverse lookup here. The viewer only
        # serves the numeric loopback address and can start without a resolver.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address

    def handle_error(self, request, client_address):
        print("A local request failed. Retry in the viewer.", file=sys.stderr)


class Handler(BaseHTTPRequestHandler):
    server_version = "Threadline"
    sys_version = ""

    def log_message(self, *args):
        pass  # Never log identifiers, message text, paths or the access token.

    def setup(self):
        super().setup()
        self.connection.settimeout(45)
        self.started = False

    def headers_for(self, mime, length=None, status=200, download=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control","private, no-store")
        self.send_header("Referrer-Policy","same-origin")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' blob:; media-src blob:; "
                         "frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
        if length is not None:
            self.send_header("Content-Length", str(length))
        if download:
            self.send_header("Content-Disposition","attachment; filename*=UTF-8''"+quote(download,safe=""))
        self.end_headers()
        self.started = True

    def respond(self, data, status=200):
        encoded = json.dumps(data, ensure_ascii=False, separators=(",",":")).encode()
        self.headers_for("application/json", len(encoded), status)
        self.wfile.write(encoded)

    def fail(self, status, message="Request denied"):
        if not self.started:
            self.respond(dict(error=message),status)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in ROUTES:
            return self.fail(404)
        file, mime = ROUTES[self.path]
        raw = (ASSETS/file).read_bytes()
        self.headers_for(mime+"; charset=utf-8" if mime.startswith("text/") else mime, len(raw))
        self.wfile.write(raw)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if self.headers.get("Host") != self.server.host or origin != "http://"+self.server.host:
            return self.fail(403)
        try:
            length = int(self.headers.get("Content-Length", "-1"))
            limit = 8*1024*1024 if self.path == "/media-export" else 32768
            if not 0 < length < limit:
                return self.fail(400)
            raw = self.rfile.read(length).decode("utf-8")
            form = self.headers.get_content_type()=="application/x-www-form-urlencoded"
            if form:
                data = {k:v[0] for k,v in parse_qs(raw,max_num_fields=12).items()}
                token = data.pop("token","")
            elif self.headers.get_content_type()=="application/json":
                data = json.loads(raw)
                token = self.headers.get("X-Threadline","")
            else:
                return self.fail(415)
            if not isinstance(data, dict) or not hmac.compare_digest(token.encode(), self.server.secret.encode()):
                return self.fail(403)
            self.route(data,form)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except (ValueError, TypeError, OverflowError, KeyError, UnicodeError):
            self.fail(400, "Invalid request, unsupported database or invalid date range.")
        except (sqlite3.OperationalError, PermissionError, FileNotFoundError):
            self.fail(422, ACCESS)
        except (sqlite3.DatabaseError, OSError):
            self.fail(422, "The database or file couldn't be read. Check its format and permissions.")

    def route(self, data, form):
        src = self.server.source
        if self.path == "/info":
            return self.respond(dict(demo=src.demo))
        if self.path in ("/preview", "/video"):
            result = service.preview(src, data["id"], video=self.path == "/video")
            if not result:
                return self.fail(404, "Preview unavailable")
            file, mime = result
            # A grid can request many posters. Enforce the smaller automatic
            # read limit against the actual file, even if chat.db is stale.
            if self.path == "/video" and data.get("poster") and file.stat().st_size > 16*1024*1024:
                return self.fail(413, "Open the video to play it.")
            with file.open("rb") as f:
                self.headers_for(mime, file.stat().st_size)
                shutil.copyfileobj(f, self.wfile)
            return
        if self.path == "/media-export" and form:
            options = json.loads(data["options"])
            if not isinstance(options, dict):
                return self.fail(400)
            with src.open(include_names=False) as reader:
                files = gallery_media.plan(reader, options)
            self.headers_for("application/zip",download="Threadline Media.zip")
            gallery_media.write_zip(src, files, self.wfile)
            return
        with src.open() as reader:
            if self.path in ("/chats", "/index", "/read", "/search", "/gallery"):
                return self.respond(service.query(reader, self.path[1:], data))
            if self.path == "/export" and form:
                fmt = data["format"]
                if fmt not in export.FORMATS:
                    return self.fail(400)
                bulk, media = data["id"] == "all", data.get("media") == "yes"
                chats = reader.chats()
                if not bulk:
                    chats = [c for c in chats if c["id"] == int(data["id"])]
                if not chats:
                    return self.fail(404, "Chat no longer available.")
                low, high = export.bounds(data.get("start"),data.get("end"))
                ext = "zip" if bulk or media else fmt
                name = "All conversations" if bulk else export.safe(chats[0]["title"])
                self.headers_for("application/octet-stream",download=name+"."+ext)
                export.write(reader,chats,fmt,self.wfile,low,high,media,bulk)
                return
            return self.fail(404)


def serve(source, browser=True):
    with LocalServer(source) as server:
        print("Threadline  •  "+("Fictional demo" if source.demo else "Local viewer"))
        print("Private session link. Keep this link to yourself.\n"+server.url, flush=True)
        print("Press Control-C to stop the viewer.", flush=True)
        if browser:
            webbrowser.open(server.url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nViewer stopped.")
