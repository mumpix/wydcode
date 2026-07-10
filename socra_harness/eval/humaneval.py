from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import tempfile
import textwrap
import time
from pathlib import Path
from typing import Any

from ..events import EventLog


STOP_MARKERS = [
    "\nclass ",
    "\ndef ",
    "\nif __name__",
    "\n# Tests",
    "\nassert ",
    "\nprint(",
    "\ncheck(",
]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def run(cmd: list[str], timeout: int, cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, text=True, capture_output=True, timeout=timeout, cwd=str(cwd) if cwd else None, env=env)


def generation_cmd(args: Any, prompt: str, cpu_only: bool) -> list[str]:
    cmd = [
        str(args.llama_cli),
        "-m",
        str(args.model),
        "--single-turn",
        "--reasoning",
        "off",
        "--no-display-prompt",
        "--no-show-timings",
        "--simple-io",
        "-p",
        prompt,
        "-n",
        str(args.n_predict),
        "--temp",
        str(args.temp),
        "--ctx-size",
        str(args.ctx_size),
        "--batch-size",
        str(args.batch_size),
        "--ubatch-size",
        str(args.ubatch_size),
    ]
    if cpu_only:
        cmd.extend(["--device", "none", "--gpu-layers", "0", "--no-op-offload"])
    elif args.gpu_layers is not None:
        cmd.extend(["--gpu-layers", str(args.gpu_layers)])
    if args.cache_type_k:
        cmd.extend(["--cache-type-k", args.cache_type_k])
    if args.cache_type_v:
        cmd.extend(["--cache-type-v", args.cache_type_v])
    if args.cache_ram_mb is not None:
        cmd.extend(["--cache-ram", str(args.cache_ram_mb)])
    return cmd


def generate(args: Any, prompt: str, raw_path: Path) -> tuple[str, float, str]:
    start = time.time()
    proc = run(generation_cmd(args, prompt, cpu_only=False), timeout=240)
    mode = "gpu"
    first_failure = proc
    if not args.no_cpu_fallback and proc.returncode != 0 and (
        "ggml_metal_init" in proc.stderr
        or "failed to create command queue" in proc.stderr
        or "failed to allocate context" in proc.stderr
    ):
        proc = run(generation_cmd(args, prompt, cpu_only=True), timeout=360)
        mode = "cpu_fallback"
    elapsed = time.time() - start
    raw_path.write_text(
        f"--- MODE ---\n{mode}\n"
        f"--- STDOUT ---\n{proc.stdout}\n"
        f"--- STDERR ---\n{proc.stderr}"
        + (
            ""
            if first_failure is proc
            else f"\n--- FIRST_FAILURE_STDOUT ---\n{first_failure.stdout}\n"
            f"--- FIRST_FAILURE_STDERR ---\n{first_failure.stderr}"
        )
    )
    if proc.returncode != 0:
        raise RuntimeError(f"generation failed with code {proc.returncode}: {proc.stderr[-1200:]}")
    return proc.stdout, elapsed, mode


def build_prompt(task: dict[str, Any], mode: str) -> str:
    if mode == "raw-full-function":
        return "\n".join(
            [
                "Write a complete, valid Python function that satisfies the docstring and examples.",
                "Return only one Python function definition.",
                "Do not include Markdown fences, explanations, tests, or extra text.",
                "",
                task["prompt"],
            ]
        )
    return "\n".join(
        [
            "Complete the following Python function.",
            "Return only the code that should be appended after the prompt.",
            "Do not include Markdown fences, explanations, tests, or the original prompt.",
            "",
            task["prompt"],
        ]
    )


def strip_llama_cli_scaffold(raw: str) -> str:
    out = raw.replace("\r\n", "\n")
    fence = re.search(r"```(?:python)?\s*([\s\S]*?)```", out, re.I)
    fenced = bool(fence)
    if fence:
        out = fence.group(1)
    out = re.sub(r"^.*?>\s*", "", out, count=1, flags=re.S) if not fenced and "\n>" in raw[:2000] else out
    out = re.sub(r"(?is)<think>.*?</think>", "", out)
    out = out.replace("<|endoftext|>", "").replace("Exiting...", "")
    skip_prefixes = (
        "Loading model",
        "build      :",
        "model      :",
        "modalities :",
        "available commands:",
        "/exit",
        "/regen",
        "/clear",
        "/read",
        "/glob",
    )
    lines = []
    for line in out.splitlines():
        stripped = line.strip()
        if not stripped:
            lines.append(line)
            continue
        if any(stripped.startswith(prefix) for prefix in skip_prefixes):
            continue
        if "▄▄ ▄▄" in stripped or "██ ██" in stripped or "▀▀" in stripped:
            continue
        lines.append(line)
    return "\n".join(lines).strip("\n")


def trim_at_stop_markers(out: str) -> str:
    for marker in STOP_MARKERS:
        index = out.find(marker)
        if index >= 0:
            return out[:index]
    return out


def strip_leading_docstring_closer(out: str) -> str:
    lines = out.strip("\n").splitlines()
    while lines and lines[0].strip() in {'"""', "'''"}:
        lines = lines[1:]
    return "\n".join(lines).strip("\n")


def reindent_function_body(out: str) -> str:
    lines = [("    " + line if line.strip() else line) for line in out.strip("\n").splitlines()]
    return "\n".join(lines).rstrip() + "\n"


def remove_extra_prompt_indent(out: str) -> str:
    lines = out.strip("\n").splitlines()
    indents = [len(line) - len(line.lstrip(" ")) for line in lines if line.strip()]
    positive = [indent for indent in indents if indent > 0]
    if not indents or indents[0] != 0 or not positive:
        return out
    shift = min(positive)
    shifted = []
    for line in lines:
        indent = len(line) - len(line.lstrip(" "))
        shifted.append(line[min(indent, shift):] if indent > 0 else line)
    return "\n".join(shifted).strip("\n")


def shift_left(out: str, spaces: int) -> str:
    shifted = []
    for line in out.strip("\n").splitlines():
        indent = len(line) - len(line.lstrip(" "))
        shifted.append(line[min(indent, spaces):] if indent else line)
    return "\n".join(shifted).strip("\n")


def append_body_ast_score(prompt: str, candidate: str) -> int | None:
    try:
        tree = ast.parse(prompt.rstrip() + "\n" + candidate)
    except SyntaxError:
        return None
    return sum(1 for _ in ast.walk(tree))


def normalize_append_body(out: str, prompt: str) -> tuple[str, str]:
    stripped = strip_leading_docstring_closer(out)
    if not stripped.strip():
        return stripped, "empty"
    indents = [len(line) - len(line.lstrip(" ")) for line in stripped.splitlines() if line.strip()]
    positive = [indent for indent in indents if indent > 0]
    shift_values = sorted(set([0] + positive[:1] + ([min(positive)] if positive else [])))
    bases = [
        stripped.strip("\n"),
        textwrap.dedent(stripped).strip("\n"),
        textwrap.dedent(remove_extra_prompt_indent(stripped)).strip("\n"),
    ]
    bases.extend(textwrap.dedent(shift_left(stripped, shift)).strip("\n") for shift in shift_values)
    candidates = []
    seen = set()
    for base in bases:
        candidate = reindent_function_body(base)
        if candidate not in seen:
            candidates.append(candidate)
            seen.add(candidate)
    scored = [
        (score, index, candidate)
        for index, candidate in enumerate(candidates)
        if (score := append_body_ast_score(prompt, candidate)) is not None
    ]
    if scored:
        _score, index, candidate = max(scored, key=lambda item: (item[0], -item[1]))
        return candidate, f"syntax_repair_variant_{index}"
    return (candidates[0] if candidates else stripped.rstrip() + "\n"), "syntax_unverified"


def clean_completion(raw: str, prompt: str, entry_point: str, mode: str) -> tuple[str, str]:
    out = strip_llama_cli_scaffold(raw)
    if mode == "raw-full-function":
        full_defs = list(re.finditer(rf"(?m)^def\s+{re.escape(entry_point)}\s*\(", out))
        if full_defs:
            out = out[full_defs[-1].start():]
            return trim_at_stop_markers(out).rstrip() + "\n", "full_function_extract"
    if prompt and prompt in out:
        out = out.split(prompt, 1)[-1]
    prompt_tail = prompt.strip().splitlines()[-1] if prompt.strip() else ""
    if prompt_tail and prompt_tail in out:
        out = out.split(prompt_tail, 1)[-1]
    if "(truncated)" in out:
        out = out.split("(truncated)", 1)[-1]
    out = trim_at_stop_markers(out)
    full_defs = list(re.finditer(rf"(?m)^def\s+{re.escape(entry_point)}\s*\(", out))
    if full_defs:
        return out[full_defs[-1].start():].rstrip() + "\n", "full_function_extract"
    while True:
        stripped = out.lstrip("\n")
        first = stripped.splitlines()[0].strip() if stripped.splitlines() else ""
        if first.startswith((">>>", ">>")) or first in {"True", "False"} or re.fullmatch(r"[-+]?\d+(?:\.\d+)?", first or ""):
            out = "\n".join(stripped.splitlines()[1:])
            continue
        break
    if mode == "socra":
        return normalize_append_body(out, prompt)
    return out.rstrip() + "\n", "raw_extract"


def candidate_source(task: dict[str, Any], completion: str) -> str:
    entry = task["entry_point"]
    if re.search(rf"(?m)^def\s+{re.escape(entry)}\s*\(", completion):
        imports = "\n".join(
            line for line in task["prompt"].splitlines()
            if re.match(r"^\s*(?:from\s+\S+\s+import\s+.+|import\s+.+)\s*$", line)
        )
        return (imports.rstrip() + "\n\n" if imports.strip() else "") + completion
    return task["prompt"].rstrip() + "\n" + completion


def sandbox_env(tmpdir: Path) -> dict[str, str]:
    return {
        "HOME": str(tmpdir),
        "TMPDIR": str(tmpdir),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PATH": os.environ.get("PATH", ""),
    }


def evaluate(task: dict[str, Any], completion: str, tmpdir: Path, timeout: int) -> tuple[bool, str]:
    source = candidate_source(task, completion)
    test = "\n".join([source, "", task["test"], "", f"check({task['entry_point']})", ""])
    path = tmpdir / f"{task['task_id'].replace('/', '_')}.py"
    path.write_text(test)
    proc = run(["python3", str(path)], timeout=timeout, cwd=tmpdir, env=sandbox_env(tmpdir))
    return proc.returncode == 0, (proc.stdout + proc.stderr)[-4000:]


def markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Socra Harness HumanEval Run",
        "",
        f"Model: `{report['model_name']}`",
        f"Mode: `{report['mode']}`",
        f"Task file: `{report['task_file']}`",
        f"Task count: `{report['task_count']}`",
        "",
        "| Passed | Pass@1 | GPU generations | CPU fallback |",
        "| ---: | ---: | ---: | ---: |",
        f"| {summary['passed']}/{summary['total']} | {summary['pass_at_1']:.4f} | {summary['gpu_generations']} | {summary['cpu_fallback_generations']} |",
        "",
        "## Failures",
        "",
    ]
    failed = [row["task_id"] for row in report["results"] if not row["passed"]]
    lines.extend([f"- `{task}`" for task in failed] or ["- none"])
    return "\n".join(lines) + "\n"


def humaneval_main(args: Any) -> int:
    args.out.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    events = EventLog(args.event_log)
    tasks = read_jsonl(args.tasks)
    if args.limit:
        tasks = tasks[: args.limit]
    rows = []
    events.emit("eval_start", benchmark="humaneval", model=args.name, mode=args.mode, total=len(tasks))
    with tempfile.TemporaryDirectory(prefix=f"socra-humaneval-{args.name}-") as td:
        tmpdir = Path(td)
        for index, task in enumerate(tasks, start=1):
            safe_id = task["task_id"].replace("/", "_")
            print(f"[{args.name}] {index}/{len(tasks)} {task['task_id']}", flush=True)
            raw_path = args.out / f"{args.name}-{safe_id}.raw.txt"
            completion_path = args.out / f"{args.name}-{safe_id}.completion.py"
            started = time.time()
            try:
                raw, gen_seconds, generation_mode = generate(args, build_prompt(task, args.mode), raw_path)
                completion, repair = clean_completion(raw, task["prompt"], task["entry_point"], args.mode)
                completion_path.write_text(completion)
                passed, detail = evaluate(task, completion, tmpdir, args.timeout)
            except Exception as exc:
                gen_seconds = time.time() - started
                generation_mode = "error"
                repair = "error"
                completion_path.write_text("")
                passed = False
                detail = repr(exc)
            row = {
                "model": args.name,
                "task_id": task["task_id"],
                "entry_point": task["entry_point"],
                "passed": passed,
                "generation_mode": generation_mode,
                "repair": repair,
                "gen_seconds": round(gen_seconds, 3),
                "completion_path": str(completion_path),
                "raw_path": str(raw_path),
                "detail": detail,
            }
            rows.append(row)
            events.emit("eval_task", index=index, total=len(tasks), task_id=task["task_id"], passed=passed, repair=repair)
    passed = sum(1 for row in rows if row["passed"])
    summary = {
        "passed": passed,
        "total": len(rows),
        "pass_at_1": passed / len(rows) if rows else 0,
        "gpu_generations": sum(1 for row in rows if row["generation_mode"] == "gpu"),
        "cpu_fallback_generations": sum(1 for row in rows if row["generation_mode"] == "cpu_fallback"),
    }
    report = {
        "benchmark": "HumanEval",
        "mode": args.mode,
        "model_name": args.name,
        "model_path": str(args.model),
        "task_file": str(args.tasks),
        "task_count": len(rows),
        "summary": summary,
        "results": rows,
    }
    (args.out / "results.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    args.report.write_text(markdown(report))
    events.emit("eval_complete", benchmark="humaneval", model=args.name, mode=args.mode, **summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"Results: {args.out / 'results.json'}")
    print(f"Report: {args.report}")
    return 0
