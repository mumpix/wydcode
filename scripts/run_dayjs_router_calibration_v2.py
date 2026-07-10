#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs" / "stress_tests" / "generated" / "dayjs_moment_transfer_v2"
GENE_PACK = ROOT / "docs" / "stress_tests" / "generated" / "moment_gene_pack_blind_v1.json"
CAL_SET = BASE / "calibration_set_v1.json"
CAL_LABELS = BASE / "calibration_labels_v1.json"
PROMPT = BASE / "router_prompt_v1.md"
SCHEMA = BASE / "router_output_schema_v1.json"
GRAMMAR = BASE / "router_score_batch_grammar_v1.gbnf"
OUT_LEDGER = BASE / "calibration_router_scores_v1.jsonl"
OUT_DISTRIBUTION = BASE / "calibration_score_distribution_v1.json"
OUT_THRESHOLD = BASE / "calibration_threshold_v1.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def compact_hash(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def gene_view(gene: dict[str, Any]) -> dict[str, Any]:
    return {
        "gene_id": gene["gene_id"],
        "behavioral_pattern": gene.get("behavioral_pattern", ""),
        "recognition_rule": gene.get("recognition_rule", ""),
        "recommended_action": gene.get("recommended_action", ""),
        "nonmatching_suppression_rule": gene.get("nonmatching_suppression_rule", ""),
    }


def build_messages(prompt: str, task: dict[str, Any], genes: list[dict[str, Any]]) -> list[dict[str, str]]:
    visible = task["visible_task"]
    user = {
        "task_id": task["task_id"],
        "task": {
            "title": visible["title"],
            "issue_summary": visible["issue_summary"],
            "declared_files": visible.get("declared_files", []),
        },
        "genes": [gene_view(gene) for gene in genes],
    }
    return [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(user, indent=2)},
    ]


def post_chat(endpoint: str, model: str, messages: list[dict[str, str]], max_tokens: int) -> dict[str, Any]:
    url = endpoint.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=900) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def validate_scores(parsed: Any, batch_genes: list[dict[str, Any]]) -> tuple[bool, str, list[dict[str, Any]]]:
    expected = [gene["gene_id"] for gene in batch_genes]
    expected_set = set(expected)
    if not isinstance(parsed, dict) or not isinstance(parsed.get("scores"), list):
        return False, "missing_scores_array", []
    rows = parsed["scores"]
    if len(rows) != len(expected):
        return False, "wrong_score_count", []
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            return False, "score_row_not_object", []
        gid = row.get("gene_id")
        if gid not in expected_set or gid in seen:
            return False, "gene_id_mismatch_or_duplicate", []
        seen.add(gid)
        score = row.get("relevance_score")
        reason = row.get("reason")
        fire = row.get("fire")
        if not isinstance(score, (int, float)) or not math.isfinite(float(score)):
            return False, "invalid_score", []
        if float(score) < 0 or float(score) > 1:
            return False, "score_out_of_range", []
        if not isinstance(reason, str) or len(reason) > 200:
            return False, "invalid_reason", []
        if not isinstance(fire, bool):
            return False, "invalid_fire", []
        out.append(
            {
                "gene_id": gid,
                "relevance_score": float(score),
                "reason": reason,
                "model_fire": fire,
            }
        )
    if seen != expected_set:
        return False, "missing_gene_score", []
    out.sort(key=lambda row: expected.index(row["gene_id"]))
    return True, "ok", out


def metrics_for_threshold(
    scores_by_task: dict[str, list[dict[str, Any]]],
    labels_by_task: dict[str, dict[str, Any]],
    threshold: float,
) -> dict[str, Any]:
    tp = fp = fn = 0
    null_total = null_with_fire = 0
    positive_task_count = 0
    true_positive_fire_counts: list[int] = []
    for task_id, rows in scores_by_task.items():
        label = labels_by_task[task_id]
        relevant = set(label["relevant_gene_ids"])
        fired = {row["gene_id"] for row in rows if row["relevance_score"] >= threshold}
        if label["label_type"] == "null":
            null_total += 1
            if fired:
                null_with_fire += 1
            fp += len(fired)
            continue
        positive_task_count += 1
        tp_here = len(fired & relevant)
        true_positive_fire_counts.append(tp_here)
        tp += tp_here
        fp += len(fired - relevant)
        fn += len(relevant - fired)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    null_spurious_fire_rate = null_with_fire / null_total if null_total else 0.0
    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall_positive_tasks_only": recall,
        "null_tasks": null_total,
        "null_tasks_with_fire": null_with_fire,
        "null_spurious_fire_rate": null_spurious_fire_rate,
        "positive_task_count": positive_task_count,
        "true_positive_fire_counts": true_positive_fire_counts,
        "satisfies_rule_A": precision >= 0.80 and recall >= 0.60 and null_spurious_fire_rate <= 0.10,
    }


def percentile_ceil(values: list[int], percentile: float) -> int:
    if not values:
        return 1
    ordered = sorted(values)
    index = math.ceil(percentile * len(ordered)) - 1
    index = min(max(index, 0), len(ordered) - 1)
    return int(math.ceil(ordered[index]))


def derive_threshold(scores_by_task: dict[str, list[dict[str, Any]]], labels: list[dict[str, Any]]) -> dict[str, Any]:
    labels_by_task = {row["task_id"]: row for row in labels}
    candidates = sorted(
        {0.0, 1.0}
        | {round(float(row["relevance_score"]), 6) for rows in scores_by_task.values() for row in rows}
    )
    rows = [metrics_for_threshold(scores_by_task, labels_by_task, threshold) for threshold in candidates]
    satisfying = [row for row in rows if row["satisfies_rule_A"]]
    if not satisfying:
        return {
            "status": "calibration_failed_no_threshold_satisfies_rule_A",
            "threshold_T": None,
            "max_fired_N": None,
            "rule_A_rows": rows,
        }
    chosen = satisfying[0]
    same_threshold = [row for row in satisfying if row["threshold"] == chosen["threshold"]]
    if same_threshold:
        chosen = same_threshold[-1]
    n = percentile_ceil(chosen["true_positive_fire_counts"], 0.90)
    n = max(1, min(4, n))
    return {
        "status": "calibrated",
        "threshold_T": chosen["threshold"],
        "max_fired_N": n,
        "chosen_rule_A_row": chosen,
        "rule_A_rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", default="http://127.0.0.1:11439/v1")
    parser.add_argument("--model", default="ornith-1.0-35b-Q6_K")
    parser.add_argument("--max-tokens", type=int, default=2048)
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()

    cal = load_json(CAL_SET)
    labels_artifact = load_json(CAL_LABELS)
    gene_pack = load_json(GENE_PACK)
    prompt = PROMPT.read_text(encoding="utf-8")
    genes = gene_pack["genes"]
    labels = labels_artifact["labels"]

    if args.batch_size != 8:
        raise SystemExit("batch size is preregistered at 8")

    manifest = {
        "artifact_id": "dayjs_moment_transfer_v2_calibration_router_scores_v1",
        "created_unix": time.time(),
        "endpoint": args.endpoint,
        "model": args.model,
        "batch_size": args.batch_size,
        "max_tokens": args.max_tokens,
        "calibration_set_sha256": sha256_file(CAL_SET),
        "calibration_labels_sha256": sha256_file(CAL_LABELS),
        "gene_pack_sha256": sha256_file(GENE_PACK),
        "router_prompt_sha256": sha256_file(PROMPT),
        "router_schema_sha256": sha256_file(SCHEMA),
        "router_grammar_sha256": sha256_file(GRAMMAR),
    }

    ledger_rows: list[dict[str, Any]] = [{"event": "calibration_scoring_manifest", **manifest}]
    scores_by_task: dict[str, list[dict[str, Any]]] = {task["task_id"]: [] for task in cal["tasks"]}
    batch_index = 0
    for task in cal["tasks"]:
        for start in range(0, len(genes), args.batch_size):
            batch_index += 1
            batch = genes[start : start + args.batch_size]
            gene_ids = [gene["gene_id"] for gene in batch]
            messages = build_messages(prompt, task, batch)
            request_hash = compact_hash({"messages": messages, "model": args.model, "max_tokens": args.max_tokens})
            row_base = {
                "event": "router_score_batch",
                "batch_index": batch_index,
                "task_id": task["task_id"],
                "gene_ids": gene_ids,
                "request_hash": request_hash,
            }
            try:
                response = post_chat(args.endpoint, args.model, messages, args.max_tokens)
                choice = (response.get("choices") or [{}])[0]
                finish_reason = choice.get("finish_reason")
                content = ((choice.get("message") or {}).get("content") or "")
                response_hash = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()
                if finish_reason == "length":
                    ledger_rows.append({
                        **row_base,
                        "status": "router_batch_abstained",
                        "abstain_reason": "finish_reason_length",
                        "finish_reason": finish_reason,
                        "response_hash": response_hash,
                        "raw_content": content,
                    })
                    for gid in gene_ids:
                        scores_by_task[task["task_id"]].append({"gene_id": gid, "relevance_score": 0.0, "reason": "batch_abstained_length", "model_fire": False})
                    continue
                parsed = json.loads(content)
                ok, reason, scores = validate_scores(parsed, batch)
                if not ok:
                    ledger_rows.append({
                        **row_base,
                        "status": "router_batch_abstained",
                        "abstain_reason": reason,
                        "finish_reason": finish_reason,
                        "response_hash": response_hash,
                        "raw_content": content,
                    })
                    for gid in gene_ids:
                        scores_by_task[task["task_id"]].append({"gene_id": gid, "relevance_score": 0.0, "reason": f"batch_abstained_{reason}", "model_fire": False})
                    continue
                ledger_rows.append({
                    **row_base,
                    "status": "ok",
                    "finish_reason": finish_reason,
                    "response_hash": response_hash,
                    "scores": scores,
                    "usage": response.get("usage") if isinstance(response.get("usage"), dict) else {},
                })
                scores_by_task[task["task_id"]].extend(scores)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
                ledger_rows.append({
                    **row_base,
                    "status": "router_batch_abstained",
                    "abstain_reason": type(exc).__name__,
                    "error": str(exc)[:1000],
                })
                for gid in gene_ids:
                    scores_by_task[task["task_id"]].append({"gene_id": gid, "relevance_score": 0.0, "reason": "batch_abstained_exception", "model_fire": False})

    OUT_LEDGER.write_text("\n".join(json.dumps(row, sort_keys=True) for row in ledger_rows) + "\n", encoding="utf-8")

    label_by_task = {row["task_id"]: row for row in labels}
    distribution = {
        "artifact_id": "dayjs_moment_transfer_v2_calibration_score_distribution_v1",
        "manifest": manifest,
        "task_summaries": [],
        "scores_by_task": scores_by_task,
        "ledger_sha256": sha256_file(OUT_LEDGER),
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
    distribution["artifact_sha256"] = compact_hash({k: v for k, v in distribution.items() if k != "artifact_sha256"})
    OUT_DISTRIBUTION.write_text(json.dumps(distribution, indent=2) + "\n", encoding="utf-8")

    threshold = derive_threshold(scores_by_task, labels)
    threshold.update({
        "artifact_id": "dayjs_moment_transfer_v2_calibration_threshold_v1",
        "distribution_sha256": sha256_file(OUT_DISTRIBUTION),
        "ledger_sha256": sha256_file(OUT_LEDGER),
        "prereg_rule": "Rule A: precision>=0.80, recall>=0.60 on positive-label tasks only, null spurious fire rate<=0.10",
    })
    threshold["artifact_sha256"] = compact_hash({k: v for k, v in threshold.items() if k != "artifact_sha256"})
    OUT_THRESHOLD.write_text(json.dumps(threshold, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"distribution": str(OUT_DISTRIBUTION), "threshold": threshold}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
