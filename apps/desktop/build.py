"""Builds Offerowl as one file with its own Python, for people who do not install Python: Offerowl.exe on Windows
(Offerowl on macOS and Linux), with the panel and the engine inside. It follows Sidenote's desktop/build.py. Run it on
the system it is for, from the repository's root:

    python -m pip install -r apps/desktop/requirements-build.txt
    python apps/desktop/build.py

It writes dist/Offerowl(.exe), then runs it with --check, which starts its server with a stand-in agent and reads one
file through the engine, and fails the build when something it needs was left out. In CI,
.github/workflows/desktop.yml does this on each system.

What is inside: apps/panel (the server and its page), src/ (the engine: ingest, review, drafts, the typesetting
scripts and their themes), examples/, fonts/ and docs/assets (the icon and the wordmark). Typesetting itself still
runs in the render container (docs/DESIGN.md, "Desktop app", open question), so Docker is not part of the file.
"""
from __future__ import annotations  # hints stay strings, so new hint syntax runs on older Pythons

import ast  # the imports of the bundled sources
import os  # the separator of --add-data
import platform  # the machine name
import shutil  # clean build folders
import subprocess  # PyInstaller and the check
import sys  # the running Python
from pathlib import Path  # paths

ROOT = Path(__file__).resolve().parents[2]  # the repository
DIST = ROOT / "dist"  # where the app goes
WORK = ROOT / "build"  # PyInstaller's scratch
WINDOWS = sys.platform == "win32"  # several choices below differ on Windows
SEP = os.pathsep  # --add-data takes "source<sep>destination"

# Files the app reads at run time, beside its code: (source, folder inside the app).
DATA = [
    ("apps/panel", "apps/panel"),  # the panel's server modules and its page (imported from here at run time)
    ("apps/api", "apps/api"),  # the API the panel is built on
    ("core", "core"),  # the data model: the JSON schemas the API validates with are read from files at run time
    ("src", "src"),  # the engine's modules and scripts
    ("examples", "examples"),  # the example profile
    ("fonts", "fonts"),  # Pretendard for the page and the documents
    ("docs/assets", "docs/assets"),  # the icon and the wordmark
]
# Optional packages the app uses when they are there: the tray icon.
HIDDEN = ["pystray", "PIL.Image", "PIL.ImageDraw"]
# pystray picks its backend at run time, out of PyInstaller's sight
HIDDEN += ["pystray._win32"] if WINDOWS else (["pystray._darwin"] if sys.platform == "darwin" else
                                              ["pystray._xorg", "pystray._appindicator", "pystray._gtk"])


def stdlib_imports(folders: list[Path]) -> list[str]:  # the panel's modules ship as data, so nothing traces them
    """Every standard-library module the bundled sources import. They are loaded from files at run time, so
    PyInstaller cannot see their imports, and a module only they use would be missing from the app."""
    names = set()  # top-level module names
    for folder in folders:  # apps/panel and src/, as main() passes them
        for f in folder.rglob("*.py"):  # every source file
            try:  # one bad file must not stop the build
                tree = ast.parse(f.read_text(encoding="utf-8"))  # parsed, never run
            except (SyntaxError, UnicodeDecodeError):  # not Python 3 syntax, or not UTF-8
                continue  # skipped, and the build goes on without its imports
            for node in ast.walk(tree):  # import x.y / from x.y import z
                if isinstance(node, ast.Import):  # plain imports: import a, b.c
                    names.update(a.name for a in node.names)  # full dotted names, so submodules are bundled too
                elif isinstance(node, ast.ImportFrom) and node.module and not node.level:  # relative imports point at bundled code, so skipped
                    names.add(node.module)  # the module the names come from
    std = set(sys.stdlib_module_names)  # Python 3.10+
    return sorted(n for n in names if n.split(".")[0] in std)  # local modules ship as data; sorted for a stable command


def icon(path: Path) -> Path:  # Windows wants an .ico for the exe
    """The app's icon at the sizes Windows asks an .ico for (the tray icon's drawing, large)."""
    sys.path.insert(0, str(ROOT / "apps"))  # makes desktop.app importable from the checkout
    from desktop.app import tray_image  # the same drawing
    from PIL import Image  # Pillow writes the .ico
    img = tray_image().resize((256, 256), Image.LANCZOS)  # upscaled to the largest size an .ico holds
    img.save(path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])  # each size Windows may pick
    return path  # main() passes it to --icon


def main() -> int:  # one command builds the app and checks it
    for d in (DIST / "Offerowl", WORK / "pyinstaller"):  # folders an earlier build left behind
        shutil.rmtree(d, ignore_errors=True)  # a clean build
    WORK.mkdir(exist_ok=True)  # the .ico, the spec and the check's report go here
    # one file, no prompts, no stale cache
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--name", "Offerowl",
            "--distpath", str(DIST), "--workpath", str(WORK / "pyinstaller"), "--specpath", str(WORK),
            "--paths", str(ROOT / "apps")]  # desktop.app is found from here
    for source, dest in DATA:  # each data folder from the list above
        args += ["--add-data", f"{ROOT / source}{SEP}{dest}"]  # copied into the app at the same path
    for name in stdlib_imports([ROOT / "apps" / "panel", ROOT / "apps" / "api", ROOT / "core" / "schema", ROOT / "src"]) + HIDDEN:  # imports PyInstaller cannot trace, plus the tray
        args += ["--hidden-import", name]  # bundled even though no traced code imports it
    if WINDOWS:  # no console window: the icon and the panel are the program's face; problems show in a message box
        args += ["--windowed", "--icon", str(icon(WORK / "offerowl.ico"))]  # a windowed exe needs its own icon
    args.append(str(ROOT / "apps" / "desktop" / "__main__.py"))  # the entry point, last on the command line
    print(" ".join(args))  # the build log shows the exact command
    subprocess.run(args, check=True, cwd=str(ROOT))  # check=True stops the build on a PyInstaller error
    exe = DIST / ("Offerowl.exe" if WINDOWS else "Offerowl")  # PyInstaller adds .exe on Windows only
    print(f"checking {exe}")  # marks where the check's output starts
    log = WORK / "check.log"  # the check's report, since a windowed exe has no console
    log.unlink(missing_ok=True)  # an old report must not pass for a new one
    # a hung check fails the build after five minutes
    done = subprocess.run([str(exe), "--check"], timeout=300, env={**os.environ, "OFFEROWL_CHECK_LOG": str(log)})
    print(log.read_text(encoding="utf-8") if log.is_file() else "(the check wrote no report)")  # a crash before the report shows as missing
    if done.returncode:  # any non-zero exit is a failed check
        raise SystemExit(f"{exe} --check failed with exit {done.returncode}")  # a broken app is never handed out
    system = {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")  # system names people know, for the file name
    # one name per architecture, whatever the OS calls it
    machine = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(platform.machine().lower(), platform.machine().lower())
    named = DIST / f"Offerowl-{system}-{machine}{'.exe' if WINDOWS else ''}"  # the file to hand out
    shutil.copyfile(exe, named)  # the checked file itself, under its release name
    print(f"wrote {named}")  # CI and the log show what was made
    return 0  # exit 0 tells CI the build passed


if __name__ == "__main__":  # runs only when started as a script
    raise SystemExit(main())  # the return value becomes the exit code
