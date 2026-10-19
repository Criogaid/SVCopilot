"""Capture selected time/reference/mixer getters through the authoritative IDA DB.

Invoke capture(db, new_output_directory) through IDA MCP. Only writes evidence;
does not annotate/patch IDA, modify the input image or invoke the running host.
"""
import json
from pathlib import Path

from audit_c_abi_ida import capture_functions


METHODS = {
    "allTempos": "TimeAxis.getAllTempoMarks", "allMeters": "TimeAxis.getAllMeasureMarks",
    "tempoAt": "TimeAxis.getTempoMarkAt", "meterAt": "TimeAxis.getMeasureMarkAt",
    "meterAtBlick": "TimeAxis.getMeasureMarkAtBlick", "seconds": "TimeAxis.getSecondsFromBlick",
    "blicks": "TimeAxis.getBlickFromSeconds", "refPitch": "NoteGroupReference.getPitchOffset",
    "refTime": "NoteGroupReference.getTimeOffset", "mixerMute": "TrackMixer.isMuted",
    "mixerSolo": "TrackMixer.isSolo", "mixerGain": "TrackMixer.getGainDecibel",
    "mixerPan": "TrackMixer.getPan", "trackMixer": "Track.getMixer", "projectAxis": "Project.getTimeAxis",
}


def capture(db, output):
    import ida_bytes
    import idautils
    import idc

    root = Path(__file__).resolve().parents[1]
    entries = json.loads((root / "captures/thunk-tables.json").read_text(encoding="utf-8"))
    targets, tables, methods = {}, {}, {}
    for label, name in METHODS.items():
        table = int(entries[name], 16)
        invoker = ida_bytes.get_qword(table + 16)
        items = list(idautils.FuncItems(invoker))
        calls = [e for e in items if idc.print_insn_mnem(e) == "call" and idc.get_operand_type(e, 0) == idc.o_near]
        adjust = [e for e in items if idc.print_insn_mnem(e) == "add" and idc.print_operand(e, 0) == "rcx" and idc.get_operand_value(e, 1) == 8]
        if len(calls) != 1 or len(adjust) != 1 or adjust[0] >= calls[0]:
            raise RuntimeError("Invoker is not the reviewed closure+8 trampoline: " + name)
        body = idc.get_operand_value(calls[0], 0)
        targets[label + "Invoker"], targets[label] = invoker, body
        tables[table] = 3
        methods[label] = {"name": name, "table": hex(table), "invoker": hex(invoker), "body": hex(body)}
    targets.update(tempoBuilder=0x140BCDE00, meterBuilder=0x140BCE160,
                   tempoLookup=0x140C072D0, meterLookup=0x140C07A10,
                   dynamicCast=0x140A0B4F0)
    report = capture_functions(db, output, targets, tables)
    (Path(output) / "methods.json").write_text(json.dumps(methods, indent=2) + "\n", encoding="utf-8")
    return {"output": report["output"], "functions": len(report["functions"]), "tables": len(tables), "methods": methods}
