#!/usr/bin/env python3
"""Run the sealed exact-recurrence census against public GitHub issue evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/preregistrations/wydcode_exact_recurrence_candidate_manifest_v1.json"
COMPILER = ROOT / "scripts/compile_exact_recurrence_keys.py"
WINDOW = "2021-01-01..2025-12-31"
PRODUCTION_EXTENSIONS = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
EXCLUDED_PATH_PARTS = ("test", "tests", "__tests__", "spec", "fixture", "docs", "example")
STACK_RE = re.compile(
    r"\bat\s+([A-Za-z_$][A-Za-z0-9_$.#:\-/]*)\s+\(([^()\s]+\.(?:[cm]?[jt]sx?))(?::\d+){1,2}\)",
    re.I,
)
ERROR_RE = re.compile(r"\b([A-Za-z]+(?:Error|Exception)|AssertionError)\b")
RELATION_PATTERNS = [
    re.compile(r"\b(expected?\s+.+?\s+to\s+(?:equal|be|contain|match|include|preserve|remain)[^\n]*)", re.I),
    re.compile(r"\b(assert(?:ion)?\s+failed[^\n]*)", re.I),
]


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def gh_json(endpoint: str, fields: dict[str, str] | None = None, accept: str | None = None) -> object:
    command = ["gh", "api", "-X", "GET", endpoint]
    if accept:
        command.extend(["-H", f"Accept: {accept}"])
    for key, value in (fields or {}).items():
        command.extend(["-f", f"{key}={value}"])
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def is_production_path(path: str) -> bool:
    lowered = path.lower().replace("\\", "/")
    if not lowered.endswith(PRODUCTION_EXTENSIONS):
        return False
    parts = set(filter(None, lowered.split("/")))
    return not any(part in parts for part in EXCLUDED_PATH_PARTS)


def normalize_relation(text: str) -> str:
    text = re.sub(r"0x[0-9a-f]+", "<address>", text, flags=re.I)
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "<number>", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text[:240]


def evidence_from_issue(issue: dict[str, object]) -> tuple[dict[str, object] | None, str]:
    body = str(issue.get("body") or "")
    title = str(issue.get("title") or "")
    combined = f"{title}\n{body}"
    frames = []
    for symbol, path in STACK_RE.findall(combined):
        clean_path = re.sub(r":\d+(?::\d+)?$", "", path.replace("\\", "/"))
        if is_production_path(clean_path):
            frames.append((symbol, clean_path))
    frames = sorted(set(frames))
    if len(frames) != 1:
        return None, f"production_stack_frame_count:{len(frames)}"

    errors = sorted(set(match.group(1) for match in ERROR_RE.finditer(combined)))
    if len(errors) != 1:
        return None, f"error_class_count:{len(errors)}"

    relations = []
    for pattern in RELATION_PATTERNS:
        relations.extend(normalize_relation(match.group(1)) for match in pattern.finditer(combined))
    relations = sorted(set(filter(None, relations)))
    if len(relations) != 1:
        return None, f"expected_relation_count:{len(relations)}"

    symbol, path = frames[0]
    return {
        "owning_path": path,
        "owning_symbol_or_api": symbol,
        "invariant": {
            "error_or_assertion_class": errors[0],
            "operation": symbol,
            "expected_relation": relations[0],
        },
    }, "assignable_pre_lineage"


def merged_lineage(repo: str, issue_number: int) -> tuple[dict[str, str] | None, str]:
    events = gh_json(
        f"repos/{repo}/issues/{issue_number}/timeline",
        {"per_page": "100"},
        "application/vnd.github+json",
    )
    prs = []
    for event in events if isinstance(events, list) else []:
        if event.get("event") != "cross-referenced":
            continue
        source_issue = ((event.get("source") or {}).get("issue") or {})
        pull = source_issue.get("pull_request") or {}
        url = str(pull.get("url") or "")
        match = re.search(r"/repos/([^/]+/[^/]+)/pulls/(\d+)$", url)
        if match and match.group(1).lower() == repo.lower():
            prs.append(int(match.group(2)))
    prs = sorted(set(prs))
    merged = []
    for number in prs:
        pr = gh_json(f"repos/{repo}/pulls/{number}")
        if pr.get("merged_at") and pr.get("merge_commit_sha"):
            merged.append(pr)
    if len(merged) != 1:
        return None, f"merged_fix_pr_count:{len(merged)}"

    fixed = str(merged[0]["merge_commit_sha"])
    commit = gh_json(f"repos/{repo}/commits/{fixed}")
    parents = commit.get("parents") or []
    if not parents:
        return None, "merge_commit_parent_missing"
    return {
        "fix_pr": str(merged[0]["number"]),
        "pre_fix_commit": str(parents[0]["sha"]),
        "fixed_commit": fixed,
    }, "lineage_valid"


def search_issues(repo: str, maximum: int) -> list[dict[str, object]]:
    items = []
    for page in range(1, 6):
        payload = gh_json(
            "search/issues",
            {
                "q": f"repo:{repo} is:issue is:closed label:bug created:{WINDOW}",
                "sort": "created",
                "order": "asc",
                "per_page": "100",
                "page": str(page),
            },
        )
        batch = payload.get("items") or []
        items.extend(batch)
        if len(batch) < 100 or len(items) >= maximum:
            break
    return items[:maximum]


def run_position(position: int, output_root: Path) -> Path:
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    entry = next(row for row in manifest["repositories"] if row["position"] == position)
    repo = entry["full_name"]
    slug = repo.replace("/", "-")
    output = output_root / f"position-{position:02d}-{slug}"
    output.mkdir(parents=True, exist_ok=False)

    issues = search_issues(repo, 500)
    raw_bytes = (canonical(issues) + "\n").encode("ascii")
    (output / "issues.raw.json").write_bytes(raw_bytes)

    cards = []
    exclusions = Counter()
    for issue in issues:
        evidence, reason = evidence_from_issue(issue)
        if evidence is None:
            exclusions[reason] += 1
            continue
        lineage, lineage_reason = merged_lineage(repo, int(issue["number"]))
        if lineage is None:
            exclusions[lineage_reason] += 1
            continue
        cards.append(
            {
                "card_id": f"{repo}#{issue['number']}",
                "repository_identity": f"github.com/{repo}",
                **evidence,
                **lineage,
                "issue_created_at": issue["created_at"],
                "issue_url": issue["html_url"],
            }
        )

    cards.sort(key=lambda row: (row["issue_created_at"], row["card_id"]))
    cards_text = "".join(canonical(card) + "\n" for card in cards)
    cards_file = output / "cards.jsonl"
    cards_file.write_text(cards_text, encoding="ascii", newline="\n")
    compiled_file = output / "compiled.json"
    subprocess.run(
        [sys.executable, str(COMPILER), "--input", str(cards_file), "--output", str(compiled_file)],
        check=True,
    )
    compiled = json.loads(compiled_file.read_text(encoding="ascii"))
    keys = Counter(
        row["recurrence_key_sha256"] for row in compiled["rows"] if row.get("status") == "assignable"
    )
    by_path_symbol = defaultdict(set)
    for row in compiled["rows"]:
        if row.get("status") != "assignable":
            continue
        key = row["recurrence_key"]
        pair = (
            key["repository_relative_owning_production_path"],
            key["owning_production_symbol_or_exported_api"],
        )
        invariant = canonical(key["normalized_violated_invariant_signature"])
        by_path_symbol[pair].add(invariant)
    hard_negative_capacity = sum(len(values) - 1 for values in by_path_symbol.values() if len(values) > 1)
    distribution = Counter(keys.values())
    eligible = sum(count >= 4 for count in keys.values())
    summary = {
        "schema_version": 1,
        "seal_commit": "98b0e06",
        "manifest_sha256": sha256_bytes(manifest_bytes),
        "compiler_sha256": sha256_bytes(COMPILER.read_bytes()),
        "position": position,
        "repository": repo,
        "issues_admitted_by_search": len(issues),
        "cards_assignable_pre_compiler": len(cards),
        "cards_unassignable_before_compiler": len(issues) - len(cards),
        "exclusion_reasons": dict(sorted(exclusions.items())),
        "compiled_assignable": compiled["assignable"],
        "compiled_unassignable": compiled["unassignable"],
        "unique_exact_keys": len(keys),
        "singleton_keys": distribution.get(1, 0),
        "keys_with_two": distribution.get(2, 0),
        "keys_with_three": distribution.get(3, 0),
        "keys_with_four_or_more": eligible,
        "potential_hard_negative_count": hard_negative_capacity,
        "eligible": eligible >= 4 and hard_negative_capacity >= 5,
        "raw_issues_sha256": sha256_bytes(raw_bytes),
        "cards_sha256": sha256_bytes(cards_text.encode("ascii")),
        "compiled_sha256": sha256_bytes(compiled_file.read_bytes()),
    }
    (output / "summary.json").write_text(canonical(summary) + "\n", encoding="ascii", newline="\n")
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--position", type=int, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    path = run_position(args.position, args.output_root)
    print(path / "summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
