from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

from socra_harness.job.planner import canonical_task_hash
from socra_harness.recurrence import (
    behavior_overlaps_patch,
    compile_recurrence_card,
    injection_budget_decision,
    select_exact_behavior,
    sha256_json,
    task_instance_sha256,
    validate_behavior_preference,
    validate_gene_evidence,
)


COMPILER_PATH = Path(__file__).parent / "scripts" / "compile_exact_recurrence_keys.py"
COMPILER_SPEC = importlib.util.spec_from_file_location("frozen_exact_recurrence_compiler", COMPILER_PATH)
assert COMPILER_SPEC and COMPILER_SPEC.loader
FROZEN_COMPILER = importlib.util.module_from_spec(COMPILER_SPEC)
COMPILER_SPEC.loader.exec_module(FROZEN_COMPILER)


def recurrence() -> dict:
    return compile_recurrence_card(card())


def card() -> dict:
    return {
            "card_id": "card-1",
            "repository_identity": "https://github.com/mumpix/wydcode.git",
            "owning_path": "socra_harness/job/state.py:12:3",
            "owning_symbol_or_api": "replay",
            "invariant": {
                "error_or_assertion_class": "AssertionError",
                "operation": "replay terminal job state",
                "expected_relation": "terminal state has no active task",
            },
        }


def task(description: str = "Later recurrence") -> dict:
    return {
        "id": "task-002",
        "description": description,
        "acceptance": ["terminal state has no active task"],
        "declared_files": ["socra_harness/job/state.py"],
        "recurrence": recurrence(),
        "retrieval_mode": "exact",
    }


def central_event(source_task: dict | None = None, suffix: str = "one") -> dict:
    source = source_task or task("Earlier validated recurrence")
    preference = {
        "approach": "Clear transient active-task state when replay enters a terminal phase.",
        "invariants_to_preserve": ["Nonterminal phases retain their active task."],
        "checks_to_run": ["Replay success, failure, and blocked terminal transitions."],
        "known_nonmatches": ["Do not change task selection before a terminal event."],
    }
    return {
        "type": "validated_fix_promoted",
        "event_sha256": f"event-{suffix}",
        "payload": {
            "behavior_gene": {
                "gene_id": f"gene-{suffix}",
                "project_scope_id": "project-one",
                "recurrence_key_sha256": recurrence()["recurrence_key_sha256"],
                "recurrence_key": recurrence()["recurrence_key"],
                "preference": preference,
                "preference_sha256": sha256_json(preference),
                "source_task_instance_sha256": task_instance_sha256(source),
                "privacy": {"contains_patch_or_source": False},
            }
        },
    }


class RecurrenceTests(unittest.TestCase):
    def test_exact_compiler_normalizes_frozen_tuple(self) -> None:
        compiled = recurrence()
        self.assertEqual("assignable", compiled["status"])
        self.assertEqual(
            "github.com/mumpix/wydcode",
            compiled["recurrence_key"]["canonical_repository_identity"],
        )
        self.assertEqual(
            "socra_harness/job/state.py",
            compiled["recurrence_key"]["repository_relative_owning_production_path"],
        )
        self.assertEqual(
            "assertionerror",
            compiled["recurrence_key"]["normalized_violated_invariant_signature"]["error_or_assertion_class"],
        )
        self.assertEqual(FROZEN_COMPILER.compile_card(card()), {key: compiled[key] for key in ("card_id", "status", "recurrence_key", "recurrence_key_sha256")})

    def test_exact_match_miss_collision_and_replay_abstain(self) -> None:
        target = task()
        matched = select_exact_behavior([central_event()], "project-one", target)
        self.assertTrue(matched["fired"])
        self.assertEqual("exact_recurrence_match", matched["status"])

        self.assertEqual(
            "exact_recurrence_miss",
            select_exact_behavior([central_event()], "another-project", target)["status"],
        )
        self.assertEqual(
            "recurrence_key_collision_abstain",
            select_exact_behavior([central_event(suffix="one"), central_event(suffix="two")], "project-one", target)["status"],
        )
        self.assertEqual(
            "exact_instance_replay_abstain",
            select_exact_behavior([central_event(source_task=target)], "project-one", target)["status"],
        )
        unsafe = central_event()
        unsafe["payload"]["behavior_gene"]["privacy"]["contains_patch_or_source"] = True
        self.assertEqual("exact_recurrence_miss", select_exact_behavior([unsafe], "project-one", target)["status"])

    def test_behavior_card_accepts_prose_and_rejects_patch_shaped_content(self) -> None:
        valid = central_event()["payload"]["behavior_gene"]["preference"]
        self.assertEqual(valid, validate_behavior_preference(valid))
        invalid = dict(valid)
        invalid["approach"] = "return nextState => { activeTask: null };"
        with self.assertRaisesRegex(ValueError, "source or patch"):
            validate_behavior_preference(invalid)
        self.assertTrue(behavior_overlaps_patch(valid, f"+ {valid['approach']}"))
        self.assertFalse(behavior_overlaps_patch(valid, "+ return correctedValue"))

    def test_gene_evidence_requires_passed_probe_without_hidden_feedback(self) -> None:
        evidence = {
            "status": "passed",
            "probe_sha256": "a" * 64,
            "hidden_feedback_used": False,
            "description": "Held-out terminal-state probe.",
        }
        self.assertEqual(evidence, validate_gene_evidence(evidence))
        with self.assertRaisesRegex(ValueError, "hidden_feedback_used"):
            validate_gene_evidence({**evidence, "hidden_feedback_used": True})

    def test_recurrence_and_control_mode_are_bound_by_plan_hash(self) -> None:
        exact = task()
        disabled = {**exact, "retrieval_mode": "disabled"}
        self.assertNotEqual(canonical_task_hash([exact]), canonical_task_hash([disabled]))

    def test_injection_budget_preserves_output_headroom(self) -> None:
        self.assertTrue(injection_budget_decision(8192, 4096, 3000, 200)["fits"])
        blocked = injection_budget_decision(8192, 8192, 3000, 1)
        self.assertFalse(blocked["fits"])
        self.assertLess(blocked["available_injection_tokens"], 0)


if __name__ == "__main__":
    unittest.main()
