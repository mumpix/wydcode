#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
V2_SCRIPT = ROOT / "scripts" / "run_dayjs_router_calibration_v2.py"
V2_BASE = ROOT / "docs" / "stress_tests" / "generated" / "dayjs_moment_transfer_v2"
V3_BASE = ROOT / "docs" / "stress_tests" / "generated" / "dayjs_moment_transfer_v3"
GENE_PACK = ROOT / "docs" / "stress_tests" / "generated" / "moment_gene_pack_blind_v1.json"
CAL_SET = V2_BASE / "calibration_set_v1.json"
CAL_LABELS = V2_BASE / "calibration_labels_v1.json"
PROMPT = V2_BASE / "router_prompt_v1.md"
SCHEMA = V2_BASE / "router_output_schema_v1.json"
GRAMMAR = V2_BASE / "router_score_batch_grammar_v1.gbnf"
OUT_LEDGER = V3_BASE / "calibration_router_scores_v1.jsonl"
OUT_DISTRIBUTION = V3_BASE / "calibration_score_distribution_v1.json"
OUT_THRESHOLD = V3_BASE / "calibration_threshold_v1.json"

EXPECTED_HASHES = {
    CAL_SET: "f697b655179e5651a5e692cd6cb6edbd0c13c17ece25655b718926ddfa80e8a7",
    CAL_LABELS: "b972acde58107fd216de45af1003d8090352aaaa5a5fcedf38bad415dd5c5d97",
    GENE_PACK: "d59f72c90208d18478d7e83e99b72f06a57c18b7013b767076d2c40ed359d212",
    PROMPT: "9f3d6770df0401a85525f5a0a56058c462660269a81a9acc8bdba237274fade1",
    SCHEMA: "2025f2158b8e1263a9d0b10f5144db2f96e05304586f116eadafe0d56f1fc6c1",
    GRAMMAR: "468cecab606374655ffd5c00b388590632df1898d5e455f47856007f36568c4f",
}


def load_v2_helpers() -> Any:
    spec = importlib.util.spec_from_file_location("dayjs_router_calibration_v2_frozen", V2_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load frozen helper module: {V2_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_frozen_inputs(v2: Any) -> None:
    mismatches = []
    for path, expected in EXPECTED_HASHES.items():
        actual = v2.sha256_file(path)
        if actual != expected:
            mismatches.append(f"{path}: expected {expected}, got {actual}")
    if mismatches:
        raise SystemExit("frozen input hash mismatch:\n" + "\n".join(mismatches))


def append_ledger(row: dict[str, Any]) -> None:
    with OUT_LEDGER.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def preflight_endpoint(endpoint: str, model: str) -> None:
    url = endpoint.rstrip("/") + "/models"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SystemExit(f"router endpoint preflight failed: {exc}") from exc
    served = {str(row.get("id")) for row in payload.get("data", []) if isinstance(row, dict)}
    if model not in served and f"{model}.gguf" not in served:
        raise SystemExit(f"router model preflight failed: requested {model!r}, served ids={sorted(served)!r}")


def read_resume_state() -> tuple[dict[int, dict[str, Any]], set[int]]:
    outcomes: dict[int, dict[str, Any]] = {}
    started: set[int] = set()
    if not OUT_LEDGER.exists():
        return outcomes, started
    for line in OUT_LEDGER.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        call_index = row.get("call_index")
        if row.get("event") == "router_score_request_started" and isinstance(call_index, int):
            started.add(call_index)
        if row.get("event") == "router_score_gene" and isinstance(call_index, int):
            if call_index in outcomes:
                raise SystemExit(f"duplicate outcome in resume ledger for call {call_index}")
            outcomes[call_index] = row
    return outcomes, started


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="http://127.0.0.1:23140/v1")
    parser.add_argument("--model", default="ornith-1.0-35b-Q6_K")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()

    v2 = load_v2_helpers()
    verify_frozen_inputs(v2)
    if args.verify_only:
        print(json.dumps({"status": "frozen_inputs_verified", "input_count": len(EXPECTED_HASHES)}))
        return 0
    preflight_endpoint(args.endpoint, args.model)
    if OUT_DISTRIBUTION.exists() or OUT_THRESHOLD.exists():
        raise SystemExit("v3 final output exists; refusing to overwrite sealed experiment artifacts")
    if OUT_LEDGER.exists() and not args.resume:
        raise SystemExit("v3 ledger exists; use --resume to continue without repeating completed calls")

    batch_size = 1
    max_tokens = 2048
    cal = v2.load_json(CAL_SET)
    labels_artifact = v2.load_json(CAL_LABELS)
    gene_pack = v2.load_json(GENE_PACK)
    prompt = PROMPT.read_text(encoding="utf-8")
    genes = gene_pack["genes"]
    labels = labels_artifact["labels"]
    expected_calls = len(cal["tasks"]) * len(genes)
    if expected_calls != 480:
        raise SystemExit(f"preregistered call count mismatch: expected 480, got {expected_calls}")

    V3_BASE.mkdir(parents=True, exist_ok=args.resume)
    manifest = {
        "artifact_id": "dayjs_moment_transfer_v3_calibration_router_scores_v1",
        "created_unix": time.time(),
        "endpoint": args.endpoint,
        "model": args.model,
        "batch_size": batch_size,
        "max_tokens": max_tokens,
        "expected_scoring_calls": expected_calls,
        "frozen_v2_helper_sha256": v2.sha256_file(V2_SCRIPT),
        "calibration_set_sha256": v2.sha256_file(CAL_SET),
        "calibration_labels_sha256": v2.sha256_file(CAL_LABELS),
        "gene_pack_sha256": v2.sha256_file(GENE_PACK),
        "router_prompt_sha256": v2.sha256_file(PROMPT),
        "router_schema_sha256": v2.sha256_file(SCHEMA),
        "router_grammar_sha256": v2.sha256_file(GRAMMAR),
    }
    scores_by_task: dict[str, list[dict[str, Any]]] = {task["task_id"]: [] for task in cal["tasks"]}
    prior_outcomes, prior_started = read_resume_state()
    if args.resume and not OUT_LEDGER.exists():
        raise SystemExit("cannot resume: v3 ledger does not exist")
    if not args.resume:
        append_ledger({"event": "calibration_scoring_manifest", **manifest})
    call_index = 0

    for task in cal["tasks"]:
        for gene in genes:
            call_index += 1
            batch = [gene]
            gene_id = gene["gene_id"]
            messages = v2.build_messages(prompt, task, batch)
            request_hash = v2.compact_hash({"messages": messages, "model": args.model, "max_tokens": max_tokens})
            row_base = {
                "event": "router_score_gene",
                "call_index": call_index,
                "task_id": task["task_id"],
                "gene_id": gene_id,
                "request_hash": request_hash,
            }
            if call_index in prior_outcomes:
                prior = prior_outcomes[call_index]
                if prior.get("task_id") != task["task_id"] or prior.get("gene_id") != gene_id or prior.get("request_hash") != request_hash:
                    raise SystemExit(f"resume ledger identity mismatch for call {call_index}")
                scores_by_task[task["task_id"]].append(prior["score"])
                continue
            if call_index in prior_started:
                score = {"gene_id": gene_id, "relevance_score": 0.0, "reason": "gene_abstained_interrupted_call", "model_fire": False}
                outcome = {**row_base, "status": "router_gene_abstained", "abstain_reason": "interrupted_after_request_before_outcome", "score": score}
                append_ledger(outcome)
                scores_by_task[task["task_id"]].append(score)
                continue
            append_ledger({"event": "router_score_request_started", "call_index": call_index, "task_id": task["task_id"], "gene_id": gene_id, "request_hash": request_hash})
            try:
                response = v2.post_chat(args.endpoint, args.model, messages, max_tokens)
                choice = (response.get("choices") or [{}])[0]
                finish_reason = choice.get("finish_reason")
                content = ((choice.get("message") or {}).get("content") or "")
                response_hash = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()
                if finish_reason == "length":
                    score = {"gene_id": gene_id, "relevance_score": 0.0, "reason": "gene_abstained_length", "model_fire": False}
                    outcome = {**row_base, "status": "router_gene_abstained", "abstain_reason": "finish_reason_length", "finish_reason": finish_reason, "response_hash": response_hash, "raw_content": content, "score": score}
                else:
                    parsed = json.loads(content)
                    ok, reason, scores = v2.validate_scores(parsed, batch)
                    if ok:
                        score = scores[0]
                        outcome = {**row_base, "status": "ok", "finish_reason": finish_reason, "response_hash": response_hash, "score": score, "usage": response.get("usage") if isinstance(response.get("usage"), dict) else {}}
                    else:
                        score = {"gene_id": gene_id, "relevance_score": 0.0, "reason": f"gene_abstained_{reason}", "model_fire": False}
                        outcome = {**row_base, "status": "router_gene_abstained", "abstain_reason": reason, "finish_reason": finish_reason, "response_hash": response_hash, "raw_content": content, "score": score}
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
                score = {"gene_id": gene_id, "relevance_score": 0.0, "reason": "gene_abstained_exception", "model_fire": False}
                outcome = {**row_base, "status": "router_gene_abstained", "abstain_reason": type(exc).__name__, "error": str(exc)[:1000], "score": score}
            append_ledger(outcome)
            scores_by_task[task["task_id"]].append(score)

    label_by_task = {row["task_id"]: row for row in labels}
    distribution = {
        "artifact_id": "dayjs_moment_transfer_v3_calibration_score_distribution_v1",
        "manifest": manifest,
        "task_summaries": [],
        "scores_by_task": scores_by_task,
        "ledger_sha256": v2.sha256_file(OUT_LEDGER),
    }
    for task_id, scores in scores_by_task.items():
        label = label_by_task[task_id]
        relevant = set(label["relevant_gene_ids"])
        distribution["task_summaries"].append({
            "task_id": task_id,
            "label_type": label["label_type"],
            "relevant_gene_ids": sorted(relevant),
            "relevant_scores": [row["relevance_score"] for row in scores if row["gene_id"] in relevant],
            "irrelevant_scores": [row["relevance_score"] for row in scores if row["gene_id"] not in relevant],
            "max_score": max((row["relevance_score"] for row in scores), default=0.0),
            "top_scores": sorted(scores, key=lambda row: (-row["relevance_score"], row["gene_id"]))[:8],
        })
    distribution["artifact_sha256"] = v2.compact_hash({k: value for k, value in distribution.items() if k != "artifact_sha256"})
    OUT_DISTRIBUTION.write_text(json.dumps(distribution, indent=2) + "\n", encoding="utf-8")

    threshold = v2.derive_threshold(scores_by_task, labels)
    threshold.update({
        "artifact_id": "dayjs_moment_transfer_v3_calibration_threshold_v1",
        "distribution_sha256": v2.sha256_file(OUT_DISTRIBUTION),
        "ledger_sha256": v2.sha256_file(OUT_LEDGER),
        "prereg_rule": "Rule A: precision>=0.80, recall>=0.60 on positive-label tasks only, null spurious fire rate<=0.10",
    })
    threshold["artifact_sha256"] = v2.compact_hash({k: value for k, value in threshold.items() if k != "artifact_sha256"})
    OUT_THRESHOLD.write_text(json.dumps(threshold, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"distribution": str(OUT_DISTRIBUTION), "threshold": threshold}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
