"""The API behind HTTP, with the safety rules listed below. apps/panel/server.py adds the page's files to
the same handler; `python3 -m apps.api serve` runs the API alone. (Named web.py, not http.py, so it can never shadow the standard library.)

  - It listens on 127.0.0.1 only (the caller binds it).
  - It answers only requests whose Host names this PC and its port, which stops DNS rebinding.
  - A write needs a JSON body and, from a browser, an Origin of this page: a form post or another site's page cannot
    write here.
  - A file upload needs its own body type and a header of its own (X-File-Name), so a browser asks first (a CORS
    preflight) and this server never says yes.
"""
from __future__ import annotations

import contextlib  # an old upload's piece that will not go
import gzip  # the state, compressed for a browser that takes it
import hashlib  # the state's ETag
import http.server  # the server
import json  # bodies
import logging  # errors to the log
import os  # OFFEROWL_ALLOWED_HOSTS, and an upload's own file name
import re  # a file name's control characters
import shutil  # the room a spooled upload needs, and its copy out
import threading  # an upload's own file name
import time  # how long a refused body is read, how old an upload's piece is
import urllib.error  # the kit's refusals
import urllib.parse  # paths and queries
import urllib.request  # the kit, reached in this process
from pathlib import Path  # the folder an upload is written to

from .core.routing import JSON, FileStream, HeadAnswer, dumps  # the answers' shapes
from .routes import Router  # the API's table, the gateway's

MAX_JSON = 2_000_000  # bytes of a JSON request


class BodyTooLarge(Exception):
    """A JSON body over MAX_JSON: answered 413 body_too_large."""


def no_constant(name: str):
    """json.loads' parse_constant: NaN, Infinity and -Infinity are no JSON, which Python reads all the same; a setting of NaN
    was answered ok and kept nothing. Refused as a body that is no JSON."""
    raise ValueError("json")  # 400 bad_request, what "json"
MAX_UPLOAD = 60_000_000  # bytes of one uploaded file
MAX_BACKUP = 4_000_000_000  # bytes of a workspace's backup, which holds every file and document: a real one passed 500 MB, which was refused; as much as a backup may unpack to (backup.MAX_UNPACKED)
MAX_PHOTO = 10_000_000  # bytes of a resume photo: a phone's full-size picture fits
SPOOL_SPARE = 64_000_000  # bytes a spooled upload leaves free on its disk (a backup to restore), as the backup leaves (library/backup.SPARE)
GZIP_MIN = 1024  # bytes below which compressing costs more than it saves
GZIP_LEVEL = 6  # zlib's usual trade: a few milliseconds for a 100 KB state, a quarter of its bytes
log = logging.getLogger("offerowl.api")  # the API's log
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; "
       "media-src 'self' blob:; "  # a practice answer played back from its recording in the page (interview.js), nothing from elsewhere
       "frame-src 'none'; "  # no page in a frame, of this address or another: the previews (a deck, a saved web page) are written into theirs (srcdoc)
       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")  # nothing loads from elsewhere, nothing frames the page


KIT_BODY_MAX = 32 * 1024 * 1024  # a practice recording passed to the kit: its own cap (transcribe.MAX_BYTES, 30 MiB) and room for the headers
KIT_CSP = "frame-ancestors 'self'; base-uri 'none'; object-src 'none'; form-action 'self'; connect-src 'self'"  # the kit at the panel's address (kit_proxy)
KIT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # straight to the kit on this PC, never through HTTP_PROXY

class ApiHandler(http.server.BaseHTTPRequestHandler):
    """The API's routes over HTTP. Subclasses may answer more GET paths in `extra_get` (the panel's page)."""

    router: Router = None  # set by bind()
    hosts: set = set()  # the Host headers accepted
    origins: set = set()  # the Origins accepted on writes
    server_version = "offerowl"  # no Python version in the headers
    sys_version = ""  # nor the Python build after it
    body_read = False  # set once the request's body is read; a refusal before that reads it first (refuse)
    DRAIN_MAX = 1_000_000  # bytes of a refused request's body read before the answer
    LINGER_MAX = 300_000_000  # bytes of a refused body read and dropped after the answer (the largest upload is 60 MB; a backup's cap is larger, and is left to the reset)
    timeout = 120  # seconds a socket read or write may wait: a client that says a length and stops sending, or a kept-alive
    #                connection nobody uses, lets its thread go (http.server closes the connection on the timeout)

    header_timeout = 10  # seconds the request line and headers may take: a client that opens a connection and never finishes them
    #                      frees its slot in 10 s, not 120, so 80 such sockets cannot keep the panel "busy" for two minutes

    def handle_one_request(self) -> None:
        """One request, with the short timeout for its head; parse_request gives the long one back for the body and the answer."""
        self.connection.settimeout(self.header_timeout)  # also the wait for the next request of a kept-alive connection
        super().handle_one_request()

    def parse_request(self) -> bool:
        """The request line and headers are read: from here the ordinary timeout holds (a body that is slow to come)."""
        ok = super().parse_request()
        self.connection.settimeout(self.timeout)  # a long upload may take its time between pieces
        return ok

    @classmethod
    def bind(cls, router: Router, port: int) -> None:
        """Point the handler at one API and the port it was bound to."""
        cls.router = router  # every request thread shares this one API
        cls.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}  # this PC only
        cls.origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}  # the page's own origins, for writes
        # Behind an Ingress the Host header is the Ingress' own name. The Helm chart lists those names in
        # OFFEROWL_ALLOWED_HOSTS (comma-separated); every other name is still refused.
        for name in filter(None, (h.strip() for h in os.environ.get("OFFEROWL_ALLOWED_HOSTS", "").split(","))):
            cls.hosts.add(name)  # the name as the Ingress sends it
            cls.origins.update({f"https://{name}", f"http://{name}"})  # writes from pages served under that name

    # ------------------------------------------------------------------ plumbing

    def takes_gzip(self) -> bool:
        """The client said it reads gzip (Accept-Encoding), and did not refuse it with q=0. A browser always says so; urllib
        and the panel's own tools do not, and get plain bytes."""
        for part in (self.headers.get("Accept-Encoding") or "").split(","):  # each coding it names
            name, _, params = part.strip().partition(";")  # gzip;q=0.8
            if name.strip().lower() in ("gzip", "*"):  # gzip itself, or any coding
                q = params.strip().lower().replace(" ", "")  # "q=0.5", or "" for no weight
                try:
                    return not q.startswith("q=") or float(q[2:]) > 0  # no weight is 1; q=0 refuses it
                except ValueError:  # a weight that is not a number: taken as given
                    return True
        return False  # not named: plain bytes

    _state_dump = (None, b"", "")  # (the state last sent, its bytes, its tag): a poll answered with that very state (app.state_for_poll) is not dumped and hashed again
    _state_dump_lock = threading.Lock()  # request threads send the state at the same time

    def send_state(self, code: int, body) -> None:
        """The state, which the panel asks for every few seconds: with an ETag, so a poll that finds nothing changed gets a
        304 with no body (If-None-Match), and compressed for a client that takes gzip."""
        if code != 200:  # a failed state: sent as any other answer
            return self.send(code, body)
        with self._state_dump_lock:  # the last state's bytes, when this is that very state
            same, data, tag = type(self)._state_dump  # the state last sent, its bytes and tag
        if same is not body:  # a state made anew (or a window's own copy): its bytes and tag worked out now
            data = dumps(body)  # the bytes the ETag names
            tag = 'W/"' + hashlib.sha1(data).hexdigest()[:20] + '"'  # weak: the same state is the same tag compressed or not
            if isinstance(body, dict) and body.get("app") == "offerowl":  # the state itself (a kit's view is never kept here)
                with self._state_dump_lock:
                    type(self)._state_dump = (body, data, tag)  # for the next poll that gets it
        asked = [t.strip() for t in (self.headers.get("If-None-Match") or "").split(",")]  # the tags the client holds
        if tag in asked or tag[2:] in asked or "*" in asked:  # it holds this very state (a strong spelling of the tag matches too)
            self.send_response(304)  # nothing changed: no body
            self.send_header("ETag", tag)  # the tag it already holds
            self.send_header("Cache-Control", "no-store")  # as every answer: the page asks again itself
            self.send_header("Vary", "Accept-Encoding")  # the bytes depend on the coding asked for
            self.end_headers()  # a 304 has no body
            return
        return self.send(200, data, etag=tag)  # the state itself, compressed by send when the client takes it

    _files: dict = {}  # a page file's path -> (mtime_ns, size, tag, bytes, gzipped bytes or None): read once per change
    _files_lock = threading.Lock()  # request threads ask for the page's files at the same time

    def send_file(self, path: Path, ctype: str) -> None:
        """A file of the page (index.html, a script, a style) with an ETag and `no-cache`: the browser asks every time, so
        the page and its scripts stay in step after an update, and a file it already holds comes back as 304 with no body.
        Compressed for a client that takes gzip (the page's files are 932 KB, 248 KB compressed, which a phone or a panel
        behind an Ingress fetched whole at every load). Read, hashed and compressed once per change of the file."""
        st = path.stat()  # its size and time: a changed file is read again
        key = str(path)
        with self._files_lock:
            hit = self._files.get(key)
        if not hit or hit[0] != st.st_mtime_ns or hit[1] != st.st_size:  # new, or changed since
            raw = path.read_bytes()
            tag = 'W/"' + hashlib.sha1(raw).hexdigest()[:20] + '"'  # weak: the same file is the same tag compressed or not
            zipped = gzip.compress(raw, GZIP_LEVEL, mtime=0) if len(raw) >= GZIP_MIN else None  # a small file goes as it is
            hit = (st.st_mtime_ns, st.st_size, tag, raw, zipped)
            with self._files_lock:
                self._files[key] = hit
        _, _, tag, raw, zipped = hit
        asked = [t.strip() for t in (self.headers.get("If-None-Match") or "").split(",")]  # the tags the browser holds
        same = tag in asked or tag[2:] in asked or "*" in asked  # it holds this very file
        use_zip = not same and zipped is not None and self.takes_gzip()
        data = b"" if same else zipped if use_zip else raw
        self.send_response(304 if same else 200)
        if not same:
            self.send_header("Content-Type", ctype)
        self.send_header("ETag", tag)  # sent back as If-None-Match at the next load
        self.send_header("Vary", "Accept-Encoding")  # the bytes depend on the coding asked for
        if use_zip:
            self.send_header("Content-Encoding", "gzip")
        if not same:
            self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")  # kept, but asked about every time: never a stale script
        self.send_header("X-Content-Type-Options", "nosniff")  # the browser keeps the type, never guesses one
        self.send_header("Referrer-Policy", "no-referrer")  # links to elsewhere carry no address of this PC
        self.send_header("Content-Security-Policy", CSP)  # nothing loads from elsewhere
        try:
            self.end_headers()
            if data and self.command != "HEAD":  # a 304 and a HEAD have no body
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):  # the browser went away first
            pass

    def send(self, code: int, body, ctype: str = JSON, cache: bool = False, etag: str | None = None) -> None:
        """Send one answer. An answer with an ETag (the state) is compressed for a client that takes gzip."""
        if isinstance(body, FileStream):  # a file sent in pieces
            return self.send_stream(code, body, ctype)
        if isinstance(body, HeadAnswer):  # a HEAD's headers, its body never made
            return self.send_head(code, body, ctype)
        data = dumps(body)  # bytes (send_state hands them over already made, and dumps keeps bytes as they are)
        zipped = bool(etag) and len(data) >= GZIP_MIN and self.takes_gzip()  # only the state is compressed (the page polls it)
        if zipped:
            data = gzip.compress(data, GZIP_LEVEL, mtime=0)  # mtime=0: the same state gives the same bytes
        self.send_response(code)  # the status line
        self.send_header("Content-Type", ctype)  # JSON unless the route says otherwise
        if etag:  # the state's tag and how its bytes are coded
            self.send_header("ETag", etag)  # the page sends it back as If-None-Match
            self.send_header("Vary", "Accept-Encoding")  # the bytes depend on the coding asked for
        if zipped:
            self.send_header("Content-Encoding", "gzip")  # the browser unpacks it before the page reads it
        self.send_header("Content-Length", str(len(data)))  # the browser knows where the answer ends
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")  # fonts may be cached, nothing else
        self.send_header("X-Content-Type-Options", "nosniff")  # the browser keeps the type, never guesses one
        self.send_header("Referrer-Policy", "no-referrer")  # links to elsewhere carry no address of this PC
        self.send_header("Content-Security-Policy", CSP)  # nothing loads from elsewhere
        for k, v in (getattr(body, "headers", None) or {}).items():  # a file's own headers (routes.FileAnswer): its name, and a sandbox for a web page
            self.send_header(k, v)  # a second policy adds to the first: both apply
        try:
            self.end_headers()  # the body follows
            if self.command != "HEAD":  # a HEAD request gets the headers only
                self.wfile.write(data)  # the answer itself
        except (BrokenPipeError, ConnectionResetError):  # the client hung up first (a refused request it stopped waiting on): nothing to answer
            self.close_connection = True  # this socket is done; no traceback for a normal end

    def send_head(self, code: int, body: HeadAnswer, ctype: str) -> None:
        """A read's headers for a HEAD, made without its body (core/routing.cheap_head): no length, since none is known."""
        self.send_response(code)  # the status the read would answer
        self.send_header("Content-Type", ctype)  # the type it would send
        self.send_header("Cache-Control", "no-store")  # as every answer here
        self.send_header("X-Content-Type-Options", "nosniff")  # the type kept
        self.send_header("Referrer-Policy", "no-referrer")  # no address of this PC passed on
        self.send_header("Content-Security-Policy", CSP)  # nothing loads from elsewhere
        for k, v in body.headers.items():  # a file's name for Save as
            self.send_header(k, v)  # the file's own
        self.close_connection = True  # no length said: the connection ends with the headers
        try:
            self.end_headers()  # and nothing follows
        except (BrokenPipeError, ConnectionResetError):  # the client went first
            pass  # nothing to answer

    def send_stream(self, code: int, body, ctype: str) -> None:
        """A file sent in pieces of a megabyte, then deleted when it was made for this answer (a backup)."""
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(os.path.getsize(body.path)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CSP)
            for k, v in body.headers.items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                with open(body.path, "rb") as f:
                    shutil.copyfileobj(f, self.wfile, 1 << 20)
        except (BrokenPipeError, ConnectionResetError):  # the client stopped reading
            self.close_connection = True
        finally:
            if body.delete:
                with contextlib.suppress(OSError):
                    os.unlink(body.path)

    def log_message(self, fmt, *args):  # errors only, to the log
        if len(args) > 1 and str(args[1])[:1] in "45":  # only 4xx and 5xx answers are worth a line (a timeout's one-word line is not)
            log.info("%s %s", self.address_string(), fmt % args)  # who asked, and what came back

    def refuse(self, code: int, body: dict, drain: int | None = None) -> None:
        """A refusal sent before the request's body was read. The body is read first, up to a megabyte: a socket closed with
        bytes unread is reset, and on Windows the reset can reach the client before the answer does, which then reads as a
        dropped connection instead of the refusal."""
        left = 0  # bytes of the body still to come after the answer
        if self.command == "POST" and not self.body_read:  # a body that may still be on its way
            try:
                n = int(self.headers.get("Content-Length") or 0)  # its size, as the client says
                if 0 < n <= (drain or self.DRAIN_MAX):  # a small one (or one up to the limit given): read and dropped
                    self.connection.settimeout(10)  # a client that sends less than it said does not hold the thread
                    self.rfile.read(n)
                elif n > 0:  # a large one (a file over its cap): answered first, then the rest is read and dropped
                    left = n
            except (ValueError, OSError):  # a bad length, or a client that stopped sending: answered all the same
                pass
        self.send(code, body)  # the refusal
        if left:  # the client is still sending: reading it out lets it finish and read the answer (closing now reset the connection)
            self.close_connection = True  # nothing after this body is read as a request
            self.body_read = True
            try:
                self.connection.settimeout(5)  # a client that stops sending lets the thread go
                end = time.monotonic() + 30  # and no one holds it longer than this
                while left > 0 and time.monotonic() < end and left <= self.LINGER_MAX:  # a body larger than any upload is left to the reset
                    piece = self.rfile.read(min(left, 1 << 20))
                    if not piece:  # the client closed
                        break
                    left -= len(piece)
            except OSError:  # a client that stopped or went away
                pass

    def length_required(self) -> None:
        """411 for a body sent in chunks (Transfer-Encoding): every write here is read by its Content-Length, which browsers
        always send. The chunks are read to their end first, up to a megabyte, so the answer reaches the client before the
        socket closes (a socket closed with bytes unread is reset), and the connection closes after it."""
        left = self.DRAIN_MAX  # the most read before giving up
        try:
            self.connection.settimeout(10)  # a client that stops sending does not hold the thread
            while left > 0:  # chunk by chunk
                size = int(self.rfile.readline(1024).split(b";")[0].strip() or b"0", 16)  # the chunk's size, in hex
                if size == 0:  # the last chunk: the trailer's lines up to the blank one end the body
                    while self.rfile.readline(1024).strip():
                        pass
                    break
                if size > left:  # more than is worth reading: the socket closes as it is
                    break
                self.rfile.read(size + 2)  # the chunk and its line end
                left -= size
        except (ValueError, OSError):  # a size that is no number, or a client that stopped: answered all the same
            pass
        self.body_read = True  # nothing more is read for this request
        self.close_connection = True  # what is left of the stream is never read as a next request
        self.send(411, {"error": "length_required"})  # the client is told to send a length

    def host_ok(self) -> bool:
        """The Host header names this PC and port (a page of another site cannot read this one by DNS rebinding)."""
        if self.headers.get("Host") in self.hosts:  # 127.0.0.1 or localhost with this port
            return True  # the request may go on
        self.refuse(403, {"error": "host"})  # a rebound name gets nothing
        return False  # the caller stops here

    def cross_site(self, path: str) -> bool:
        """A read another site's page set off: an image, a fetch or a frame pointed at this panel. The answer stays unread
        there, but the work is done all the same (a backup zipped, a kit server started, the agents' commands run), so the
        API and the kits refuse it. The browser names where a request comes from (Sec-Fetch-Site), and a page of another
        origin that fetches sends its Origin. Opening the panel itself from a link elsewhere stays allowed; a client that
        is no browser sends neither header."""
        origin = self.headers.get("Origin")  # a fetch from a page
        if origin and origin not in self.origins:  # of another origin
            return True
        if self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):  # another site, or another port of this PC
            opened = self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Sec-Fetch-Dest") == "document"  # a link followed
            return not opened or path.startswith(("/api/", "/kit/"))  # the page may be opened that way, nothing that does work
        return False

    BODY_WAIT = 10  # seconds a request's body may pause before the request is answered 408 timeout

    def body_length(self) -> int:
        """The body's size as the client says it (Content-Length), 0 when it says none. A length that is no number ("abc"),
        a negative one or a fraction is refused as ValueError("length"): 400 bad_request, what "length" (an upload's
        "abc" was answered as a body that is no JSON)."""
        raw = (self.headers.get("Content-Length") or "").strip()  # as written
        if not raw:  # no length said: no body
            return 0
        if not raw.isdigit():  # "abc", "-5", "1e3", "+5": no length a body has
            raise ValueError("length")
        return int(raw)  # the length

    def timed_out(self) -> None:
        """A body that stopped coming part way (the client said a length, sent less and waited): 408 timeout, and the
        connection closes, since what is left of the stream can never be read as a next request. It was a 500 with a
        traceback in the log."""
        self.body_read = True  # nothing more is read for this request
        self.close_connection = True  # the rest of the stream is never read as a request
        self.send(408, {"error": "timeout"})  # the page says the request stopped coming

    def read_json(self) -> dict:
        """A write's body: same origin, JSON, within the size limit."""
        origin = self.headers.get("Origin")  # browsers send it on writes
        if origin and origin not in self.origins:  # no Origin means a tool, not a page
            raise PermissionError("origin")  # another site's page
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):  # cross-site JSON needs a CORS preflight
            raise PermissionError("type")  # a form post from elsewhere cannot set this type
        n = self.body_length()  # the body's size, as the client says: a length that is no number is refused as "length"
        if n > MAX_JSON:  # more words than any request holds: said as such (it was a reset connection and advice to retry)
            raise BodyTooLarge()
        self.connection.settimeout(min(self.BODY_WAIT, self.timeout or self.BODY_WAIT))  # a body that stops coming frees its thread after 10 s (it held one of the 64 for 120 s)
        raw = self.rfile.read(n)  # the request; a body that stops coming raises TimeoutError, answered 408 (_post)
        self.body_read = True  # nothing left to read for a refusal
        req = json.loads(raw or b"{}", parse_constant=no_constant)  # as JSON, without NaN or Infinity
        if not isinstance(req, dict):  # a list or a number is not a request
            raise ValueError("shape")  # answered as bad_request
        return req  # checked

    def query(self) -> dict:
        """The query's first value per name."""
        return {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).items()}  # name -> value

    # ------------------------------------------------------------------ GET

    def extra_get(self, path: str) -> bool:
        """More GET paths of a subclass (the panel's page and files). True when it answered."""
        return False  # the API alone has none

    def send_error(self, code, message=None, explain=None):  # noqa: D401  (http.server's own: a bad request line, a header too long)
        """Every error as JSON with its code, as every other answer here (http.server sent its own HTML page)."""
        try:
            self.close_connection = True  # a request this broken leaves the stream unreadable
            self.send(code, {"error": {400: "bad_request", 404: "not_found", 405: "method", 408: "timeout", 414: "too_long", 431: "too_long", 501: "method"}.get(code, "bad_request")})
        except Exception:  # noqa: BLE001  the socket is gone: nothing to answer
            pass

    def refuse_method(self):
        """PUT, DELETE, PATCH, OPTIONS and the like: none is a route here."""
        self.send(405, {"error": "method"})

    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_TRACE = do_CONNECT = refuse_method  # noqa: N815

    def do_HEAD(self):  # noqa: N802  (http.server's names)
        self.do_GET()  # the same answer without the body

    def do_GET(self):  # noqa: N802
        if not self.host_ok():  # DNS rebinding is refused first
            return  # the 403 is already sent
        path = urllib.parse.urlsplit(self.path).path  # without the query
        if self.cross_site(path):  # another site's page asking this one to do work
            return self.refuse(403, {"error": "cross_site"})
        if path.startswith("/kit/") or path == "/kit":  # an application's interview kit, at the panel's own address
            return self.kit_proxy("GET")
        try:
            if not path.startswith("/api/") and path != "/health" and self.extra_get(path):  # the page and its files
                return  # answered
        except Exception:  # a bug in a page route: logged, answered
            log.exception("GET %s", path)  # the traceback goes to the log
            return self.send(500, {"error": "unexpected"})  # a general error
        if not path.startswith("/api/") and path != "/health":  # not the API's
            return self.send(404, {"error": "not_found"})  # nothing here
        code, body, ctype = self.router.handle("HEAD" if self.command == "HEAD" else "GET", path, self.query())  # the API answers (a HEAD with a read's own cheap head)
        if not isinstance(body, HeadAnswer) and (path == "/api/v1/state" or path.endswith(("/interview/view", "/interview/deck"))):  # the state, polled every few seconds, and a kit's scripts (megabytes): a 304 when unchanged, compressed when not
            self.send_state(code, body)  # with its ETag
            if path != "/api/v1/state":  # a kit's view or deck: megabytes made for this one answer
                del body  # let go here, not when the thread next runs
                self.router.api.tasks.give_back()  # and handed back to the system
            return
        return self.send(code, body, ctype)  # sent: a file to save names itself (the calendar file, a backup: their routes' own headers)

    # ------------------------------------------------------------------ POST

    def do_POST(self):  # noqa: N802
        try:
            return self._post()
        finally:  # any write (an upload, a photo, a restore too): the next state is made anew
            with contextlib.suppress(Exception):
                self.router.api.state_dirty()

    def _post(self):
        self.body_read = False  # nothing of this request's body read yet
        if not self.host_ok():  # DNS rebinding is refused first
            return  # the 403 is already sent
        if self.headers.get("Transfer-Encoding"):  # a body in chunks with no length: read as none, it ran as an empty request
            return self.length_required()  # and its chunks were left in the stream for the next request to trip on
        path = urllib.parse.urlsplit(self.path).path  # without the query
        if path.startswith("/kit/"):  # the kit's practice writes, from the panel's own page only
            if (self.headers.get("Origin") or "") not in self.origins:
                return self.refuse(403, {"error": "origin"})
            return self.kit_proxy("POST")
        try:  # the body's checks: refusals become 403, bad bodies 400
            route = self.router.upload(path)  # a file upload (a service's table names it): its own body type, which no other site's page can send
            if route is not None:
                return self.upload(route)  # it checks its own headers
            req = self.read_json()  # every other write is JSON
        except PermissionError as exc:  # origin, type or size refused, or the system refusing a file
            if exc.errno is not None:  # the system's own refusal: its words hold a path, which never goes to the page
                log.exception("POST %s", path)  # kept in the log
                return self.send(500, {"error": "unexpected"})  # the page shows a general error
            return self.refuse(403, {"error": str(exc)})  # names the check that refused
        except BodyTooLarge:  # over MAX_JSON: read and dropped up to a limit, so the answer arrives before the socket closes
            return self.refuse(413, {"error": "body_too_large"}, drain=MAX_JSON * 4)
        except TimeoutError:  # a body, or a file, that stopped coming part way: told, never a 500
            return self.timed_out()
        except (ValueError, RecursionError) as exc:  # not JSON, not an object, a bad length header, or JSON nested a hundred thousand deep
            what = str(exc) if str(exc) in ("length", "shape") else "json"  # which check refused it: a bad length, a body that is no object, or one that is no JSON
            return self.refuse(400, {"error": "bad_request", "what": what})  # nothing was done, and the page can say why
        except Exception:  # an upload that failed on its own (a full disk): answered, not a dropped connection
            log.exception("POST %s", path)  # the traceback goes to the log, not the page
            return self.send(500, {"error": "unexpected"})  # the page shows a general error
        code, body, ctype = self.router.handle("POST", path, self.query(), req)  # the API answers
        return self.send(code, body, ctype)  # sent

    def kit_proxy(self, method: str):
        """/kit/<job>/<path>: the interview kit's search view, deck, cue cards and practice, served at the panel's own address.
        Each job's kit runs in this process on a port of its own (tasks.kit_url); its answers are passed on byte for byte, so
        the person needs one address only, and the panel's pages frame it as their own."""
        parts = urllib.parse.urlsplit(self.path)
        rest = parts.path[len("/kit/"):]
        job, slash, sub = rest.partition("/")
        if not urllib.parse.unquote(job).strip():  # /kit, /kit/: an address that names no application
            if method == "GET" and self.navigating():  # a person typing it: the panel itself (a bare 404 answered, or the panel asked for "job=")
                self.send_response(302)
                self.send_header("Location", "/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self.refuse(404, {"error": "no_job"})  # a page's request names its application
        if not slash:  # /kit/<job>: the page's relative links need the folder's slash
            self.send_response(301)
            self.send_header("Location", f"/kit/{urllib.parse.quote(urllib.parse.unquote(job), safe='')}/"  # the id and the query escaped again: no
                             + (f"?{urllib.parse.quote(parts.query, safe='=&%+')}" if parts.query else ""))  # character of the request ends the header
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        api = self.router.api  # the panel's API: it starts the kit for this job
        try:
            jid = api.need_job({"job": urllib.parse.unquote(job)})
        except (ValueError, OSError):  # no such application, one in the Trash, or a name no job can have (a name too long for the disk too)
            if method == "GET" and self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Sec-Fetch-Dest") == "document":
                self.send_response(302)  # a person opening an address of an application that is gone: the panel, which says it is gone
                self.send_header("Location", f"/?job={urllib.parse.quote(urllib.parse.unquote(job)[:80], safe='')}&show=scripts")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self.refuse(404, {"error": "no_job"})  # a body still on its way is read first
        if method == "GET" and jid != urllib.parse.unquote(job):  # an id from before a rename (a bookmark): the address the job has now
            self.send_response(301)
            self.send_header("Location", f"/kit/{urllib.parse.quote(jid, safe='')}/{urllib.parse.quote(sub, safe='/')}"
                             + (f"?{urllib.parse.quote(parts.query, safe='=&%+')}" if parts.query else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "GET" and not sub and self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Sec-Fetch-Dest") == "document":
            # a person opening the kit's own address (a bookmark, a link from before): its scripts in the panel's Interview
            # tab, inside the panel's menus. Its printable pages, its practice and its API stay at /kit/<job>/... A question
            # the old link asked (?q=) is asked there too; its part (#practice) comes with the address, as a browser keeps it
            ask = (urllib.parse.parse_qs(parts.query).get("q") or [""])[0].strip()[:200]  # the old search link's question
            self.send_response(302)
            self.send_header("Location", f"/?job={urllib.parse.quote(jid, safe='')}&show=scripts" + (f"&q={urllib.parse.quote(ask, safe='')}" if ask else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "GET" and sub in ("talk", "deck", "cue"):  # a printable page: while there is nothing to print the panel's own page says so, with no print key
            if sub == "talk" and not (api.tasks.talk_folder(jid) / "talk.json").is_file():  # no talk made yet: the kit's bare sheet answered
                return self.missing_page(jid, "talk")
            if sub != "talk" and not api.tasks.kit_scripts(jid):  # no script yet: a deck of "0 scripts" with a print key answered
                return self.missing_page(jid, "scripts")
        base = api.tasks.kit_url(jid)  # this job's own kit server
        if not base:  # no kit yet, or it would not start
            if self.navigating():  # a person's own page: the panel's words, not a bare answer
                return self.missing_page(jid)
            return self.refuse(404, {"error": "no_kit"})
        body = None
        if method == "POST":  # the practice's writes: JSON or a recording
            try:
                n = self.body_length()  # as the client says: never negative (rfile.read(-1) would wait for the end of the stream)
            except ValueError:  # not a number
                return self.refuse(400, {"error": "bad_request", "what": "length"})
            if n > KIT_BODY_MAX:  # over the kit's own cap on a recording
                return self.refuse(413, {"error": "too_large"})
            self.connection.settimeout(min(self.BODY_WAIT, self.timeout or self.BODY_WAIT))  # a recording that stops coming frees its thread after 10 s, not 120
            try:
                body = self.rfile.read(n) if n else b""  # the practice's body
            except TimeoutError:  # it stopped coming part way: told, as every other write is
                return self.timed_out()
            self.body_read = True
        url = base + sub + (f"?{parts.query}" if parts.query else "")
        headers = {"Origin": base.rstrip("/")}  # the kit's own origin: its writes check it
        for h in ("Content-Type", "X-File-Name", "Range"):
            if self.headers.get(h):
                headers[h] = self.headers[h]
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with KIT_OPENER.open(req, timeout=600) as r:
                code, data, rh = r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:  # the kit's own refusal, passed on
            code, data, rh = e.code, e.read(), e.headers
        except OSError:  # the kit's server is gone
            return self.send(502, {"error": "kit_unreachable"})
        if code == 404 and method == "GET" and self.navigating():  # a page of the kit that is not there (a typo, a talk's PDF not made yet)
            return self.missing_page(jid)
        self.send_response(code)
        for h in ("Content-Type", "Content-Security-Policy", "Content-Disposition", "Cache-Control"):
            if rh.get(h):
                self.send_header(h, rh[h])
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        # the kit's pages now share the panel's origin: framed by the panel's own pages only, no base or plugin, and their requests
        # stay at this address (a second policy beside any the kit sends: a browser keeps to both)
        self.send_header("Content-Security-Policy", KIT_CSP)
        try:
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):  # the page went before the kit's answer came: nothing to answer
            self.close_connection = True

    def file_body(self, cap: int) -> bytes | None:
        """A file as the raw body, its name in X-File-Name; None once a refusal is sent. The type and the custom header make a
        browser ask first (a CORS preflight) before another site's page could send it, and this server never says yes to that."""
        n = self.file_length(cap)  # every check, before a byte is read
        if n is None:  # refused, and answered
            return None
        self.connection.settimeout(min(self.BODY_WAIT, self.timeout or self.BODY_WAIT))  # a file that stops coming frees its thread after 10 s without a byte
        data = self.rfile.read(n)  # the file; one that stops coming raises TimeoutError, answered 408 (_post)
        self.body_read = True  # nothing left to read for a refusal
        return data

    def file_spool(self, cap: int, folder: Path) -> Path | None:
        """The same checks as file_body, the body written in pieces to a file of its own in `folder`: a backup can be hundreds
        of megabytes, and never sits whole in memory. The caller removes the file. None once a refusal is sent. A piece left by
        an upload that was cut off (the server stopped mid-way) goes once it is an hour old."""
        n = self.file_length(cap)  # every check, before a byte is read
        if n is None:  # refused, and answered
            return None
        folder.mkdir(parents=True, exist_ok=True)  # the data folder, on its disk (a container's /tmp is memory)
        try:
            free = shutil.disk_usage(folder).free  # what the disk has left
        except OSError:  # a folder the system will not measure: the write itself tells
            free = None  # not known
        if free is not None and free < n + SPOOL_SPARE:  # the file would fill the disk: refused before a byte of it is written
            self.refuse(400, {"error": "disk_full"})  # said, the body read and dropped
            return None
        for old in folder.glob(".upload-*.part"):  # an earlier upload that never finished
            with contextlib.suppress(OSError):
                if time.time() - old.stat().st_mtime > 3600:  # an hour old: not one on its way now
                    old.unlink()
        f = folder / f".upload-{os.getpid()}-{threading.get_ident()}.part"  # this request's own
        left = n  # bytes still to come
        self.connection.settimeout(min(self.BODY_WAIT, self.timeout or self.BODY_WAIT))  # a backup that stops coming for 10 s is answered 408, its piece gone
        try:
            with f.open("wb") as out:  # written as it arrives
                while left:
                    piece = self.rfile.read(min(left, 1 << 20))  # a megabyte at a time
                    if not piece:  # the client stopped sending: what came is what is read
                        break  # what came is what is read
                    out.write(piece)  # on disk
                    left -= len(piece)  # the rest to come
        except BaseException:  # it stopped coming (TimeoutError, answered 408), or the disk refused: no piece is left behind
            with contextlib.suppress(OSError):
                f.unlink(missing_ok=True)  # the piece goes
            raise
        self.body_read = True  # nothing left to read for a refusal
        return f

    def file_length(self, cap: int) -> int | None:
        """The checks of an upload: the page's own origin, the raw type and the file name's header, a size within the cap. The
        size, or None once a refusal is sent."""
        origin = self.headers.get("Origin")  # browsers send it on writes
        if origin and origin not in self.origins:  # another site's page
            self.refuse(403, {"error": "origin"})  # refused before reading the body
            return None  # the caller stops
        # both the type and the header force a preflight, which this server never answers
        if (self.headers.get("Content-Type") or "") != "application/octet-stream" or not self.headers.get("X-File-Name"):
            self.refuse(403, {"error": "type"})  # a plain form post stops here
            return None  # the caller stops
        try:
            n = self.body_length()  # the file's size, as the client says
        except ValueError:  # "abc": no length a file has (it was answered as a body that is no JSON)
            self.refuse(400, {"error": "bad_request", "what": "length"})  # said as the length
            return None  # the caller stops
        if n <= 0:  # an empty file has nothing to read
            self.send(400, {"error": "empty"})  # the page says the file is empty
            return None  # the caller stops
        if n > cap:  # over the cap
            self.refuse(413, {"error": "too_large"})  # refused before reading (a body this large is not read: the connection closes)
            return None  # the caller stops
        return n  # checked

    def upload(self, route) -> None:
        """One file for a service's upload route (core/routing.Upload): read under the route's cap with every check of
        file_length, or written to a file of its own in the data folder when the route spools it (a backup, which never sits
        whole in memory, and goes again before the answer); then the route's handler keeps it. Its fields answer
        {"ok": true, ...}; its refusal (ValueError) answers 400 {"error": code}."""
        caps = {"file": MAX_UPLOAD, "photo": MAX_PHOTO, "backup": MAX_BACKUP}  # the caps a route names, as they are now
        cap = route.cap() if callable(route.cap) else caps[route.cap]  # the route's own cap, read at each upload
        api = self.router.api  # the panel's API
        if route.spool:  # into the data folder beside the workspace
            f = self.file_spool(cap, api.ws.root.parent)  # with every check
            if f is None:  # refused, and answered
                return  # nothing more
            try:
                try:
                    got = route.handler(api, self.query(), None, f)  # the service keeps what the file holds
                finally:
                    with contextlib.suppress(OSError):  # held a moment longer on Windows: the hour-old sweep of file_spool takes it then
                        f.unlink(missing_ok=True)  # the upload's own file, whatever happened, gone before the answer (after it, a
                        # client that looked at once could still find it: Windows' CI did)
            except ValueError as exc:  # not a backup, too large, or a task is running
                return self.send(400, {"error": str(exc)})  # the page says which
            return self.send(200, {"ok": True, **got})  # the page reloads
        data = self.file_body(cap)  # with every check
        if data is None:  # refused, and answered
            return  # nothing more
        name = urllib.parse.unquote(self.headers["X-File-Name"])  # the file's own name: its kind, and the name it is kept under
        name = re.sub(r"[\x00-\x1f\x7f]", "", name)  # no control character in a name any list shows (a NUL stayed in the record's name)
        if not route.whole_name:  # a route that does not shorten it itself
            name = name[:200]
        try:
            got = route.handler(api, self.query(), name, data)  # the service keeps it (the job, the language, the kind come in the query)
        except ValueError as exc:  # a kind it does not take, a file that is not what its name says, no such job
            return self.send(400, {"error": str(exc)})  # the page says which
        return self.send(200, {"ok": True, **got})  # what was kept: the page draws it

    def navigating(self) -> bool:
        """A person's own page load (the browser's address bar, a link), not a page's request."""
        return self.headers.get("Sec-Fetch-Mode") == "navigate" and self.headers.get("Sec-Fetch-Dest") == "document"

    MISSING = {"head": "This page of the interview kit is not there.",  # an old link, a typo, a PDF not made yet
               "talk": "No presentation made yet.",  # the talk's page before the talk is made
               "scripts": "No script to print yet."}  # the deck and the cue cards of a kit with no script

    def missing_page(self, jid: str, what: str = "head") -> None:
        """A kit page that is not there (a talk's PDF not made yet, an old link) or has nothing on it yet (the talk before it
        is made, the deck and the cue cards before the first script), said on a page of the panel's own: its theme, its face,
        its card and its words in the language the person chose in the panel (the panel's own scripts read the choice kept in
        this browser, as every panel page does), with the key back to the application's scripts. The words in the page are the
        English ones the panel's table translates (kitgone.js), by their place: what names which words of MISSING."""
        import html as H  # the id and the company are escaped
        what = what if what in self.MISSING else "head"  # a page's words are one of the known ones
        back = f"/?job={urllib.parse.quote(jid, safe='')}&show=scripts"  # the application's Interview tab in the panel
        st = self.router.api.ws.job(jid) or {}  # its card, for the tab's name
        company = str(st.get("company") or st.get("role") or jid)[:80]  # how the panel names the application
        body = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                f"<title>{H.escape(company)} · Offerowl</title><link rel=\"icon\" href=\"/brand/icon.svg\" type=\"image/svg+xml\">"
                "<script src=\"/static/theme.js\"></script><script src=\"/static/i18n.js\"></script><script src=\"/static/i18n/ko.js\"></script>"
                "<link rel=\"stylesheet\" href=\"/static/tokens.css\"><link rel=\"stylesheet\" href=\"/static/components.css\">"
                "<link rel=\"stylesheet\" href=\"/static/app.css\"><link rel=\"stylesheet\" href=\"/static/skin.css\"></head>"
                f"<body class=\"kitgone\" data-company=\"{H.escape(company)}\"><main class=\"kitgone-in\"><section class=\"empty glass kitgone-card\" aria-labelledby=\"kitgone-h\">"
                f"<h3 id=\"kitgone-h\" data-w=\"{what}\">{H.escape(self.MISSING[what])}</h3>"
                f"<div class=\"part-keys\"><a class=\"btn primary\" data-w=\"back\" href=\"{H.escape(back)}\">Open the Interview tab</a></div>"
                "</section></main><script src=\"/static/kitgone.js\"></script></body></html>").encode("utf-8")
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", CSP)  # the panel's own policy: its scripts and styles from here, nothing else
        self.send_header("Cache-Control", "no-store")  # made again when the page is
        self.end_headers()
        if self.command != "HEAD":  # a HEAD has no body
            self.wfile.write(body)
