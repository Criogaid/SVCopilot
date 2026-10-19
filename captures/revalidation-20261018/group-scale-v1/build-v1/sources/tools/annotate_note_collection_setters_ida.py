"""Append byte-backed Note collection contracts; save separately through MCP."""
import json
from pathlib import Path

from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-collection-setters-v1'
FACTS = {
    'static-v1/addNoteBody.json':
        'STATIC arity1; typed NoteGroup self and Note argument, requires '
        'Note primary slot1 true (provider+28 NULL). Calls C12840(group, '
        '&localNote,-1,1). Output NUMBER1415C0F80 = EAX index + env slot2 '
        'index base. Does not return VOID. Inputs only synchronously unwrapped; '
        'no copied object Var on successful add path. Existing C add still '
        'bypasses these checks/session/GUI and is unfixed, not executed here.',
    'static-v1/removeNoteBody.json':
        'STATIC arity1; typed NoteGroup. Arg Var+10 converts int32; subtracts '
        'env slot2 index base, requires 0<=index<group+94 int32. Calls '
        'C12660(group,index,1); output VOID1415C0CC0, native return ignored. '
        'SDK public index is zero-based and must convert within GUI. No new '
        'C live remove, rejection, session or history proof; consumer unfixed.',
    'static-v1/addCore.json':
        'STATIC effective int32(NoteGroup*,Note** consumed,int32 insertion, '
        'uint8 history): RCX/RDX/R8D/R9B,EAX. Note slot2 receives group; '
        'input slot cleared before collection insert. Negative insertion '
        'calls774E40 sorted path, nonnegative774CD0 exact-index path. Posts '
        '40B insertion event14159D7A8 and48B affected-range14159DD68 via '
        'D9B120, then history1 records392B773750(flag0) via group slot7. '
        'Typed detached validation is in BODY, not core. No new live call.',
    'static-v1/removeCore.json':
        'STATIC effective ignored-return(NoteGroup*,int32 zero-based index, '
        'uint8 history): RCX/EDX/R8B. history1 constructs392B773750(flag1) '
        'BEFORE array removal. Captures Note under collection lock,7757D0 '
        'removes it; emits40B event14159D7A8(type1,removed ptr), optional48B '
        'range event if still nonempty, then Note deleting-dtor flags1. '
        'Old raw Note invalid even when native wrappers exist. C path '
        'unfixed/unexecuted; no new live last-note or pending-state proof.',
    'static-v2/pointCollectionActionCtor.json':
        'STATIC392B Note collection action, not Automation point action. '
        'RCX=out,RDX=group,R8D=index,R9B=removal flag. Saves path at+8, '
        'first-skip byte+40=1,index int32+48,mode byte+4C,table14159DAF0. '
        'Locks collection then copies selected Note into embedded138B Note '
        'at+50 via BEACD0/BE9440. Invalid index dereferences NULL source; '
        'bounds must precede recording. Filename pointCollectionActionCtor '
        'is historical label; this is Note collection. No new live proof.',
    'static-v3/actionFirstPerform.json':
        'STATIC14159DAF0 slot1 skips first by clearing+40 and returningAL1; '
        'later dispatches virtual+30 slot6. Shared routine also used by '
        'other action types, so its address alone is not Note identity. '
        'No new C live transaction/history proof.',
    'static-v3/actionUndo.json':
        'STATIC14159DAF0 slot2 undo branches by byte+4C: removal action1 '
        'dispatches slot7 C15E80 insert; insertion action0 dispatches slot8 '
        'C15DD0 remove. Role derived from ctor flag and table bytes, '
        'not inherited types. No new live undo proof.',
    'static-v3/actionRedo.json':
        'STATIC14159DAF0 slot6 redo branches by+4C: removal action1 '
        'dispatches slot8 C15DD0 remove; insertion action0 dispatches '
        'slot7 C15E80 insert. Slot1 handles initial skip. No new live redo proof.',
    'static-v4/actionInsert.json':
        'STATIC14159DAF0 slot7 resolves saved path to typed NoteGroup, '
        'allocates NEW138B Note, BEACD0 then BE9440 from action+50, '
        'calls C12840(group,&holder,saved int32 index,history0). ReturnAL '
        'tracks resolved group. Undo/redo does not resurrect deleted raw '
        'pointer or guarantee identity; reacquire group child. No new live proof.',
    'static-v4/actionRemove.json':
        'STATIC14159DAF0 slot8 resolves path/RTTI NoteGroup, then calls '
        'C12660(group,saved int32 index,history0), returnsAL1 if resolved. '
        'No copied old-pointer reinsertion or recursive history recording. '
        'No new real C history/pending/foreign-group proof.',
    'static-v3/noteDetached.json':
        'STATIC14159CCD0 primary slot1 effective uint8(Note*), RCX/AL: '
        'compares qwordNote+28 withNULL. NoteGroup.addNote requires true '
        'before transferring model. Same generic routine appears in Group '
        'tables; do not infer receiver type from VA. No new live detached test.',
    'static-v3/noteSetParent.json':
        'STATIC Note primary slot2 effective ignored-return(Note*,provider*), '
        'RCX/RDX; writes qword+28. C12840 supplies destination Group. '
        'Field is a ParentObject/index-provider interface; SDK should query '
        'slot3 and RTTI, never perform this write itself. No new live ABI call.',
    'static-v4/noteCtor.json':
        'STATIC Note*(uninitialized138B this),RCX/RAX. Primary14159CCD0; '
        'secondary time14159CCA8 at+38,provider+28 zero. Default pitch60, '
        'onset0,duration0. Factory BCA890 Note branch allocates138B, invokes '
        'this then transfers to env wrapper. Existing C raw-create caller '
        'has no owned-wrapper/discard lifecycle and remains unfixed. '
        'No new live C factory/disposal proof.',
    'static-v5/factoryDispatch.json':
        'STATIC fresh Note-specific branch: literal Note -> allocate138B '
        '->BEACD0 -> env virtual+8 model wrapper. Successful wrapper takes '
        'model; failed wrapper calls deleting-dtor(flags1). Factory consumes '
        'type String and optional owned Var input. Reuses prior factory '
        'ownership findings; no new real Note factory/disposal calls. '
        'Public C sv_note_create still raw/caller-thread and unfixed.',
    'static-v5/handleBaseDtor.json':
        'STATIC native handle release tests control from handle+28 strong+8 '
        '==1 and control from handle+18 strong+8==2; then Note slot1 '
        'detached predicate before deleting-dtor(flags1). Releases weak/strong '
        'control refs. Attached transfer must be established before releasing '
        'SDK factory owner; cannot release detached owner and return raw. '
        'No new live per-atomic or arbitrary stale-pointer proof.',
    'static-v4/sortedIndex.json':
        'STATIC C12840 negative-index route uses this native search through '
        '774E40/7758B0. Compares signed int64 secondary Note+38 slot1 onset '
        'then slot2 duration. Equal keys return after a visited match; this '
        'does not prove a stable upper-bound insertion for all ties. No new '
        'live sorting/collision proof; exact history reinsertion uses saved index.',
    'static-v6/noteGetIndex.json':
        'STATIC LABEL CORRECTION: BE93F0 is Note primary provider slot4, '
        'indexes its NESTED child by RTTI and equality Note+C8, returning '
        '0 or-1. It is NOT Note index in owning NoteGroup. Historical filename '
        'noteGetIndex retained to preserve extraction. Do not use it as '
        'collection membership/index proof; no SDK consumer introduced.',
}


def annotate(db, output):
    replay = json.loads((BATCH / 'static-replay-v2/report.json').read_bytes())
    assert replay['status'] == 'passed_static_with_unfixed_public_creation_and_setters'
    return append_notes(db, output, batch=BATCH, facts=FACTS)
