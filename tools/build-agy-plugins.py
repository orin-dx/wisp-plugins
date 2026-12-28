#!/usr/bin/env python3
"""Build or check the generated Antigravity (AGY) plugin bundle from plugins/."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PLUGINS_ROOT = REPOSITORY_ROOT / "plugins"
LOGO_SOURCE = REPOSITORY_ROOT / "assets/logo.svg"
DEFAULT_OUTPUT = REPOSITORY_ROOT / "dist/agy"

MODEL_LANE_MAP = {
    "haiku": "flash_lite",
    "sonnet": "inherit",
    "opus": "pro",
}

SHARED_PATH_RE = re.compile(
    r"shared/(?:(?:schemas|references)/[A-Za-z0-9@._/-]+\.(?:json|md)|(?:constitution|harness-authoring|agent-best-practices)\.md)"
)
SHARED_DIR_RE = re.compile(r"shared/references/([a-z0-9_-]+)/")
MODEL_LINE_RE = re.compile(r"^(model:\s*)(\S+)(\s*)$", re.MULTILINE)
CLAUDE_ROOT_PREFIX = "${CLAUDE_PLUGIN_ROOT}/"

AGY_HOOKS_BY_PLUGIN: dict[str, tuple[dict[str, object], list[str]]] = {
    "wisp": (
        {
            "wisp-stop-check": {
                "Stop": [
                    {
                        "type": "command",
                        "command": "python3 ./shared/hooks/stop-check.py --harness agy",
                        "timeout": 10,
                    }
                ]
            }
        },
        ["shared/hooks/stop-check.py"],
    ),
    "wisp-packs": (
        {
            "wisp-pack-inject": {
                "SessionStart": [
                    {
                        "type": "command",
                        "command": "python3 ./shared/hooks/pack-inject.py --harness agy ./packs",
                        "timeout": 10,
                    }
                ]
            }
        },
        ["shared/hooks/pack-inject.py"],
    ),
}


def read_json(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def rewrite_plugin_root(text: str) -> str:
    return text.replace(CLAUDE_ROOT_PREFIX, "")


def map_agent_for_agy(contents: str, source_label: str) -> str:
    if not contents.startswith("---\n"):
        raise ValueError(f"{source_label}: missing YAML frontmatter")
    frontmatter, sep, body = contents[4:].partition("\n---\n")
    if not sep:
        raise ValueError(f"{source_label}: unterminated YAML frontmatter")

    def replace_model(match: re.Match[str]) -> str:
        raw_model = match.group(2)
        mapped = MODEL_LANE_MAP.get(raw_model)
        if mapped is None:
            raise ValueError(f"{source_label}: unsupported model tier {raw_model!r}")
        return f"{match.group(1)}{mapped}{match.group(3)}"

    updated, count = MODEL_LINE_RE.subn(replace_model, frontmatter, count=1)
    if count != 1:
        raise ValueError(f"{source_label}: missing model field in frontmatter")
    return f"---\n{rewrite_plugin_root(updated)}\n---\n{rewrite_plugin_root(body)}"


def collect_runtime_paths(plugin_dir: Path, manifest: dict[str, object]) -> set[str]:
    paths: set[str] = set()
    plugin_id = str(manifest["id"])

    for field in ("consumes", "produces"):
        values = manifest.get(field, [])
        if isinstance(values, list):
            for schema_id in values:
                if isinstance(schema_id, str):
                    candidate = f"shared/schemas/{schema_id}.json"
                    if (REPOSITORY_ROOT / candidate).is_file():
                        paths.add(candidate)

    scan_files = [
        *sorted((plugin_dir / "skills").glob("*/SKILL.md")),
        *sorted((plugin_dir / "agents").glob("*.md")),
    ]
    for path in scan_files:
        text = path.read_text(encoding="utf-8")
        for match in SHARED_PATH_RE.findall(text):
            if (REPOSITORY_ROOT / match).is_file():
                paths.add(match)
        for directory in SHARED_DIR_RE.findall(text):
            ref_dir = REPOSITORY_ROOT / "shared/references" / directory
            if ref_dir.is_dir() and f"shared/references/{directory}/" in text:
                # Only materialize the whole directory when cited as a directory path (not just a single file).
                if re.search(rf"shared/references/{re.escape(directory)}/(?![A-Za-z0-9@._-]+\.md)", text):
                    for file in sorted(ref_dir.glob("*.md")):
                        paths.add(file.relative_to(REPOSITORY_ROOT).as_posix())

    pending = list(paths)
    while pending:
        rel = pending.pop()
        source = REPOSITORY_ROOT / rel
        if not source.is_file() or not rel.endswith(".md"):
            continue
        for nested in SHARED_PATH_RE.findall(source.read_text(encoding="utf-8")):
            if nested not in paths and (REPOSITORY_ROOT / nested).is_file():
                paths.add(nested)
                pending.append(nested)

    if plugin_id == "mason":
        for schema_file in sorted((REPOSITORY_ROOT / "shared/schemas").glob("*.json")):
            paths.add(schema_file.relative_to(REPOSITORY_ROOT).as_posix())
        for authoring_doc in ("shared/constitution.md", "shared/harness-authoring.md"):
            if (REPOSITORY_ROOT / authoring_doc).is_file():
                paths.add(authoring_doc)

    if plugin_id in AGY_HOOKS_BY_PLUGIN:
        for hook_script in AGY_HOOKS_BY_PLUGIN[plugin_id][1]:
            paths.add(hook_script)

    return paths


def build_into(target_root: Path) -> None:
    plugins_out = target_root / "plugins"
    plugins_out.mkdir(parents=True, exist_ok=True)
    logo_bytes = LOGO_SOURCE.read_bytes()

    for plugin_dir in sorted(p for p in PLUGINS_ROOT.iterdir() if p.is_dir()):
        manifest = read_json(plugin_dir / "plugin.json")
        plugin_id = str(manifest["id"])
        dest = plugins_out / plugin_id
        dest.mkdir(parents=True, exist_ok=True)

        author = manifest.get("author", {"name": "Gabriel Castro"})
        agy_manifest: dict[str, object] = {
            "name": plugin_id,
            "version": manifest["version"],
            "description": manifest["description"],
            "author": author,
            "homepage": "https://github.com/orin-dx/wisp-plugins",
            "repository": "https://github.com/orin-dx/wisp-plugins",
            "license": "MIT",
            "logo": "assets/logo.svg",
            "skills": "./skills/",
        }
        (dest / "plugin.json").write_text(json.dumps(agy_manifest, indent=2) + "\n", encoding="utf-8")

        assets_dir = dest / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        (assets_dir / "logo.svg").write_bytes(logo_bytes)

        for skill_file in sorted((plugin_dir / "skills").glob("*/SKILL.md")):
            rel = skill_file.relative_to(plugin_dir)
            out_file = dest / rel
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(rewrite_plugin_root(skill_file.read_text(encoding="utf-8")), encoding="utf-8")

        agent_files = sorted((plugin_dir / "agents").glob("*.md"))
        if agent_files:
            (dest / "agents").mkdir(parents=True, exist_ok=True)
            for agent_file in agent_files:
                mapped = map_agent_for_agy(
                    agent_file.read_text(encoding="utf-8"),
                    agent_file.relative_to(REPOSITORY_ROOT).as_posix(),
                )
                (dest / "agents" / agent_file.name).write_text(mapped, encoding="utf-8")

        packs_dir = plugin_dir / "packs"
        if packs_dir.is_dir():
            out_packs = dest / "packs"
            out_packs.mkdir(parents=True, exist_ok=True)
            for pack_file in sorted(packs_dir.glob("*.md")):
                (out_packs / pack_file.name).write_bytes(pack_file.read_bytes())

        if plugin_id in AGY_HOOKS_BY_PLUGIN:
            hooks_config = AGY_HOOKS_BY_PLUGIN[plugin_id][0]
            (dest / "hooks.json").write_text(json.dumps(hooks_config, indent=2) + "\n", encoding="utf-8")

        for rel in sorted(collect_runtime_paths(plugin_dir, manifest)):
            source = REPOSITORY_ROOT / rel
            out_file = dest / rel
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_bytes(source.read_bytes())


def tree_snapshot(root: Path) -> dict[str, bytes]:
    if not root.exists():
        return {}
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlink found in generated AGY bundle: {path}")
        if path.is_file():
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def check_bundle(output_root: Path) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        expected_root = Path(tmp) / "agy"
        build_into(expected_root)
        expected = tree_snapshot(expected_root)
        actual = tree_snapshot(output_root)
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    changed = sorted(k for k in (set(expected) & set(actual)) if expected[k] != actual[k])
    if missing or extra or changed:
        if missing:
            print(f"Missing files in {output_root}: {missing[:10]}", file=sys.stderr)
        if extra:
            print(f"Stale files in {output_root}: {extra[:10]}", file=sys.stderr)
        if changed:
            print(f"Out-of-date files in {output_root}: {changed[:10]}", file=sys.stderr)
        return 1
    return 0


def publish_bundle(output_root: Path) -> None:
    output_root.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix=".agy-build-", dir=output_root.parent))
    backup_dir: Path | None = None
    try:
        build_into(tmp_dir)
        if output_root.exists():
            backup_dir = output_root.parent / f".agy-backup-{tmp_dir.name}"
            output_root.rename(backup_dir)
        tmp_dir.rename(output_root)
        if backup_dir and backup_dir.exists():
            shutil.rmtree(backup_dir)
    except Exception:
        if backup_dir and backup_dir.exists() and not output_root.exists():
            backup_dir.rename(output_root)
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify dist/agy matches source inputs.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output directory (default: dist/agy).")
    args = parser.parse_args()
    if args.check:
        return check_bundle(args.output)
    publish_bundle(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
