"""Capture official clone mutation closures and detached dispatch in IDA MCP."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
from extract_structured_bindings_ida import capture as bindings
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-clone-crud-v1'
PRIOR=ROOT/'captures/revalidation-20261018/automation-clone-v1'

def capture(db,output):
    import ida_bytes,idautils,idc
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    bindings(db,out/'registrations',{'Automation':0x140BB9B90})
    tables=json.loads((ROOT/'captures/thunk-tables.json').read_bytes());targets={};vtables={};methods={}
    for method in ('add','remove','removeAll'):
        table=int(tables['Automation.'+method],16);entry=ida_bytes.get_qword(table+16)
        calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(entry) if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near];assert len(calls)==1
        methods[method]={'table':hex(table),'closure':hex(entry),'body':hex(calls[0])};targets[method+'Body']=calls[0];targets[method+'Closure']=entry;vtables[table]=3
    targets.update(addOne=0x140BE40C0,removeOne=0x140BE2F30,addPoints=0x140BE1900,removeKeys=0x140BE1540,removeRange=0x140BE3D80,clear=0x140BE3B60,performForward=0x140D9B2B0,notifyForward=0x140D9B120,firstPerform=0x140D9A530,nestedPath=0x140D9A550)
    vtables[0x14159DEE8]=7
    vtables[0x14159CA50]=9
    capture_functions(db,out/'functions',targets,vtables)
    r={'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'methods':methods}
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'methods':methods,'out':str(out)}
