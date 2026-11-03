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

RUN_SH = ROOT / "run.sh"
COMPOSE = ROOT / "compose.yaml"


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
        tag = hashlib.md5((ROOT / "Dockerfile").read_bytes()).hexdigest()[:12]
        self.assertIn(f"offerowl-render:{tag}", words(r))
        self.assertRegex(tag, r"^[0-9a-f]{12}$")

    def test_the_container_name_starts_with_offerowl(self):
        self.assertRegex(after(words(dry_run()), "--name"), r"^offerowl-render-\d+$")

    def test_no_name_of_the_private_toolchain_is_left(self):
        for path in (RUN_SH, COMPOSE, ROOT / "Dockerfile", ROOT / "package.json"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("resume-kit", text, path.name)
            self.assertNotIn("../resume-assets", text, path.name)  # the sibling-folder mount is gone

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
        self.assertFalse([w for w in words(dry_run()) if "/resume-assets" in w])

    def test_offerowl_assets_is_mounted_read_only(self):
        with tempfile.TemporaryDirectory() as assets:
            cmd = words(dry_run(OFFEROWL_ASSETS=assets))
            self.assertIn(f"{pathlib.Path(assets).resolve()}:/resume-assets:ro", cmd)

    def test_an_assets_path_that_is_not_a_folder_is_an_error(self):
        # Docker would quietly create it as an empty folder; better to stop.
        r = dry_run(OFFEROWL_ASSETS="/nonexistent/offerowl-assets")
        self.assertEqual(r.returncode, 2)
        self.assertIn("OFFEROWL_ASSETS", r.stderr)
        self.assertEqual(r.stdout, "")

    def test_network_setting_under_both_names_and_the_new_one_wins(self):
        self.assertEqual(after(words(dry_run(OFFEROWL_NET="1")), "--network"), "bridge")
        self.assertEqual(after(words(dry_run(RESUME_NET="1")), "--network"), "bridge")  # the old name still works
        self.assertEqual(after(words(dry_run(OFFEROWL_NET="0", RESUME_NET="1")), "--network"), "none")

    def test_caps_under_both_names(self):
        cmd = words(dry_run(RESUME_CPUS="3", RESUME_MEM="1g"))
        self.assertEqual((after(cmd, "--cpus"), after(cmd, "--memory")), ("3", "1g"))
        cmd = words(dry_run(OFFEROWL_CPUS="8", RESUME_CPUS="3", OFFEROWL_MEM="2g"))
        self.assertEqual((after(cmd, "--cpus"), after(cmd, "--memory")), ("8", "2g"))

    def test_scripts_in_the_container_see_a_setting_under_both_names(self):
        cmd = words(dry_run(OFFEROWL_THEME="mono", RESUME_THEME_FILE="/work/themes.json"))
        for pair in ("OFFEROWL_THEME=mono", "RESUME_THEME=mono", "OFFEROWL_THEME_FILE=/work/themes.json", "RESUME_THEME_FILE=/work/themes.json"):
            self.assertIn(pair, cmd)

    def test_the_new_name_wins_inside_the_container_too(self):
        cmd = words(dry_run(OFFEROWL_THEME="mono", RESUME_THEME="navy"))
        self.assertIn("RESUME_THEME=mono", cmd)
        self.assertNotIn("RESUME_THEME=navy", cmd)

    def test_language_reaches_the_container(self):
        self.assertIn("OFFEROWL_LANG=ko", words(dry_run(OFFEROWL_LANG="ko")))

    def test_nothing_is_passed_that_was_not_set(self):
        joined = " ".join(words(dry_run()))
        for name in ("THEME", "FRESH", "NOLOGOS", "PROFILE", "LANG", "DECK_ALLOW_MISSING"):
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

    def test_the_assets_profile_adds_the_mount_read_only(self):
        with tempfile.TemporaryDirectory() as assets:
            cfg = self.config("--profile", "assets", OFFEROWL_ASSETS=assets)
        self.assertEqual(sorted(cfg["services"]), ["ui", "ui-assets"])
        mounts = {v["target"]: v for v in cfg["services"]["ui-assets"]["volumes"]}
        self.assertEqual(sorted(mounts), ["/resume-assets", "/work"])
        self.assertTrue(mounts["/resume-assets"]["read_only"])
        self.assertEqual(mounts["/resume-assets"]["source"], str(pathlib.Path(assets).resolve()))

    def test_user_id_under_both_names(self):
        self.assertEqual(self.config()["services"]["ui"]["user"], "0:0")
        self.assertEqual(self.config(RESUME_UID="1001", RESUME_GID="1002")["services"]["ui"]["user"], "1001:1002")  # the old names
        self.assertEqual(self.config(OFFEROWL_UID="5", RESUME_UID="1001", OFFEROWL_GID="6")["services"]["ui"]["user"], "5:6")

    def test_the_file_names_nothing_of_the_private_toolchain(self):
        text = COMPOSE.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"resume-kit|\.\./resume-assets|8791", text))


if __name__ == "__main__":
    unittest.main()
