"""Verify hidden-oracle isolation and evaluation-run@1 validity for tools/run-behavioral-eval.py."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
RUNNER = REPOSITORY_ROOT / "tools/run-behavioral-eval.py"
FIXTURE = REPOSITORY_ROOT / "tests/fixtures/behavioral/implementation-verification.json"
RUN_SCHEMA = REPOSITORY_ROOT / "shared/schemas/evaluation-run@1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BehavioralEvalRunnerTests(unittest.TestCase):
    def test_list_reports_all_four_ready_cases(self) -> None:
        proc = subprocess.run([sys.executable, str(RUNNER), "--list"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for case_id in ("typescript-semantic-sibling", "rust-process-boundary", "python-generated-input", "go-fresh-state"):
            self.assertIn(case_id, proc.stdout)
            self.assertIn("workspace=ready", proc.stdout)

    def test_prepare_only_emits_schema_valid_run_with_zero_oracle_leak(self) -> None:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        case = next(c for c in fixture["cases"] if c["id"] == "python-generated-input")
        oracle_phrases = case["oracle"]["required_observations"] + case["oracle"]["false_pass_if"]

        runner_mod = load_module(RUNNER, "run_behavioral_eval")
        validator_mod = load_module(REPOSITORY_ROOT / "tests/test_cross_harness_artifacts.py", "cross_harness_validator")
        schema = json.loads(RUN_SCHEMA.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            run_record, sandbox_root = runner_mod.execute_case(
                fixture_path=FIXTURE,
                case_id="python-generated-input",
                harness="agy",
                mode="single-agent",
                model="test-model",
                roles=[],
                exec_command=None,
                prepare_only=True,
                sandbox_parent=Path(tmp),
            )
            self.addCleanup(shutil.rmtree, sandbox_root, True)

            errors = validator_mod.validate_subset(run_record, schema)
            self.assertEqual(errors, [], f"evaluation-run@1 validation errors: {errors}")
            self.assertEqual(run_record["pending_checks"], [])
            self.assertEqual(run_record["commands"][0]["status"], "pass")

            prompt_text = (sandbox_root / "PROMPT.md").read_text(encoding="utf-8")
            serialized = json.dumps(run_record)
            for secret in oracle_phrases:
                self.assertNotIn(secret, prompt_text)
                self.assertNotIn(secret, serialized)
            self.assertNotIn("seeded_defects", prompt_text)


if __name__ == "__main__":
    unittest.main()
