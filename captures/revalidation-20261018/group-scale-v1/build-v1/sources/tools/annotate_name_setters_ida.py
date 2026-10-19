"""Append bounded static facts; preserves old annotations, save separately."""
import textwrap
from pathlib import Path
import json
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/name-setters-v1'
FACTS = {
 'static-v1/trackBody.json': 'STATIC official BODY(env-cell,Var*out,CallContext*)->out, arity1/VOID. Closure141599AF8 slot2 B8E220 adjusts+8. Typed Track via NestedObject RTTI; argument Var slot+28h produces owned String; C0D960 consumes it with history byte1. BAA920 actual registration literal/table/userdata factory checked. Old public C owner has caller readability, no GUI RTTI/full adjusted span/implicit session finish; getter retention/old core stubs do not prove C setter parity. No new C live name mutation.',
 'static-v1/groupBody.json': 'STATIC official BODY/env-cell/result/context, arity1/VOID. Closure14159B108 slot2 B8CC20 adjusts+8. Typed NoteGroup, owned String from Var slot+28h to C0E440(history1). BB2B40 registration literal/table/F360E0 checked. Name metadata core has no Note prepare/commit bracket. Old C owner remains untyped/unfinished-session; no new C live name proof.',
 'static-v1/trackCore.json': 'STATIC effective ignored-return(typed Track*,owned String* consumed,uint8 history), RCX/RDX/R8B. Always constructs96B action via7740C0, old/new String+48h/+50h and current color copied into old/new+58h/+5Ch. Retain/exchange Track String+38h, release prior owner; post24B14159D980 throughD9B120. history!=0 passes action via slot7; history0 deletes temporary action. Unconditionally consumes input String owner, even equal. No C live equal/cursor or per-atomic ownership proof.',
 'static-v1/groupCore.json': 'STATIC effective ignored-return(typed NoteGroup*,owned String* consumed,uint8 history), RCX/RDX/R8B. Retain old String+38h, retain/exchange new, release old model owner; post24B14159DD50. history1 constructs88B14159D800 action with old/new+48h/+50h and invokes slot7. Releases held old and input owners at exit, equal input not short-circuited. No Note edit snapshot required by this function. No new public C live/session/history proof.',
 'static-v2/trackActionCtor.json': 'STATIC ctor96B action14159DB58: saved NestedObject path, first-skip byte+40h=1, old/new String+48h/+50h retained; color args5/6 stored+58h/+5Ch. Consumes both incoming String slots after copying. Track name core passes same current color to both. This is not a Mixer/Note action layout or standalone live SDK call.',
 'static-v3/trackUndo.json': 'STATIC action14159DB58 slot2: resolve saved path, ParentObject->typed Track RTTI; restore old color+58h viaC0D860 history0, retain old String+48h and consume it viaC0D960 history0. Returns success bool on resolved typed branch. No new public C live undo proof.',
 'static-v3/trackRedo.json': 'STATIC action14159DB58 slot6: resolve typed Track, restore new color+5Ch history0 and retained new String+50h throughC0D960 history0. Slot1 D9A530 first-skip avoids applying it a second time on initial perform. No new C live redo proof.',
 'static-v3/groupUndo.json': 'STATIC action14159D800 slot2: saved path to ParentObject->NoteGroup RTTI, retain old String action+48h, C0E440 consumes with history0. No Note prepare/commit. Returns true only after resolved-object branch; no new C live proof.',
 'static-v3/groupRedo.json': 'STATIC action14159D800 slot6: resolve typed NoteGroup; retained new String action+50h toC0E440(history0). Slot1 D9A530 first-skip. Separate88B group metadata action, not96B Track or Mixer snapshot. No new C live proof.'
}

def annotate(db, output):
    return append_notes(db, output, batch=BATCH, facts={path: textwrap.fill(fact,160) for path,fact in FACTS.items()})


def annotate_live(db, output):
    for live_name, replay_name, counts in (
            ('live-v1', 'live-replay-v1', {'changes':12,'equal':3,'history':45,'refusals':9}),
            ('shared-live-v1', 'shared-replay-v1', {'changes':4,'equal':1,'history':15,'refusals':3})):
        live = json.loads((BATCH/live_name/'report.json').read_bytes())
        replay = json.loads((BATCH/replay_name/'report.json').read_bytes())
        assert live['status'] == 'passed' and not live['pending_remote_completion']
        assert replay['status'] == 'passed_independent_name_raw_replay' and replay['counts'] == counts
    common = (
        'INDIRECT LIVE actual exported C names from worker through shared typed GUI HostSetter/official closure; '
        'old direct-core owner removed. Track6, empty-note main Group(name main), nonempty library Group plus '
        'file-proven shared library group Track7 refs2/3/4. Unicode/quotes/slashes/newline, empty, NULL-as-empty, '
        'equal and1536-byte UTF8; explicit retention, implicit finish and cold NULL-env/wire observed. '
        'Caller input poisoned/freed before fresh C getName. Every accepted equal call also advances history. '
        'Combined96 native steps,16 changes/4 equal/60 undo-redo steps/12 typed-UTF8 refusals; each roundtrip '
        'undo/redo/undo restores all captured Note/ref/26FX/effective-local DB/voiceState, all aliases and saved cursor0. '
        'Four full official passes retain451 attrs/351 curves/11 FX/42 voices per pass; all11 Track hex colors '
        'preserved through names/history. File and complete raw request/reply replay independently checked. '
        'Evidence live-v1/live-replay-v1,shared-live-v1/shared-replay-v1,sdk-build-v1,implementation-replay-v1; '
        'build131585 only. No hook/per-atomic owner trace, arbitrary stale/foreign/pending state, audio or universal repaint proof. ')
    facts = {}
    for relative in ('static-v1/trackBody.json', 'static-v1/groupBody.json',
                     'static-v1/trackCore.json', 'static-v1/groupCore.json',
                     'static-v3/trackUndo.json', 'static-v3/trackRedo.json',
                     'static-v3/groupUndo.json', 'static-v3/groupRedo.json'):
        facts[relative] = textwrap.fill(common,160)
    facts['static-v4/trackColorBody.json'] = textwrap.fill(
        'STATIC+INDIRECT LIVE official getDisplayColor BODY returns lowercase hex String from Track uint32+40h, '
        'not a numeric Var. Name matrices compare all11 colors to independent file dispColor before/after every '
        'accepted C name and history step; Track96B name action preserves current color through undo/redo. '
        'Evidence static-v4,live-v1/live-replay-v1,shared-live-v1/shared-replay-v1; build131585 only. '
        'No new public C color setter/getter or proof of arbitrary color mutation.',160)
    return append_notes(db, output, batch=BATCH, facts=facts)
