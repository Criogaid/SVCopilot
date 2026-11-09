#!/usr/bin/env python3
"""Pure Frida stdio MCP for the bounded 2.3.0 resolver.

Business tools refuse to fabricate results until the exact host has an active
official Lua context. This transport never loads the sideload adapter, opens
an RPC socket, or exposes arbitrary native calls.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import frida

from pure_frida_runtime_resolver import FRIDA_SOURCE


BUSINESS_TOOLS = (
    "project.read",
    "track.read",
    "group.read",
    "note.read",
    "note.write",
    "transaction.undo",
    "transaction.redo",
)


def write_message(value: dict[str, Any]) -> None:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sys.stdout.buffer.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii"))
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def read_message() -> dict[str, Any] | None:
    first = sys.stdin.buffer.readline()
    if not first:
        return None
    if first.lstrip().startswith(b"{"):
        return json.loads(first)
    headers: dict[str, str] = {}
    line = first
    while line not in (b"\r\n", b"\n", b""):
        key, separator, value = line.decode("ascii").partition(":")
        if not separator:
            raise ValueError("malformed MCP header")
        headers[key.lower().strip()] = value.strip()
        line = sys.stdin.buffer.readline()
    length = int(headers.get("content-length", "-1"))
    if length < 0 or length > 262144:
        raise ValueError("invalid or oversized Content-Length")
    payload = sys.stdin.buffer.read(length)
    if len(payload) != length:
        raise EOFError("truncated MCP message")
    return json.loads(payload.decode("utf-8"))


def result_text(value: Any, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, indent=2)}],
        "isError": is_error,
    }


def tool_definitions() -> list[dict[str, Any]]:
    names = [
        ("host.identity", "Return exact host identity and module isolation."),
        ("host.abi_status", "Return dynamically resolved 2.3.0 ABI evidence."),
        ("host.context_status", "Return observed official Lua context evidence."),
        *[(name, "Execute only after an active official Lua context is proven.") for name in BUSINESS_TOOLS],
        ("host.final_state", "Return bounded host and context state."),
        ("host.cleanup", "Detach the current Frida session."),
    ]
    return [
        {
            "name": name,
            "description": description,
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        }
        for name, description in names
    ]


class Session:
    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.session = frida.attach(pid)
        self.messages: list[Any] = []
        self.script = self.session.create_script(FRIDA_SOURCE)
        self.script.on(
            "message",
            lambda message, data: self.messages.append(
                message.get("payload") if message.get("type") == "send" else {"error": message.get("description")}
            ),
        )
        self.script.load()

    def status(self) -> dict[str, Any]:
        return self.script.exports_sync.status()

    def context_status(self) -> dict[str, Any]:
        return self.script.exports_sync.context_status()

    def close(self) -> None:
        try:
            self.session.detach()
        except frida.InvalidOperationError:
            pass


def unsupported(name: str, context: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "unsupported",
        "tool": name,
        "reason": "No active official 2.3.0 Lua context has been captured.",
        "evidence": {
            "events": len(context.get("events", [])),
            "states": context.get("states", {}),
            "envs": len(context.get("envs", {})),
            "getProjectCalls": sum(1 for row in context.get("events", []) if row.get("kind") == "getProject"),
        },
    }


def run(args: argparse.Namespace) -> int:
    bridge = Session(args.pid)
    try:
        for request in iter(read_message, None):
            request_id = request.get("id")
            method = request.get("method")
            if not isinstance(method, str):
                if request_id is not None:
                    write_message({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32600, "message": "method must be a string"}})
                continue
            if method.startswith("notifications/"):
                continue
            if method == "initialize":
                write_message({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "sv2-pure-frida", "version": "0.1.0"},
                    },
                })
                continue
            if method == "ping":
                write_message({"jsonrpc": "2.0", "id": request_id, "result": {}})
                continue
            if method == "tools/list":
                write_message({"jsonrpc": "2.0", "id": request_id, "result": {"tools": tool_definitions()}})
                continue
            if method != "tools/call":
                write_message({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"unknown MCP method {method}"}})
                continue
            params = request.get("params")
            name = params.get("name") if isinstance(params, dict) else None
            arguments = params.get("arguments", {}) if isinstance(params, dict) else {}
            if not isinstance(name, str) or not isinstance(arguments, dict):
                write_message({"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": "tools/call requires a tool name and object arguments"}})
                continue
            try:
                context = bridge.context_status()
                if name == "host.identity":
                    value = bridge.status().get("host")
                elif name == "host.abi_status":
                    value = bridge.status().get("resolved")
                elif name == "host.context_status":
                    value = context
                elif name in BUSINESS_TOOLS:
                    value = unsupported(name, context)
                elif name == "host.final_state":
                    value = {"host": bridge.status().get("host"), "context": context}
                elif name == "host.cleanup":
                    bridge.close()
                    value = {"status": "cleaned", "pid": args.pid}
                else:
                    raise ValueError(f"unknown tool {name}")
                write_message({"jsonrpc": "2.0", "id": request_id, "result": result_text(value, value.get("status") == "unsupported" if isinstance(value, dict) else False)})
            except Exception as error:
                write_message({"jsonrpc": "2.0", "id": request_id, "result": result_text({"error": str(error)}, True)})
    finally:
        bridge.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
