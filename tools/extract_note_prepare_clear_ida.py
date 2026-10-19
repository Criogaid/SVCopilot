"""Capture clear-duration prepare and its real UI caller through IDA."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-prepare-clear-v1';ZERO=ROOT/'captures/revalidation-20261018/note-selection-resize-v1';REF=ROOT/'captures/revalidation-20261018/note-resize-reference-v1'

def capture(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);capture_functions(db,out/'functions',{'prepare':0x140BFAE90,'uiCaller':0x140D08860,'resizeController':0x140BF7150},{})
    r={'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__))};(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'out':str(out)}
