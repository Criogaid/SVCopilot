"""Capture bounded Track/NoteGroup text bindings through authoritative IDA."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions


def capture(db, output):
    import ida_bytes
    import idautils
    import idc
    root = Path(__file__).resolve().parents[1]
    catalogue = json.loads((root / "captures/thunk-tables.json").read_text(encoding="utf-8"))
    targets, tables, methods = {}, {}, {}
    for label, name in {"trackName": "Track.getName", "groupName": "NoteGroup.getName", "groupUUID": "NoteGroup.getUUID",
                        "trackSetName": "Track.setName", "groupSetName": "NoteGroup.setName"}.items():
        table = int(catalogue[name], 16)
        invoker = ida_bytes.get_qword(table + 16)
        items = list(idautils.FuncItems(invoker))
        calls = [ea for ea in items if idc.print_insn_mnem(ea) == "call" and idc.get_operand_type(ea, 0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == "add" and idc.print_operand(ea, 0) == "rcx" and idc.get_operand_value(ea, 1) == 8]
        if len(calls) != 1 or len(adjust) != 1 or adjust[0] >= calls[0]:
            raise RuntimeError("Unreviewed closure trampoline: " + name)
        body = idc.get_operand_value(calls[0], 0)
        targets[label], targets[label + "Invoker"] = body, invoker
        tables[table] = 3
        methods[label] = {"name": name, "table": hex(table), "invoker": hex(invoker), "body": hex(body)}
    targets["dynamicCast"] = 0x140A0B4F0
    result = capture_functions(db, output, targets, tables)
    (Path(output) / "methods.json").write_text(json.dumps(methods, indent=2) + "\n", encoding="utf-8")
    return {"functions": len(result["functions"]), "methods": methods}
