"""The desktop app beside a copy of itself that already runs: a newer one takes the place of an older one, the same version
opens the panel that is there, and --stop ends the running copy for an installer. Real processes on free ports, with a data
folder of their own; no browser and no icon.

    python3 -m unittest tests.app.test_app_update -v
"""
import importlib.util  # app.py loaded as a file
import json  # the health answer
import os  # the environment of the copies
import pathlib  # paths
import shutil  # clean up
import signal  # how a copy ended
import subprocess  # the copies
import sys  # this Python
import tempfile  # a data folder per test
import textwrap  # the stand-in's source
import time  # waiting
import unittest  # the runner
from unittest import mock  # a Mac, and its lsof

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
APP = ROOT / "apps" / "desktop" / "app.py"  # the app from a checkout

# A copy of the app as another release left it running: it holds the lock, and a server on the port answers for it. `said` is
# what its health answer adds, `state` its state; `deaf` ignores SIGTERM, as a release up to 0.17.0 did on macOS.
OLD_COPY = textwrap.dedent("""
    import http.server, importlib.util, json, os, pathlib, signal, socketserver, sys
    data, port, said, state, deaf = pathlib.Path(sys.argv[1]), int(sys.argv[2]), json.loads(sys.argv[3]), json.loads(sys.argv[4]), sys.argv[5] == "deaf"
    spec = importlib.util.spec_from_file_location("old_copy", sys.argv[6])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    lock = app.only_one(data)  # as the app takes it
    if deaf:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            said_pid = {"app_pid": os.getpid()} if said.get("app_pid") else {}
            body = json.dumps({"ok": True, "app": "offerowl", "api": 1, **said, **said_pid} if self.path == "/health" else state).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a):
            pass
    class Server(http.server.ThreadingHTTPServer):
        server_bind = socketserver.TCPServer.server_bind  # http.server's own asks the network for this PC's name: 35 s on a Mac
    Server(("127.0.0.1", port), H).serve_forever()
""")


def module(name: str):
    """app.py as a module of its own, not started."""
    spec = importlib.util.spec_from_file_location(name, APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipIf(sys.platform == "win32", "signals and lock holders are told from POSIX ones here")
class AppUpdateTests(unittest.TestCase):
    def setUp(self):
        self.app = module("offerowl_desktop_update")
        self.data = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-update-"))  # never the person's data
        self.addCleanup(shutil.rmtree, self.data, True)
        self.port = self.app.free_port()
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith("OFFEROWL_")}, "OFFEROWL_DATA_DIR": str(self.data),
                    "OFFEROWL_LLM": "none", "OFFEROWL_DESKTOP": str(self.data)}

    def old_copy(self, said: dict, state: dict, deaf: bool = False) -> subprocess.Popen:
        """A running copy of another release."""
        p = subprocess.Popen([sys.executable, "-c", OLD_COPY, str(self.data), str(self.port), json.dumps(said), json.dumps(state),
                              "deaf" if deaf else "hears", str(APP)], env=self.env)
        self.addCleanup(p.wait, 10)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        self.assertTrue(self.app.wait_for(lambda: self.app.health(self.port) is not None, 15))
        return p

    def start(self, *args: str) -> subprocess.Popen:
        """This checkout's app, with no browser and no icon."""
        p = subprocess.Popen([sys.executable, str(APP), "--no-browser", "--no-tray", "--port", str(self.port), *args], env=self.env,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.addCleanup(p.stderr.close)
        self.addCleanup(p.wait, 20)
        self.addCleanup(lambda: p.poll() is None and p.terminate())
        return p

    def test_a_newer_app_takes_the_place_of_an_older_one(self):
        """0.0.1 says its version in its state alone, as releases up to 0.17.0 do, and does not name its process."""
        old = self.old_copy({}, {"version": "0.0.1"})
        new = self.start()
        self.assertEqual(-signal.SIGTERM, old.wait(30))  # the one before it was asked to end
        ours = self.app.our_version()
        self.assertTrue(self.app.wait_for(lambda: (self.app.health(self.port) or {}).get("version") == ours, 30))  # the new one's server answers
        self.assertEqual(new.pid, self.app.health(self.port)["app_pid"])
        self.assertIsNone(new.poll())  # and it stays

    def test_the_same_version_and_a_newer_one_are_left_running(self):
        for theirs in (self.app.our_version(), "999.0.0"):
            with self.subTest(running=theirs):
                old = self.old_copy({"version": theirs, "app_pid": True}, {})
                self.assertEqual(0, self.start().wait(30))  # the second start opens the panel that is there, and ends
                self.assertIsNone(old.poll())  # which goes on
                old.kill()
                old.wait(10)

    def test_stop_ends_the_copy_that_runs(self):
        """What an installer does before it replaces the files: the whole app ends, its server with it."""
        running = self.start()
        self.assertTrue(self.app.wait_for(lambda: self.app.health(self.port) is not None, 30))
        asked = subprocess.run([sys.executable, str(APP), "--stop", "--port", str(self.port)], env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, asked.returncode, asked.stderr)
        self.assertEqual(0, running.wait(5))  # ended already, by its own clean stop
        self.assertTrue(self.app.port_free(self.port))
        again = subprocess.run([sys.executable, str(APP), "--stop", "--port", str(self.port)], env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, again.returncode, again.stderr)  # nothing runs: nothing to do

    def test_on_macos_an_older_app_that_hears_no_signal_is_ended_too(self):
        """Up to 0.17.0 a Mac app did not hear SIGTERM while its icon was up, and its server names no process: lsof finds it."""
        old = self.old_copy({}, {"version": "0.17.0"}, deaf=True)
        tools = self.data / "tools"
        tools.mkdir()
        (tools / "lsof").write_text(f'#!/bin/sh\necho "$@" > "{tools}/asked"\necho {old.pid}\n', encoding="utf-8")  # what `lsof -t -- <file>` prints
        (tools / "lsof").chmod(0o755)
        started = time.monotonic()
        with mock.patch.object(self.app.sys, "platform", "darwin"), mock.patch.dict(os.environ, {"PATH": f"{tools}:{os.environ['PATH']}"}):
            lock = self.app.stop_running(self.data, self.port)
        self.assertIsNotNone(lock)  # its place is free
        lock.close()
        self.assertEqual(-signal.SIGKILL, old.wait(5))
        self.assertLess(time.monotonic() - started, 12)  # not the long wait of an app that stops by itself
        self.assertEqual(f"-t -- {(self.data / 'app.lock').resolve()}", (tools / "asked").read_text(encoding="utf-8").strip())

    def test_an_app_with_another_data_folder_on_the_port_is_left_alone(self):
        """The port's server names its own app, which is not the one to stop: that one holds this data folder's lock."""
        mine = self.old_copy({}, {})
        elsewhere = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-update-"))
        self.addCleanup(shutil.rmtree, elsewhere, True)
        self.data, self.port, here = elsewhere, self.app.free_port(), self.data
        other = self.old_copy({"version": "0.0.1", "app_pid": True}, {})
        with mock.patch.object(self.app, "port_free", return_value=True):  # it keeps the port, which the next start says in words
            lock = self.app.stop_running(here, self.port)  # asked about the port the other one holds
        self.assertIsNotNone(lock)
        lock.close()
        self.assertEqual(-signal.SIGTERM, mine.wait(5))
        self.assertIsNone(other.poll())

    def test_a_copy_that_cannot_be_found_is_left_and_said(self):
        old = self.old_copy({}, {"version": "0.17.0"})
        with mock.patch.object(self.app, "lock_holder", return_value=None):  # a system that cannot tell who holds the lock
            self.assertIsNone(self.app.stop_running(self.data, self.port))
            with mock.patch.object(self.app, "data_dir", return_value=self.data):
                self.assertEqual(1, self.app.stop_role(self.port))  # the installer must not go on
        self.assertIsNone(old.poll())

    def test_a_server_its_app_has_just_left_does_not_pass_for_a_running_one(self):
        """Quit, then opened again at once: the old server answers for a second more. The new start waits it out."""
        old = self.old_copy({"version": self.app.our_version(), "app_pid": True}, {})
        self.assertEqual(old.pid, self.app.lock_holder(self.data / "app.lock"))  # read from the system's list of open files
        (self.data / "app.lock").unlink()  # its lock is gone, as when the app itself has ended
        timer = subprocess.Popen([sys.executable, "-c", f"import os, time; time.sleep(2); os.kill({old.pid}, 9)"])  # the server ends a moment later
        self.addCleanup(timer.wait, 10)
        new = self.start()
        self.assertTrue(self.app.wait_for(lambda: (self.app.health(self.port) or {}).get("app_pid") == new.pid, 30))  # it started a server of its own
        self.assertIsNone(new.poll())

    def test_a_kill_ends_the_app_while_the_icons_loop_has_the_main_thread(self):
        """AppKit's loop is one long call into the system, in which Python runs no signal handler. The icon here waits in such a
        call (a lock of the C library, which a signal does not interrupt): the app must end all the same, its server with it."""
        icon = textwrap.dedent("""
            import ctypes, importlib.util, sys, types
            libc, lock = ctypes.CDLL(None), (ctypes.c_byte * 128)()
            libc.pthread_mutex_init(lock, None)
            class Icon:
                def __init__(self, *a): self.visible = False
                def run(self, setup):
                    import threading
                    threading.Thread(target=setup, args=(self,), daemon=True).start()
                    libc.pthread_mutex_lock(lock)
                    print("the loop runs", flush=True)
                    libc.pthread_mutex_lock(lock)  # held already: it returns when stop() lets go, and for nothing else
                def stop(self): libc.pthread_mutex_unlock(lock)
            sys.modules["pystray"] = types.SimpleNamespace(Icon=Icon, Menu=lambda *a: a, MenuItem=lambda *a, **k: a)
            spec = importlib.util.spec_from_file_location("app_with_an_icon", sys.argv[1])
            app = importlib.util.module_from_spec(spec)
            sys.argv[0] = app.__file__ = sys.argv[1]
            spec.loader.exec_module(app)
            app.tray_image = lambda *a, **k: None
            app.on_icon_loop = lambda fn, *a: fn(*a)  # this icon takes a call from any thread
            app.dress_for_macos = lambda *a: None
            sys.exit(app.main(["--no-browser", "--port", sys.argv[2]]))
        """)
        p = subprocess.Popen([sys.executable, "-c", icon, str(APP), str(self.port)], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait, 20)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        for line in p.stdout:  # its log lines, then the icon's own
            if "the loop runs" in line:
                break
        time.sleep(1)  # inside the call by now
        p.send_signal(signal.SIGTERM)
        self.assertEqual(0, p.wait(15))  # its own clean end: a stop that was asked for
        self.assertTrue(self.app.port_free(self.port))  # and no server left

    def test_versions_compare_as_numbers(self):
        n = self.app.numbers
        self.assertLess(n("0.9.0"), n("0.10.0"))
        self.assertLess(n("0.17.0"), n("v0.17.1"))
        self.assertEqual((), n(""))  # a panel that does not say is never replaced


if __name__ == "__main__":  # run as a script
    unittest.main()
