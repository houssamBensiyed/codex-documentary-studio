"""Minimal synchronous client for a local Codex app server."""

import json
import queue
import subprocess
import threading
import time


class CodexHostError(RuntimeError):
    """A sanitized transport or protocol failure."""


class CodexHost:
    def __init__(self, *, command=None, timeout=300):
        self.command = command or ["codex", "app-server", "--listen", "stdio://"]
        self.timeout = timeout
        self.process = None
        self._messages = queue.Queue()
        self._pending = []
        self._id = 0

    def __enter__(self):
        try:
            self.process = subprocess.Popen(
                self.command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
            threading.Thread(target=self._read, daemon=True).start()
            self._rpc(
                "initialize",
                {
                    "clientInfo": {
                        "name": "documentary_studio",
                        "title": "Documentary Studio",
                        "version": "0.1.0",
                    }
                },
            )
            self._send({"method": "initialized", "params": {}})
            return self
        except Exception:
            self.close()
            raise

    def __exit__(self, *args):
        self.close()

    def close(self):
        p, self.process = self.process, None
        if p:
            if p.stdin:
                p.stdin.close()
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
            if p.stdout:
                p.stdout.close()

    def _read(self):
        try:
            for line in self.process.stdout:
                try:
                    obj = json.loads(line)
                except (ValueError, TypeError):
                    self._messages.put(None)
                    return
                self._messages.put(obj)
        finally:
            self._messages.put(None)

    def _send(self, obj):
        try:
            self.process.stdin.write(json.dumps(obj) + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError, AttributeError):
            raise CodexHostError("Server connection failed") from None

    def _next(self, deadline):
        try:
            obj = self._messages.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            raise CodexHostError("Server timed out") from None
        if not isinstance(obj, dict):
            raise CodexHostError("Server closed or sent invalid JSON")
        if "method" in obj and "id" in obj:
            raise CodexHostError("Server sent an unsolicited request")
        return obj

    def _rpc(self, method, params):
        self._id += 1
        request_id = self._id
        self._send({"id": request_id, "method": method, "params": params})
        deadline = time.monotonic() + self.timeout
        while True:
            msg = self._next(deadline)
            if msg.get("id") == request_id:
                if "error" in msg or not isinstance(msg.get("result"), dict):
                    raise CodexHostError("Server rejected " + method)
                return msg["result"]
            if "method" in msg:
                self._pending.append(msg)
            else:
                raise CodexHostError("Unexpected server response")

    def models(self):
        data, cursor, seen = [], None, set()
        while True:
            result = self._rpc("model/list", {"limit": 100, "cursor": cursor})
            page = result.get("data")
            if not isinstance(page, list) or not all(isinstance(x, dict) for x in page):
                raise CodexHostError("Invalid model list")
            data.extend(page)
            cursor = result.get("nextCursor")
            if cursor is None:
                return data
            if not isinstance(cursor, str) or cursor in seen:
                raise CodexHostError("Invalid model list cursor")
            seen.add(cursor)

    def run(self, *, model, effort, instructions, prompt, cwd, read_only=False):
        if not model or not effort:
            raise ValueError("model and effort are required")
        started = time.monotonic()
        mode = "read-only" if read_only else "workspace-write"
        expected = "readOnly" if read_only else "workspaceWrite"
        result = self._rpc(
            "thread/start",
            {
                "model": model,
                "cwd": str(cwd),
                "ephemeral": True,
                "developerInstructions": instructions,
                "config": {"features": {"multi_agent": False, "multi_agent_v2": False}},
                "approvalPolicy": "never",
                "sandbox": mode,
            },
        )
        if result.get("model") != model:
            raise CodexHostError("Server did not confirm the requested model")
        if (
            result.get("approvalPolicy") != "never"
            or result.get("sandbox", {}).get("type") != expected
        ):
            raise CodexHostError("Server did not confirm the requested safety policy")
        thread = result.get("thread", {}).get("id")
        if not thread:
            raise CodexHostError("Server did not return a thread ID")
        result = self._rpc(
            "turn/start",
            {
                "threadId": thread,
                "effort": effort,
                "input": [{"type": "text", "text": prompt, "text_elements": []}],
            },
        )
        turn = result.get("turn", {}).get("id")
        if not turn:
            raise CodexHostError("Server did not return a turn ID")
        deadline = started + self.timeout
        text, tokens = None, 0
        while True:
            msg = self._pending.pop(0) if self._pending else self._next(deadline)
            method, p = msg.get("method"), msg.get("params") or {}
            if p.get("threadId") != thread:
                continue
            if method == "model/rerouted":
                raise CodexHostError("Server rerouted the requested model")
            if (
                method in ("item/started", "item/completed")
                and p.get("item", {}).get("type") == "collabAgentToolCall"
            ):
                raise CodexHostError("Assigned specialist attempted to delegate")
            if p.get("turnId") == turn and method == "item/completed":
                item = p.get("item", {})
                if item.get("type") == "agentMessage" and item.get("phase") in (
                    None,
                    "final_answer",
                ):
                    text = item.get("text")
            if p.get("turnId") == turn and method == "thread/tokenUsage/updated":
                tokens = p.get("tokenUsage", {}).get("last", {}).get("outputTokens", 0)
            if method == "turn/completed" and p.get("turn", {}).get("id") == turn:
                t = p["turn"]
                if t.get("status") != "completed":
                    raise CodexHostError("Turn did not complete successfully")
                for item in t.get("items", []):
                    if item.get("type") == "collabAgentToolCall":
                        raise CodexHostError("Assigned specialist attempted to delegate")
                    if item.get("type") == "agentMessage" and item.get("phase") in (
                        None,
                        "final_answer",
                    ):
                        text = item.get("text")
                if not isinstance(text, str):
                    raise CodexHostError("Turn returned no final agent message")
                return {
                    "model": model,
                    "thread": thread,
                    "turn": turn,
                    "text": text,
                    "elapsed_s": time.monotonic() - started,
                    "output_tokens": tokens,
                }
