"""Official Lua factory/ownership reference through the verified C eval export.

By default creates detached objects and observes their disposal. The final case asks
the official method to reject a main-group target; it must never enter the
attachment core. --attach checks successful official attachment and C history.
No direct host NativeFunction, model write, input or save.
Always restore the byte-exact owned sample through the verified loader.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import frida
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE,fields=FIELDS,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong modules');
for(const e of Object.values(evidence)){
 const bytes=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(bytes!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const opts={exceptions:'propagate',scheduling:'cooperative'},sig={
 project:['sv_get_current_project','pointer',[]],tracks:['sv_project_get_track_count','int',['pointer']],
 track:['sv_project_get_track','pointer',['pointer','int']],name:['sv_track_get_name','pointer',['pointer']],
 groups:['sv_track_get_num_groups','int',['pointer']],index:['sv_track_get_index','int',['pointer']],
 ref:['sv_track_get_group_ref','pointer',['pointer','int']],target:['sv_group_ref_get_target','pointer',['pointer']],
 groupName:['sv_note_group_get_name','pointer',['pointer']],uuid:['sv_note_group_get_uuid','pointer',['pointer']],
 notes:['sv_note_group_get_num_notes','int',['pointer']],
 time:['sv_group_ref_get_time_offset','int64',['pointer']],pitch:['sv_group_ref_get_pitch_offset','double',['pointer']],
 undo:['sv_project_undo','bool',['pointer']],redo:['sv_project_redo','bool',['pointer']],
 boundary:['sv_project_new_undo_record','int',['pointer']],finish:['sv_session_finish','int',[]],
 dispatch:['sv_run_on_main_thread','bool',['pointer','pointer']],eval:['sv_session_eval','int',['pointer']],
 end:['sv_session_end','int',[]],active:['sv_session_is_active','bool',[]],env:['sv_session_env','pointer',[]]};
if(C_MODE)Object.assign(sig,{createTrack:['sv_track_create','pointer',['pointer']],addTrack:['sv_project_add_track','int',['pointer','pointer']],addMain:['sv_track_add_main_group_ref','int',['pointer']],begin:['sv_session_begin','int',[]]});
const api=Object.fromEntries(Object.entries(sig).map(([k,[n,r,a]])=>[k,new NativeFunction(adapter.getExportByName(n),r,a,opts)]));
let project=null,cTrack=null,phase=null,events=[],dropped=0,factories=[],models=new Map(),trackLifetimes=new Map(),trackedTrackLifetimes=new Map(),request=false,result=null;
function emit(e){if(events.length<4096){const item={tid:Process.getCurrentThreadId(),...e};events.push(item);if(C_MODE)send({native_event:item,phase,sequence:events.length-1});}else dropped++;}
if(C_MODE)for(const [key,name] of [['createTrack','sv_track_create'],['addTrack','sv_project_add_track'],['addMain','sv_track_add_main_group_ref']])Interceptor.attach(adapter.getExportByName(name),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture)emit({kind:'C.'+key+'.enter',...(key==='createTrack'?{name:a[0].isNull()?null:a[0].readUtf8String()}:key==='addTrack'?{project:a[0].toString(),track:a[1].toString()}:{track:a[0].toString()})});},
 onLeave(v){if(this.capture)emit({kind:'C.'+key+'.leave',value:key==='createTrack'?v.toString():v.toInt32()});}
});
function text(p){return p.readPointer().readUtf8String();}
function state(){return {env:api.env().toString(),active:Boolean(api.active())};}
function rawTrack(p){return {raw:p.toString(),name:api.name(p).readUtf8String(),groups:api.groups(p),index:api.index(p),parent:p.add(fields.parent).readPointer().toString()};}
function rawRef(p){return {raw:p.toString(),target:p.add(fields.target).readPointer().toString(),parent:p.add(fields.parent).readPointer().toString()};}
Interceptor.attach(ptr(evidence.factory.va),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture){this.type=text(a[1]);factories.push(this.type);emit({kind:'factory.enter',type:this.type,env:a[0].toString(),argumentTag:a[2].readPointer().toString()});}},
 onLeave(v){if(this.capture){factories.pop();emit({kind:'factory.leave',type:this.type,wrapper:v.toString()});}}
});
Interceptor.attach(ptr(evidence.body.va),{onEnter(a){this.capture=Boolean(phase);if(this.capture){this.out=a[1];emit({kind:'create.enter',argc:a[2].add(16).readS32()});}},onLeave(){if(this.capture)emit({kind:'create.leave',tag:this.out.readPointer().toString(),wrapper:this.out.add(8).readPointer().toString()});}});
Interceptor.attach(ptr(evidence.trackCtor.va),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture){this.raw=a[0];this.factory=factories.at(-1)==='Track';}},
 onLeave(v){if(this.capture){const raw=this.raw.toString(),generation=(trackLifetimes.get(raw)||0)+1;trackLifetimes.set(raw,generation);
  emit({kind:'track.lifecycle.constructed',raw,returned:v.toString(),generation,factory:this.factory});
  if(this.factory){models.set(raw,'Track');trackedTrackLifetimes.set(raw,generation);emit({kind:'track.constructed',generation,returned:v.toString(),...rawTrack(this.raw)});}}}
});
for(const key of ['refCtor','defaultRefCtor'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&factories.at(-1)==='NoteGroupReference';if(this.capture){this.raw=a[0];this.target=key==='refCtor'?a[1].toString():null;this.main=key==='refCtor'?a[2].toInt32()&255:null;}},
 onLeave(v){if(this.capture){models.set(this.raw.toString(),'NoteGroupReference');emit({kind:key+'.constructed',returned:v.toString(),argumentTarget:this.target,isMain:this.main,...rawRef(this.raw)});}}
});
Interceptor.attach(ptr(evidence.handleCtor.va),{
 onEnter(a){this.capture=Boolean(phase)&&models.has(a[1].toString());if(this.capture){this.handle=a[0];this.raw=a[1].toString();}},
 onLeave(v){if(this.capture)emit({kind:'handle.constructed',raw:this.raw,handle:this.handle.toString(),returned:v.toString(),cell:this.handle.add(16).readPointer().toString(),rawInCell:this.handle.add(16).readPointer().readPointer().toString(),strong:this.handle.add(24).readPointer().add(8).readS32(),weakOwnerStrong:this.handle.add(40).readPointer().add(8).readS32()});}
});
Interceptor.attach(ptr(evidence.handleDtor.va),{
 onEnter(a){this.capture=false;if(!phase)return;const cell=a[0].add(16).readPointer();if(cell.isNull())return;const raw=cell.readPointer().toString();if(!models.has(raw))return;
  this.capture=true;this.raw=raw;emit({kind:'handle.release.enter',raw,handle:a[0].toString(),strong:a[0].add(24).readPointer().add(8).readS32(),weakOwnerStrong:a[0].add(40).readPointer().add(8).readS32()});},
 onLeave(){if(this.capture)emit({kind:'handle.release.leave',raw:this.raw});}
});
for(const [key,type] of [['trackDtor','Track'],['refDtor','NoteGroupReference']])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&models.get(a[0].toString())===type;if(this.capture){this.raw=a[0].toString();this.lifetime=type==='Track'?{generation:trackLifetimes.get(this.raw),trackedGeneration:trackedTrackLifetimes.get(this.raw)}:{};emit({kind:'model.delete.enter',raw:this.raw,type,flags:a[1].toInt32()&255,...this.lifetime});}},
 onLeave(){if(this.capture)emit({kind:'model.delete.leave',raw:this.raw,type,...this.lifetime});}
});
for(const key of ['addRefBody','addRefCore','addTrackBody','addTrackCore'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);if(!this.capture)return;this.core=key.endsWith('Core');this.receiver=a[0].toString();this.out=a[1];
  emit({kind:key+'.enter',receiver:this.receiver,...(this.core?{object:a[1].readPointer().toString(),insertion:a[2].toInt32(),undo:a[3].toInt32()&255}:{})});},
 onLeave(v){if(this.capture)emit({kind:key+'.leave',receiver:this.receiver,...(this.core?{value:v.toInt32(),holder:this.out.readPointer().toString()}:{tag:this.out.readPointer().toString(),value:this.out.add(8).readS32()})});}
});
function fullTrack(t){
 const r=api.ref(t,0),g=api.target(r);if(t.isNull()||r.isNull()||g.isNull())throw Error('Missing model');
  const refs=[];for(let j=0;j<api.groups(t);j++){const ref=api.ref(t,j),target=api.target(ref);refs.push({raw:ref.toString(),target:target.toString(),uuid:api.uuid(target).readUtf8String(),time:api.time(ref).toString(),pitch:api.pitch(ref)});}
 return {...rawTrack(t),main:r.toString(),mainGroup:g.toString(),mainParent:g.add(fields.parent).readPointer().toString(),mainUUID:api.uuid(g).readUtf8String(),mainNotes:api.notes(g),refs};
}
function read(){
 if(!gui.includes(Process.getCurrentThreadId()))throw Error('Read outside GUI');if(project===null)project=api.project();
 const count=api.tracks(project);if(count<1||count>64)throw Error('Unexpected track count');const tracks=[];
 for(let i=0;i<count;i++)tracks.push(fullTrack(api.track(project,i)));
 return {tid:Process.getCurrentThreadId(),project:project.toString(),tracks,session:state(),held:cTrack&&!cTrack.isNull()?fullTrack(cTrack):null};
}
const callback=new NativeCallback(function(){request=false;try{result=read();}catch(e){result={failure:String(e)};}},'void',[]);
function readMain(){request=true;result=null;if(!api.dispatch(callback,ptr(0))||request||!result||result.failure)throw Error('Read dispatch failed '+JSON.stringify(result));return result;}
rpc.exports={identity(){return {gui,host:host.path,adapter:adapter.path};},reset(){models.clear();},remoteBefore(label){const before=readMain();phase=label;events=[];dropped=0;return {before,worker:Process.getCurrentThreadId()};},remoteAfter(reload){phase=null;if(reload){cTrack=null;project=null;}return {after:readMain(),events,dropped};},step(r){
 const before=readMain(),worker=Process.getCurrentThreadId();phase=r.label;events=[];dropped=0;let status;
 try{if(r.action==='create'){const source=r.name===null?ptr(0):Memory.allocUtf8String(r.name);cTrack=api.createTrack(source);status=cTrack.toString();if(!source.isNull())source.writeU8(0);}
 else if(r.action==='add'){const target=r.argument==='null'?ptr(0):r.argument==='project'?project:r.argument==='attached'?api.track(project,0):cTrack||ptr(0);status=api.addTrack(r.projectNull?ptr(0):project,target);}
 else if(r.action==='main'){status=api.addMain(r.argument==='null'?ptr(0):r.argument==='project'?project:r.argument==='attached'?api.track(project,0):cTrack||ptr(0));}
 else if(r.action==='read')status=0;
 else if(r.action==='eval'||r.action==='officialCreate'||r.action==='evalError'){if(r.action==='evalError')cTrack=null;const source=Memory.allocUtf8String(r.source);status=api.eval(source);if(r.action==='officialCreate'){const made=events.filter(e=>e.kind==='track.constructed');if(made.length!==1)throw Error('Expected one official Track');cTrack=ptr(made[0].raw);}}
 else if(['undo','redo','boundary'].includes(r.action)){if(r.action==='undo')cTrack=null;status=api[r.action](project);}
 else if(['end','finish','begin'].includes(r.action)){if(r.action==='end')cTrack=null;status=api[r.action]();}else throw Error('Unknown action');}
 finally{phase=null;}
 return {request:r,worker,status,before,after:readMain(),events,dropped};
}};
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--attach', action='store_true', help='Official successful attachment/ownership-transfer/history reference; skips detached-only cases')
    parser.add_argument('--detached-main', action='store_true', help='Official detached Track main-reference addition then Project.addTrack rejection')
    parser.add_argument('--c-sdk', action='store_true', help='Actual public C Track creation, ownership, attachment and main-reference boundaries')
    args = parser.parse_args()
    if sum((args.attach, args.detached_main, args.c_sdk)) > 1:
        parser.error('Choose one reference mode')
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):
        raise SystemExit('Use NEW output below creation batch')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    reads.RPC_READS |= {'ui.open_project'}
    audit = Audit(out)
    report, must = audit.report, audit.must
    report.update(steps=[], cases=[], attachment=args.attach, detached_main=args.detached_main, c_sdk=args.c_sdk, limits=['Each report identifies official reference versus actual C creation calls; neither is universal ABI coverage.',
                                           'One current project with sample library target; no arbitrary clone/detached history, reorder or pointer-generation proof.'])
    process = session = script = restore = None
    messages = []
    need_restore = False
    try:
        before = snapshot()
        owned_path = args.owned_report.resolve()
        owned = json.loads(owned_path.read_text(encoding='utf-8'))
        must('ownership', owned_path.is_relative_to(ROOT / 'captures') and before == owned['after'] and args.pid == owned['new_pid'] and owned['status'] == 'deployed_and_open_readback_passed'
             and owned['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP', True)
        process, restore = Process(args.pid), Path(owned['fixture']['copy']).resolve()
        must('exact source/copy', reads.sha(reads.FIXTURE) == owned['fixture']['sha256'] == reads.sha(restore), True)
        must('DLL identity', reads.sha(ROOT / 'adapter/dwmapi.dll') == reads.sha(process.path.with_name('dwmapi.dll')) == owned['installed_after_sha256'], True)
        reads.FIXTURE = restore
        audit.run(False)
        report.update(ownership=str(owned_path), ownership_sha256=reads.sha(owned_path), gui=window_threads(args.pid))
        source = json.loads(restore.read_bytes().rstrip(b'\0'))
        # Independent file oracle for this strict-before-all sample case. The
        # native comparator uses range begin/duration, not blickOffset. Ties
        # and arbitrary sorted-array insertion are intentionally not claimed.
        starts = [r['blickAbsoluteBegin'] for r in source['tracks'][0]['groups']]
        must('sample new range begin strictly before extras', bool(starts) and all(s > 0 for s in starts), True)
        ref_c_index = 1
        paths = {k: BATCH / p for k, p in {
            'factory': 'factory-dispatch-static-v1/factory_dispatch.json', 'body': 'factory-static-v1/factory_body.json',
            'trackCtor': 'constructors-static-v1/track_ctor.json', 'refCtor': 'factory-static-v1/ref_ctor.json',
            'defaultRefCtor': 'constructors-static-v1/ref_default_ctor.json', 'handleCtor': 'handles-static-v1/owning_handle_ctor.json',
            'handleDtor': 'handles-static-v4/handle_base_dtor.json', 'trackDtor': 'destructors-static-v1/track_scalar_dtor.json',
            'refDtor': 'destructors-static-v1/ref_scalar_dtor.json', 'addRefBody': 'entry-static-v1/track_add_ref_body.json',
            'addRefCore': 'factory-static-v1/track_add_ref_core.json', 'addTrackBody': 'entry-static-v1/project_add_track_body.json',
            'addTrackCore': 'factory-static-v1/project_add_track_core.json',
            'refSort': 'sorted-ref-static-v1/ref_insert_sorted.json',
            'refSearch': 'sorted-ref-static-v2/ref_insertion_search.json',
            'refCompare': 'sorted-ref-static-v3/ref_compare.json',
            'refBegin': 'sorted-ref-static-v4/ref_sort_key1.json',
            'refDuration': 'sorted-ref-static-v4/ref_sort_key2.json',
            'refEnd': 'sorted-ref-static-v5/ref_effective_end.json',
            'mainRefInvoker': 'c-getters-static-v1/getMainRef.json',
            'targetInvoker': 'c-getters-static-v1/getTarget.json',
            'libraryCountInvoker': 'c-getters-static-v1/libraryCount.json',
            'libraryGroupInvoker': 'c-getters-static-v1/libraryGroup.json',
            'mainRefBody': 'c-getters-static-v2/mainRefBody.json',
            'targetBody': 'c-getters-static-v2/targetBody.json',
            'libraryCountBody': 'c-getters-static-v2/libraryCountBody.json',
            'libraryGroupBody': 'c-getters-static-v2/libraryGroupBody.json'}.items()}
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        must('fixed input identity', reads.sha(ROOT / 'captures/synthv-unpacked-fixed.exe'), 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        evidence, report['static_evidence'] = {}, {}
        for key, path in paths.items():
            row = json.loads(path.read_text(encoding='utf-8'))
            lo, hi = int(row['va'], 16) - 0x140000000, int(row['end_va'], 16) - 0x140000000
            must('input bytes ' + key, row['bytes_hex'], image[lo:hi].hex())
            evidence[key] = {'va': row['va'], 'end': row['end_va'], 'hex': row['bytes_hex']}
            report['static_evidence'][key] = {'path': str(path), 'sha256': reads.sha(path)}
        header = (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        fields = {k: int(re.search(r'^#define[ \t]+' + n + r'[ \t]+(0x[0-9a-fA-F]+)', header, re.M)[1], 16) for k, n in {
            'parent': 'SV_NESTED_FIELD_INDEX_PROVIDER', 'target': 'SV_REF_FIELD_GROUP'}.items()}
        report['fields'] = fields
        js = JS
        for key, value in [('EVIDENCE', evidence), ('FIELDS', fields), ('GUI', report['gui']), ('ADAPTER', str(process.path.with_name('dwmapi.dll'))), ('C_MODE', args.c_sdk)]:
            js = js.replace(key, json.dumps(value))
        (out / 'probe.js').write_text(js, encoding='utf-8')
        session = frida.attach(args.pid)
        script = session.create_script(js)
        event_log = (out / 'native-events.jsonl').open('x', encoding='utf-8')
        def message(m, data):
            if m.get('type') == 'send' and isinstance(m.get('payload'), dict) and 'native_event' in m['payload']:
                event_log.write(json.dumps(m['payload'], ensure_ascii=False) + '\n')
                event_log.flush()
            else:
                messages.append(m)
        script.on('message', message)
        script.load()
        report['module_identity'] = script.exports_sync.identity()

        def stable(label, state):
            must(label + ' track count', len(state['tracks']), len(source['tracks']))
            for i, (actual, track) in enumerate(zip(state['tracks'], source['tracks'])):
                prefix = label + str(i)
                must(prefix + ' saved fields', [actual['name'], actual['groups'], actual['index'], actual['mainUUID'], actual['mainNotes']],
                     [track.get('name', ''), 1 + len(track['groups']), i, track['mainGroup']['uuid'], len(track['mainGroup']['notes'])])
                must(prefix + ' parent ownership', [actual['parent'], actual['mainParent']], [state['project'], actual['raw']])
                expected_refs = [{'uuid': track['mainGroup']['uuid'], 'time': str(track['mainRef'].get('blickOffset', 0)), 'pitch': track['mainRef'].get('pitchOffset', 0)}]
                expected_refs += [{'uuid': ref['groupID'], 'time': str(ref.get('blickOffset', 0)), 'pitch': ref.get('pitchOffset', 0)} for ref in track['groups']]
                must(prefix + ' refs from file', [{k: r[k] for k in ('uuid', 'time', 'pitch')} for r in actual['refs']], expected_refs)

        def step(action, label, **extra):
            row = script.exports_sync.step({'action': action, 'label': label, **extra})
            report['steps'].append(row)
            audit.save()
            must(label + ' GUI events', row['worker'] not in report['gui'] and row['dropped'] == 0 and all(e['tid'] in report['gui'] for e in row['events']), True)
            stable(label + ' before', row['before'])
            stable(label + ' after', row['after'])
            return row

        need_restore = True
        must('initial reset', step('end', 'initial reset')['status'], 0)
        track_checks = 'assert(t:getName()==""); assert(t:getNumGroups()==1); local g=t:getGroupReference(1):getTarget(); assert(g:getName()=="main"); assert(g:getNumNotes()==0)'
        tests = [
            ('track-one', 'local t=SV:create("Track"); ' + track_checks, 0, 'Track'),
            ('track-two', 'local t=SV:create("Track",nil); ' + track_checks, 0, 'Track'),
            ('ref-default', 'local r=SV:create("NoteGroupReference"); assert(r~=nil)', 0, 'NoteGroupReference'),
            ('ref-library', 'local g=SV:getProject():getNoteGroup(1); local r=SV:create("NoteGroupReference",g); assert(r:getTarget():getUUID()==g:getUUID())', 0, 'NoteGroupReference'),
            ('reject-main-target', 'local t=SV:getProject():getTrack(1); local g=t:getGroupReference(1):getTarget(); local r=SV:create("NoteGroupReference",g); t:addGroupReference(r)', -99, 'NoteGroupReference')]
        for label, lua, status, model_type in ([] if args.attach or args.detached_main or args.c_sdk else tests):
            script.exports_sync.reset()
            row = step('eval', label, source=lua)
            must(label + ' C eval result', row['status'], status)
            end = step('end', label + ' end')
            must(label + ' end result', end['status'], 0)
            events = row['events'] + end['events']
            ctors = [e for e in events if e['kind'] == 'track.constructed'] if model_type == 'Track' else [e for e in events if e['kind'] in ('refCtor.constructed', 'defaultRefCtor.constructed')]
            must(label + ' one primary construction', len(ctors), 1)
            made = ctors[0]
            must(label + ' ctor returns this', made['raw'], made['returned'])
            if model_type == 'Track':
                must(label + ' detached C defaults', [made['name'], made['groups'], made['index'], made['parent']], ['', 1, -1, '0x0'])
            else:
                must(label + ' detached ref parent', made['parent'], '0x0')
                if label == 'ref-default':
                    must(label + ' no target', made['target'], '0x0')
                else:
                    must(label + ' target argument', made['target'], made['argumentTarget'])
            deletes = [e for e in events if e['kind'] == 'model.delete.enter' and e['raw'] == made['raw']]
            must(label + ' exactly one native disposal', [len(deletes), deletes[0]['flags'] if deletes else None], [1, 1])
            must(label + ' native destructor returned', sum(e['kind'] == 'model.delete.leave' and e['raw'] == made['raw'] for e in events), 1)
            must(label + ' no attach core', [e for e in events if e['kind'] in ('addRefCore.enter', 'addTrackCore.enter')], [])
            if label == 'reject-main-target':
                must(label + ' official BODY reached', sum(e['kind'] == 'addRefBody.enter' for e in events), 1)
            report['cases'].append({'label': label, 'source': lua, 'status': status, 'type': model_type, 'raw': made['raw']})
            audit.save()
        if args.c_sdk:
            from probe_track_creation_cases import run
            helper = ROOT / 'tools/probe_track_creation_cases.py'
            (out / 'c_cases.py').write_bytes(helper.read_bytes())
            report['c_cases_sha256'] = reads.sha(helper)
            run(script, audit, source, stable, restore)
        if args.detached_main:
            script.exports_sync.reset()
            lua = ('local p=SV:getProject(); local t=SV:create("Track"); '
                   'local g=t:getGroupReference(1):getTarget(); '
                   'local r=SV:create("NoteGroupReference",g); '
                   'assert(t:addGroupReference(r)==2); assert(t:getNumGroups()==2); p:addTrack(t)')
            row = step('eval', 'detached-main', source=lua)
            must('project rejects nonlibrary extra target', row['status'], -99)
            end = step('end', 'detached-main end')
            must('detached-main end result', end['status'], 0)
            events = row['events'] + end['events']
            tracks = [e for e in events if e['kind'] == 'track.constructed']
            refs = [e for e in events if e['kind'] == 'refCtor.constructed']
            must('one detached Track and Ref', [len(tracks), len(refs)], [1, 1])
            track_raw, ref_raw = tracks[0]['raw'], refs[0]['raw']
            enters = [e for e in events if e['kind'] == 'addRefCore.enter' and e['receiver'] == track_raw]
            leaves = [e for e in events if e['kind'] == 'addRefCore.leave' and e['receiver'] == track_raw]
            must('one detached addRef core', [len(enters), len(leaves)], [1, 1])
            must('detached addRef transfer', [enters[0]['object'], enters[0]['insertion'], enters[0]['undo'], leaves[0]['holder'], leaves[0]['value']], [ref_raw, 0, 1, '0x0', 1])
            must('project validation BODY reached', sum(e['kind'] == 'addTrackBody.enter' for e in events), 1)
            must('project attachment core never reached', [e for e in events if e['kind'] == 'addTrackCore.enter'], [])
            for raw in (track_raw, ref_raw):
                must('detached tree deleted once ' + raw, sum(e['kind'] == 'model.delete.enter' and e['raw'] == raw for e in events), 1)
            report['cases'].append({'label': 'detached-main', 'source': lua, 'track': track_raw, 'ref': ref_raw})
        if args.attach:
            def changed_step(action, label, expected_state, **extra):
                row = script.exports_sync.step({'action': action, 'label': label, **extra})
                row['expected_state'] = expected_state
                report['steps'].append(row)
                audit.save()
                must(label + ' GUI events', row['worker'] not in report['gui'] and row['dropped'] == 0 and all(e['tid'] in report['gui'] for e in row['events']), True)
                after = row['after']
                if expected_state == 'baseline':
                    stable(label, after)
                elif expected_state == 'ref-added':
                    wanted = source['library'][0]['uuid']
                    actual = after['tracks'][0]
                    clone = json.loads(json.dumps(after))
                    clone['tracks'][0]['groups'] -= 1
                    inserted = clone['tracks'][0]['refs'].pop(ref_c_index)
                    stable(label + ' unchanged original', clone)
                    must(label + ' sorted new ref', [inserted['uuid'], inserted['time'], inserted['pitch']], [wanted, '0', 0])
                    must(label + ' distinct ref', inserted['raw'] not in [r['raw'] for j, r in enumerate(actual['refs']) if j != ref_c_index], True)
                elif expected_state == 'track-added':
                    clone = json.loads(json.dumps(after))
                    added = clone['tracks'].pop()
                    stable(label + ' unchanged original', clone)
                    must(label + ' new track fields', [added['name'], added['index'], added['groups'], added['mainNotes'], added['parent'], added['mainParent']],
                         ['ABI factory reference 🎵', len(source['tracks']), 1, 0, after['project'], added['raw']])
                    must(label + ' generated main UUID', bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', added['mainUUID'])) and added['mainUUID'] not in [t['mainGroup']['uuid'] for t in source['tracks']], True)
                else:
                    raise ValueError(expected_state)
                return row
            for domain in ('ref', 'track'):
                script.exports_sync.reset()
                boundary = changed_step('boundary', domain + ' boundary', 'baseline')
                must(domain + ' boundary result', boundary['status'], 0)
                if domain == 'ref':
                    expected_index = ref_c_index + 1
                    lua = ('local p=SV:getProject(); local t=p:getTrack(1); local g=p:getNoteGroup(1); '
                           'assert(g:getUUID()==' + json.dumps(source['library'][0]['uuid']) + '); '
                           'local r=SV:create("NoteGroupReference",g); local i=t:addGroupReference(r); assert(i==' + str(expected_index) + '); assert(t:getNumGroups()==' + str(2 + len(source['tracks'][0]['groups'])) + ')')
                else:
                    expected_index = len(source['tracks']) + 1
                    lua = ('local p=SV:getProject(); local t=SV:create("Track"); t:setName("ABI factory reference 🎵"); '
                           'local i=p:addTrack(t); assert(i==' + str(expected_index) + '); assert(p:getNumTracks()==' + str(expected_index) + ')')
                state_name = domain + '-added'
                row = changed_step('eval', domain + ' attach', state_name, source=lua)
                must(domain + ' eval result', row['status'], 0)
                created = [e for e in row['events'] if e['kind'] == ('track.constructed' if domain == 'track' else 'refCtor.constructed')]
                must(domain + ' one new object', len(created), 1)
                raw = created[0]['raw']
                primary = row['before']['project'] if domain == 'track' else row['before']['tracks'][0]['raw']
                core = 'addTrackCore' if domain == 'track' else 'addRefCore'
                enters = [e for e in row['events'] if e['kind'] == core + '.enter' and e['receiver'] == primary]
                leaves = [e for e in row['events'] if e['kind'] == core + '.leave' and e['receiver'] == primary]
                must(domain + ' primary ownership transfer', [len(enters), len(leaves)], [1, 1])
                must(domain + ' core exact args/result', [enters[0]['object'], enters[0]['insertion'], enters[0]['undo'], leaves[0]['holder'], leaves[0]['value']],
                     [raw, -1 if domain == 'track' else 0, 1, '0x0', expected_index - 1])
                end = changed_step('end', domain + ' env end', state_name)
                must(domain + ' end result', end['status'], 0)
                must(domain + ' owner survives wrapper disposal', [e for e in end['events'] if e['kind'] == 'model.delete.enter' and e['raw'] == raw], [])
                for operation, target in [('undo', 'baseline'), ('redo', state_name), ('undo', 'baseline')]:
                    history = changed_step(operation, domain + ' ' + operation, target)
                    must(domain + ' ' + operation + ' result', history['status'], True)
                report['cases'].append({'label': domain + '-attachment', 'source': lua, 'raw': raw, 'official_index': expected_index})
                audit.save()
        must('no instrumentation errors', messages, [])
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        if script:
            try:
                script.unload()
            except frida.InvalidOperationError as exc:
                report['script_unload_failure'] = repr(exc)
        if session:
            try:
                session.detach()
            except frida.InvalidOperationError as exc:
                report['session_detach_failure'] = repr(exc)
        alive, exit_code = process.state() if process else (False, None)
        if process:
            report['host_after_probe'] = {'alive': alive, 'exit_code': exit_code}
        if need_restore and alive:
            try:
                must('restore same owner', snapshot(), report['before'])
                must('restore owned path', str(Path(audit.request('sv_get_project_info')['fileName']).resolve()), str(restore))
                audit.request('ui.open_project', {'path': restore.as_posix()})
                must('restored path', str(Path(audit.request('sv_get_project_info')['fileName']).resolve()), str(restore))
            except Exception as exc:
                report.update(status='restore_failed', restore_failure=repr(exc))
        elif need_restore:
            report.update(status='host_exited_restore_unavailable', restore_failure='Exact process handle is signaled; no live project can be restored.')
        if process and alive:
            alive, code = process.state(10000)
            if not alive:
                report.update(status='host_exited_restore_unavailable', host_after_probe={'alive': alive, 'exit_code': code})
            else:
                must('survival 10s', [alive, code], [True, None])
        if process:
            process.close()
        try:
            report['after'] = snapshot()
        except Exception as exc:
            report['after_identity_failure'] = repr(exc)
        report['messages'] = messages
        if 'before' in report and 'after' in report:
            must('identity unchanged', report['after'], report['before'])
        if restore:
            must('source/copy unchanged', [reads.sha(restore), reads.sha(ROOT / 'Synthesizer V Studio 2 Pro - Sample Project.svp')], [owned['fixture']['sha256']] * 2)
        if report['status'] == 'checks_passed_cleanup_pending':
            report['status'] = 'passed'
        audit.save()
        audit.log.close()
        if 'event_log' in locals():
            event_log.close()
    print(json.dumps({'status': report['status'], 'steps': len(report['steps']), 'checks': len(report['checks']), 'calls': report['calls']}), flush=True)


if __name__ == '__main__':
    main()
