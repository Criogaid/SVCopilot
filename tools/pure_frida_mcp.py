#!/usr/bin/env python3
"""Pure Frida stdio MCP for the bounded Synthesizer V Studio 2.3.0 business runner.

The runner exposes fixed, structured project and note operations. It never loads
the sideload adapter, opens the legacy RPC socket, or exposes arbitrary native
calls or Lua source execution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any


BUSINESS_TOOLS = (
    "project.read",
    "track.read",
    "group.read",
    "note.read",
    "note.write",
    "transaction.undo",
    "transaction.redo",
)

READ_TOOLS = {"project.read", "track.read", "group.read", "note.read"}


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
    definitions: list[tuple[str, str, dict[str, Any]]] = [
        ("host.identity", "Return exact host identity and module isolation.", {}),
        ("host.abi_status", "Return dynamically resolved 2.3.0 ABI evidence.", {}),
        ("host.context_status", "Return observed official Lua context evidence.", {}),
        ("project.read", "Read the real current project, tracks, group references and bounded note rows.", {}),
        ("track.read", "Read one real track by its one-based project index.", {"trackIndex": {"type": "integer", "minimum": 1}}),
        ("group.read", "Read one real group reference by one-based track and group indices.", {"trackIndex": {"type": "integer", "minimum": 1}, "groupIndex": {"type": "integer", "minimum": 1}}),
        ("note.read", "Read one real note by one-based track, group and note indices.", {"trackIndex": {"type": "integer", "minimum": 1}, "groupIndex": {"type": "integer", "minimum": 1}, "noteIndex": {"type": "integer", "minimum": 1}}),
        ("note.write", "Create one detached Note and attach it through the official Project transaction path.", {"pitch": {"type": "integer", "minimum": 0, "maximum": 127}, "onset": {"type": "integer"}, "duration": {"type": "integer", "minimum": 1}, "lyrics": {"type": "string", "maxLength": 1024}}),
        ("transaction.undo", "Execute the bounded official transaction and return its real undo phase.", {}),
        ("transaction.redo", "Execute the bounded official transaction and return its real redo phase.", {}),
        ("host.final_state", "Return bounded host and context state.", {}),
        ("host.cleanup", "Detach the current Frida session.", {}),
    ]
    return [
        {
            "name": name,
            "description": description,
            "inputSchema": {"type": "object", "properties": properties, "additionalProperties": False},
        }
        for name, description, properties in definitions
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

def host_identity() -> dict[str, Any]:
    host = Path(r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe")
    value: dict[str, Any] = {"path": str(host), "exists": host.is_file()}
    if host.is_file():
        value["size"] = host.stat().st_size
        value["sha256"] = hashlib.sha256(host.read_bytes()).hexdigest()
    return value

def _frida_python() -> str:
    candidates = [os.environ.get("SV2_FRIDA_PYTHON"), r"C:\Python312\python.exe", sys.executable]
    for candidate in candidates:
        if not candidate or not Path(candidate).is_file():
            continue
        probe = subprocess.run([candidate, "-c", "import frida"], capture_output=True, text=True, check=False)
        if probe.returncode == 0:
            return candidate
    raise RuntimeError("No Python interpreter with the frida package was found; set SV2_FRIDA_PYTHON")


def _lua_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")

def _validate_arguments(name: str, arguments: dict[str, Any]) -> dict[str, Any] | None:
    allowed = {
        "project.read": set(),
        "track.read": {"trackIndex"},
        "group.read": {"trackIndex", "groupIndex"},
        "note.read": {"trackIndex", "groupIndex", "noteIndex"},
        "note.write": {"pitch", "onset", "duration", "lyrics"},
        "transaction.undo": set(),
        "transaction.redo": set(),
    }.get(name)
    if allowed is None:
        return None
    unknown = sorted(set(arguments) - allowed)
    if unknown:
        return {"status": "invalid_input", "field": unknown[0], "rule": "unknown field", "allowed": sorted(allowed)}
    if name in READ_TOOLS - {"project.read"}:
        for field in allowed:
            value = arguments.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                return {"status": "invalid_input", "field": field, "rule": "integer >= 1", "allowed": "one-based object index"}
    if name == "note.write":
        checks = (
            ("pitch", arguments.get("pitch", 60), lambda value: isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 127, "integer in [0, 127]"),
            ("onset", arguments.get("onset", 0), lambda value: isinstance(value, int) and not isinstance(value, bool) and -(1 << 63) <= value <= (1 << 63) - 1, "signed int64"),
            ("duration", arguments.get("duration", 705600), lambda value: isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= (1 << 63) - 1, "positive int64"),
            ("lyrics", arguments.get("lyrics", "codex-mcp"), lambda value: isinstance(value, str) and len(value.encode("utf-8")) <= 1024 and "\x00" not in value, "UTF-8 string <= 1024 bytes without NUL"),
        )
        for field, value, predicate, rule in checks:
            if not predicate(value):
                return {"status": "invalid_input", "field": field, "rule": rule, "allowed": rule}
    return None


def _business_lua(operation: str, output_path: Path, arguments: dict[str, Any]) -> str:
    if operation == "project.read":
        body = '''    local project = SV:getProject()\n    assert(project ~= nil, "SV.getProject() returned nil")\n    local parent = project:getParent()\n    out.hasParent = parent ~= nil\n    out.fileName = project:getFileName()\n    out.trackCount = project:getNumTracks()\n    out.tracks = {}\n    for ti = 1, out.trackCount do\n      local track = project:getTrack(ti)\n      local tr = {index=ti, name=track:getName(), groupCount=track:getNumGroups(), groups={}}\n      for gi = 1, tr.groupCount do\n        local ref = track:getGroupReference(gi)\n        local group = ref and ref:getTarget() or nil\n        local gr = {index=gi, hasTarget=group ~= nil, notes=0, noteRows={}}\n        if group then\n          gr.uuid = group:getUUID()\n          gr.name = group:getName()\n          gr.notes = group:getNumNotes()\n          for ni = 1, math.min(gr.notes, 16) do\n            local note = group:getNote(ni)\n            gr.noteRows[#gr.noteRows + 1] = {index=ni, pitch=note:getPitch(), onset=note:getOnset(), duration=note:getDuration(), lyrics=note:getLyrics()}\n          end\n        end\n        tr.groups[#tr.groups + 1] = gr\n      end\n      out.tracks[#out.tracks + 1] = tr\n    end\n    out.ok = true\n'''
    elif operation == "note.write":
        pitch = arguments.get("pitch", 60)
        onset = arguments.get("onset", 0)
        duration = arguments.get("duration", 705600)
        lyrics = _lua_escape(arguments.get("lyrics", "codex-mcp"))
        body = f'''    local project = SV:getProject()\n    assert(project ~= nil, "SV.getProject() returned nil")\n    local track = project:getTrack(1)\n    assert(track ~= nil, "project has no track 1")\n    out.before = project:getNumNoteGroupsInLibrary()\n    local group = SV:create("NoteGroup")\n    local note = SV:create("Note")\n    assert(group ~= nil and note ~= nil, "official factory returned nil")\n    group:setName("Codex Frida MCP Scratch")\n    note:setPitch({pitch}); note:setOnset({onset}); note:setDuration({duration}); note:setLyrics("{lyrics}")\n    group:addNote(note)\n    project:newUndoRecord()\n    out.added = project:addNoteGroup(group)\n    out.after = project:getNumNoteGroupsInLibrary()\n    local readback = project:getNoteGroup(out.added)\n    local readbackNote = readback:getNote(1)\n    out.name = readback:getName(); out.notes = readback:getNumNotes(); out.pitch = readbackNote:getPitch(); out.onset = readbackNote:getOnset(); out.duration = readbackNote:getDuration(); out.lyrics = readbackNote:getLyrics()\n    local reference = SV:create("NoteGroupReference", readback)\n    assert(reference ~= nil, "official reference factory returned nil")\n    out.referenceIndex = track:addGroupReference(reference)\n    local attachedRef = track:getGroupReference(out.referenceIndex)\n    local attachedGroup = attachedRef and attachedRef:getTarget() or nil\n    assert(attachedGroup ~= nil, "official track reference returned nil target")\n    local attachedNote = attachedGroup:getNote(1)\n    out.trackGroupCount = track:getNumGroups()\n    out.attachedNotes = attachedGroup:getNumNotes()\n    out.attached = {{pitch=attachedNote:getPitch(), onset=attachedNote:getOnset(), duration=attachedNote:getDuration(), lyrics=attachedNote:getLyrics()}}\n    out.ok = true\n'''
    else:
        raise ValueError(f"unsupported business operation: {operation}")
    header = '''function getClientInfo()\n  return {name="Codex Pure Frida MCP", category="SVCopilot Probes", author="Codex", versionNumber=1, minEditorVersion=65537}\nend\nlocal function esc(s) return tostring(s or ""):gsub('\\\\','\\\\\\\\'):gsub('"','\\\\"'):gsub('\\n','\\\\n'):gsub('\\r','\\\\r') end\nlocal function ser(x)\n  if x == nil then return "null" end\n  if type(x) == "boolean" or type(x) == "number" then return tostring(x) end\n  if type(x) == "string" then return '"' .. esc(x) .. '"' end\n  if type(x) == "table" then\n    local array, n = true, 0\n    for k,_ in pairs(x) do if type(k) ~= "number" then array = false elseif k > n then n = k end end\n    local parts = {}\n    if array then for i=1,n do parts[#parts+1] = ser(x[i]) end; return "[" .. table.concat(parts, ",") .. "]" end\n    for k,v in pairs(x) do parts[#parts+1] = '"' .. esc(k) .. '":' .. ser(v) end\n    return "{" .. table.concat(parts, ",") .. "}"\n  end\n  return "null"\nend\nfunction main()\n  local out = {ok=false}\n  local ok, err = pcall(function()\n'''
    tail = '''  end)\n  if not ok then out.error = tostring(err) end\n  local f = io.open("__OUTPUT__", "w")\n  if f then f:write(ser(out)); f:close() end\n  if SV and SV.finish then SV:finish() end\nend\n'''
    return header + body + tail.replace("__OUTPUT__", _lua_escape(str(output_path)))


def run_business_operation(operation: str, seconds: float, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    arguments = arguments or {}
    validation = _validate_arguments(operation, arguments)
    if validation is not None:
        return validation
    if operation not in {"project.read", "note.write"}:
        return {"status": "unsupported", "operation": operation, "reason": "fixed runner is not implemented"}
    root = Path(__file__).resolve().parent.parent
    script_dir = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))) / "Dreamtonics" / "Synthesizer V Studio 2" / "scripts"
    output_path = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "SVCopilot" / "runtime" / f"pure-frida-mcp-{uuid.uuid4().hex}.json"
    script_path = script_dir / f"0_CodexPureFridaMcp_{uuid.uuid4().hex}.lua"
    report_path = root / "captures" / "pure-frida-2.3" / f"mcp-{operation.replace('.', '-')}-{uuid.uuid4().hex}.json"
    script_dir.mkdir(parents=True, exist_ok=True)
    script_path.write_text(_business_lua(operation, output_path, arguments), encoding="utf-8")
    command = [_frida_python(), "-X", "utf8", str(root / "tools" / "pure_frida_message_scheduler_probe.py"), "--seconds", str(seconds), "--entry-path", str(script_path), "--entry-slot", "0x10", "--out", str(report_path)]
    if operation == "note.write": command.append("--history-roundtrip")
    try:
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=seconds + 60, check=False)
        report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
        business = json.loads(output_path.read_text(encoding="utf-8")) if output_path.is_file() else {"ok": False, "error": "Lua result missing"}
        capture = report.get("capture", {}) if isinstance(report.get("capture"), dict) else {}
        events = capture.get("events", [])
        history = next((row for row in events if row.get("kind") == "history_roundtrip"), None)
        history_required = operation == "note.write"
        status = "passed" if completed.returncode == 0 and business.get("ok") is True and not report.get("captureError") and (not history_required or (history is not None and history.get("status") == "passed")) else "failed"
        return {"status": status, "operation": operation, "business": business, "history": history, "host": capture.get("host"), "baseline": capture.get("baseline"), "events": len(events), "exceptions": capture.get("exceptions", []), "report": str(report_path), "stdout": completed.stdout[-2000:], "stderr": completed.stderr[-2000:]}
    except subprocess.TimeoutExpired as error:
        return {"status": "failed", "operation": operation, "error": str(error)}
    finally:
        for path in (script_path, output_path):
            try: path.unlink()
            except FileNotFoundError: pass

def _select_read(result: dict[str, Any], name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if result.get("status") != "passed":
        return result
    business = result.get("business", {})
    if name == "project.read":
        return result
    tracks = business.get("tracks", [])
    track_index = arguments.get("trackIndex", 1) - 1
    if not isinstance(track_index, int) or track_index < 0 or track_index >= len(tracks):
        return {"status": "failed", "operation": name, "reason": "trackIndex is outside the current host project"}
    track = tracks[track_index]
    if name == "track.read":
        return {"status": "passed", "operation": name, "track": track, "report": result.get("report"), "host": result.get("host")}
    groups = track.get("groups", [])
    group_index = arguments.get("groupIndex", 1) - 1
    if not isinstance(group_index, int) or group_index < 0 or group_index >= len(groups):
        return {"status": "failed", "operation": name, "reason": "groupIndex is outside the current host track"}
    group = groups[group_index]
    if name == "group.read":
        return {"status": "passed", "operation": name, "group": group, "report": result.get("report"), "host": result.get("host")}
    note_index = arguments.get("noteIndex", 1) - 1
    notes = group.get("noteRows", [])
    if not isinstance(note_index, int) or note_index < 0 or note_index >= len(notes):
        return {"status": "failed", "operation": name, "reason": "noteIndex is outside the bounded note rows returned by the host"}
    return {"status": "passed", "operation": name, "note": notes[note_index], "report": result.get("report"), "host": result.get("host")}


def run(args: argparse.Namespace) -> int:
    bridge = Session(args.pid) if args.pid is not None else None
    last_result: dict[str, Any] | None = None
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
                write_message({"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "sv2-pure-frida", "version": "0.2.0"}}})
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
                context = bridge.context_status() if bridge is not None else (last_result or {})
                if name == "host.identity":
                    value = host_identity()
                elif name == "host.abi_status":
                    value = (last_result or {}).get("baseline", {"status": "unsupported", "reason": "run a business tool first"})
                elif name == "host.context_status":
                    value = {"status": "passed" if last_result and last_result.get("business", {}).get("ok") else "unsupported", "host": (last_result or {}).get("host"), "events": (last_result or {}).get("events", 0), "exceptions": (last_result or {}).get("exceptions", [])}
                elif name in READ_TOOLS or name == "note.write":
                    if args.spawn_business:
                        last_result = run_business_operation("project.read" if name in READ_TOOLS else "note.write", args.business_seconds, arguments)
                        value = _select_read(last_result, name, arguments) if name in READ_TOOLS else last_result
                    else:
                        value = {"status": "unsupported", "reason": "start with --spawn-business"}
                elif name in {"transaction.undo", "transaction.redo"}:
                    if not args.spawn_business:
                        value = {"status": "unsupported", "reason": "start with --spawn-business"}
                    else:
                        last_result = run_business_operation("note.write", args.business_seconds, arguments)
                        history = last_result.get("history") if isinstance(last_result, dict) else None
                        phase = "afterUndo" if name == "transaction.undo" else "afterRedo"
                        value = {"status": "passed" if history and history.get("status") == "passed" else "failed", "operation": name, "phase": phase, "history": history, "report": last_result.get("report")}
                elif name == "host.final_state":
                    value = last_result or {"status": "unsupported", "reason": "no business operation has run"}
                elif name == "host.cleanup":
                    if bridge is not None: bridge.close()
                    value = {"status": "cleaned", "pid": args.pid}
                else:
                    raise ValueError(f"unknown tool {name}")
                is_error = isinstance(value, dict) and value.get("status") in {"unsupported", "failed", "invalid_input"}
                write_message({"jsonrpc": "2.0", "id": request_id, "result": result_text(value, is_error)})
            except Exception as error:
                write_message({"jsonrpc": "2.0", "id": request_id, "result": result_text({"error": str(error)}, True)})
    finally:
        if bridge is not None: bridge.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--spawn-business", action="store_true", help="run fixed business operations through pure Frida")
    parser.add_argument("--business-seconds", type=float, default=180.0)
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
