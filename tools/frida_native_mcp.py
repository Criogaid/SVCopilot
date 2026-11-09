#!/usr/bin/env python3
"""通过 Frida 直接解析并观测 Synthesizer V 2.3.0 宿主。

这个 MCP 只附加到已经运行的宿主进程，动态解析当前映像中的 Lua 核心
入口和脚本绑定字符串，并可捕获经过这些入口的只读调用。它不加载、调用
或转发任何本地桥接 DLL，也不执行任意地址调用。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

try:
    import frida
except ImportError as exc:  # pragma: no cover - 环境缺少 Frida 时触发
    raise SystemExit("Frida is required; use the Python environment that provides the frida package") from exc


DEFAULT_PROCESS = "synthv-studio.exe"
MAX_RESPONSE_BYTES = 262144
MAX_RESOLVE_MS = 15000


FRIDA_SOURCE = r"""
'use strict';

const SIGNATURES = {
  lua_gettop: '48 8b 41 20 48 8b 51 10 48 2b 10 48 8d 42 f0 48',
  lua_settop: '48 89 5c 24 08 57 48 83 ec 20 48 8b f9 48 63 da',
  lua_pcallk: '40 56 57 41 56 48 83 ec 40 48 89 5c 24 60 4c 8d 71 10'
};
const BINDING_NAMES = ['getProject', 'getMainEditor', 'getPlayback', 'getHostInfo'];
const LEA_PATTERNS = [];
for (const prefix of ['48', '4c']) {
  for (const opcode of ['05', '0d', '15', '1d', '25', '2d', '35', '3d']) {
    LEA_PATTERNS.push({pattern: prefix + ' 8d ' + opcode + ' ?? ?? ?? ??', displacement: 3, target: 7});
  }
}

const resolver = {
  phase: 'idle',
  done: false,
  error: null,
  startedAt: 0,
  found: {},
  strings: {},
  xrefs: {},
  scannedBytes: 0
};
const capture = {
  armed: false,
  hooked: {},
  states: [],
  events: [],
  maxEvents: 256,
  maxStates: 32
};

function hostModule() {
  return Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
}

function bytesForText(text) {
  return Array.from(text).map(ch => ch.charCodeAt(0).toString(16).padStart(2, '0')).join(' ') + ' 00';
}

function pointerText(value) {
  try { return value.toString(); } catch (_) { return null; }
}

function emit(value) {
  try { send(value); } catch (_) {}
}

function addUnique(list, value, limit) {
  const text = pointerText(value);
  if (text && list.indexOf(text) < 0 && list.length < limit) list.push(text);
}

function moduleRanges(module, protection) {
  return module.enumerateRanges(protection).filter(r => r.size > 0);
}

// Scan one range in 1 MiB pieces so a resolver request cannot hold the host
// in a long synchronous memory walk.
function scanRanges(ranges, pattern, onMatch, complete) {
  let rangeIndex = 0;
  let offset = 0;
  function nextChunk() {
    if (rangeIndex >= ranges.length) { complete(); return; }
    const range = ranges[rangeIndex];
    if (offset >= range.size) { rangeIndex += 1; offset = 0; nextChunk(); return; }
    const size = Math.min(0x100000, range.size - offset);
    const address = range.base.add(offset);
    offset += size;
    resolver.scannedBytes += size;
    try {
      Memory.scan(address, size, pattern, {
        onMatch(match) { onMatch(match, range); },
        onError() { nextChunk(); },
        onComplete() { nextChunk(); }
      });
    } catch (_) {
      nextChunk();
    }
  }
  nextChunk();
}

function scanAllSignatures(module, complete) {
  const names = Object.keys(SIGNATURES);
  const ranges = moduleRanges(module, 'r-x');
  let index = 0;
  function next() {
    if (index >= names.length) { complete(); return; }
    const name = names[index++];
    const hits = [];
    resolver.found[name] = hits;
    scanRanges(ranges, SIGNATURES[name], match => addUnique(hits, match, 16), next);
  }
  next();
}

function scanAllStrings(module, complete) {
  const ranges = moduleRanges(module, 'r--');
  let index = 0;
  function next() {
    if (index >= BINDING_NAMES.length) { complete(); return; }
    const name = BINDING_NAMES[index++];
    const hits = [];
    resolver.strings[name] = hits;
    scanRanges(ranges, bytesForText(name), match => addUnique(hits, match, 16), next);
  }
  next();
}

function scanXrefs(module, complete) {
  const targets = {};
  for (const name of BINDING_NAMES) {
    if (resolver.strings[name] && resolver.strings[name].length > 0) {
      targets[name] = ptr(resolver.strings[name][0]);
    }
    resolver.xrefs[name] = [];
  }
  const names = Object.keys(targets);
  const ranges = moduleRanges(module, 'r-x');
  let patternIndex = 0;
  function nextPattern() {
    if (patternIndex >= LEA_PATTERNS.length) { complete(); return; }
    const descriptor = LEA_PATTERNS[patternIndex++];
    scanRanges(ranges, descriptor.pattern, (match, range) => {
      try {
        const displacement = match.add(descriptor.displacement).readS32();
        const target = match.add(descriptor.target).add(displacement);
        for (const name of names) {
          if (target.equals(targets[name])) {
            const rows = resolver.xrefs[name];
            if (rows.length >= 32) continue;
            rows.push({
              address: match.toString(),
              target: target.toString(),
              pattern: descriptor.pattern,
              range: {base: range.base.toString(), size: range.size}
            });
          }
        }
      } catch (_) {}
    }, nextPattern);
  }
  nextPattern();
}

function startResolve() {
  if (resolver.phase !== 'idle') return status();
  const module = hostModule();
  if (!module) {
    resolver.phase = 'error';
    resolver.error = 'synthv-studio.exe module was not found';
    resolver.done = true;
    return status();
  }
  resolver.phase = 'signatures';
  resolver.startedAt = Date.now();
  scanAllSignatures(module, () => {
    resolver.phase = 'binding-strings';
    scanAllStrings(module, () => {
      resolver.phase = 'binding-xrefs';
      scanXrefs(module, () => {
        resolver.phase = 'done';
        resolver.done = true;
      });
    });
  });
  return status();
}

function status() {
  const module = hostModule();
  return {
    phase: resolver.phase,
    done: resolver.done,
    error: resolver.error,
    elapsedMs: resolver.startedAt ? Date.now() - resolver.startedAt : 0,
    scannedBytes: resolver.scannedBytes,
    pid: Process.id,
    module: module ? {name: module.name, path: module.path, base: module.base.toString(), size: module.size} : null,
    signatures: resolver.found,
    bindingStrings: resolver.strings,
    bindingXrefs: resolver.xrefs,
    capture: {
      armed: capture.armed,
      hooked: capture.hooked,
      states: capture.states.slice(),
      eventCount: capture.events.length
    }
  };
}

function stateCandidate(value) {
  try {
    if (!value || value.compare(ptr('0x10000')) <= 0) return null;
    const range = Process.findRangeByAddress(value);
    if (!range || range.protection.indexOf('rw') < 0) return null;
    return value.toString();
  } catch (_) { return null; }
}

function record(name, args) {
  if (capture.events.length >= capture.maxEvents) return;
  const row = {name, tid: Process.getCurrentThreadId(), address: capture.hooked[name] || null};
  try { row.arg0 = args[0].toString(); } catch (_) {}
  const candidate = stateCandidate(args[0]);
  if (candidate) {
    row.state = candidate;
    if (capture.states.indexOf(candidate) < 0 && capture.states.length < capture.maxStates) capture.states.push(candidate);
  }
  capture.events.push(row);
  emit({kind: 'lua-call', row});
}

function armOne(name, address) {
  if (!address || capture.hooked[name]) return;
  try {
    Interceptor.attach(ptr(address), {onEnter(args) { record(name, args); }});
    capture.hooked[name] = address;
  } catch (error) {
    capture.hooked[name] = 'error:' + String(error);
  }
}

function armCapture() {
  if (!resolver.done) return {armed: false, reason: 'resolve_abi must finish first', status: status()};
  armOne('lua_gettop', resolver.found.lua_gettop && resolver.found.lua_gettop[0]);
  armOne('lua_settop', resolver.found.lua_settop && resolver.found.lua_settop[0]);
  armOne('lua_pcallk', resolver.found.lua_pcallk && resolver.found.lua_pcallk[0]);
  capture.armed = true;
  return status();
}

rpc.exports = {
  hostInfo() {
    const module = hostModule();
    return {
      transport: 'frida-attach',
      businessDispatch: 'none',
      pid: Process.id,
      arch: Process.arch,
      host: module ? {name: module.name, path: module.path, base: module.base.toString(), size: module.size} : null
    };
  },
  startResolve,
  abiStatus: status,
  armCapture,
  captureStatus() {
    return {armed: capture.armed, hooked: capture.hooked, states: capture.states.slice(), events: capture.events.slice()};
  },
  clearCapture() {
    capture.states = [];
    capture.events = [];
    return {armed: capture.armed, hooked: capture.hooked};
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
    return {
        "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, indent=2)}],
        "isError": is_error,
    }


def request_method(request: dict[str, Any]) -> str | None:
    method = request.get("method")
    return method if isinstance(method, str) else None


class NativeFridaSession:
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

    def resolve(self, timeout_ms: int) -> Any:
        self.script.exports_sync.start_resolve()
        deadline = time.monotonic() + timeout_ms / 1000.0
        result = self.script.exports_sync.abi_status()
        while not result.get("done") and time.monotonic() < deadline:
            time.sleep(0.05)
            result = self.script.exports_sync.abi_status()
        return result

    def abi_status(self) -> Any:
        return self.script.exports_sync.abi_status()

    def arm_capture(self) -> Any:
        return self.script.exports_sync.arm_capture()

    def capture_status(self) -> Any:
        return self.script.exports_sync.capture_status()

    def clear_capture(self) -> Any:
        return self.script.exports_sync.clear_capture()


def find_pid(process_name: str) -> int:
    matches = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name.lower() == process_name.lower()]
    if len(matches) != 1:
        raise RuntimeError(f"expected exactly one {process_name}, found {matches}")
    return matches[0]


def tool_definitions() -> list[dict[str, Any]]:
    return [
        {
            "name": "frida_host_identity",
            "description": "读取当前宿主身份、ASLR 基址和纯 Frida 传输状态。",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "frida_resolve_abi",
            "description": "动态解析当前宿主的 Lua 核心签名、脚本绑定字符串和代码交叉引用。",
            "inputSchema": {
                "type": "object",
                "properties": {"timeoutMs": {"type": "integer", "minimum": 100, "maximum": MAX_RESOLVE_MS}},
                "additionalProperties": False,
            },
        },
        {
            "name": "frida_abi_status",
            "description": "读取已启动的 2.3.0 ABI 解析进度和结果。",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "frida_capture_start",
            "description": "挂钩已解析的 Lua 核心入口，只捕获调用线程和候选 lua_State 指针。",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "frida_capture_status",
            "description": "读取 Lua 调用捕获结果；没有活动脚本时 states 可以为空。",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "frida_capture_clear",
            "description": "清空已捕获的只读事件和状态候选。",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    ]


def run(args: argparse.Namespace) -> int:
    pid = args.pid if args.pid is not None else find_pid(args.process_name)
    bridge = NativeFridaSession(pid)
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
                params = message.get("params")
                protocol = params.get("protocolVersion", "2024-11-05") if isinstance(params, dict) else "2024-11-05"
                write_message({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": protocol,
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "sv2-frida-native", "version": "0.1.0"},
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
                write_message(jsonrpc_error(request_id, -32601, f"unknown MCP method {method}"))
                continue
            params = message.get("params")
            name = params.get("name") if isinstance(params, dict) else None
            arguments = params.get("arguments", {}) if isinstance(params, dict) else {}
            if not isinstance(name, str) or not isinstance(arguments, dict):
                write_message(jsonrpc_error(request_id, -32602, "tools/call requires name and object arguments"))
                continue
            try:
                if name == "frida_host_identity":
                    value = bridge.host_info()
                elif name == "frida_resolve_abi":
                    timeout = arguments.get("timeoutMs", 10000)
                    if isinstance(timeout, bool) or not isinstance(timeout, int):
                        raise ValueError("timeoutMs must be an integer")
                    value = bridge.resolve(max(100, min(MAX_RESOLVE_MS, timeout)))
                elif name == "frida_abi_status":
                    value = bridge.abi_status()
                elif name == "frida_capture_start":
                    value = bridge.arm_capture()
                elif name == "frida_capture_status":
                    value = bridge.capture_status()
                elif name == "frida_capture_clear":
                    value = bridge.clear_capture()
                else:
                    raise ValueError(f"unknown tool {name}")
                write_message({"jsonrpc": "2.0", "id": request_id, "result": mcp_text(value)})
            except Exception as exc:
                write_message({"jsonrpc": "2.0", "id": request_id, "result": mcp_text({"error": str(exc)}, True)})
    finally:
        bridge.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, help="exact synthv-studio.exe PID")
    parser.add_argument("--process-name", default=DEFAULT_PROCESS)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
