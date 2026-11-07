"""The title and the author of a PDF, read and written with the standard library alone.

A browser prints a PDF whose title is the page's file name (owl_40352724_ko) and whose author is empty, and that title
is what a recruiter sees in the window's bar. stamp() writes the document's own title and the person's name as one
incremental update: a new information dictionary appended after the file, with a cross-reference section and a trailer
that point back to the old ones, so nothing printed is rewritten. read() gives the title and the author a reader shows.

    python3 src/pdfmeta.py read file.pdf
    python3 src/pdfmeta.py stamp file.pdf "Title" "Author"
"""
import pathlib  # the files
import re  # the trailer's keys
import sys  # the command line

STARTXREF = re.compile(rb"startxref\s+(\d+)\s+%%EOF\s*$")  # the last cross-reference's place, at the file's end
TRAILER = re.compile(rb"trailer\s*<<(.*?)>>\s*startxref", re.S)  # a classic trailer and its dictionary


def pdf_string(text: str) -> bytes:
    """A PDF text string: plain ASCII as a literal string, anything else (Korean) as UTF-16BE with its byte-order mark."""
    if all(32 <= ord(c) < 127 for c in text):  # plain: readable in the file
        return b"(" + text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").encode("ascii") + b")"
    return b"<FEFF" + text.encode("utf-16-be").hex().upper().encode("ascii") + b">"  # hex, so no byte needs escaping


def _literal(raw: bytes, i: int) -> tuple[bytes, int]:
    """The bytes of a literal string starting at raw[i] == '(', with its escapes resolved, and the index after it."""
    out, depth, i = bytearray(), 1, i + 1  # inside the first parenthesis
    esc = {ord("n"): b"\n", ord("r"): b"\r", ord("t"): b"\t", ord("b"): b"\b", ord("f"): b"\f", ord("("): b"(", ord(")"): b")", ord("\\"): b"\\"}
    while i < len(raw) and depth:
        c = raw[i]
        if c == ord("\\"):  # an escape
            n = raw[i + 1] if i + 1 < len(raw) else 0
            if n in esc:
                out += esc[n]; i += 2
            elif 48 <= n <= 55:  # an octal code of up to three digits
                m = re.match(rb"[0-7]{1,3}", raw[i + 1:i + 4])
                out.append(int(m.group(0), 8) & 255); i += 1 + len(m.group(0))
            else:  # a line continuation, or an unknown escape: dropped
                i += 2
            continue
        depth += c == ord("("); depth -= c == ord(")")  # nested parentheses are part of the string
        if depth:
            out.append(c)
        i += 1
    return bytes(out), i


def _text(raw: bytes) -> str:
    """A PDF string's bytes as text: UTF-16BE after its mark, else PDFDocEncoding read as Latin-1 (close enough here)."""
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="replace")
    return raw.decode("latin-1")


def _value(dct: bytes, key: bytes) -> str | None:
    """The text of a string entry (/Title, /Author) in a dictionary's bytes, or None."""
    m = re.search(rb"/" + key + rb"\s*([(<])", dct)
    if not m:
        return None
    i = m.start(1)
    if dct[i:i + 1] == b"(":  # a literal string
        return _text(_literal(dct, i)[0])
    end = dct.index(b">", i)  # a hex string
    hexs = re.sub(rb"\s", b"", dct[i + 1:end])
    return _text(bytes.fromhex((hexs + b"0" * (len(hexs) % 2)).decode("ascii")))


def _last_trailer(raw: bytes) -> bytes | None:
    """The dictionary of the file's last classic trailer, or None (a file with only cross-reference streams)."""
    found = list(TRAILER.finditer(raw))
    return found[-1].group(1) if found else None


def _object(raw: bytes, num: int, gen: int) -> bytes | None:
    """The body of an object as last defined in the file (an update redefines it further down)."""
    found = list(re.finditer(rb"(?<!\d)" + str(num).encode() + rb"\s+" + str(gen).encode() + rb"\s+obj\b(.*?)endobj", raw, re.S))
    return found[-1].group(1) if found else None


STRINGS = re.compile(rb"/(?:Title|Author|Subject|Keywords|URI)\s*([(<])(?!<)")  # a text string under one of these keys (not a dictionary)


def strings(pdf) -> list:
    """Every text string under /Title, /Author, /Subject, /Keywords and /URI in the file's bytes: the information dictionary
    of every revision (an update leaves the older one in the file), the outline's entries and the links' addresses. What a
    blind edition's check reads besides the text layer. Strings inside compressed object streams are not read; Offerowl's
    printers write none."""
    raw = pathlib.Path(pdf).read_bytes()  # the file
    out = []  # the strings found
    for m in STRINGS.finditer(raw):  # each keyed string, in the file's order
        i = m.start(1)  # where it starts
        if raw[i:i + 1] == b"(":  # a literal string
            out.append(_text(_literal(raw, i)[0]))
            continue
        end = raw.find(b">", i)  # a hex string ends at the first >
        hexs = re.sub(rb"\s", b"", raw[i + 1:end]) if end > i else b""  # its digits
        try:
            out.append(_text(bytes.fromhex((hexs + b"0" * (len(hexs) % 2)).decode("ascii"))))
        except ValueError:  # not a hex string after all
            continue
    return out


def pages(pdf) -> int:
    """The page count from the page tree (the largest /Count of a /Pages node), 0 when there is none."""
    raw = pathlib.Path(pdf).read_bytes()  # the file
    counts = [int(m.group(1)) for m in re.finditer(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", raw)]  # /Type before /Count
    counts += [int(m.group(1)) for m in re.finditer(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", raw)]  # and after it
    return max(counts) if counts else 0


def read(pdf) -> dict:
    """{"title", "author"} as a reader shows them (None when the file does not say)."""
    raw = pathlib.Path(pdf).read_bytes()
    tr = _last_trailer(raw)
    m = re.search(rb"/Info\s+(\d+)\s+(\d+)\s+R", tr or b"")
    info = _object(raw, int(m.group(1)), int(m.group(2))) if m else None
    return {"title": _value(info, b"Title") if info else None, "author": _value(info, b"Author") if info else None}


def stamp(pdf, title: str, author: str, creator: str = "Offerowl") -> bool:
    """Write the title and the author as an incremental update. False when the file is not one this can update (no
    classic trailer at its end: a file with cross-reference streams); then it is left exactly as it was."""
    path = pathlib.Path(pdf)
    raw = path.read_bytes()
    end = STARTXREF.search(raw[-64:])  # the file must end with startxref and %%EOF
    tr = _last_trailer(raw)
    if not end or tr is None or raw[int(end.group(1)):int(end.group(1)) + 4] != b"xref":  # the last section must be a classic table
        return False
    size_m, root_m = re.search(rb"/Size\s+(\d+)", tr), re.search(rb"/Root\s+(\d+\s+\d+\s+R)", tr)  # the next free number, the catalogue
    if b"/Encrypt" in tr or not size_m or not root_m:  # an encrypted file (a new trailer would drop its key) or a trailer this cannot read
        return False  # left exactly as it was
    size = int(size_m.group(1))  # the next free object number
    root = root_m.group(1)  # the catalogue, kept
    ident = re.search(rb"/ID\s*(\[[^\]]*\])", tr)  # the file's identifier, kept
    old = re.search(rb"/Info\s+(\d+)\s+(\d+)\s+R", tr)
    info = _object(raw, int(old.group(1)), int(old.group(2))) if old else b""
    kept = re.search(rb"/CreationDate\s*(\([^)]*\))", info or b"")  # when it was printed, kept
    body = (b"<< /Title " + pdf_string(title) + b" /Author " + pdf_string(author) + b" /Creator " + pdf_string(creator)
            + (b" /CreationDate " + kept.group(1) if kept else b"") + b" >>")
    head = raw if raw.endswith(b"\n") else raw + b"\n"  # the update starts on a line of its own
    at = len(head)  # where the new object starts
    obj = str(size).encode() + b" 0 obj\n" + body + b"\nendobj\n"
    xref_at = at + len(obj)  # where the new cross-reference section starts
    xref = b"xref\n" + str(size).encode() + b" 1\n" + f"{at:010d} 00000 n \n".encode()  # one entry: the new object
    trailer = (b"trailer\n<< /Size " + str(size + 1).encode() + b" /Root " + root + b" /Info " + str(size).encode() + b" 0 R /Prev "
               + end.group(1) + (b" /ID " + ident.group(1) if ident else b"") + b" >>\nstartxref\n" + str(xref_at).encode() + b"\n%%EOF\n")
    tmp = path.with_name(path.name + ".meta")  # written whole, then put in place
    tmp.write_bytes(head + obj + xref + trailer)
    tmp.replace(path)
    return True


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) == 2 and a[0] == "read":
        print(read(a[1]))
        return 0
    if len(a) == 4 and a[0] == "stamp":
        ok = stamp(a[1], a[2], a[3])
        print("stamped" if ok else "not a file this can update")
        return 0 if ok else 1
    print(__doc__.strip().splitlines()[-2:])
    return 2


if __name__ == "__main__":
    sys.exit(main())
