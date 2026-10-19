"""Record Automation parent ABI and repaired-source scope, not live writes."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-setters-v1'
FACTS={
 'static-v4/automationCtor.json':
 'STATIC constructor installs14159CA50;four tree/count pairs50/58,60/68,70/78,80/88 '
 'initialized through88. Minimum read span90,not allocation size. Argument2 '
 'is source Automation copied viaBE2EA0,not parent. Parent initiallyNULL. '
 'Current SDK typed GUI guard checks90 bytes and refuses any staging count '
 'before getter/mutation. No new live setter/overlay refusal proof.',
 'static-v5/automationParent.json':
 'STATIC effective void*(NestedObject*),RCX->RAX=[this+28h]. Actual Automation '
 'table14159CA50 slot3. Shared GUI setter now invokes verified parent query, '
 'RTTI casts nonNULL result to NoteGroup before pending+2C0 access; mismatch '
 'rejects. No raw parent reinterpretation. Detached NULL remains allowed as '
 'with official forwarding,not claimed to record undo. No new live mutation proof.',
 'static-v5/automationInit.json':
 'STATIC BE39D0 source-copy helper: copies interpolation+38,typeID+40,retains '
 'suffix+48,assigns BASE tree+50 and nested state+30. Source+28 parent is '
 'not copied. Not a parent-binding or add/remove function. No direct SDK '
 'call or new runtime copy/lifetime proof.',
 'static-v5/automationPerformForward.json':
 'STATIC Automation14159CA50 slot7: RCX=[curve+28h],preserves RDX action, '
 'tail-jumps parent virtual+38 when nonNULL. Detached path executes action '
 'slot5 check/slot1 undo as needed then deleting slot0; no parent history '
 'invented. Current SDK validates typed parent/pending before official '
 'closure/session path. No new live setter/history proof.',
 'static-v1/addBody.json':
 'IMPLEMENTATION SOURCE repaired: public add now official closure through '
 'shared GUI typed parent/overlay guard;getDefinition owned range validation '
 'before undo boundary,finite input rejected before dispatch,BOOL false '
 'accepted for existing update. Native clamp not used to accept invalid '
 'SDK input. Old unfixed notes historical. No new live mutation proof yet.',
 'static-v1/removeBody.json':
 'IMPLEMENTATION SOURCE repaired public remove(index): shared GUI owner '
 'typed Automation/parent/pending/overlay;official public point getter resolves '
 'index to signed blick in same GUI callback,then one-arg official remove. '
 'OUT_OF_RANGE propagates before undo boundary;implicit finish/explicit '
 'retention and first-error cleanup reused. No new live mutation/history proof.',
 'static-v1/getDefinitionBody.json':
 'IMPLEMENTATION SOURCE GUI preflight now borrows range[2 DOUBLE] from owned '
 'plain OBJECT,validates original double against finite lower/upper without '
 'clamp,then releases result on success/rejection/invoke failure. No native '
 'definition constructor called with borrowed suffix. Getter adjusted RTTI '
 'receiver is preserved. Existing351 read proof remains scoped to9 saved '
 'types;public setter live proof pending.'
}


def annotate(db,output):
    report=json.loads((BATCH/'regressions-v2/report.json').read_bytes())
    assert report['status']=='passed' and report['exit_code']==0
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.')<1000
               for path,fact in FACTS.items())
    return append_notes(db,output,batch=BATCH,facts=FACTS)
