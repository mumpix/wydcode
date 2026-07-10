from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DAYJS_E3 = Path(
    os.environ.get("WYDCODE_DAYJS_E3", REPO_ROOT.parent / "exam-repos" / "dayjs-e3")
)
DAYJS_GOAL = (
    "Using the UpdateLocale plugin, updating a single value inside a nested locale value "
    "wipes out the siblings. Example: dayjs.updateLocale('de', { formats: { L: 'D.M.YYYY' } }) "
    "removes the other formats (LL, LLL, ...). Partial updates should deep-merge nested "
    "locale objects instead of replacing them."
)


def run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, text=True, capture_output=True, check=False)


def require_ok(result: subprocess.CompletedProcess[str], label: str) -> None:
    if result.returncode != 0:
        print(result.stdout, file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        raise SystemExit(f"{label} failed with exit {result.returncode}")


def read_declared(project: Path, job_id: str) -> list[str]:
    plan = json.loads((project / ".socra" / "jobs" / job_id / "plan.json").read_text(encoding="utf-8"))
    return plan["tasks"][0]["declared_files"]


def write_toy_repo(root: Path) -> None:
    (root / "src").mkdir(parents=True)
    (root / "package.json").write_text('{"scripts":{"test":"node --test"},"type":"module"}\n', encoding="utf-8")
    (root / "src" / "math.js").write_text("export function add(a, b) { return a - b }\n", encoding="utf-8")
    require_ok(run(["git", "init"], root), "toy git init")
    require_ok(run(["git", "add", "."], root), "toy git add")
    require_ok(
        run(["git", "-c", "user.name=Scope Smoke", "-c", "user.email=scope@example.invalid", "commit", "-m", "fixture"], root),
        "toy git commit",
    )


def copy_dayjs(root: Path) -> None:
    if not DAYJS_E3.exists():
        raise SystemExit(f"Day.js E3 checkout missing: {DAYJS_E3}")
    ignore = shutil.ignore_patterns(".socra", "node_modules")
    shutil.copytree(DAYJS_E3, root, ignore=ignore)
    run(["git", "checkout", "--", "package-lock.json"], root)


def init_and_plan(project: Path, goal: str, job_id: str) -> list[str]:
    require_ok(
        run([sys.executable, "-m", "socra_harness.cli", "init", "--project", str(project), "--skip-endpoint-probe", "--force"], REPO_ROOT),
        f"{job_id} init",
    )
    require_ok(
        run([sys.executable, "-m", "socra_harness.cli", "fix", goal, "--project", str(project), "--job-id", job_id, "--plan-only"], REPO_ROOT),
        f"{job_id} plan",
    )
    return read_declared(project, job_id)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="socra-scope-inference-") as tmp:
        root = Path(tmp)

        toy = root / "toy"
        toy.mkdir()
        write_toy_repo(toy)
        toy_declared = init_and_plan(toy, "Fix add so it returns the sum", "scope-toy")
        if toy_declared != ["src/math.js"]:
            raise SystemExit(f"toy scope mismatch: {toy_declared}")

        dayjs = root / "dayjs"
        copy_dayjs(dayjs)
        dayjs_declared = init_and_plan(dayjs, DAYJS_GOAL, "scope-dayjs")
        if dayjs_declared != ["src/plugin/updateLocale/index.js"]:
            raise SystemExit(f"dayjs scope mismatch: {dayjs_declared}")

    print("scope inference checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
