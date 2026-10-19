"""Capture original-relative move, origin bound and placement trim in IDA."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-move-boundaries-v1';PRIOR=ROOT/'captures/revalidation-20261018/note-selection-resize-v1';CLEAR=ROOT/'captures/revalidation-20261018/note-prepare-clear-v1'

def capture(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    capture_functions(db,out/'functions',{'move':0x140BFA7F0,'moveCaller':0x140BF71F0,'pitch':0x140BEA770,'noteEnd':0x140766650,'collectionCheck':0x14070EA10},{0x14159CCA8:4})
    r={'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__))};(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'out':str(out)}
