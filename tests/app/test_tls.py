"""An https address is checked against the system's certificates also where Python finds none: the desktop app's own Python on
another Mac, or on another Linux than the one it was built on. A server with a made-up certificate on this PC; nothing leaves it.

    python3 -m unittest tests.app.test_tls -v
"""
import http.server  # the server asked
import json  # its answer
import os  # the two settings that say where Python looks
import pathlib  # paths
import shutil  # clean up, and the tool that makes the certificate
import ssl  # the server's side
import subprocess  # openssl
import sys  # the import path
import tempfile  # a folder for the certificate
import threading  # the server beside the test
import time  # a fetch's deadline
import unittest  # the runner
import urllib.parse  # a link's parts
from unittest import mock  # the places looked in

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
for p in (ROOT, ROOT / "src"):  # apps/ and the engine's modules
    sys.path.insert(0, str(p))
import llm  # noqa: E402  a model server on the web
import tls  # noqa: E402  the code under test
from apps.api.services.applications import postings  # noqa: E402  a posting's link
from decide import jev  # noqa: E402  the decision gateway


class H(http.server.BaseHTTPRequestHandler):
    """Answers a page to a GET and a model's words to a POST."""

    def say(self, body: bytes, kind: str):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.say(b"<p>Nurse, night shifts</p>", "text/html")

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.say(json.dumps({"choices": [{"message": {"content": "pong"}}], "answers": {}}).encode(), "application/json")

    def log_message(self, *_args):  # nothing on the test's output
        pass


@unittest.skipUnless(shutil.which("openssl"), "openssl makes the test's certificate")
class SystemCertificatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-tls-"))
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        cls.cert = cls.tmp / "cert.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext",
                        "subjectAltName=DNS:localhost", "-keyout", str(cls.tmp / "key.pem"), "-out", str(cls.cert)], check=True, capture_output=True)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        server.handle_error = lambda *_: None  # a refused handshake is what some of the tests want
        own = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        own.load_cert_chain(cls.cert, cls.tmp / "key.pem")
        server.socket = own.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.port = server.server_address[1]
        cls.url = f"https://localhost:{cls.port}"

    def setUp(self):
        none = str(self.tmp / "absent")  # Python's own places do not exist, as in the desktop app on another Mac
        for patch in (mock.patch.dict(os.environ, {"SSL_CERT_FILE": none, "SSL_CERT_DIR": none, "OFFEROWL_LLM_URL": self.url, "OFFEROWL_JEV_URL": self.url,
                                                   "OFFEROWL_JEV_KEY": "k", "OFFEROWL_JEV_SEND": "1"}),
                      mock.patch.object(tls, "BUNDLES", (str(self.tmp / "not-here.pem"), str(self.cert)))):  # the system's own file
            patch.start()
            self.addCleanup(patch.stop)
        for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):  # this PC's own proxy has no part here
            os.environ.pop(name, None)

    def page(self) -> bytes:
        """The page, over the connection a posting's link is fetched with."""
        conn = postings.PinnedTLS("localhost", self.port, ["127.0.0.1"], time.monotonic() + 10)
        self.addCleanup(conn.close)
        conn.request("GET", "/")
        return conn.getresponse().read()

    @unittest.skipIf(sys.platform == "win32", "Windows keeps its certificates in the system, where Python reads them")
    def test_every_https_address_is_reached_with_the_systems_certificates(self):
        self.assertIn(b"night shifts", self.page())
        self.assertEqual("pong", llm._openai_compat("ping", None, 10))
        self.assertEqual({}, jev.systemone("state", {}, timeout=10)["answers"])
        via_proxy = postings.fetch_through_proxy(urllib.parse.urlsplit(self.url + "/"), time.monotonic() + 10)  # no proxy is set: it goes there itself
        self.assertIn(b"night shifts", via_proxy[3])

    @unittest.skipIf(sys.platform == "win32", "Windows keeps its certificates in the system, where Python reads them")
    def test_on_a_mac_the_authorities_its_file_leaves_out_are_trusted_too(self):
        # macOS's /etc/ssl/cert.pem holds fewer authorities than the system trusts: example.com opened in Safari and not here
        tls.apple_roots.cache_clear()
        self.addCleanup(tls.apple_roots.cache_clear)
        said = subprocess.CompletedProcess([], 0, self.cert.read_text(encoding="utf-8"), "")  # what `security` prints
        with mock.patch.object(tls, "BUNDLES", ()), mock.patch.object(tls.sys, "platform", "darwin"), mock.patch.object(tls.subprocess, "run", return_value=said) as run:
            self.assertIn(b"night shifts", self.page())
            self.assertIn(b"night shifts", self.page())
        self.assertEqual(1, run.call_count)  # asked once

    def test_a_refused_certificate_is_not_called_a_bad_link(self):
        with mock.patch.object(tls, "BUNDLES", ()), self.assertRaises(ValueError) as refused:
            postings.fetch(self.url + "/", allow_local=True)
        self.assertEqual("unreachable", str(refused.exception))

    def test_a_certificate_the_system_does_not_know_is_still_refused(self):
        with mock.patch.object(tls, "BUNDLES", ()), self.assertRaises(ssl.SSLCertVerificationError):
            self.page()

    @unittest.skipIf(sys.platform == "win32", "Windows reads its own store first")
    def test_where_python_finds_its_certificates_nothing_is_added(self):
        other = self.tmp / "own.pem"  # a person's own choice, by SSL_CERT_FILE
        other.write_bytes(self.cert.read_bytes())
        with mock.patch.dict(os.environ, {"SSL_CERT_FILE": str(other)}), mock.patch.object(tls, "BUNDLES", (str(self.tmp / "key.pem"),)):  # no certificate: reading it would fail
            self.assertEqual(1, tls.context().cert_store_stats()["x509_ca"])


if __name__ == "__main__":  # run as a script
    unittest.main()
