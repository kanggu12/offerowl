"""Tests of the container recipe without starting a container: run.sh in dry-run mode prints the docker command it would
run, and compose.yaml is read by `docker compose config`, which starts nothing.

Run: python3 -m unittest discover -s tests/cli -v
"""
import hashlib  # the image tag is the md5 of the Dockerfile
import json  # `docker compose config --format json`
import pathlib  # paths
import re  # tag format
import shutil  # is docker installed
import subprocess  # run run.sh and docker compose
import tempfile  # a throwaway assets folder
import unittest  # the test framework

from support import ROOT, clean_env

RUN_SH = ROOT / "render" / "run.sh"
COMPOSE = ROOT / "render" / "compose.yaml"


def dry_run(*extra_args: str, **env: str) -> subprocess.CompletedProcess:
    """run.sh with OFFEROWL_DRY_RUN=1: prints the docker command, one word per line, and needs no Docker"""
    return subprocess.run(["bash", str(RUN_SH), *(extra_args or ("true",))], capture_output=True, text=True,
                          env=clean_env(OFFEROWL_DRY_RUN="1", **env), timeout=60)


def words(r: subprocess.CompletedProcess) -> list:
    """The printed command as a list of words"""
    return r.stdout.splitlines()


def after(command: list, flag: str) -> str:
    """The word that follows `flag` in the command"""
    return command[command.index(flag) + 1]


class RunShTest(unittest.TestCase):
    def test_the_image_is_named_offerowl_render_with_the_dockerfile_hash(self):
        r = dry_run()
        self.assertEqual(r.returncode, 0, r.stderr)
        tag = hashlib.md5((ROOT / "render" / "Dockerfile").read_bytes()).hexdigest()[:12]
        self.assertIn(f"offerowl-render:{tag}", words(r))
        self.assertRegex(tag, r"^[0-9a-f]{12}$")

    def test_the_container_name_starts_with_offerowl(self):
        self.assertRegex(after(words(dry_run()), "--name"), r"^offerowl-render-\d+$")

    def test_the_command_is_passed_through_after_the_image(self):
        cmd = words(dry_run("node", "--version"))
        self.assertEqual(cmd[-2:], ["node", "--version"])

    def test_defaults_are_closed_network_and_the_resource_caps(self):
        cmd = words(dry_run())
        self.assertEqual(after(cmd, "--network"), "none")
        self.assertEqual(after(cmd, "--cpus"), "6")
        self.assertEqual(after(cmd, "--memory"), "4g")
        self.assertIn(f"{ROOT}:/work", cmd)  # the repository is the working folder

    def test_no_assets_mount_unless_offerowl_assets_is_set(self):
        self.assertFalse([w for w in words(dry_run()) if "/offerowl-assets" in w])

    def test_offerowl_assets_is_mounted_read_only(self):
        with tempfile.TemporaryDirectory() as assets:
            cmd = words(dry_run(OFFEROWL_ASSETS=assets))
            self.assertIn(f"{pathlib.Path(assets).resolve()}:/offerowl-assets:ro", cmd)

    def test_an_assets_path_that_is_not_a_folder_is_an_error(self):
        # Docker would quietly create it as an empty folder; better to stop.
        r = dry_run(OFFEROWL_ASSETS="/nonexistent/offerowl-assets")
        self.assertEqual(r.returncode, 2)
        self.assertIn("OFFEROWL_ASSETS", r.stderr)
        self.assertEqual(r.stdout, "")

    def test_the_network_setting(self):
        self.assertEqual(after(words(dry_run(OFFEROWL_NET="1")), "--network"), "bridge")
        self.assertEqual(after(words(dry_run(OFFEROWL_NET="0")), "--network"), "none")

    def test_the_caps(self):
        cmd = words(dry_run(OFFEROWL_CPUS="8", OFFEROWL_MEM="2g"))
        self.assertEqual((after(cmd, "--cpus"), after(cmd, "--memory")), ("8", "2g"))

    def test_scripts_in_the_container_see_a_setting(self):
        cmd = words(dry_run(OFFEROWL_THEME="mono", OFFEROWL_THEME_FILE="/work/themes.json"))
        for pair in ("OFFEROWL_THEME=mono", "OFFEROWL_THEME_FILE=/work/themes.json"):
            self.assertIn(pair, cmd)

    def test_a_blind_edition_and_the_pdf_reader_reach_the_container(self):
        # the masking runs in the scripts inside the container: a setting left on the host printed every name it should cover
        cmd = words(dry_run(OFFEROWL_BLIND="1", OFFEROWL_BLIND_LANG="en", OFFEROWL_PDF_READER="pdfium"))
        for pair in ("OFFEROWL_BLIND=1", "OFFEROWL_BLIND_LANG=en", "OFFEROWL_PDF_READER=pdfium"):
            self.assertIn(pair, cmd)

    def test_language_reaches_the_container(self):
        self.assertIn("OFFEROWL_LANG=ko", words(dry_run(OFFEROWL_LANG="ko")))

    def test_nothing_is_passed_that_was_not_set(self):
        joined = " ".join(words(dry_run()))
        for name in ("THEME", "FRESH", "NOLOGOS", "PROFILE", "LANG", "BLIND", "PDF_READER"):
            self.assertNotIn(name + "=", joined, name)

    def test_the_script_passes_bash_and_shellcheck(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(RUN_SH)]).returncode, 0)
        if shutil.which("shellcheck"):  # installed on the CI runner; optional on a developer machine
            r = subprocess.run(["shellcheck", str(RUN_SH)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout)


class ComposeTest(unittest.TestCase):
    def config(self, *flags: str, **env: str) -> dict:
        """`docker compose config` as JSON. It reads the file and prints it with the variables filled in; no container starts"""
        r = subprocess.run(["docker", "compose", "-f", str(COMPOSE), *flags, "config", "--format", "json"],
                           capture_output=True, text=True, env=clean_env(**env), timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def setUp(self):
        if not shutil.which("docker") or subprocess.run(["docker", "compose", "version"], capture_output=True).returncode != 0:
            self.skipTest("docker compose is not installed")

    def test_project_image_and_port(self):
        cfg = self.config()
        self.assertEqual(cfg["name"], "offerowl")
        self.assertEqual(list(cfg["services"]), ["ui"])  # the assets variant is behind a profile
        ui = cfg["services"]["ui"]
        self.assertEqual(ui["image"], "offerowl:ui")
        self.assertEqual([(p["host_ip"], p["published"], p["target"]) for p in ui["ports"]], [("127.0.0.1", "8798", 8798)])
        self.assertEqual(ui["environment"]["OFFEROWL_UI_PORT"], "8798")  # the server is told the port it must listen on

    def test_the_port_can_be_changed_and_stays_on_loopback(self):
        ui = self.config(OFFEROWL_UI_PORT="9000")["services"]["ui"]
        self.assertEqual([(p["host_ip"], p["published"], p["target"]) for p in ui["ports"]], [("127.0.0.1", "9000", 9000)])

    def test_no_assets_mount_by_default(self):
        ui = self.config()["services"]["ui"]
        self.assertEqual([v["target"] for v in ui["volumes"]], ["/work"])

    def test_the_repository_is_the_working_folder_and_render_the_build_context(self):
        ui = self.config()["services"]["ui"]  # the file sits in render/: its paths are read from there
        self.assertEqual([v["source"] for v in ui["volumes"]], [str(ROOT.resolve())])  # the folder above, not render/ itself
        self.assertEqual(pathlib.Path(ui["build"]["context"]).resolve(), (ROOT / "render").resolve())  # the recipe copies nothing in

    def test_the_assets_profile_adds_the_mount_read_only(self):
        with tempfile.TemporaryDirectory() as assets:
            cfg = self.config("--profile", "assets", OFFEROWL_ASSETS=assets)
        self.assertEqual(sorted(cfg["services"]), ["ui", "ui-assets"])
        mounts = {v["target"]: v for v in cfg["services"]["ui-assets"]["volumes"]}
        self.assertEqual(sorted(mounts), ["/offerowl-assets", "/work"])
        self.assertTrue(mounts["/offerowl-assets"]["read_only"])
        self.assertEqual(mounts["/offerowl-assets"]["source"], str(pathlib.Path(assets).resolve()))

    def test_the_user_id(self):
        self.assertEqual(self.config()["services"]["ui"]["user"], "0:0")
        self.assertEqual(self.config(OFFEROWL_UID="5", OFFEROWL_GID="6")["services"]["ui"]["user"], "5:6")


if __name__ == "__main__":
    unittest.main()
