"""Append public C live matrix evidence after independent raw replay."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-setters-v1'
FACTS={
 'static-v1/addBody.json':
 'LIVE corrected public C setter in live-v1/sdk-replay-v1:10 changes total '
 'incl negative/new/existing-update,main/library,>2^53 signed blick and '
 'loudness/mouth range endpoints;14 add no-ops,30 undo/redo/undo and9 '
 'NULL/type/NaN/Inf/double-just-outside/index refusals. SDK target points '
 'and40 official lists match independent file/float state;other captured '
 'Track/Ref/Note/voice/Mixer-FX preserved. 29 whole loaded contracts match. '
 'No hooks or instruction trace;real pending/overlay/detached/lifetime, '
 'all types/domains and audible synthesis not proved by this matrix.',
 'static-v1/removeBody.json':
 'LIVE corrected public C remove(index):3 existing-point cases first/middle/last '
 'on4-point library curve,all with undo/redo/undo;negative/at-count/INT_MAX '
 'rejected without native history change. Index resolved via public point '
 'getter in same GUI callback,official single-INT64 blick path only. '
 'live-v1/sdk-replay-v1 includes actual DLL C calls from worker,GUI snapshots '
 'and independent file/RPC/history replay. Two-bound native range/removeAll '
 'and real overlay/pending/deletion lifetime remain untested here.',
 'static-v1/getDefinitionBody.json':
 'LIVE public C add preflight rejects NaN/Inf before model entry and original '
 'double1+ULP/-1-ULP outside mouthOpening range,without native clamp/history '
 'change. Accepts tested mouth/loudness endpoints and pitchDelta upper. '
 'Actual C/official/file comparisons and first-error/ownership production '
 'tests in live-v1/sdk-replay-v1 and regressions-v2. No atomic owner trace '
 'or universal curve-type/domain/pending proof. Existing351 definition '
 'reads are9 saved types,not all11 definitions or every SDK C curve getter.'
}


def annotate(db,output):
    replay=json.loads((BATCH/'sdk-replay-v1/report.json').read_bytes())
    assert replay['status']=='passed_sample_automation_setters'
    assert replay['counts']=={'changed':10,'noops':14,'history':30,'rejected':9}
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.')<1000
               for path,fact in FACTS.items())
    return append_notes(db,output,batch=BATCH,facts=FACTS)
