#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def card(entry: str) -> dict[str, object]:
    return {
        "approach": entry,
        "invariants_to_preserve": ["Preserve existing behavior outside the admission boundary."],
        "checks_to_run": ["Run focused checks and the complete repository suite."],
        "known_nonmatches": ["Do not change exact recurrence key matching."],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve()))

    from socra_harness.recurrence import validate_behavior_preference

    source_fragments = (
        "return value",
        "value = normalize(value)",
        "if value: return value",
        "const result = normalize(value);",
    )
    accepted: list[str] = []
    for fragment in source_fragments:
        try:
            validate_behavior_preference(card(fragment))
        except ValueError:
            continue
        accepted.append(fragment)
    assert not accepted, f"source-shaped behavior entries were accepted: {accepted!r}"

    prose = "Preserve the caller's value while normalizing only the validated boundary case."
    result = validate_behavior_preference(card(prose))
    assert result["approach"] == prose
    print("probe passed: source fragments rejected and behavior prose accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
