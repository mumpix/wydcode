from __future__ import annotations

import json
import re
import signal
import subprocess
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from ..events import EventLog


LOOPBACK = {"127.0.0.1", "localhost", "::1"}

HARNESS_SYSTEM_PROMPT = """You are running behind Socra Harness.
For coding work, prefer direct, complete, editable code.
Do not include hidden reasoning.
When asked for code, return clean code or a concise patch-oriented answer.
Avoid Markdown fences unless the user explicitly asks for them."""


def post_json(url: str, payload: dict[str, Any], timeout: int = 600) -> tuple[int, dict[str, str], bytes]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def get_bytes(url: str, timeout: int = 30) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()
    except urllib.error.URLError as exc:
        payload = {"error": {"code": 503, "message": str(exc), "type": "backend_unavailable"}}
        return 503, {"Content-Type": "application/json"}, json.dumps(payload).encode("utf-8")


def split_reasoning_text(text: str) -> tuple[str, str]:
    parts: list[str] = []

    def collect(match: re.Match[str]) -> str:
        parts.append(match.group(1).strip())
        return ""

    text = re.sub(r"(?is)<think>(.*?)</think>", collect, text)
    text = re.sub(r"(?is)<reasoning>(.*?)</reasoning>", collect, text)
    return text.strip(), "\n\n".join(part for part in parts if part)


def strip_reasoning_text(text: str) -> str:
    cleaned, _reasoning = split_reasoning_text(text)
    return cleaned


def clean_code_wrappers(text: str) -> tuple[str, str]:
    stripped, reasoning = split_reasoning_text(text)
    fence = re.fullmatch(r"\s*```(?:\w+)?\s*([\s\S]*?)```\s*", stripped)
    if fence:
        return fence.group(1).strip("\n"), reasoning
    return stripped, reasoning


def apply_socra_response_harness(body: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    changed = False
    for choice in body.get("choices", []):
        message = choice.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if isinstance(content, str):
            cleaned, extracted_reasoning = clean_code_wrappers(content)
            if cleaned != content:
                message["content"] = cleaned
                changed = True
            if extracted_reasoning and not isinstance(message.get("reasoning_content"), str):
                message["reasoning_content"] = extracted_reasoning
                changed = True
        reasoning = message.get("reasoning_content")
        if isinstance(reasoning, str) and not reasoning.strip():
            message.pop("reasoning_content", None)
            changed = True
    return body, changed


def apply_socra_request_harness(body: dict[str, Any], model_alias: str) -> tuple[dict[str, Any], bool]:
    patched = dict(body)
    patched["model"] = model_alias
    messages = list(patched.get("messages") or [])
    has_system = any(message.get("role") == "system" for message in messages if isinstance(message, dict))
    if not has_system:
        messages.insert(0, {"role": "system", "content": HARNESS_SYSTEM_PROMPT})
    patched["messages"] = messages
    return patched, patched != body


class SocraProxyHandler(BaseHTTPRequestHandler):
    server: "SocraProxyServer"

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def write_json(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Socra-Harness", "active")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def do_GET(self) -> None:
        if self.path == "/health":
            self.write_json(200, {"status": "ready", "backend": self.server.backend_url, "model": self.server.model_alias})
            return
        if self.path == "/runtime/stats":
            self.write_json(200, self.server.metrics)
            return
        if self.path == "/v1/models":
            status, _headers, data = get_bytes(f"{self.server.backend_url}/v1/models")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("X-Socra-Harness", "active")
            self.end_headers()
            self.wfile.write(data)
            return
        self.write_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.write_json(404, {"error": "not found"})
            return
        body = self.read_json()
        stream = bool(body.get("stream"))
        patched, request_changed = apply_socra_request_harness(body, self.server.model_alias)
        self.server.metrics["chat_requests_total"] += 1
        if request_changed:
            self.server.metrics["request_harness_applied_total"] += 1
        self.server.events.emit("chat_request", stream=stream, request_harness=request_changed)

        if stream:
            status, headers, data = post_json(f"{self.server.backend_url}/v1/chat/completions", patched)
            self.send_response(status)
            self.send_header("Content-Type", headers.get("Content-Type", "text/event-stream"))
            self.send_header("X-Socra-Harness", "active")
            self.send_header("X-Socra-Mode", "stream_passthrough")
            self.end_headers()
            self.wfile.write(data)
            self.server.metrics["stream_passthrough_total"] += 1
            return

        status, _headers, data = post_json(f"{self.server.backend_url}/v1/chat/completions", patched)
        try:
            payload = json.loads(data.decode("utf-8"))
        except json.JSONDecodeError:
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("X-Socra-Harness", "active")
            self.end_headers()
            self.wfile.write(data)
            return
        payload, response_changed = apply_socra_response_harness(payload)
        if response_changed:
            self.server.metrics["response_harness_applied_total"] += 1
        self.server.events.emit("chat_response", status=status, response_harness=response_changed)
        self.write_json(status, payload)


class SocraProxyServer(ThreadingHTTPServer):
    def __init__(self, addr: tuple[str, int], backend_url: str, model_alias: str, events: EventLog):
        super().__init__(addr, SocraProxyHandler)
        self.backend_url = backend_url.rstrip("/")
        self.model_alias = model_alias
        self.events = events
        self.metrics = {
            "local_first_enforced": True,
            "hosted_fallback_total": 0,
            "external_code_requests_total": 0,
            "chat_requests_total": 0,
            "request_harness_applied_total": 0,
            "response_harness_applied_total": 0,
            "stream_passthrough_total": 0,
        }


def wait_for_backend(url: str, timeout_seconds: int = 120) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            status, _headers, _data = get_bytes(f"{url}/v1/models", timeout=5)
            if status < 500:
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def serve_main(args: Any) -> int:
    if args.host not in LOOPBACK:
        raise SystemExit("Socra Harness is local-first: --host must be loopback")
    if args.backend_host not in LOOPBACK:
        raise SystemExit("Socra Harness is local-first: --backend-host must be loopback")

    events = EventLog(args.event_log)
    state_dir = args.event_log.parent
    state_dir.mkdir(parents=True, exist_ok=True)
    model_alias = args.alias or Path(args.model).stem
    backend_url = f"http://{args.backend_host}:{args.backend_port}"
    frontend_url = f"http://{args.host}:{args.port}"

    state = {
        "model": str(args.model),
        "model_alias": model_alias,
        "llama_server": str(args.llama_server),
        "host": args.host,
        "port": args.port,
        "endpoint": f"{frontend_url}/v1",
        "backend_endpoint": f"{backend_url}/v1",
        "local_first": True,
        "hosted_fallback": False,
        "harness": "socra_request_response",
    }
    (state_dir / "server-state.json").write_text(json.dumps(state, indent=2) + "\n")
    events.emit("server_start", **state)

    backend = None
    if not getattr(args, "reuse_backend", False):
        cmd = [
            str(args.llama_server),
            "-m",
            str(args.model),
            "--host",
            args.backend_host,
            "--port",
            str(args.backend_port),
            "--ctx-size",
            str(args.ctx_size),
            "--gpu-layers",
            str(args.gpu_layers),
        ]
        print("Starting backend llama-server:")
        print(" ".join(cmd))
        backend = subprocess.Popen(cmd)
    else:
        print(f"Reusing existing backend llama-server at {backend_url}")

    def stop_backend(*_: Any) -> None:
        if backend is not None and backend.poll() is None:
            backend.terminate()

    signal.signal(signal.SIGINT, stop_backend)
    signal.signal(signal.SIGTERM, stop_backend)

    if not wait_for_backend(backend_url):
        stop_backend()
        raise SystemExit(f"backend did not become ready: {backend_url}")

    print(f"Socra Harness endpoint: {frontend_url}/v1")
    print("Use this endpoint for Codex/vibe coding tools. Press Ctrl+C to stop.")
    server = SocraProxyServer((args.host, args.port), backend_url, model_alias, events)
    try:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        if backend is None:
            while True:
                time.sleep(0.5)
        while backend.poll() is None:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        stop_backend()
        if backend is not None:
            backend.wait(timeout=10)
        events.emit("server_stop", model=model_alias)
    return 0
