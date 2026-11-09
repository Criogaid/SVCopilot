#!/usr/bin/env python3
"""Bounded Frida resolver for the Synthesizer V 2.3 runtime.

This helper only resolves and observes the current host. It deliberately does
not load the sideload adapter, use the old RPC port, expose arbitrary native
calls, or scan the heap for guessed objects.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import frida


HOST = Path(r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe")
ADAPTER = HOST.with_name("dwmapi.dll")
DISABLED_ADAPTER = HOST.with_name("dwmapi.dll.pure-frida-disabled")
MAX_EVENTS = 512


FRIDA_SOURCE = r"""
'use strict';

const MAX_EVENTS = %d;
const state = {
  pid: Process.id,
  host: null,
  modules: [],
  resolved: {},
  current: {},
  events: [],
  states: {},
  envs: {},
  errors: [],
};

function emit(value) { try { send(value); } catch (_) {} }
function text(value) { try { return value.toString(); } catch (_) { return null; } }
function hostModule() {
  return Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
}
function rangeOf(value) {
  try { return Process.findRangeByAddress(value); } catch (_) { return null; }
}
function inWritableRange(value) {
  const r = rangeOf(value);
  return !!r && r.protection.indexOf('rw') >= 0;
}
function stateCandidate(value) {
  if (!value || value.isNull() || value.compare(ptr('0x10000')) <= 0) return null;
  return inWritableRange(value) ? text(value) : null;
}
function first(pattern) {
  const module = hostModule();
  if (!module) return null;
  for (const range of module.enumerateRanges('r-x')) {
    try {
      const hits = Memory.scanSync(range.base, range.size, pattern);
      if (hits.length) return hits[0].address;
    } catch (_) {}
  }
  return null;
}
function all(pattern, limit) {
  const module = hostModule();
  const result = [];
  if (!module) return result;
  for (const range of module.enumerateRanges('r-x')) {
    try {
      for (const hit of Memory.scanSync(range.base, range.size, pattern)) {
        result.push(hit.address);
        if (result.length >= limit) return result;
      }
    } catch (_) {}
  }
  return result;
}
function record(kind, row) {
  if (state.events.length >= MAX_EVENTS) return;
  state.events.push(Object.assign({ kind: kind, tid: Process.getCurrentThreadId() }, row || {}));
}
function installHook(name, address, onEnter, onLeave) {
  if (!address) return;
  try {
    Interceptor.attach(address, { onEnter, onLeave });
    state.resolved[name + '_hook'] = text(address);
  } catch (error) {
    state.errors.push(name + ': ' + String(error));
  }
}
function resolve() {
  const module = hostModule();
  if (!module) { state.errors.push('synthv-studio.exe was not found'); return; }
  state.host = { name: module.name, path: module.path, base: text(module.base), size: module.size, arch: Process.arch };
  state.modules = Process.enumerateModules().map(m => ({ name: m.name, path: m.path, base: text(m.base), size: m.size }));
  state.resolved.lua_gettop = first('48 8b 41 20 48 8b 51 10 48 2b 10 48 8d 42 f0 48 c1 f8 04 ff c8 c3');
  state.resolved.lua_settop = first('48 89 5c 24 08 57 48 83 ec 20 48 8b f9 48 63 da');
  state.resolved.lua_pcallk = first('40 56 57 41 56 48 83 ec 40 48 89 5c 24 60 4c 8d 71 10');
  const projectBodies = all('48 8b 49 08 48 8b 51 08 48 8b 01 48 8b 92 ?? ?? ?? ?? ff 50 08', 16);
  state.resolved.getProjectCandidates = projectBodies.map(address => {
    let documentOffset = null;
    try { documentOffset = address.add(14).readU32(); } catch (_) {}
    return { address: text(address), documentOffset };
  });
  const envCandidates = all('48 89 5c 24 10 48 89 6c 24 18 48 89 74 24 20 57 48 83 ec 50 48 8b 05 ?? ?? ?? ?? 48 33 c4 48 89 44 24 48 48 8b f1 48 89 4c 24 20 33 ed e8 ?? ?? ?? ?? 90 48 8d 05 ?? ?? ?? ?? 48 89 06 48 89 ae 80 00 00 00 48 89 ae 88 00 00 00 40 88 ae 90 00 00 00 48 c7 86 98 00 00 00 ff ff ff ff', 8);
  state.resolved.envCtorCandidates = envCandidates.map(text);
  state.current.getProject = state.resolved.getProjectCandidates.length === 1
    ? state.resolved.getProjectCandidates[0] : null;
  state.current.envCtor = state.resolved.envCtorCandidates.length === 1
    ? state.resolved.envCtorCandidates[0] : null;
  const gettop = state.resolved.lua_gettop ? ptr(state.resolved.lua_gettop) : null;
  const pcall = state.resolved.lua_pcallk ? ptr(state.resolved.lua_pcallk) : null;
  installHook('lua_gettop', gettop, function (args) {
    const candidate = stateCandidate(args[0]);
    this.row = { state: candidate, arg0: text(args[0]) };
    if (candidate) state.states[candidate] = (state.states[candidate] || 0) + 1;
  }, function (retval) {
    if (!this.row) return;
    this.row.result = retval.toInt32();
    record('lua_gettop', this.row);
  });
  installHook('lua_pcallk', pcall, function (args) {
    const candidate = stateCandidate(args[0]);
    this.row = { state: candidate, arg0: text(args[0]), nargs: args[1].toInt32(), nresults: args[2].toInt32() };
    if (candidate) state.states[candidate] = (state.states[candidate] || 0) + 1;
  }, function (retval) {
    if (!this.row) return;
    this.row.result = retval.toInt32();
    record('lua_pcallk', this.row);
  });
  if (state.current.getProject) {
    const address = ptr(state.current.getProject.address);
    installHook('getProject', address, function (args) {
      this.row = { arg0: text(args[0]), thread: Process.getCurrentThreadId() };
    }, function (retval) {
      if (!this.row) return;
      this.row.retval = text(retval);
      record('getProject', this.row);
    });
  }
  if (state.current.envCtor) {
    const address = ptr(state.current.envCtor);
    installHook('envCtor', address, function (args) {
      this.row = { storage: text(args[0]) };
    }, function (retval) {
      if (!this.row) return;
      const env = retval;
      let vtable = null;
      try { vtable = env.readPointer(); } catch (_) {}
      const row = { storage: this.row.storage, env: text(env), vtable: text(vtable) };
      if (vtable) {
        try { row.slot9 = text(vtable.add(72).readPointer()); } catch (_) {}
        try { row.slot15 = text(vtable.add(120).readPointer()); } catch (_) {}
      }
      state.envs[text(env)] = row;
      record('envCtor', row);
    });
  }
}
let resolveAttempts = 0;
function resolveWhenReady() {
  if (hostModule()) { resolve(); emit(state); return; }
  if (++resolveAttempts >= 200) { state.errors.push('synthv-studio.exe module was not found after attach'); emit(state); return; }
  setTimeout(resolveWhenReady, 10);
}
rpc.exports = {
  status() { return state; },
  contextStatus() {
    return {
      host: state.host,
      resolved: state.resolved,
      current: state.current,
      events: state.events.slice(),
      states: state.states,
      envs: state.envs,
      errors: state.errors,
    };
  },
};
resolveWhenReady();
""" % MAX_EVENTS


def move_adapter() -> bool:
    if not ADAPTER.exists():
        return False
    if DISABLED_ADAPTER.exists():
        DISABLED_ADAPTER.unlink()
    ADAPTER.rename(DISABLED_ADAPTER)
    return True


def restore_adapter(moved: bool) -> None:
    if moved and DISABLED_ADAPTER.exists() and not ADAPTER.exists():
        DISABLED_ADAPTER.rename(ADAPTER)


def run(args: argparse.Namespace) -> int:
    if args.pid is None and not HOST.is_file():
        raise FileNotFoundError(str(HOST))
    moved = move_adapter() if args.disable_adapter else False
    process: subprocess.Popen[bytes] | None = None
    session = None
    try:
        if args.pid is None:
            process = subprocess.Popen(
                [str(HOST)],
                cwd=str(HOST.parent),
                creationflags=0x00000008 | 0x00000200,
            )
            time.sleep(0.12)
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline:
                try:
                    session = frida.attach(process.pid)
                    break
                except frida.ProcessNotFoundError:
                    time.sleep(0.01)
                except frida.ProcessNotRespondingError:
                    time.sleep(0.01)
            if session is None:
                raise RuntimeError("unable to attach to the exact spawned host")
        else:
            session = frida.attach(args.pid)
        messages: list[Any] = []
        script = session.create_script(FRIDA_SOURCE)
        script.on("message", lambda message, data: messages.append(
            message.get("payload") if message.get("type") == "send" else
            {"error": message.get("description"), "stack": message.get("stack")}
        ))
        script.load()
        time.sleep(max(0.1, args.seconds))
        result = messages[-1] if messages else {"error": "resolver produced no result"}
        if isinstance(result, dict):
            result["processExitCode"] = process.poll() if process is not None else None
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0
    finally:
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        restore_adapter(moved)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--disable-adapter", action="store_true")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
