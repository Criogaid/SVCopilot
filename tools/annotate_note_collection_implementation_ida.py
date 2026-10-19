"""Persist scoped Note C implementation evidence without changing host code."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/note-collection-setters-v1'
FACTS = {
    'static-v1/addNoteBody.json':
        'IMPLEMENTED SDK sv_note_group_add_note now shares GUI HostSetter: '
        'adjusted Group/Note RTTI, readable spans, group+2C0 pending/count and '
        'Note provider+28 NULL guards BEFORE session/boundary. Calls official '
        'closure with distinct borrowed self/arg shells; NUMBER index1..oldCount+1 '
        'accepted. Releases C factory owner only after transfer. Implicit '
        'finish/explicit retention/first error reused. Offline production '
        'boundary scenarios pass; actual C live outcome is separate evidence.',
    'static-v1/removeNoteBody.json':
        'IMPLEMENTED SDK remove now GUI typed Group/pending/count/bounds in '
        'one callback, C zero-based index -> INT64(index+1) in verified Lua env, '
        'official closure VOID. No direct caller-thread count/core; no raw '
        'model writes. Undo reacquires replacement Note. Offline production '
        'bounds/type/adjusted/session/result cleanup pass; no universal '
        'pending/foreign/lifetime or audible proof from those stubs.',
    'static-v5/factoryDispatch.json':
        'IMPLEMENTED SDK Note factory now uses the same official SV.create '
        'owner as Track in sv_track.c. GUI begin/wire, Note/VOID args, typed '
        'result, retains native wrapper across finish, publishes only after '
        'completion. host_created_models_clear releases pending Note/Track '
        'owners BEFORE env release at end/open/error discard. Raw SDK Note '
        'new/ctor removed. Ten live SDK archive objects match frozen source; '
        'public PE exports/import symbols retained. New live scope separate.',
    'static-v5/handleBaseDtor.json':
        'IMPLEMENTED native factory-owner storage generalized to Notes/Tracks; '
        'successful C Note add releases owner while attached, refusal leaves '
        'it owned for discard. Failed cleanup remains retryable, first error '
        'preserved. Production owner tests cover15 models/15 deletions across '
        'implicit/explicit finish, transfer, discard, wire/result/finish failure '
        'and cleanup retry. These are isolated ownership stubs, not a live '
        'per-atomic proof or arbitrary deleted-pointer safety.'
}


def annotate(db, output):
    report = json.loads((BATCH/'implementation-replay-v1/report.json').read_bytes())
    assert report['status'] == 'passed_offline_implementation_live_pending'
    return append_notes(db, output, batch=BATCH, facts=FACTS)


def annotate_live(db, output):
    run = json.loads((BATCH/'live-v2/report.json').read_bytes())
    replay = json.loads((BATCH/'live-replay-v1/report.json').read_bytes())
    assert run['status'] == 'passed' and not run['pending_remote_completion']
    assert run['counts'] == {'changes': 6, 'history': 16, 'refusals': 8}
    assert replay['status'] == 'passed_sample_note_collection_C_and_history'
    facts = {
        'static-v1/addNoteBody.json':
            'LIVE INDIRECT SDK evidence live-v2/live-replay-v1: actual exported C '
            'add called from worker, GUI official closure; sorted insertion '
            'in existing library group and empty main group, UTF-8 lyric/phoneme '
            'ownership after helper unload and undo/redo/undo, implicit finish '
            'and explicit retention observed. File-derived full Note content '
            'and official getters agree. Typed attached/NULL/wrong Note '
            'refused. Not equal-sort-key policy, arbitrary pending/foreign/stale '
            'or direct register trace.',
        'static-v1/removeNoteBody.json':
            'LIVE INDIRECT SDK evidence live-v2/live-replay-v1: C zero-based '
            'first/middle/last removal in existing group and removal of sole '
            'new main-group Note; each read/history checked. Negative, at-count, '
            'INT_MAX indices, NULL/wrong Group refused without data/history '
            'change. Total matrix16 undo/redo steps for6 changes; '
            'reacquires Note after each history operation. No general stale '
            'pointer or real pending-state proof.',
        'static-v1/addCore.json':
            'LIVE INDIRECT only through official SDK closure: two sorted '
            'adds and their history replay agree with independent SVP/request '
            'state; full loaded function bytes match static image. Effective '
            'core prototype remains instruction-derived, not hook/register '
            'argument observation. Never use this as direct core call admission.',
        'static-v1/removeCore.json':
            'LIVE INDIRECT only through official SDK closure: existing '
            'first/middle/last and sole-child removal/history pass; full loaded '
            'bytes match. Snapshot-created replacement Notes are reacquired. '
            'No direct core register/return or per-delete atomic proof.',
        'static-v5/factoryDispatch.json':
            'LIVE INDIRECT C Note factory through shared Note/Track owner: '
            'canonical pitch60/onset0/duration0/empty text/detune0/language '
            'empty/detached true; configured text/number fields survive '
            'attachment and history; detached discard through session_end '
            'preserves project. Probe snapshots warm env first: cold factory '
            'begin/wire NOT covered. live-v1 cleanup_failed retained; after '
            'snapshot root getter reopened session after discard, controller now finishes '
            'AFTER final content read and observes inactive.',
        'static-v5/handleBaseDtor.json':
            'LIVE INDIRECT ownership behavior: successful C Note attachment '
            'then helper unload/history retains content; detached discard '
            'through session_end leaves project unchanged. End returned0 and '
            'call state recorded separately from subsequent root/FX reader session '
            'creation. No instruction/atomic refcount/deletion trace or '
            'universal failed-allocation/reentrancy proof.'
    }
    return append_notes(db, output, batch=BATCH, facts=facts)


def annotate_cold(db, output):
    run = json.loads((BATCH/'cold-live-v1/report.json').read_bytes())
    replay = json.loads((BATCH/'live-replay-v2/report.json').read_bytes())
    assert run['status'] == 'passed' and run['mode'] == 'cold_factory_only' and not run['pending_remote_completion']
    assert replay['cold_factory'] == 'passed_NULL_env_create_wire_implicit_finish_discard'
    facts = {
        'static-v5/factoryDispatch.json':
            'LIVE INDIRECT cold-live-v1/live-replay-v2 closes cold Note factory '
            'gap from previous matrix: after probe-owned session_end, GUI54176 '
            'observes env=NULL/active false, worker directly calls actual C '
            'sv_note_create BEFORE any root/model getter. Env now non-NULL '
            'with document+8 equal original history document, inactive after '
            'implicit finish; default detached Note fields correct. session_end '
            'returns0 and env becomesNULL again. Full project content/history '
            'preserved. No constructor/register/atomic trace or universal '
            'allocation failure/reentrancy proof.',
        'static-v4/noteCtor.json':
            'LIVE INDIRECT cold-live-v1/live-replay-v2: actual C Note creation '
            'from NULL env has canonical pitch60/time0/empty text/detune0/'
            'language empty/detached true, wired document and inactive implicit '
            'finish. Discard returns envNULL; snapshots preserve file content '
            'and history. Effective raw constructor ABI/allocation size remain '
            'static facts, not direct entry observation.',
        'static-v5/handleBaseDtor.json':
            'LIVE INDIRECT cold-live-v1/live-replay-v2: default detached Note '
            'owned across factory implicit finish, session_end succeeds and '
            'GUI snapshot observes envNULL before root reads can reopen it. '
            'No group/history change, final post-read session finishes and '
            'exact owned host survives. Module audit confirms helper absent. '
            'Not an atomic wrapper deletion/refcount trace.'
    }
    return append_notes(db, output, batch=BATCH, facts=facts)
