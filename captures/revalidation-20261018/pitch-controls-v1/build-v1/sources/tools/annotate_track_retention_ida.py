"""Append byte-checked retention/dirty facts, preserving prior IDA comments."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/track-retention-v1'
FACTS={
 'copy-static-v1/copyTrack.json': 'STATIC: C08820 copies Track name/flags/IDs, Mixer viaC0BE50, embedded Group viaC09E90, main Ref viaC092B0; extra Refs clone viaC0D4B0. Action76DF60 snapshots into action+50h; C175D0 constructs1568B Track then copies before reinsert. No standalone SDK copy call or general clone/lifetime proof. Main UUID regeneration remains deliberate.',
 'copy-static-v2/copyMixer.json': 'STATIC: C0BE50 copies gain/pan flags, preset String with retain/swap/release and full FX payload through+C0h. This is a copy operation, not FX setter validation or general effect-render equivalence.',
 'copy-static-v2/copyReference.json': 'STATIC: C092B0 copies instrumental flag, local seven-String database descriptor through767DB0, offsets/range fields, acoustic block throughC18D60, pitch-control properties and optional attached curve. Effective descriptor getter inheritance is separate from the stored descriptor.',
 'dirty-static-v1/needsSaveConfirm.json': 'CORRECTION of older comment: document+A8/B4/DC are UndoManager transaction array/count/cursor at document+58, NOT Track array/count/current. Select transaction[cursor-1], read64-bit timestamp token+18; compare document+2770 saved token. Only evaluates this mismatch when A8B9B0 permits the check. Effective bool(document,context) in AL; no call made by the new diagnostic probe.',
 'dirty-static-v1/viewsReadyForSaveCheck.json': 'CORRECTION: predicate validates current undo transaction slot, not current Track. Also requires both context view pointers and both secondary pending predicates vt[10]==false. The old descriptive host_views_clean name alone is not a pending/dirty contract. No new direct probe call; pending/multiwindow branches unproved.',
 'dirty-static-v1/windowTitle.json': 'CORRECTION of older comment: title star uses undo transaction timestamp+18 vs document+2770, NOT current Track+24. document=window+FE0; context=*(window+FE8)+50h. Same predicate as A865D0. Native probe reads window title via WinAPI without input/focus/UI control; does not invoke this title-updater ABI.',
 'dirty-static-v2/undoPerform.json': 'STATIC: allocates32B transaction record, +18h stamp is1000*seconds+fraction fromA28A28/A28880. A28880 converts FILETIME to Unix seconds plus millisecond remainder. Token is not an object pointer or unique serial; same-millisecond uniqueness unproved. Manager+50 array,+5C count,+84 cursor. Diagnostic GUI observations do not mutate these fields.',
 'database-static-v1/resolvedDatabase.json': 'STATIC strengthened: inputs(Ref*,out7 owned Strings), RAX=out. Empty local name AND non-main flag+50==0 AND typed Track parent => recurse on parent+3F0 and inherit whole descriptor. Nonempty local languageOverride replaces BOTH override strings; local version other than -2 replaces inherited; final -2 becomes-1. Native live-v1 read-only mismatch Natalie2/Hayden2 was a raw-file oracle defect, not evidence of lost identity. No installed/activation inventory proof.',
 'voice-static-v1/voiceInvoker.json': 'STATIC: Ref.getVoice closure141599938 slot2 B8D7D0 adjusts closure+8 and calls BADC30; not a raw Ref getter entry.',
 'voice-static-v2/voiceBody.json': 'STATIC: argc0, official Ref RTTI and unwrap, BCBF20(Ref+C0) returns dictionary retained into owned OBJECT result. New retention batch uses official bridge getter, not unresolved scalar C getter.',
 'voice-static-v3/voiceDictionaryBuilder.json': 'STATIC: effective dictionary*(acoustic block*), RCX/RAX. Six float keys emitted iff not NaN at +30/34/38/3C/40/4C. vocalModeParams tree+78 emits per-mode pitch/timbre/pronunciation; singers int+B0 and spacing float+CC always emitted. No preset or inherited keys. Sample has two nonempty Customized presets; do not assume empty or claim hidden metadata live retention.',
 'voice-static-v4/presetRef3.json': 'STATIC: acoustic JSON reader recognizes vocalModeInherited into byte+60 and vocalModePreset into owned String+68, separately from vocalModeParams tree+78. Do not substitute C1F240/C29670 other attribute layout (+84/+88). This is stored metadata not exposed by BCBF20 getVoice.',
 'voice-static-v4/presetRef4.json': 'STATIC: acoustic JSON writer emits stored vocalModeInherited byte+60 and vocalModePreset String+68 as well as mode params. Official getVoice projection excludes these two keys; serialization path presence is not a live save or undo-retention proof.',
 'voice-static-v5/copyAcoustic.json': 'STATIC: effective out acoustic*(dest*,source*), returns dest. Copies byte+60, retains/swaps/releases String+68, copies mode tree via76FED0 and other scalar/choir fields. C092B0 passes Ref+C0. Hidden preset/inherited metadata copy is statically confirmed only; no corresponding live values recorded in live-v3.',
}

LIVE_FACTS=('Batch live-v3 and independent replay-v3 (979591 checks) cover22 native steps on exact owned PID72464/GUI75516: '
            'sample and FX-only derivative each C delete index6/undo/redo/final undo and index=count rejection. '
            'Ten full official snapshots retain file-projected attributes, complete curve points/types/modes, FX and visible voice; '
            'C snapshots retain mixer/26 FX values/effective database/Ref/7 Note fields. '
            'Read-only history token mismatch and WinAPI title star follow delete/redo, undo returns saved token/no star. '
            'No direct new dirty predicate/updater call, hook, Frida, input simulation or product modification. '
            'Hidden preset/inherited metadata not live-read; arbitrary pending/multiwindow/clone topology and installed inventory unproved.')


def annotate(db,output,live=None):
    import ida_bytes
    image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();out=Path(output).resolve()
    assert Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256
    assert out.is_relative_to(BATCH) and not out.exists()
    if live:
        proof=json.loads((BATCH/live/'report.json').read_text(encoding='utf-8'))
        assert proof['status']=='passed' and all(row['passed'] for row in proof['checks'])
    rows=[]
    for relative,fact in FACTS.items():
        path=BATCH/relative;e=json.loads(path.read_text(encoding='utf-8'));start,end=int(e['va'],16),int(e['end_va'],16)
        assert ida_bytes.get_bytes(start,end-start)==bytes.fromhex(e['bytes_hex'])==raw[start-0x140000000:end-0x140000000]
        f=db.functions.get_at(start);before=db.functions.get_comment(f,repeatable=True) or ''
        addition='RV20261018 build131585 track-retention-v1: '+fact+' Evidence '+relative+'.'
        after=before if addition in before else (before+'\n'+addition).strip()
        if live:
            addition='RV20261018 subsequent LIVE '+live+': '+LIVE_FACTS+' Evidence native/raw RPC and independent verification under track-retention-v1.'
            if addition not in after:after+='\n'+addition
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
    result={'status':'saved_and_readback_passed','readback_count':len(rows),'input_sha256':db.sha256,
            'idb_path':str(idb),'idb_sha256':hashlib.sha256(idb.read_bytes()).hexdigest(),
            'notes_path':str(notes),'notes_sha256':hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
