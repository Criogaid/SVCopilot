"""Append scoped setter/getter runtime evidence; save via MCP, then read back."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db,output):
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    gate_path=BATCH/'write-replay-v1/report.json';gate=json.loads(gate_path.read_bytes())
    assert gate['status']=='passed_raw_fixed_attribute_setter_matrix' and all(r['passed'] for r in gate['checks'])
    for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    notes={
        'setAttributes':'SCOPED LIVE official arity1/VOID closure on attached selected first Note:5 calls '
            '(sparse/full/empty object/already-empty array/explicit sparse). Raw8float overrides,2bools,2Strings '
            'and20B phoneme records match inputs; own tree/key/String refs released and borrowed input poisoned '
            'before readback.9 C undo/redo steps and15 official getter reads match restored/changed states. '
            'No-change empty inputs create NO undo action (initial tool expectation disproved). '
            'Implicit finish/explicit retention and dirty stamp verified; native sample reopen restores clean history. '
            'No per-callback/paint/audio, nonempty-array clear, invalid tag/NaN/bounds, detached/pending/OOM/temporary proof; no public C attrs writer.',
        'getAttributes':'SCOPED LIVE diagnostic selected72B block atNote+80 matches file/official baseline, '
            'and follows5 setter calls/9 C history steps. Getter explicitly emits both bool flags including false; '
            'numeric NaN overrides omitted, String fields and phoneme array returned. '
            '20B native phoneme fifth word0 remains unnamed; no arbitrary alt semantics inferred. '
            'Extends prior451/12 read evidence without rerunning legacy hook workflow.'}
    rows=[]
    for label,note in notes.items():
        path=BATCH/'static-v2'/(label+'.json');body=json.loads(path.read_bytes());va,end=int(body['va'],16),int(body['end_va'],16)
        assert db.bytes.get_bytes_at(va,end-va)==bytes.fromhex(body['bytes_hex'])==raw[va-0x140000000:end-0x140000000]
        f=db.functions.get_at(va);before=db.functions.get_comment(f,True) or ''
        addition='RV20261019 build131585 note-attributes-v1: '+note+' Evidence write-reads-live-v2/replay-v1,write-live-v2/write-replay-v1 (866 checks); PID66412/FILETIME134368673029754368.'
        after=before if addition in before else (before+'\n'+addition).strip();rows.append({'va':hex(va),'before':before,'after':after})
    out.mkdir(parents=True)
    (out/'annotations.json').write_text(json.dumps({'rows':rows,'gate':str(gate_path),'gate_sha256':sha(gate_path),'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],True);assert db.functions.get_comment(f,True)==row['after']
    return {'appended':len(rows),'save_required':True}


def checkpoint(db,output):
    image,idb=identity(db);out=Path(output).resolve();path=out/'annotations.json';assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    rows=json.loads(path.read_bytes())['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),True)==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(path),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
