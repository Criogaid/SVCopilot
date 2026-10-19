"""Load in IDA MCP with runpy, then call capture(db, new_output_directory).

Read-only extraction of SDK foundation candidates. Names, comments and Hex-Rays
types are inherited annotations; the instruction bytes are recorded separately.
No host process attachment, database annotation, or database save is performed.
"""
from pathlib import Path
import hashlib
import json
import struct


def capture(db, output):
    import ida_bytes
    import ida_loader
    import ida_nalt
    import idc

    root = Path(__file__).resolve().parents[1]
    out = Path(output).resolve()
    if not out.is_relative_to((root / "captures").resolve()) or out.exists():
        raise ValueError("Output must be a NEW directory below captures")
    expected = root / "captures/synthv-unpacked-fixed.exe"
    if Path(db.path).resolve() != expected.resolve():
        raise ValueError("Wrong IDA analysis input")
    raw = expected.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != db.sha256 or ida_nalt.get_imagebase() != 0x140000000:
        raise ValueError("IDA input identity differs from on-disk analysis image")
    out.mkdir(parents=True, exist_ok=False)
    all_functions = {f.start_ea: f for f in db.functions.get_all()}
    env_table = 0x1415974A0
    slots = struct.unpack_from("<16Q", raw, env_table - 0x140000000)
    targets = {
        "lua_environment_ctor_candidate": 0x140B85860,
        "environment_finish_candidate": 0x140B82010,
        "environment_wire_candidate": 0x140BD0CD0,
        "utf8_string_ctor_candidate": 0x1408059A0,
        "narrow_string_ctor_candidate": 0x140805450,
        "string_release_candidate": 0x140709960,
        "project_open_candidate": 0x140A84EB0,
        "project_parse_install_candidate": 0x140A84CE0,
        "project_install_candidate": 0x140A856F0,
        "env_slot0_release": slots[0],
        "env_slot9_source": slots[9],
        "env_slot15_finish": slots[15],
    }
    rows = []
    for label, ea in targets.items():
        f = all_functions.get(ea)
        row = {"label": label, "va": hex(ea)}
        if f is None:
            row["error"] = "Not an IDA-recognized function entry"
        else:
            body = ida_bytes.get_bytes(f.start_ea, f.end_ea - f.start_ea)
            row.update({"end_va": hex(f.end_ea),
                        "bytes_equal_flat_rva": body == raw[f.start_ea - 0x140000000:f.end_ea - 0x140000000],
                        "bytes_sha256": hashlib.sha256(body).hexdigest(),
                        "inherited_name": idc.get_func_name(ea),
                        "inherited_repeatable_comment": idc.get_func_cmt(ea, 1),
                        "callers": [hex(c.start_ea) for c in db.functions.get_callers(f)],
                        "disassembly": db.functions.get_disassembly(f)})
            try:
                row["pseudocode"] = db.functions.get_pseudocode(f).to_text()
            except Exception as exc:
                row["pseudocode_error"] = str(exc)
        rows.append(row)
        (out / f"{label}.json").write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {"input_path": str(expected), "input_sha256": sha,
              "idb_path": ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
              "env_vtable": hex(env_table), "env_slots": [hex(x) for x in slots],
              "functions": rows,
              "limits": ["Candidate semantics require instruction/caller analysis.",
                         "Inherited names, comments and decompiler types are not independent proof.",
                         "No real-host execution is performed."]}
    (out / "evidence.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"output": str(out), "functions": len(rows),
            "entry_errors": [r["label"] for r in rows if "error" in r],
            "byte_mismatches": [r["label"] for r in rows if r.get("bytes_equal_flat_rva") is False]}
