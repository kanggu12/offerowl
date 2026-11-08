"""A posting from a link: the page is fetched once, its text kept, and nothing else of it.

Only http and https addresses on the public internet are fetched (no address of this PC or its network, so a link
cannot reach the panel itself or a router), with a time limit and a size cap. The page's text is taken from its HTML
with the standard library's parser: scripts, styles and navigation are left out, and list items stay list items, so
the posting's lines read as they do on screen.
"""
from __future__ import annotations

import html.parser  # the page's text
import ipaddress  # private addresses
import socket  # the name's addresses
import urllib.parse  # the link's parts
import urllib.request  # the fetch

MAX_BYTES = 2_000_000  # a posting page is never larger than this
TIMEOUT = 12  # seconds for the whole fetch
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


def page_text(body: str) -> str:
    """The readable text of a saved page, as fetch() reads a linked one."""
    p = Text()  # the same reader
    p.feed(body)
    return p.text()


def public_host(host: str) -> bool:
    """True when every address the name points to is on the public internet."""
    try:
        infos = socket.getaddrinfo(host, None)  # every address of the name
    except OSError:  # the name does not resolve
        return False  # nothing to fetch
    for info in infos:  # each address
        ip = ipaddress.ip_address(info[4][0].split("%")[0])  # without a zone index
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:  # this PC or its network
            return False  # refused
    return True  # only public addresses


class CheckedRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is a new link, so each hop is checked like the first: a public page must not lead the fetch to this PC or its network."""

    def __init__(self, allow_local: bool):
        self.allow_local = allow_local  # only the tests fetch from this PC

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlsplit(newurl)  # where it leads
        if u.scheme not in ("http", "https") or not u.hostname or (not self.allow_local and not public_host(u.hostname)):  # the rule of fetch()
            raise ValueError("bad_link")  # refused, before anything is sent there
        return super().redirect_request(req, fp, code, msg, headers, newurl)  # the usual redirect


def fetch(url: str, allow_local: bool = False) -> dict:
    """{"text", "title", "url"} of a posting page. Raises ValueError with a code: bad_link, unreachable, too_large,
    not_text, empty. `allow_local` lets the tests fetch from a server on this PC."""
    u = urllib.parse.urlsplit(str(url or "").strip())  # the link's parts
    if u.scheme not in ("http", "https") or not u.hostname:  # only web links
        raise ValueError("bad_link")  # refused
    if not allow_local and not public_host(u.hostname):  # this PC, its network, or no such name
        raise ValueError("bad_link")  # refused
    req = urllib.request.Request(urllib.parse.urlunsplit(u), headers={"User-Agent": "offerowl", "Accept": "text/html,text/plain"})  # one GET
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}) if allow_local else urllib.request.ProxyHandler(), CheckedRedirect(allow_local))  # local tests skip the proxy
    try:
        with opener.open(req, timeout=TIMEOUT) as r:  # bounded in time
            ctype = r.headers.get("Content-Type", "")  # what it says it is
            if not ctype.startswith(("text/html", "text/plain", "application/xhtml")):  # a PDF or an image
                raise ValueError("not_text")  # the page says to paste the text instead
            data = r.read(MAX_BYTES + 1)  # bounded in size
            charset = r.headers.get_content_charset() or "utf-8"  # the page's encoding
    except ValueError:  # our own refusals
        raise  # as they are
    except Exception as exc:  # unreachable, timed out, refused, a TLS problem
        raise ValueError("unreachable") from exc  # one code for all of them
    if len(data) > MAX_BYTES:  # over the cap
        raise ValueError("too_large")  # refused
    try:
        body = data.decode(charset, errors="replace")  # text
    except LookupError:  # a charset Python does not know (a made-up or mistyped name): read as UTF-8, the web's usual one
        body = data.decode("utf-8", errors="replace")
    if ctype.startswith("text/plain"):  # already text
        text, title = body.strip(), ""  # as it is
    else:  # HTML
        p = Text()  # the parser
        p.feed(body)  # read
        text, title = p.text(), " ".join(p.title.split())  # its text and title
    if len(text) < 20:  # nothing worth reading (a page that needs scripts)
        raise ValueError("empty")  # the page says to paste the text instead
    return {"text": text[:40_000], "title": title[:200], "url": urllib.parse.urlunsplit(u)}  # bounded
