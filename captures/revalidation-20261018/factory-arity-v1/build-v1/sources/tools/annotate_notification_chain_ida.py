"""Supported notification/history annotations, executed through IDA MCP."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/notification-chain-v1'
FACTS={
 'static-v1/envWire':'STATIC: old envWire label is false. Reads General/interfaceLanguage, invokes env slot12 (Lua B85310 getTranslations), builds translation text/cache at env+20h. Not document/engine wiring; not called by probe. dispatch-static-v1/envGetGlobal confirms literal getTranslations.',
 'dispatch-static-v1/envGetGlobal':'STATIC: old envGetGlobal label was too broad. env slot12 looks up Lua global getTranslations and evaluates return getTranslations(language) through slot10 when callable. Result is owned native Var. Not a generic document or notification API; not called by probe.',
 'static-v1/envUnregister':'STATIC: base env destructor calls this manager/env operation to remove registrations whose stored env pointer matches. Not an observer release or proof of model flush. Existing borrowed-observer lifecycle conclusion preserved.',
 'static-v1/nestedDirty':'STATIC helper ABI: effective void(source_object*), alloc24B descriptor table14159CC90 and tail-post D9B120(source,descriptor,async0). No direct finish call. LIVE mutation-v1 official onset edit uses the equivalent INLINED allocation/post pattern and reaches listeners before finish; this does not prove BEAB20 helper entry was called. No completed AI/rendering proof.',
 'static-v1/nestedNotify':'STATIC+LIVE: effective void(source_object*, owned_descriptor*, uint8 async). D9A550 builds root/index path; unrooted path destroys descriptor, else D99CE0 consumes both path vectors/descriptor. Actual source is a model object, not always document. Synchronous async0 path delivers listener0,1,2,3 in observed sample; no direct probe calls.',
 'dispatch-static-v1/nestedPath':'STATIC: returns outPath(source_object*,outPath*). Two owned int32 vectors at0 and18h (each begin/end/cap), root/invalid bytes30h/31h. Recurses through source+28h provider, vt4/5 indices, uses RTTI root identity. Live path copies routed to current sample Project; not arbitrary stale/provider safety.',
 'dispatch-static-v1/dispatchOperation':'STATIC+LIVE: consumes owned path and operation. async0 copies path for each callback slot1 in lists14191DB58,14191DB40,14191DB88, then destroys operation/path. async1 schedules a separate message without immediate callbacks. mutation-v1 observes four callbacks enter/return per synchronous dispatch, equal copied path/descriptor; also records other-root async enqueue/later delivery. Known Note op routes to active Project; other roots may be filtered inside listeners. No universal async/paint completion proof.',
 'static-v1/projectNewUndo':'STATIC+LIVE: effective void(project*), manager=[project+38h], sets manager+88h=1 and clears transaction label+70h. Does not record an action or flush notifications; next perform creates transaction. Public worker GUI/type fix is separately covered by history-worker-v1.',
 'static-v1/projectPerform':'STATIC: receives Project and owned UndoableAction. Non-undoable path performs then deletes; recordable path forwards manager=[project+38h] to F48F30. Caller/ownership matter; no direct probe calls and no inference of universal undoability.',
 'listeners-static-v1/firstListener':'STATIC+LIVE: first registered listener callback, receiver is Document interface+40h in current sample. Checks rooted path last ID against Project+30h via receiver+26D8h, routes to document/editor components. mutation-v1 records correct current Project/path and entry/return. Not proof every queued repaint completed.',
 'listeners-static-v1/secondListener':'STATIC+LIVE: second-list first callback. mutation-v1 records actual receiver/vtable, synchronous entry/return with owned copied path and same operation as other listeners. Internal downstream effects not universally verified.',
 'listeners-static-v1/scriptListener':'STATIC+LIVE: second-list second callback hashes model path and handles registered script observers, schedules manager async work when matching registration exists; destroys owned copied path. Callback entry/return observed even when registration map has no matching script. Not proof Lua user callbacks ran.',
 'listeners-static-v1/thirdListener':'STATIC+LIVE: third-list callback. mutation-v1 records actual receiver/vtable, synchronous entry/return and equal copied path; routes to further registered recipients. Not universal synthesis/paint completion proof.',
 '../note-time-v1/static-v1/0x140f4a640':'STATIC+LIVE: bool(manager*) in AL. history-worker-v2 actual C worker call -> Project RTTI -> manager receiver/native undo on GUI40392; cursor decreases1, onset returns to independent file value, sync four listeners return. Empty history native false does not finish; active successful SDK history finishes once, inactive does not. Not all action/async/paint/lifetime proof.',
 '../note-time-v1/static-v1/0x140f4a4b0':'STATIC+LIVE: bool(manager*) in AL. history-worker-v2 actual C worker redo uses same borrowed manager on GUI40392, increases cursor1 and reapplies onset+16, delivers sync four listeners, followed by final undo restoring file. Empty history native false, invalid receiver rejection tested. No universal undo type/synthesis/paint proof.',
}


def annotate(db,output):
    import ida_bytes
    import ida_loader
    out=Path(output).resolve();image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes()
    assert Path(db.path).resolve()==image and hashlib.sha256(raw).hexdigest()==db.sha256
    assert not out.exists() and out.is_relative_to(BATCH)
    run=json.loads((BATCH/'history-worker-v2/report.json').read_text(encoding='utf-8'))
    assert run['status']=='notification_history_passed' and len(run['history_calls'])==10
    rows=[]
    for relative,text in FACTS.items():
        evidence=json.loads((BATCH/(relative+'.json')).read_text(encoding='utf-8'))
        ea,end=int(evidence['va'],16),int(evidence['end_va'],16)
        assert bytes.fromhex(evidence['bytes_hex'])==ida_bytes.get_bytes(ea,end-ea)==raw[ea-0x140000000:end-0x140000000]
        function=db.functions.get_at(ea);assert function and function.start_ea==ea
        before=db.functions.get_comment(function,repeatable=True)
        addition='RV 2026-10-18 build131585 notification-chain-v1: '+text+' Evidence captures/revalidation-20261018/notification-chain-v1/'+relative+'.json.'
        after=before if addition in before else (before+'\n'+addition).strip()
        rows.append(dict(va=hex(ea),before=before,after=after,evidence=relative+'.json'))
    out.mkdir(parents=True);record=dict(input_sha256=db.sha256,rows=rows,saved=False,tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (out/'annotations.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for row in rows:
        f=db.functions.get_at(int(row['va'],16));assert db.functions.set_comment(f,row['after'],repeatable=True)
        assert db.functions.get_comment(f,repeatable=True)==row['after']
    return dict(annotations=len(rows),saved=False,output=str(out))


def checkpoint(db,output):
    """Call only after save_database succeeds; verify repeatable readback/hash."""
    import ida_loader
    out=Path(output).resolve();assert not out.exists() and out.is_relative_to(BATCH)
    notes=BATCH/'ida-notes-v2/annotations.json';record=json.loads(notes.read_text(encoding='utf-8'))
    for row in record['rows']:
        assert db.functions.get_comment(db.functions.get_at(int(row['va'],16)),repeatable=True)==row['after']
    idb=Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB));assert idb.resolve()==ROOT/'captures/synthv-unpacked-fixed.exe.i64'
    result=dict(status='saved_and_readback_passed',readback_count=len(record['rows']),input_sha256=db.sha256,idb_path=str(idb),idb_sha256=hashlib.sha256(idb.read_bytes()).hexdigest(),notes_path=str(notes),notes_sha256=hashlib.sha256(notes.read_bytes()).hexdigest())
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');return result
