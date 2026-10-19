"""Capture Automation.clone registration, copy and owning-wrapper path in IDA."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
from extract_structured_bindings_ida import capture as bindings
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-clone-v1';PRIOR=ROOT/'captures/revalidation-20261018/automation-transient-v1'

def capture(db,output):
    import ida_bytes,idautils,idc
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    bindings(db,out/'registrations',{'Automation':0x140BB9B90})
    targets={'clone':0x140BB9940,'copyCtor':0x140BE39D0,'assign':0x140BE2EA0,'treeAssign':0x14076A290,'treeCopy':0x140769070,'treeNodeCopy':0x1407698B0,'metadataAssign':0x1407A48F0,'wrap':0x140BCE860,'handleCtor':0x14075F380,'handleDtor':0x14075F4D0}
    catalogue=ROOT/'captures/thunk-tables.json';tables=json.loads(catalogue.read_bytes());vtables={0x1415974A0:2};methods={}
    for name in ('clone','getType','getAllPoints','getInterpolationMethod'):
        full='Automation.'+name;table=int(tables[full],16);closure=ida_bytes.get_qword(table+16);calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(closure) if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near];assert len(calls)==1
        targets[name]=calls[0];targets[name+'Closure']=closure;vtables[table]=3;methods[full]={'table':hex(table),'closure':hex(closure),'body':hex(calls[0])}
    cleanup=ida_bytes.get_qword(0x1415C38B0+0x58);targets['objectCleanup']=cleanup;vtables[0x1415C38B0]=13
    for name,table in [('wrapperDelete',0x1415C55F0),('handleDelete',0x141597128)]:targets[name]=ida_bytes.get_qword(table);vtables[table]=1
    calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(cleanup) if idc.print_insn_mnem(ea) in ('call','jmp') and idc.get_operand_type(ea,0)==idc.o_near]
    for i,va in enumerate(calls):targets['objectCleanupTarget'+str(i)]=va
    capture_functions(db,out/'functions',targets,vtables)
    r={'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'catalogue':str(catalogue),'catalogue_sha256':sha(catalogue),'methods':methods};(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'out':str(out),'functions':len(targets)}
