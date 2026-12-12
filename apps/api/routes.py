"""The gateway: every endpoint of Offerowl's API, with no HTTP in it. handle(method, path, query, body) returns (status,
answer, content type). The panel's server and `python3 -m apps.api` put it behind HTTP with the safety rules of web.py;
the command line can call it in this process (client.py). docs/ARCHITECTURE.md lists the same table in words.

The endpoints are the services' own: each service's routes.py holds its table (apps/api/services/<service>/routes.py),
and the gateway gathers them, after its own few for what the API object itself keeps (the health check, the state, the
settings, undo and the history, the schemas). It routes and frames the answers; it does no work of its own. No two
routes of all the tables match one path (tests/app/test_architecture.py checks it), so the order they are gathered in
never decides an answer.

Writes answer {"ok": true, ...} with the whole new state under "state" (the panel redraws from it), unless the query
has state=0. Errors answer {"error": code, "what": detail}: 400 for a refused request, 404 for an unknown path or
file, 500 for a bug (logged, never shown).
"""
from __future__ import annotations

import logging  # bugs go to the log
import os  # the desktop app's process id, in the health answer
import re  # the schemas' path

from intake import nfc, nfc_all, picture  # src/intake.py (on the path apps/api sets): every word and name that comes in, in one spelling

from .app import app_version  # the release that answers
from .core.routing import JSON, NotFound, matches, text_field  # the answers' shapes, how a route's matcher is read, a request's text
from .core.workspace import HISTORY_MAX  # the undo steps a workspace keeps: the most one request can take back
from .services import agent, applications, documents, insights, interview, library, profile  # the services, each with its table

log = logging.getLogger("offerowl.api")  # the API's log


# ------------------------------------------------------------------ the API object's own endpoints


def get_health(a, q, m):
    """GET /api/v1/health (also /health): liveness; "app" tells Offerowl from another server on the port, "version" which
    release answers, and "app_pid" the desktop app that started this server, when one did: a newer app stops that one first."""
    parent = os.environ.get("OFFEROWL_APP_PARENT", "")  # set by the desktop app alone
    return 200, {"ok": True, "app": "offerowl", "api": 1, "version": app_version(),  # the desktop app's check reads it
                 **({"app_pid": int(parent)} if parent.isdigit() else {})}, JSON


def get_state(a, q, m):
    """GET /api/v1/state: everything the panel draws (a poll: polls that come together share one state). ?job=<id>: the state
    as a window that shows that application sees it (a window opened on its scripts keeps its own application, and the
    panel's other windows keep theirs): its job and whether its English edition has its translation, nothing changed."""
    st = a.state_for_poll()  # fresh, or the one being made when this poll came (nothing written since it began)
    own = str(q.get("job") or "")  # the application the window shows, when it is its own
    if own and own != st.get("job") and any(j.get("id") == own for j in st.get("jobs") or []):  # an application there is, not the one in view
        st = {**st, "job": own, "english": bool(a.tasks.english_for(own))}  # a copy: the shared state stays the server's
    return 200, st, JSON


def get_history(a, q, m):
    """GET /api/v1/history: the undo steps."""
    return 200, {"steps": a.ws.history()}, JSON


def get_schema(a, q, m):
    """GET /api/v1/schema/<name>: the data model, for tools."""
    from core.schema import validate  # the names
    if m.group(1) not in validate.NAMES:  # unknown name
        raise NotFound(m.group(0))  # 404
    return 200, validate.load(validate.NAMES[m.group(1)])[0], JSON  # the schema itself


def post_undo(a, req, path):
    """POST /api/v1/undo: the undo button; {"only": id} from a toast takes back that step only."""
    t = a.tasks  # long tasks
    with a.ws.lock:  # the newest step is looked at and taken back in one go
        if req.get("only") is not None and text_field(req, "only") != a.ws.newest()[0]:  # another change came after it (or it was undone)
            return {"undone": None, "moved": True}  # nothing is taken back: the page says the change is in the history
        label = a.ws.undo()  # the files back
        if label is not None and not t.busy("ingest"):  # a reading's step put back the list as it was while those files were read
            t.unstick()  # so none stays "reading" with no reading running (under the lock: a reading starting now marks its files after this)
    if label is not None:  # something was undone
        a.facts.rebuild()  # the profile follows the restored facts
    return {"undone": label}  # the page says what came back


def post_history_undo(a, req, path):
    """POST /api/v1/history/undo: back to an earlier point of the history."""
    t = a.tasks  # long tasks
    n = req.get("steps")  # how many changes to take back: said, never guessed
    n = int(n) if isinstance(n, str) and n.isdigit() else n  # "2", as a command line may write it
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= HISTORY_MAX:  # none, 0, a negative, a word or more than the history keeps:
        raise ValueError("steps")  # refused before anything is undone (0 or none used to undo the newest change)
    done = []  # the labels taken back
    with a.ws.lock:  # the newest step is compared and the steps taken back in one go
        if req.get("newest") is not None and text_field(req, "newest") != a.ws.newest()[0]:  # a change came after the list the page drew
            return {"undone": [], "moved": True}  # nothing is taken back: n would now count that newer change too
        for _ in range(n):  # one step at a time
            label = a.ws.undo()  # the newest step
            if label is None:  # nothing left
                break  # stop
            done.append(label)  # remembered
        if done and not t.busy("ingest"):  # as for one undo: no file stays "reading" with no reading running
            t.unstick()
    if done:  # the profile follows
        a.facts.rebuild()  # once
    return {"undone": done}  # what came back


def post_settings(a, req, path):
    """POST /api/v1/settings: the settings menu."""
    a.set_settings(req)  # each value checked
    return None  # the new state is the whole answer


OWN_GET = (  # the API object's own reads
    (("/api/v1/health", "/health"), get_health),
    ("/api/v1/state", get_state),
    ("/api/v1/history", get_history),
    (re.compile(r"/api/v1/schema/([a-z]+)").fullmatch, get_schema),
)
OWN_POST = (  # and writes
    ("/api/v1/undo", post_undo),
    ("/api/v1/history/undo", post_history_undo),
    ("/api/v1/settings", post_settings),
)

SERVICES = (profile, applications, documents, interview, agent, library, insights)  # every service, each with its own table
GET = OWN_GET + tuple(r for s in SERVICES for r in s.GET_ROUTES)  # every read: (matcher, handler)
POST = OWN_POST + tuple(r for s in SERVICES for r in s.POST_ROUTES)  # every write
UPLOADS = {u.path: u for s in SERVICES for u in s.UPLOAD_ROUTES}  # every file upload, by its path (web.py reads its body)


PATH_FIELDS = ("paths",)  # a write's fields that name files to open on this PC: they stay as the disk gave them


def composed(body: dict) -> dict:
    """A write's body with every text in one spelling (src/intake.py): a posting pasted from a Mac's PDF may hold each Korean
    syllable as its letters, and no rule behind this door finds its words. The panel, the command line and the agent's
    tools all come through here."""
    return {k: v if k in PATH_FIELDS else nfc_all(v) for k, v in body.items()}  # a path is opened, never read as words


class Router:
    """The API's table. One per running API."""

    def __init__(self, api):
        self.api = api  # the state and the actions

    def handle(self, method: str, path: str, query: dict | None = None, body: dict | None = None) -> tuple[int, object, str]:
        """One request. `query` maps names to values (the first of each), `body` is a write's JSON object."""
        query = query or {}  # no query
        self.api.request_began()  # the fits made in the background wait while a request is answered
        try:
            return self._handle(method, path, query, body)
        finally:
            self.api.request_ended()

    def _handle(self, method: str, path: str, query: dict, body: dict | None) -> tuple[int, object, str]:
        """handle(), counted."""
        try:
            if method == "GET":  # reads
                return self.get(path, query)  # status, answer, type
            if method == "HEAD":  # a read's headers: its own cheap head where it has one
                return self.head(path, query)
            if method == "POST":  # writes
                self.api.ws.forget_mine()  # this request's own undo step, if it makes one, is named in its answer
                out = self.post(path, composed(body or {}))  # the action, on words in one spelling
                if out is not None and not isinstance(out, dict):  # a raw answer (never for writes today)
                    return 200, out, JSON  # as it is
                answer = {"ok": True, **(out or {})}  # the action's own fields
                if self.api.ws.mine() and "step" not in answer:  # the undo step this write made: {"only": step} takes back that one alone
                    answer["step"] = self.api.ws.mine()
                self.api.state_dirty()  # a write: the next state is made anew
                if str(query.get("state", "1")) != "0":  # the panel redraws from the state
                    answer["state"] = self.api.state()  # the whole new state
                return 200, answer, JSON  # done
            return 405, {"error": "method"}, JSON  # only GET and POST
        except NotFound:  # no such path or file
            return 404, {"error": "not_found"}, JSON  # an unknown path
        except PermissionError as exc:  # refused by a rule (a locked job), or the system refusing a file
            if exc.errno is not None:  # the system's own refusal (a folder that cannot be written): its words hold the path
                log.exception("%s %s", method, path)  # the path goes to the log, never to the page
                if documents.desktop_refused(exc):  # the one folder of the person's own this writes to: the page says what to allow
                    return 400, {"error": "bad_request", "what": "desktop_refused"}, JSON
                return 500, {"error": "unexpected"}, JSON  # the page shows a general error
            return 403, {"error": str(exc)}, JSON  # names the rule
        except ValueError as exc:  # an action refused the request
            return 400, {"error": "bad_request", "what": str(exc)}, JSON  # "what" names the check
        except Exception:  # a bug: logged, answered
            log.exception("%s %s", method, path)  # the traceback goes to the log, not the page
            return 500, {"error": "unexpected"}, JSON  # the page shows a general error

    def get(self, path: str, q: dict) -> tuple[int, object, str]:
        """The read routes: the first that matches answers."""
        for matcher, handler in GET:  # the API object's own, then each service's
            m = matches(matcher, path)  # True for an exact path, a pattern's match, or None
            if m:
                return handler(self.api, q, m)  # status, answer, type
        raise NotFound(path)  # no route matched

    def head(self, path: str, q: dict) -> tuple[int, object, str]:
        """A HEAD: the read's own head where it has one (core/routing.cheap_head: a backup, the calendar file, a listing),
        which does no work for a body that is never sent; else the read itself, as a GET, its body dropped by web.py."""
        for matcher, handler in GET:  # the same table as the reads
            m = matches(matcher, path)  # this route's match, or None
            if m:
                return (getattr(handler, "head", None) or handler)(self.api, q, m)  # status, answer, type
        raise NotFound(path)  # no route matched

    def post(self, path: str, req: dict) -> dict | None:
        """The JSON writes. Each returns extra fields for the answer, or None."""
        for matcher, handler in POST:  # the API object's own, then each service's
            if matches(matcher, path):
                return handler(self.api, req, path)  # the action's own fields
        raise NotFound(path)  # an unknown write

    @staticmethod
    def upload(path: str):
        """The upload route of a path (core/routing.Upload), or None: web.py reads such a body itself, under the route's cap."""
        return UPLOADS.get(path)

    def upload_answer(self, route, query: dict, name, data) -> tuple[int, dict]:
        """An upload's answer, framed as a JSON write's: {"ok": true, ...} with the undo step it made named in "step" (a
        material, a form's questions, a source, an own or a sent file each made one the page could not take back alone), or
        400 {"error": "bad_request", "what": <check>}, the shape of every other refusal ({"error": "job"} had no what). A
        refusal of the system (PermissionError) and a bug go on to web.py, as they do for every write."""
        self.api.request_began()  # the fits made in the background wait for it too
        try:
            self.api.ws.forget_mine()  # a kept-alive connection's thread served an earlier write: its step is not this one's
            try:
                if isinstance(name, str) and isinstance(data, bytes):  # one file (a backup has no name and is never in memory)
                    name, data = picture(nfc(name), data)  # an iPhone's HEIC goes on as a JPEG, whichever door it came by; refused in its own words where this computer cannot turn it
                got = route.handler(self.api, query, name, data)  # the service keeps it, its name in one spelling (a Mac's Finder hands 이력서.pdf over letter by letter)
            except ValueError as exc:  # a kind it does not take, a file that is not what its name says, no such job
                return 400, {"error": "bad_request", "what": str(exc)}
            answer = {"ok": True, **(got or {})}  # what was kept: the page draws it
            if self.api.ws.mine() and "step" not in answer:  # the undo step this upload made: {"only": step} takes back that one alone
                answer["step"] = self.api.ws.mine()
            self.api.state_dirty()  # a write: the next state is made anew
            return 200, answer
        finally:
            self.api.request_ended()
