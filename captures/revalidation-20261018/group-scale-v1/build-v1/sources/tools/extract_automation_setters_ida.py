"""Capture Automation closure identity, numeric conversion and mutation owners."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions


def capture(db,output):
    import ida_bytes
    import idautils
    import idc
    root=Path(__file__).resolve().parents[1]
    tables=json.loads((root/'captures/thunk-tables.json').read_text(encoding='utf-8'))
    targets={};vtables={};methods={}
    for name in ('Automation.add','Automation.remove','Automation.removeAll','Automation.getDefinition'):
        table=int(tables[name],16);invoker=ida_bytes.get_qword(table+16)
        calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(invoker)
               if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near]
        assert len(calls)==1,name
        label=name.split('.')[1];targets[label+'Closure']=invoker;targets[label+'Body']=calls[0]
        vtables[table]=3;methods[name]={'table':hex(table),'closure':hex(invoker),'body':hex(calls[0])}
    targets.update(addOneCore=0x140BE40C0,removeOneCore=0x140BE2F30,
                   addPointsCore=0x140BE1900,removeKeysCore=0x140BE1540)
    result=capture_functions(db,output,targets,vtables)
    (Path(output)/'methods.json').write_text(json.dumps(methods,indent=2)+'\n',encoding='utf-8')
    return {'out':result['output'],'functions':len(result['functions']),'methods':methods}


def capture_followup(db, output, phase):
    """Follow calls/table read from the first extraction, never host names/types."""
    if phase == 2:
        targets = {'definitionCtor': 0x140706CD0, 'definitionDtor': 0x1407070E0,
                   'pointsActionCtor': 0x140C17830, 'removeRangeCore': 0x140BE3D80,
                   'clearCore': 0x140BE3B60}
        tables = {}
    elif phase == 3:
        targets = {'pointsActionRedo': 0x140C13750, 'pointsActionUndo': 0x140C139D0,
                   'pointsActionFirstPerform': 0x140D9A530}
        tables = {0x14159DEE8: 7}
    elif phase == 4:
        targets = {'automationCtor': 0x140BE39D0}
        tables = {}
    elif phase == 5:
        targets = {'automationParent': 0x140709A80, 'automationInit': 0x140BE2EA0,
                   'automationPerformForward': 0x140D9B2B0}
        tables = {0x14159CA50: 9}
    else:
        raise ValueError('Expected followup phase2..5')
    return capture_functions(db, output, targets, tables)
