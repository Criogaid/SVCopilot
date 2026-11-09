#!/usr/bin/env python3
"""启动 2.3.0 专用宿主并在最早 attach 窗口捕获 Lua 边界。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import frida

HOST = Path(r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe")
INSTALL_ADAPTER = HOST.with_name("dwmapi.dll")
DISABLED_ADAPTER = HOST.with_name("dwmapi.dll.pure-frida-disabled")

JS = r"""
'use strict';
const host = Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
const out = { pid: Process.id, host: null, modules: [], resolved: {}, events: [], states: [], errors: [] };
if (!host) { send(out); }
else {
  out.host = {path: host.path, base: host.base.toString(), size: host.size, arch: Process.arch};
  out.modules = Process.enumerateModules().filter(m => /dwmapi|synthv-studio/i.test(m.name)).map(m => ({name:m.name, path:m.path, base:m.base.toString(), size:m.size}));
  function first(pattern) {
    for (const range of host.enumerateRanges('r-x')) {
      try {
        const hits = Memory.scanSync(range.base, range.size, pattern);
        if (hits.length) return hits[0].address;
      } catch (_) {}
    }
    return null;
  }
  const gettop = first('48 8b 41 20 48 8b 51 10 48 2b 10 48 8d 42 f0 48 c1 f8 04 ff c8 c3');
  const pcall = first('40 56 57 41 56 48 83 ec 40 48 89 5c 24 60 4c 8d 71 10');
  out.resolved = {lua_gettop: gettop ? gettop.toString() : null, lua_pcallk: pcall ? pcall.toString() : null};
  function stateCandidate(value) {
    try {
      if (!value || value.compare(ptr('0x10000')) <= 0) return null;
      const r = Process.findRangeByAddress(value);
      if (!r || r.protection.indexOf('rw') < 0) return null;
      return value.toString();
    } catch (_) { return null; }
  }
  function record(kind, args) {
    if (out.events.length >= 256) return;
    const row = {kind, tid: Process.getCurrentThreadId()};
    try { row.arg0 = args[0].toString(); } catch (_) {}
    const state = stateCandidate(args[0]);
    if (state) { row.state = state; if (!out.states.includes(state) && out.states.length < 32) out.states.push(state); }
    out.events.push(row);
  }
  try { if (gettop) Interceptor.attach(gettop, {onEnter(args) { record('lua_gettop', args); }}); } catch (e) { out.errors.push('gettop:' + e); }
  try { if (pcall) Interceptor.attach(pcall, {onEnter(args) { record('lua_pcallk', args); }}); } catch (e) { out.errors.push('pcall:' + e); }
  send(out);
}
"""


def move_adapter_out() -> bool:
    if not INSTALL_ADAPTER.exists():
        return False
    if DISABLED_ADAPTER.exists():
        DISABLED_ADAPTER.unlink()
    INSTALL_ADAPTER.rename(DISABLED_ADAPTER)
    return True


def restore_adapter(moved: bool) -> None:
    if moved and DISABLED_ADAPTER.exists() and not INSTALL_ADAPTER.exists():
        DISABLED_ADAPTER.rename(INSTALL_ADAPTER)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path("captures/pure-frida-2.3/sample-project-copy.svp"))
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    moved = move_adapter_out()
    process: subprocess.Popen[bytes] | None = None
    session = None
    result: dict[str, Any] = {}
    started = time.time()
    try:
        process = subprocess.Popen([str(HOST), str(project)], cwd=str(HOST.parent), creationflags=0x00000008 | 0x00000200, close_fds=True)
        time.sleep(0.12)
        session = frida.attach(process.pid)
        script = session.create_script(JS)
        messages: list[dict[str, Any]] = []
        script.on("message", lambda message, data: messages.append(message.get("payload", {"error": message.get("description")})))
        script.load()
        time.sleep(max(0.1, args.seconds))
        result = messages[-1] if messages else {"error": "no Frida result"}
        result["startupSeconds"] = time.time() - started
        result["processExitCodeBeforeCleanup"] = process.poll()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "captured", "pid": process.pid, "events": len(result.get("events", [])), "states": result.get("states", []), "modules": result.get("modules", [])}, ensure_ascii=False))
        return 0
    finally:
        if session is not None:
            try: session.detach()
            except Exception: pass
        if process is not None and process.poll() is None:
            process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
        restore_adapter(moved)


if __name__ == "__main__":
    raise SystemExit(main())
