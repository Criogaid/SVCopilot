"""Read-only IDA MCP extraction of seven scalar getter bodies and trampolines."""
from pathlib import Path
import json
from extract_scalar_boundaries_ida import capture as scalar_capture, METHODS


def capture(db, output):
    # Reuse the reviewed bounded extractor; add Track.isBounced to its catalogue.
    # This does not assign an ABI from an inherited function name or IDA type.
    METHODS["trackBounced"] = "Track.isBounced"
    return scalar_capture(db, output)


def capture_offsets(db, output):
    """Ref setters use their own Track transaction, not the Note edit path."""
    import ida_bytes
    import idautils
    import idc
    from audit_c_abi_ida import capture_functions
    root = Path(__file__).resolve().parents[1]
    entries = json.loads((root / 'captures/thunk-tables.json').read_text(encoding='utf-8'))
    targets, tables, methods = {}, {}, {}
    for label, method in (('time', 'NoteGroupReference.setTimeOffset'),
                          ('pitch', 'NoteGroupReference.setPitchOffset')):
        table = int(entries[method], 16)
        invoker = ida_bytes.get_qword(table + 16)
        items = list(idautils.FuncItems(invoker))
        calls = [ea for ea in items if idc.print_insn_mnem(ea) == 'call'
                 and idc.get_operand_type(ea, 0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == 'add'
                  and idc.print_operand(ea, 0) == 'rcx' and idc.get_operand_value(ea, 1) == 8]
        if len(calls) != 1 or len(adjust) != 1 or adjust[0] >= calls[0]:
            raise ValueError('Unexpected Ref invoker: ' + method)
        body = idc.get_operand_value(calls[0], 0)
        targets[label + 'Invoker'], targets[label] = invoker, body
        tables[table] = 3
        methods[label] = dict(name=method, table=hex(table), invoker=hex(invoker), body=hex(body))
    targets.update(refIndex=0x140C118F0, prepare=0x140C10350,
                   dirty=0x140C0D1D0, commit=0x140C0F780)
    result = capture_functions(db, output, targets, tables)
    (Path(output) / 'methods.json').write_text(json.dumps(methods, indent=2) + '\n', encoding='utf-8')
    return result
