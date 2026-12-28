"""Verify the generated Antigravity (AGY) plugin bundle and native AGY hooks."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPOSITORY_ROOT / "plugins"
AGY_PLUGINS_ROOT = REPOSITORY_ROOT / "dist/agy/plugins"
AGY_ALLOWED_MODELS = {"inherit", "flash_lite", "flash", "pro"}
FORBIDDEN_AGY_MANIFEST_FIELDS = {"id", "agents", "consumes", "produces"}


class AgyPluginBundleTests(unittest.TestCase):
    def test_plugin_and_skill_parity_with_zero_symlinks_and_no_claude_root_vars(self) -> None:
        source_ids = sorted(p.name for p in SOURCE_ROOT.iterdir() if p.is_dir())
        agy_ids = sorted(p.name for p in AGY_PLUGINS_ROOT.iterdir() if p.is_dir())
        self.assertEqual(agy_ids, source_ids)

        for plugin_id in source_ids:
            agy_dir = AGY_PLUGINS_ROOT / plugin_id
            for path in agy_dir.rglob("*"):
                self.assertFalse(path.is_symlink(), f"Symlink in AGY bundle: {path}")

            source_skills = sorted(p.name for p in (SOURCE_ROOT / plugin_id / "skills").iterdir() if (p / "SKILL.md").is_file())
            agy_skills = sorted(p.name for p in (agy_dir / "skills").iterdir() if (p / "SKILL.md").is_file())
            self.assertEqual(agy_skills, source_skills, plugin_id)

            manifest = json.loads((agy_dir / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest.get("name"), plugin_id)
            self.assertEqual(manifest.get("logo"), "assets/logo.svg")
            self.assertTrue((agy_dir / "assets/logo.svg").is_file(), plugin_id)
            self.assertEqual(set(manifest) & FORBIDDEN_AGY_MANIFEST_FIELDS, set(), plugin_id)

            for md_file in [*(agy_dir / "skills").glob("*/SKILL.md"), *(agy_dir / "agents").glob("*.md")]:
                self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", md_file.read_text(encoding="utf-8"), md_file.as_posix())

    def test_v5_runtime_directories_and_plugin_root_hooks_are_packaged(self) -> None:
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp/hooks.json").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp/shared/hooks/stop-check.py").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp/shared/references/hazards/rust.md").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp-packs/hooks.json").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp-packs/shared/hooks/pack-inject.py").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "wisp-packs/packs/rust-house.md").is_file())
        self.assertTrue((AGY_PLUGINS_ROOT / "mason/shared/constitution.md").is_file())

    def test_all_agy_agents_use_valid_agy_model_tiers(self) -> None:
        source_agents = sorted(SOURCE_ROOT.glob("*/agents/*.md"))
        agy_agents = sorted(AGY_PLUGINS_ROOT.glob("*/agents/*.md"))
        self.assertEqual(
            [(p.parent.parent.name, p.name) for p in agy_agents],
            [(p.parent.parent.name, p.name) for p in source_agents],
        )
        for agent in agy_agents:
            contents = agent.read_text(encoding="utf-8")
            match = re.search(r"(?m)^model:\s*(\S+)\s*$", contents)
            self.assertIsNotNone(match, f"{agent}: missing model field")
            assert match is not None
            self.assertIn(match.group(1), AGY_ALLOWED_MODELS, f"{agent}: invalid AGY model {match.group(1)!r}")

    def test_agy_pack_inject_hook_emits_strict_session_start_protojson(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "AGENTS.md").write_text("Packs: rust-house\n", encoding="utf-8")
            payload = {"conversationId": "conv-1", "workspacePaths": [str(repo)], "cwd": str(repo), "hookEventName": "SessionStart"}
            proc = subprocess.run(
                [sys.executable, "./shared/hooks/pack-inject.py", "--harness", "agy", "./packs"],
                cwd=AGY_PLUGINS_ROOT / "wisp-packs",
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertEqual(list(out.keys()), ["injectSteps"])
            msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn('<pack name="rust-house">', msg)

    def test_agy_stop_check_hook_emits_continue_once_then_honors_continuation_active(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / "edit.txt").write_text("dirty\n", encoding="utf-8")
            state = Path(tmp) / "state"
            env = {k: v for k, v in os.environ.items() if k != "WISP_STOP_CHECK"}
            env["WISP_STOP_CHECK_STATE_DIR"] = str(state)

            first = {"conversationId": "conv-2", "workspacePaths": [str(repo)], "cwd": str(repo), "continuationActive": False, "hookEventName": "Stop"}
            proc1 = subprocess.run(
                [sys.executable, "./shared/hooks/stop-check.py", "--harness", "agy"],
                cwd=AGY_PLUGINS_ROOT / "wisp",
                input=json.dumps(first),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc1.returncode, 0, proc1.stderr)
            decision = json.loads(proc1.stdout)
            self.assertEqual(decision["decision"], "continue")
            self.assertIn("Not verified:", decision["reason"])

            second = {**first, "continuationActive": True}
            proc2 = subprocess.run(
                [sys.executable, "./shared/hooks/stop-check.py", "--harness", "agy"],
                cwd=AGY_PLUGINS_ROOT / "wisp",
                input=json.dumps(second),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            self.assertEqual(proc2.stdout, "")

    def test_agy_cli_strict_validation_when_installed(self) -> None:
        agy_bin = shutil.which("agy")
        if not agy_bin:
            self.skipTest("agy CLI not installed on PATH")
        for plugin_dir in sorted(p for p in AGY_PLUGINS_ROOT.iterdir() if p.is_dir()):
            proc = subprocess.run(
                [agy_bin, "plugin", "validate", str(plugin_dir), "--strict"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"agy plugin validate --strict failed for {plugin_dir.name}:\n{proc.stdout}\n{proc.stderr}",
            )

    def test_package_release_emits_deterministic_zips_and_agy_marketplace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rel1 = Path(tmp) / "rel1"
            rel2 = Path(tmp) / "rel2"
            for rel_dir in (rel1, rel2):
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(REPOSITORY_ROOT / "tools/build-agy-plugins.py"),
                        "--package-release",
                        "v5.0.0",
                        "--release-dir",
                        str(rel_dir),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)

            m1 = json.loads((rel1 / "agy-marketplace.json").read_text(encoding="utf-8"))
            m2 = json.loads((rel2 / "agy-marketplace.json").read_text(encoding="utf-8"))
            self.assertEqual(m1, m2)
            self.assertEqual(m1["name"], "wisp-plugins")

            source_ids = sorted(p.name for p in SOURCE_ROOT.iterdir() if p.is_dir())
            self.assertEqual([entry["name"] for entry in m1["plugins"]], source_ids)

            agy_bin = shutil.which("agy")
            for entry in m1["plugins"]:
                name = entry["name"]
                zip_name = f"agy-{name}-v5.0.0.zip"
                z1 = rel1 / zip_name
                z2 = rel2 / zip_name
                self.assertTrue(z1.is_file(), zip_name)
                self.assertEqual(z1.read_bytes(), z2.read_bytes(), f"Non-deterministic zip: {zip_name}")
                self.assertEqual(
                    entry["source"]["url"],
                    f"https://github.com/orin-dx/wisp-plugins/releases/download/v5.0.0/{zip_name}",
                )
                self.assertEqual(
                    entry["source"]["sha256"],
                    hashlib.sha256(z1.read_bytes()).hexdigest(),
                )
                with zipfile.ZipFile(z1) as archive:
                    names = set(archive.namelist())
                    self.assertIn("plugin.json", names)
                    if agy_bin:
                        unpacked = Path(tmp) / f"unpacked-{name}"
                        archive.extractall(unpacked)
                        val = subprocess.run(
                            [agy_bin, "plugin", "validate", str(unpacked), "--strict"],
                            capture_output=True,
                            text=True,
                        )
                        self.assertEqual(val.returncode, 0, f"{zip_name}:\n{val.stdout}\n{val.stderr}")


if __name__ == "__main__":
    unittest.main()
