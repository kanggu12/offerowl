"""The agent card: which AI backend Offerowl uses, whether it is signed in, as whom, and how much of the plan is used.

It follows Sidenote's server/agents.py:
- Claude Code: `claude auth status --json` (local state only) for the sign-in, the account and the plan; the plan's tier
  ("Max 20x") from the login file; the plan's usage from the address Claude Code's own /usage reads, with the login
  Claude Code keeps, when that address is set (OFFEROWL_USAGE_URL, and OFFEROWL_USAGE_HEADER for the one header it
  needs, "Name: value"; Sidenote's server/agents.py names both). The token is read, never written, never logged and
  sent to that address only.
- Codex: `codex login status`, and the account and plan from the claims of its login token.
- A local OpenAI-compatible server, or none.

One backend at a time (docs/ARCHITECTURE.md, decision 1). The card's data is cached: the CLIs take a second or two to answer,
and the usage address is asked at most every two minutes.
"""
from __future__ import annotations

import base64  # the Codex token's claims
import json  # CLI output and login files
import os  # environment and home
import re  # plan tier names
import shutil  # is a CLI on PATH
import subprocess  # the CLIs
import sys  # Windows command files
import threading  # the cache lock
import time  # cache ages
import urllib.request  # the usage address and the local server
from datetime import datetime  # usage reset times
from pathlib import Path  # login files

USAGE_URL = os.environ.get("OFFEROWL_USAGE_URL", "")  # the plan usage address (unset: the card shows no usage); a stand-in in the tests
USAGE_HEADER = os.environ.get("OFFEROWL_USAGE_HEADER", "")  # "Name: value", the one extra header that address asks for
USAGE_EVERY = 120  # seconds between two reads of the plan's usage
STATUS_EVERY = 60  # seconds between two reads of the sign-in state
BACKENDS = ("auto", "claude-code", "codex", "openai-compat", "none")  # what the menu offers
INSTALL_URL = {"claude-code": "https://docs.claude.com/en/docs/claude-code/setup", "codex": "https://github.com/openai/codex"}  # install pages


def home() -> Path:
    """The home folder the CLIs keep their logins in (HOME, else the profile folder on Windows)."""
    return Path(os.environ.get("HOME") or Path.home())  # Path.home() reads USERPROFILE on Windows


def cli(name: str) -> str | None:
    """The full path of a CLI on PATH, or None."""
    return shutil.which(name)  # claude, claude.exe, claude.cmd


def run_cli(path: str, args: list, timeout: float = 20) -> tuple[int, str]:
    """Run a CLI and return (exit code, output). A Windows .cmd shim needs cmd.exe to start."""
    cmd = [path, *args]  # the command
    if sys.platform == "win32" and path.lower().endswith((".cmd", ".bat")):  # npm's shims on Windows
        cmd = ["cmd", "/c", *cmd]  # through the shell that runs them
    flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW: no console flash from the windowless app
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, stdin=subprocess.DEVNULL, creationflags=flags)  # a hung or missing CLI must not hold a request
    except (OSError, subprocess.TimeoutExpired) as exc:  # missing, or it hung
        return 1, str(exc)
    return r.returncode, (r.stdout or "") + (r.stderr or "")  # both streams


def claude_tier() -> str:
    """The plan's tier from Claude Code's login file ("Max 20x"), or "" (macOS keeps the login in the keychain)."""
    try:
        oauth = json.loads((home() / ".claude" / ".credentials.json").read_text(encoding="utf-8")).get("claudeAiOauth") or {}  # the login Claude Code keeps
    except (OSError, ValueError, AttributeError):  # no file, broken JSON or another shape
        return ""  # no file here
    times = re.search(r"max_(\d+)x", str(oauth.get("rateLimitTier") or ""))  # default_claude_max_20x
    kind = str(oauth.get("subscriptionType") or "")  # max, pro, team
    return f"Max {times.group(1)}x" if kind == "max" and times else kind.capitalize()


def claude_status() -> dict:
    """Claude Code: installed, signed in, the account's address and the plan."""
    path = cli("claude")  # the CLI
    if not path:  # nothing to ask
        return {"installed": False, "signed_in": False}  # not on this PC
    code, out = run_cli(path, ["auth", "status", "--json"])  # local state, no network
    try:
        d = json.loads(out[out.index("{"):]) if "{" in out else {}  # the JSON part
    except ValueError:  # not JSON: shown as signed out
        d = {}  # unreadable: shown as not signed in
    plan = claude_tier() or str(d.get("subscriptionType") or "").capitalize()  # tier, else the plain plan name
    return {"installed": True, "signed_in": bool(d.get("loggedIn")), "email": str(d.get("email") or ""),
            "plan": plan, "method": str(d.get("authMethod") or "")}  # what the card shows


def codex_status() -> dict:
    """Codex: installed, signed in, and the account and plan from its login token's claims."""
    path = cli("codex")  # the CLI
    if not path:  # nothing to ask
        return {"installed": False, "signed_in": False}
    code, out = run_cli(path, ["login", "status"])  # 0 and "Logged in ..." when it is
    info = {"installed": True, "signed_in": code == 0 and "not logged in" not in out.lower()}  # its exit code and its words both say it
    try:
        token = (json.loads((home() / ".codex" / "auth.json").read_text(encoding="utf-8")).get("tokens") or {}).get("id_token") or ""  # the login Codex keeps
        part = token.split(".")[1]  # the claims
        claims = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))  # padded base64
        info["email"] = str(claims.get("email") or "")  # the account
        info["plan"] = str((claims.get("https://api.openai.com/auth") or {}).get("chatgpt_plan_type") or "").capitalize()  # ChatGPT plan name, when the token carries one
    except (OSError, ValueError, IndexError, AttributeError):  # no file or an unreadable token: no account to show
        pass  # no claims to show
    return info


def _when(text) -> float | None:
    """An ISO 8601 time with a zone, as the usage address writes it, in epoch seconds (Python 3.10 needs the help)."""
    if not isinstance(text, str) or not text:  # nothing to read
        return None  # no time
    text = text.replace("Z", "+00:00")  # 3.10 reads no 'Z'
    text = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], text, count=1)  # six figures of a second
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:  # a time this parser does not know
        return None


def plan_usage(body: dict) -> dict:
    """The usage address's answer as the card shows it: the five-hour session and the week, each as a share used and
    when it starts again (None when the window is not running)."""
    def window(w):
        if not isinstance(w, dict) or not isinstance(w.get("utilization"), (int, float)):  # a window the address did not send
            return None  # not running
        return {"used": round(min(100.0, max(0.0, float(w["utilization"]))), 1), "resets": _when(w.get("resets_at"))}
    return {"session": window(body.get("five_hour")), "week": window(body.get("seven_day"))}


def read_usage() -> dict | None:
    """Claude Code's plan usage now, or None (no login file, a token run out, no network). Never raises."""
    if os.environ.get("OFFEROWL_USAGE", "1") == "0" or not USAGE_URL:  # turned off, or no address set
        return None
    if not USAGE_URL.startswith(("https://", "http://127.0.0.1:")):  # the login goes over TLS, or to a stand-in on this PC
        return None
    try:
        oauth = json.loads((home() / ".claude" / ".credentials.json").read_text(encoding="utf-8")).get("claudeAiOauth") or {}  # read only: the CLI owns this file
        token = oauth.get("accessToken")  # read, never written: the CLI refreshes it
        if not isinstance(token, str) or not token or (oauth.get("expiresAt") or 0) / 1000 < time.time() + 30:  # a token about to expire would only fail
            return None  # none, or about to run out
        headers = {"Authorization": f"Bearer {token}", "User-Agent": "offerowl"}  # the login Claude Code keeps
        name, _, value = USAGE_HEADER.partition(":")  # the address's own extra header, when set
        if name.strip() and value.strip():  # both halves are needed for a header
            headers[name.strip()] = value.strip()  # the name and value as given
        req = urllib.request.Request(USAGE_URL, headers=headers)  # one GET with the login
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}) if USAGE_URL.startswith("http://127.") else  # a local stand-in must not go through a proxy
                                             urllib.request.ProxyHandler())  # no proxy for a local stand-in
        with opener.open(req, timeout=8) as r:  # short: the card must not wait
            return {**plan_usage(json.load(r)), "at": round(time.time())}
    except Exception:  # anything at all: the card shows no usage, and nothing of the login reaches a log
        return None


def local_status(url: str, model: str) -> dict:
    """A local OpenAI-compatible server: does it answer its model list."""
    if not url:  # no address set: not usable
        return {"installed": False, "signed_in": False}  # no address set
    base = re.sub(r"/v1/?$", "", url.strip().rstrip("/"))  # as llm.py reads it
    base = base if re.match(r"https?://", base) else "http://" + base  # an address typed without its scheme
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # local: no proxy
        with opener.open(base + "/v1/models", timeout=3) as r:  # the cheapest request every such server answers
            ok = r.status == 200  # only a plain OK counts
    except OSError:  # refused, timed out or unreachable
        ok = False  # not answering
    return {"installed": True, "signed_in": ok, "plan": model}


class AgentCard:
    """The card's data, refreshed in the background so a request never waits for a CLI."""

    def __init__(self, settings_fn):
        self.settings_fn = settings_fn  # returns the current settings dict
        self.lock = threading.Lock()  # one refresh at a time
        self.cache: dict = {"checking": True}  # shown until the first check ends
        self.at = 0.0  # when the sign-in state was read
        self.usage_at = 0.0  # when the usage was read
        self.usage: dict | None = None  # the last usage
        self.login_proc: subprocess.Popen | None = None  # a sign-in started from the panel

    def chosen(self, st: dict | None = None) -> str:
        """The backend in use: the setting, with "auto" resolved to Claude Code, else Codex, else none."""
        s = self.settings_fn()  # current settings
        want = s.get("backend") or "auto"  # the choice
        if os.environ.get("OFFEROWL_PANEL_AGENT") == "standin":  # the tests' and the app check's stand-in
            return "standin"
        if want != "auto":  # a choice in the menu wins
            return want
        st = st or self.cache  # last known states
        if (st.get("claude") or {}).get("installed"):  # Claude Code first, as llm.py's default order
            return "claude-code"
        if (st.get("codex") or {}).get("installed"):  # then Codex
            return "codex"
        return "none"

    def refresh(self, force: bool = False) -> dict:
        """Read the states again when they are old (or when forced) and return the card."""
        with self.lock:  # one refresh at a time
            now = time.time()  # one clock for both ages below
            if force or now - self.at > STATUS_EVERY or self.cache.get("checking"):  # only when the last look is old
                s = self.settings_fn()  # settings
                st = {"claude": claude_status(), "codex": codex_status(),  # every option, so the menu knows what this PC has
                      "local": local_status(s.get("llm_url", ""), s.get("llm_model", ""))}  # every option
                self.cache, self.at = st, now  # kept
            name = self.chosen(self.cache)  # the backend in use
            if name == "claude-code" and (self.cache.get("claude") or {}).get("signed_in") \
                    and (force or now - self.usage_at > USAGE_EVERY):  # usage only for a signed-in Claude Code, and not too often
                self.usage, self.usage_at = read_usage(), now  # the plan's usage
            return self.card()

    def card(self) -> dict:
        """What the panel draws: the backend, its state, the account and the usage."""
        name = self.chosen(self.cache)  # the backend in use
        if name == "none" and (self.settings_fn().get("backend") or "auto") == "auto" and not self.cache.get("checking"):
            name = "claude-code"  # "auto" found no CLI: the default agent is shown as not installed, not as switched off
        st = {"claude-code": self.cache.get("claude"), "codex": self.cache.get("codex"),  # the chosen backend's own state
              "openai-compat": self.cache.get("local")}.get(name) or {}  # its state
        if name == "standin":  # the stand-in has nothing to sign in to
            state = "ready"  # the stand-in always answers
        elif name == "none":  # the person turned the agent off
            state = "off"  # no agent
        elif self.cache.get("checking"):  # the first look has not ended
            state = "checking"  # the pill says so
        elif not st.get("installed"):  # the CLI is not on this PC
            state = "missing"  # not on this PC
        else:
            state = "ready" if st.get("signed_in") else "signed_out"  # installed: signed in or not
        return {"backend": name, "state": state, "email": st.get("email", ""), "plan": st.get("plan", ""),
                "usage": self.usage if name == "claude-code" and state == "ready" else None,  # usage belongs to a ready Claude Code only
                "found": [k for k, v in (("claude-code", self.cache.get("claude")), ("codex", self.cache.get("codex")))  # the CLIs found, for the menu's choices
                          if (v or {}).get("installed")],  # what this PC has, for the menu
                "install": INSTALL_URL.get(name, ""), "signing_in": self.signing_in()}  # where to get it, and a sign-in in progress

    def signing_in(self) -> bool:
        """A sign-in started from the panel is still running."""
        return self.login_proc is not None and self.login_proc.poll() is None

    def start_login(self) -> bool:
        """Start the chosen CLI's own sign-in, which opens the browser. Returns False when there is no CLI to start."""
        name = self.chosen()  # which agent
        path = cli({"claude-code": "claude", "codex": "codex"}.get(name, "")) if name in ("claude-code", "codex") else None  # only the two CLIs have a sign-in
        if not path or self.signing_in():  # no CLI, or one sign-in is enough
            return bool(path)  # nothing to start, or one is running
        args = ["auth", "login"] if name == "claude-code" else ["login"]  # each CLI's sign-in
        cmd = ["cmd", "/c", path, *args] if sys.platform == "win32" and path.lower().endswith((".cmd", ".bat")) else [path, *args]  # npm's Windows shims need cmd.exe
        flags = 0x08000000 if sys.platform == "win32" else 0  # no console window
        self.login_proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,  # detached: the browser flow may take minutes
                                           creationflags=flags, start_new_session=sys.platform != "win32")  # runs on its own
        self.at = 0.0  # read the state again soon
        return True
