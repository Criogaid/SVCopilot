"""Append scoped actual-C observations only after terminal live + raw replay."""
from pathlib import Path
import json
import textwrap
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'


def annotate(db, output):
    live = json.loads((BATCH/'live-v1/report.json').read_bytes())
    replay = json.loads((BATCH/'live-replay-v1/report.json').read_bytes())
    assert live['status'] == 'passed' and not live['pending_remote_completion']
    assert replay['status'] == 'passed_independent_raw_mixer_replay'
    facts = {}
    for label, field in (('gain', 'gainDecibel+38h'), ('pan', 'pan+40h'), ('mute', 'mute+48h'), ('solo', 'solo+49h')):
        facts['static-v6/'+label+'Body.json'] = (
            'INDIRECT LIVE actual exported C setter called from native worker on exact owned sample/FX-only test host; '
            'SDK GUI owner validates adjusted Track->Mixer in one callback for mute/solo, '
            'Mixer fullD0 span and NULL edit snapshot+C8 before session/history/native invocation. '
            'Official arity1/VOID closure owns snapshot/history/notifications for '+field+'. '
            'Sample gain[-24,+24,-3.25],pan[-1,+1,.375],mute/solo changed and equal; '
            'FX-only derivative adds gain4.125/pan-.625 and booleans. Mixer equal-value calls '
            'advance history; C undo/redo/undo restores complete captured model and preserves all26FX scalars. '
            'File/official451 attrs/351 curves and42 visible voices retained in four complete passes. '
            'Gain/pan explicit/implicit and cold wiring observed; boolean changed explicit/false paths '
            'not all live-exercised. Pending/guard-page/adjusted/failure/first-error rejection is '
            'production isolated-test evidence, not a manufactured live pending edit or arbitrary lifetime proof. '
            'Evidence live-v1,live-replay-v1,sdk-build-v2,implementation-replay-v2; build131585 only.')
    facts['static-v6/bouncedBody.json'] = (
        'INDIRECT LIVE actual C Track.setBounced: changed/equal VOID calls leave history cursor/action identity '
        'unchanged; undo/redo/undo of a known prior Mixer gain action leaves flipped bounced value intact; '
        'C setter restores original bounced with cold env wiring/implicit finish. Explicit equal session '
        'is retained. Shared GUI owner validates adjusted Track full span and skips generic root/newUndoRecord. '
        'Static changed-byte24B notification path remains official; this live run does not hook/trace each '
        'observer/repaint callback or establish audible synthesis. NULL/wrong typed refusal/content '
        'preservation pass; arbitrary stale/foreign/pending/lifetime unproved. '
        'Evidence live-v1,live-replay-v1 and sdk-build-v2; build131585 only.')
    # IDA truncates a single comment line at 1024 characters. Keep the full
    # fact in bounded lines; preserving the old comment remains append_notes'
    # responsibility. The failed unwrapped readback is retained in v2.
    facts = {path: textwrap.fill(fact, width=160) for path, fact in facts.items()}
    return append_notes(db, output, batch=BATCH, facts=facts)


def annotate_booleans(db, output):
    live = json.loads((BATCH/'boolean-live-v1/report.json').read_bytes())
    replay = json.loads((BATCH/'boolean-replay-v1/report.json').read_bytes())
    assert live['status'] == 'passed' and not live['pending_remote_completion']
    assert live['mode'] == 'boolean_continuation' and replay['status'] == 'passed_independent_raw_mixer_replay'
    assert replay['counts'] == {'changes':4,'equal':0,'history':12,'refusals':0}
    facts = {}
    for label in ('mute','solo'):
        facts['static-v6/'+label+'Body.json'] = textwrap.fill(
            'INDIRECT LIVE continuation boolean-live-v1/boolean-replay-v1 closes the earlier explicit changed/false-direction gap. '
            'Actual exported Track C setter called from worker in explicit sessions in both directions, retained activeAfterCall; '
            'two actions remain separate despite value returning to baseline. Per field undo/undo/redo/redo/undo/undo restores each '
            'intermediate value and saved cursor0. Both fields total4 C changes/12 history,18 native steps, independent16491 checks. '
            'File/C/official full baseline/restored451 attrs/351 curves/11 FX/42 voices preserved; final inactive, exact host survival, '
            'source/copy unchanged. Product DLL unchanged during this continuation. Real pending/foreign/stale/per-atomic/audio '
            'remain unproved. Build131585 only.',160)
    return append_notes(db, output, batch=BATCH, facts=facts)
