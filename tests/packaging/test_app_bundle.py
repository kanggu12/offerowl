"""The macOS bundle of the desktop app (apps/desktop/build.py): Offerowl.app in a zip that keeps the program's execute bit, with
the description Finder reads. It is written with the standard library, so it is checked here on any system; the program in it is
the file the build has already started with --check."""
import importlib.util  # the build script, by its file
import pathlib  # paths
import plistlib  # the bundle's description
import stat  # the modes in the zip
import tempfile  # a place for the bundle
import unittest  # the runner
import zipfile  # the bundle's zip

ROOT = pathlib.Path(__file__).resolve().parents[2]  # the repository
SPEC = importlib.util.spec_from_file_location("offerowl_app_build", ROOT / "apps" / "desktop" / "build.py")  # not on the import path
BUILD = importlib.util.module_from_spec(SPEC)  # the module
SPEC.loader.exec_module(BUILD)  # read once


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()  # removed after the test
        self.addCleanup(self.tmp.cleanup)  # even after a failure
        self.dir = pathlib.Path(self.tmp.name)  # the folder
        exe = self.dir / "Offerowl"  # a stand-in for the built program
        exe.write_bytes(b"#!/bin/sh\n")  # its content does not matter here
        exe.chmod(0o755)  # as PyInstaller leaves it
        self.named = BUILD.mac_bundle(exe, "arm64", "1.2.3", self.dir, self.dir)  # the zip
        self.zip = zipfile.ZipFile(self.named)  # read back
        self.addCleanup(self.zip.close)  # closed before the folder goes

    def test_the_build_reads_the_version_from_the_one_place_it_is_written(self):
        from pkg_support import package_version  # the version as the package has it
        self.assertEqual(BUILD.package_version(), package_version())  # pyproject.toml has no version line of its own: it is dynamic

    def test_the_name_is_the_one_the_release_collects(self):
        self.assertEqual(self.named.name, "Offerowl-macos-arm64.zip")  # release.yml takes Offerowl-*

    def test_the_program_keeps_its_execute_bit(self):
        info = self.zip.getinfo("Offerowl.app/Contents/MacOS/Offerowl")  # the program's entry
        self.assertEqual(info.create_system, 3)  # Unix modes count
        self.assertTrue(stat.S_IMODE(info.external_attr >> 16) & stat.S_IXUSR)  # a person can start it with a double-click

    def test_finder_is_told_what_to_start(self):
        plist = plistlib.loads(self.zip.read("Offerowl.app/Contents/Info.plist"))  # the description
        self.assertEqual(plist["CFBundleExecutable"], "Offerowl")  # the file in Contents/MacOS
        self.assertEqual(plist["CFBundlePackageType"], "APPL")  # an application
        self.assertEqual(plist["CFBundleShortVersionString"], "1.2.3")  # the version it was given
        self.assertTrue(plist["LSUIElement"])  # it lives by the clock, as on the other systems

    def test_the_icon_is_in_the_bundle(self):
        self.assertIn("Offerowl.app/Contents/Resources/offerowl.icns", self.zip.namelist())  # the file CFBundleIconFile names


if __name__ == "__main__":  # also runs alone
    unittest.main()
