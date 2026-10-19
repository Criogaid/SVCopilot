"""Append scoped numeric/NaN and wire-limit evidence, then MCP save/readback."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def annotate(db,output):
    import ida_bytes
    image,_=identity(db);raw=image.read_bytes();out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists()
    gate_path=BATCH/'bounds-replay-v1/report.json';gate=json.loads(gate_path.read_bytes())
    assert gate['status']=='passed_raw_attribute_numeric_matrix' and all(row['passed'] for row in gate['checks'])
    for row in gate['inputs']:assert sha(Path(row['path']))==row['sha256']
    facts=[('function',0x140BBA3B0,'SCOPED LIVE2 official setters/4 C history/7 bridge reads +2 native getter bit records. '
            'Fixed finite top8 -2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5 unchanged; leftOffset+/-2.5 unchanged. '
            'position/activity inputs-2/+2 clamp0/1; strength clamp-1/1. '
            'Then canonical positive double qNaN resets8 overrides and4 floats per2 records to7fc00000. '
            'GUI MXCSR invalid exception mask observed; diagnostic does not change host FP state. '
            'Undo/redo restores finite/qNaN/file states; final native reopen clean. '
            'No sNaN/payload/live infinity/subnormal/rounding/type/pending/temporary or per-observer proof.'),
           ('function',0x140BBE350,'SCOPED LIVE native result decoded after caller input release/poison then owned result cleaned. '
            'NaN top8 and first3 phoneme fields omitted; strength ALWAYS emitted as DOUBLE, tested qNaN bits7ff8000000000000. '
            'Existing bridge JSON returns -32603/result encoding failed for2 NaN-strength getter calls; '
            'wire limitation distinguished from setter/ABI failure. Native result and raw model agree.'),
           ('address',0x140BBB44F,'COMISS xmm6(0),xmm1; JBE to MOVAPS upper1/MINSS second operand. '
            'Finite clamp0..1; unordered qNaN takes JBE and MINSS propagates second operand NaN. '
            'Own-process exact17B capsule (+test RET) exercises10 inputs incl masked qNaN,+/-inf,-0; '
            'live fixed-2/+2 and qNaN only, MXCSR mask observed.'),
           ('address',0x140BBB591,'Same ordered0..1 clamp and unordered-second-operand qNaN path as position. '
            'Captured17B arithmetic capsule tested in own process; live fixed-2/+2 and qNaN only.'),
           ('address',0x140BBB6D9,'COMISS xmm8(-1),xmm1; JBE/MINSS upper1; finite clamp-1..1. '
            'qNaN takes unordered JBE and MINSS propagates second operand. '
            'Captured19B capsule tested own-process; live fixed-2/+2 and qNaN only.')]
    rows=[]
    for kind,va,fact in facts:
        code=db.bytes.get_bytes_at(va,16);assert code==raw[va-0x140000000:va-0x140000000+16]
        before=(db.functions.get_comment(db.functions.get_at(va),True) if kind=='function' else ida_bytes.get_cmt(va,True)) or ''
        note='RV20261019 build131585 note-attributes-v1: '+fact+' Evidence bounds-static-v1/bounds-static-replay-v1 (50),bounds-admission-replay-v1 (248),bounds-live-v1/bounds-replay-v1 (507).'
        after=before if note in before else (before+'\n'+note).strip();rows.append({'kind':kind,'va':hex(va),'before':before,'after':after,'bytes_hex':code.hex()})
    out.mkdir(parents=True);(out/'annotations.json').write_text(json.dumps({'rows':rows,'gate':str(gate_path),'gate_sha256':sha(gate_path),'tool_sha256':sha(Path(__file__))},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        va=int(row['va'],16)
        if row['kind']=='function':assert db.functions.set_comment(db.functions.get_at(va),row['after'],True)
        else:assert ida_bytes.set_cmt(va,row['after'],True)
    return {'appended':len(rows),'save_required':True}


def checkpoint(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();path=out/'annotations.json';assert out.is_relative_to(BATCH) and not (out/'checkpoint.json').exists()
    rows=json.loads(path.read_bytes())['rows']
    for row in rows:
        va=int(row['va'],16);comment=db.functions.get_comment(db.functions.get_at(va),True) if row['kind']=='function' else ida_bytes.get_cmt(va,True)
        assert comment==row['after']
    r={'status':'saved_and_readback_passed','readback':len(rows),'idb_path':str(idb),'idb_sha256':sha(idb),'notes_sha256':sha(path),'input_sha256':sha(image)}
    (out/'checkpoint.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return r
