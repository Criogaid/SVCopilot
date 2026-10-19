"""Append supported session ABI facts through IDA MCP; caller saves separately."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/session-foundation-v1'
FACTS = {
    'static-v1/luaCtor': 'STATIC+LIVE: effective env*(env*), returns self; baseline-v1 and sdk-live-v4 reconstruct on GUI. Calls baseCtor; observer initialized NULL, Lua state at env+80h. Allocation B8h. Does not wire actual document+8.',
    'static-v1/baseCtor': 'STATIC+LIVE: explicitly zeros env+78h borrowed observer. env+8 is assigned from script-runner document global/fallback, not unconditionally zeroed; SDK construction observed NULL (baseline-v1/sdk-live-v4). Disproves Lua skill uninitialized-observer story; SDK fallback document() had masked unwired real slot.',
    'static-v1/luaRelease': 'STATIC+LIVE: scalar deleting destructor env, uint32 flags; SDK passes1, Lua dtor runs. Does not delete the borrowed observer. baseline-v1 and sdk-live-v4 restore after runtime errors.',
    'static-v1/luaDtor': 'STATIC: destroys Lua state and base env; no observer deletion. Observer owner is external runner. Baseline actual SDK disposal observed; not proof of arbitrary stale env safety.',
    'dependencies-static-v1/baseDtor': 'STATIC: no release/delete of env+78h borrowed observer; lifetime owned externally, contrary to old SDK comment. No general observer repaint guarantee.',
    'static-v1/sourceSlot': 'STATIC+LIVE: void(env*, const char* const*) effective two inputs. Overwrites R8 with private int result-count; no third caller statusOut. Pops positive count using E56E80. sdk-live-v4 runtime failure leaves Lua status2/non-base frame, height0->-1; slot does not reset failed coroutine.',
    'static-v1/sourceHelper': 'STATIC+LIVE: bool(env*, const char* const*, int* resultCount). Loads source then calls E56F90 with L,NULL,0,resultCount; that callee is resume, not pcall. Compile observer slot3; runtime handler B843F0. Errors seen in sdk-live-v3/v4; this does not promise reusable failed Lua state.',
    'static-v1/runtimeError': 'STATIC+LIVE: observer slot2 runtime(observer,env,String*,location-or-NULL); structured invocation uses slot4(observer,env,error*,env+98h). All arguments borrowed synchronously, return ignored. sdk-live-v4 runtime marker delivered on GUI; invocation live still pending at this annotation.',
    'static-v1/finish': 'STATIC+LIVE: env slot15 void(env*); sets env+90h then observer slot1(observer,env). SDK counter observation does not establish notifications/undo/UI repaint. Different target than byte-identical B82010.',
    'static-v1/observerSlot1': 'STATIC: official observer finish schedules asynchronous callback; not direct universal repaint. completion-static-v1 callback clears runner+28h and destroys its env. SDK observer is separate storage and counts/deactivates only.',
    'completion-static-v1/completionCallback': 'STATIC: asynchronous completion clears runner+28h environment ownership then invokes env scalar deleting dtor(flags1). No inferred universal UI repaint.',
    'dependencies-static-v1/runner1': 'STATIC: source slot9 call at BD333E; error flag check BD3345..334C; failure branch BD334E clears runner env, BD335A sets flags1, BD335F invokes deleting dtor without finish. Supports discarding dead source environments after the source call returns.',
    'dependencies-static-v1/observerSetter': 'STATIC: extraction filename observerSetter is WRONG. BCE860 is env virtual slot1 object wrapping, not observer installation; do not call it as a setter.',
    'lua-stack-static-v1/setTop': 'STATIC: effective void(lua_State*,int32 index), relative to CallInfo function cell for nonnegative index. L+10h top, L+20h CallInfo*, CI+0 function cell; cells16B. Merely changing top cannot reset dead coroutine status/call frame. Not called by probe.',
    'lua-stack-static-v3/protectedCall': 'STATIC+LIVE: effective int32 resume(L,from,int32 nargs,int32* resultCount); validates status and base CI at L+60h, reports cannot resume dead/non-suspended coroutine. L+0Ah status. Runtime failure status2 leaves non-base frame (sdk-live-v4); historical protectedCall label is not pcall proof.',
}


LIVE_FACTS = {
    'static-v1/luaCtor': 'SDK worker lifecycle/eval cold creation and post-error reconstructions observed on GUI35004; actual env document slot wired. sdk-live-v5, PID21844, deployed DLL ad7ad1ccf5a3379f1290dbbc6c0b28bbc4477cc48362acbe3ad1029bb17cffe5.',
    'static-v1/sourceSlot': 'Actual SDK two-input source dispatch: successful results, compile/runtime/invocation errors, >17KB tail, saved-file project reads and SV:finish all pass. Source-error SDK disposal occurs after source.leave, no finish count; recovery reconstructs. Native error slot itself still retains dead coroutine. sdk-live-v5 26 C operations/260 checks; no model mutation/undo/async-script proof.',
    'static-v1/runtimeError': 'sdk-live-v5 observes compile3/runtime2/invocation4 callbacks at byte-checked preparation blocks, all GUI35004. Runtime marker exact, long tail untruncated. SDK returns INTERNAL, disposes after source returns and recovers on next eval; callback signature borrowed/return-unused unchanged.',
    'static-v1/finish': 'sdk-live-v5 SV:finish() runs on GUI35004, increments SDK observer count once and deactivates; inactive explicit finish rejects. Lifecycle end/reconstruction disposal order verified. Does not prove host repaint/notification/undo completeness.',
}


def annotate(db, output, live=False):
    import ida_bytes
    import ida_loader
    out = Path(output).resolve()
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    assert Path(db.path).resolve() == image.resolve()
    assert hashlib.sha256(raw).hexdigest() == db.sha256
    assert Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve() == image.with_suffix('.exe.i64')
    assert not out.exists() and out.is_relative_to(BATCH)
    if live:
        run = json.loads((BATCH/'sdk-live-v5/report.json').read_text(encoding='utf-8'))
        assert run['status'] == 'session_reconstruction_passed'
        assert run['before'] == run['after'] and len(run['operations']) == 26
    rows = []
    for relative, text in FACTS.items():
        evidence = json.loads((BATCH / (relative + '.json')).read_text(encoding='utf-8'))
        ea, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
        body = bytes.fromhex(evidence['bytes_hex'])
        assert body == ida_bytes.get_bytes(ea, end-ea) == raw[ea-0x140000000:end-0x140000000]
        f = db.functions.get_at(ea)
        assert f and f.start_ea == ea
        before = db.functions.get_comment(f, repeatable=True)
        addition = 'RV 2026-10-18 build131585 session-foundation-v1: ' + text + ' Evidence captures/revalidation-20261018/session-foundation-v1/' + relative + '.json.'
        after = before if addition in before else (before + '\n' + addition).strip()
        if live and relative in LIVE_FACTS:
            live_addition = 'RV LIVE 2026-10-18 build131585 session-foundation-v1: ' + LIVE_FACTS[relative]
            if live_addition not in after:
                after += '\n' + live_addition
        rows.append(dict(va=hex(ea), evidence=relative+'.json', before=before, after=after))
    out.mkdir(parents=True)
    report = dict(input_sha256=db.sha256, tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), rows=rows, saved=False)
    path = out / 'annotations.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    for row in rows:
        f = db.functions.get_at(int(row['va'], 16))
        assert db.functions.set_comment(f, row['after'], repeatable=True)
        assert db.functions.get_comment(f, repeatable=True) == row['after']
    return dict(annotations=len(rows), output=str(out), saved=False)


def checkpoint(db, output):
    """Read back after save_database succeeded; preserve the annotation record."""
    import ida_loader
    out = Path(output).resolve()
    notes = BATCH/'ida-notes-v2/annotations.json'
    rows = json.loads(notes.read_text(encoding='utf-8'))['rows']
    assert not out.exists() and out.is_relative_to(BATCH)
    for row in rows:
        f = db.functions.get_at(int(row['va'],16))
        assert db.functions.get_comment(f,repeatable=True) == row['after']
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB))
    assert idb.resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64'
    report = dict(status='saved_and_readback_passed',readback_count=len(rows),
                  idb_path=str(idb),idb_sha256=hashlib.sha256(idb.read_bytes()).hexdigest(),
                  notes_path=str(notes),notes_sha256=hashlib.sha256(notes.read_bytes()).hexdigest(),
                  input_sha256=db.sha256,tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return report
