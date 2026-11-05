"""A person's whole workspace as one file, to move to another PC or to keep aside, in every way Offerowl runs: a browser saves
the file from the panel, so it works for a pod as it does for the app.

Restoring never deletes: the workspace as it was stays in a folder beside the restored one, and its name is said to the person.
A file is read only when it says it is a backup, and only when no entry of it can land outside the workspace.
"""
from __future__ import annotations

import io  # the file in memory
import json  # the mark inside the file
import os  # the process id in a working name
import shutil  # the working folder
import stat  # a link in a zip
import time  # the kept folder's name
import zipfile  # the file
from pathlib import Path, PurePosixPath  # paths on disk, and names in a zip

from .workspace import Workspace  # the layout

MARK = "offerowl-backup.json"  # the entry that says what this file is
MAX_UNPACKED = 4_000_000_000  # bytes a backup may unpack to: a real workspace is tens of megabytes, a planted zip may be far more
SKIP = {"live"}  # working folders with nothing to keep


def write(ws: Workspace, version: int = 1) -> bytes:
    """The workspace as a zip's bytes. Files a job's working folder holds for a moment stay out."""
    out = io.BytesIO()  # built in memory: the server answers it in one piece
    with ws.lock, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:  # no write of this workspace lands half way through
        z.writestr(MARK, json.dumps({"app": "offerowl", "backup": version, "at": time.strftime("%Y-%m-%d %H:%M")}))  # what this file is
        for f in sorted(p for p in ws.root.rglob("*") if p.is_file()):  # every file, in a fixed order
            rel = f.relative_to(ws.root)  # its name in the zip
            if not SKIP.intersection(rel.parts) and not f.name.endswith(".tmp"):  # nothing passing through
                z.write(f, rel.as_posix())  # kept
    return out.getvalue()  # the file


def _checked(z: zipfile.ZipFile) -> None:
    """Refuse a file that is not a backup, or one that could write outside the folder it is unpacked in."""
    if MARK not in z.namelist():  # any other zip
        raise ValueError("not_a_backup")  # the page says so
    total = 0  # what it unpacks to
    for info in z.infolist():  # every entry
        name = PurePosixPath(info.filename)  # as written in the file
        if name.is_absolute() or ".." in name.parts or "\\" in info.filename or ":" in info.filename:  # outside the folder, on any system
            raise ValueError("not_a_backup")  # nothing of it is written
        if stat.S_ISLNK(info.external_attr >> 16):  # a link could point anywhere
            raise ValueError("not_a_backup")  # the same answer
        total += info.file_size  # as the file says
    if total > MAX_UNPACKED:  # a zip that unpacks to more than any workspace holds
        raise ValueError("too_large")  # the page says so


def restore(ws: Workspace, data: bytes) -> str:
    """Put a backup in the workspace's place. Returns the name of the folder that keeps the workspace as it was."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))  # read from memory
    except zipfile.BadZipFile as exc:  # not a zip at all
        raise ValueError("not_a_backup") from exc  # the page says so
    with z:  # closed in every case
        _checked(z)  # before anything is written
        root = ws.root  # the workspace's folder
        new = root.with_name(f"{root.name}.restoring-{os.getpid()}")  # beside it, on the same disk, so the swap is one rename
        shutil.rmtree(new, ignore_errors=True)  # what a stopped restore left
        try:
            z.extractall(new)  # the names were checked above
            (new / MARK).unlink()  # the mark is not part of a workspace
            if not (new / "profile").is_dir():  # a mark without a workspace behind it
                raise ValueError("not_a_backup")  # the current files stay as they are
            kept = root.with_name(f"{root.name}-before-restore-{time.strftime('%Y%m%d-%H%M%S')}")  # never deleted: the person may want it back
            with ws.lock:  # no write lands between the two renames
                root.rename(kept)  # the workspace as it was, aside
                new.rename(root)  # the backup in its place
        except OSError as exc:  # a full disk, a file held open
            if not root.exists() and "kept" in locals() and kept.exists():  # stopped between the two renames
                kept.rename(root)  # back as it was
            raise ValueError("restore_failed") from exc  # the page says it could not
        finally:
            shutil.rmtree(new, ignore_errors=True)  # nothing left of the working folder
    Workspace(root)  # the layout again, for a backup made before a folder was added
    return kept.name  # for the page to say
