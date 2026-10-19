"""Capture Note read/transaction ABI evidence via authoritative IDA MCP only."""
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
    for label, name in {"pitch": "Note.getPitch", "detune": "Note.getDetune",
                        "lyrics": "Note.getLyrics", "phonemes": "Note.getPhonemes",
                        "language": "Note.getLanguageOverride", "pitchMode": "Note.getPitchAutoMode"}.items():
        table = int(catalogue[name], 16)
        invoker = ida_bytes.get_qword(table + 16)
        items = list(idautils.FuncItems(invoker))
        calls = [ea for ea in items if idc.print_insn_mnem(ea) == "call" and idc.get_operand_type(ea, 0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == "add" and idc.print_operand(ea, 0) == "rcx" and idc.get_operand_value(ea, 1) == 8]
        if len(calls) != 1 or len(adjust) != 1 or adjust[0] >= calls[0]:
            raise RuntimeError("Not the reviewed closure+8 trampoline: " + name)
        body = idc.get_operand_value(calls[0], 0)
        targets[label], targets[label + "Invoker"] = body, invoker
        tables[table] = 3
        methods[label] = {"name": name, "table": hex(table), "invoker": hex(invoker), "body": hex(body)}
    targets.update(prepare=0x140C109B0, commit=0x140C104F0, clearSource=0x140BE9290,
                   copySource=0x140BE92B0, copyNote=0x140BE9440, sourceCtor=0x140BE9AC0,
                   noteCtor=0x140BEACD0, nativePitch=0x140BEA770, sourceScalar=0x140BEAC60,
                   dynamicCast=0x140A0B4F0)
    result = capture_functions(db, output, targets, tables)
    (Path(output) / "methods.json").write_text(json.dumps(methods, indent=2) + "\n", encoding="utf-8")
    return {"output": result["output"], "functions": len(result["functions"]), "methods": methods}
