"""Append scoped DB C implementation/live evidence after independent replay."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/database-setters-v1'
FACTS={
    'static-v1/databaseSetter.json':
    'LIVE corrected SDK uses layout-owned ignored-return signature '
    '(Ref*,owned String[7],uint8 recordUndo=1), shared GUI typed Track/mainRef '
    'or Ref owner, parent/pending and session/history. Caller descriptor is '
    'copied/bounded/UTF8-checked before dispatch; all7 native owners constructed '
    'after fallible checks and transferred even for no-op. live-v1 plus '
    'sdk-replay-v1:4 changed bindings,8 no-ops,12 history,20 refusals; all42 '
    'raw local/effective descriptors and captured other state restored. '
    'Old UNFIXED note is historical. No live atomic-refcount, arbitrary '
    'stale/foreign/detached/pending, installed inventory or audible proof.',
    'static-v1/databaseActionUndo.json':
    'LIVE C setter/history state confirms NEW descriptor replay after redo '
    'and OLD after undo for Track/main and extra Ref1/2. C144E0 is action '
    'slot6 NEW+80 (historical JSON filename Undo remains inverted). '
    'Static exact code/ranges matched on each native step, no hook/call trace. '
    'Independent raw/local/effective/file oracle in sdk-replay-v1; not '
    'arbitrary detached/foreign action path or all descriptor domains.',
    'static-v1/databaseActionPerform.json':
    'LIVE sample undo restores all7 local String values, including empty '
    'extraRef names/version inheritance sentinels, and effective descriptors; '
    'redo reapplies donor then final undo restores. C145B0 is action slot2 '
    'OLD+48 (historical JSON filename Perform is inverted). 12 history '
    'operations in live-v1/sdk-replay-v1; cursor and dirty stamp correct. '
    'No per-instruction live trace or universal lifetime/undo proof.'
}


def annotate(db,output):
    replay=json.loads((BATCH/'sdk-replay-v1/report.json').read_bytes())
    assert replay['status']=='passed_sample_database_setters'
    assert replay['counts']=={'changed':4,'noops':8,'history':12,'rejected':20}
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.')<1000
               for path,fact in FACTS.items())
    return append_notes(db,output,batch=BATCH,facts=FACTS)
