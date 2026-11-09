#!/usr/bin/env python3
"""Expose the loaded SV2 adapter through Frida as a local MCP stdio server.

The bridge attaches to an existing ``synthv-studio.exe`` process, locates the
adapter by its exported ``sv_rpc_dispatch`` symbol, and forwards the existing
JSON-RPC envelope without depending on port 28765.  Frida resolves the module
at runtime, so ASLR and a changed host image base do not invalidate the
transport.

The default mode is read-only.  Pass ``--allow-write`` only for an exactly
owned disposable host after the adapter and fixture contracts have been
verified.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

try:
    import frida
except ImportError as exc:  # pragma: no cover - exercised by environment setup
    raise SystemExit("Frida is required; use the Python environment that provides the frida package") from exc


DEFAULT_HOST = "synthv-studio.exe"
RESPONSE_CAPACITY = 262144

READ_ONLY_METHODS = {
    "ping",
    "session.status",
    "tools/list",
    "rpc.discover",
    "diag.chain",
    "session.diag",
    "sv_get_project_info",
    "sv_get_notes",
    "sv_get_voice",
    "sv_get_track_name",
    "sv_get_singers",
    "sv_list_singers",
    "sv_list_installed_singers",
    "sv_playback_status",
}

FRIDA_SOURCE = r"""
'use strict';

function adapterModule() {
  const modules = Process.enumerateModules();
  for (const module of modules) {
    let hasDispatch = false;
    try {
      hasDispatch = module.enumerateExports().some(e => e.name === 'sv_rpc_dispatch');
    } catch (e) {}
    if (hasDispatch) return module;
  }
  return null;
}

function moduleInfo(module) {
  if (!module) return null;
  let exports = [];
  try {
    exports = module.enumerateExports()
      .filter(e => /^sv_|^bridge_|^session_/.test(e.name))
      .map(e => ({name: e.name, type: e.type, address: e.address.toString(), rva: e.address.sub(module.base).toString()}));
  } catch (e) {
    exports = [{error: String(e)}];
  }
  return {name: module.name, path: module.path, base: module.base.toString(), size: module.size, exports: exports};
}

function hostInfo() {
  const host = Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
  const adapter = adapterModule();
  return {
    pid: Process.id,
    host: host ? {name: host.name, path: host.path, base: host.base.toString(), size: host.size} : null,
    adapter: moduleInfo(adapter),
    aslr: host ? host.base.toString() !== '0x140000000' : null
  };
}

function rpcJson(requestJson, capacity) {
  const adapter = adapterModule();
  if (!adapter) throw new Error('loaded adapter with sv_rpc_dispatch was not found');
  const dispatch = adapter.enumerateExports().find(e => e.name === 'sv_rpc_dispatch');
  if (!dispatch) throw new Error('sv_rpc_dispatch export was not found');
  const request = Memory.allocUtf8String(requestJson);
  const response = Memory.alloc(capacity);
  response.writeByteArray(new Array(capacity).fill(0));
  const call = new NativeFunction(dispatch.address, 'int', ['pointer', 'pointer', 'ulong']);
  const rc = call(request, response, capacity);
  return {rc: rc, response: response.readUtf8String() || ''};
}

rpc.exports = {
  hostInfo: hostInfo,
  rpcJson: function(requestJson, capacity) {
    return rpcJson(requestJson, capacity || 262144);
  }
};
"""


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
        key, separator, value = line.decode("ascii", errors="strict").partition(":")
        if not separator:
            raise ValueError("malformed MCP header")
        headers[key.lower().strip()] = value.strip()
        line = sys.stdin.buffer.readline()
    length_text = headers.get("content-length")
    if length_text is None:
        raise ValueError("missing Content-Length")
    payload = sys.stdin.buffer.read(int(length_text))
    if len(payload) != int(length_text):
        raise EOFError("truncated MCP message")
    return json.loads(payload.decode("utf-8"))


def jsonrpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def mcp_text(value: Any, is_error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, indent=2)}], "isError": is_error}


def request_method(request: dict[str, Any]) -> str | None:
    value = request.get("method")
    return value if isinstance(value, str) else None


def is_read_only(request: dict[str, Any]) -> bool:
    method = request_method(request)
    if method in READ_ONLY_METHODS:
        return True
    if method == "bridge.callback.poll":
        return True
    if method == "bridge.call":
        params = request.get("params")
        if isinstance(params, dict):
            nested = params.get("method")
            return isinstance(nested, str) and (
                nested.startswith("get") or nested.startswith("is") or nested.startswith("has")
            )
    return False


class FridaRpc:
    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.session = frida.attach(pid)
        self.script = self.session.create_script(FRIDA_SOURCE)
        self.script.load()

    def close(self) -> None:
        try:
            self.session.detach()
        except frida.InvalidOperationError:
            pass

    def host_info(self) -> Any:
        return self.script.exports_sync.host_info()

    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        raw = json.dumps(request, ensure_ascii=False, separators=(",", ":"))
        result = self.script.exports_sync.rpc_json(raw, RESPONSE_CAPACITY)
        if not isinstance(result, dict):
            raise RuntimeError("Frida RPC returned a non-object result")
        return result


def find_pid(process_name: str) -> int:
    matches = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name.lower() == process_name.lower()]
    if len(matches) != 1:
        raise RuntimeError(f"expected exactly one {process_name}, found {matches}")
    return matches[0]


def tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "frida_host_info",
            "description": "Read the live host and adapter module identity resolved by Frida.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "sv2_jsonrpc",
            "description": "Forward one existing SV2 JSON-RPC request through the loaded adapter export.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "request": {"type": "object", "description": "The complete SV2 JSON-RPC request envelope."},
                },
                "required": ["request"],
                "additionalProperties": False,
            },
        },
    ]


def run(args: argparse.Namespace) -> int:
    pid = args.pid if args.pid is not None else find_pid(args.process_name)
    bridge = FridaRpc(pid)
    try:
        for message in iter(read_message, None):
            request_id = message.get("id")
            method = request_method(message)
            if method is None:
                if request_id is not None:
                    write_message(jsonrpc_error(request_id, -32600, "method must be a string"))
                continue
            if method.startswith("notifications/"):
                continue

            if method == "initialize":
                init_params = message.get("params")
                protocol_version = init_params.get("protocolVersion", "2024-11-05") if isinstance(init_params, dict) else "2024-11-05"
                write_message({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": protocol_version,
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "sv2-frida-bridge", "version": "0.1.0"},
                    },
                })
                continue
            if method == "ping":
                write_message({"jsonrpc": "2.0", "id": request_id, "result": {}})
                continue
            if method == "tools/list":
                write_message({"jsonrpc": "2.0", "id": request_id, "result": {"tools": tools()}})
                continue
            if method != "tools/call":
                write_message(jsonrpc_error(request_id, -32601, f"unknown MCP method {method}"))
                continue

            params = message.get("params")
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                write_message(jsonrpc_error(request_id, -32602, "tools/call requires params.name"))
                continue
            name = params["name"]
            arguments = params.get("arguments", {})
            try:
                if name == "frida_host_info":
                    result = mcp_text(bridge.host_info())
                elif name == "sv2_jsonrpc":
                    if not isinstance(arguments, dict) or not isinstance(arguments.get("request"), dict):
                        raise ValueError("sv2_jsonrpc requires arguments.request object")
                    request = arguments["request"]
                    if not args.allow_write and not is_read_only(request):
                        raise PermissionError("write or lifecycle RPC blocked; restart with --allow-write on an owned test host")
                    result = bridge.dispatch(request)
                    if result.get("rc") != 0:
                        result = mcp_text(result, is_error=True)
                    else:
                        response_text = result.get("response", "")
                        try:
                            result = mcp_text(json.loads(response_text))
                        except (TypeError, json.JSONDecodeError):
                            result = mcp_text({"rc": result.get("rc"), "response": response_text}, is_error=True)
                else:
                    raise ValueError(f"unknown tool {name}")
                write_message({"jsonrpc": "2.0", "id": request_id, "result": result})
            except PermissionError as exc:
                write_message({"jsonrpc": "2.0", "id": request_id, "result": mcp_text(str(exc), is_error=True)})
            except Exception as exc:
                write_message({"jsonrpc": "2.0", "id": request_id, "result": mcp_text(str(exc), is_error=True)})
    finally:
        bridge.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, help="exact synthv-studio.exe PID")
    parser.add_argument("--process-name", default=DEFAULT_HOST)
    parser.add_argument("--allow-write", action="store_true", help="forward non-read-only RPCs; use only with an owned disposable host")
    args = parser.parse_args()
    try:
        return run(args)
    except Exception as exc:
        print(f"sv2-frida-bridge: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
