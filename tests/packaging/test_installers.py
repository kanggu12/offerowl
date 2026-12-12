"""The installers a release carries (scripts/install.sh, install.ps1, installers.sh): each copy installs its own release,
and the Linux one installs the app for this user, linked by name, with no network (curl is a stand-in that serves a made-up
release) and nothing opened (OFFEROWL_INSTALL_ONLY). The macOS part runs here too, with stand-ins for the programs only a Mac
has and a folder of the test's own for /Applications.

    python3 -m unittest tests/packaging/test_installers.py -v
"""
import io  # the made-up app's archive
import os  # the environment of the install
import pathlib  # paths
import platform  # which machine this is
import shutil  # clean up
import subprocess  # the scripts as people run them
import sys  # which system this is
import tarfile  # the Linux app's archive
import tempfile  # a home per test
import unittest  # the runner

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
SCRIPTS = ROOT / "scripts"

FAKE_CURL = """#!/bin/sh
# curl for the test: the latest release's redirect, or the made-up archive, never the network
out=""; url=""; effective=0
while [ $# -gt 0 ]; do
  case "$1" in
    -o) out=$2; shift ;;
    -w) effective=1; shift ;;
    -*) ;;
    *) url=$1 ;;
  esac
  shift
done
echo "$url" >> "$CALLS"
if [ "$effective" = 1 ]; then printf '%s' "https://github.com/kanggu12/offerowl/releases/tag/v9.9.9"; exit 0; fi
case "$url" in
  */offerowl-9.9.9-linux-x64.tar.gz | */offerowl-9.9.9-macos-*.zip) cp "$ARCHIVE" "$out" ;;
  *) exit 22 ;;
esac
"""


@unittest.skipUnless(os.name == "posix" and shutil.which("sh") and shutil.which("tar"), "a POSIX shell and tar")
class InstallersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-install-"))  # never the person's home
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_each_copy_installs_its_own_release(self):
        """installers.sh writes the three installers with the release in their first lines and their usage lines."""
        out = self.tmp / "out"
        subprocess.run(["sh", str(SCRIPTS / "installers.sh"), "v1.2.3", str(out)], check=True, capture_output=True)
        names = sorted(p.name for p in out.iterdir())
        self.assertEqual(["offerowl-1.2.3-linux-installer.sh", "offerowl-1.2.3-macos-installer.sh", "offerowl-1.2.3-windows-installer.ps1"], names)
        sh = (out / "offerowl-1.2.3-linux-installer.sh").read_text(encoding="utf-8")
        self.assertIn('\nrelease="v1.2.3"\n', sh)
        self.assertIn("/releases/download/v1.2.3/offerowl-1.2.3-linux-installer.sh | sh", sh)
        ps = (out / "offerowl-1.2.3-windows-installer.ps1").read_text(encoding="utf-8")
        self.assertIn("\n  $release = 'v1.2.3'\n", ps)
        self.assertIn("/releases/download/v1.2.3/offerowl-1.2.3-windows-installer.ps1 | iex", ps)
        bad = subprocess.run(["sh", str(SCRIPTS / "installers.sh"), "v1.2.3'; rm -rf /", str(out)], capture_output=True)
        self.assertNotEqual(0, bad.returncode)  # a tag that would end up inside the scripts' quotes is refused

    def test_the_scripts_are_ascii(self):
        """Windows PowerShell 5.1 reads a .ps1 without a byte order mark in the system's code page: anything but ASCII
        would change on the way."""
        for name in ("install.ps1", "install.sh", "installers.sh"):
            (SCRIPTS / name).read_bytes().decode("ascii")  # raises on any other byte

    def test_the_windows_installer_quits_the_running_app_before_it_replaces_it(self):
        """The Offerowl that runs from the folder holds the port: left running, the new one would open the old one's panel. An
        agent's own `offerowl.exe mcp` stays."""
        ps = (SCRIPTS / "install.ps1").read_text(encoding="ascii")
        quits, moves, starts = ps.index("Stop-Process"), ps.index("Move-Item"), ps.index("Start-Process")
        self.assertTrue(ps.index(".DownloadFile(") < quits < moves < starts)  # once the download is whole, and before the file moves
        self.assertIn("-notmatch '\\smcp(\\s|$)'", ps)

    def test_the_linux_installer_installs_the_app_for_this_user(self):
        """The latest release (no version written in), its one-file app as ~/.local/bin/offerowl, which runs, and nothing
        in the data folder."""
        home, tools = self.tmp / "home", self.tmp / "tools"
        tools.mkdir()
        (tools / "curl").write_text(FAKE_CURL, encoding="utf-8")
        (tools / "curl").chmod(0o755)
        app = b"#!/bin/sh\necho offerowl 9.9.9\n"  # the one-file app, made up
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            info = tarfile.TarInfo("offerowl")
            info.size, info.mode = len(app), 0o755
            tar.addfile(info, io.BytesIO(app))
        (self.tmp / "app.tar.gz").write_bytes(buf.getvalue())
        env = {"PATH": f"{tools}:/usr/bin:/bin", "HOME": str(home), "OFFEROWL_INSTALL_ONLY": "1",
               "ARCHIVE": str(self.tmp / "app.tar.gz"), "CALLS": str(self.tmp / "calls.txt")}
        if os.uname().sysname != "Linux" or os.uname().machine not in ("x86_64", "amd64"):
            self.skipTest("the Linux x86-64 path")
        r = subprocess.run(["sh", str(SCRIPTS / "install.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        app_file = home / ".local" / "bin" / "offerowl"
        self.assertTrue(app_file.is_file() and os.access(app_file, os.X_OK))
        self.assertFalse((home / ".local" / "share" / "offerowl").exists())  # the data folder is the person's files alone
        self.assertEqual("offerowl 9.9.9", subprocess.run([str(app_file)], capture_output=True, text=True).stdout.strip())
        calls = (self.tmp / "calls.txt").read_text(encoding="utf-8").split()
        self.assertEqual(["https://github.com/kanggu12/offerowl/releases/latest",
                          "https://github.com/kanggu12/offerowl/releases/download/v9.9.9/offerowl-9.9.9-linux-x64.tar.gz"], calls)
        self.assertIn("add", r.stdout)  # ~/.local/bin is not on this PATH: it says so

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() in ("x86_64", "amd64"), "the Linux x86-64 path")
    def test_the_linux_installer_quits_the_running_app_before_it_replaces_it_and_leaves_nothing_behind(self):
        """The new file's --stop runs while the old one is still in its place; then the new one opens, and the download's
        folder is gone although the app takes the script's place."""
        home, tools, log = self.tmp / "home", self.tmp / "tools", self.tmp / "log.txt"
        (home / ".local" / "bin").mkdir(parents=True)
        (home / ".local" / "bin" / "offerowl").write_text("old", encoding="utf-8")
        tools.mkdir()
        (tools / "curl").write_text(FAKE_CURL, encoding="utf-8")
        (tools / "curl").chmod(0o755)
        (self.tmp / "t").mkdir()  # where mktemp makes its folders
        app = b'#!/bin/sh\necho "new ${1:-opened}, in place: $(head -c 3 "$HOME/.local/bin/offerowl")" >> "$LOG"\n[ "$1" != --stop ] || exit "${STOP:-0}"\n'
        with tarfile.open(self.tmp / "app.tar.gz", "w:gz") as tar:
            info = tarfile.TarInfo("offerowl")
            info.size, info.mode = len(app), 0o755
            tar.addfile(info, io.BytesIO(app))
        env = {"PATH": f"{tools}:/usr/bin:/bin", "HOME": str(home), "ARCHIVE": str(self.tmp / "app.tar.gz"), "LOG": str(log),
               "CALLS": str(self.tmp / "calls.txt"), "TMPDIR": str(self.tmp / "t")}
        r = subprocess.run(["sh", str(SCRIPTS / "install.sh")], env={**env, "STOP": "1"}, capture_output=True, text=True)
        self.assertNotEqual(0, r.returncode)  # the running one could not be stopped
        self.assertEqual("old", (home / ".local" / "bin" / "offerowl").read_text(encoding="utf-8"))  # so it stays
        log.unlink()
        r = subprocess.run(["sh", str(SCRIPTS / "install.sh")], env=env, capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual(["new --stop, in place: old", "new opened, in place: #!/"], log.read_text(encoding="utf-8").splitlines())
        self.assertEqual([], list((self.tmp / "t").iterdir()))  # the download went, 200 MB of it
        self.assertEqual(["offerowl"], [p.name for p in (home / ".local" / "bin").iterdir()])


# What only a Mac has. ditto unpacks the made-up release (a tar here), open says what it was asked, and mv fails when the
# test asks for it, as a disk that filled up would make it.
MAC_TOOLS = {
    "uname": 'if [ "$1" = -s ]; then echo Darwin; else echo "${MACHINE:-arm64}"; fi',
    "sysctl": 'if [ -n "$TRANSLATED" ]; then echo "$TRANSLATED"; else echo "unknown oid" >&2; exit 1; fi',
    "ditto": '[ -z "$BAD_ZIP" ] || { mkdir -p "$4/Offerowl.app"; echo "ditto: cannot write" >&2; exit 1; }\ntar -xf "$3" -C "$4"',
    "open": 'echo "open $*" >> "$LOG"',
    "mv": 'case "$MV:$1" in fail:*new*) echo "mv: no space" >&2; exit 1 ;; term:*new*) kill -TERM "$PPID"; sleep 1; exit 1 ;; esac\nexec /bin/mv "$@"',
}


@unittest.skipUnless(os.name == "posix" and shutil.which("sh") and shutil.which("tar"), "a POSIX shell and tar")
class MacInstallerTest(unittest.TestCase):
    """The macOS part, from a curl line to the app in its place."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="offerowl-mac-install-"))  # never a real /Applications
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home, self.apps, self.log = self.tmp / "home", self.tmp / "Applications", self.tmp / "log.txt"
        for d in (self.home, self.apps, self.tmp / "tools", self.tmp / "t"):
            d.mkdir()
        for name, body in {"curl": FAKE_CURL, **{k: "#!/bin/sh\n" + v + "\n" for k, v in MAC_TOOLS.items()}}.items():
            (self.tmp / "tools" / name).write_text(body, encoding="utf-8")
            (self.tmp / "tools" / name).chmod(0o755)
        self.bundle(self.tmp / "made" / "Offerowl.app", "new")
        with tarfile.open(self.tmp / "app.zip", "w") as tar:  # the release's archive
            tar.add(self.tmp / "made" / "Offerowl.app", "Offerowl.app")
        text = (SCRIPTS / "install.sh").read_text(encoding="utf-8")
        self.assertEqual(1, text.count("apps=/Applications"))  # the one place that names the Mac's own folder
        self.script = self.tmp / "install.sh"
        self.script.write_text(text.replace("apps=/Applications", f"apps='{self.apps}'"), encoding="utf-8")

    def bundle(self, where: pathlib.Path, words: str, ident: str = "io.github.kanggu12.offerowl"):
        """An Offerowl.app whose program writes down what it was asked, and which app was in place then."""
        (where / "Contents" / "MacOS").mkdir(parents=True)
        (where / "Contents" / "Info.plist").write_text(f"<string>{ident}</string>", encoding="utf-8")
        program = where / "Contents" / "MacOS" / "Offerowl"
        program.write_text(f'#!/bin/sh\n# {words}\necho "{words} $*, in place: $(sed -n 2p "{self.apps}/Offerowl.app/Contents/MacOS/Offerowl" 2>/dev/null)" >> "$LOG"\nexit "${{STOP:-0}}"\n', encoding="utf-8")
        program.chmod(0o755)

    def install(self, **env) -> subprocess.CompletedProcess:
        base = {"PATH": f"{self.tmp / 'tools'}:/usr/bin:/bin", "HOME": str(self.home), "ARCHIVE": str(self.tmp / "app.zip"),
                "CALLS": str(self.tmp / "calls.txt"), "LOG": str(self.log), "TMPDIR": str(self.tmp / "t")}
        return subprocess.run(["sh", str(self.script)], env={**base, **env}, capture_output=True, text=True, timeout=60)

    def in_place(self, folder: pathlib.Path) -> str:
        """Which app stands in a folder: the words its program was made with."""
        f = folder / "Offerowl.app" / "Contents" / "MacOS" / "Offerowl"
        return f.read_text(encoding="utf-8").splitlines()[1][2:] if f.is_file() else ""

    def left(self) -> list:
        """What an install left on the way: anything but the app in its folder, and the downloads."""
        return [p.name for p in self.apps.iterdir() if p.name != "Offerowl.app"] + [p.name for p in (self.tmp / "t").iterdir()]

    def asked(self) -> list:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.is_file() else []

    def test_an_update_quits_the_running_app_first_and_opens_the_new_one(self):
        """`open` shows the process that runs, so the old one is ended, by the new program, before its files are replaced."""
        self.bundle(self.apps / "Offerowl.app", "old")
        r = self.install()
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual("new", self.in_place(self.apps))
        self.assertEqual(["new --stop, in place: # old", f"open -n {self.apps}/Offerowl.app"], self.asked())
        self.assertEqual([], self.left())

    def test_a_failure_on_the_way_leaves_the_app_that_was_there(self):
        for what, env in {"a damaged download or a full disk": {"BAD_ZIP": "1"}, "the app that runs cannot be stopped": {"STOP": "1"},
                          "the move into place fails": {"MV": "fail"}, "stopped between the two moves": {"MV": "term"}}.items():
            with self.subTest(what):
                shutil.rmtree(self.apps / "Offerowl.app", ignore_errors=True)
                self.bundle(self.apps / "Offerowl.app", "old")
                r = self.install(**env)
                self.assertNotEqual(0, r.returncode)
                self.assertEqual("old", self.in_place(self.apps))  # as it was
                self.assertEqual([], self.left())
                self.assertFalse([x for x in self.asked() if x.startswith("open")])

    def test_a_terminal_under_rosetta_gets_the_apple_silicon_app(self):
        for machine, translated, want in (("x86_64", "1", "arm64"), ("arm64", "0", "arm64"), ("x86_64", "", "x64")):  # an Intel Mac does not know the question
            with self.subTest(machine=machine, translated=translated):
                r = self.install(MACHINE=machine, TRANSLATED=translated)
                self.assertEqual(0, r.returncode, r.stderr)
                self.assertTrue((self.tmp / "calls.txt").read_text(encoding="utf-8").split()[-1].endswith(f"/offerowl-9.9.9-macos-{want}.zip"))

    def test_without_the_right_to_applications_it_goes_to_the_persons_own(self):
        shutil.rmtree(self.apps)  # nothing there this user may write to
        self.assertEqual(0, self.install().returncode)
        self.assertEqual("new", self.in_place(self.home / "Applications"))

    def test_one_offerowl_stays_on_the_mac(self):
        """An older copy in ~/Applications goes once the new one is in /Applications; another program of that name does not."""
        mine = self.home / "Applications"
        self.bundle(mine / "Offerowl.app", "older")
        self.assertEqual(0, self.install().returncode)
        self.assertEqual(("new", ""), (self.in_place(self.apps), self.in_place(mine)))
        self.bundle(mine / "Offerowl.app", "someone else's", ident="com.example.owl")
        self.assertEqual(0, self.install().returncode)
        self.assertEqual("someone else's", self.in_place(mine))
        shutil.rmtree(mine)
        mine.symlink_to(self.apps)  # both names lead to one folder: the app just installed is not the other copy
        self.assertEqual(0, self.install().returncode)
        self.assertEqual("new", self.in_place(self.apps))


if __name__ == "__main__":
    unittest.main()
