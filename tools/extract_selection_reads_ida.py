"""Capture selection getter/edit closures from the maintained catalogue."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/selection-reads-v1'

def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    import idautils,idc
    catalogue=ROOT/'captures/thunk-tables.json';tables=json.loads(catalogue.read_bytes());targets={};vtables={};methods={}
    names=('MainEditorView.getSelection',)+tuple('TrackInnerSelectionState.'+n for n in ('getSelectedNotes','getSelectedPoints','hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits','selectNote','unselectNote','clearNotes','selectPoints','unselectPoints','clearAll'))
    for name in names:
        va=int(tables[name],16);entry=ida_bytes.get_qword(va+16);calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(entry) if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near];assert len(calls)==1,(name,calls)
        label=name.replace('.','_');targets[label+'_closure']=entry;targets[label]=calls[0];vtables[va]=3;methods[name]={'table':hex(va),'entry':hex(entry),'body':hex(calls[0])}
    targets.update(selectionCtor=0x140C04600,unfinishedCore=0x140BF9410,selectPointsCore=0x140BFE400,
                   unfinishedCurves=0x140BF9310,hasContentCore=0x140BF93A0,clearAllCore=0x140BF5460,
                   pointLookup=0x140763550,noteInsert=0x140C010E0,noteRemove=0x140BFE820,
                   notesClear=0x140BFE710,unselectPointsCore=0x140BFE120)
    vtables[0x14159D2A8]=12
    capture_functions(db,out/'functions',targets,vtables)
    (out/'methods.json').write_text(json.dumps({'catalogue':str(catalogue),'sha256':sha(catalogue),'methods':methods},indent=2)+'\n',encoding='utf-8')
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Static selection BODY/closure and vtable only. No call or ownership admitted merely by catalogue existence.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
