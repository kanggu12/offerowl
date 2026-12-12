"""A posting from a link: the page is fetched once, its text kept, and nothing else of it.

Only http and https addresses on the public internet are fetched (no address of this PC or its network, so a link
cannot reach the panel itself or a router): the name is asked once and the connection goes to the address that was
checked, every redirect is checked the same way, and the whole fetch has one time limit and a size cap. The page's text is taken from its HTML
with the standard library's parser: scripts, styles and navigation are left out, and list items stay list items, so
the posting's lines read as they do on screen.

A job's posting is kept as pasted in jobs/<job>/posting.md (posting_file); the workspace reads its text (Workspace.posting).
"""
from __future__ import annotations

import hashlib  # the key a posting's fit is kept under
import html.parser  # the page's text
import http.client  # the connection to the address that was checked
import ipaddress  # private addresses
import re  # the closing day's words
import socket  # the name's addresses
import ssl  # a refused certificate
import time  # the fetch's deadline
import urllib.parse  # the link's parts
import urllib.request  # the fetch through a proxy
from pathlib import Path  # paths

import tls  # src/tls.py: the certificates a page's address is checked against

from ...core.stamps import _cached  # a posting's length and first line, worked out once per version of its file
from intake import nfc  # src/intake.py: a posting's words in one spelling, however they came

MAX_BYTES = 2_000_000  # a posting page is never larger than this
CODES = ("bad_link", "unreachable", "too_large", "not_text", "empty")  # the refusals fetch() says; any other ValueError is the link's own fault
TIMEOUT = 12  # seconds for the whole fetch
MAX_HOPS = 5  # redirects followed, each one checked like the link
SKIP = {"script", "style", "noscript", "nav", "footer", "header", "svg", "form", "button", "iframe", "template"}  # never posting text
BLOCK = {"p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr", "table", "ul", "ol", "dl", "dt", "dd", "main"}  # line breaks


class Text(html.parser.HTMLParser):
    """The visible text of a page, one line per block and "- " before each list item."""

    def __init__(self):
        super().__init__(convert_charrefs=True)  # &amp; becomes &
        self.out, self.skip, self.title = [], 0, ""  # the text pieces, how deep inside skipped tags, the page title
        self.in_title = False  # inside <title>

    def handle_starttag(self, tag, attrs):  # an element opens
        if tag in SKIP:  # its text is never the posting
            self.skip += 1  # deeper inside skipped content
        elif tag == "li":  # a list item
            self.out.append("\n- ")  # a line of its own, marked as a list item
        elif tag in BLOCK:  # a block
            self.out.append("\n")  # a new line
        if tag == "title":  # the page's title
            self.in_title = True  # its text is kept apart

    def handle_endtag(self, tag):  # an element closes
        if tag in SKIP and self.skip:  # leaving skipped content
            self.skip -= 1  # one level up
        elif tag in BLOCK or tag == "li":  # the end of a block
            self.out.append("\n")  # a new line
        if tag == "title":  # the title ends
            self.in_title = False  # back to the body

    def handle_data(self, data):  # text between tags
        if self.in_title:  # the title
            self.title += data  # kept apart
        elif not self.skip:  # visible text
            self.out.append(data)  # kept

    def text(self) -> str:
        """The collected text with blank runs squeezed."""
        lines = [" ".join(x.split()) for x in "".join(self.out).splitlines()]  # spaces squeezed per line
        out, blank = [], False  # lines, the last one was blank
        for ln in lines:  # each line
            if ln in ("", "-"):  # empty, or an empty list item
                if not blank and out:  # one blank line between blocks
                    out.append("")  # kept once
                blank = True  # remembered
            else:  # a line with words
                out.append(ln)  # kept
                blank = False  # reset
        return "\n".join(out).strip()  # the posting as text


def posting_file(ws, jid: str) -> Path:
    """Where a job's posting is kept, as pasted: the Library lists it and opens it (job_dir checks the id first)."""
    return ws.job_dir(jid) / "posting.md"


def lines_file(ws, jid: str) -> Path:
    """Where the posting's lines as the agent read them are kept (job_dir checks the id first): a posting whose layout the
    parser cannot read is read once by the agent, and the fit rates those lines from then on, with no model."""
    return ws.job_dir(jid) / "posting_lines.json"


def kept_lines(ws, jid: str, posting: str) -> list | None:
    """The agent's lines of this very posting, as kept; None when none were read, or they were read from other words."""
    from ...core.workspace import read_json  # the file, or nothing
    rec = read_json(lines_file(ws, jid), None)  # {posting, items, company, role}
    if not isinstance(rec, dict) or rec.get("posting") != posting_key(posting) or not isinstance(rec.get("items"), list):  # none, or for a posting since replaced
        return None
    return [x for x in rec["items"] if isinstance(x, dict) and x.get("kind") in ("duty", "requirement", "preferred") and str(x.get("text") or "").strip()] or None


def keep_lines(ws, jid: str, posting: str, got: dict) -> None:
    """The agent's lines of a posting kept with the job, under the posting's key: read once, used by every fit after."""
    from ...core.workspace import today, write_json  # the file and its day
    write_json(lines_file(ws, jid), {"posting": posting_key(posting), "items": got.get("items") or [], "company": str(got.get("company") or "")[:200],
                                     "role": str(got.get("title") or "")[:200], "at": today(), "by": "agent"})


POSTING_MAX = 200_000  # characters of a posting kept, pasted or replaced: a real one is a few thousand; 1.9 MB was kept whole and read at every poll


def posting_key(text: str) -> str:
    """The hash a posting's fit is kept under (fit.Fits): the same words, the same fit."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def _posting_info(f: Path) -> dict:
    """posting_info's reading of the file, once per version of it."""
    text = f.read_text(encoding="utf-8") if f.is_file() else ""  # "" when it is gone, as Workspace.posting reads it
    return {"chars": len(text), "head": text.strip().splitlines()[0][:120] if text.strip() else "", "key": posting_key(text)}


def posting_info(ws, jid: str) -> dict:
    """{chars, head, key} of a job's posting: its length, its first line as a card names it, and the hash its fit is kept
    under. Worked out once while the file is unchanged (core/stamps), so the state of 178 applications reads no posting
    again at each poll (a 1.9 MB one was read and split by every request, 333 MB to 1.7 GB under 64 at once)."""
    return dict(_cached("posting", posting_file(ws, jid), _posting_info))  # a copy: the memory's own is never changed by a caller


# The day applications close, as a posting says it: a line that names the closing ("접수기간", "마감일", "Apply by",
# "Closing date") and the dates on it; on a range ("2026.12.01 ~ 2026.12.20") the last one. A posting that hires until the
# role is filled says no day.
CLOSE_LINE = re.compile(r"접수\s*(?:기간|마감|일정)|모집\s*기간|지원\s*(?:기간|마감)|서류\s*마감|마감\s*(?:일|일자|기한)?|까지|"
                        r"apply\s+(?:by|before)|applications?\s+(?:close|deadline|due)|closing\s+date|deadline|closes|open\s+until|accepting applications until", re.I)
OPEN_ENDED = re.compile(r"상시\s*채용|채용\s*시\s*(?:까지|마감)|수시\s*채용|until (?:the (?:position|role) is )?filled|rolling basis", re.I)
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}  # a month's name, by its first three letters
DATE_FORMS = (  # (pattern, the order of its parts): each date a closing line may write
    (re.compile(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})\s*일?"), "ymd"),  # 2026.12.20, 2026-12-20, 2026년 12월 20일
    (re.compile(r"(?<![\d.])(\d{1,2})\s*월\s*(\d{1,2})\s*일"), "md"),  # 12월 20일
    (re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?!\d)(?:st|nd|rd|th)?,?\s*(20\d{2})?", re.I), "Mdy"),  # December 20, 2026
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s*(20\d{2})?", re.I), "dMy"),  # 20 December 2026
    (re.compile(r"(?<![\d.])(\d{1,2})/(\d{1,2})/(20\d{2})"), "slash"),  # 12/20/2026 (or 20/12/2026, when the first part cannot be a month)
    (re.compile(r"(?<![\d./])(\d{1,2})[./](\d{1,2})(?:\s*\([월화수목금토일a-z]{1,3}\))?(?![\d./])", re.I), "md"),  # 12.20, 12/20(금)
)


def _day_of(y, m, d, start):
    """A date from its parts (start: the day the posting was read), the year taken as the nearest one ahead when the posting leaves it out; None when it is no day."""
    import datetime  # days
    try:
        if y:  # written
            return datetime.date(int(y), int(m), int(d))
        got = datetime.date(start.year, int(m), int(d))  # this year's
        return got if got >= start - datetime.timedelta(days=60) else datetime.date(start.year + 1, int(m), int(d))  # a day long gone is next year's
    except ValueError:  # 2026-02-30
        return None


def closes_of(text: str, today_: str | None = None) -> str:
    """The day applications close, YYYY-MM-DD, as the posting's own words say it; "" when it says none, or hires until the role
    is filled. The last date on the lines that name the closing wins: "접수기간: 2026.12.01 ~ 2026.12.20" closes on the 20th."""
    import datetime  # days
    start = datetime.date.fromisoformat(today_) if today_ else datetime.date.today()  # the day it is read
    found = []  # every closing date, in the posting's order
    for line in str(text or "").splitlines()[:400]:  # a posting says it near its head or its foot
        if len(line) > 300 or not CLOSE_LINE.search(line) or OPEN_ENDED.search(line):  # a line that names no closing, or hires until filled
            continue
        spans = []  # the stretches of the line a date already took
        for rx, order in DATE_FORMS:  # the fullest forms first
            for m in rx.finditer(line):
                if any(a < m.end() and m.start() < b for a, b in spans):  # inside a date already read ("2026.12.20" holds "12.20")
                    continue
                g = m.groups()
                if order == "ymd":
                    day = _day_of(g[0], g[1], g[2], start)
                elif order == "md":
                    day = _day_of(None, g[0], g[1], start)
                elif order == "Mdy":
                    day = _day_of(g[2], MONTHS[g[0][:3].lower()], g[1], start)
                elif order == "dMy":
                    day = _day_of(g[2], MONTHS[g[1][:3].lower()], g[0], start)
                else:  # a slash date: month first, unless the first part cannot be a month
                    a, b = int(g[0]), int(g[1])
                    day = _day_of(g[2], b, a, start) if a > 12 else _day_of(g[2], a, b, start)
                if day:
                    spans.append((m.start(), m.end()))
                    found.append((m.start(), day))
        if found:  # the first line that names a closing and holds a date says it: its last date
            return max(d for _, d in found).isoformat()
    return ""


FILE_KINDS = (".pdf", ".docx", ".hwpx", ".hwp", ".txt", ".md", ".html", ".htm", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")  # a posting or a letter brought in as a file
HWP_S = 90  # seconds LibreOffice may take to read one HWP file


def file_text(name: str, data: bytes) -> str:
    """The text of a posting or a letter that came as a file: a picture read by OCR (Korean and English), a PDF's text layer
    (a scan by OCR), a Word or HWPX file's paragraphs, a saved page's text, an HWP file through LibreOffice where it is
    installed. Raises ValueError: file_kind (a kind with no reader), hwp_office (an HWP file and no LibreOffice here),
    hwp_unreadable (LibreOffice could not read it), file_empty (no text in it)."""
    import tempfile  # the file, for a moment
    import ingest  # src/ingest.py: the readers the person's own files go through
    suffix = Path(str(name or "")).suffix.lower()  # its kind, by its name
    if suffix not in FILE_KINDS:  # a kind with no reader
        raise ValueError("file_kind")
    if not data:  # nothing in it
        raise ValueError("file_empty")
    with tempfile.TemporaryDirectory(prefix="offerowl-read-") as tmp:  # gone afterwards, with the copy of the person's file
        f = Path(tmp) / f"file{suffix}"  # a plain name: the person's file name never reaches a command line
        f.write_bytes(data)
        if suffix in (".html", ".htm"):  # a saved page: its text without the markup
            text = page_text(data.decode("utf-8", "replace"))
        elif suffix == ".hwp":  # Hangul's own binary format: only LibreOffice reads it here
            text = hwp_text(f, Path(tmp))
        elif suffix in ingest.IMAGES:  # a screenshot, read line by line
            text = ingest.ocr(f, block=True)
        else:  # a PDF's text layer (a scan by OCR), a Word or HWPX file's paragraphs, plain text
            text = ingest.to_text(f)
    text = "\n".join(line.rstrip() for line in nfc(str(text or "")).replace("\r\n", "\n").splitlines()).strip()  # one spelling, one kind of line end
    if not text:
        raise ValueError("file_empty")
    return text


def hwp_text(f: Path, work: Path) -> str:
    """An HWP file's text, by LibreOffice's own reader of the format (this PC's LibreOffice, run with a profile of its own).
    Raises ValueError hwp_office with no LibreOffice, hwp_unreadable when it does not read the file."""
    import subprocess  # LibreOffice
    from .materials import soffice_path  # where this PC's LibreOffice is
    soffice = soffice_path()
    if not soffice:  # not installed here
        raise ValueError("hwp_office")
    cmd = [soffice, f"-env:UserInstallation={(work / 'lo').as_uri()}", "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", str(work / "out"), str(f)]
    try:
        subprocess.run(cmd, capture_output=True, timeout=HWP_S, check=False)  # bounded in time; its words go nowhere
    except (OSError, subprocess.TimeoutExpired) as exc:  # it could not start, or took too long
        raise ValueError("hwp_unreadable") from exc
    made = work / "out" / (f.stem + ".txt")  # LibreOffice names it after the file
    text = made.read_text(encoding="utf-8", errors="replace") if made.is_file() else ""
    if not text.strip():  # a version of the format its reader does not know
        raise ValueError("hwp_unreadable")
    return text


def page_text(body: str) -> str:
    """The readable text of a saved page, as fetch() reads a linked one."""
    p = Text()  # the same reader
    p.feed(body)
    return p.text()


def addresses(host: str) -> list[str]:
    """Every address the name points to, asked once: the fetch connects to one of these and never asks again, so a name
    cannot answer with a public address for the check and this PC's for the connection (DNS rebinding)."""
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)  # OSError when the name does not resolve
    return list(dict.fromkeys(info[4][0].split("%")[0] for info in infos))  # in the system's order, without a zone index or repeats


def public_address(addr: str) -> bool:
    """True for an address on the public internet: not this PC, its network, a carrier's shared range (100.64.0.0/10, where
    some clouds keep their metadata service), a link-local or test range, nor such an address written as IPv6."""
    ip = ipaddress.ip_address(addr)  # ValueError for something that is no address
    ip = getattr(ip, "ipv4_mapped", None) or ip  # ::ffff:127.0.0.1 is 127.0.0.1
    return ip.is_global and not ip.is_multicast  # allocated for the public internet, one host


def public_host(host: str, addrs: list | None = None) -> bool:
    """True when every address the name points to (or the addresses already asked) is on the public internet."""
    try:
        addrs = addresses(host) if addrs is None else addrs  # asked now, unless the caller asked already
        return bool(addrs) and all(public_address(a) for a in addrs)  # one private address is enough to refuse
    except (OSError, ValueError):  # the name does not resolve, or an answer is no address
        return False  # nothing to fetch


def connect_checked(addrs: list, port: int, deadline: float) -> socket.socket:
    """A connection to the first of the checked addresses that answers, in the system's order, as socket.create_connection
    tries a name's addresses: a name that says IPv6 first still reaches a PC with no IPv6 route through its IPv4 address.
    No address is asked of the name again, and the tries share the fetch's deadline."""
    last = None  # why the last one failed
    for addr in addrs:  # every one of them was checked
        left = deadline - time.monotonic()  # the time the fetch has left
        if left <= 0:
            break
        try:
            return socket.create_connection((addr, port), min(left, TIMEOUT))
        except OSError as exc:  # refused, no route, no such family here: the next one
            last = exc
    raise last or OSError("no address answered")  # none did


class Pinned(http.client.HTTPConnection):
    """An HTTP connection to the addresses that were checked, whatever the name would resolve to now."""

    def __init__(self, host: str, port, addrs: list, deadline: float):
        super().__init__(host, port, timeout=TIMEOUT)  # the Host header keeps the name
        self.addrs, self.deadline = addrs, deadline  # where the connection may go, and until when

    def connect(self):
        self.sock = connect_checked(self.addrs, self.port, self.deadline)  # a checked address, no new lookup


class PinnedTLS(http.client.HTTPSConnection):
    """The same over TLS: the certificate is checked against the name, the connection goes to a checked address."""

    def __init__(self, host: str, port, addrs: list, deadline: float):
        super().__init__(host, port, timeout=TIMEOUT, context=tls.context())  # the system's trust and hostname check
        self.addrs, self.deadline = addrs, deadline

    def connect(self):
        sock = connect_checked(self.addrs, self.port, self.deadline)  # a checked address
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)  # SNI and the certificate's name: the link's


class CheckedRedirect(urllib.request.HTTPRedirectHandler):
    """Through a proxy: a redirect is a new link, so each hop is checked like the first (the proxy resolves the name)."""

    def __init__(self, allow_local: bool):
        self.allow_local = allow_local  # only the tests fetch from this PC

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlsplit(newurl)  # where it leads
        if u.scheme not in ("http", "https") or not u.hostname or (not self.allow_local and not public_host(u.hostname)):  # the rule of fetch()
            raise ValueError("bad_link")  # refused, before anything is sent there
        return super().redirect_request(req, fp, code, msg, headers, newurl)  # the usual redirect


def read_capped(r, deadline: float, sock=None) -> bytes:
    """The body, up to MAX_BYTES + 1 bytes, read before the deadline: a server that sends one byte at a time cannot hold the
    fetch past it. `sock` is the connection's socket, whose wait for each read is cut to the time left."""
    chunks, size = [], 0  # what came, how much
    while size <= MAX_BYTES:  # one byte over the cap is enough to know
        left = deadline - time.monotonic()  # the time the fetch has left
        if left <= 0:  # too slow
            raise ValueError("unreachable")
        if sock is not None:  # each read waits no longer than what is left
            sock.settimeout(min(left, TIMEOUT))
        read = getattr(r, "read1", None) or r.read  # read1: what has come, without waiting for a full chunk
        chunk = read(min(65536, MAX_BYTES + 1 - size))
        if not chunk:  # the end of the body
            break
        chunks.append(chunk)
        size += len(chunk)
    return b"".join(chunks)


def via_proxy(scheme: str, host: str) -> bool:
    """A proxy of the person's settings (HTTP_PROXY, HTTPS_PROXY) carries this link."""
    return scheme in urllib.request.getproxies() and not urllib.request.proxy_bypass(host)


def fetch(url: str, allow_local: bool = False) -> dict:
    """{"text", "title", "url"} of a posting page. Raises ValueError with a code: bad_link, unreachable, too_large,
    not_text, empty. `allow_local` lets the tests fetch from a server on this PC. A link Python cannot even take apart
    (http://a..b/x, a port past 65535, an IPv6 bracket left open) is bad_link: its own words ("encoding with 'idna' codec
    failed", "Port out of range 0-65535") reached the page, which read them as a fault of this PC."""
    try:
        return _fetch(url, allow_local)
    except ValueError as exc:  # UnicodeError, http.client.InvalidURL and urlsplit's own are ValueErrors too
        if str(exc) in CODES:  # one of ours
            raise
        raise ValueError("bad_link") from exc  # the link's fault, in the one code a link has for it


def _fetch(url: str, allow_local: bool = False) -> dict:
    """fetch(), with Python's own refusals of a link left to fetch to name."""
    u = urllib.parse.urlsplit(str(url or "").strip())  # the link's parts
    if u.scheme not in ("http", "https") or not u.hostname:  # only web links
        raise ValueError("bad_link")  # refused
    deadline = time.monotonic() + TIMEOUT  # the whole fetch, redirects and a slow body included
    if not allow_local and via_proxy(u.scheme, u.hostname):  # the proxy connects, so it resolves the name; the name is checked first
        if not public_host(u.hostname):
            raise ValueError("bad_link")
        status, ctype, charset, data = fetch_through_proxy(u, deadline)
    else:
        status, ctype, charset, data = fetch_direct(u, allow_local, deadline)
    if len(data) > MAX_BYTES:  # over the cap
        raise ValueError("too_large")  # refused
    try:
        body = data.decode(charset, errors="replace")  # text
    except LookupError:  # a charset Python does not know (a made-up or mistyped name): read as UTF-8, the web's usual one
        body = data.decode("utf-8", errors="replace")
    body = nfc(body)  # a page written on a Mac may spell its Korean letter by letter
    if ctype.startswith("text/plain"):  # already text
        text, title = body.strip(), ""  # as it is
    else:  # HTML
        p = Text()  # the parser
        p.feed(body)  # read
        text, title = p.text(), " ".join(p.title.split())  # its text and title
    if len(text) < 20:  # nothing worth reading (a page that needs scripts)
        raise ValueError("empty")  # the page says to paste the text instead
    return {"text": text[:40_000], "title": title[:200], "url": urllib.parse.urlunsplit(u)}  # bounded


def page_kind(headers) -> tuple[str, str]:
    """(content type, charset) of a page, refused unless it is text."""
    ctype = headers.get("Content-Type", "")  # what it says it is
    if not ctype.startswith(("text/html", "text/plain", "application/xhtml")):  # a PDF or an image
        raise ValueError("not_text")  # the page says to paste the text instead
    return ctype, headers.get_content_charset() or "utf-8"  # the page's encoding


def fetch_direct(u, allow_local: bool, deadline: float) -> tuple:
    """(status, type, charset, bytes) fetched without a proxy: each hop's name asked once, checked, and connected to at that
    very address; redirects followed by hand, each one checked like the link."""
    for _ in range(MAX_HOPS + 1):  # the link, then each redirect
        if u.scheme not in ("http", "https") or not u.hostname:  # a redirect to anything but a web link
            raise ValueError("bad_link")
        try:
            addrs = addresses(u.hostname)  # asked once for this hop
        except OSError as exc:  # no such name
            raise (ValueError("unreachable") if allow_local else ValueError("bad_link")) from exc
        if not allow_local and not public_host(u.hostname, addrs):  # this PC, its network, or a name that says so
            raise ValueError("bad_link")  # refused, before anything is sent there
        if deadline - time.monotonic() <= 0:  # the redirects used the time up
            raise ValueError("unreachable")
        port = u.port or (443 if u.scheme == "https" else 80)
        conn = (PinnedTLS if u.scheme == "https" else Pinned)(u.hostname, port, addrs, deadline)  # every checked address, in order
        try:
            conn.request("GET", (u.path or "/") + ("?" + u.query if u.query else ""),
                         headers={"User-Agent": "offerowl", "Accept": "text/html,text/plain"})  # one GET
            r = conn.getresponse()
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):  # a new link
                u = urllib.parse.urlsplit(urllib.parse.urljoin(urllib.parse.urlunsplit(u), r.getheader("Location")))
                continue  # checked at the top, like the first
            if r.status >= 400:  # not found, refused, a server error
                raise ValueError("unreachable")
            ctype, charset = page_kind(r.headers)
            return r.status, ctype, charset, read_capped(r, deadline, conn.sock)
        except ssl.SSLError as exc:  # a certificate nobody here vouches for: Python counts that one a ValueError too, and it read as a fault of the link
            raise ValueError("unreachable") from exc
        except ValueError:  # our own refusals
            raise
        except Exception as exc:  # unreachable, timed out, refused, a TLS problem
            raise ValueError("unreachable") from exc  # one code for all of them
        finally:
            conn.close()
    raise ValueError("unreachable")  # redirects without end


def fetch_through_proxy(u, deadline: float) -> tuple:
    """(status, type, charset, bytes) fetched through the person's proxy, every redirect checked (CheckedRedirect)."""
    req = urllib.request.Request(urllib.parse.urlunsplit(u), headers={"User-Agent": "offerowl", "Accept": "text/html,text/plain"})  # one GET
    opener = urllib.request.build_opener(urllib.request.ProxyHandler(), CheckedRedirect(False), urllib.request.HTTPSHandler(context=tls.context()))
    try:
        with opener.open(req, timeout=min(TIMEOUT, max(0.1, deadline - time.monotonic()))) as r:  # bounded in time
            ctype, charset = page_kind(r.headers)
            return r.status, ctype, charset, read_capped(r, deadline)
    except ValueError:  # our own refusals
        raise
    except Exception as exc:  # unreachable, timed out, refused, a TLS problem
        raise ValueError("unreachable") from exc
