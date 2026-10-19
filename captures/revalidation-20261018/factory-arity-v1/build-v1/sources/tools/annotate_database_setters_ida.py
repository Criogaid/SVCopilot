"""Persist DB bind static facts and consumer gaps; no types/live calls changed."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/database-setters-v1'
FACTS={
    'static-v1/databaseSetter.json':
    'STATIC CORRECTION effective RCX=Ref*,RDX=7 owned String slots,R8B=byte '
    'recordUndo. Only byte saved/tested; UI sites D7A960/D7B09C/D7B50A/D7B6A3 '
    'set r8b=1, not pointer-sized mode. Seven-field equality skips action/assign/'
    'notify, but ALWAYS tail-consumes inputs via709AF0. Changed path allocates '
    '184B action when byte nonzero, assigns Ref+80, posts136B event through '
    'D9B120, releases old snapshot then inputs. Return ignored; inherited double '
    'unproved. No RTTI/pending check in core. SDK typed GUI/bounded UTF8 gaps '
    'remain unfixed; no new live binding or universal ownership proof.',
    'static-v1/descriptorEqual.json':
    'STATIC compares seven String slots, pointer equality or String_compare '
    'for each. C0F490 uses this before ownership transfer; equal values skip '
    'history/event/model assignment but still consume input references. This '
    'is descriptor equality, not installation, activation or manager validity. '
    'No new runtime/no-op test.',
    'static-v1/descriptorAssign.json':
    'STATIC effective outDescriptor*(destination seven String slots,source '
    'seven String slots), RAX=destination. Each slot retain(source), atomic '
    'xchg(destination), decrement old via lock xadd(-1), free on sentinel count. '
    'Does not consume source owners. C0F490 separately consumes all seven '
    'inputs after assignment/publication. Do not double-release transferred '
    'setter inputs or substitute borrowed char pointers.',
    'static-v1/descriptorCopy.json':
    'STATIC effective outDescriptor*(uninitialized out seven slots,source '
    'seven String slots), RAX=out. Copies each pointer and retains nonempty '
    'String owner; no source consumption. Used for action new descriptor '
    'at+80 and event new descriptor+50, and history replay stack argument. '
    'Not a move, assignment or copied UTF8 buffer; no live atomic trace.',
    'static-v1/databaseActionUndo.json':
    'CORRECTION static-v1 filename Undo is inverted: C144E0 applies NEW '
    'descriptor at action+80. Action14159D7C0 slot6(+30) is this entry; '
    'slot1 D9A530 skips initial perform then dispatches slot6 on redo. '
    'Resolves path, RTTI Ref, copies seven owners, calls C0F490 with r8d=0 '
    'to avoid recording another action. No new live history test.',
    'static-v1/databaseActionPerform.json':
    'CORRECTION static-v1 filename Perform is inverted: C145B0 applies OLD '
    'descriptor at action+48. Action14159D7C0 slot2 is this undo entry. '
    'Resolves path, RTTI Ref, copies seven owners, calls C0F490 with '
    'r8d=0 to avoid recursive history. Old/new direction comes from '
    'captured offsets and setter stores, not names.',
    'static-v2/actionPerformBridge.json':
    'STATIC bool(action*) effective return inAL. If action+40 byte nonzero, '
    'clear it and return1 without applying; otherwise tail-jump virtual '
    'slot6(+30). C0F490 sets byte1 on newly constructed action, stores OLD '
    '+48/NEW+80, registers through Ref vt+38, then assigns/posts separately. '
    'Action slot1 points here, slot2 applies old and slot6 applies new. '
    'This is not an unconditional reapplication during first perform.'
}


def annotate(db,output):
    replay=json.loads((BATCH/'static-replay-v3/report.json').read_bytes())
    assert replay['status']=='passed_static_with_unfixed_consumer_defects'
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.')<1000
               for path,fact in FACTS.items())
    return append_notes(db,output,batch=BATCH,facts=FACTS)
