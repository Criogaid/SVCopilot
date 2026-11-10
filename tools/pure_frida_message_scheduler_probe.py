#!/usr/bin/env python3
"""通过宿主自身 Windows 消息泵验证纯 Frida GUI 调度边界。"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import frida

from pure_frida_command_dispatch_probe import HOST, move_adapter, restore_adapter

def process_exit_code(pid: int | None) -> int | None:
    if pid is None or os.name != 'nt':
        return None
    import ctypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    kernel32.GetExitCodeProcess.restype = ctypes.c_int
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_int
    handle = kernel32.OpenProcess(0x1000, 0, pid)
    if not handle:
        return None
    code = ctypes.c_uint32()
    try:
        return int(code.value) if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)) else None
    finally:
        kernel32.CloseHandle(handle)


FRIDA_SOURCE = r"""
'use strict';

const TARGETS = %s;
const MAX_EVENTS = 512;
const state = {
  pid: Process.id,
  host: null,
  baseline: {},
  dynamicCode: {},
  hooks: {},
  events: [],
  errors: [],
  exceptions: [],
  context: null,
  latestRefreshContext: null,
  lastLuaStateByThread: {},
  table: null,
  commandAction: null,
  commandOwner: null,
  actionVtable: null,
  scriptTable: null,
  entries: [],
  stage: 0,
  firstEntry: null,
  executeEntry: true,
  scheduler: null,
  dispatched: false,
  msg: null,
  oldProc: null,
  wndProc: null,
  enumCallback: null,
  registered: false,
  runLoad: false,
  enableDispatch: true,
  requestedSlot: 0x10,
  requestedSlots: [0x10],
  requestedPath: null,
  requestedProject: null,
  historyRoundtrip: false,
  historyDone: false,
  componentTriggerDone: false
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
function safeU8(value) {
  try { return readable(value, 1) ? value.readU8() : null; } catch (_) { return null; }
}
function probeLuaStateSources(sources, luaGetTop) {
  const candidates = [];
  let getTop = null;
  try { if (luaGetTop) getTop = new NativeFunction(luaGetTop, 'int', ['pointer']); } catch (_) {}
  const seenPointers = {};
  const seenSources = {};
  const queue = (sources || []).filter(value => value && !value.isNull()).map(value => ({ value: value, depth: 0 }));
  for (let qi = 0; qi < queue.length && qi < 12; qi++) {
    const source = queue[qi].value;
    const depth = queue[qi].depth;
    if (!source || source.isNull() || seenSources[text(source)]) continue;
    seenSources[text(source)] = true;
    for (let offset = -0x20; offset <= 0x100; offset += Process.pointerSize) {
      const address = offset < 0 ? source.sub(-offset) : source.add(offset);
      const candidate = safePointer(address);
      if (!candidate || seenPointers[text(candidate)]) continue;
      seenPointers[text(candidate)] = true;
      const candidateRange = Process.findRangeByAddress(candidate);
      if (!candidateRange || candidateRange.protection.indexOf('rw') < 0) continue;
      const candidateModule = Process.findModuleByAddress(candidate);
      if (candidateModule && /synthv-studio\.exe/i.test(candidateModule.name)) continue;
      if (depth < 2 && readable(candidate, 0x180) && queue.length < 12) queue.push({ value: candidate, depth: depth + 1 });
      try {
        const stackHolder = safePointer(candidate.add(0x20));
        const stack = stackHolder ? safePointer(stackHolder) : null;
        const top = safePointer(candidate.add(0x10));
        if (!stack || !top) continue;
        const stackRange = Process.findRangeByAddress(stack);
        const topRange = Process.findRangeByAddress(top);
        if (!stackRange || !topRange || stackRange.protection.indexOf('r') < 0 || topRange.protection.indexOf('r') < 0) continue;
        const delta = top.sub(stack).toInt32();
        if (delta < 0 || delta > 0x10000 || (delta %% 16) !== 0) continue;
        const row = { source: text(source), depth: depth, offset: offset, state: text(candidate), stack: text(stack), topPointer: text(top), delta: delta, shapeTop: (delta / 16) - 2 };
        if (getTop && row.shapeTop >= 0 && row.shapeTop <= 128) { try { row.officialTop = getTop(candidate); } catch (error) { row.officialTopError = String(error); } }
        candidates.push(row);
        if (candidates.length >= 32) return candidates;
      } catch (_) {}
    }
  }
  return candidates;
}
function scalarU32(value) { try { return value.toUInt32(); } catch (_) { return null; } }
function findLiveAction(owner, id, vtable) {
  try {
    const registry = safePointer(owner.add(0x1d8));
    const entries = registry ? safePointer(registry) : null;
    const count = registry ? safeU32(registry.add(0xc)) : null;
    if (!entries || count === null || count < 0 || count > 64) return null;
    for (let i = 0; i < count; i++) {
      const entry = entries.add(i * 0x48);
      if (safeU32(entry) !== id) continue;
      for (let offset = 0; offset <= 0x40; offset += 8) {
        const candidate = safePointer(entry.add(offset));
        if (!candidate) continue;
        const candidateVtable = safePointer(candidate);
        if (candidateVtable && candidateVtable.equals(vtable)) return candidate;
      }
    }
  } catch (_) {}
  return null;
}
function safeHex(value, size) {
  try {
    if (!readable(value, size)) return null;
    return Array.from(new Uint8Array(value.readByteArray(size)), b => b.toString(16).padStart(2, '0')).join(' ');
  } catch (_) { return null; }
}
function decodeVar(value) {
  if (!value) return null;
  return {
    address: text(value),
    bytes: safeHex(value, 0x20),
    tag: safeU32(value.add(8)),
    valuePointer: text(safePointer(value.add(0x10))),
    valueBytes: safeHex(value.add(0x10), 8)
  };
}
function luaStackSnapshot(candidate) {
  if (!candidate || !candidate.state || !candidate.stack || !candidate.topPointer) return null;
  try {
    const base = ptr(candidate.stack);
    const top = ptr(candidate.topPointer);
    const count = Math.min(16, Math.max(0, Number(candidate.shapeTop) || 0));
    const start = top.sub(count * 16);
    const cells = [];
    for (let i = 0; i < count; i++) {
      const cell = start.add(i * 16);
      cells.push({ index: i, address: text(cell), bytes: safeHex(cell, 16), tag: safeU32(cell.add(8)), value: text(safePointer(cell)) });
    }
    return { state: candidate.state, stackBase: text(base), topPointer: text(top), top: count, cells: cells };
  } catch (error) {
    return { state: candidate.state, error: String(error) };
  }
}
function safeUtf8(value, max) {
  try {
    const range = Process.findRangeByAddress(value);
    if (!range || range.protection.indexOf('r') < 0) return null;
    const offset = value.sub(range.base).toUInt32();
    const length = Math.min(max || 256, Math.max(0, range.size - offset));
    if (length < 1) return null;
    const bytes = new Uint8Array(value.readByteArray(length));
    let end = 0;
    while (end < bytes.length && bytes[end] !== 0) end++;
    if (end < 1) return null;
    return String.fromCharCode.apply(null, Array.from(bytes.slice(0, end)));
  } catch (_) { return null; }
}
function pointerStrings(value, size) {
  const out = [];
  try {
    if (!readable(value, size)) return out;
    const bytes = new Uint8Array(value.readByteArray(size));
    let start = -1;
    const flush = (end) => {
      if (start < 0) return;
      if (end - start >= 4) {
        const chars = [];
        for (let i = start; i < end; i++) chars.push(String.fromCharCode(bytes[i]));
        out.push({ offset: start, text: chars.join('') });
      }
      start = -1;
    };
    for (let i = 0; i <= bytes.length; i++) {
      const printable = i < bytes.length && bytes[i] >= 0x20 && bytes[i] <= 0x7e;
      if (printable) {
        if (start < 0) start = i;
      } else flush(i);
    }
    for (let offset = 0; offset + Process.pointerSize <= size && out.length < 32; offset += Process.pointerSize) {
      const candidate = safePointer(value.add(offset));
      const textValue = candidate ? safeUtf8(candidate, 256) : null;
      if (textValue && textValue.length >= 4 && /^[\\x20-\\x7e]+$/.test(textValue)) {
        out.push({ offset: offset, pointer: text(candidate), text: textValue });
      }
    }
  } catch (_) {}
  return out.slice(0, 32);
}
function record(kind, row) {
  if (state.events.length >= MAX_EVENTS) return;
  state.events.push(Object.assign({ kind: kind, tid: Process.getCurrentThreadId() }, row || {}));
}
function simpleManagerSnapshot(manager) {
  const row = { manager: text(manager), bytes: safeHex(manager, 0x200), indexBase: safeU32(manager.add(0x10)), sourcePointer: text(safePointer(manager.add(0x18))), sourceBytes: safeHex(safePointer(manager.add(0x18)), 0x400), entriesPointer: text(safePointer(manager.add(0x48))), count: safeU32(manager.add(0x54)), capacity: safeU32(manager.add(0x50)), entries: [] };
  const entries = safePointer(manager.add(0x48));
  if (!entries || row.count === null || row.count < 0 || row.count > 64) return row;
  for (let i = 0; i < row.count; i++) {
    const entry = safePointer(entries.add(i * Process.pointerSize));
    if (entry) row.entries.push({ index: i, id: row.indexBase === null ? null : row.indexBase + i, entry: text(entry), bytes: safeHex(entry, 0x400) });
  }
  return row;
}
function managerSnapshot(manager) {
  const row = { manager: text(manager), bytes: safeHex(manager, 0x100), source: text(safePointer(manager.add(0x18))), sourceBytes: safeHex(safePointer(manager.add(0x18)), 0x200), sourceStrings: pointerStrings(safePointer(manager.add(0x18)), 0x200), indexBase: safeU32(manager.add(0x10)), count: safeU32(manager.add(0x54)), capacity: safeU32(manager.add(0x50)), entries: [] };
  const entries = safePointer(manager.add(0x48));
  if (!entries || row.count === null || row.count < 0 || row.count > 64) return row;
  for (let i = 0; i < row.count; i++) {
    const entry = safePointer(entries.add(i * Process.pointerSize));
    if (!entry) continue;
    row.entries.push({ index: i, id: row.indexBase === null ? null : row.indexBase + i, entry: text(entry), bytes: safeHex(entry, 0x100), strings: pointerStrings(entry, 0x100), enabled: safeU8(entry.add(0x20)), field38: text(safePointer(entry.add(0x38))) });
  }
  return row;
}
function moduleForHost() {
  return Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
}
function firstPattern(module, pattern) {
  try {
    for (const range of module.enumerateRanges('r-x')) {
      const hits = Memory.scanSync(range.base, range.size, pattern);
      if (hits.length) return hits[0].address;
    }
  } catch (_) {}
  return null;
}
function findBodyByString(module, name) {
  const namePattern = Array.from(name).map(ch => ch.charCodeAt(0).toString(16).padStart(2, '0')).join(' ') + ' 00';
  const strings = [];
  try {
    for (const range of module.enumerateRanges('r--')) {
      for (const hit of Memory.scanSync(range.base, range.size, namePattern)) strings.push(hit.address);
    }
    for (const range of module.enumerateRanges('r-x')) {
      for (const candidate of Memory.scanSync(range.base, range.size, '48 89 5c 24 08')) {
        for (let offset = 0; offset < 0x300; ) {
          let instruction;
          try { instruction = Instruction.parse(candidate.address.add(offset)); } catch (_) { break; }
          if (instruction.mnemonic === 'lea' && instruction.opStr.indexOf('rdx') === 0) {
            const bytes = new Uint8Array(candidate.address.add(offset).readByteArray(instruction.size));
            if (bytes.length >= 7 && bytes[0] === 0x48 && bytes[1] === 0x8d && bytes[2] === 0x15) {
              const displacement = (bytes[3] | (bytes[4] << 8) | (bytes[5] << 16) | (bytes[6] << 24)) | 0;
              const target = candidate.address.add(offset + 7 + displacement);
              if (strings.some(value => value.equals(target))) return candidate.address;
            }
          }
          offset += instruction.size;
        }
      }
    }
  } catch (_) {}
  return null;
}
function findProjectOpenFast(module) {
  try {
    const namePatterns = ['2e 73 76 70 00', '2e 73 35 70 00'];
    const strings = [];
    for (const range of module.enumerateRanges('r--')) {
      for (const namePattern of namePatterns) {
        for (const hit of Memory.scanSync(range.base, range.size, namePattern)) strings.push(hit.address);
      }
    }
    const prologues = [
      '48 8b c4 48 89 58 10 48 89 70 18 48 89 78 20 55 41 54 41 55 41 56 41 57',
      '48 89 5c 24 08 48 89 54 24 10',
      '48 89 70 18 48 89 78 20 55 41 54 41 55 41 56 41 57 48 8d a8'
    ];
    for (const range of module.enumerateRanges('r-x')) {
      for (const lea of Memory.scanSync(range.base, range.size, '48 8d 15 ?? ?? ?? ??')) {
        const displacement = lea.address.add(3).readS32();
        const target = lea.address.add(7).add(displacement);
        if (!strings.some(value => value.equals(target))) continue;
        const begin = lea.address.sub(0x240);
        for (const prologue of prologues) {
          const hits = Memory.scanSync(begin, 0x240, prologue);
          if (hits.length) return hits[hits.length - 1].address;
        }
      }
    }
  } catch (_) {}
  return null;
}
function findNamedBody(module, prologue, name) {
  const namePattern = Array.from(name).map(ch => ch.charCodeAt(0).toString(16).padStart(2, '0')).join(' ') + ' 00';
  const strings = [];
  try {
    for (const range of module.enumerateRanges('r--')) {
      for (const hit of Memory.scanSync(range.base, range.size, namePattern)) strings.push(hit.address);
    }
  } catch (_) {}
  try {
    for (const range of module.enumerateRanges('r-x')) {
      for (const candidate of Memory.scanSync(range.base, range.size, prologue)) {
        for (const lea of Memory.scanSync(candidate.address, 0x180, '48 8d 15 ?? ?? ?? ??')) {
          const displacement = lea.address.add(3).readS32();
          const target = lea.address.add(7).add(displacement);
          if (strings.some(value => value.equals(target))) return candidate.address;
        }
      }
    }
  } catch (_) {}
  return findBodyByString(module, name);
}
function findAllNamedBodies(module, prologue, name) {
  const namePattern = Array.from(name).map(ch => ch.charCodeAt(0).toString(16).padStart(2, '0')).join(' ') + ' 00';
  const strings = [];
  const result = [];
  try {
    for (const range of module.enumerateRanges('r--')) {
      for (const hit of Memory.scanSync(range.base, range.size, namePattern)) strings.push(hit.address);
    }
    for (const range of module.enumerateRanges('r-x')) {
      for (const candidate of Memory.scanSync(range.base, range.size, prologue)) {
        for (const lea of Memory.scanSync(candidate.address, 0x180, '48 8d 15 ?? ?? ?? ??')) {
          const target = lea.address.add(7).add(lea.address.add(3).readS32());
          if (strings.some(value => value.equals(target)) && !result.some(value => value.equals(candidate.address))) result.push(candidate.address);
        }
      }
    }
  } catch (_) {}
  return result;
}
function findRelatedEntry(module, fragment, pattern, delta) {
  if (!fragment) return null;
  try {
    for (const range of module.enumerateRanges('r-x')) {
      for (const hit of Memory.scanSync(range.base, range.size, pattern)) {
        if (hit.address.add(delta).equals(fragment)) return hit.address;
      }
    }
  } catch (_) {}
  return null;
}
function verifyTarget(module, name, spec) {
  const address = module.base.add(spec[0]);
  const row = { rva: '0x' + spec[0].toString(16), address: text(address), pattern: spec[1], matched: false };
  try {
    const hits = Memory.scanSync(address, 0x80, spec[1]);
    row.matched = hits.some(hit => hit.address.equals(address));
    row.actual = safeHex(address, 16);
  } catch (error) { row.error = String(error); }
  state.baseline[name] = row;
  return row.matched ? address : null;
}
function findDirectCallers(module, target) {
  const rows = [];
  try {
    const bytes = new Uint8Array(module.base.readByteArray(module.size));
    for (let i = 0; i + 5 < bytes.length && rows.length < 32; i++) {
      if (bytes[i] !== 0xe8) continue;
      const raw = (bytes[i + 1] | (bytes[i + 2] << 8) | (bytes[i + 3] << 16) | (bytes[i + 4] << 24)) | 0;
      const callSite = module.base.add(i);
      const destination = module.base.add(i + 5 + raw);
      if (destination.equals(target)) rows.push({ rva: '0x' + i.toString(16), call: text(callSite), bytes: safeHex(callSite.sub(0x20), 0x80) });
    }
  } catch (error) { state.errors.push('findDirectCallers: ' + String(error)); }
  return rows;
}
function directCallTargets(address, maxBytes) {
  const result = [];
  if (!address) return result;
  try {
    let offset = 0;
    while (offset < (maxBytes || 0x300)) {
      const instruction = Instruction.parse(address.add(offset));
      const bytes = new Uint8Array(address.add(offset).readByteArray(instruction.size));
      if (bytes.length === 5 && bytes[0] === 0xe8) {
        const displacement = (bytes[1] | (bytes[2] << 8) | (bytes[3] << 16) | (bytes[4] << 24)) | 0;
        const target = address.add(offset + 5 + displacement);
        if (!result.some(value => value.equals(target))) result.push(target);
      }
      offset += instruction.size;
    }
  } catch (_) {}
  return result;
}
function pointerChain(value, depth) {
  const out = [];
  let current = value;
  for (let i = 0; i < (depth || 4); i++) {
    if (!current || current.isNull()) break;
    out.push({ address: text(current), bytes: safeHex(current, 0x80), next: text(safePointer(current)) });
    current = safePointer(current);
  }
  return out;
}
function pointerGraph(value, maxDepth) {
  const rows = [];
  const queue = [{ value: value, depth: 0 }];
  const seen = {};
  for (let qi = 0; qi < queue.length && qi < 12; qi++) {
    const node = queue[qi].value;
    const depth = queue[qi].depth;
    if (!node || node.isNull()) continue;
    for (let offset = 0; offset <= 0x100 && rows.length < 32; offset += Process.pointerSize) {
      const candidate = safePointer(node.add(offset));
      if (!candidate || candidate.isNull() || seen[text(candidate)]) continue;
      seen[text(candidate)] = true;
      rows.push({ from: text(node), depth: depth, offset: offset, value: text(candidate), bytes: safeHex(candidate, 0x180), utf8: safeUtf8(candidate, 2048), strings: pointerStrings(candidate, 0x180) });
      if (depth < (maxDepth || 1) && queue.length < 12) queue.push({ value: candidate, depth: depth + 1 });
    }
  }
  return rows;
}
function scriptSourcePath(value) {
  try {
    const rows = pointerGraph(value, 0);
    for (const row of rows) {
      if (row.utf8 && /\.(lua|js)$/i.test(row.utf8) && row.utf8.toLowerCase().indexOf('scripts') >= 0) return row.utf8;
    }
  } catch (_) {}
  return null;
}
function attachObjectVtable(name, object, slotCount) {
  if (!object || object.isNull()) return;
  const vtable = safePointer(object);
  if (!vtable) return;
  state.baseline[name + 'Vtable'] = { object: text(object), vtable: text(vtable), slots: [] };
  for (let slot = 0; slot < (slotCount || 32); slot++) {
    const target = safePointer(vtable.add(slot * Process.pointerSize));
    if (!target) continue;
    const range = Process.findRangeByAddress(target);
    if (!range || range.protection.indexOf('x') < 0) continue;
    const hookName = name + '_vtable_' + slot;
    state.baseline[name + 'Vtable'].slots.push({ slot: slot, target: text(target), bytes: safeHex(target, 0x20) });
    if (state.hooks[hookName]) continue;
    attach(hookName, target, function (args) {
      this.row = { object: text(args[0]), slot: slot, target: text(target), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]), tid: Process.getCurrentThreadId() };
    }, function (retval) {
      if (this.row) record(name + '_vtable_call', Object.assign({}, this.row, { retval: text(retval), tid: Process.getCurrentThreadId() }));
    });
  }
}
function attach(name, address, onEnter, onLeave) {
  if (!address) return;
  try {
    Interceptor.attach(address, { onEnter: onEnter, onLeave: onLeave });
    state.hooks[name] = text(address);
  } catch (error) { state.errors.push(name + ': ' + String(error)); }
}
function user32Export(name) { return Process.getModuleByName('user32.dll').getExportByName(name); }
function findMainWindow() {
  const user32 = 'user32.dll';
  const enumWindows = new NativeFunction(user32Export('EnumWindows'), 'bool', ['pointer', 'pointer']);
  const getPid = new NativeFunction(user32Export('GetWindowThreadProcessId'), 'uint32', ['pointer', 'pointer']);
  const isVisible = new NativeFunction(user32Export('IsWindowVisible'), 'bool', ['pointer']);
  const getAncestor = new NativeFunction(user32Export('GetAncestor'), 'pointer', ['pointer', 'uint32']);
  const getStyle = new NativeFunction(user32Export('GetWindowLongPtrW'), 'pointer', ['pointer', 'int']);
  const pid = Memory.alloc(4);
  let found = NULL;
  state.enumCallback = new NativeCallback(function (hwnd) {
    try {
      pid.writeU32(0);
      getPid(hwnd, pid);
      const style = getStyle(hwnd, -16).toUInt32();
      if (pid.readU32() === Process.id && isVisible(hwnd) &&
          getAncestor(hwnd, 2).equals(hwnd) && (style & 0x00c00000) === 0x00c00000) {
        found = hwnd;
        return 0;
      }
    } catch (_) {}
    return 1;
  }, 'bool', ['pointer', 'pointer']);
  enumWindows(state.enumCallback, NULL);
  return found;
}
function findDocumentsForProject(project, module, documentOffset) {
  const rows = [];
  const seen = {};
  if (!project || project.isNull() || !module || !documentOffset) return rows;
  const pattern = project.toMatchPattern();
  const moduleLo = module.base;
  const moduleHi = module.base.add(module.size);
  for (const range of Process.enumerateRanges('rw-')) {
    if (range.size > 0x4000000) continue;
    try {
      for (const hit of Memory.scanSync(range.base, range.size, pattern)) {
        const document = hit.address.sub(documentOffset);
        if ((document.toUInt32() & 7) !== 0 || seen[text(document)]) continue;
        const vtable = safePointer(document);
        if (!vtable || vtable.compare(moduleLo) < 0 || vtable.compare(moduleHi) >= 0) continue;
        const projectAtOffset = safePointer(document.add(documentOffset));
        if (!projectAtOffset || !projectAtOffset.equals(project)) continue;
        const parent = safePointer(document.add(8));
        seen[text(document)] = true;
        rows.push({ document: text(document), documentVtable: text(vtable), project: text(projectAtOffset), parent: text(parent) });
        if (rows.length >= 64) return rows;
      }
    } catch (_) {}
  }
  return rows;
}
function openRequestedProject(addresses) {
  if (!state.requestedProject) return false;
  const context = state.latestRefreshContext || state.context;
  if (!context) throw new Error('script context is unavailable before project open');
  const project = safePointer(context.add(0x2aa8));
  const documentOffset = addresses.getProjectDocumentOffset || 0x2ae8;
  const candidates = state.documentCandidates || findDocumentsForProject(project, moduleForHost(), documentOffset);
  const selected = candidates.find(row => row.project === text(project));
  const document = selected ? ptr(selected.document) : null;
  if (!document || document.isNull()) throw new Error('current Document candidate was not resolved from the live Project');
  if (!addresses.projectOpen || !addresses.utf8StringCtor) throw new Error('current project-open ABI did not resolve');
  const ctor = new NativeFunction(addresses.utf8StringCtor, 'pointer', ['pointer', 'pointer']);
  const open = new NativeFunction(addresses.projectOpen, 'void', ['pointer', 'pointer']);
  const textBuffer = Memory.allocUtf8String(state.requestedProject);
  const nativePath = Memory.alloc(Process.pointerSize);
  ctor(nativePath, textBuffer);
  if (nativePath.readPointer().isNull()) throw new Error('UTF-8 path constructor returned null');
  open(document, nativePath);
  state.openedProject = { path: state.requestedProject, document: text(document), context: text(context), nativePath: text(nativePath.readPointer()) };
  record('official_project_open', { path: state.requestedProject, document: text(document), context: text(context), nativePath: text(nativePath.readPointer()), tid: Process.getCurrentThreadId() });
  return true;
}
function mainWindowTitle() {
  try {
    const hwnd = findMainWindow();
    if (!hwnd) return null;
    const user32 = Process.getModuleByName('USER32.dll');
    const length = new NativeFunction(user32.getExportByName('GetWindowTextLengthW'), 'int', ['pointer']);
    const getText = new NativeFunction(user32.getExportByName('GetWindowTextW'), 'int', ['pointer', 'pointer', 'int']);
    const buffer = Memory.alloc((length(hwnd) + 2) * 2);
    getText(hwnd, buffer, length(hwnd) + 2);
    return buffer.readUtf16String();
  } catch (_) { return null; }
}
function historySnapshot() {
  try {
    const context = state.latestRefreshContext || state.context;
    const project = context ? safePointer(context.add(0x2aa8)) : null;
    const undoManager = project ? safePointer(project.add(0x38)) : null;
    return {
      tid: Process.getCurrentThreadId(),
      windowTitle: mainWindowTitle(),
      context: text(context),
      project: text(project),
      projectVtable: project ? text(safePointer(project)) : null,
      libraryData: project ? text(safePointer(project.add(0xb0))) : null,
      libraryCount: project ? safeU32(project.add(0xbc)) : null,
      trackData: project ? text(safePointer(project.add(0xc0))) : null,
      trackCount: project ? safeU32(project.add(0xcc)) : null,
      undoManager: text(undoManager),
      undoCount: undoManager ? safeU32(undoManager.add(0x5c)) : null,
      undoCursor: undoManager ? safeU32(undoManager.add(0x84)) : null,
      newTransaction: undoManager ? safeU8(undoManager.add(0x88)) : null
    };
  } catch (error) { return { error: String(error), tid: Process.getCurrentThreadId() }; }
}
function historyRoundtrip(addresses) {
  if (!state.historyRoundtrip || state.historyDone) return;
  state.historyDone = true;
  const before = historySnapshot();
  const result = { before: before, undoAddress: text(addresses.undoManagerUndo), redoAddress: text(addresses.undoManagerRedo) };
  try {
    const manager = before.undoManager ? ptr(before.undoManager) : null;
    if (!manager || !addresses.undoManagerUndo || !addresses.undoManagerRedo) throw new Error('current UndoManager ABI did not resolve');
    const undo = new NativeFunction(addresses.undoManagerUndo, 'bool', ['pointer']);
    const redo = new NativeFunction(addresses.undoManagerRedo, 'bool', ['pointer']);
    result.afterMutation = historySnapshot();
    result.undo = undo(manager);
    result.afterUndo = historySnapshot();
    result.redo = redo(manager);
    result.afterRedo = historySnapshot();
    result.undoRestore = undo(manager);
    result.final = historySnapshot();
    result.status = 'passed';
  } catch (error) {
    result.status = 'failed';
    result.error = String(error);
    result.final = historySnapshot();
  }
  record('history_roundtrip', result);
}
function scheduleWorkerDispatch(delayMs, label) {
  try {
    const kernel32 = Process.getModuleByName('KERNEL32.DLL');
    const sleep = new NativeFunction(kernel32.getExportByName('Sleep'), 'void', ['uint32']);
    const createThread = new NativeFunction(kernel32.getExportByName('CreateThread'), 'pointer', ['pointer', 'ulong', 'pointer', 'pointer', 'uint32', 'pointer']);
    const callback = new NativeCallback(function (data) {
      try {
        record(label + '_started', { delayedMs: data.toUInt32(), tid: Process.getCurrentThreadId() });
        const delay = data.toUInt32();
        if (delay) sleep(delay);
        record(label + '_after_sleep', { delayedMs: delay, tid: Process.getCurrentThreadId() });
        const runHwnd = state.scheduler && state.scheduler.window ? ptr(state.scheduler.window) : findMainWindow();
        if (!runHwnd) throw new Error('main window disappeared before worker dispatch');
        const setProc = new NativeFunction(user32Export('SetWindowLongPtrW'), 'pointer', ['pointer', 'int', 'pointer']);
        const currentOldProc = setProc(runHwnd, -4, state.wndProc);
        if (!currentOldProc || currentOldProc.isNull()) throw new Error('worker SetWindowLongPtrW returned null');
        if (!currentOldProc.equals(state.wndProc)) state.oldProc = currentOldProc;
        if (state.scheduler) { state.scheduler.window = text(runHwnd); state.scheduler.oldProc = text(state.oldProc); }
        const sendTimeout = new NativeFunction(user32Export('SendMessageTimeoutW'), 'pointer', ['pointer', 'uint32', 'pointer', 'pointer', 'uint32', 'uint32', 'pointer']);
        record(label + '_send_begin', { window: text(runHwnd), message: state.msg, tid: Process.getCurrentThreadId() });
        const result = Memory.alloc(Process.pointerSize);
        sendTimeout(runHwnd, state.msg, ptr(0), ptr(0), 0, 1500, result);
        record(label, { window: text(runHwnd), message: state.msg, result: text(result.readPointer()), delayedMs: data.toUInt32(), tid: Process.getCurrentThreadId() });
      } catch (error) { state.errors.push(label + ': ' + String(error)); }
      return 0;
    }, 'uint32', ['pointer']);
    state.workerCallbacks = state.workerCallbacks || [];
    state.workerCallbacks.push(callback);
    const thread = createThread(NULL, 0, callback, ptr(delayMs), 0, NULL);
    if (!thread || thread.isNull()) throw new Error('CreateThread returned null');
    record('worker_dispatch_scheduled', { label: label, thread: text(thread), delayedMs: delayMs, tid: Process.getCurrentThreadId() });
    return true;
  } catch (error) { state.errors.push('schedule_worker_dispatch: ' + String(error)); return false; }
}
function installMessageScheduler(addresses) {
  if (state.registered || !(state.context || state.latestRefreshContext) || (!state.commandAction && !state.requestedProject)) return false;
  const user32 = 'user32.dll';
  const registerMessage = new NativeFunction(user32Export('RegisterWindowMessageW'), 'uint32', ['pointer']);
  const setProc = new NativeFunction(user32Export('SetWindowLongPtrW'), 'pointer', ['pointer', 'int', 'pointer']);
  const callProc = new NativeFunction(user32Export('CallWindowProcW'), 'pointer', ['pointer', 'pointer', 'uint32', 'pointer', 'pointer']);
  const hwnd = findMainWindow();
  if (!hwnd) return false;
  state.msg = registerMessage(Memory.allocUtf16String('SVCopilotPureFridaDispatch230'));
  if (!state.msg) return false;
  state.wndProc = new NativeCallback(function (window, message, wparam, lparam) {
    if (message === state.msg && state.stage < 2) {
      state.dispatched = true;
      if (state.stage === 0) {
        try {
          if (!state.commandAction && state.requestedProject) {
            openRequestedProject(addresses);
            state.stage = 2;
            record('official_project_open_dispatch_only', { document: state.openedProject.document, path: state.openedProject.path, tid: Process.getCurrentThreadId() });
            return ptr(1);
          }
          const actionOwner = state.commandOwner;
          const ownerApp = actionOwner ? safePointer(actionOwner.add(0x1c8)) : null;
          const manager = ownerApp ? safePointer(ownerApp.add(0x6f8)) : null;
          if (!manager) throw new Error('script manager is unavailable for entry load');
          state.manager = manager;
          record('manager_before_load', { manager: text(manager), bytes: safeHex(manager, 0x200), tid: Process.getCurrentThreadId() });
          state.stage = 1;
          setTimeout(function () {
            try {
              const runHwnd = findMainWindow();
              if (!runHwnd) throw new Error('main window disappeared before entry run');
              const currentOldProc = setProc(runHwnd, -4, state.wndProc);
              if (!currentOldProc || currentOldProc.isNull()) throw new Error('entry-run SetWindowLongPtrW returned null');
              if (!currentOldProc.equals(state.wndProc)) state.oldProc = currentOldProc;
              const sendTimeout = new NativeFunction(user32Export('SendMessageTimeoutW'), 'pointer', ['pointer', 'uint32', 'pointer', 'pointer', 'uint32', 'uint32', 'pointer']);
              const result = Memory.alloc(Process.pointerSize);
              sendTimeout(runHwnd, state.msg, ptr(0), ptr(0), 0, 1500, result);
              record('entry_run_message_sent_preload', { window: text(runHwnd), message: state.msg, result: text(result.readPointer()), delayedMs: 2000 });
            } catch (error) { state.errors.push('entry_run_message_send_preload: ' + String(error)); }
          }, 2000);
          scheduleWorkerDispatch(5000, 'entry_run_message_sent_worker');
          const liveAction = actionOwner ? findLiveAction(actionOwner, 5, state.actionVtable) : null;
          if (!liveAction) throw new Error('live command action id=5 not found in current registry');
          const actionRescan = new NativeFunction(addresses.commandActionRescan, 'void', ['pointer']);
          send({ type: 'script_action_rescan_attempt', payload: { action: text(liveAction), manager: text(manager), tid: Process.getCurrentThreadId() } });
          actionRescan(liveAction);
          record('queued_script_action_rescan', { action: text(liveAction), manager: text(manager), actionTid: Process.getCurrentThreadId() });
          setTimeout(function () {
            if (state.stage !== 1) return;
            try {
              const runHwnd = findMainWindow();
              if (!runHwnd) throw new Error('main window disappeared after script manager load');
              const currentOldProc = setProc(runHwnd, -4, state.wndProc);
              if (!currentOldProc || currentOldProc.isNull()) throw new Error('post-load SetWindowLongPtrW returned null');
              if (!currentOldProc.equals(state.wndProc)) state.oldProc = currentOldProc;
              const sendTimeout = new NativeFunction(user32Export('SendMessageTimeoutW'), 'pointer', ['pointer', 'uint32', 'pointer', 'pointer', 'uint32', 'uint32', 'pointer']);
              const result = Memory.alloc(Process.pointerSize);
              sendTimeout(runHwnd, state.msg, ptr(0), ptr(0), 0, 1500, result);
              record('entry_run_message_sent_postload', { window: text(runHwnd), message: state.msg, result: text(result.readPointer()), delayedMs: 5000 });
            } catch (error) { state.errors.push('entry_run_message_send_postload: ' + String(error)); }
          }, 5000);
        } catch (error) {
          state.errors.push('queued_script_manager_load: ' + String(error));
          send({ type: 'script_manager_load_error', payload: String(error) });
        }
        return ptr(1);
      }
      if (state.stage === 1) {
        state.stage = 2;
        try {
          if (state.requestedProject && !state.openedProject) openRequestedProject(addresses);
          const manager = state.manager || null;
          const snapshot = manager ? simpleManagerSnapshot(manager) : null;
          state.managerSnapshot = snapshot;
          record('manager_entries_before_dispatch', snapshot || { manager: null });
          const slots = state.requestedSlots && state.requestedSlots.length ? state.requestedSlots : [state.requestedSlot];
          const runEntry = new NativeFunction(addresses.scriptEntryRun, 'void', ['pointer']);
          for (const slot of slots) {
            const wantedPath = state.requestedPath ? state.requestedPath.toLowerCase().replace(/\//g, '\\') : null;
            let selected = null;
            if (wantedPath) {
              selected = state.entries.find(row => row.sourcePath && row.sourcePath.toLowerCase().replace(/\//g, '\\') === wantedPath) || null;
            }
            if (!selected) selected = (snapshot && snapshot.entries.find(row => row.index === slot)) || state.entries[slot];
            record('requested_entry_selection', {
              requestedPath: state.requestedPath,
              wantedPath: wantedPath,
              candidates: state.entries.map(row => ({ entry: row.entry, sourcePath: row.sourcePath, arg1: row.arg1 })).slice(0, 64),
              selected: selected ? { entry: selected.entry, sourcePath: selected.sourcePath, arg1: selected.arg1 } : null,
              slot: slot
            });
            if (!selected || !selected.entry) {
              record('script_entry_run_skipped', { createdIndex: slot, reason: 'script entry index is unavailable' });
              continue;
            }
            const entry = ptr(selected.entry);
            send({ type: 'script_entry_run_attempt', payload: { entry: text(entry), createdIndex: slot, sourcePath: selected.sourcePath || null, manager: manager ? text(manager) : null, tid: Process.getCurrentThreadId() } });
            runEntry(entry);
            if (state.historyRoundtrip) historyRoundtrip(addresses);
            record('queued_script_entry_run', { entry: text(entry), createdIndex: slot, sourcePath: selected.sourcePath || null, manager: manager ? text(manager) : null, runTid: Process.getCurrentThreadId() });
          }
        } catch (error) {
          state.errors.push('queued_script_entry_run: ' + String(error));
          send({ type: 'script_entry_run_error', payload: String(error) });
        }
        return ptr(1);
      }
    }
    try { return callProc(state.oldProc, window, message, wparam, lparam); }
    catch (error) { state.errors.push('original_wndproc: ' + String(error)); return ptr(0); }
  }, 'pointer', ['pointer', 'uint32', 'pointer', 'pointer']);
  state.oldProc = setProc(hwnd, -4, state.wndProc);
  if (!state.oldProc || state.oldProc.isNull()) {
    state.errors.push('SetWindowLongPtrW returned null');
    return false;
  }
  state.scheduler = { window: text(hwnd), message: state.msg, oldProc: text(state.oldProc), newProc: text(state.wndProc) };
  state.registered = true;
  record('message_scheduler_installed', state.scheduler);
  if (state.requestedProject && !state.commandAction) scheduleWorkerDispatch(0, 'project_open_message_sent_worker');
  state.dynamicCode.tableProbe = {
    commandTable: text(state.table), commandCount: safeU32(state.table.add(0x24)),
    commandEntries: text(safePointer(state.table.add(0x18))),
    scriptTable: text(state.scriptTable), scriptCount: state.scriptTable ? safeU32(state.scriptTable.add(0x24)) : null,
    scriptEntries: state.scriptTable ? text(safePointer(state.scriptTable.add(0x18))) : null,
    commandBytes: safeHex(state.table, 0x100), scriptBytes: safeHex(state.scriptTable, 0x100)
  };
  setTimeout(function () {
    if (state.dispatched) return;
    try {
      const lateHwnd = findMainWindow();
      if (!lateHwnd) throw new Error('main window disappeared before dispatch');
      const lateOldProc = setProc(lateHwnd, -4, state.wndProc);
      if (!lateOldProc || lateOldProc.isNull()) throw new Error('late SetWindowLongPtrW returned null');
      if (!lateOldProc.equals(state.wndProc)) state.oldProc = lateOldProc;
      state.scheduler.window = text(lateHwnd);
      state.scheduler.oldProc = text(state.oldProc);
      const sendTimeout = new NativeFunction(user32Export('SendMessageTimeoutW'), 'pointer', ['pointer', 'uint32', 'pointer', 'pointer', 'uint32', 'uint32', 'pointer']);
      const result = Memory.alloc(Process.pointerSize);
      sendTimeout(lateHwnd, state.msg, ptr(0), ptr(0), 0, 1500, result);
      record('message_scheduler_sent', { window: text(lateHwnd), message: state.msg, result: text(result.readPointer()), delayedMs: 8000 });
    } catch (error) { state.errors.push('message_scheduler_send: ' + String(error)); }
  }, 8000);
  return true;
}
function resolve() {
  const module = moduleForHost();
  const preResolveComponent = module.base.add(0xc1b420);
  const preResolveManagerLoad = module.base.add(0x9e9170);
  attach('component_post_script_manager_pre_resolve', preResolveComponent, function (args) {
    this.component = args[0];
    record('component_post_script_manager_pre_resolve', { component: text(args[0]), tid: Process.getCurrentThreadId() });
  }, function () {
    try {
      const component = this.component;
      const app = component ? safePointer(component.add(0x1c8)) : null;
      const manager = app ? safePointer(app.add(0x6f8)) : null;
      if (!manager) throw new Error('pre-resolve component script manager is unavailable');
      state.manager = manager;
      if (!state.componentTriggerDone) {
        state.componentTriggerDone = true;
        new NativeFunction(preResolveManagerLoad, 'void', ['pointer'])(manager);
        record('script_manager_load_pre_resolve_component_trigger', { manager: text(manager), tid: Process.getCurrentThreadId() });
      }
    } catch (error) { state.errors.push('pre_resolve_component_trigger: ' + String(error)); }
  });
  if (!module) { state.errors.push('host module not found'); return; }
  state.host = { name: module.name, path: module.path, base: text(module.base), size: module.size, arch: Process.arch, modules: Process.enumerateModules().map(m => ({ name: m.name, path: m.path, base: text(m.base), size: m.size })) };
  state.actionVtable = module.base.add(0x14F01D0);
  const addresses = {};
  for (const [name, spec] of Object.entries(TARGETS)) addresses[name] = verifyTarget(module, name, spec);
  attach('component_post_script_manager_early', addresses.componentPostScriptManager, function (args) {
    this.component = args[0];
    record('component_post_script_manager_early', { component: text(args[0]), tid: Process.getCurrentThreadId() });
  }, function () {
    try {
      const component = this.component;
      const app = component ? safePointer(component.add(0x1c8)) : null;
      const manager = app ? safePointer(app.add(0x6f8)) : null;
      if (!manager) throw new Error('early component script manager is unavailable');
      state.manager = manager;
      if (!state.componentTriggerDone) {
        state.componentTriggerDone = true;
        const runLoad = new NativeFunction(addresses.scriptManagerLoad, 'void', ['pointer']);
        runLoad(manager);
        record('script_manager_load_early_component_trigger', { manager: text(manager), tid: Process.getCurrentThreadId() });
      }
    } catch (error) { state.errors.push('early_component_script_manager_trigger: ' + String(error)); }
  });
  addresses.luaGetTop = firstPattern(module, '48 8b 41 20 48 8b 51 10 48 2b 10 48 8d 42 f0 48 c1 f8 04 ff c8 c3');
  addresses.luaPcallk = firstPattern(module, '40 56 57 41 56 48 83 ec 40 48 89 5c 24 60 4c 8d 71 10');
  addresses.getProjectEntry = findRelatedEntry(module, addresses.getProject, '48 89 5c 24 08 48 89 74 24 18 48 89 54 24 10 57 48 83 ec 50', 0xc8);
  try { addresses.getProjectDocumentOffset = addresses.getProject ? addresses.getProject.add(14).readU32() : null; } catch (_) { addresses.getProjectDocumentOffset = null; }
  addresses.projectOpen = findProjectOpenFast(module) || firstPattern(module, '48 89 5c 24 08 48 89 54 24 10 55 56 57 41 54 41 55 41 56 41 57 48 8d 6c 24 f0 48 81 ec 10 01 00 00 4c 8b e2 4c 8b f9 33 db 48 8d 4d 68');
  addresses.undoManagerUndo = firstPattern(module, '48 89 5c 24 10 48 89 6c 24 18 56 57 41 56 48 83 ec 30 48 8b d9 48 63 89 84 00 00 00 8d 41 ff 3b 43 5c');
  addresses.undoManagerRedo = firstPattern(module, '48 89 5c 24 10 48 89 6c 24 18 56 57 41 56 48 83 ec 30 48 8b f9 48 63 81 84 00 00 00 3b 41 5c');
  addresses.utf8StringCtor = firstPattern(module, '48 89 5c 24 10 56 48 83 ec 20 48 8b da 48 8b f1 48 85 d2 74 6b 80 3a 00 74 66');
  const scriptRunCalls = directCallTargets(addresses.scriptEntryRun, 0x300);
  state.baseline.scriptRunCalls = scriptRunCalls.map(value => ({ address: text(value), bytes: safeHex(value, 0x40) }));
  const evaluator = scriptRunCalls.find(value => {
    const bytes = safeHex(value, 0x30) || '';
    return bytes.startsWith('48 89 5c 24 10 48 89 74 24 18 48 89 7c 24 20 55');
  });
  state.baseline.scriptEvaluator = evaluator ? text(evaluator) : null;
  attach('script_evaluator', evaluator, function (args) {
    let luaCandidates = [];
    try { luaCandidates = probeLuaStateSources([args[0], args[1], args[2], args[3]], addresses.luaGetTop); }
    catch (error) { record('lua_state_probe_error', { error: String(error), tid: Process.getCurrentThreadId() }); }
    this.row = {
      env: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]),
      luaCandidates: luaCandidates,
      envBytes: safeHex(args[0], 0x200),
      envChain8: pointerChain(safePointer(args[0].add(8)), 4),
      envChain80: pointerChain(safePointer(args[0].add(0x80)), 4),
      envChain88: pointerChain(safePointer(args[0].add(0x88)), 4),
      tid: Process.getCurrentThreadId()
    };
  }, function (retval) {
    if (this.row) {
      const evaluatorTid = Process.getCurrentThreadId();
      const validLua = (this.row.luaCandidates || []).filter(row => typeof row.officialTop === 'number' && row.officialTop === row.shapeTop && row.shapeTop >= 0);
      if (validLua.length) {
        state.activeLuaCandidates = validLua;
        state.activeLuaCandidatesByThread = state.activeLuaCandidatesByThread || {};
        state.activeLuaCandidatesByThread[evaluatorTid] = validLua;
      }
      record('script_evaluator', Object.assign({}, this.row, {
        retval: text(retval), retvalBytes: safeHex(retval, 0x200),
        retvalChain: pointerChain(retval, 5), tid: Process.getCurrentThreadId()
      }));
    }
  });
  addresses.projectGetNumTracks = null;
  addresses.projectGetParent = null
  addresses.projectGetTrack = null;
  addresses.trackGetNumGroups = null;
  addresses.trackGetGroup = null;
  addresses.groupGetNumNotes = null;
  addresses.groupGetNote = null;
  addresses.noteGetPitch = null;
  addresses.noteGetOnset = null;
  addresses.noteGetDuration = null;
  addresses.noteGetLyrics = null;
  state.baseline.getProjectEntry = addresses.getProjectEntry ? { address: text(addresses.getProjectEntry), fragment: text(addresses.getProject), relation: 'entry+0xc8=verified fragment', bytes: safeHex(addresses.getProjectEntry, 0x40) } : { matched: false, fragment: text(addresses.getProject) };
  state.baseline.dynamicMethods = {
    projectGetParent: text(addresses.projectGetParent),
    projectGetNumTracks: text(addresses.projectGetNumTracks), projectGetTrack: text(addresses.projectGetTrack),
    trackGetNumGroups: text(addresses.trackGetNumGroups), trackGetGroup: text(addresses.trackGetGroup),
    groupGetNumNotes: text(addresses.groupGetNumNotes), groupGetNote: text(addresses.groupGetNote),
    noteGetPitch: text(addresses.noteGetPitch), noteGetOnset: text(addresses.noteGetOnset),
    noteGetDuration: text(addresses.noteGetDuration), noteGetLyrics: text(addresses.noteGetLyrics)
  };
  state.dynamicCode.luaGetTop = safeHex(addresses.luaGetTop, 0x80);
  state.dynamicCode.luaPcallk = safeHex(addresses.luaPcallk, 0x100);
  state.baseline.projectOpen = addresses.projectOpen ? { address: text(addresses.projectOpen), bytes: safeHex(addresses.projectOpen, 0x80), requested: state.requestedProject } : { matched: false, requested: state.requestedProject };
  state.baseline.utf8StringCtor = addresses.utf8StringCtor ? { address: text(addresses.utf8StringCtor), bytes: safeHex(addresses.utf8StringCtor, 0x80) } : { matched: false };
  state.baseline.history = { undo: addresses.undoManagerUndo ? { address: text(addresses.undoManagerUndo), bytes: safeHex(addresses.undoManagerUndo, 0x100) } : { matched: false }, redo: addresses.undoManagerRedo ? { address: text(addresses.undoManagerRedo), bytes: safeHex(addresses.undoManagerRedo, 0x100) } : { matched: false } };
  state.dynamicCode.commandDispatch = safeHex(addresses.commandDispatch, 0x400);
  state.dynamicCode.commandActionRescan = safeHex(addresses.commandActionRescan, 0x300);
  state.dynamicCode.commandCallers = [];
  state.dynamicCode.commandInvoke = safeHex(addresses.commandInvoke, 0x500);
  state.dynamicCode.commandCallerFunction = safeHex(module.base.add(0x8D2F20), 0x800);
  state.dynamicCode.commandActionTail = safeHex(module.base.add(0x8E4C30), 0x1000);
  state.dynamicCode.scriptEntryCreate = safeHex(addresses.scriptEntryCreate, 0x600);
  state.dynamicCode.scriptEntryRun = safeHex(addresses.scriptEntryRun, 0x800);
  state.dynamicCode.scriptEntrySelect = safeHex(module.base.add(0x9E9FE0), 0x1000);
  state.dynamicCode.scriptManagerIterate = safeHex(module.base.add(0xBD83A0), 0x1000);
  state.dynamicCode.scriptRunRegion = safeHex(module.base.add(0x9E9C00), 0x500);
  setTimeout(function () { state.dynamicCode.scriptEntryRunCallers = findDirectCallers(module, addresses.scriptEntryRun); }, 5000);
  attach('command_dispatch', addresses.commandDispatch, function (args) {
    record('command_dispatch_call', {
      arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]),
      returnAddress: text(this.returnAddress),
      arg0Bytes: safeHex(args[0], 0x40), arg1Bytes: safeHex(args[1], 0x80),
      tid: Process.getCurrentThreadId()
    });
    send({ type: 'command_dispatch_enter', payload: { arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId(), returnAddress: text(this.returnAddress) } });
  });
  attach('command_caller', addresses.commandCaller, function (args) {
    const owner = args[0];
    let p58 = null;
    let p58p = null;
    try { p58 = safePointer(owner.add(0x58)); p58p = safePointer(p58); } catch (_) {}
    record('command_caller_enter', { owner: text(owner), context: text(args[1]), p58: text(p58), p58p: text(p58p), tid: Process.getCurrentThreadId() });
  });
  attach('command_register', addresses.commandRegister, function (args) {
    const id = scalarU32(args[1]);
    if (id === 5) {
      state.table = args[0];
      state.commandAction = args[2];
      state.commandOwner = safePointer(args[2].add(8));
    }
    record('command_register_call', {
      table: text(args[0]), id: text(args[1]), idNumber: id, action: text(args[2]),
      tableBytes: safeHex(args[0], 0x80), actionBytes: safeHex(args[2], 0x60),
      tid: Process.getCurrentThreadId()
    });
  });
  attach('command_action_rescan', addresses.commandActionRescan, function (args) {
    record('command_action_rescan_call', { arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId() });
    send({ type: 'action_enter', payload: { self: text(args[0]), selfOwner: safePointer(args[0].add(8)) ? text(safePointer(args[0].add(8))) : null, selfBytes: safeHex(args[0], 0x30), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId() } });
  });
  attach('command_action_tail', module.base.add(0x8E4C30), function (args) {
    send({ type: 'action_tail_enter', payload: { self: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]), tid: Process.getCurrentThreadId() } });
  });
  attach('action_after_owner', module.base.add(0xC1EDC4), function () {
    send({ type: 'action_after_owner', payload: { rax: text(this.context.rax), rcx: text(this.context.rcx), tid: Process.getCurrentThreadId() } });
  });
  attach('action_after_manager', module.base.add(0xC1EDD0), function () {
    send({ type: 'action_after_manager', payload: { rax: text(this.context.rax), rcx: text(this.context.rcx), tid: Process.getCurrentThreadId() } });
  });
  attach('action_before_load', module.base.add(0xC1EDD5), function () {
    send({ type: 'action_before_load', payload: { rcx: text(this.context.rcx), tid: Process.getCurrentThreadId() } });
  });
  const setup = addresses.scriptActionSetup;
  if (setup) attach('script_action_setup', setup, function (args) {
    const owner = args[0];
    const context = args[1];
    const wrapper = safePointer(owner.add(0x58));
    const scriptTable = safePointer(wrapper);
    state.context = context;
    if (!state.table) state.table = scriptTable;
    state.scriptTable = scriptTable;
    state.dynamicCode.contextBytes = safeHex(context, 0x800);
    record('script_action_setup', {
      owner: text(owner), context: text(context), table: text(state.table), scriptTable: text(scriptTable),
      commandTableWrapper: text(wrapper), commandAction: text(state.commandAction), commandOwner: text(state.commandOwner),
      ownerBytes: safeHex(owner, 0x80),
      wrapperBytes: safeHex(wrapper, 0x100),
      tableBytes: safeHex(state.table, 0x100)
    });
  });
  attach('component_post_script_manager', addresses.componentPostScriptManager, function (args) {
    this.component = args[0];
    record('component_post_script_manager', { component: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId() });
  }, function () {
    try {
      const component = this.component;
      const app = component ? safePointer(component.add(0x1c8)) : null;
      const manager = app ? safePointer(app.add(0x6f8)) : null;
      if (!manager) throw new Error('component script manager is unavailable');
      state.manager = manager;
      record('component_post_script_manager_leave', { component: text(component), app: text(app), manager: text(manager), tid: Process.getCurrentThreadId() });
      if (!state.componentTriggerDone) {
        state.componentTriggerDone = true;
        const runLoad = new NativeFunction(addresses.scriptManagerLoad, 'void', ['pointer']);
        runLoad(manager);
        record('script_manager_load_component_trigger', { manager: text(manager), tid: Process.getCurrentThreadId() });
      }
    } catch (error) { state.errors.push('component_script_manager_trigger: ' + String(error)); }
  });
  attach('script_manager_load', addresses.scriptManagerLoad, function (args) {
    this.manager = args[0];
    state.manager = args[0];
    record('script_manager_load', { manager: text(args[0]), arg1: text(args[1]), arg2: text(args[2]) });
    send({ type: 'script_manager_load_enter', payload: { manager: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId() } });
  });
  attach('script_entry_create', addresses.scriptEntryCreate, function (args) {
    if (!state.firstEntry) state.firstEntry = args[0];
    if (state.entries.length < 64) {
      const sourcePath = scriptSourcePath(args[1]);
      state.entries.push({ entry: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]), sourcePath: sourcePath, arg1Bytes: safeHex(args[1], 0x200), arg1Strings: pointerStrings(args[1], 0x300), entryStrings: pointerStrings(args[0], 0x300), bytes: safeHex(args[0], 0x400) });
    }
    if (scalarU32(args[3]) === 0x10 || !state.firstEntry) state.firstEntry = args[0];
    const sourcePath = scriptSourcePath(args[1]);
    record('script_entry_create', { arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]), sourcePath: sourcePath, arg1Bytes: safeHex(args[1], 0x200), arg1DirectUtf8: safeUtf8(args[1], 2048), arg1Graph: pointerGraph(args[1], 2), arg1Strings: pointerStrings(args[1], 0x300), entryStrings: pointerStrings(args[0], 0x300), bytes: safeHex(args[0], 0x400) });
    if (state.entries.length <= 3) send({ type: 'entry_created', payload: state.entries[state.entries.length - 1] });
  });
  attach('script_entry_dispatch', addresses.scriptEntryDispatch, function (args) {
    this.row = { manager: text(args[0]), indexPointer: text(args[1]), indexValue: safeU32(args[1]), context: text(args[2]), contextBytes: safeHex(args[2], 0x200), tid: Process.getCurrentThreadId() };
    record('script_entry_dispatch_enter', this.row);
  }, function (retval) {
    record('script_entry_dispatch_leave', Object.assign({}, this.row || {}, { retval: text(retval), tid: Process.getCurrentThreadId() }));
  });
  attach('script_entry_run', addresses.scriptEntryRun, function (args) {
    this.row = { arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), arg3: text(args[3]), arg0Bytes: safeHex(args[0], 0x100), arg2Bytes: safeHex(args[2], 0x100), tid: Process.getCurrentThreadId() };
    record('script_entry_run', this.row);
    send({ type: 'script_entry_run_enter', payload: this.row });
  }, function (retval) {
    record('script_entry_run_leave', Object.assign({}, this.row || {}, { retval: text(retval), tid: Process.getCurrentThreadId() }));
  });
  attach('script_refresh_context', addresses.scriptRefreshContext, function (args) {
    const context = args[0];
    state.latestRefreshContext = context;
    const refreshProject = safePointer(context.add(0x2aa8));
    const refreshManager = safePointer(context.add(0x6b8));
    const documentOffset = addresses.getProjectDocumentOffset || 0x2ae8;
    state.documentCandidates = refreshProject ? findDocumentsForProject(refreshProject, moduleForHost(), documentOffset) : [];
    record('script_refresh_context', { context: text(context), contextBytes: safeHex(context, 0x400), manager: text(refreshManager), managerBytes: safeHex(refreshManager, 0x180), managerVtable: refreshManager ? text(safePointer(refreshManager)) : null, stateObject: text(safePointer(context.add(0x6d0))), project: text(refreshProject), projectBytes: safeHex(refreshProject, 0x300), projectVtable: refreshProject ? text(safePointer(refreshProject)) : null, projectVtableBytes: refreshProject ? safeHex(safePointer(refreshProject), 0x100) : null, documentOffset: documentOffset, documentCandidates: state.documentCandidates, tid: Process.getCurrentThreadId() });
  });
  const methodHooks = [
    ['project_get_parent', addresses.projectGetParent],
    ['project_get_num_tracks', addresses.projectGetNumTracks],
    ['project_get_track', addresses.projectGetTrack],
    ['track_get_num_groups', addresses.trackGetNumGroups],
    ['track_get_group', addresses.trackGetGroup],
    ['track_get_group_reference', addresses.trackGetGroupReference],
    ['group_get_num_notes', addresses.groupGetNumNotes],
    ['group_get_note', addresses.groupGetNote],
    ['note_get_pitch', addresses.noteGetPitch],
    ['note_get_onset', addresses.noteGetOnset],
    ['note_get_duration', addresses.noteGetDuration],
    ['note_get_lyrics', addresses.noteGetLyrics]
  ];
  for (const [name, address] of methodHooks) {
    attach(name, address, function (args) {
      const result = args[1];
      const callContext = args[2];
      this.row = {
        arg0: text(args[0]), arg1: text(result), arg2: text(callContext), arg3: text(args[3]),
        argc: callContext ? safeU32(callContext.add(0x10)) : null,
        resultValue: result ? text(safePointer(result.add(8))) : null,
        resultBytes: safeHex(result, 0x40),
        callContextBytes: safeHex(callContext, 0x100),
        tid: Process.getCurrentThreadId()
      };
    }, function (retval) {
      if (this.row) record(name, Object.assign({}, this.row, { retval: text(retval), tid: Process.getCurrentThreadId() }));
    });
  }
  setTimeout(function () {
    const specs = {
      projectGetParent: 'getParent', projectGetNumTracks: 'getNumTracks', projectGetTrack: 'getTrack',
      trackGetNumGroups: 'getNumGroups', trackGetGroup: 'getGroup',
      groupGetNumNotes: 'getNumNotes', groupGetNote: 'getNote',
      noteGetPitch: 'getPitch', noteGetOnset: 'getOnset',
      noteGetDuration: 'getDuration', noteGetLyrics: 'getLyrics',
      trackGetName: 'getName'
    };
    for (const [key, methodName] of Object.entries(specs)) {
      const candidates = findAllNamedBodies(module, '48 89 5c 24 08', methodName);
      state.baseline.dynamicMethods[key] = candidates.length ? text(candidates[0]) : null;
      for (let index = 0; index < candidates.length; index++) {
        const address = candidates[index];
        const hookName = 'late_' + key.replace(/[A-Z]/g, value => '_' + value.toLowerCase()) + '_' + index;
        attach(hookName, address, function (args) {
          const result = args[1];
          const callContext = args[2];
          this.row = { arg0: text(args[0]), arg1: text(result), arg2: text(callContext), argc: callContext ? safeU32(callContext.add(0x10)) : null, resultValue: result ? text(safePointer(result.add(8))) : null, resultBytes: safeHex(result, 0x40), callContextBytes: safeHex(callContext, 0x100), tid: Process.getCurrentThreadId() };
        }, function (retval) {
          if (this.row) record(hookName, Object.assign({}, this.row, { retval: text(retval), tid: Process.getCurrentThreadId() }));
        });
      }
    }
  }, 6000);
  attach('envCtor', addresses.envCtor, function (args) {
    this.storage = args[0];
    this.row = { storage: text(args[0]), tid: Process.getCurrentThreadId() };
    record('env_ctor_enter', this.row);
  }, function (retval) {
    const env = retval;
    record('env_ctor_leave', Object.assign({}, this.row || {}, {
      env: text(env), envBytes: safeHex(env, 0xb0), vtable: text(safePointer(env)),
      field8: text(safePointer(env.add(8))), field80: text(safePointer(env.add(0x80))), field88: text(safePointer(env.add(0x88))), field98: safeU32(env.add(0x98))
    }));
  });
  attach('lua_gettop', addresses.luaGetTop, function (args) {
    this.luaState = args[0];
    this.tid = Process.getCurrentThreadId();
    state.lastLuaStateByThread[this.tid] = text(args[0]);
  }, function (retval) {
    record('lua_state_gettop', { luaState: text(this.luaState), top: retval.toInt32(), tid: this.tid, readable: readable(this.luaState, 0x28) });
  });
  attach('lua_pcallk', addresses.luaPcallk, function (args) {
    this.luaState = args[0];
    this.tid = Process.getCurrentThreadId();
    state.lastLuaStateByThread[this.tid] = text(args[0]);
    record('lua_state_pcall_enter', { luaState: text(args[0]), nargs: scalarU32(args[1]), nresults: scalarU32(args[2]), tid: this.tid });
  }, function (retval) {
    record('lua_state_pcall_leave', { luaState: text(this.luaState), result: retval.toInt32(), tid: this.tid });
  });
  attach('getProjectFragment', addresses.getProject, function (args) {
    record('get_project_fragment', { arg0: text(args[0]), arg1: text(args[1]), arg2: text(args[2]), tid: Process.getCurrentThreadId() });
  });
  attach('getProjectEntry', addresses.getProjectEntry, function (args) {
    const tid = Process.getCurrentThreadId();
    const project = safePointer(args[1].add(8));
    const fileName = project ? safePointer(project.add(0x178)) : null;
    this.row = { env: text(args[0]), result: text(args[1]), callContext: text(args[2]), argc: safeU32(args[2].add(0x10)), project: text(project), projectBytes: safeHex(project, 0x220), projectTrackCount: project ? safeU32(project.add(0xcc)) : null, projectTrackArray: project ? text(safePointer(project.add(0xc0))) : null, projectFileNamePointer: text(fileName), projectFileName: safeUtf8(fileName, 512), envBytes: safeHex(args[0], 0x180), resultBytes: safeHex(args[1], 0x40), resultVar: decodeVar(args[1]), callContextBytes: safeHex(args[2], 0x180), luaState: state.lastLuaStateByThread[tid] || null, tid: tid };
    if (project) attachObjectVtable('project', project, 48);
    this.row.luaCandidates = (state.activeLuaCandidatesByThread && state.activeLuaCandidatesByThread[tid]) || state.activeLuaCandidates || [];
    const activeCandidate = this.row.luaCandidates.find(row => typeof row.officialTop === 'number' && row.officialTop === row.shapeTop && row.shapeTop >= 0) || null;
    if (activeCandidate) {
      this.row.luaState = activeCandidate.state;
      this.row.luaStack = luaStackSnapshot(activeCandidate);
    }
    record('get_project_binding', this.row);
  }, function (retval) {
    record('get_project_binding_leave', Object.assign({}, this.row || {}, { retval: text(retval), retvalBytes: safeHex(retval, 0x100), tid: Process.getCurrentThreadId() }));
  });
  Process.setExceptionHandler(function (details) {
    const context = details.context || {};
    const row = {
      type: details.type || null, address: text(details.address), pc: text(context.pc), sp: text(context.sp),
      tid: Process.getCurrentThreadId(),
      registers: Object.fromEntries(['rax','rbx','rcx','rdx','r8','r9','r10','r11','r12','r13','r14','r15'].map(name => [name, text(context[name])]))
    };
    state.exceptions.push(row);
    send({ type: 'native_exception', payload: row });
    return false;
  });
  function retrySchedule(left) {
    if (state.registered || left <= 0) return;
    if (installMessageScheduler(addresses)) return;
    setTimeout(function () { retrySchedule(left - 1); }, 250);
  }
  setTimeout(function () { retrySchedule(40); }, 500);
}
try { resolve(); } catch (error) { state.errors.push('resolve: ' + String(error)); send({ type: 'resolver_error', payload: String(error) }); }
rpc.exports = { status() { return state; } };
""" % json.dumps({
    "commandDispatch": [0x8AF940, "48 89 5c 24 08 55 56 57 48 83 ec 70 41 8b f8 48"],
    "commandRegister": [0x8E4AE0, "4c 8b dc 49 89 5b 10 49 89 73 20 57 48 81 ec a0 00"],
    "commandActionRescan": [0xC1EDB0, "40 53 48 83 ec 20 48 8b 41 08 48 8b d9 48 8b 88"],
    "commandInvoke": [0xCA2EC0, "40 55 53 56 57 41 54 41 55 41 56 41 57 48 8d ac"],
    "commandCaller": [0x8D2F20, "48 89 5c 24 08 48 89 54 24 10 55 56 57 41 54 41 55 41 56 41 57"],
    "scriptActionSetup": [0xC1B150, "48 89 5c 24 20 55 56 57 41 54 41 55 41 56 41 57 48 8d 6c 24 d9"],
    "componentPostScriptManager": [0xC1B420, "48 89 5c 24 08 55 56 57 41 54 41 55 41 56 41 57"],
    "scriptManagerLoad": [0x9E9170, "48 89 5c 24 10 48 89 74 24 18 48 89 7c 24 20"],
    "scriptEntryCreate": [0x9E6CB0, "48 89 5c 24 18 55 56 57 41 54 41 55 41 56 41 57"],
    "scriptEntryRun": [0x9E8080, "48 89 5c 24 10 48 89 74 24 18 57 48 81 ec 80 00"],
    "scriptEntryDispatch": [0x9E9F40, "40 53 57 48 83 ec 28 8b 3a 48 8b d9 2b 79 10 78"],
    "scriptRefreshContext": [0x8788A0, "48 8b c4 48 89 58 20 55 56 57 41 54 41 55 41 56"],
    "envCtor": [0x9E2F10, "48 89 5c 24 10 48 89 6c 24 18 48 89 74 24 20 57"],
    "getProject": [0xA304E8, "48 8b 49 08 48 8b 51 08 48 8b 01 48 8b 92 e8 2a 00 00 ff 50 08"],
    "projectGetTrack": [0xBA0590, "90 eb 07 48 8d 3d c6 35 cb ff 41 0f ba e6 10 73"],
    "trackGetNumGroups": [0xBA9B50, "48 83 c1 08 e8 87 19 d2 ff 84 db 74 0d ba 50 00 00 00"],
    "trackGetGroupReference": [0xBA8F30, "89 41 28 48 83 c0 f0 49 3b c0 74 03 f0 ff 00"],
    "groupGetNote": [0xBB21B0, "48 8b 01 ff 50 20 41 8b be fc 00 00 00 ff cf 33 f6"]
})

BOOTSTRAP_SOURCE = r"""
'use strict';
const host = Process.enumerateModules().find(m => /synthv-studio\.exe$/i.test(m.path));
if (host) {
  const component = host.base.add(0xc1b420);
  const kernel32 = Process.getModuleByName('KERNEL32.DLL');
  const sleep = new NativeFunction(kernel32.getExportByName('Sleep'), 'void', ['uint32']);
  Interceptor.attach(component, {
    onEnter() {
      send({type: 'bootstrap_component_enter', pid: Process.id, tid: Process.getCurrentThreadId()});
      sleep(3000);
    }
  });
}
"""


def run(args: argparse.Namespace) -> int:
    moved = move_adapter()
    device = frida.get_local_device()
    spawned_pid: int | None = None
    process: subprocess.Popen[bytes] | None = None
    session = None
    script = None
    bootstrap_script = None
    messages: list[dict[str, Any]] = []
    result: dict[str, Any] = {"mode": "frida-message-scheduler", "adapterMoved": moved}
    try:
        command = [str(HOST)]
        command.extend(str(value) for value in args.host_arg)
        if args.project:
            command.append(str(args.project))
        resumed = False
        if args.early_pid_attach:
            process = subprocess.Popen(command, cwd=str(HOST.parent), creationflags=0x208)
            spawned_pid = process.pid
            result['spawnMode'] = 'frida-early-pid-attach'
            resumed = True
        else:
            old_cwd = os.getcwd()
            try:
                os.chdir(str(HOST.parent))
                spawned_pid = device.spawn(command)
            finally:
                os.chdir(old_cwd)
            result['spawnMode'] = 'frida-spawn-resume-attach'
            device.resume(spawned_pid)
            resumed = True
        result['pid'] = spawned_pid
        deadline = time.monotonic() + 5.0
        attach_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                session = device.attach(spawned_pid)
                break
            except (frida.ProcessNotFoundError, frida.ProcessNotRespondingError, frida.NotSupportedError) as error:
                attach_error = error
                time.sleep(0.01)
        if session is None:
            raise RuntimeError(f'unable to attach to spawned host: {attach_error}')
        result['spawnAttachFallback'] = not args.early_pid_attach
        result['earlyAttach'] = args.early_pid_attach
        def on_message(message: dict[str, Any], _data: bytes | None) -> None:
            if message.get('type') == 'send' and isinstance(message.get('payload'), dict):
                messages.append(message['payload'])
            elif message.get('type') == 'error':
                messages.append({'type': 'script_error', 'description': message.get('description'), 'stack': message.get('stack')})
        if args.bootstrap_early:
            bootstrap_script = session.create_script(BOOTSTRAP_SOURCE)
            bootstrap_script.on('message', on_message)
            bootstrap_script.load()
            time.sleep(0.05)
        slot_values = args.entry_slots or [args.entry_slot]
        source = FRIDA_SOURCE.replace('requestedSlot: 0x10', 'requestedSlot: ' + str(args.entry_slot)).replace('requestedSlots: [0x10]', 'requestedSlots: ' + json.dumps(slot_values)).replace('requestedPath: null', 'requestedPath: ' + json.dumps(str(args.entry_path) if args.entry_path else None)).replace('requestedProject: null', 'requestedProject: ' + json.dumps(str(args.project) if args.project else None)).replace('historyRoundtrip: false', 'historyRoundtrip: ' + ('true' if args.history_roundtrip else 'false'))
        script = session.create_script(source)
        script.on('message', on_message)
        script.load()
        time.sleep(max(0.1, args.seconds))
        result['exitCodeBeforeCapture'] = process_exit_code(spawned_pid)
        try:
            result["capture"] = script.exports_sync.status()
        except Exception as error:
            result["captureError"] = str(error)
            result['exitCodeAfterCaptureError'] = process_exit_code(spawned_pid)
        result["messages"] = messages
        result['exitCodeBeforeCleanup'] = process_exit_code(spawned_pid)
        print(json.dumps({
            "status": "captured",
            "pid": result.get("pid"),
            "events": len(result.get("capture", {}).get("events", [])) if isinstance(result.get("capture"), dict) else None,
            "errors": result.get("capture", {}).get("errors", []) if isinstance(result.get("capture"), dict) else [result.get("captureError")],
            "exitCodeBeforeCleanup": result.get("exitCodeBeforeCleanup")
        }, ensure_ascii=False))
        return 0
    finally:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if bootstrap_script is not None:
            try:
                bootstrap_script.unload()
            except Exception:
                pass
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass
        if spawned_pid is not None:
            try:
                device.kill(spawned_pid)
            except Exception:
                pass
        restore_adapter(moved)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=12.0)
    parser.add_argument("--entry-slot", type=lambda value: int(value, 0), default=0x10)
    parser.add_argument('--entry-slots', type=lambda value: [int(part, 0) for part in value.split(',') if part.strip()], help='run manager entry indices in order after the manager loads')
    parser.add_argument('--entry-path', type=Path, help='select a script entry by dynamically captured source path')
    parser.add_argument('--history-roundtrip', action='store_true', help='invoke dynamically resolved current UndoManager undo/redo/undo on the GUI thread after the selected script')
    parser.add_argument("--project", type=Path)
    parser.add_argument("--host-arg", action="append", default=[], help="pass one additional argument to the host")
    parser.add_argument('--early-pid-attach', action='store_true', help='start the exact host with detached process flags and attach before normal script initialization')
    parser.add_argument('--bootstrap-early', action='store_true', help='load a tiny component gate before the full scheduler and hold the host callback while it attaches')
    parser.add_argument("--out", type=Path, required=True)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
