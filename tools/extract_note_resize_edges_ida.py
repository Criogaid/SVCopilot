"""Capture the snapshot-aware end interface used for adjacent resize bounds."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
from extract_note_resize_ida import BATCH

def capture(db,output):
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    capture_functions(db,out/'functions',{'noteEnd':0x140766650},{0x14159CCA8:4})
    (out/'report.json').write_text(json.dumps({'image_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8');return {'out':str(out)}
