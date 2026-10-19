"""Bounded name setter/core admission through IDA MCP; no host invocation."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions


def capture(db, output):
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root/'captures/thunk-tables.json').read_bytes())
    targets, tables, methods = {}, {}, {}
    for label, name, core in (('track', 'Track.setName', 0x140c0d960), ('group', 'NoteGroup.setName', 0x140c0e440)):
        table = int(catalog[name], 16)
        closure = ida_bytes.get_qword(table+16)
        items = list(idautils.FuncItems(closure))
        calls = [idc.get_operand_value(ea, 0) for ea in items if idc.print_insn_mnem(ea) == 'call' and idc.get_operand_type(ea, 0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == 'add' and idc.print_operand(ea, 0) == 'rcx' and idc.get_operand_value(ea, 1) == 8]
        assert len(calls) == len(adjust) == 1, name
        body = calls[0]
        body_calls = [idc.get_operand_value(ea, 0) for ea in idautils.FuncItems(body) if idc.print_insn_mnem(ea) == 'call' and idc.get_operand_type(ea, 0) == idc.o_near]
        assert core in body_calls, 'Inherited core is not the addressed official call: '+name
        targets.update({label+'Closure': closure, label+'Body': body, label+'Core': core})
        tables[table] = 3
        sites = []
        for x in idautils.XrefsTo(table):
            f = ida_funcs.get_func(x.frm)
            if f and idc.print_insn_mnem(x.frm) == 'lea': sites.append({'site': hex(x.frm), 'function': hex(f.start_ea)})
        methods[name] = {'table': hex(table), 'closure': hex(closure), 'body': hex(body), 'core': hex(core), 'body_calls': list(map(hex, body_calls)), 'registration_candidates': sites}
    result = capture_functions(db, output, targets, tables)
    out = Path(output)
    (out/'methods.json').write_text(json.dumps(methods, indent=2)+'\n', encoding='utf-8')
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    return {'functions': len(result['functions']), 'methods': methods}
