#!/usr/bin/env python3
"""只读观察 2.3.0 当前命令分发和脚本入口边界。

该工具仅校验当前映像中的已记录函数序言并安装 Frida 观察钩子。它不调用
宿主业务函数、不发送桌面输入、不加载旧 adapter，也不把命令注册事件当成
业务执行证据。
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

# These are current-image RVAs recorded during the 2.3.0 static baseline pass.
# The Frida script verifies each prologue before installing a hook.
TARGETS = {
    "command_dispatch": (0x8AF940, "48 89 5c 24 08 55 56 57 48 83 ec 70 41 8b f8 48"),
    "command_invoke": (0xCA2EC0, "40 55 53 56 57 41 54 41 55 41 56 41 57 48 8d ac"),
    "script_entry_create": (0x9E6CB0, "48 89 5c 24 18 55 56 57 41 54 41 55 41 56 41 57"),
    "script_entry_run": (0x9E8080, "48 89 5c 24 10 48 89 74 24 18 57 48 81 ec 80 00"),
    "script_manager_load": (0x9E9170, "48 89 5c 24 10 48 89 74 24 18 48 89 7c 24 20"),
    "script_entry_select": (0x9E9FE0, "48 89 5c 24 10 4c 89 44 24 18 55 56 57 41 54 41"),
    "project_sequence_parser": (0xA85F60, "48 89 5c 24 18 55 56 57 41 54 41 55 41 56 41 57"),
    "project_file_error_path": (0xA489F0, "48 89 5c 24 08 48 89 74 24 10 48 89 7c 24 18 55"),
    "script_manager_iterate": (0xBD83A0, "48 89 5c 24 10 48 89 74 24 18 48 89 7c 24 20 55"),
    "script_manager_init": (0x9EA360, "48 89 5c 24 10 48 89 6c 24 18 48 89 74 24 20 57"),
    "app_script_manager_ctor": (0x8712F0, "48 89 5c 24 10 48 89 74 24 18 48 89 7c 24 20 55"),
    "component_post_script_manager": (0xC1B420, "48 89 5c 24 08 55 56 57 41 54 41 55 41 56 41 57"),
    "command_action_rescan": (0xC1EDB0, "40 53 48 83 ec 20 48 8b 41 08 48 8b d9 48 8b 88"),
    "script_refresh_context": (0x8788A0, "48 8b c4 48 89 58 20 55 56 57 41 54 41 55 41 56"),
    "command_register": (0x8E4AE0, "4c 8b dc 49 89 5b 10 49 89 73 20 57 48 81 ec a0 00"),
    "script_action_setup": (0xC1B150, "48 89 5c 24 20 55 56 57 41 54 41 55 41 56 41 57 48 8d 6c 24 d9"),
}

FRIDA_SOURCE = r"""
'use strict';

const TARGETS = %s;
const ENABLE_REFRESH_TRIGGER = false;
const ENABLE_COMPONENT_TRIGGER = false;
const ENABLE_COMMAND_TRIGGER = false;
const MAX_EVENTS = 512;
const state = {
  pid: Process.id,
  host: null,
  modules: [],
  baseline: {},
  hooks: {},
  registry: null,
  manager: null,
  triggered: false,
  officialTriggered: false,
  legacyObserved: false,
  componentReady: false,
  refreshAfterReady: 0,
  commandTable: null,
  commandContext: null,
  pendingCommand: false,
  exceptions: [],
  events: [],
};

function text(value) { try { return value.toString(); } catch (_) { return null; } }
function readable(value, size) {
  try {
    if (!value || value.isNull()) return false;
    const range = Process.findRangeByAddress(value);
    return !!range && range.protection.indexOf('r') >= 0 &&
      value.add(size || 1).compare(range.base.add(range.size)) <= 0;
  } catch (_) { return false; }
}
function safePointer(value) {
  try { return readable(value, Process.pointerSize) ? value.readPointer() : null; } catch (_) { return null; }
}
function safeU32(value) {
  try { return readable(value, 4) ? value.readU32() : null; } catch (_) { return null; }
}
function scalarU32(value) {
  try { return value.toUInt32(); } catch (_) { return null; }
}
function safeU8(value) {
  try { return readable(value, 1) ? value.readU8() : null; } catch (_) { return null; }
}
function vectorSummary(value) {
  const start = safePointer(value);
  const end = safePointer(value.add(8));
  const row = { container: text(value), start: text(start), end: text(end), marker30: safeU8(value.add(0x30)), lastU32: null };
  try {
    if (start && end && end.compare(start) > 0 && end.sub(start).toUInt32() <= 0x1000) row.lastU32 = safeU32(end.sub(4));
  } catch (_) {}
  return row;
}
function safeHex(value, size) {
  try {
    if (!readable(value, size)) return null;
    const bytes = new Uint8Array(value.readByteArray(size));
    return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join(' ');
  } catch (_) { return null; }
}
function safeAscii(value, max) {
  try {
    if (!readable(value, 1)) return null;
    const bytes = new Uint8Array(value.readByteArray(max));
    let end = 0;
    while (end < bytes.length && bytes[end] >= 0x20 && bytes[end] < 0x7f) end++;
    if (!end) return null;
    return String.fromCharCode.apply(null, Array.from(bytes.slice(0, end)));
  } catch (_) { return null; }
}
function record(kind, row) {
  if (state.events.length >= MAX_EVENTS) return;
  state.events.push(Object.assign({ kind: kind, tid: Process.getCurrentThreadId() }, row || {}));
}
Process.setExceptionHandler(function (details) {
  const context = details.context || {};
  const row = {
    type: details.type || null,
    address: text(details.address),
    memoryOperation: details.memory ? details.memory.operation : null,
    memoryAddress: details.memory ? text(details.memory.address) : null,
    pc: text(context.pc),
    sp: text(context.sp),
    tid: Process.getCurrentThreadId()
  };
  state.exceptions.push(row);
  send({ type: 'native_exception', payload: row });
  return false;
});
function moduleForHost() {
  return Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
}
function tableSummary(table) {
  const result = { table: text(table), count: null, entries: null, rows: [] };
  if (!table || !readable(table, 0x28)) return result;
  result.count = safeU32(table.add(0x24));
  const array = safePointer(table.add(0x18));
  result.entries = text(array);
  if (!array || !result.count || result.count < 1 || result.count > 128 || !readable(array, result.count * Process.pointerSize)) return result;
  for (let i = 0; i < result.count; i++) {
    const entry = safePointer(array.add(i * Process.pointerSize));
    if (!entry || !readable(entry, 0x38)) continue;
    const id = safeU32(entry);
    result.rows.push({
      index: i,
      entry: text(entry),
      id: id,
      idHex: id === null ? null : '0x' + id.toString(16),
      fields: {
        p08: text(safePointer(entry.add(0x08))),
        p10: text(safePointer(entry.add(0x10))),
        p18: text(safePointer(entry.add(0x18))),
        p20: text(safePointer(entry.add(0x20))),
        u30: safeU32(entry.add(0x30))
      },
      bytes: safeHex(entry, 0x38)
    });
  }
  return result;
}
function verifyTarget(module, name, spec) {
  const offset = spec[0];
  const pattern = spec[1];
  const address = module.base.add(offset);
  const row = { rva: '0x' + offset.toString(16), address: text(address), pattern: pattern, matched: false };
  try {
    const hits = Memory.scanSync(address, 0x80, pattern);
    row.matched = hits.some(hit => hit.address.equals(address));
    row.actual = safeHex(address, 16);
  } catch (error) { row.error = String(error); }
  state.baseline[name] = row;
  return row.matched ? address : null;
}
function attach(name, address, onEnter, onLeave) {
  if (!address) return;
  try {
    Interceptor.attach(address, { onEnter: onEnter, onLeave: onLeave });
    state.hooks[name] = text(address);
  } catch (error) { state.errors.push(name + ': ' + String(error)); }
}
function argsRow(args, count) {
  const row = {};
  for (let i = 0; i < count; i++) row['arg' + i] = text(args[i]);
  return row;
}
function resolve() {
  const module = moduleForHost();
  if (!module) { state.errors.push('synthv-studio.exe was not found'); return; }
  state.host = { name: module.name, path: module.path, base: text(module.base), size: module.size, arch: Process.arch };
  state.modules = Process.enumerateModules().map(m => ({ name: m.name, path: m.path, base: text(m.base), size: m.size }));
  const addresses = {};
  for (const [name, spec] of Object.entries(TARGETS)) addresses[name] = verifyTarget(module, name, spec);

  attach('command_dispatch', addresses.command_dispatch, function (args) {
    const row = Object.assign(argsRow(args, 3), {
      commandId: safeU32(args[2]),
      commandIdHex: safeU32(args[2]) === null ? null : '0x' + safeU32(args[2]).toString(16),
      commandTable: text(args[1]),
      table: tableSummary(args[1]),
      hostContext: text(args[0])
    });
    this.row = row;
    record('command_dispatch', row);
  });
  attach('command_invoke', addresses.command_invoke, function (args) {
    this.row = Object.assign(argsRow(args, 4), { table: tableSummary(args[1]), commandId: safeU32(args[2]) });
    record('command_invoke', this.row);
  });
  attach('command_register', addresses.command_register, function (args) {
    this.table = args[0];
    this.beforeCount = safeU32(args[0].add(0x0c));
    this.id = scalarU32(args[1]);
    this.action = args[2];
    if (this.id === 5 && !state.commandContext) {
      state.commandTable = this.table;
      state.commandContext = safePointer(this.action.add(8));
    }
    record('command_register_enter', {
      table: text(this.table),
      id: this.id,
      beforeCount: this.beforeCount,
      action: text(this.action),
      actionVtable: text(safePointer(this.action)),
      actionOwner: text(safePointer(this.action.add(8))),
      actionBytes: safeHex(this.action, 0x40)
    });
  }, function () {
    try {
      const array = safePointer(this.table);
      const count = safeU32(this.table.add(0x0c));
      const entry = array && this.beforeCount !== null ? array.add(this.beforeCount * 0x48) : null;
      record('command_register_leave', {
        table: text(this.table),
        id: this.id,
        count: count,
        entry: text(entry),
        entryVtable: entry ? text(safePointer(entry.add(8))) : null,
        entryOwner: entry ? text(safePointer(entry.add(16))) : null,
        entryBytes: entry ? safeHex(entry, 0x48) : null
      });
    } catch (error) { state.errors.push('command_register.leave: ' + String(error)); }
  });
  attach('script_action_setup', addresses.script_action_setup, function (args) {
    const owner = args[0];
    if (!state.commandContext) {
      state.commandContext = args[1];
      state.commandTable = safePointer(safePointer(owner.add(0x58)));
    }
    record('script_action_setup', {
      owner: text(owner),
      actionRegistry: text(safePointer(owner.add(0x1d8))),
      commandTable58: text(safePointer(owner.add(0x58))),
      component1c8: text(safePointer(owner.add(0x1c8))),
      state1e0: text(safePointer(owner.add(0x1e0))),
      args: argsRow(args, 3)
    });
  });

  attach('app_script_manager_ctor', addresses.app_script_manager_ctor, function (args) {
    this.app = args[0];
    const row = Object.assign(argsRow(args, 4), { target: 'app_script_manager_ctor' });
    this.row = row;
    row.enterManager = text(safePointer(args[0].add(0x6f8)));
    record('app_script_manager_ctor', row);
  }, function () {
    try {
      const app = this.app;
      const registry = safePointer(app.add(0x700));
      const manager = safePointer(app.add(0x6f8));
      state.registry = registry ? text(registry) : null;
      state.manager = manager ? text(manager) : null;
      const registryVtable = registry ? safePointer(registry) : null;
      const managerVtable = manager ? safePointer(manager) : null;
      const leave = {
        app: text(app),
        registry: text(registry),
        registryVtable: text(registryVtable),
        registryEntries: registry ? text(safePointer(registry.add(0x48))) : null,
        registryEntryCount: registry ? safeU32(registry.add(0x54)) : null,
        registryEntryCapacity: registry ? safeU32(registry.add(0x50)) : null,
        manager: text(manager),
        managerVtable: text(managerVtable),
        managerEntries: manager ? text(safePointer(manager.add(0x48))) : null,
        managerEntryCount: manager ? safeU32(manager.add(0x54)) : null,
        managerEntryCapacity: manager ? safeU32(manager.add(0x50)) : null,
        managerSubsystem: manager ? text(safePointer(manager.add(0x20))) : null
      };
      record('app_script_manager_ctor_leave', leave);
      for (const vtable of [registryVtable, managerVtable]) {
        if (!vtable) continue;
        for (let i = 0; i < 32; i++) {
          const fn = safePointer(vtable.add(i * Process.pointerSize));
          if (!fn) continue;
          let range = null;
          try { range = Process.findRangeByAddress(fn); } catch (_) {}
          if (!range || range.protection.indexOf('x') < 0) continue;
          attach('script_manager_vtable_' + i, fn, function (args) {
            const self = text(args[0]);
            if (self !== state.registry && self !== state.manager) return;
            record('script_manager_vtable', { slot: i, function: text(fn), arg0: self, arg1: text(args[1]), arg2: text(args[2]) });
          });
        }
      }
    } catch (error) { state.errors.push('app_script_manager_ctor.leave: ' + String(error)); }
  });
  attach('component_post_script_manager', addresses.component_post_script_manager, function (args) {
    this.component = args[0];
    record('component_post_script_manager', Object.assign(argsRow(args, 3), { target: 'component_post_script_manager' }));
  }, function () {
    try {
      const component = this.component;
      const app = safePointer(component.add(0x1c8));
      const manager = app ? safePointer(app.add(0x6f8)) : null;
      state.manager = manager ? text(manager) : state.manager;
      record('component_post_script_manager_leave', { component: text(component), app: text(app), manager: text(manager), tid: Process.getCurrentThreadId() });
      record('component_post_script_manager_fields', {
        appP58: text(safePointer(app.add(0x58))),
        appP148: text(safePointer(app.add(0x148))),
        appP6f8: text(safePointer(app.add(0x6f8))),
        appP700: text(safePointer(app.add(0x700)))
      });
      state.componentReady = true;
      if (manager && !state.legacyObserved) {
        state.legacyObserved = true;
        record('legacy_manager_trigger_skipped', {
          manager: text(manager),
          tid: Process.getCurrentThreadId(),
          reason: 'current 2.3 path uses context+0x6b8; no direct call from app+0x6f8'
        });
      }
      if (ENABLE_COMPONENT_TRIGGER && manager && !state.officialTriggered) {
        state.officialTriggered = true;
        try {
          const runLoad = new NativeFunction(addresses.script_manager_load, 'void', ['pointer']);
          runLoad(manager);
          record('script_manager_load_triggered', {
            manager: text(manager),
            tid: Process.getCurrentThreadId(),
            trigger: 'component_post_script_manager_leave'
          });
        } catch (error) {
          state.errors.push('script_manager_load.component_trigger: ' + String(error));
        }
      }
      const actionVtable = module.base.add(0x14f01d0);
      const actionObjects = [];
      try {
        for (const range of Process.enumerateRanges('rw-')) {
          if (actionObjects.length >= 32) break;
          if (range.size > 0x4000000) continue;
          for (const hit of Memory.scanSync(range.base, range.size, actionVtable.toMatchPattern())) {
            actionObjects.push({ object: text(hit.address), vtable: text(actionVtable), p08: text(safePointer(hit.address.add(8))) });
            if (actionObjects.length >= 32) break;
          }
        }
      } catch (error) { state.errors.push('command_action_vtable.scan: ' + String(error)); }
      record('command_action_vtable_scan', { vtable: text(actionVtable), objects: actionObjects });
    } catch (error) { state.errors.push('component_post_script_manager.leave: ' + String(error)); }
  });
  attach('script_refresh_context', addresses.script_refresh_context, function (args) {
    const context = args[0];
    const manager = safePointer(context.add(0x6b8));
    const stateObject = safePointer(context.add(0x6d0));
    const project = safePointer(context.add(0x2aa8));
    this.manager = manager;
    if (state.componentReady) state.refreshAfterReady++;
    this.row = Object.assign(argsRow(args, 4), {
      target: 'script_refresh_context',
      context: text(context),
      contextManager6b8: text(manager),
      contextState6d0: text(stateObject),
      contextProject2aa8: text(project),
      contextProjectId30: project ? safeU32(project.add(0x30)) : null,
      contextStateMarker18: stateObject ? safeU32(stateObject.add(0x18)) : null,
      inputVector: vectorSummary(args[1]),
      inputMarker30: safeU8(args[1].add(0x30))
    });
    record('script_refresh_context', this.row);
    if (ENABLE_COMMAND_TRIGGER && state.pendingCommand && !state.officialTriggered && state.commandTable && state.commandContext) {
      state.officialTriggered = true;
      state.pendingCommand = false;
      try {
        const dispatch = new NativeFunction(addresses.command_dispatch, 'void', ['pointer', 'pointer', 'uint32']);
        dispatch(state.commandContext, state.commandTable, 5);
        record('command_dispatch_triggered', {
          context: text(state.commandContext),
          table: text(state.commandTable),
          tableSummary: tableSummary(state.commandTable),
          commandId: 5,
          tid: Process.getCurrentThreadId(),
          refreshAfterReady: state.refreshAfterReady,
          trigger: 'next_script_refresh_context_enter'
        });
      } catch (error) {
        state.errors.push('command_dispatch.trigger: ' + String(error));
      }
    }
  }, function () {
    if (ENABLE_COMMAND_TRIGGER && state.componentReady && state.refreshAfterReady >= 10 && !state.officialTriggered && state.commandTable && state.commandContext) {
      state.pendingCommand = true;
    }
  });
  attach('command_action_rescan', addresses.command_action_rescan, function (args) {
    record('command_action_rescan', Object.assign(argsRow(args, 3), { target: 'command_action_rescan' }));
  });
  for (const name of ['script_entry_create', 'script_entry_run', 'script_manager_load', 'script_entry_select', 'project_sequence_parser', 'project_file_error_path', 'script_manager_iterate', 'script_manager_init']) {
    attach(name, addresses[name], function (args) {
      this.row = Object.assign(argsRow(args, 4), { target: name });
      record(name, this.row);
    });
}
  }
resolve();
rpc.exports = {
  status() { return state; }
};
""" % json.dumps(TARGETS)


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
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline:
                try:
                    session = frida.attach(process.pid)
                    break
                except (frida.ProcessNotFoundError, frida.ProcessNotRespondingError):
                    time.sleep(0.01)
            if session is None:
                raise RuntimeError("unable to attach to the exact spawned host")
        else:
            session = frida.attach(args.pid)
        script = session.create_script(FRIDA_SOURCE)
        script.load()
        time.sleep(max(0.1, args.seconds))
        try:
            result = script.exports_sync.status()
        except Exception as error:
            result = {"error": str(error)}
        result["processExitCodeBeforeCleanup"] = process.poll() if process is not None else None
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": "captured",
            "pid": result.get("pid"),
            "baseline": result.get("baseline"),
            "events": len(result.get("events", [])),
            "errors": result.get("errors", []),
            "processExitCodeBeforeCleanup": result.get("processExitCodeBeforeCleanup"),
        }, ensure_ascii=False))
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
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--disable-adapter", action="store_true")
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
