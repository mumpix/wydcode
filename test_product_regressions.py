from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from socra_harness.events import read_events as read_simple_events
from socra_harness.init import detect_test_command
from socra_harness.job.events import JobEventLog, read_events
from socra_harness.job.manager import (
    anchored_edit_response_schema,
    build_creator_messages,
    call_creator_model,
    classify_gate_process,
    job_reject_promotion_main,
    job_review_promotion_main,
    js_syntax_check,
    link_existing_dependency_trees,
    materialize_anchored_edits,
    preserve_existing_final_newlines,
    select_creator_output_contract,
    sha256_file,
)
from socra_harness.recurrence import sha256_json as recurrence_sha256_json
from socra_harness.tui.app import read_chat


class ProductRegressionTests(unittest.TestCase):
    def test_chat_reader_non_positive_limit_returns_no_messages(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "chat.jsonl"
            path.write_text(
                '{"role":"user","content":"first"}\n'
                '{"role":"assistant","content":"second"}\n',
                encoding="utf-8",
            )

            self.assertEqual([], read_chat(path, limit=-1))
            self.assertEqual([], read_chat(path, limit=0))
            self.assertEqual([{"role": "assistant", "content": "second"}], read_chat(path, limit=1))

    def test_chat_reader_ignores_valid_non_object_json_rows(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "chat.jsonl"
            path.write_text(
                '[]\n'
                '"scalar"\n'
                '7\n'
                'true\n'
                'null\n'
                '{"role":"user","content":"kept"}\n',
                encoding="utf-8",
            )

            self.assertEqual([{"role": "user", "content": "kept"}], read_chat(path))

    def test_large_single_file_uses_anchored_edit_contract(self) -> None:
        task = {"id": "task-002", "description": "Fix boundary", "declared_files": ["src/large.py"]}
        context = [{"path": "src/large.py", "exists": True, "content": "value = 1\n" * 4000}]

        contract = select_creator_output_contract(task, context, reserved_output_tokens=4096)
        messages = build_creator_messages(Path("."), Path("."), task, context, [], None, contract)

        self.assertEqual("anchored_edits", contract["mode"])
        self.assertIn('"edits"', messages[0]["content"])
        self.assertIn("must match the existing file exactly once", messages[0]["content"])
        self.assertNotIn("complete replacement file content", messages[0]["content"])

    def test_small_single_file_keeps_full_replacement_contract(self) -> None:
        task = {"id": "task-002", "description": "Fix boundary", "declared_files": ["src/small.py"]}
        context = [{"path": "src/small.py", "exists": True, "content": "value = 1\n"}]

        contract = select_creator_output_contract(task, context, reserved_output_tokens=4096)
        messages = build_creator_messages(Path("."), Path("."), task, context, [], None, contract)

        self.assertEqual("full_replacement", contract["mode"])
        self.assertIn("complete replacement file content", messages[0]["content"])

    def test_anchored_edits_materialize_unique_nonoverlapping_changes(self) -> None:
        context = [{"path": "src/state.py", "exists": True, "content": "start\nvalue = 1\nend\n"}]
        payload = {"edits": [{"path": "src/state.py", "before": "value = 1", "after": "value = 2"}]}

        materialized, metadata = materialize_anchored_edits(payload, context, {"src/state.py"})

        self.assertEqual("start\nvalue = 2\nend\n", materialized["files"][0]["content"])
        self.assertEqual(1, len(metadata))
        self.assertNotIn("before", metadata[0])
        self.assertNotIn("after", metadata[0])

    def test_anchored_edits_fail_closed_on_ambiguous_anchor(self) -> None:
        context = [{"path": "src/state.py", "exists": True, "content": "value = 1\nvalue = 1\n"}]
        payload = {"edits": [{"path": "src/state.py", "before": "value = 1", "after": "value = 2"}]}

        with self.assertRaisesRegex(ValueError, "matched 2 times"):
            materialize_anchored_edits(payload, context, {"src/state.py"})

    def test_anchored_edits_count_overlapping_matches_as_ambiguous(self) -> None:
        context = [{"path": "src/state.py", "exists": True, "content": "aaa"}]
        payload = {"edits": [{"path": "src/state.py", "before": "aa", "after": "b"}]}

        with self.assertRaisesRegex(ValueError, "matched 2 times"):
            materialize_anchored_edits(payload, context, {"src/state.py"})

    def test_anchored_edit_schema_binds_shape_and_declared_paths(self) -> None:
        schema = anchored_edit_response_schema({"src/state.py"}, max_edits=3)

        self.assertEqual(["src/state.py"], schema["properties"]["edits"]["items"]["properties"]["path"]["enum"])
        self.assertEqual(1, schema["properties"]["edits"]["minItems"])
        self.assertEqual(3, schema["properties"]["edits"]["maxItems"])
        self.assertFalse(schema["additionalProperties"])
        self.assertFalse(schema["properties"]["edits"]["items"]["additionalProperties"])

    def test_creator_call_sends_schema_constraint_and_disables_thinking(self) -> None:
        captured: list[dict[str, object]] = []

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self) -> bytes:
                return json.dumps(
                    {
                        "model": "fixture",
                        "choices": [{"message": {"content": '{"edits":[]}'}, "finish_reason": "stop"}],
                        "usage": {},
                    }
                ).encode()

        def fake_urlopen(request, timeout):
            captured.append(json.loads(request.data.decode()))
            return Response()

        schema = anchored_edit_response_schema({"src/state.py"})
        with patch("urllib.request.urlopen", fake_urlopen):
            result = call_creator_model(
                {"endpoint": "http://fixture/v1"},
                [{"role": "user", "content": "fix it"}],
                response_schema=schema,
            )

        self.assertEqual({"type": "json_object", "schema": schema}, captured[0]["response_format"])
        self.assertEqual({"enable_thinking": False}, captured[0]["chat_template_kwargs"])
        self.assertEqual("json_schema", result["structured_output_mode"])
        self.assertEqual(
            "llama_cpp_response_format_json_object_schema", result["structured_output_transport"]
        )
        self.assertTrue(result["thinking_disabled_for_schema"])
        self.assertEqual(recurrence_sha256_json(schema), result["structured_output_schema_sha256"])

    def test_simple_event_reader_zero_limit_returns_no_events(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "events.jsonl"
            path.write_text('{"event":"first"}\n{"event":"second"}\n', encoding="utf-8")

            self.assertEqual([], read_simple_events(path, limit=0))
            self.assertEqual([{"event": "second"}], read_simple_events(path, limit=1))

    def test_creator_prompt_injects_behavior_without_changing_output_contract(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            preference = {
                "approach": "Preserve terminal-state invariants during replay.",
                "invariants_to_preserve": ["Nonterminal behavior remains unchanged."],
                "checks_to_run": ["Exercise success and failure transitions."],
                "known_nonmatches": ["Do not alter task selection before terminal events."],
            }
            messages = build_creator_messages(
                project,
                project,
                {"id": "task-002", "description": "Fix replay", "declared_files": ["state.py"]},
                [{"path": "state.py", "exists": True, "content": "value = 1\n"}],
                [],
                preference,
            )
            user = json.loads(messages[1]["content"])
            self.assertEqual(preference, user["validated_behavior_preference"])
            self.assertIn("Derive a fresh fix", messages[0]["content"])

    def test_creator_output_preserves_existing_final_newline_state(self) -> None:
        payload = {
            "files": [
                {"path": "src/with.py", "content": "value = 2"},
                {"path": "src/without.py", "content": "value = 2\n"},
                {"path": "src/new.py", "content": "value = 2\n"},
            ]
        }
        context = [
            {"path": "src/with.py", "exists": True, "content": "value = 1\n"},
            {"path": "src/without.py", "exists": True, "content": "value = 1"},
            {"path": "src/new.py", "exists": False, "content": ""},
        ]

        normalized, changes = preserve_existing_final_newlines(payload, context)

        self.assertEqual("value = 2\n", normalized["files"][0]["content"])
        self.assertEqual("value = 2", normalized["files"][1]["content"])
        self.assertEqual("value = 2\n", normalized["files"][2]["content"])
        self.assertEqual(["src/with.py", "src/without.py"], [change["path"] for change in changes])

    def test_finite_test_script_is_preferred_over_watch_default(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            (project / "package.json").write_text(
                '{"scripts":{"test":"vitest","test:run":"vitest run"}}\n', encoding="utf-8"
            )
            self.assertEqual(["pnpm", "test:run"], detect_test_command(project, "pnpm"))

    def test_gate_process_distinguishes_test_failure_from_unavailable_runner(self) -> None:
        self.assertEqual(("passed", True, None), classify_gate_process(0, "10 passed", ""))
        self.assertEqual(("test_failed", True, "test_command_failed"), classify_gate_process(1, "1 failed", ""))
        self.assertEqual(
            ("infrastructure_unavailable", False, "runner_infrastructure_unavailable"),
            classify_gate_process(127, "", "vitest: command not found"),
        )
        self.assertEqual(
            ("infrastructure_unavailable", False, "runner_infrastructure_unavailable"),
            classify_gate_process(1, "", "ERR_PNPM_IGNORED_BUILDS dependency install refused"),
        )
        self.assertEqual(
            ("infrastructure_unavailable", True, "runner_infrastructure_unavailable"),
            classify_gate_process(1, "listen EPERM: operation not permitted /tmp/tsx.pipe", ""),
        )

    def test_existing_dependency_trees_are_linked_into_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            project = root / "repo"
            overlay = root / "overlay"
            (project / "node_modules").mkdir(parents=True)
            (project / "apps" / "web" / "node_modules").mkdir(parents=True)
            overlay.mkdir()
            linked = link_existing_dependency_trees(project, overlay)
            self.assertEqual(["node_modules", "apps/web/node_modules"], linked)
            self.assertTrue((overlay / "node_modules").is_symlink())
            self.assertTrue((overlay / "apps" / "web" / "node_modules").is_symlink())

    def test_human_rejection_is_hash_bound_exported_and_blocks_approval(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw) / "repo"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            job_dir = project / ".socra" / "jobs" / "job-one"
            artifact_dir = job_dir / "artifacts" / "tasks" / "task-002"
            artifact_dir.mkdir(parents=True)
            (artifact_dir / "dry-run-diff.md").write_text("- old\n+ new\n", encoding="utf-8")
            (artifact_dir / "promotion-patch-bundle.json").write_text('{"files":[]}\n', encoding="utf-8")
            (artifact_dir / "rollback-manifest.json").write_text('{"files":[]}\n', encoding="utf-8")
            task = {
                "id": "task-002",
                "description": "Fix it",
                "acceptance": ["tests pass"],
                "risk_tier": 1,
                "status": "pending",
                "depends_on": [],
                "declared_files": ["src/index.js"],
                "attempt_count": 0,
                "produced_artifacts": [],
            }
            (job_dir / "plan.json").write_text('{"version":1,"tasks":[]}\n', encoding="utf-8")
            log = JobEventLog(job_dir / "events.jsonl", "job-one")
            log.append("job_created", {"goal": "Fix it"})
            log.append("task_added", task)
            log.append("task_passed", {"task_id": "task-002"})
            log.append(
                "promotion_diff_presented",
                {
                    "task_id": "task-002",
                    "bundle_sha256": sha256_file(artifact_dir / "promotion-patch-bundle.json"),
                    "dry_run_diff_sha256": sha256_file(artifact_dir / "dry-run-diff.md"),
                    "displayed_hash_matched_approval_target": True,
                },
            )
            export_result = {
                "ok": True,
                "ledger_ok": True,
                "index_ok": True,
                "central_event_id": "trace-1",
                "central_event_seq": 1,
                "central_event_sha256": "trace-sha",
                "deduplicated": False,
                "mumpix_index": {"ok": True},
            }
            with patch("socra_harness.job.manager.export_failed_trace", return_value=export_result) as exported:
                code = job_reject_promotion_main(
                    Namespace(
                        project=project,
                        job_id="job-one",
                        task_id="task-002",
                        reviewer_name="reviewer",
                        reason="held-out probe failed",
                        notes="switch selector omitted",
                    )
                )
            self.assertEqual(0, code)
            rejection = next(event for event in read_events(job_dir / "events.jsonl") if event.type == "promotion_human_rejected")
            self.assertEqual("human_rejects_diff", rejection.payload["failure_class"])
            self.assertFalse(rejection.payload["real_project_modified"])
            self.assertTrue((artifact_dir / "human-promotion-rejection.json").exists())
            exported.assert_called_once()

            code = job_review_promotion_main(
                Namespace(
                    project=project,
                    job_id="job-one",
                    task_id="task-002",
                    reviewer_name="reviewer",
                    present_diff=False,
                    approve_source_promotion=True,
                    attest_reviewed=True,
                    notes="changed mind",
                )
            )
            self.assertEqual(2, code)
            self.assertEqual("promotion_diff_rejected", read_events(job_dir / "events.jsonl")[-1].payload["error"])

    def test_javascript_syntax_check_passes_and_fails_with_real_node(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            valid = project / "valid.js"
            invalid = project / "invalid.js"
            valid.write_text("export const add = (a, b) => a + b;\n", encoding="utf-8")
            invalid.write_text("const value = ;\n", encoding="utf-8")

            self.assertEqual(("passed", "ok_node_check"), js_syntax_check(project, valid, "valid.js"))
            status, detail = js_syntax_check(project, invalid, "invalid.js")
            self.assertEqual("failed", status)
            self.assertIn("syntax check failed", detail)

    def test_typescript_checker_absence_is_infrastructure_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw)
            source = project / "component.tsx"
            source.write_text("export const Component = () => <div />\n", encoding="utf-8")

            status, detail = js_syntax_check(project, source, "component.tsx")
            self.assertEqual("unavailable", status)
            self.assertIn("syntax checker unavailable", detail)

    def test_ambiguous_scope_does_not_create_a_job_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw) / "repo"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=project, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=project, check=True)
            source = project / "src"
            source.mkdir()
            for name in ["alpha.js", "beta.js", "gamma.js", "delta.js"]:
                (source / name).write_text(f"export const {name[:-3]} = true;\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=project, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=project, check=True)

            init = subprocess.run(
                ["python3.12", "-m", "socra_harness.cli", "init", "--project", str(project), "--skip-endpoint-probe"],
                cwd=Path(__file__).parent,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(0, init.returncode, init.stderr or init.stdout)
            fix = subprocess.run(
                [
                    "python3.12",
                    "-m",
                    "socra_harness.cli",
                    "fix",
                    "Something is broken",
                    "--project",
                    str(project),
                    "--job-id",
                    "ambiguous-scope",
                    "--plan-only",
                ],
                cwd=Path(__file__).parent,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(0, fix.returncode)
            self.assertIn("Cannot determine a safe source file scope", fix.stderr or fix.stdout)
            self.assertFalse((project / ".socra" / "jobs" / "ambiguous-scope").exists())


if __name__ == "__main__":
    unittest.main()
