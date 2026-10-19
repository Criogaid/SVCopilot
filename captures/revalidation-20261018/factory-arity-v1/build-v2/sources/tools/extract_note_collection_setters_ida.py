"""Capture NoteGroup add/remove admission evidence through IDA MCP only.

No live calls, patches or IDB annotations. Catalogue entries are discovery
leads; complete instruction ranges and bytes are retained for review.
"""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions


def capture(db, output):
    import ida_bytes
    import idautils
    import idc
    root = Path(__file__).resolve().parents[1]
    catalogue = json.loads((root / 'captures/thunk-tables.json').read_text(encoding='utf-8'))
    targets, tables, methods = {}, {}, {}
    for name in ('NoteGroup.addNote', 'NoteGroup.removeNote'):
        table = int(catalogue[name], 16)
        closure = ida_bytes.get_qword(table + 16)
        calls = [idc.get_operand_value(ea, 0) for ea in idautils.FuncItems(closure)
                 if idc.print_insn_mnem(ea) == 'call' and idc.get_operand_type(ea, 0) == idc.o_near]
        if len(calls) != 1:
            raise ValueError((name, calls))
        label = name.split('.')[1]
        targets[label + 'Closure'], targets[label + 'Body'] = closure, calls[0]
        tables[table] = 3
        methods[name] = {'table': hex(table), 'closure': hex(closure), 'body': hex(calls[0])}
    targets.update(addCore=0x140C12840, removeCore=0x140C12660)
    result = capture_functions(db, output, targets, tables)
    (Path(output) / 'methods.json').write_text(json.dumps(methods, indent=2) + '\n', encoding='utf-8')
    return result


def capture_followup(db, output, phase):
    import ida_bytes
    if phase == 2:
        targets = {'pointCollectionActionCtor': 0x140773750,
                   'sortedInsert': 0x140774E40, 'indexedInsert': 0x140774CD0,
                   'removeAt': 0x1407757D0}
        tables = {}
    elif phase == 3:
        action, note = 0x14159DAF0, 0x14159CCD0
        targets = {'actionFirstPerform': ida_bytes.get_qword(action + 8),
                   'actionUndo': ida_bytes.get_qword(action + 16),
                   'actionRedo': ida_bytes.get_qword(action + 48),
                   'noteDetached': ida_bytes.get_qword(note + 8),
                   'noteSetParent': ida_bytes.get_qword(note + 16),
                   'noteDtor': ida_bytes.get_qword(note), 'sortedInsertInner': 0x1407758B0}
        tables = {action: 7, note: 9}
    elif phase == 4:
        action = 0x14159DAF0
        targets = {'actionInsert': ida_bytes.get_qword(action + 56),
                   'actionRemove': ida_bytes.get_qword(action + 64),
                   'noteCtor': 0x140BEACD0, 'noteAssign': 0x140BE9440,
                   'sortedIndex': 0x140C07F60, 'noteActualDtor': 0x140BE99A0}
        tables = {action: 9}
    elif phase == 5:
        # Known ownership-chain entries from the independently reviewed
        # object-creation batch. Re-capture for the Note-specific branch.
        targets = {'factoryBody': 0x140BCA680, 'factoryDispatch': 0x140BCA890,
                   'handleBaseDtor': 0x14075F4D0, 'handleDeletingDtor': 0x14075F5A0,
                   'noteParent': 0x140709A80, 'groupForwardAction': 0x140D9B2B0}
        tables = {0x141597128: 1, 0x14159DCC0: 9}
    elif phase == 6:
        # Historical extraction filename noteGetIndex is retained, but this
        # entry indexes a Note's nested child, not the Note in its group.
        targets = {'nestedDtor': 0x140709990, 'noteGetIndex': 0x140BE93F0,
                   'rangeCompare': 0x140767770}
        tables = {}
    elif phase == 7:
        targets = {'noteGroupRegistration': 0x140BB2B40}
        tables = {}
    else:
        raise ValueError('Expected phase2..7')
    return capture_functions(db, output, targets, tables)
