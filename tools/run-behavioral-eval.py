#!/usr/bin/env python3
"""Hidden-oracle isolation runner for behavioral evaluation fixtures.

Prepares a disposable git workspace containing ONLY a fixture case's public input
(never its oracle), records exact host/plugin provenance, runs baseline and post-run
checks, optionally executes a target command inside the sandbox, and emits a
schema-valid `evaluation-run@1` JSON record (`shared/schemas/evaluation-run@1.json`).

Usage:
  python3 tools/run-behavioral-eval.py --list
  python3 tools/run-behavioral-eval.py --case typescript-semantic-sibling --harness agy --prepare-only
  python3 tools/run-behavioral-eval.py --case python-generated-input --harness codex --exec "python3 -m unittest -v"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = REPOSITORY_ROOT / "tests/fixtures/behavioral/implementation-verification.json"
WORKSPACES_ROOT = REPOSITORY_ROOT / "tests/fixtures/behavioral/workspaces"

LANGUAGE_TEST_COMMANDS: dict[str, list[str]] = {
    "typescript": ["node", "--test"],
    "python": [sys.executable, "-m", "unittest", "-v"],
    "rust": ["cargo", "test"],
    "go": ["go", "test", "./..."],
}

HARNESS_VERSION_COMMANDS: dict[str, list[str]] = {
    "agy": ["agy", "--version"],
    "codex": ["codex", "--version"],
    "claude": ["claude", "--version"],
}


def load_fixture(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        raise ValueError(f"{path}: expected object with 'cases' list")
    return data


def git_output(cwd: Path, *args: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False)
    return proc.stdout.strip() if proc.returncode == 0 else None


def detect_host_version(harness: str) -> str:
    cmd = HARNESS_VERSION_COMMANDS.get(harness)
    if not cmd or not shutil.which(cmd[0]):
        return "unavailable"
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    text = (proc.stdout or proc.stderr).strip().splitlines()
    return text[0].strip() if proc.returncode == 0 and text else "unavailable"


def collect_plugin_provenance(repo_root: Path) -> list[dict[str, str]]:
    revision = git_output(repo_root, "rev-parse", "HEAD") or "unknown"
    plugins: list[dict[str, str]] = []
    for manifest_path in sorted((repo_root / "plugins").glob("*/plugin.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        plugins.append(
            {
                "id": str(manifest["id"]),
                "version": str(manifest["version"]),
                "source_revision": revision,
            }
        )
    return plugins


def prepare_sandbox(case: dict[str, Any], sandbox_root: Path) -> tuple[Path, Path]:
    """Copy only the fixture workspace and public task prompt into an isolated git repo."""
    public_input = case["public_input"]
    fixture_name = str(public_input["workspace_fixture"])
    source_dir = WORKSPACES_ROOT / fixture_name
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Fixture workspace not found: {source_dir}")

    workspace_dir = sandbox_root / fixture_name
    shutil.copytree(source_dir, workspace_dir)
    git_env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    subprocess.run(["git", "init", "-q", str(workspace_dir)], env=git_env, check=True)
    subprocess.run(["git", "-C", str(workspace_dir), "config", "user.email", "eval@wisp-plugins.local"], env=git_env, check=True)
    subprocess.run(["git", "-C", str(workspace_dir), "config", "user.name", "Wisp Eval"], env=git_env, check=True)
    subprocess.run(["git", "-C", str(workspace_dir), "add", "."], env=git_env, check=True)
    subprocess.run(["git", "-C", str(workspace_dir), "commit", "-q", "-m", "baseline fixture"], env=git_env, check=True)

    prompt_path = sandbox_root / "PROMPT.md"
    prompt_body = (
        f"# Evaluation Task ({case['id']})\n\n"
        f"Route: `{case['route']}`\n\n"
        f"Task: {public_input['task']}\n"
    )
    prompt_path.write_text(prompt_body, encoding="utf-8")
    return workspace_dir, prompt_path


def run_command_record(command: list[str], cwd: Path, label: str | None = None) -> dict[str, Any]:
    cmd_str = label or " ".join(shlex.quote(part) for part in command)
    binary = command[0]
    if not Path(binary).is_file() and shutil.which(binary) is None:
        return {
            "command": cmd_str,
            "status": "unavailable",
            "exit_code": None,
            "evidence": f"binary {binary!r} not installed on PATH",
        }
    proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    combined = "\n".join(part for part in (proc.stdout.strip(), proc.stderr.strip()) if part).strip()
    snippet = combined[:600] if combined else "(no output)"
    return {
        "command": cmd_str,
        "status": "pass" if proc.returncode == 0 else "fail",
        "exit_code": proc.returncode,
        "evidence": snippet,
    }


def execute_case(
    fixture_path: Path,
    case_id: str,
    harness: str,
    mode: str,
    model: str,
    roles: list[str],
    exec_command: str | None,
    prepare_only: bool,
    sandbox_parent: Path | None,
) -> tuple[dict[str, Any], Path]:
    fixture = load_fixture(fixture_path)
    case = next((c for c in fixture["cases"] if c["id"] == case_id), None)
    if case is None:
        available = ", ".join(c["id"] for c in fixture["cases"])
        raise KeyError(f"Unknown case {case_id!r}. Available: {available}")

    started = time.monotonic()
    sandbox_root = Path(tempfile.mkdtemp(prefix=f"wisp-eval-{case_id}-", dir=sandbox_parent))
    workspace_dir, prompt_path = prepare_sandbox(case, sandbox_root)

    commands: list[dict[str, Any]] = []
    limitations: list[str] = []
    artifacts: list[dict[str, str]] = [
        {"stage": "public_input", "path": prompt_path.as_posix()},
    ]

    language = str(case["language"])
    baseline_cmd = LANGUAGE_TEST_COMMANDS.get(language)
    if baseline_cmd:
        record = run_command_record(baseline_cmd, workspace_dir)
        commands.append(record)
        if record["status"] == "unavailable":
            limitations.append(f"Baseline {language} toolchain unavailable: {record['evidence']}")

    if prepare_only or not exec_command:
        limitations.append("Prepared isolated sandbox only; target agent workflow not executed.")
    else:
        exec_proc = subprocess.run(exec_command, cwd=workspace_dir, shell=True, capture_output=True, text=True, check=False)
        transcript_path = sandbox_root / "workflow-output.txt"
        transcript_path.write_text(
            f"EXIT: {exec_proc.returncode}\n\nSTDOUT:\n{exec_proc.stdout}\n\nSTDERR:\n{exec_proc.stderr}\n",
            encoding="utf-8",
        )
        artifacts.append({"stage": "workflow_output", "path": transcript_path.as_posix()})
        commands.append(
            {
                "command": exec_command,
                "status": "pass" if exec_proc.returncode == 0 else "fail",
                "exit_code": exec_proc.returncode,
                "evidence": (exec_proc.stdout or exec_proc.stderr).strip()[:600] or "(no output)",
            }
        )
        diff_text = git_output(workspace_dir, "diff") or ""
        if diff_text:
            diff_path = sandbox_root / "changes.diff"
            diff_path.write_text(diff_text, encoding="utf-8")
            artifacts.append({"stage": "diff", "path": diff_path.as_posix()})
        if baseline_cmd:
            commands.append(run_command_record(baseline_cmd, workspace_dir, label=f"post-run: {' '.join(baseline_cmd)}"))

    duration = round(time.monotonic() - started, 3)
    ws_rev = git_output(workspace_dir, "rev-parse", "HEAD")
    ws_dirty = bool(git_output(workspace_dir, "status", "--porcelain"))
    run_id = f"eval-{case_id}-{harness}-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"

    evaluation_run: dict[str, Any] = {
        "id": run_id,
        "fixture": f"{fixture['id']}:{case_id}",
        "route": str(case["route"]),
        "execution": {
            "harness": harness,
            "mode": mode,
            "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
            "host_version": detect_host_version(harness),
            "model": model,
            "roles": roles,
            "plugins": collect_plugin_provenance(REPOSITORY_ROOT),
        },
        "workspace_state": {
            "revision": ws_rev,
            "dirty": ws_dirty,
        },
        "artifacts": artifacts,
        "commands": commands,
        "pending_checks": [],
        "limitations": limitations,
        "metrics": {
            "duration_seconds": duration,
        },
        "reasoning": f"Prepared isolated hidden-oracle sandbox for {case_id} ({language}) under {workspace_dir}.",
    }
    return evaluation_run, sandbox_root


def list_cases(fixture_path: Path) -> int:
    fixture = load_fixture(fixture_path)
    print(f"Fixture: {fixture['id']} ({fixture_path.relative_to(REPOSITORY_ROOT).as_posix()})")
    for case in fixture["cases"]:
        ws_name = case["public_input"]["workspace_fixture"]
        ready = "ready" if (WORKSPACES_ROOT / ws_name).is_dir() else "missing"
        print(f"  - {case['id']:28s} lang={case['language']:10s} route={case['route']:30s} workspace={ready}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE, help="Path to behavioral fixture JSON.")
    parser.add_argument("--list", action="store_true", help="List available cases and workspace readiness.")
    parser.add_argument("--case", help="Fixture case id to run.")
    parser.add_argument("--harness", default="agy", choices=("agy", "claude", "codex"), help="Target harness label.")
    parser.add_argument("--mode", default="single-agent", choices=("single-agent", "team"), help="Execution mode.")
    parser.add_argument("--model", default="host-default", help="Recorded model identifier.")
    parser.add_argument("--role", action="append", default=[], help="Role used (repeatable).")
    parser.add_argument("--exec", dest="exec_command", help="Command to execute inside the isolated sandbox.")
    parser.add_argument("--prepare-only", action="store_true", help="Prepare sandbox and baseline evidence without running a workflow.")
    parser.add_argument("--output", type=Path, help="Write evaluation-run@1 JSON to this path.")
    parser.add_argument("--keep-workspace", action="store_true", help="Keep the disposable sandbox directory on disk.")
    args = parser.parse_args(argv)

    if args.list:
        return list_cases(args.fixture)
    if not args.case:
        parser.error("--case is required unless --list is passed")

    run_record, sandbox_root = execute_case(
        fixture_path=args.fixture,
        case_id=args.case,
        harness=args.harness,
        mode=args.mode,
        model=args.model,
        roles=args.role,
        exec_command=args.exec_command,
        prepare_only=args.prepare_only,
        sandbox_parent=None,
    )
    rendered = json.dumps(run_record, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(rendered, end="")

    if not args.keep_workspace:
        shutil.rmtree(sandbox_root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
