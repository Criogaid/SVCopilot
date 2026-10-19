"""Capture Note-selection transient cores, callers and official reads in IDA."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-selection-transient-v1'

def capture(db,output):
    import ida_bytes,idautils,idc
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={'prepare':0x140BFAE90,'move':0x140BFA7F0,'commit':0x140BFAD20,
             'prepareCaller':0x140BF7110,'moveCaller':0x140BF71F0,'commitCaller':0x140BF6BF0,
             'notePrepare':0x140C109B0,'noteCommit':0x140C104F0,'notePitch':0x140BEA770,
             'noteOnset':0x140BE9350,'noteDuration':0x140BE9330,'unfinished':0x140BF9410,
             'noteNotify':0x140BEAB20,'noteCopy':0x140BE9440,
             'originalReserve':0x140770C60,'originalClear':0x14070FBE0,'originalAppend':0x14076B7D0}
    catalogue=ROOT/'captures/thunk-tables.json';tables=json.loads(catalogue.read_bytes());vtables={};methods={}
    names=('MainEditorView.getSelection',)+tuple('Note.'+x for x in ('getPitch','getOnset','getDuration'))+tuple('TrackInnerSelectionState.'+x for x in ('getSelectedNotes','getSelectedPoints','selectNote','hasSelectedNotes','hasSelectedContent','hasUnfinishedEdits','clearAll'))
    for name in names:
        table=int(tables[name],16);entry=ida_bytes.get_qword(table+16);calls=[idc.get_operand_value(ea,0) for ea in idautils.FuncItems(entry) if idc.print_insn_mnem(ea)=='call' and idc.get_operand_type(ea,0)==idc.o_near];assert len(calls)==1,(name,calls)
        label=name.replace('.','_');targets[label]=calls[0];targets[label+'_closure']=entry;vtables[table]=3;methods[name]={'table':hex(table),'entry':hex(entry),'body':hex(calls[0])}
    capture_functions(db,out/'functions',targets,vtables)
    (out/'methods.json').write_text(json.dumps({'catalogue':str(catalogue),'sha256':sha(catalogue),'methods':methods},indent=2)+'\n',encoding='utf-8')
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'limits':['Static only; inherited names/types are untrusted. No call admission or model writes in extraction.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'tables':len(vtables),'out':str(out)}
