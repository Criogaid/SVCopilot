"""Read-only bounded extraction of root/editor/project-read ABI through IDA MCP."""
from pathlib import Path
import json
from audit_c_abi_ida import capture_functions

METHODS={
    'projectRoot':'SV.getProject','editorRoot':'SV.getMainEditor','playbackRoot':'SV.getPlayback',
    'currentTrack':'MainEditorView.getCurrentTrack','currentGroup':'MainEditorView.getCurrentGroup',
    'fileName':'Project.getFileName','duration':'Project.getDuration',
}


def capture(db,output):
    import ida_bytes
    import idautils
    import idc
    root=Path(__file__).resolve().parents[1]
    entries=json.loads((root/'captures/thunk-tables.json').read_text(encoding='utf-8'))
    targets,tables,methods={},{},{}
    for label,name in METHODS.items():
        table=int(entries[name],16);invoker=ida_bytes.get_qword(table+16)
        items=list(idautils.FuncItems(invoker))
        calls=[ea for ea in items if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near]
        adjust=[ea for ea in items if idc.print_insn_mnem(ea)=='add' and idc.print_operand(ea,0)=='rcx' and idc.get_operand_value(ea,1)==8]
        if label in ('projectRoot','editorRoot','playbackRoot'):
            # Reviewed slot2 instructions contain the entire implementation,
            # including nargs, closure+8 environment and wrapper result logic.
            expected={'projectRoot':0x140B867E0,'editorRoot':0x140B86970,'playbackRoot':0x140B86CB0}[label]
            if invoker!=expected or adjust:raise RuntimeError('Unreviewed inline root: '+name)
            body=invoker;kind='inline_slot2'
        else:
            if len(calls)!=1 or len(adjust)!=1 or adjust[0]>=calls[0]:raise RuntimeError('Unreviewed closure trampoline: '+name)
            body=idc.get_operand_value(calls[0],0);kind='closure_plus8_trampoline'
            targets[label+'Invoker']=invoker
        targets[label]=body;tables[table]=3
        methods[label]=dict(name=name,table=hex(table),invoker=hex(invoker),body=hex(body),kind=kind)
    targets.update(activeWindow=0x140AC65C0,durationCore=0x140BF0690,dynamicCast=0x140A0B4F0)
    report=capture_functions(db,output,targets,tables)
    (Path(output)/'methods.json').write_text(json.dumps(methods,indent=2)+'\n',encoding='utf-8')
    (Path(output)/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return dict(output=report['output'],functions=len(report['functions']),methods=methods)
