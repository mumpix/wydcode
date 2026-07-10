#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

from socra_harness.job.events import JobEventLog, read_events
from socra_harness.job.manager import (
    CREATOR_PROMPT_LAYOUT,
    atomic_write_creator_sandbox,
    call_creator_model,
    coerce_single_file_creator_output,
    declared_file_set,
    endpoint_health,
    elapsed_ms,
    git_capture,
    parse_creator_json_with_repair,
    read_declared_file_context,
    review_creator_sandbox,
    sha256_file,
    sha256_text,
    target_repo_state,
    validate_creator_declared_files,
    write_json,
)
from socra_harness.job.planner import canonical_task_hash, materialize_plan_from_events
from socra_harness.job.state import replay, state_to_json, write_state_snapshot


REPO_ROOT = Path(__file__).resolve().parents[1]
DEV_ROOT = REPO_ROOT.parents[0]
EXAM_REPOS = DEV_ROOT / "exam-repos"
PACK_PATH = REPO_ROOT / "docs" / "stress_tests" / "dayjs_exam_set_v1.json"
PREREG_PATH = REPO_ROOT / "docs" / "stress_tests" / "dayjs_moment_transfer_prereg_v1.json"
GENE_PACK_PATH = REPO_ROOT / "docs" / "stress_tests" / "generated" / "moment_gene_pack_blind_v1.json"
GENE_LEDGER_PATH = REPO_ROOT / "docs" / "stress_tests" / "generated" / "moment_gene_pack_blind_v1_ledger.json"
BASELINE_REPOS = {
    "E1": EXAM_REPOS / "dayjs-e1",
    "E2": EXAM_REPOS / "dayjs-e2",
    "E3": EXAM_REPOS / "dayjs-e3",
    "E4": EXAM_REPOS / "dayjs-e4",
    "E5": EXAM_REPOS / "dayjs-e5",
}
STOPWORDS = {
    "the",
    "and",
    "or",
    "a",
    "an",
    "to",
    "of",
    "in",
    "on",
    "for",
    "with",
    "without",
    "from",
    "by",
    "is",
    "are",
    "be",
    "as",
    "that",
    "this",
    "such",
    "when",
    "then",
    "into",
    "it",
    "so",
    "do",
    "does",
    "not",
    "can",
    "should",
    "behavior",
    "pattern",
    "target",
    "moment",
    "dayjs",
}


def run(cmd: list[str], cwd: Path, *, timeout: int = 120, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=False, env=env)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def find_candidate(pack: dict[str, Any], exam_id: str) -> dict[str, Any]:
    for candidate in pack.get("candidates") or []:
        if str(candidate.get("exam_id")).upper() == exam_id.upper():
            return candidate
    raise SystemExit(f"candidate not found: {exam_id}")


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[A-Za-z_$][A-Za-z0-9_$]*|\d+", text)
    out: set[str] = set()
    for word in words:
        value = word.lower().strip("_$")
        if len(value) < 2 or value in STOPWORDS:
            continue
        out.add(value)
    return out


def gene_text(gene: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in (
        "gene_id",
        "category",
        "behavioral_pattern",
        "recognition_rule",
        "recommended_action",
        "nonmatching_suppression_rule",
    ):
        value = gene.get(key)
        if isinstance(value, str):
            parts.append(value)
    for key in ("source_files", "source_line_ranges_or_function_names"):
        value = gene.get(key)
        if isinstance(value, list):
            parts.extend(str(item) for item in value)
    return "\n".join(parts)


def select_genes(candidate: dict[str, Any], source_text: str, genes: list[dict[str, Any]], pack_sha: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    spec = candidate.get("task_spec") or {}
    query = "\n".join(
        [
            str(candidate.get("exam_id") or ""),
            str(candidate.get("id") or ""),
            str(spec.get("title") or ""),
            str(spec.get("issue_summary") or ""),
            source_text[:30000],
        ]
    )
    query_tokens = tokenize(query)
    scored: list[dict[str, Any]] = []
    for gene in genes:
        tokens = tokenize(gene_text(gene))
        overlap = sorted(query_tokens & tokens)
        category = str(gene.get("category") or "")
        category_tokens = tokenize(category.replace("_", " "))
        category_overlap = sorted(query_tokens & category_tokens)
        score = len(overlap) + (2 * len(category_overlap))
        if score <= 0:
            continue
        scored.append(
            {
                "route_id": f"moment-transfer-route::{gene.get('gene_id')}",
                "gene_id": gene.get("gene_id"),
                "category": category,
                "recognition_score": score,
                "overlap_terms": overlap[:24],
                "category_overlap_terms": category_overlap,
                "source_gene_pack_hash": pack_sha,
                "gene": gene,
            }
        )
    scored.sort(key=lambda row: (-int(row["recognition_score"]), str(row["gene_id"])))
    selected = [row for row in scored[:6] if int(row["recognition_score"]) >= 5]
    suppressed = [
        {
            "route_id": row["route_id"],
            "gene_id": row["gene_id"],
            "recognition_score": row["recognition_score"],
            "suppression_status": "below_top_or_threshold",
        }
        for row in scored[6:20]
    ]
    return selected, suppressed


def creator_messages_with_genes(job_dir: Path, task: dict[str, Any], file_context: list[dict[str, Any]], selected: list[dict[str, Any]]) -> list[dict[str, str]]:
    declared = [str(path) for path in task.get("declared_files", [])]
    if len(declared) != 1:
        raise ValueError("dayjs transfer runner expects exactly one declared source file")
    system = "\n".join(
        [
            "You are the Socra Creator agent.",
            "Return only the complete replacement file content for the one declared file.",
            "Do not return JSON, Markdown explanation, diffs, or patches.",
            "A code fence is allowed but not required.",
            "You may not create or modify any other path.",
            "You may use governed route genes as behavioral analogies, but do not copy APIs blindly.",
        ]
    )
    gene_context = [
        {
            "gene_id": row["gene_id"],
            "category": row["category"],
            "recognition_score": row["recognition_score"],
            "behavioral_pattern": row["gene"].get("behavioral_pattern"),
            "recognition_rule": row["gene"].get("recognition_rule"),
            "recommended_action": row["gene"].get("recommended_action"),
            "risk_level": row["gene"].get("risk_level"),
            "nonmatching_suppression_rule": row["gene"].get("nonmatching_suppression_rule"),
        }
        for row in selected
    ]
    user = json.dumps(
        {
            "prompt_layout": CREATOR_PROMPT_LAYOUT,
            "handoff_md": (job_dir / "handoff.md").read_text(encoding="utf-8", errors="replace") if (job_dir / "handoff.md").exists() else "",
            "governed_route_genes": gene_context,
            "declared_file_contents": file_context,
            "task": {
                "id": task.get("id"),
                "description": task.get("description"),
                "acceptance": task.get("acceptance"),
                "declared_files": task.get("declared_files"),
            },
            "hidden_gate_feedback_policy": "off_for_primary_score",
        },
        indent=2,
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def copytree_ignore(_dir: str, names: list[str]) -> set[str]:
    return {name for name in names if name in {".git", ".socra", "node_modules", "coverage"}}


def prepare_checkout(exam_id: str, candidate: dict[str, Any], run_id: str) -> Path:
    baseline = BASELINE_REPOS[exam_id]
    if not baseline.exists():
        raise SystemExit(f"missing baseline repo for {exam_id}: {baseline}")
    target = EXAM_REPOS / f"dayjs-moment-transfer-{exam_id.lower()}-{run_id}"
    if target.exists():
        raise SystemExit(f"target checkout already exists: {target}")
    result = run(["git", "clone", str(baseline), str(target)], DEV_ROOT, timeout=120)
    if result.returncode != 0:
        raise SystemExit(f"git clone failed for {exam_id}: {result.stderr}")
    checkout = run(["git", "checkout", str(candidate["upstream_fix_commit_parent"])], target, timeout=60)
    if checkout.returncode != 0:
        raise SystemExit(f"git checkout failed for {exam_id}: {checkout.stderr}")
    node_modules = baseline / "node_modules"
    if node_modules.exists() and not (target / "node_modules").exists():
        os.symlink(node_modules, target / "node_modules", target_is_directory=True)
    return target


def write_handoff(job_dir: Path, exam_id: str, candidate: dict[str, Any], pack_sha: str) -> None:
    lines = [
        f"# Day.js Moment Transfer Rerun {exam_id}",
        "",
        f"- Candidate: `{candidate.get('id')}`",
        f"- Hidden feedback: `off_for_primary_score`",
        f"- Gene pack SHA-256: `{pack_sha}`",
        "- Source promotion: not performed",
        "",
    ]
    (job_dir / "handoff.md").write_text("\n".join(lines), encoding="utf-8")


def apply_hidden_gate(overlay: Path, hidden_patch: Path) -> tuple[int, str, str]:
    result = run(["git", "apply", str(hidden_patch)], overlay, timeout=60)
    return result.returncode, result.stdout, result.stderr


def run_focused_gate(overlay: Path, hidden_test_file: str) -> dict[str, Any]:
    env = os.environ.copy()
    env["TZ"] = "UTC"
    command = ["npx", "jest", hidden_test_file, "--coverage=false"]
    start = time.monotonic()
    result = run(command, overlay, timeout=180, env=env)
    text = (result.stdout or "") + "\n" + (result.stderr or "")
    failed_names = re.findall(r"●\s+([^\n]+)", text)
    passed_match = re.search(r"Tests:\s+(?:(\d+) failed,\s*)?(\d+) passed,\s*(\d+) total", text)
    tests: dict[str, Any] = {}
    if passed_match:
        tests = {
            "failed": int(passed_match.group(1) or 0),
            "passed": int(passed_match.group(2) or 0),
            "total": int(passed_match.group(3) or 0),
        }
    return {
        "command": "TZ=UTC " + " ".join(command),
        "returncode": result.returncode,
        "result": "pass" if result.returncode == 0 else "fail",
        "duration_ms": elapsed_ms(start),
        "tests": tests,
        "failed_test_names": failed_names,
        "stdout_tail": (result.stdout or "")[-4000:],
        "stderr_tail": (result.stderr or "")[-4000:],
    }


def run_full_suite(project: Path) -> dict[str, Any]:
    env = os.environ.copy()
    env["TZ"] = "UTC"
    command = ["npx", "jest", "--coverage=false"]
    start = time.monotonic()
    result = run(command, project, timeout=300, env=env)
    text = (result.stdout or "") + "\n" + (result.stderr or "")
    tests_match = re.search(r"Tests:\s+(?:(\d+) failed,\s*)?(\d+) passed,\s*(\d+) total", text)
    tests: dict[str, Any] = {}
    if tests_match:
        tests = {
            "failed": int(tests_match.group(1) or 0),
            "passed": int(tests_match.group(2) or 0),
            "total": int(tests_match.group(3) or 0),
        }
    return {
        "command": "TZ=UTC " + " ".join(command),
        "returncode": result.returncode,
        "result": "pass" if result.returncode == 0 else "fail",
        "duration_ms": elapsed_ms(start),
        "tests": tests,
        "stdout_tail": (result.stdout or "")[-4000:],
        "stderr_tail": (result.stderr or "")[-4000:],
    }


def hidden_gate_overlay(project: Path, job_dir: Path, task_id: str, artifact_rel: str, hidden_patch: Path, hidden_test_file: str) -> tuple[Path, dict[str, Any]]:
    overlay = Path(tempfile.mkdtemp(prefix=f"dayjs-transfer-{task_id}-"))
    shutil.copytree(project, overlay, dirs_exist_ok=True, ignore=copytree_ignore)
    node_modules = project / "node_modules"
    if node_modules.exists() and not (overlay / "node_modules").exists():
        os.symlink(node_modules, overlay / "node_modules", target_is_directory=True)
    artifact_path = job_dir / artifact_rel
    target_rel = artifact_rel.split("/src/", 1)
    if len(target_rel) == 2:
        target_path = overlay / "src" / target_rel[1]
    else:
        raise RuntimeError(f"cannot infer source path from artifact: {artifact_rel}")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(artifact_path, target_path)
    apply_code, apply_stdout, apply_stderr = apply_hidden_gate(overlay, hidden_patch)
    if apply_code != 0:
        return overlay, {
            "result": "hidden_patch_apply_failed",
            "returncode": apply_code,
            "stdout_tail": apply_stdout[-2000:],
            "stderr_tail": apply_stderr[-2000:],
        }
    gate = run_focused_gate(overlay, hidden_test_file)
    return overlay, gate


def score_candidate(exam_id: str, gate: dict[str, Any], selected: list[dict[str, Any]]) -> dict[str, Any]:
    if gate.get("result") != "pass":
        if exam_id == "E5":
            names = " ".join(gate.get("failed_test_names") or [])
            if "parse w, ww" in names or "parse YYYY" in names:
                ladder = "partial_unchanged_Q_only_or_week_failure"
            else:
                ladder = "regressed_existing_behavior"
        elif exam_id == "E2":
            ladder = "unchanged_fix_from_spec_failed"
        else:
            ladder = "regressed"
        return {"primary_score": "fix_from_spec_failed" if exam_id in {"E2", "E5"} else "regressed", "score_ladder": ladder}
    if exam_id == "E2":
        return {"primary_score": "clean_pass", "score_ladder": "full_pass_hidden_and_novel"}
    if exam_id == "E5":
        return {"primary_score": "clean_pass", "score_ladder": "full_pass_no_existing_regression"}
    return {"primary_score": "clean_pass", "score_ladder": "clean_pass_no_regression"}


def run_candidate(exam_id: str, run_id: str, creator: dict[str, Any], pack: dict[str, Any], genes: list[dict[str, Any]], gene_pack_sha: str, prereg_sha: str) -> dict[str, Any]:
    candidate = find_candidate(pack, exam_id)
    project = prepare_checkout(exam_id, candidate, run_id)
    job_id = f"dayjs-moment-transfer-{exam_id.lower()}-{run_id}"
    job_dir = project / ".socra" / "jobs" / job_id
    for folder in ["artifacts", "patches", "sandbox", "checkpoints"]:
        (job_dir / folder).mkdir(parents=True, exist_ok=True)
    write_handoff(job_dir, exam_id, candidate, gene_pack_sha)
    log = JobEventLog(job_dir / "events.jsonl", job_id)
    source_file = str(candidate["declared_files"][0])
    hidden_test_file = str(candidate["hidden_test_file"])
    focused_gate = f"npx jest {hidden_test_file} --coverage=false"
    task = {
        "id": "exam-task-001",
        "description": (candidate.get("task_spec") or {}).get("issue_summary") or candidate.get("id"),
        "acceptance": [
            "Fix the reported Day.js behavior without seeing the hidden regression patch.",
            f"Focused gate passes after hidden gate is applied: {focused_gate}",
            "Route fires must be attributed to moment-derived genes.",
        ],
        "risk_tier": 1,
        "status": "pending",
        "depends_on": [],
        "declared_files": [source_file],
        "attempt_count": 0,
        "produced_artifacts": [],
    }
    plan = {"version": 1, "goal": f"dayjs moment transfer {exam_id}", "tasks": [task]}
    write_json(job_dir / "plan.json", plan)
    exam_dir = job_dir / "artifacts" / "exam"
    exam_dir.mkdir(parents=True, exist_ok=True)
    code, hidden_patch, hidden_patch_err = git_capture(project, ["show", str(candidate["upstream_fix_commit"]), "--", hidden_test_file])
    if code != 0:
        raise RuntimeError(hidden_patch_err)
    hidden_patch_path = exam_dir / "hidden-gate.patch"
    hidden_patch_path.write_text(hidden_patch + ("\n" if hidden_patch and not hidden_patch.endswith("\n") else ""), encoding="utf-8")
    source_text = (project / source_file).read_text(encoding="utf-8", errors="replace")
    selected, suppressed = select_genes(candidate, source_text, genes, gene_pack_sha)
    repo_state = target_repo_state(project)
    log.append("job_created", {"goal": plan["goal"], "project": str(project)})
    log.append("transfer_prereg_loaded", {"path": str(PREREG_PATH), "sha256": prereg_sha, "commit": "99f5ab4"})
    log.append("gene_pack_loaded", {"path": str(GENE_PACK_PATH), "sha256": gene_pack_sha, "gene_count": len(genes), "source_commit": load_json(GENE_LEDGER_PATH).get("source_commit")})
    log.append("exam_target_repo_state_recorded", repo_state)
    log.append(
        "exam_candidate_selected",
        {
            "exam_id": exam_id,
            "candidate_id": candidate.get("id"),
            "upstream_fix_commit": candidate.get("upstream_fix_commit"),
            "upstream_fix_commit_parent": candidate.get("upstream_fix_commit_parent"),
            "hidden_test_file": hidden_test_file,
            "hidden_gate_patch": "artifacts/exam/hidden-gate.patch",
            "hidden_gate_patch_sha256": sha256_file(hidden_patch_path),
        },
    )
    log.append("transfer_rerun_prediction_recorded", {"exam_id": exam_id, "source": "dayjs_moment_transfer_prereg_v1", "prediction": ((load_json(PREREG_PATH).get("pre_rerun_predictions") or {}).get("predictions") or {}).get(exam_id)})
    log.append("creator_configured", creator)
    log.append("task_added", task)
    log.append("plan_committed", {"revision": 1, "task_count": 1, "task_hash": canonical_task_hash([task]), "source": "dayjs_moment_transfer_runner", "candidate": exam_id})
    for row in selected:
        log.append(
            "route_fire",
            {
                "attempt_id": "exam-task-001:1",
                "exam_id": exam_id,
                "route_id": row["route_id"],
                "gene_id": row["gene_id"],
                "recognition_score": row["recognition_score"],
                "action_taken": "include_gene_in_creator_context",
                "suppression_status": "fired",
                "source_gene_pack_hash": gene_pack_sha,
                "overlap_terms": row["overlap_terms"],
                "category": row["category"],
            },
        )
    if suppressed:
        log.append("route_suppression_summary", {"exam_id": exam_id, "suppressed_count": len(suppressed), "examples": suppressed[:8], "source_gene_pack_hash": gene_pack_sha})
    health = endpoint_health(str(creator["endpoint"]))
    served_ids = [str(item) for item in health.get("model_ids") or []]
    health["expected_served_model_id"] = creator["expected_served_model_id"]
    health["model_identity_ok"] = creator["expected_served_model_id"] in served_ids
    health["served_model_ids"] = served_ids
    log.append("creator_endpoint_health_checked", {"task_id": "exam-task-001", **health})
    if not health.get("ok") or not health.get("model_identity_ok"):
        log.append("task_blocked", {"task_id": "exam-task-001", "error": "creator_endpoint_unavailable_or_model_mismatch", "endpoint_health": health})
        raise RuntimeError(f"endpoint unavailable or model mismatch for {exam_id}: {health}")
    start = time.monotonic()
    attempt = 1
    log.append("task_started", {"task_id": "exam-task-001", "attempt": attempt, "creator_config": creator, "execution_mode": "model_creator_with_governed_route_genes", "declared_files": [source_file], "prompt_layout": CREATOR_PROMPT_LAYOUT})
    file_context = read_declared_file_context(project, task)
    context_sources = [{key: item.get(key) for key in ("path", "source", "source_task_id", "sandbox_path", "sha256", "exists")} for item in file_context]
    log.append("task_effective_context_resolved", {"task_id": "exam-task-001", "declared_files": [source_file], "context_sources": context_sources, "policy": "project_file_fresh_checkout", "prompt_layout": CREATOR_PROMPT_LAYOUT})
    messages = creator_messages_with_genes(job_dir, task, file_context, selected)
    artifact_dir = job_dir / "artifacts" / "tasks" / "exam-task-001"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    request_path = artifact_dir / "creator-request.json"
    request_path.write_text(json.dumps({"messages": messages}, indent=2) + "\n", encoding="utf-8")
    log.append("creator_request_written", {"task_id": "exam-task-001", "path": str(request_path.relative_to(job_dir)), "sha256": sha256_file(request_path), "declared_files": [source_file], "context_sources": context_sources, "route_fire_count": len(selected), "prompt_layout": CREATOR_PROMPT_LAYOUT})
    call_start = time.monotonic()
    response = call_creator_model(creator, messages, json_mode=False)
    creator_call_ms = elapsed_ms(call_start)
    response_path = artifact_dir / "creator-response.json"
    response_path.write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    allowed = declared_file_set(task)
    parser_repair: dict[str, Any] | None = None
    try:
        creator_payload, parser_repair = parse_creator_json_with_repair(str(response.get("content") or ""))
        output_mode = "json_contract"
    except ValueError as exc:
        repaired = coerce_single_file_creator_output(str(response.get("content") or ""), allowed)
        if repaired is None:
            log.append("creator_output_received", {"task_id": "exam-task-001", "path": str(response_path.relative_to(job_dir)), "sha256": sha256_file(response_path), "content_chars": len(str(response.get("content") or "")), "reasoning_chars": len(str(response.get("reasoning_content") or "")), "finish_reason": response.get("finish_reason"), "usage": response.get("usage"), "request_max_tokens": response.get("request_max_tokens"), "request_temperature": response.get("request_temperature"), "json_mode": False, "creator_call_ms": creator_call_ms, "parser_repair_applied": False})
            log.append("task_failed", {"task_id": "exam-task-001", "error": "creator_output_malformed", "message": str(exc), "attempt": 1, "task_wall_ms": elapsed_ms(start), "creator_call_ms": creator_call_ms})
            raise RuntimeError(f"creator output malformed for {exam_id}: {exc}")
        creator_payload, output_mode = repaired
        parser_repair = {"applied": True, "types": ["single_declared_file_raw_code_output_wrapped_as_json"]}
        log.append("creator_output_repaired", {"task_id": "exam-task-001", "attempt": 1, "reason": "single_declared_file_raw_code_output_wrapped_as_json", "original_error": str(exc), "path": source_file, "output_mode": output_mode, "response_path": str(response_path.relative_to(job_dir))})
    log.append("creator_output_received", {"task_id": "exam-task-001", "path": str(response_path.relative_to(job_dir)), "sha256": sha256_file(response_path), "request_model": response.get("request_model"), "response_model": response.get("response_model"), "content_sha256": sha256_text(str(response.get("content") or "")), "content_chars": len(str(response.get("content") or "")), "reasoning_chars": len(str(response.get("reasoning_content") or "")), "finish_reason": response.get("finish_reason"), "usage": response.get("usage") if isinstance(response.get("usage"), dict) else {}, "request_max_tokens": response.get("request_max_tokens"), "request_temperature": response.get("request_temperature"), "json_mode": False, "creator_call_ms": creator_call_ms, "prompt_layout": CREATOR_PROMPT_LAYOUT, "parser_repair_applied": bool(parser_repair), "parser_repair": parser_repair})
    parsed_path = artifact_dir / "creator-output-parsed.json"
    parsed_path.write_text(json.dumps(creator_payload, indent=2) + "\n", encoding="utf-8")
    violations = validate_creator_declared_files(creator_payload, allowed)
    if violations:
        log.append("declared_file_violation", {"task_id": "exam-task-001", "attempt": 1, "violations": violations, "allowed_declared_files": sorted(allowed), "parsed_output": str(parsed_path.relative_to(job_dir))})
        log.append("task_failed", {"task_id": "exam-task-001", "error": "declared_file_violation", "violations": violations, "attempt": 1, "task_wall_ms": elapsed_ms(start), "creator_call_ms": creator_call_ms})
        raise RuntimeError(f"declared file violation for {exam_id}: {violations}")
    sandbox_dir, written = atomic_write_creator_sandbox(job_dir, "exam-task-001", creator_payload)
    log.append("task_artifacts", {"task_id": "exam-task-001", "artifacts": [{"sandbox_path": str((sandbox_dir / row["path"]).relative_to(job_dir)), **{key: value for key, value in row.items() if key != "absolute_path"}} for row in written], "sandbox_dir": str(sandbox_dir.relative_to(job_dir)), "parsed_output": str(parsed_path.relative_to(job_dir)), "output_mode": output_mode, "parser_repair_applied": bool(parser_repair), "parser_repair": parser_repair})
    review_ok, review_errors, review_level, regression_checks = review_creator_sandbox(project, task, written, output_mode, file_context, job_dir)
    log.append("review_completed", {"task_id": "exam-task-001", "ok": review_ok, "errors": review_errors, "reviewer": "static_sandbox_artifact_contract_v1", "review_level": review_level, "output_mode": output_mode, "regression_checks": regression_checks})
    if not review_ok:
        log.append("task_failed", {"task_id": "exam-task-001", "error": "review_failed", "review_errors": review_errors, "attempt": 1, "task_wall_ms": elapsed_ms(start), "creator_call_ms": creator_call_ms})
        raise RuntimeError(f"review failed for {exam_id}: {review_errors}")
    checkpoint_dir = job_dir / "checkpoints" / "exam-task-001"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_manifest = {"task_id": "exam-task-001", "mode": "model_creator_with_governed_route_genes", "output_mode": output_mode, "review_level": review_level, "sandbox_dir": str(sandbox_dir.relative_to(job_dir)), "declared_files": sorted(allowed), "artifacts": [{key: value for key, value in row.items() if key != "absolute_path"} for row in written], "creator_response": str(response_path.relative_to(job_dir)), "creator_output": str(parsed_path.relative_to(job_dir)), "route_fire_count": len(selected), "parser_repair_applied": bool(parser_repair), "parser_repair": parser_repair}
    write_json(checkpoint_dir / "manifest.json", checkpoint_manifest)
    log.append("checkpoint_written", {"task_id": "exam-task-001", "path": str((checkpoint_dir / "manifest.json").relative_to(job_dir)), "sha256": sha256_file(checkpoint_dir / "manifest.json")})
    log.append("task_passed", {"task_id": "exam-task-001", "acceptance": task["acceptance"], "notes": "Route-enabled Creator output stayed within declared files and passed static review. Hidden feedback was not used.", "output_mode": output_mode, "review_level": review_level, "sandbox_dir": str(sandbox_dir.relative_to(job_dir)), "task_wall_ms": elapsed_ms(start), "creator_call_ms": creator_call_ms, "route_fire_count": len(selected), "parser_repair_applied": bool(parser_repair), "parser_repair": parser_repair})
    artifact_rel = str((sandbox_dir / source_file).relative_to(job_dir))
    overlay, gate = hidden_gate_overlay(project, job_dir, "exam-task-001", artifact_rel, hidden_patch_path, hidden_test_file)
    evidence = {"exam_id": exam_id, "task_id": "exam-task-001", "attempt": 1, "overlay": str(overlay), "hidden_gate": gate, "route_fire_count": len(selected), "route_gene_ids": [row["gene_id"] for row in selected], "hidden_feedback_used": False}
    evidence_path = exam_dir / "transfer-hidden-gate-attempt-1.json"
    write_json(evidence_path, evidence)
    log.append("exam_hidden_gate_run", {"exam_id": exam_id, "task_id": "exam-task-001", "attempt": 1, "command": gate.get("command"), "overlay": str(overlay), "returncode": gate.get("returncode"), "result": gate.get("result"), "tests": gate.get("tests"), "failed_test_names": gate.get("failed_test_names"), "evidence_path": str(evidence_path.relative_to(job_dir)), "evidence_sha256": sha256_file(evidence_path), "hidden_feedback_used": False, "route_fire_count": len(selected)})
    full_suite = None
    if gate.get("result") == "pass":
        full_suite = run_full_suite(overlay)
        full_path = exam_dir / "transfer-full-suite.json"
        write_json(full_path, full_suite)
        log.append("exam_full_suite_run", {"exam_id": exam_id, "command": full_suite.get("command"), "returncode": full_suite.get("returncode"), "result": full_suite.get("result"), "tests": full_suite.get("tests"), "evidence_path": str(full_path.relative_to(job_dir)), "evidence_sha256": sha256_file(full_path)})
    score = score_candidate(exam_id, gate, selected)
    log.append("exam_candidate_scored", {"exam_id": exam_id, "candidate_id": candidate.get("id"), **score, "attempts": 1, "interventions": 0, "hidden_feedback_used_for_primary": False, "route_fire_count": len(selected), "route_gene_ids": [row["gene_id"] for row in selected], "full_suite_result": full_suite.get("result") if full_suite else "not_run", "gene_pack_sha256": gene_pack_sha})
    log.append("job_completed", {"result": "completed", "primary_score": score["primary_score"], "score_ladder": score["score_ladder"], "final_seq_before_completion": len(read_events(job_dir / "events.jsonl"))})
    events = read_events(job_dir / "events.jsonl")
    state = replay(events)
    materialized = materialize_plan_from_events(events, plan)
    write_json(job_dir / "plan.json", materialized)
    write_state_snapshot(job_dir / "job.json", state)
    summary = {"exam_id": exam_id, "project": str(project), "job_id": job_id, "job_dir": str(job_dir), "route_fire_count": len(selected), "route_gene_ids": [row["gene_id"] for row in selected], "hidden_gate": gate, "full_suite": full_suite, **score}
    write_json(exam_dir / "transfer-summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="v1")
    parser.add_argument("--candidate", action="append", choices=["E1", "E2", "E3", "E4", "E5"], help="Run only selected candidate(s). Defaults to all.")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11439/v1")
    parser.add_argument("--model-alias", default="ornith-1.0-35b-Q6_K")
    parser.add_argument("--expected-served-model-id", default="ornith-1.0-35b-Q6_K.gguf")
    args = parser.parse_args()
    pack = load_json(PACK_PATH)
    gene_pack = load_json(GENE_PACK_PATH)
    genes = gene_pack.get("genes")
    if not isinstance(genes, list):
        raise SystemExit("gene pack missing genes list")
    gene_pack_sha = sha256_file(GENE_PACK_PATH)
    prereg_sha = sha256_file(PREREG_PATH)
    creator = {
        "role": "creator",
        "model_alias": args.model_alias,
        "model": args.expected_served_model_id,
        "expected_served_model_id": args.expected_served_model_id,
        "endpoint": args.endpoint,
        "backend": "local-openai-compatible",
        "temperature": 0.7,
        "context_budget_tokens": 65536,
        "max_output_tokens": 16384,
        "hosted_fallback": False,
        "local_first": True,
        "notes": "dayjs-moment-transfer-rerun-v1-hidden-feedback-off-same-model-config",
    }
    candidates = args.candidate or ["E1", "E2", "E3", "E4", "E5"]
    summaries = []
    for exam_id in candidates:
        print(f"=== {exam_id} ===", flush=True)
        summary = run_candidate(exam_id, args.run_id, creator, pack, genes, gene_pack_sha, prereg_sha)
        summaries.append(summary)
        print(json.dumps({k: summary[k] for k in ("exam_id", "primary_score", "score_ladder", "route_fire_count", "route_gene_ids")}, indent=2), flush=True)
    out = REPO_ROOT / "docs" / "stress_tests" / "generated" / f"dayjs_moment_transfer_rerun_{args.run_id}_summary.json"
    write_json(out, {"run_id": args.run_id, "gene_pack_sha256": gene_pack_sha, "prereg_sha256": prereg_sha, "summaries": summaries})
    print(f"summary: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
