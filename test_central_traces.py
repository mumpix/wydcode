from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from socra_harness.central_traces import (
    append_central_trace,
    build_failed_trace,
    build_promoted_trace,
    indexed_event_hashes,
    project_identity,
    read_central_events,
    retry_pending_index_events,
    retrieve_validated_behavior,
)
from socra_harness.job.events import JobEventLog, read_events
from socra_harness.recurrence import compile_recurrence_card, sha256_json


class CentralTraceTests(unittest.TestCase):
    def test_runtime_retrieval_reads_hash_chained_gene_by_exact_key(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            project = root / "repo"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/repo.git"], cwd=project, check=True)
            recurrence = compile_recurrence_card(
                {
                    "card_id": "target",
                    "repository_identity": "github.com/example/repo",
                    "owning_path": "src/math.js",
                    "owning_symbol_or_api": "add",
                    "invariant": {
                        "error_or_assertion_class": "AssertionError",
                        "operation": "add two numbers",
                        "expected_relation": "result equals the arithmetic sum",
                    },
                }
            )
            target = {
                "description": "Later arithmetic recurrence",
                "acceptance": ["sum remains exact"],
                "declared_files": ["src/math.js"],
                "recurrence": recurrence,
            }
            preference = {
                "approach": "Preserve the arithmetic contract while correcting the terminal branch.",
                "invariants_to_preserve": ["Inputs remain immutable."],
                "checks_to_run": ["Exercise positive and negative operands."],
                "known_nonmatches": ["Do not change multiplication behavior."],
            }
            identity = project_identity(project)
            append_central_trace(
                {
                    "trace_type": "validated_fix_promoted",
                    "dedupe_key": "source",
                    "behavior_gene": {
                        "gene_id": "gene-one",
                        "project_scope_id": identity["project_scope_id"],
                        "recurrence_key_sha256": recurrence["recurrence_key_sha256"],
                        "recurrence_key": recurrence["recurrence_key"],
                        "preference": preference,
                        "preference_sha256": sha256_json(preference),
                        "source_task_instance_sha256": "different-instance",
                        "privacy": {"contains_patch_or_source": False},
                    },
                },
                root / "traces",
            )

            result = retrieve_validated_behavior(project, target, root / "traces")

            self.assertTrue(result["fired"])
            self.assertEqual("gene-one", result["gene"]["gene_id"])
            self.assertEqual(preference, result["gene"]["preference"])

    def test_index_receipts_expose_pending_ledger_events(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            first, _ = append_central_trace({"trace_type": "fix_attempt_rejected", "dedupe_key": "first"}, home)
            second, _ = append_central_trace({"trace_type": "validated_fix_promoted", "dedupe_key": "second"}, home)

            self.assertEqual(set(), indexed_event_hashes(home))
            pending = {event["event_sha256"] for event in read_central_events(home)} - indexed_event_hashes(home)
            self.assertEqual({first["event_sha256"], second["event_sha256"]}, pending)

            (home / "mumpix-indexed.jsonl").write_text(
                json.dumps({"central_event_sha256": first["event_sha256"], "record_id": "one"}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual({first["event_sha256"]}, indexed_event_hashes(home))
            pending = {event["event_sha256"] for event in read_central_events(home)} - indexed_event_hashes(home)
            self.assertEqual({second["event_sha256"]}, pending)

    def test_pending_index_retry_sweeps_central_ledger_without_local_jobs(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            first, _ = append_central_trace({"trace_type": "fix_attempt_rejected", "dedupe_key": "first"}, home)
            second, _ = append_central_trace({"trace_type": "validated_fix_promoted", "dedupe_key": "second"}, home)

            def index(event: dict[str, object], root: Path) -> dict[str, object]:
                receipt = {
                    "central_event_sha256": event["event_sha256"],
                    "record_id": event["event_id"],
                }
                with (root / "mumpix-indexed.jsonl").open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(receipt) + "\n")
                return {"ok": True, "record_id": event["event_id"]}

            with patch("socra_harness.central_traces.index_trace_with_mumpix", side_effect=index):
                result = retry_pending_index_events(home)

            self.assertEqual(2, result["pending_before"])
            self.assertEqual(2, result["indexed"])
            self.assertEqual(0, result["failed"])
            self.assertEqual(0, result["pending_after"])
            self.assertEqual({first["event_sha256"], second["event_sha256"]}, indexed_event_hashes(home))

    def test_hash_chain_deduplication_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            first, appended = append_central_trace({"trace_type": "validated_fix_promoted", "dedupe_key": "a"}, home)
            duplicate, duplicate_appended = append_central_trace(
                {"trace_type": "validated_fix_promoted", "dedupe_key": "a"}, home
            )
            second, second_appended = append_central_trace(
                {"trace_type": "validated_fix_promoted", "dedupe_key": "b"}, home
            )
            self.assertTrue(appended)
            self.assertFalse(duplicate_appended)
            self.assertEqual(first["event_sha256"], duplicate["event_sha256"])
            self.assertTrue(second_appended)
            self.assertEqual(first["event_sha256"], second["previous_event_sha256"])
            self.assertEqual(2, len(read_central_events(home)))

            ledger = home / "events.jsonl"
            ledger.write_text(ledger.read_text(encoding="utf-8").replace('"dedupe_key":"b"', '"dedupe_key":"c"'), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "central_trace_hash_mismatch"):
                read_central_events(home)

    def test_promoted_trace_contains_no_source_or_absolute_paths(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            project = Path(raw) / "repo"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=project, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=project, check=True)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/repo.git"], cwd=project, check=True)
            (project / "src").mkdir()
            (project / "src" / "math.js").write_text("export const add = (a, b) => a + b;\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=project, check=True)
            subprocess.run(["git", "commit", "-qm", "fixture"], cwd=project, check=True)

            job_dir = project / ".socra" / "jobs" / "job-one"
            receipt_path = job_dir / "artifacts" / "tasks" / "task-002" / "promotion-apply" / "promotion-apply-receipt.json"
            receipt_path.parent.mkdir(parents=True)
            receipt_path.write_text(
                json.dumps({"applied": [{"path": "src/math.js", "new_sha256": "new", "source_task_id": "task-002"}]}),
                encoding="utf-8",
            )
            log = JobEventLog(job_dir / "events.jsonl", "job-one")
            log.append("creator_output_received", {"task_id": "task-002", "response_model": "fixture", "finish_reason": "stop"})
            log.append("task_passed", {"task_id": "task-002", "review_level": "static_gate_only"})
            log.append("milestone_runner_passed", {"command": "python -m unittest", "returncode": 0})
            preference = {
                "approach": "Preserve the existing arithmetic contract while correcting the terminal branch.",
                "invariants_to_preserve": ["Inputs remain immutable."],
                "checks_to_run": ["Exercise positive and negative operands."],
                "known_nonmatches": ["Do not change multiplication behavior."],
            }
            log.append(
                "promotion_behavior_preference_bound",
                {
                    "task_id": "task-002",
                    "bundle_sha256": "bundle",
                    "recurrence_key_sha256": compile_recurrence_card(
                        {
                            "card_id": "math-add",
                            "repository_identity": "github.com/example/repo",
                            "owning_path": "src/math.js",
                            "owning_symbol_or_api": "add",
                            "invariant": {
                                "error_or_assertion_class": "AssertionError",
                                "operation": "add two numbers",
                                "expected_relation": "result equals the arithmetic sum",
                            },
                        }
                    )["recurrence_key_sha256"],
                    "preference": preference,
                    "preference_sha256": sha256_json(preference),
                    "heldout_evidence": {
                        "status": "passed",
                        "probe_sha256": "a" * 64,
                        "hidden_feedback_used": False,
                        "description": "Independent arithmetic edge probe.",
                        "artifact_sha256": "b" * 64,
                    },
                },
            )
            log.append(
                "promotion_human_authorized",
                {"task_id": "task-002", "bundle_sha256": "bundle", "authorization_sha256": "authorization"},
            )
            promotion = log.append(
                "promotion_applied",
                {
                    "task_id": "task-002",
                    "bundle_sha256": "bundle",
                    "receipt_path": str(receipt_path.relative_to(job_dir)),
                    "receipt_sha256": "receipt",
                    "rollback_content_snapshot_sha256": "rollback",
                },
            )
            task = {
                "id": "task-002",
                "description": "Fix add",
                "declared_files": ["src/math.js"],
                "recurrence": compile_recurrence_card(
                    {
                        "card_id": "math-add",
                        "repository_identity": "github.com/example/repo",
                        "owning_path": "src/math.js",
                        "owning_symbol_or_api": "add",
                        "invariant": {
                            "error_or_assertion_class": "AssertionError",
                            "operation": "add two numbers",
                            "expected_relation": "result equals the arithmetic sum",
                        },
                    }
                ),
            }
            trace = build_promoted_trace(project, job_dir, task, read_events(job_dir / "events.jsonl"), promotion)
            encoded = json.dumps(trace)
            self.assertNotIn(raw, encoded)
            self.assertNotIn("export const", encoded)
            self.assertEqual(["src/math.js"], trace["recurrence_fields"]["owning_paths"])
            self.assertIsNone(trace["recurrence_fields"]["symbol"])
            self.assertFalse(trace["privacy"]["patch_content_stored"])
            self.assertEqual("PREFER", trace["behavior_gene"]["brp_type"])
            self.assertEqual(preference, trace["behavior_gene"]["preference"])
            self.assertFalse(trace["behavior_gene"]["privacy"]["contains_patch_or_source"])

            failure = log.append(
                "task_failed",
                {"task_id": "task-002", "failure_class": "gate_failed", "error": "review_failed", "attempt": 2},
            )
            rejected = build_failed_trace(project, task, read_events(job_dir / "events.jsonl"), failure)
            self.assertEqual("fix_attempt_rejected", rejected["trace_type"])
            self.assertEqual("gate_failed", rejected["failure"]["class"])
            self.assertNotIn(raw, json.dumps(rejected))


if __name__ == "__main__":
    unittest.main()
