"""Append bounded static/live Track removal evidence; no host calls."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/track-removal-v1'
FACTS = {
    'removeInvoker': 'STATIC: closure141599358 slot2 B8FE50 passes closure+8 to BODY B9F060; one index parameter. Not a direct raw Project ABI.',
    'removeBody': 'STATIC: BODY(env-cell,Var*out,ctx), argc1, Project RTTI, integer conversion minus env indexBase, require0<=index<Project+CC count, then BEF3E0(project,index,history1), returns VOID1415C0CC0. Error path reports through env and must not be entered from unchecked C calls.',
    'removeCore': 'STATIC: effective inputs(Project*,int32 index,u8 history), return ignored by official BODY. history1 constructs1648B76DF60 action and calls Project.perform. Removes owning array slot, posts14159D010(index,trackId,present,oldTrack) throughD9B120, BECBB0 update, deletes removed Track flags1. Out-of-bounds path uses NULL Track then reads+44h; prevalidate index. Existing C consumer lacks GUI/RTTI/upper bounds/session and is FAILED/PENDING; not invoked live in this batch.',
    'actionRemove': 'STATIC: Track action removal resolves stored Project handle/cast then BEF3E0(project,savedIndex,history0); returns bool if Project resolves. C175D0 is complementary reinsert and reconstructs Track/main UUID; naming this C17520 entry insertion was an old filename mistake. No independent populated-track C removal live proof yet.',
}
LIVE_FACTS = {
    'removeInvoker': 'Subsequent LIVE live-v1/verification-live-v1: SDK now uses generated Project.removeTrack closure via GUI-checked Track module. Loaded full invoker/BODY/core bytes match input; observed BODY returns VOID. No raw core call remains in SDK.',
    'removeBody': 'Subsequent LIVE:3 actual C removals at0/6/10,5 NULL/negative/count/INT_MAX/wrong-type rejections before BODY/core, official first-track reference. C index widened+1, native index0/6/10 correct, implicit sessions finish and explicit remains active.29 steps/8624 checks; independent42564 checks,612 Track/28368 Note snapshots. Last remaining Track, pending/foreign/stale, dirty indicator and FX/database/audio/render preservation are not proved.',
    'removeCore': 'Subsequent LIVE:8 native removals (4 initial incl official,4 redo),history1 then0, synchronous D9B120 notification with exact index/oldTrack before Track flags1 dtor. Descriptor14159D010 is SHARED with insertion: undo reinsert also posts it but oldTrack=NULL; tag alone cannot classify direction. All native observations GUI24564, C API entry worker. Full pre-reload library content and post-reload source/copy restoration passed; new C consumer fixes earlier FAILED path.',
    'actionRemove': 'Subsequent LIVE:12 actual C history steps across official and3 C removal cases; redo reaches BEF3E0 with history0, undo reaches reinsert core with exact slot and consumed holderNULL and fresh main UUID. This actionRemove entry itself was byte-checked/static, not separately hooked. No arbitrary populated clone/last-track/pending edit proof.',
}


def annotate(db, output, live=False):
    import ida_bytes
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert Path(db.path).resolve() == image and db.base_address == 0x140000000
    assert hashlib.sha256(raw).hexdigest() == db.sha256
    assert out.is_relative_to(BATCH) and not out.exists()
    if live:
        for rel in ('live-v1','verification-live-v1','verification-v1','content-v1'):
            proof=json.loads((BATCH/rel/'report.json').read_text(encoding='utf-8'))
            assert proof['status']=='passed' and all(c['passed'] for c in proof['checks'])
    rows = []
    for label, fact in FACTS.items():
        path = BATCH / 'static-v1' / (label + '.json')
        evidence = json.loads(path.read_text(encoding='utf-8'))
        start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        assert ida_bytes.get_bytes(start, end-start) == bytes.fromhex(evidence['bytes_hex']) == raw[start-0x140000000:end-0x140000000]
        function = db.functions.get_at(start)
        assert function and function.start_ea == start
        before = db.functions.get_comment(function, repeatable=True) or ''
        addition = ('RV 2026-10-18 build131585 track-removal-v1: ' + fact +
                    ' Evidence static-v1/' + label + '.json. STATIC ONLY, not C SDK live support.')
        after = before if addition in before else (before + '\n' + addition).strip()
        if live:
            addition='RV 2026-10-18 build131585 track-removal-v1: '+LIVE_FACTS[label]+' Evidence live-v1/verification-live-v1, static-v1/'+label+'.json.'
            if addition not in after: after+='\n'+addition
        rows.append({'va': hex(start), 'before': before, 'after': after,
                     'evidence': str(path), 'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'input_sha256': db.sha256, 'saved': False}, indent=2)+'\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(function, row['after'], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}


def checkpoint(db, notes, output):
    import ida_loader
    notes, output = Path(notes).resolve(), Path(output).resolve()
    assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
    rows = json.loads(notes.read_text(encoding='utf-8'))['rows']
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
    result = {'status': 'saved_and_readback_passed', 'readback_count': len(rows), 'input_sha256': db.sha256,
              'idb_path': str(idb), 'idb_sha256': hashlib.sha256(idb.read_bytes()).hexdigest(),
              'notes_path': str(notes), 'notes_sha256': hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    return result


def annotate_boundary(db, output, live=False):
    """Append the preserved failure and byte-checked fallback/getter facts."""
    import ida_bytes
    raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert Path(db.path).resolve() == ROOT / 'captures/synthv-unpacked-fixed.exe'
    assert hashlib.sha256(raw).hexdigest() == db.sha256
    failure = json.loads((BATCH / 'last-track-failure-v1/report.json').read_text(encoding='utf-8'))
    assert failure['pid'] == 52188 and failure['terminal']['winerror'] == 87
    facts = [
        ('last-track-fault-static-v1/documentTrackListener.json',
         'STATIC: A80CB6 compares notification oldTrack+28 with current Track slot. Equal branch A80CE7..D13 chooses remaining noninstrumental Track (+441h==0), candidate starts NULL; empty/all-instrumental survivors pass NULL to activateTrack(document,newTrack,1,0). Candidate preference compares Track+44 ID to removed notification+1C, not vector index alone. UI availability and original CONTEXT unwind unproved.'),
        ('last-track-fault-static-v1/activateTrack.json',
         'STATIC: effective args(document,Track*,u8,optionalRef). Existing current slot document+2720 nonNULL causes A853D4 cmp byte[newTrack+441h],0 without NULL guard. FAILED official single-track Lua remove/finish PID52188 GUI24564: VEH C0000005,RDX0,read441,RIP A853D4, handler return site A80D18 matches call A80D13. PID later absent error87; no final exit code/recovered CONTEXT unwind or successful restore.'),
        ('empty-static-v1/trackChangeUpdate.json',
         'STATIC: copies/sorts Tracks by signed Track+44 ID and renumbers. count0 skips both loops, frees NULL; this function does not explain the observed A853D4 NULL read inside the preceding notification. Ignore inherited return type; official removal caller ignores it.'),
        ('fallback-static-v1/instrumentalInvoker.json',
         'STATIC: generated Ref.isInstrumental table141599DE8 slot2 B8D300 adjusts closure+8 and calls BAEBC0. Not a raw Ref getter ABI. Table/function complete bytes match unpacked input.'),
        ('fallback-static-v2/instrumentalBody.json',
         'STATIC: argc0; official model unwrap/Ref RTTI; BAECC3 reads byte[Ref+51h], BAECC7 installs BOOL tag1415C3930 and result+8 byte. Main Ref is embedded Track+3F0 so same flag as listener Track+441. SDK new preflight uses official getter; not yet live proof of that preflight.'),
        ('static-v1/removeCore.json',
         'Subsequent FAILED boundary last-track-live-v1: official one-track removal reaches notification but not its return; VEH GUI A853D4/read441/RDX0 and PID later absent. STATIC current-Track removal needs a noninstrumental survivor to avoid listener NULL candidate. Valid index alone is insufficient. SDK adds explicit NOT_READY rejection before undo/mutation; this differs from fatal Lua boundary and is not yet live-verified. Original failure retained.'),
    ]
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    if live:
        for relative in ('boundary-native-live-v2', 'boundary-native-replay-v1', 'boundary-restored-content-v1'):
            proof=json.loads((BATCH/relative/'report.json').read_text(encoding='utf-8'))
            assert proof['status']=='passed' and all(c['passed'] for c in proof['checks'])
    rows = []
    for relative, fact in facts:
        path = BATCH / relative
        evidence = json.loads(path.read_text(encoding='utf-8'))
        start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        assert ida_bytes.get_bytes(start, end-start) == bytes.fromhex(evidence['bytes_hex']) == raw[start-0x140000000:end-0x140000000]
        function = db.functions.get_at(start)
        before = db.functions.get_comment(function, repeatable=True) or ''
        addition = 'RV20261018 build131585 track-removal-v1 boundary: ' + fact + ' Evidence ' + relative + ', last-track-failure-v1/report.json.'
        after = before if addition in before else (before + '\n' + addition).strip()
        if live:
            addition=('RV20261018 build131585 subsequent native LIVE boundary-native-live-v2/replay-v1: '
                      '34 steps,68 GUI snapshots,4 actual C removals,9 rejects,12 C undo/redo; '
                      '508 Track/23332 Note snapshots independently compared with source/derivative fixtures. '
                      'Current vocal removal with no vocal survivor rejects NOT_READY in single/mixed fixtures, '
                      'implicit and explicit, without Track/Ref/Note changes. Noncurrent instrumental removal/undo works. '
                      'Full loaded removal BODY/core/listener/activate/instrumental invoker/BODY bytes match. '
                      'No native hooks or original-CONTEXT unwind; does not prove dirty/FX/database/curves/audio. '
                      'Official fatal boundary was not replayed; prior failure remains. Restored exact sample copy '
                      'content passed. SDK new rejection is an explicit difference from fatal official Lua behavior.')
            if addition not in after:after+='\n'+addition
        rows.append({'va': hex(start), 'before': before, 'after': after, 'evidence': str(path),
                     'evidence_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    (out / 'annotations.json').write_text(json.dumps({'rows': rows, 'input_sha256': db.sha256, 'saved': False}, indent=2)+'\n', encoding='utf-8')
    for row in rows:
        function = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(function, row['after'], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row['after']
    return {'count': len(rows), 'saved': False}
