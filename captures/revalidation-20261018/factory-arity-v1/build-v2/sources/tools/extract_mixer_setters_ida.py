"""Capture five scalar setter closures/bodies; catalogue names are only leads.

Run through IDA MCP. No live host calls or IDB changes. Existing bounded
capture_functions owns byte/image checks and complete function evidence.
"""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions

METHODS = {
    'gain': 'TrackMixer.setGainDecibel', 'pan': 'TrackMixer.setPan',
    'mute': 'TrackMixer.setMuted', 'solo': 'TrackMixer.setSolo',
    'bounced': 'Track.setBounced',
}


def capture(db, output):
    import ida_bytes
    import idautils
    import idc
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root/'captures/thunk-tables.json').read_bytes())
    targets, tables, methods = {}, {}, {}
    for label, name in METHODS.items():
        table = int(catalog[name], 16)
        closure = ida_bytes.get_qword(table+16)
        items = list(idautils.FuncItems(closure))
        calls = [ea for ea in items if idc.print_insn_mnem(ea) == 'call' and idc.get_operand_type(ea, 0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == 'add' and
                  idc.print_operand(ea, 0) == 'rcx' and idc.get_operand_value(ea, 1) == 8]
        if len(calls) != 1 or len(adjust) != 1 or adjust[0] >= calls[0]:
            raise ValueError('Unreviewed closure shape '+name)
        body = idc.get_operand_value(calls[0], 0)
        targets[label+'Closure'], targets[label+'Body'] = closure, body
        tables[table] = 3
        methods[name] = {'table': hex(table), 'closure': hex(closure), 'body': hex(body)}
    result = capture_functions(db, output, targets, tables)
    (Path(output)/'methods.json').write_text(json.dumps(methods, indent=2)+'\n', encoding='utf-8')
    (Path(output)/'tool.py').write_bytes(Path(__file__).read_bytes())
    return result
