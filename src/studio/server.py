"""Serve the app on loopback and isolate historical study JavaScript on a second origin."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import threading
import time
from urllib.parse import parse_qs, urlsplit, unquote

from src.thermal import thermal_state
from . import PORT
from . import activity, boards, library, records

WEB = Path(__file__).parent / "web"
IP = "127.0.0.1"
HARDEN = "default-src 'none'; base-uri 'none'; object-src 'none'; form-action 'none'; "
STATIC = {
    "index.html",
    "studio.css",
    "app.js",
    "render.js",
    "inspect.js",
    "common.js",
    "icon.svg",
}


class Studio:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.cache = {}
        self.lock = threading.RLock()
        self.started = time.time()

    def snapshot(self, key, period, make):
        with self.lock:
            stamp, value = self.cache.get(key, (0, None))
            if time.monotonic() - stamp > period or value is None:
                value = make()
                self.cache[key] = time.monotonic(), value
            return value

    def status(self):
        thermal = self.snapshot("thermal", 45, thermal_state)
        return self.snapshot("state", 1, lambda: activity.state(self.root, thermal))

    def modify(self, data):
        with self.lock:
            value = records.feedback(self.root, data)
            self.cache.pop("state", None)
            return value

    def get(self, endpoint, params):
        root = self.root
        if endpoint == "ping":
            return dict(
                service="castle-studio",
                started=self.started,
                app=self.app,
                media=self.media,
            )
        if endpoint == "state":
            return self.status()
        if endpoint == "library":
            return self.snapshot(
                "library",
                2 if params.get("fresh") else 30,
                lambda: library.library(root),
            )
        if endpoint == "buildings":
            return self.snapshot("buildings", 60, lambda: library.buildings(root))
        if endpoint == "cameras":
            return self.snapshot("cameras", 10, lambda: library.cameras(root))
        if endpoint == "views":
            return self.snapshot("views", 1, lambda: library.feature_views(root))
        if endpoint == "job":
            row = next(
                (j for j in activity.jobs(root) if j["id"] == params.get("id")), None
            )
            if not row:
                raise FileNotFoundError
            return activity.describe(root, row, inspect=True)
        if endpoint == "board":
            name = params["file"]
            path = library.resource(root, name, document=True)
            return boards.board(root, path)
        if endpoint == "document":
            return library.document(root, params["file"])
        if endpoint in activity.OUTPUTS:
            output = activity.OUTPUTS[endpoint]
            if endpoint == "scoring" and params.get("run"):
                output = (
                    "build/visual-score/runs/"
                    + records.identifier(params["run"])
                    + "/latest.json"
                )
            result = records.read(records.inside(root, output), limit=16000000)
            if result is None:
                raise FileNotFoundError
            return result
        raise FileNotFoundError


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

    def __init__(self, studio, port, *, isolated):
        self.studio = studio
        self.isolated = isolated
        super().__init__((IP, port), Handler)
        self.host = f"{IP}:{self.server_port}"


def pair(root, port=PORT):
    data = Studio(root)
    primary = LocalServer(data, port, isolated=False)
    try:
        frame = LocalServer(data, port + 1 if port else 0, isolated=True)
    except Exception:
        primary.server_close()
        raise
    data.app = "http://" + primary.host
    data.media = "http://" + frame.host
    return primary, frame


def serve(root, port=PORT):
    primary, frame = pair(root, port)
    with primary, frame:
        thread = threading.Thread(target=frame.serve_forever, daemon=True)
        thread.start()
        print("Castle Studio", primary.studio.app, flush=True)
        try:
            primary.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            frame.shutdown()
            thread.join()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "CastleStudio/1"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, *args):
        # Keep the resident service quiet. In particular, never log review paths or notes.
        pass

    @property
    def studio(self):
        return self.server.studio

    def allowed(self):
        return (
            self.headers.get_all("Host") == [self.server.host]
            and self.headers.get("Sec-Fetch-Site", "none")
            in ("none", "same-site", "same-origin")
            and self.headers.get("Origin") in (None, self.studio.app, self.studio.media)
            and self.path.startswith("/")
            and not self.path.startswith("//")
        )

    def headers_for(self, status, size, mime, *, cache="no-store", etag=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-site")
        self.send_header("Cache-Control", cache)
        if etag:
            self.send_header("ETag", etag)
        if self.server.isolated:
            policy = (
                f"frame-ancestors {self.studio.app} 'self'; "
                "img-src 'self' data: blob:; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; font-src 'self' data:; connect-src 'self'; "
                "frame-src 'self'; worker-src 'self' blob:;"
            )
        else:
            policy = (
                f"frame-ancestors 'none'; frame-src {self.studio.media}; "
                f"script-src 'self'; img-src 'self' {self.studio.media} data:; "
                "style-src 'self' 'unsafe-inline'; connect-src 'self'; font-src 'self'"
            )
        self.send_header("Content-Security-Policy", HARDEN + policy)
        self.end_headers()

    def send(self, data, mime="text/plain; charset=utf-8", status=200):
        if isinstance(data, str):
            data = data.encode()
        self.headers_for(status, len(data), mime)
        if self.command != "HEAD":
            self.wfile.write(data)

    def reply(self, data):
        self.send(
            json.dumps(data, separators=(",", ":"), allow_nan=False),
            "application/json; charset=utf-8",
        )

    def send_file(self, path):
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix == ".js":
            mime = "application/javascript"
        if path.suffix == ".html":
            content = path.read_text(errors="replace")
            if self.server.isolated:
                # The bridge runs before legacy handlers. Preserve the original page and its relative URLs.
                tag = (
                    '<script src="/bridge.js" data-app="'
                    + self.studio.app
                    + '"></script>'
                )
                pos = re.match(
                    r"\s*(?:<!doctype[^>]*>\s*)?(?:<html[^>]*>\s*)?(?:<head\b[^>]*>)?",
                    content,
                    re.I,
                ).end()
                content = content[:pos] + tag + content[pos:]
                content = content.replace(self.studio.root.as_uri() + "/", "/file/")
            else:
                content = content.replace("__MEDIA__", self.studio.media)
            return self.send(content, "text/html; charset=utf-8")
        with path.open("rb") as f:
            stats = os.fstat(f.fileno())
            etag = f'"{stats.st_size:x}-{stats.st_mtime_ns:x}"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.end_headers()
                return
            self.headers_for(
                200, stats.st_size, mime, cache="private, no-cache", etag=etag
            )
            if self.command != "HEAD":
                shutil.copyfileobj(f, self.wfile, 256 * 1024)

    def get(self):
        url = urlsplit(self.path)
        name = unquote(url.path[1:], errors="strict")
        if self.server.isolated:
            if name == "bridge.js":
                return self.send_file(WEB / "bridge.js")
            if not name.startswith("file/"):
                raise FileNotFoundError
            local = name[5:]
            path = library.resource(
                self.studio.root, local, document=local.endswith(".pdf")
            )
            return self.send_file(path)
        if name.startswith("image/"):
            image = library.resource(self.studio.root, name[6:])
            if image.suffix.lower() not in boards.IMAGES:
                raise FileNotFoundError
            return self.send_file(image)
        if name.startswith("api/"):
            params = {
                k: v[0] for k, v in parse_qs(url.query, max_num_fields=10).items()
            }
            return self.reply(self.studio.get(name[4:], params))
        if name == "":
            name = "index.html"
        if name not in STATIC:
            raise FileNotFoundError
        return self.send_file(WEB / name)

    def post(self):
        self.close_connection = True
        if (
            self.server.isolated
            or self.path != "/api/feedback"
            or self.headers.get("Origin") != self.studio.app
            or self.headers.get("X-Castle-Studio") != "1"
            or self.headers.get_content_type() != "application/json"
            or "Transfer-Encoding" in self.headers
            or len(self.headers.get_all("Content-Length", [])) != 1
        ):
            return self.send("Forbidden", status=403)
        size = int(self.headers["Content-Length"])
        if not 0 < size <= 32768:
            return self.send("Check the note length", status=413)
        data = json.loads(self.rfile.read(size))
        if not isinstance(data, dict):
            raise ValueError
        return self.reply(self.studio.modify(data))

    def serve_request(self):
        try:
            if not self.allowed():
                self.close_connection = True
                return self.send("Local access only", status=403)
            if self.command == "POST":
                return self.post()
            return self.get()
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except (FileNotFoundError, PermissionError, IsADirectoryError):
            self.send("Evidence unavailable at this path", status=404)
        except (
            KeyError,
            TypeError,
            IndexError,
            ValueError,
            RecursionError,
            OverflowError,
        ):
            self.send("Invalid or unavailable study record", status=400)
        except OSError:
            self.send("Could not read the local evidence", status=503)

    do_GET = do_HEAD = do_POST = serve_request
