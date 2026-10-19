"""Read-only C/host ABI inventory, executed through IDA MCP.

Source matching is lexical, not a C parser. It establishes review candidates,
not signature correctness. IDA annotations and inferred types are untrusted.
"""
from pathlib import Path
import hashlib
import json
import re


def capture_functions(db, output, targets, vtables=None):
    """Capture addressed instructions for a review-selected set of functions."""
    if "index" in targets:
        raise ValueError("Function label 'index' would overwrite the evidence manifest")
    import ida_bytes
    import ida_funcs
    import ida_lines
    import ida_loader
    import ida_nalt
    import idautils
    import idc

    root = Path(__file__).resolve().parents[1]
    out = Path(output).resolve()
    image = root / "captures/synthv-unpacked-fixed.exe"
    raw = image.read_bytes()
    if (out.exists() or not out.is_relative_to(root / "captures")
            or Path(db.path).resolve() != image.resolve()
            or hashlib.sha256(raw).hexdigest() != db.sha256
            or ida_nalt.get_imagebase() != 0x140000000):
        raise ValueError("Wrong analysis identity or output is not new/below captures")
    out.mkdir(parents=True)
    rows = []
    for label, ea in targets.items():
        f = ida_funcs.get_func(ea)
        if not f or f.start_ea != ea:
            raise ValueError(f"Not a function entry: {ea:#x}")
        body = ida_bytes.get_bytes(ea, f.end_ea - ea)
        row = {"label": label, "va": hex(ea), "end_va": hex(f.end_ea),
               "bytes_equal_flat_rva": body == raw[ea - 0x140000000:f.end_ea - 0x140000000],
               "bytes_hex": body.hex(), "inherited_type": idc.get_type(ea),
               "instructions": [{"ea": hex(p), "text": ida_lines.tag_remove(idc.generate_disasm_line(p, 0) or "")}
                                for p in idautils.FuncItems(ea)],
               "pseudocode": db.functions.get_pseudocode(f).to_text()}
        (out / (label + ".json")).write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rows.append({k: row[k] for k in ("label", "va", "bytes_equal_flat_rva")})
    tables = []
    for ea, count in (vtables or {}).items():
        body = ida_bytes.get_bytes(ea, count * 8)
        tables.append({"va": hex(ea), "bytes_hex": body.hex(),
                       "bytes_equal_flat_rva": body == raw[ea - 0x140000000:ea - 0x140000000 + count * 8],
                       "slots": [hex(int.from_bytes(body[i:i + 8], "little")) for i in range(0, len(body), 8)]})
    report = {"input_sha256": db.sha256, "idb_path": ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
              "extractor_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "functions": rows, "tables": tables,
              "limits": ["No host calls or IDB changes; inherited types/names/comments are untrusted."]}
    (out / "index.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"output": str(out), "functions": rows, "tables": tables}


def without_comments(text):
    # Preserve line numbers, strings and character literals.
    pattern = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\n]*'
    return re.sub(pattern, lambda m: "\n" * m[0].count("\n")
                  if m[0].startswith(("/*", "//")) else m[0], text)


def capture(db, output, *, extract_bodies=True):
    import ida_bytes
    import ida_funcs
    import ida_loader
    import ida_nalt
    import idc

    root = Path(__file__).resolve().parents[1]
    out = Path(output).resolve()
    image = root / "captures/synthv-unpacked-fixed.exe"
    if out.exists() or not out.is_relative_to(root / "captures"):
        raise ValueError("Use a NEW output directory below captures")
    if Path(db.path).resolve() != image.resolve():
        raise ValueError("Wrong IDA input")
    raw = image.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != db.sha256 or ida_nalt.get_imagebase() != 0x140000000:
        raise ValueError("IDA input identity mismatch")

    source_files = sorted((root / "sdk/backend/live").glob("*"))
    source_files += sorted((root / "adapter/src").glob("*"))
    sources = []
    pointer_sites = []
    external_addresses = []
    definitions = []
    uses = {}
    for path in source_files:
        if path.suffix not in (".c", ".cpp", ".h"):
            continue
        text = path.read_text(encoding="utf-8-sig")
        code = without_comments(text)
        rel = path.relative_to(root).as_posix()
        sources.append({"path": rel, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        for n, line in enumerate(code.splitlines(), 1):
            for name in set(re.findall(r"\bSV_[A-Z][A-Z0-9_]+\b", line)):
                uses.setdefault(name, []).append({"path": rel, "line": n})
            if re.search(r"\(\s*(?:(?:NTAPI|WINAPI|CALLBACK|APIENTRY|__cdecl|__stdcall|__fastcall)\s+)?\*\s*\w*\s*\)\s*\(", line):
                pointer_sites.append({"path": rel, "line": n, "code": line.strip()})
            if path.name not in ("sv_layout.h", "sv_thunk_tables.c"):
                executable_line = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "", line)
                for address in re.findall(r"\b0x[0-9a-fA-F]+\b", executable_line):
                    if 0x140000000 <= int(address, 16) < 0x150000000:
                        external_addresses.append({"path": rel, "line": n,
                                                   "va": address, "code": line.strip()})
            if path.name == "sv_layout.h":
                match = re.match(r"\s*#define\s+(SV_\w+)\s+(.+)", line)
                if match:
                    definitions.append({"name": match[1], "line": n,
                                        "expression": match[2].strip()})

    functions = {f.start_ea: f for f in db.functions.get_all()}
    addresses = []
    for item in definitions:
        match = re.fullmatch(r"(0x[0-9a-fA-F]+)(?:[uUlL]*)", item["expression"])
        if not match or not item["name"].startswith("SV_VA_"):
            continue
        ea = int(match[1], 16)
        f = ida_funcs.get_func(ea)
        row = dict(item, va=hex(ea), consumers=[s for s in uses.get(item["name"], [])
                                             if not s["path"].endswith("/sv_layout.h")])
        row["classification"] = ("function_entry" if ea in functions else
                                 "inside_function" if f else "data_or_unclassified")
        if f:
            row["containing_function"] = hex(f.start_ea)
            body = ida_bytes.get_bytes(f.start_ea, f.end_ea - f.start_ea)
            row["bytes_equal_flat_rva"] = body == raw[f.start_ea - 0x140000000:f.end_ea - 0x140000000]
        addresses.append(row)

    # Native cores called directly by current handwritten consumers. Script
    # invokers are included as reference callers, not treated as plain cores.
    names = [
        "SV_VA_AUTO_ADD_NATIVE", "SV_VA_PROJECT_SET_CURRENT_TRACK",
        "SV_VA_MAIN_EDITOR_SET_TG", "SV_VA_GET_ACTIVE_WINDOW",
        "SV_VA_PLAYBACK_HEAD_NATIVE", "SV_VA_PLAYBACK_PLAY_NATIVE",
        "SV_VA_PLAYBACK_PAUSE_NATIVE", "SV_VA_PROJECT_DURATION_NATIVE",
        "SV_VA_PROJ_REMOVE_TRACK_NATIVE", "SV_VA_NG_REMOVE_NOTE_NATIVE",
        "SV_VA_HOST_OPERATOR_NEW", "SV_VA_NGR_CTOR", "SV_VA_TRACK_ADD_REF",
        "SV_VA_NOTE_CTOR", "SV_VA_NG_ADD_NOTE_NATIVE",
        "SV_VA_NOTE_UNDO_PREPARE", "SV_VA_NOTE_UNDO_COMMIT",
        "SV_VA_NOTE_MARK_DIRTY", "SV_VA_TRACK_PREPARE_REF_UNDO",
        "SV_VA_TRACK_COMMIT_REF_UNDO", "SV_VA_PROJECT_NEW_UNDO_NATIVE",
        "SV_VA_UNDO_MANAGER_UNDO", "SV_VA_UNDO_MANAGER_REDO",
        "SV_VA_REF_RESOLVE_DB_DESC", "SV_VA_REF_SET_DB_DESC", "SV_VA_DESC_RELEASE_ALL",
        "SV_VA_TRACK_SET_NAME_CORE", "SV_VA_NG_SET_NAME_CORE",
        "SV_VA_DYNAMIC_CAST", "SV_VA_BINDING_UNWRAP", "SV_VA_POOL_GET",
        "SV_VA_POOL_ENTER", "SV_VA_POOL_INTERN",
    ]
    targets = {item["name"]: int(item["va"], 16) for item in addresses if item["name"] in names}
    targets.update({"lua_source_slot9": 0x140B85660, "lua_source_helper": 0x140B84F00,
                    "lua_finish_slot15": 0x140B852E0, "lua_base_ctor": 0x140BD11E0,
                    "official_script_runner_1": 0x140BD31F0,
                    "official_script_runner_2": 0x140BD36D0,
                    "official_script_runner_3": 0x140BD39C0,
                    "note_pitch_invoker": 0x140BBC310,
                    "project_remove_track_invoker": 0x140B9F060,
                    "track_add_ref_invoker": 0x140BA88D0})
    if not extract_bodies:
        # Source/definition refresh keeps address byte checks but avoids
        # repeating historical decompilation unrelated to the current change.
        targets = {}
    out.mkdir(parents=True)
    extracted = []
    for name, ea in targets.items():
        f = functions.get(ea)
        row = {"label": name, "va": hex(ea)}
        if not f:
            row["error"] = "Not an IDA function entry"
        else:
            body = ida_bytes.get_bytes(ea, f.end_ea - ea)
            row.update({"end_va": hex(f.end_ea),
                        "bytes_hex": body.hex(),
                        "bytes_equal_flat_rva": body == raw[ea - 0x140000000:f.end_ea - 0x140000000],
                        "inherited_name": idc.get_func_name(ea),
                        "inherited_type": idc.get_type(ea),
                        "callers": [hex(c.start_ea) for c in db.functions.get_callers(f)],
                        "disassembly": db.functions.get_disassembly(f)})
            try:
                row["pseudocode"] = db.functions.get_pseudocode(f).to_text()
            except Exception as exc:
                row["pseudocode_error"] = str(exc)
        (out / (name + ".json")).write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        extracted.append({key: value for key, value in row.items()
                          if key not in ("bytes_hex", "disassembly", "pseudocode")})
    inventory = {"input_sha256": sha, "idb_path": ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
                 "extracted_bodies_requested": extract_bodies,
                 "source_files": sources, "layout_definitions": definitions,
                 "va_classifications": addresses,
                 "function_pointer_sites_lexical": pointer_sites,
                 "numeric_host_addresses_outside_owner": external_addresses,
                 "extracted_functions": extracted,
                 "limits": ["Lexical source inventory is not a C parser or complete call graph.",
                            "Entry/byte agreement does not prove calling convention or semantics.",
                            "Inherited IDA types/names/comments are not independent evidence.",
                            "No host execution or IDB modification."]}
    (out / "inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"output": str(out), "source_files": len(sources),
            "layout_definitions": len(definitions), "va_definitions": len(addresses),
            "classification_counts": {kind: sum(r["classification"] == kind for r in addresses)
                                       for kind in ("function_entry", "inside_function", "data_or_unclassified")},
            "pointer_sites_lexical": len(pointer_sites),
            "numeric_addresses_outside_owner": external_addresses,
            "extracted_functions": len(extracted),
            "entry_errors": [r for r in extracted if "error" in r],
            "byte_mismatches": [r for r in addresses + extracted if r.get("bytes_equal_flat_rva") is False]}
