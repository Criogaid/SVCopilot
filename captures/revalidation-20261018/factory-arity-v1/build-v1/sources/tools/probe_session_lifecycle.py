"""Observe SDK environment reconstruction and optional direct C lifecycle/eval.

No model setter or direct host NativeFunction. Failed eval must release its
environment after returning from the source slot, as the official runner does.
Each target identity/DLL/fixture is checked before requesting replacement.
"""
import argparse
import json
from pathlib import Path
import sys
import frida
import revalidate_sample_reads as reads
from probe_model_text_reads import Audit
from probe_var_lifetimes import window_threads
from revalidate_live_readonly import snapshot
from probe_root_reads import file_reference_ends

ROOT,sha=reads.ROOT,reads.sha
sys.path.insert(0,str(ROOT/'sdk/tests'))
from test_bridge_live import Process

JS=r"""
const evidence=EVIDENCE,fields=FIELDS,gui=GUI;
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!adapter)throw Error('Wrong adapter');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(b=>b.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const env=new NativeFunction(adapter.getExportByName('sv_session_env'),'pointer',[],{exceptions:'propagate',scheduling:'cooperative'});
function inside(p){return p.compare(adapter.base)>=0&&p.compare(adapter.base.add(adapter.size))<0;}
function state(p){return p.isNull()?null:{env:p.toString(),vtable:p.readPointer().toString(),document:p.add(fields.document).readPointer().toString(),observer:p.add(fields.observer).readPointer().toString(),lua:p.add(0x80).readPointer().toString(),finished:p.add(0x90).readU8()};}
let armed=false,events=[],dropped=0,constructing=null,deleting=new Set();
function emit(e){if(events.length<128)events.push({...e,tid:Process.getCurrentThreadId()});else dropped++;}
Interceptor.attach(ptr(evidence.luaCtor.va),{
 onEnter(args){this.active=armed&&inside(this.returnAddress);if(this.active){this.env=ptr(args[0].toString());constructing=this.env.toString();emit({kind:'ctor.enter',env:constructing});}},
 onLeave(result){if(this.active){emit({kind:'ctor.leave',result:result.toString(),state:state(this.env)});constructing=null;}}
});
Interceptor.attach(ptr(evidence.baseCtor.va),{
 onEnter(args){this.active=armed&&constructing===args[0].toString();if(this.active)this.env=ptr(args[0].toString());},
 onLeave(){if(this.active)emit({kind:'baseCtor.leave',env:this.env.toString(),document:this.env.add(fields.document).readPointer().toString(),observer:this.env.add(fields.observer).readPointer().toString()});}
});
Interceptor.attach(ptr(evidence.luaRelease.va),{
 onEnter(args){this.active=armed&&inside(this.returnAddress);if(this.active){this.env=args[0].toString();deleting.add(this.env);emit({kind:'release.enter',env:this.env,flags:args[1].toUInt32(),state:state(args[0])});}},
 onLeave(){if(this.active){emit({kind:'release.leave',env:this.env});deleting.delete(this.env);}}
});
Interceptor.attach(ptr(evidence.luaDtor.va),{onEnter(args){if(armed&&deleting.has(args[0].toString()))emit({kind:'dtor.enter',env:args[0].toString()});}});
Interceptor.attach(ptr(evidence.finish.va),{
 onEnter(args){this.active=armed&&(inside(this.returnAddress)||args[0].equals(env()));if(this.active){this.env=ptr(args[0].toString());const observer=this.env.add(fields.observer).readPointer();emit({kind:'finish.enter',state:state(this.env),callback:observer.isNull()?null:observer.readPointer().add(8).readPointer().toString()});}},
 onLeave(){if(this.active)emit({kind:'finish.leave',state:state(this.env)});}
});
Interceptor.attach(adapter.getExportByName('sv_session_begin'),{onLeave(result){if(armed)emit({kind:'SDK.begin.leave',status:result.toInt32(),state:state(env())});}});
rpc.exports={identity(){return {adapter:adapter.path,gui};},arm(){armed=true;events=[];dropped=0;},take(){armed=false;return {events,dropped,state:state(env())};}};
"""

FIXED_JS=r"""
const sessionApi=Object.fromEntries(['begin','finish','end','wire','eval','document','is_active','commit_count'].map(name=>[name,new NativeFunction(adapter.getExportByName('sv_session_'+name),name==='document'?'pointer':name==='is_active'?'bool':'int',name==='eval'?['pointer']:[],{exceptions:'propagate',scheduling:'cooperative'})]));
const dispatchHooks=new Set();let performing=false;
Interceptor.attach(adapter.getExportByName('sv_run_on_main_thread'),{onEnter(args){
 if(!performing||!armed||!inside(this.returnAddress)||!inside(args[0]))return;
 const target=ptr(args[0].toString());if(dispatchHooks.has(target.toString()))return;dispatchHooks.add(target.toString());
 Interceptor.attach(target,{onEnter(){if(performing&&armed)emit({kind:'dispatch.callback',callback:target.toString()});}});
}});
function observerInfo(){const p=env();if(p.isNull())return [];const observer=p.add(fields.observer).readPointer();if(observer.isNull())return [];
 const vt=observer.readPointer();return ['release','finish','runtime','compile','invocation'].map((name,i)=>{
  const target=vt.add(i*8).readPointer();if(!inside(target))throw Error('Callback outside adapter');
  return {slot:i,name,target:target.toString(),bytes:Array.from(new Uint8Array(target.readByteArray(16))).map(b=>b.toString(16).padStart(2,'0')).join('')};
 });
}
// Observe verified native indirect-call sites; SDK no-op callbacks may be too
// short for an interceptor, and the compiler may merge equal error bodies.
for(const site of CALLBACK_SITES)Interceptor.attach(ptr(site.va),{onEnter(args){
 const receiver=this.context[site.env_register];if(!armed||!performing||!receiver.equals(env()))return;
 const observer=receiver.add(fields.observer).readPointer();if(observer.isNull())return;
 const target=observer.readPointer().add(site.slot*8).readPointer();if(!inside(target))throw Error('Callback target outside adapter');
 const argument=this.context.rsp.add(site.argument_offset);
 const row={kind:'observer.'+site.kind,site:site.va,callSite:site.call_va,slot:site.slot,target:target.toString(),observer:observer.toString(),env:receiver.toString(),argument:argument.toString()};
 if(site.kind!=='invocation'){try{row.message=argument.readPointer().readUtf8String();}catch(e){row.messageError=String(e);}}
 emit(row);
}});
// Layout independently derived from setTop E56E80 and resume E56F90;
// comparing relative frame height distinguishes relocation from retained frames.
function luaStack(p){
 const L=p.add(0x80).readPointer(),top=L.add(0x10).readPointer(),ci=L.add(0x20).readPointer(),cell=ci.readPointer();
 return {L:L.toString(),top:top.toString(),ci:ci.toString(),functionCell:cell.toString(),height:top.sub(cell).toInt32()/16-1,status:L.add(10).readU8(),baseFrame:ci.equals(L.add(0x60))};
}
Interceptor.attach(ptr(evidence.sourceSlot.va),{
 onEnter(args){this.active=armed&&args[0].equals(env());if(this.active){this.env=ptr(args[0].toString());emit({kind:'source.enter',env:this.env.toString(),source:args[1].readPointer().readUtf8String(),stack:luaStack(this.env)});}},
 onLeave(){if(this.active)emit({kind:'source.leave',env:this.env.toString(),stack:luaStack(this.env)});}
});
Interceptor.attach(ptr(evidence.sourceHelper.va),{
 onEnter(args){this.active=armed&&args[0].equals(env());if(this.active)this.out=ptr(args[2].toString());},
 onLeave(result){if(this.active)emit({kind:'sourceHelper.leave',success:(result.toInt32()&255)!==0,resultCount:this.out.readS32()});}
});
function sessionStatus(){return {active:Boolean(sessionApi.is_active()),commits:sessionApi.commit_count(),state:state(env())};}
rpc.exports={...rpc.exports,identity(){return {adapter:adapter.path,gui,observerSlots:observerInfo()};},perform(operation,source){
 events=[];dropped=0;observerInfo();const before=sessionStatus();armed=true;performing=true;let result;
 try{
  if(operation==='eval'||operation==='eval_invalid_utf8'||operation==='eval_null'){
   let text=ptr(0);if(operation==='eval_invalid_utf8'){text=Memory.alloc(3);text.writeByteArray([0xc0,0xaf,0]);}
   else if(operation!=='eval_null')text=Memory.allocUtf8String(source);
   result=sessionApi.eval(text);
  }else result=sessionApi[operation]();
 }finally{armed=false;performing=false;}
 const after=sessionStatus();observerInfo();return {operation,source,before,after,result:operation==='document'?result.toString():result,events,dropped,tid:Process.getCurrentThreadId()};
}};
"""

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fixed',action='store_true',help='Also call actual lifecycle/source C exports from a worker after the fix')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW captures output')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,fixed=args.fixed,cases=[],operations=[],limits=['Two warm-process SDK environment reconstructions, not host startup or all observer/error behavior.','Source cases only with --fixed; no model mutations, undo or universal UI refresh proof.'])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes());(out/'revalidate_sample_reads.py').write_bytes(Path(reads.__file__).read_bytes())
    reads.RPC_READS|={'ui.open_project'};process=session=script=None;messages=[];needs_restore=False;copy=None
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    report['source_before_sha256']=sha(source)
    try:
        before=snapshot();op=args.owned_report.resolve();must('ownership path',op.is_relative_to(ROOT/'captures'),True);owned=json.loads(op.read_text(encoding='utf-8'));copy=Path(owned['fixture']['copy'])
        must('ownership',[before,args.pid,owned['status'],owned['creation_flags']],[owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        must('fixture exact',copy.is_relative_to(ROOT/'captures') and sha(copy)==sha(source)==owned['fixture']['sha256'],True)
        process=Process(args.pid);must('DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(op),'sha256':sha(op)};reads.FIXTURE=copy;audit.run(False)
        folder=ROOT/'captures/revalidation-20261018/session-foundation-v1/static-v1';evidence={}
        for key in ('luaCtor','baseCtor','luaRelease','luaDtor','finish')+(('sourceSlot','sourceHelper','runtimeError') if args.fixed else ()):
            row=json.loads((folder/(key+'.json')).read_text(encoding='utf-8'));evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']}
        fields={'document':8,'observer':0x78};js=JS+(FIXED_JS if args.fixed else '')
        if args.fixed:
            callback_sites=json.loads((folder.parent/'callback-sites-v1.json').read_text(encoding='utf-8'))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for site in callback_sites:
                offset=int(site['va'],16)-0x140000000;must('callback block bytes '+site['kind'],site['bytes_hex'],image[offset:offset+len(site['bytes_hex'])//2].hex())
            report['callback_sites']=callback_sites;js=js.replace('CALLBACK_SITES',json.dumps(callback_sites))
        for key,value in [('EVIDENCE',evidence),('FIELDS',fields),('GUI',window_threads(args.pid)),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(key,json.dumps(value))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['identity']=script.exports_sync.identity()
        must('instrumentation initialization',messages,[])
        if args.fixed:must('complete fixed RPC initialization',len(report['identity'].get('observerSlots',[])),5)
        fixture=json.loads(source.read_bytes().rstrip(b'\0'));expected_tracks=len(fixture['tracks'])
        report['file_reference_ends']=file_reference_ends(fixture)
        expected_duration=max([0,*[r['end'] for r in report['file_reference_ends']]])
        for i in range(2):
            script.exports_sync.arm();opened=audit.request('ui.open_project',{'path':str(copy)});captured=script.exports_sync.take();row={'opened':opened,'capture':captured};report['cases'].append(row);audit.save()
            must('open path',str(Path(opened['fileName']).resolve()),str(copy.resolve()));must('file tracks',opened['trackCount'],expected_tracks);must('no drops',captured['dropped'],0)
            events=captured['events'];must('native sequence',[e['kind'] for e in events],['finish.enter','finish.leave','release.enter','dtor.enter','release.leave','ctor.enter','baseCtor.leave','ctor.leave','SDK.begin.leave'])
            must('all GUI',all(e['tid'] in report['identity']['gui'] for e in events),True)
            must('finish flag',events[1]['state']['finished'],1);must('release flags',events[2]['flags'],1)
            must('release same env',[events[2]['env'],events[3]['env'],events[4]['env']],[events[0]['state']['env']]*3)
            must('base observer initialized',events[6]['observer'],'0x0');must('ctor observer initialized',events[7]['state']['observer'],'0x0')
            must('ctor returns self',events[7]['result'],events[5]['env']);must('ctor vtable',events[7]['state']['vtable'],'0x1415974a0');must('ctor Lua created',events[7]['state']['lua']!='0x0',True)
            must('SDK begin installed observer',events[8]['state']['observer']!='0x0',True);must('SDK begin result',events[8]['status'],0)
            must('actual env document slot wired',captured['state']['document']!='0x0',args.fixed)
            row['info']=audit.request('sv_get_project_info');must('readback tracks',row['info']['trackCount'],expected_tracks);must('readback path',str(Path(row['info']['fileName']).resolve()),str(copy.resolve()))
        if args.fixed:
            def perform(operation,expected,source=None,callback=None):
                row=script.exports_sync.perform(operation,source);report['operations'].append(row);audit.save();label=f'op{len(report["operations"])} {operation}'
                must(label+' result',row['result'],expected);must(label+' worker',row['tid'] not in report['identity']['gui'],True);must(label+' no drops',row['dropped'],0)
                must(label+' all native GUI',all(e['tid'] in report['identity']['gui'] for e in row['events'] if e['kind']!='SDK.begin.leave'),True)
                if operation=='eval' and expected!=-3:
                    starts=[e for e in row['events'] if e['kind']=='source.enter'];ends=[e for e in row['events'] if e['kind']=='source.leave'];helpers=[e for e in row['events'] if e['kind']=='sourceHelper.leave']
                    must(label+' source count',[len(starts),len(ends),len(helpers)],[1,1,1]);must(label+' exact source',starts[0]['source'],source)
                    must(label+' helper success',helpers[0]['success'],expected==0)
                    if expected == 0 or callback == 'compile':
                        must(label+' stack height restored',ends[0]['stack']['height'],starts[0]['stack']['height']);must(label+' frame restored',ends[0]['stack']['ci'],starts[0]['stack']['ci'])
                    else:
                        must(label+' native dead coroutine',ends[0]['stack']['status'],2)
                        must(label+' native retained frame',ends[0]['stack']['baseFrame'],False)
                    if expected != 0:
                        must(label+' failed environment disposed',row['after']['state'],None)
                        must(label+' failed session inactive',row['after']['active'],False)
                        must(label+' no fake finish',row['after']['commits'],row['before']['commits'])
                        lifecycle=[e for e in row['events'] if e['kind'] in ('source.leave','release.enter','dtor.enter','release.leave','finish.enter')]
                        must(label+' disposal after source',[e['kind'] for e in lifecycle],['source.leave','release.enter','dtor.enter','release.leave'])
                        must(label+' dispose same env',[e['env'] for e in lifecycle],[starts[0]['env']]*4)
                    must(label+' error callback',[e['kind'] for e in row['events'] if e['kind'].startswith('observer.')],['observer.'+callback] if callback and callback!='finish' else [])
                    if callback == 'runtime':
                        marker='long-source-tail-marker' if len(source)>17000 else 'session-runtime-marker'
                        must(label+' exact runtime marker',marker in next(e['message'] for e in row['events'] if e['kind']=='observer.runtime'),True)
                    if callback=='finish':
                        must(label+' native finish count',len([e for e in row['events'] if e['kind']=='finish.enter']),1)
                        must(label+' callback counter',row['after']['commits'],row['before']['commits']+1)
                return row
            needs_restore=True
            perform('end',0);perform('finish',-1);perform('wire',-1)
            cold=perform('eval',0,'return 7');must('cold eval created env',cold['before']['state'],None);must('cold eval wires real slot',cold['after']['state']['document']!='0x0',True)
            perform('end',0);perform('begin',0);perform('begin',0);wired=perform('wire',0)
            document_row=perform('document',wired['after']['state']['document']);must('document GUI callback',len([e for e in document_row['events'] if e['kind']=='dispatch.callback']),1)
            perform('eval',0,'session_marker = 123; return 1, 2')
            perform('eval',0,'assert(session_marker == 123)')
            perform('eval',-99,'local =','compile')
            perform('eval',0,'assert(1 + 1 == 2); assert(session_marker == nil)')
            perform('eval',-99,'error("session-runtime-marker")','runtime')
            perform('eval',0,'assert(SV:getProject():getNumTracks() == '+str(expected_tracks)+')')
            perform('eval',-99,'SV:getProject():getTrack(2147483647)','invocation')
            perform('eval',0,'assert(SV:getProject():getNumTracks() == '+str(expected_tracks)+')')
            perform('eval',-99,'-- '+('x'*17000)+'\nerror("long-source-tail-marker")','runtime')
            perform('eval',0,f'assert(SV:getProject():getNumTracks() == {expected_tracks}); assert(math.abs(SV:getProject():getDuration() - {expected_duration}) <= 1)')
            finished=perform('eval',0,'SV:finish()','finish');must('source finish deactivates',finished['after']['active'],False)
            perform('finish',-1);perform('begin',0);perform('end',0)
            invalid=perform('eval_invalid_utf8',-3);must('invalid UTF8 no native call',invalid['events'],[])
            invalid=perform('eval',-3,'');must('empty source no native call',invalid['events'],[])
            invalid=perform('eval_null',-3);must('NULL source no native call',invalid['events'],[])
            # Restore even after C-only lifecycle work; no model setter was run.
            report['restore_result']=audit.request('ui.open_project',{'path':str(copy)});report['restored_info']=audit.request('sv_get_project_info');must('restored path',str(Path(report['restored_info']['fileName']).resolve()),str(copy.resolve()))
            must('restored tracks',report['restored_info']['trackCount'],expected_tracks)
            needs_restore=False
        must('messages',messages,[]);report['status']='session_reconstruction_passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if needs_restore and copy:
            try:
                report['finally_restore']=audit.request('ui.open_project',{'path':str(copy)});report['finally_info']=audit.request('sv_get_project_info')
                must('finally restored path',str(Path(report['finally_info']['fileName']).resolve()),str(copy.resolve()))
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must('survival10s',list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),instrumentation_messages=messages,source_after_sha256=sha(source))
        if not audit.check('source bytes unchanged',report['source_after_sha256'],report['source_before_sha256']):report['status']='source_changed'
        if copy and not audit.check('copy bytes unchanged',sha(copy),report['source_before_sha256']):report['status']='copy_changed'
        if report.get('before')!=report['after']:report['status']='identity_changed'
        audit.save();audit.log.close();print(json.dumps(dict(status=report['status'],RPC=report['calls'],checks=len(report['checks']),cases=len(report['cases']))))
    return 0 if report['status']=='session_reconstruction_passed' else 1

if __name__=='__main__':raise SystemExit(main())
