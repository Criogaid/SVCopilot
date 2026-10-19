"""Capture bounded structured/Note getter evidence through IDA MCP only.

Run capture(db, new_directory) via IDA execute_python. Existing names/types are
recorded as annotations; function bytes must equal the fixed flat-RVA image.
"""
import hashlib
import json
from pathlib import Path


def capture(db, output):
    import ida_bytes
    import ida_funcs
    import ida_kernwin
    import ida_loader
    import ida_nalt
    import idautils
    import idc

    root = Path(__file__).resolve().parents[1]
    image = root / "captures/synthv-unpacked-fixed.exe"
    raw = image.read_bytes()
    out = Path(output).resolve()
    if (out.exists() or not out.is_relative_to(root / "captures") or
            Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve() != (root / "captures/synthv-unpacked-fixed.exe.i64").resolve() or
            hashlib.sha256(raw).hexdigest() != db.sha256 or ida_nalt.get_imagebase() != 0x140000000):
        raise RuntimeError("Database/input identity or output precondition failed")
    out.mkdir(parents=True)
    report = {"input_sha256": db.sha256, "ida_version": ida_kernwin.get_kernel_version(),
              "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "functions": {}, "tables": {},
              "limits": ["Static instructions/bytes; existing types/names are not calling convention proof.",
                         "Getter enum mapping does not establish setter/deserializer validation."]}
    for label, va in {"fxBuilder": 0x140C56AA0, "attributeBuilder": 0x140BCCCE0,
                      "attributes": 0x140BBE350, "language": 0x140BBF090,
                      "detune": 0x140BBEC20, "dynamicCast": 0x140A0B4F0}.items():
        func = ida_funcs.get_func(va)
        if not func or func.start_ea != va:
            raise RuntimeError("Unexpected function boundary " + hex(va))
        data = ida_bytes.get_bytes(va, func.end_ea-va)
        if data != raw[va-0x140000000:func.end_ea-0x140000000]:
            raise RuntimeError("Function bytes differ " + hex(va))
        row = {"va": hex(va), "end_va": hex(func.end_ea), "bytes_hex": data.hex(), "bytes_equal_flat_rva": True,
               "instructions": [{"ea": hex(e), "text": idc.generate_disasm_line(e, 0)} for e in idautils.FuncItems(va)],
               "pseudocode": "\n".join(db.pseudocode.get_text(va)), "comment": ida_funcs.get_func_cmt(func, True)}
        path = out / (hex(va) + ".json")
        path.write_text(json.dumps(row, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        report["functions"][label] = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    for label, va in {"attributes": 0x14159B770, "fx": 0x141599090,
                      "language": 0x14159A9E0, "detune": 0x14159ACC8}.items():
        data = ida_bytes.get_bytes(va, 24)
        if data != raw[va-0x140000000:va-0x140000000+24]:
            raise RuntimeError("Closure bytes differ")
        report["tables"][label] = {"va": hex(va), "bytes_hex": data.hex(),
                                    "invoker": hex(ida_bytes.get_qword(va+16))}
    report["note_cast"] = {"source": hex(idc.get_operand_value(0x140BBE43D, 1)),
                           "destination": hex(idc.get_operand_value(0x140BBE436, 1)), "return_site": "0x140bbe44e"}
    if report["note_cast"]["source"] != "0x1418ae200" or report["note_cast"]["destination"] != "0x1418b0878":
        raise RuntimeError("Observed Note cast differs")
    (out / "index.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return {"status": "captured", "functions": len(report["functions"]), "tables": len(report["tables"]), "path": str(out)}
