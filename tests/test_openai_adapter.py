"""Runs the real OpenAI client against a local stand-in server (no key, no cost)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.config import Settings
from app.llm import OpenAILLM

BAD = {"intent": "sql", "tasks": [], "routing_status": "ready", "reason": "x"}
GOOD = {"intent": "sql", "routing_status": "ready", "reason": "x",
        "tasks": [{"task_id": "t1", "agent": "sql", "task": "revenue"}]}


class Handler(BaseHTTPRequestHandler):
    plans: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for word in ("final ", "answer"):
                chunk = {"id": "x", "object": "chat.completion.chunk", "created": 0,
                         "model": body["model"], "choices": [{
                             "index": 0, "delta": {"content": word}, "finish_reason": None}]}
                self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.write(b"data: [DONE]\n\n")
            return
        if body.get("tools"):
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": "c1", "type": "function", "function": {
                    "name": "Plan", "arguments": json.dumps(self.plans.pop(0))}}]}
        else:
            message = {"role": "assistant", "content": "final answer"}
        payload = json.dumps({
            "id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}})
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload.encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def llm(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy",
                 "https_proxy", "all_proxy"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    yield OpenAILLM(Settings(openai_model="test-model", max_retries=0))
    server.shutdown()


def test_invalid_plan_is_repaired_once(llm):
    Handler.plans = [BAD, GOOD]
    plan, tokens = llm.plan("revenue", [])
    assert plan.tasks[0].agent == "sql"
    assert tokens == 20


def test_compose(llm):
    assert llm.compose("q", [], []) == ("final answer", 10)


def test_compose_stream(llm):
    assert "".join(llm.compose_stream("q", [], [])) == "final answer"
