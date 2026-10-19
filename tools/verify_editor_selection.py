"""Independently replay editor selection C results/events/RPC against the SVP.

Never attaches or mutates the host. Checkpoint additionally checks current
ownership, exports, generated catalogue, saved IDA, guards and source snapshots.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments
from generate_thunk_catalogue import render

ROOT=reads.ROOT
BATCH=ROOT/"captures/revalidation-20261018/selection-controller-v1"


def historical_consumers(check, report, artifact, live):
    """Admit the fixed OBJECT/OBJECT -> VOID path, without attaching a host."""
    from verify_track_removal_native import function_tokens
    from verify_model_scalars import compare_scalar_abi
    from verify_attribute_input_admission import current_input_consumers
    frozen=BATCH/'build-source-check-v3/sources'
    build=json.loads((frozen.parent/'report.json').read_bytes())
    check('retained compiled objects',build['status']=='passed' and len(build['objects'])==3)
    for row in build['objects']:
        check('retained compiled member '+Path(row['member']).name,
              row['equal'] and reads.sha(Path(row['member']))==row['built_sha256']==
              row['recompiled_sha256']==reads.sha(frozen.parent/Path(row['member']).name))
    for row in build['manifest']:
        check('frozen source '+row['path'],reads.sha(frozen/row['path'])==row['sha256'])
    check('retained deployed DLL',artifact.is_relative_to(ROOT/'captures') and
          reads.sha(artifact)==live['adapter_sha256'])
    report['evidence'].append(dict(path=str(artifact),sha256=reads.sha(artifact)))
    tokens=lambda s:re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',s)
    def fn(relative,name,old=False):return function_tokens((frozen if old else ROOT)/relative,name)
    def replace_once(items,before,after):
        a,b=tokens(before),tokens(after)
        locations=[i for i in range(len(items)) if items[i:i+len(a)]==a]
        if len(locations)!=1:raise ValueError('Expected one reviewed substitution: '+before)
        i=locations[0];return items[:i]+b+items[i+len(a):]
    relative='sdk/backend/live/sv_live.c';used=set()
    names=('editor_selection_typed','editor_selection_main','editor_selection',
           'sv_editor_set_current_track','sv_editor_set_current_group')
    for name in names:
        current=fn(relative,name);old=fn(relative,name,True)
        if name=='editor_selection_main':
            current=replace_once(current,'!sv_thunk_arity_is_exact(entry,1)','!entry||entry->arity!=1')
        check('unchanged selection '+name,current==old);used.update(old)
        # function_tokens intentionally excludes the return type.
        def signature(root):
            code=without_comments((root/relative).read_text(encoding='utf-8'))
            return tokens(re.search(r'^[^\r\n;{}]*\b'+name+r'\s*\([^;{}]*\)',code,re.M)[0])
        check('selection signature '+name,signature(ROOT)==signature(frozen))
    pattern=r'typedef\s+struct\s*\{[^{}]*\}\s*EditorSelection\s*;'
    check('selection callback aggregate',tokens(re.search(pattern,without_comments((ROOT/relative).read_text()),re.S)[0])==
          tokens(re.search(pattern,without_comments((frozen/relative).read_text()),re.S)[0]))
    for name in names[-2:]:
        pattern=r'\bsv_error_t\s+'+name+r'\([^;]*\);'
        check('public declaration '+name,tokens(re.search(pattern,(ROOT/'sdk/include/sv_sdk.h').read_text())[0])==
              tokens(re.search(pattern,(frozen/'sdk/include/sv_sdk.h').read_text())[0]))
    relative='sdk/backend/live/sv_thunk.c'
    old=fn(relative,'sv_thunk_invoke_object_setter',True)
    method=fn(relative,'sv_thunk_invoke_object_method')
    # Inline only this non-NULL out parameter. Early failures now release a
    # zero local Var; native_release returns OK before any host operation.
    start=method.index('{')+1
    prefix=tokens('if(!out)return SV_ERR_NULL_PTR; *out=(SvThunkVar){0};')
    check('method out initialization',method[start:start+len(prefix)]==prefix)
    core=method[start+len(prefix):-1]
    suffix=tokens('*out=result; return status;')
    check('owned result transfer',core[-len(suffix):]==suffix)
    core=core[:-len(suffix)]
    core=replace_once(core,'{return SV_ERR_INTERNAL;}','return SV_ERR_INTERNAL;')
    boundary=tokens('if(status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)status=SV_ERR_INTERNAL;')
    end=next(i for i in range(len(old)) if old[i:i+len(boundary)]==boundary)
    check('identical borrowed wrapper and invoke core',core==old[old.index('{')+1:end])
    setter=fn(relative,'sv_thunk_invoke_object_setter')
    expected=tokens('sv_thunk_invoke_object_setter(const void* table,void* raw_self,void* raw_argument){ SvThunkVar result={0}; sv_error_t status=sv_thunk_invoke_object_method(table,raw_self,raw_argument,&result);')+old[end:]
    check('setter cleanup composition',setter==expected)
    for name in ('sv_thunk_native_release','sv_thunk_native_operation','sv_thunk_result_kind','sv_thunk_host_code_ptr'):
        check('unchanged result owner '+name,fn(relative,name)==fn(relative,name,True));used.update(fn(relative,name,True))
    # All current thunk consumers/aggregates/ABI have already been separately
    # signed against the compiled attribute helpers; replay that admission.
    admission_out=Path(report['admission_output']);admission_out.mkdir()
    current_input_consumers(ROOT/'captures/revalidation-20261018/note-attributes-v1/pending-native-build-v1',admission_out)
    admission=json.loads((admission_out/'report.json').read_bytes())
    check('current shared thunk admission',admission['status']=='passed_current_native_dictionary_consumers')
    report['shared_thunk_admission']=admission
    # Compare the old implementation too: typed aliases change return types
    # only where the return is discarded. OBJECT inputs never enter String
    # conversion, and closure invocation retains the same three pointer inputs.
    old=fn(relative,'sv_thunk_invoke',True)
    for before,after in (
        ('void(*)(uintptr_t*,const char*)','SvHostUtf8StringCtorFn'),
        ('typedef void*(*sv_thunk_invoke_fn)(void*,SvThunkVar*,void*);',''),
        ('sv_thunk_invoke_fn fn=(sv_thunk_invoke_fn)','SvHostClosureInvokeFn fn=(SvHostClosureInvokeFn)'),
        ('void(*)(uintptr_t*)','SvHostStringReleaseFn')):
        old=replace_once(old,before,after)
    check('old fixed object invocation',old==fn(relative,'sv_thunk_invoke'))
    used.update(fn(relative,'sv_thunk_invoke',True))
    old=fn(relative,'sv_thunk_wrap_at',True)
    old=replace_once(old,'sv_thunk_intern_ptr_id(base)','sv_thunk_intern_id("__ptr__")')
    check('same local wrapper construction',old==fn(relative,'sv_thunk_wrap_at'))
    used.update(old)
    old=fn(relative,'sv_thunk_intern_ptr_id',True)
    for before,after in (
        ('sv_thunk_intern_ptr_id(void* wrapper_base)','sv_thunk_intern_id(const char* name)'),
        ('const char* s="__ptr__"; const char* sp=s; (void)wrapper_base;','const char* sp=name;'),
        ('uintptr_t(*)(void)','SvHostPoolGetFn'),
        ('((void(*)(uintptr_t))*(uintptr_t*)SV_IAT_POOL_LOCK)(pool+SV_POOL_FIELD_LOCK)',
         '(*(SvNativeCriticalSectionFn*)SV_IAT_POOL_LOCK)((LPCRITICAL_SECTION)(pool+SV_POOL_FIELD_LOCK))'),
        ('((void(*)(uintptr_t))SV_VA_POOL_ENTER)(pool)','((SvHostPoolEntryFn)SV_VA_POOL_ENTER)(pool)'),
        ('uintptr_t(*)(uintptr_t*,uintptr_t,const char**)','SvHostIdentifierInternFn'),
        ('((void(*)(uintptr_t))*(uintptr_t*)SV_IAT_POOL_UNLOCK)(pool+SV_POOL_FIELD_LOCK)',
         '(*(SvNativeCriticalSectionFn*)SV_IAT_POOL_UNLOCK)((LPCRITICAL_SECTION)(pool+SV_POOL_FIELD_LOCK))')):
        old=replace_once(old,before,after)
    check('same fixed __ptr__ interning',old==fn(relative,'sv_thunk_intern_id'))
    used.update(fn(relative,'sv_thunk_intern_ptr_id',True))
    for name in ('SvThunkObjectLinks','SvThunkRawWrapper','SvThunkVar','SvThunkClosure','SvThunkContext',
                 'SvThunkEntry','SvThunkHandle'):
        found=[]
        for root in (frozen,ROOT):
            declarations=[]
            for source in (relative,'sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h'):
                code=without_comments((root/source).read_text(encoding='utf-8'))
                declarations += re.findall(r'typedef\s+struct\s*\{[^{}]*\}\s*'+name+r'\s*;',code)
            found.append(declarations)
        check('borrowed wrapper aggregate '+name,len(found[0])==len(found[1])==1 and tokens(found[0][0])==tokens(found[1][0]))
    compare_scalar_abi(frozen,used,lambda label,a,b:check(label,a==b))
    expected='sv_thunk_arity_is_exact(const SvThunkTableEntry* e,int count){return e&&count>=0&&e->arity_min==count&&e->arity_max==count;}'
    check('exact arity semantics',fn('sdk/backend/live/sv_thunk_tables.h','sv_thunk_arity_is_exact')==tokens(expected))
    generated=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text()
    previous=(frozen/'sdk/backend/live/sv_thunk_tables.c').read_text()
    maps={k:json.loads((ROOT/('captures/thunk-'+k+'.json')).read_bytes()) for k in ('tables','arities','returns')}
    check('generated current catalogue',render(maps['tables'],maps['arities'],maps['returns'])==generated)
    for name in ('MainEditorView.setCurrentTrack','MainEditorView.setCurrentGroup'):
        table=maps['tables'][name]
        check('fixed selection catalogue '+name,maps['arities'][name]==1 and
              re.search(r'\{ "'+name+r'", '+table+r'ULL, 1, 1, NULL \}',generated) is not None and
              re.search(r'\{ "'+name+r'", '+table+r'ULL, 1, NULL \}',previous) is not None)
    report['current_sources']=[dict(path=p,sha256=reads.sha(ROOT/p)) for p in
        ('sdk/backend/live/sv_live.c','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_layout.h',
         'sdk/backend/live/sv_thunk_tables.c','sdk/backend/live/sv_thunk_tables.h','sdk/include/sv_sdk.h')]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    parser.add_argument("--content-run",type=Path)
    parser.add_argument("--checkpoint",action="store_true")
    parser.add_argument("--historical",action="store_true",help="Scoped current admission and old raw replay; no host calls")
    parser.add_argument("--artifact",type=Path,help="Retained DLL matching the old deployment")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();run=args.run.resolve();output=args.out.resolve()
    if args.historical and (args.checkpoint or not args.artifact or not args.content_run):parser.error('Historical mode needs --artifact and --content-run, no checkpoint')
    if output.exists() or not output.is_relative_to(ROOT/'captures' if args.historical else BATCH) or not run.is_relative_to(BATCH):raise SystemExit("Use new captures output/existing run")
    output.parent.mkdir(parents=True,exist_ok=True)
    report={"status":"incomplete","checks":[],"evidence":[],"tool_sha256":reads.sha(Path(__file__)),
            "limits":["Actual editor setters/view notifications, not full drag/controller, model CRUD/undo/audio or global UI flush.","Known instrumental activation/focus limitation preserved; stale/detached target coverage only isolated."]}
    (output.with_suffix(".tool.py")).write_bytes(Path(__file__).read_bytes())
    def check(path,condition):report["checks"].append({"path":path,"passed":bool(condition)})
    def load(path):
        path=Path(path);report["evidence"].append({"path":str(path),"sha256":reads.sha(path)})
        return json.loads(path.read_text(encoding="utf-8"))
    def frames(path):
        report["evidence"].append({"path":str(path),"sha256":reads.sha(path)})
        rows=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for i,row in enumerate(rows):
            result=json.loads(row["response"])
            check(f"{path.parent.name}.rpc[{i}]",row["http_status"]==200 and "failure" not in row and result.get("id")==row["request"]["id"] and "error" not in result and "result" in result)
            check(f"{path.parent.name}.wire[{i}]",json.loads(row["request_json"])==row["request"])
        return rows
    try:
        live=load(run/"report.json");owned_path=Path(live["ownership"]["path"]);owned=load(owned_path)
        if args.historical:
            report['admission_output']=str(output.with_suffix('.admission'))
            historical_consumers(check,report,args.artifact.resolve(),live)
        check("bounded live status",live["status"]=="passed_with_official_navigation_limit")
        check("no Frida errors",live["messages"]==[])
        check("original tool version",reads.sha(run/"tool.py")==live["tool_sha256"])
        check("ownership digest",reads.sha(owned_path)==live["ownership"]["sha256"])
        check("owned stable identity",live["before"]==live["after"]==owned["after"] and live["before"]["pid"]==owned["new_pid"] and owned["creation_flags"]=="DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP")
        check("module identity",live["module_identity"]["host"]==live["before"]["path"] and live["module_identity"]["base"]=="0x140000000" and live["module_identity"]["gui"]==live["gui"] and bool(live["gui"]))
        source=ROOT/"Synthesizer V Studio 2 Pro - Sample Project.svp"
        check("original and copy",reads.sha(source)==reads.sha(Path(live["restore"]))==owned["fixture"]["sha256"]==live["source_sha256"])
        fixture=json.loads(source.read_bytes().rstrip(b"\0"));tracks=fixture["tracks"];library={g["uuid"]:g for g in fixture["library"]}
        raw=(ROOT/"captures/synthv-unpacked-fixed.exe").read_bytes()
        for name,entry in live["static_evidence"].items():
            evidence=load(entry["path"]);a,b=int(evidence["va"],16)-0x140000000,int(evidence["end_va"],16)-0x140000000
            check(name+" evidence digest",reads.sha(Path(entry["path"]))==entry["sha256"])
            check(name+" independent flat bytes",bytes.fromhex(evidence["bytes_hex"])==raw[a:b])
        rpc=frames(run/"reads/rpc.jsonl")
        official={kind:[json.loads(r["response"])["result"] for r in rpc if r["request"]["method"]=="bridge.call" and r["request"]["params"]["method"]==kind] for kind in ("getName","getUUID","getTimeOffset")}
        normal=[row for row in live["cases"] if "reject" not in row["request"]]
        rejected=[row for row in live["cases"] if "reject" in row["request"]]
        expected_order=[("group",ti,ri) for ti in reversed(range(len(tracks)-1)) for ri in range(len(tracks[ti]["groups"])+1)]
        expected_order += [("track",ti,0) for ti in range(len(tracks))]+[("group",len(tracks)-1,0)]
        check("complete fixture order",[(r["request"]["kind"],r["request"]["ti"],r["request"]["ri"]) for r in normal]==expected_order)
        check("11 tracks and42 refs",len(tracks)==11 and sum(len(t["groups"])+1 for t in tracks)==42 and len(normal)==53 and len(rejected)==6)
        check("all three official getters",all(len(v)==len(normal) for v in official.values()))
        total_events=0
        for i,row in enumerate(normal):
            request=row["request"];label=request["label"];track=tracks[request["ti"]];after=row["after"]
            check(label+" SDK return",row["rc"]==0 and row["dropped"]==0 and row["workerTid"] not in live["gui"])
            check(label+" root editor",row["editor"]==live["roots"]["editor"])
            check(label+" receiver",row["receiver"]==("0x0" if request["defaultEditor"] else row["editor"]))
            check(label+" target",row["target"]==row["track" if request["kind"]=="track" else "ref"] and row["target"]!="0x0")
            for n,event in enumerate(row["events"]):check(f"{label}.event[{n}]",event["tid"] in live["gui"] and event["phase"]==label)
            body=[e for e in row["events"] if e["kind"]=="body."+request["kind"]]
            check(label+" official body",len(body)==1)
            if len(body)==1:
                body=body[0]
                check(label+" native wrapper inputs",body["argc"]==1 and body["self"]["raw"]==row["editor"] and body["target"]["raw"]==row["target"] and body["self"]["wrapper"]!=body["target"]["wrapper"] and body["self"]["cell"]!=body["target"]["cell"])
            total_events+=len(row["events"])
            if track["mainRef"]["isInstrumental"]:
                check(label+" source instrumental",request["ti"]==10)
                if request["kind"]=="track":check(label+" official no-op",after==row["before"])
                else:
                    previous=next(t for t in tracks if t["name"]==row["before"]["name"])
                    check(label+" official group limit",after["track"]==row["before"]["track"] and after["uuid"]==previous["mainGroup"]["uuid"] and int(after["offset"])==previous["mainRef"]["blickOffset"] and after["ref"]!=row["target"])
            else:
                check(label+" file track",after["track"]==row["track"] and after["name"]==track["name"])
                refs=[track["mainRef"]]+track["groups"]
                possible=[(track["mainGroup"]["uuid"] if ri==0 else library[r["groupID"]]["uuid"],r["blickOffset"]) for ri,r in enumerate(refs)]
                check(label+" file group belongs to track",(after["uuid"],int(after["offset"])) in possible)
                if request["kind"]=="group":check(label+" exact ref/file",after["ref"]==row["target"] and (after["uuid"],int(after["offset"]))==possible[request["ri"]])
            if request["kind"]=="group":
                focus=[e for e in row["events"] if e["kind"]=="focusGroup"]
                check(label+" focus signature",len(focus)==1 and focus[0]["editor"]==row["editor"] and focus[0]["index"]==request["ri"] and focus[0]["flag"]==0)
            docs=[e for e in row["events"] if e["kind"]=="docSelect"]
            if request["kind"]=="track":check(label+" document call",len(docs)==1)
            for event in docs:check(label+" document signature",event["document"]==row["document"] and event["track"]==row["track"] and event["flag"]==0 and event["ref"]=="0x0")
            for event in [e for e in row["events"] if e["kind"]=="editorSelect"]:
                check(label+" editor core signature",event["editor"]==row["editor"] and event["track"]==row["track"] and event["flag"]==0 and event["ref"]=="0x0")
            check(label+" official name",official["getName"][i]==after["name"])
            check(label+" official UUID",official["getUUID"][i]==after["uuid"])
            check(label+" official offset",int(official["getTimeOffset"][i])==int(after["offset"]))
        check("six typed/null cases",[(r["request"]["kind"],r["request"]["reject"]) for r in rejected]==[(k,r) for k in ("track","group") for r in ("null","project","editor")])
        for row in rejected:check(row["request"]["label"],row["rc"]==(-2 if row["request"]["reject"]=="null" else -3) and row["before"]==row["after"] and row["events"]==[])
        check("two documented limitations",[r["label"] for r in live["official_navigation_limits"]]==[r["request"]["label"] for r in normal if tracks[r["request"]["ti"]]["mainRef"]["isInstrumental"]])
        check("two cold setup checks",{c["path"] for c in live["checks"] if c["passed"] and c["path"].startswith("cold env end ")}=={"cold env end 0","cold env end 52"})
        check("restore/survival checks",{"exact survival 10s","restored project","source/copy unchanged","identity stable"}<={c["path"] for c in live["checks"] if c["passed"]})
        check("lifecycle order",[r["request"]["method"] for r in live["calls"]]==["sv_get_project_info","sv_get_project_info","ui.open_project","sv_get_project_info"])
        for i,row in enumerate(live["calls"]):
            frame=json.loads(row["response"])
            check(f"lifecycle[{i}]",row["http_status"]==200 and frame.get("id")==row["request"]["id"] and "error" not in frame and Path(frame["result"]["fileName"]).resolve()==Path(live["restore"]).resolve())
        report.update(C_selection_calls=len(live["cases"]),native_events=total_events,live_rpc_calls=len(rpc),lifecycle_rpc_calls=len(live["calls"]))
        if args.content_run:
            directory=args.content_run.resolve();content=load(directory/"report.json");rows=frames(directory/"rpc.jsonl")
            check("full content identity",content["status"]=="passed" and content["before"]==content["after"]==live["after"] and content["fixture"]["sha256"]==content["fixture_after_sha256"]==live["source_sha256"])
            class Replay(reads.Audit):
                def __init__(self):self.report={"checks":[]};self.index=0;self.require_adapter_match=True
                def save(self):pass
                def request(self,method,params=None):
                    row=rows[self.index];self.index+=1
                    check("content.request."+str(self.index),row["request"]["method"]==method and row["request"]["params"]==(params or {}))
                    return json.loads(row["response"])["result"]
            previous_fixture,previous_snapshot=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE,reads.snapshot=Path(live["restore"]),lambda:content["before"]
                replay=Replay();replay.run(True)
                for c in replay.report["checks"]:check("content."+c["path"],c["passed"])
                check("content frames consumed",replay.index==len(rows));report.update(content_rpc_calls=len(rows),content_comparisons=len(replay.report["checks"]))
            finally:reads.FIXTURE,reads.snapshot=previous_fixture,previous_snapshot
        if args.checkpoint:
            from revalidate_live_readonly import snapshot
            check("current exact process",snapshot()==live["after"])
            check("current adapter files",reads.sha(ROOT/"adapter/dwmapi.dll")==reads.sha(Path(live["module_identity"]["adapter"]))==live["adapter_sha256"]==owned["installed_after_sha256"])
            macro=lambda p:{k:v.strip() for k,v in re.findall(r"^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)",without_comments(p.read_text(encoding="utf-8")),re.M)}
            before=macro(BATCH/"before-v1/sdk/backend/live/sv_layout.h");check("285 ABI macro values unchanged",len(before)==285 and before==macro(ROOT/"sdk/backend/live/sv_layout.h"))
            check("public ABI unchanged",without_comments((ROOT/"sdk/include/sv_sdk.h").read_text(encoding="utf-8")).split()==without_comments((BATCH/"before-v1/sdk/include/sv_sdk.h").read_text(encoding="utf-8")).split())
            maps={k:load(ROOT/("captures/thunk-"+k+".json")) for k in ("tables","arities","returns")}
            old={k:load(BATCH/("before-v1/captures/thunk-"+k+".json")) for k in maps}
            additions={"MainEditorView.setCurrentTrack","MainEditorView.setCurrentGroup"}
            check("only two catalogue additions",all(maps[k].keys()-old[k].keys()==additions for k in ("tables","arities")) and maps["returns"].keys()==old["returns"].keys() and all(maps["arities"][n]==1 for n in additions) and all(maps[k].get(n)==v for k in maps for n,v in old[k].items()))
            check("generated C exact",render(maps["tables"],maps["arities"],maps["returns"])==(ROOT/"sdk/backend/live/sv_thunk_tables.c").read_text(encoding="utf-8"))
            for log,marker in (("sdk-build-v1.log","SDK Build SUCCESS:"),("adapter-build-v1.log","Build SUCCESS:")):check(log,marker in (BATCH/log).read_text(encoding="utf-8",errors="replace"))
            build_path=BATCH/"build-source-check-v3";build=load(build_path/"report.json")
            check("current source matches three built objects",build["status"]=="passed" and len(build["objects"])==3)
            for row in build["objects"]:
                member=Path(row["member"]);recompiled=build_path/member.name
                check("compiled member "+member.name,row["returncode"]==0 and row["equal"] and reads.sha(Path(row["archive"]))==row["archive_sha256"] and member.read_bytes()==recompiled.read_bytes() and reads.sha(member)==row["built_sha256"]==row["recompiled_sha256"])
            for item in build["manifest"]:
                saved=build_path/"sources"/item["path"]
                check("build source "+item["path"],reads.sha(saved)==item["sha256"] and without_comments(saved.read_text(encoding="utf-8")).split()==without_comments((ROOT/item["path"]).read_text(encoding="utf-8")).split())
            notes=load(BATCH/"ida-checkpoint-v1.json");check("saved IDA",notes["status"]=="saved_and_readback_passed" and notes["readback_count"]==14 and reads.sha(Path(notes["idb_path"]))==notes["idb_sha256"] and reads.sha(Path(notes["notes_path"]))==notes["notes_sha256"])
            annotations=load(notes["notes_path"]);check("old annotations preserved",len(annotations["rows"])==14 and all(r["before"] in r["after"] and "selection-controller-v1" in r["after"] for r in annotations["rows"]))
            report["commands"]=[]
            commands=[[sys.executable,"-X","utf8","tools/check_re_free.py","--self-test"],[sys.executable,"-X","utf8","tools/check_re_free.py"],
                      [sys.executable,"-X","utf8","-m","py_compile","tools/probe_editor_selection.py","tools/verify_editor_selection.py","tools/extract_structured_bindings_ida.py","tools/annotate_editor_selection_ida.py","tools/check_editor_build.py"],["git","diff","--check"]]
            for command in commands:
                result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
                report["commands"].append({"args":command,"returncode":result.returncode,"stdout":result.stdout,"stderr":result.stderr});check("command "+" ".join(command),result.returncode==0)
            def exports(path):
                text=subprocess.run(["objdump","-p",str(path)],capture_output=True,text=True,check=True).stdout
                return set(re.findall(r"^\s*\[\s*\d+\]\s+(\w+)\s*$",text,re.M))
            current=exports(ROOT/"adapter/dwmapi.dll");check("exports unchanged",bool(current) and current==exports(BATCH/"deployment-v1/installed-before.dll"))
            destination=output.with_name(output.stem+"-sources");assert not destination.exists()
            sources=["sdk/backend/live/"+n for n in ("sv_layout.h","sv_live.c","sv_thunk.c","sv_internal.h","sv_thunk_tables.c")]
            sources += ["sdk/include/sv_sdk.h","sdk/tests/run_native_regressions.py","sdk/tests/test_editor_selection.c","sdk/tests/test_thunk_object_setter.c","sdk/tests/test_native_offsets.c","sdk/tests/test_layout_semantics.c",
                        "tools/probe_editor_selection.py","tools/verify_editor_selection.py","tools/extract_structured_bindings_ida.py","tools/annotate_editor_selection_ida.py","tools/check_editor_build.py","docs/C_ABI_REVALIDATION.md","docs/REVALIDATION.md","docs/SESSION_STATE.md"]
            manifest=[]
            for relative in sources:
                target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);manifest.append({"path":relative,"sha256":reads.sha(target)})
            (destination/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8");report["sources"]=str(destination)
        report["status"]="passed" if all(c["passed"] for c in report["checks"]) else "failed"
    except Exception as exc:report.update(status="failed",failure=repr(exc));raise
    finally:
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"status":report["status"],"checks":len(report["checks"]),"failures":[c["path"] for c in report["checks"] if not c["passed"]][:12]}))
    return report["status"]!="passed"


if __name__=="__main__":raise SystemExit(main())
