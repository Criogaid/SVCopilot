"""Capture the actual Ref offset getter closure/body/table for resize admission."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-resize-reference-v1';PRIOR=ROOT/'captures/revalidation-20261018/note-selection-resize-v1'

def capture(db,output):
    import ida_bytes,idautils,idc
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);catalogue=ROOT/'captures/thunk-tables.json';table=int(json.loads(catalogue.read_bytes())['NoteGroupReference.getTimeOffset'],16);entry=ida_bytes.get_qword(table+16);calls=[idc.get_operand_value(at,0) for at in idautils.FuncItems(entry) if idc.print_insn_mnem(at)=='call' and idc.get_operand_type(at,0)==idc.o_near];assert len(calls)==1
    capture_functions(db,out/'functions',{'offsetBody':calls[0],'offsetClosure':entry},{table:3});r={'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),'catalogue':str(catalogue),'catalogue_sha256':sha(catalogue),'table':hex(table),'closure':hex(entry),'body':hex(calls[0])};(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
