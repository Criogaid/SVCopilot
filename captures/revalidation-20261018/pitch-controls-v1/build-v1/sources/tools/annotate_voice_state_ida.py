"""Append byte-checked canonical voice facts and preserve existing IDA notes."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-reads-v1'
FACTS={
 'static-v1/referenceCtor.json':'STATIC: constructs acoustic block at Ref+C0 via C18EE0. This owner establishes conversion from acoustic-local offsets to Ref offsets; no new direct constructor call made.',
 'static-v2/acousticCtor.json':'STATIC: effective acoustic*(this), RCX/RAX. Six official getter float fields +30/34/38/3C/40/4C initialize to7FC00000 (unset). inherited byte+60=1, preset owned String+68=empty, singers int+B0=1, spacing float+CC=3F333333. Local stored defaults, not effective audible values or a zero-default contract.',
 'static-v1/acousticFileReader.json':'STATIC: acoustic JSON reader stores vocalModeInherited byte+60, vocalModePreset String+68, mode params tree+78. choirNumStems integer clamps to1..16 during FILE LOAD, choirSeatingSeparation converts to float+CC. This file-loader clamp is not permission to silently clamp SDK setter inputs.',
 'static-v1/acousticFileWriter.json':'STATIC: file schema emits preset/inherited while official getVoice omits them. Preset is a stored label and can be Customized; it is not the complete per-mode parameter dictionary or effective inherited preset.',
 'static-v2/referenceFileReader.json':'STATIC: Reference deserialization passes Ref+C0 to C41CD0 acoustic reader. Same stored representation as official BADC30 getVoice, independent from seven-String database descriptor inheritance at Ref+80.',
 'static-v2/referenceFileWriter.json':'STATIC: Reference serialization passes Ref+C0 to C55350 acoustic schema builder. Source fixture inspection must map voice JSON to this block; not C1F240/C29670 other attributes layout.',
 'static-v1/voiceBody.json':'STATIC: zero args, typed Ref, BCBF20(Ref+C0) creates owned OBJECT. No preset/inherited projection and no inherited scalar resolution here. Legacy public scalar C getter remains caller-thread, NaN->0 and hardcoded Default; not executed by this batch.',
 'static-v1/voiceBuilder.json':'STATIC: six scalar keys only when not NaN, complete mode params dictionary, singers+B0 and spacing+CC. Returns local snapshot; inherited flag and preset label excluded. Canonical raw NaNs must not be called effective zero values.',
}


def annotate(db,output,live=None):
    import ida_bytes
    out=Path(output).resolve();image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
    assert not out.exists() and out.is_relative_to(BATCH) and Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256
    addition=''
    if live:
        proof=json.loads((BATCH/live/'report.json').read_text(encoding='utf-8'))
        assert proof['status']=='passed' and all(row['passed'] for row in proof['checks'])
        addition=(' Subsequent batch evidence '+live+': '+proof['conclusion']+' Limits: canonical local sample values only; '
                  'no effective audible inheritance, C voice getter correction or installed inventory proof.')
    rows=[]
    for relative,fact in FACTS.items():
        path=BATCH/relative;e=json.loads(path.read_text(encoding='utf-8'));start,end=int(e['va'],16),int(e['end_va'],16)
        assert ida_bytes.get_bytes(start,end-start)==bytes.fromhex(e['bytes_hex'])==raw[start-0x140000000:end-0x140000000]
        f=db.functions.get_at(start);before=db.functions.get_comment(f,repeatable=True) or ''
        note='RV20261018 build131585 voice-reads-v1: '+fact+addition+' Evidence '+relative+'.'
        after=before if note in before else (before+'\n'+note).strip()
        rows.append({'va':hex(start),'before':before,'after':after,'evidence':str(path),'evidence_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    (out/'annotations.json').write_text(json.dumps({'rows':rows,'input_sha256':db.sha256,'saved':False},indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True)
        assert db.functions.get_comment(f,repeatable=True)==row['after']
    return {'count':len(rows),'saved':False}


def checkpoint(db,notes,output):
    import ida_loader
    notes,output=Path(notes).resolve(),Path(output).resolve()
    assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
    rows=json.loads(notes.read_text(encoding='utf-8'))['rows']
    for row in rows:assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve();assert idb==ROOT/'captures/synthv-unpacked-fixed.exe.i64'
    result={'status':'saved_and_readback_passed','readback_count':len(rows),'input_sha256':db.sha256,'idb_path':str(idb),
            'idb_sha256':hashlib.sha256(idb.read_bytes()).hexdigest(),'notes_path':str(notes),'notes_sha256':hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
