from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from ..events import EventLog


SOURCE_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".swift", ".go", ".rs", ".java", ".kt", ".m", ".mm",
    ".css", ".scss", ".json", ".yaml", ".yml", ".toml",
}
SKIP_PARTS = {"node_modules", ".git", "dist", "build", ".next", "DerivedData", "__pycache__", "vendor"}


def family_for(path: Path, text: str) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix in {".tsx", ".jsx", ".swift"} and ("view" in name or "component" in text.lower() or "struct " in text):
        return "ui_component"
    if "route" in name or "/api/" in str(path).lower():
        return "api_or_route_handler"
    if suffix in {".json", ".yaml", ".yml", ".toml"}:
        return "config"
    if "test" in name or "spec" in name:
        return "test"
    return "source"


def shape_key(family: str, rel: str, text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("//")]
    skeleton = "\n".join(lines[:80])
    digest = hashlib.sha256((family + "\n" + skeleton).encode("utf-8", "ignore")).hexdigest()[:24]
    return f"fsm-{digest}"


def scan_main(args: Any) -> int:
    root = args.folder.resolve()
    events = EventLog(args.event_log)
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    source_count = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.suffix.lower() not in SOURCE_EXTS:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        source_count += 1
        rel = str(path.relative_to(root))
        family = family_for(path, text)
        key = shape_key(family, rel, text)
        groups[family].append({"path": rel, "shape_key": key, "bytes": len(text.encode("utf-8", "ignore"))})
    candidates = []
    for family, files in groups.items():
        if len(files) < 2:
            continue
        total_bytes = sum(item["bytes"] for item in files)
        candidates.append({
            "family": family,
            "file_count": len(files),
            "score_estimate": len(files) * 10 + min(total_bytes // 1024, 100),
            "evidence": "static_estimate",
            "shape_keys": sorted({item["shape_key"] for item in files})[:8],
            "samples": files[:8],
        })
    candidates.sort(key=lambda item: item["score_estimate"], reverse=True)
    payload = {
        "folder": str(root),
        "source_files": source_count,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    events.emit("scan_complete", folder=str(root), source_files=source_count, candidate_count=len(candidates))
    print(json.dumps({"source_files": source_count, "candidate_count": len(candidates), "out": str(args.out)}, indent=2))
    return 0
