"""Observe notification listeners on GUI and bound SDK finish descendants.

Initial mode performs no model setters or direct host NativeFunction calls.
--mutation uses the previously verified official Note.setOnset + history path,
then restores the byte-exact project copy. No Frida model writes/native setters.
The owned sample copy is reloaded internally to restore the environment.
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

ROOT, sha = reads.ROOT, reads.sha
BATCH = ROOT/'captures/revalidation-20261018/notification-chain-v1'
sys.path.insert(0,str(ROOT/'sdk/tests'))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE,gui=GUI,listAddresses=LISTS;
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!adapter)throw Error('Wrong adapter');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(b=>b.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const options={exceptions:'propagate',scheduling:'cooperative'};
const api={root:new NativeFunction(adapter.getExportByName('sv_get_current_project'),'pointer',[],options),duration:new NativeFunction(adapter.getExportByName('sv_project_get_duration'),'int64',['pointer'],options),finish:new NativeFunction(adapter.getExportByName('sv_session_finish'),'int',[],options),active:new NativeFunction(adapter.getExportByName('sv_session_is_active'),'bool',[],options),count:new NativeFunction(adapter.getExportByName('sv_session_commit_count'),'int',[],options)};
if(HISTORY_WORKER){
 api.newRecord=new NativeFunction(adapter.getExportByName('sv_project_new_undo_record'),'int',['pointer'],options);
 api.begin=new NativeFunction(adapter.getExportByName('sv_session_begin'),'int',[],options);
 api.undo=new NativeFunction(adapter.getExportByName('sv_project_undo'),'bool',['pointer'],options);
 api.redo=new NativeFunction(adapter.getExportByName('sv_project_redo'),'bool',['pointer'],options);
 api.track=new NativeFunction(adapter.getExportByName('sv_project_get_track'),'pointer',['pointer','int'],options);
}
let phase=null,events=[],finishDepth=0,dropped=0,dispatches=[];
function emit(e){if(events.length<1024)events.push({...e,tid:Process.getCurrentThreadId()});else dropped++;}
function listeners(){return listAddresses.map(address=>{
 const begin=ptr(address).readPointer(),end=ptr(address).add(8).readPointer(),bytes=end.sub(begin).toInt32();
 if(bytes<0||bytes%8||bytes>128*8)throw Error('Unbounded listener list');
 const rows=[];for(let i=0;i<bytes/8;i++){
  const receiver=begin.add(i*8).readPointer(),vt=receiver.readPointer(),callback=vt.add(8).readPointer();
  rows.push({receiver:receiver.toString(),vtable:vt.toString(),callback:callback.toString()});
 }
 return {address,begin:begin.toString(),end:end.toString(),rows};
});}
Interceptor.attach(ptr(evidence.duration.va),{onEnter(args){if(phase==='lists')emit({kind:'lists',project:args[0].toString(),lists:listeners()});}});
Interceptor.attach(ptr(evidence.finish.va),{
 onEnter(args){this.active=phase==='finish'||phase==='mutation';if(this.active){finishDepth++;emit({kind:'finish.enter',env:args[0].toString()});}},
 onLeave(){if(this.active){emit({kind:'finish.leave'});finishDepth--;}}
});
function path(p){return [0,24].map(offset=>{const b=p.add(offset).readPointer(),e=p.add(offset+8).readPointer(),n=e.sub(b).toInt32()/4;if(!Number.isInteger(n)||n<0||n>32)throw Error('Unbounded path');const a=[];for(let i=0;i<n;i++)a.push(b.add(i*4).readS32());return a;});}
for(const key of ['post','dispatch'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){
  this.active=phase==='mutation'&&gui.includes(Process.getCurrentThreadId());
  if(phase==='finish'&&finishDepth)emit({kind:key+'.withinFinish',receiver:args[0].toString(),operation:args[1].toString()});
  if(this.active){this.op=args[1].toString();const row={kind:key+'.enter',receiver:args[0].toString(),operation:this.op,table:args[1].readPointer().toString(),async:args[2].toUInt32()&255,depth:dispatches.length};if(key==='dispatch'){row.path=path(args[0]);row.rooted=args[0].add(48).readU8();dispatches.push(this.op);}emit(row);}
 },
 onLeave(){if(this.active){if(key==='dispatch')dispatches.pop();emit({kind:key+'.leave',operation:this.op});}}
});
for(const key of Object.keys(evidence).filter(k=>k.startsWith('listener')))Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=phase==='mutation'&&dispatches.length>0&&gui.includes(Process.getCurrentThreadId());if(this.active){this.row={kind:'listener.enter',name:key,receiver:args[0].toString(),operation:args[2].toString(),table:args[2].readPointer().toString(),path:path(args[1]),depth:dispatches.length,caller:this.returnAddress.toString()};if(key==='listener0'){const project=args[0].add(9944).readPointer();this.row.documentProject=project.toString();this.row.projectId=project.isNull()?null:project.add(48).readS32();}emit(this.row);}},
 onLeave(){if(this.active)emit({kind:'listener.leave',name:key,receiver:this.row.receiver,operation:this.row.operation});}
});
for(const key of ['prepare','commit','newUndo'])if(evidence[key])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=phase==='mutation'&&gui.includes(Process.getCurrentThreadId());if(this.active){this.receiver=ptr(args[0].toString());const row={kind:key+'.enter',receiver:this.receiver.toString()};if(key==='newUndo'){this.manager=this.receiver.add(0x38).readPointer();row.manager=this.manager.toString();row.pending=this.manager.add(0x88).readU8();}emit(row);}},
 onLeave(){if(this.active){const row={kind:key+'.leave',receiver:this.receiver.toString()};if(key==='newUndo')row.pending=this.manager.add(0x88).readU8();emit(row);}}
});
if(evidence.cast)Interceptor.attach(ptr(evidence.cast.va),{
 onEnter(args){this.active=phase==='mutation'&&args[3].equals(ptr('0x1418c6a80'))&&this.returnAddress.compare(adapter.base)>=0&&this.returnAddress.compare(adapter.base.add(adapter.size))<0;if(this.active)this.row={kind:'Project.cast',receiver:args[0].toString(),delta:args[1].toInt32(),source:args[2].toString(),target:args[3].toString(),flags:args[4].toInt32()};},
 onLeave(result){if(this.active)emit({...this.row,result:result.toString()});}
});
for(const key of ['undo','redo'])if(evidence[key])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(args){this.active=phase==='mutation'&&gui.includes(Process.getCurrentThreadId());if(this.active){this.manager=ptr(args[0].toString());emit({kind:key+'.enter',manager:this.manager.toString(),index:this.manager.add(0x84).readS32()});}},
 onLeave(result){if(this.active)emit({kind:key+'.leave',manager:this.manager.toString(),index:this.manager.add(0x84).readS32(),result:(result.toInt32()&255)!==0});}
});
rpc.exports={identity(){return {gui,adapter:adapter.path};},readLists(){
 phase='lists';events=[];dropped=0;try{const project=api.root(),duration=api.duration(project);return {project:project.toString(),duration:duration.toString(),events,dropped,tid:Process.getCurrentThreadId()};}finally{phase=null;}
},finish(){
 const before={active:Boolean(api.active()),count:api.count()};phase='finish';events=[];dropped=0;
 try{const result=api.finish();return {before,result,after:{active:Boolean(api.active()),count:api.count()},events,dropped,tid:Process.getCurrentThreadId()};}finally{phase=null;}
},armMutation(){phase='mutation';events=[];dropped=0;dispatches=[];},takeMutation(){phase=null;return {events,dropped};},history(operation,raw){
 if(!HISTORY_WORKER)throw Error('Worker history disabled');
 const before={active:Boolean(api.active()),count:api.count()};phase='mutation';events=[];dropped=0;dispatches=[];
 try{const result=api[operation](ptr(raw));return {operation,raw,result,before,after:{active:Boolean(api.active()),count:api.count()},events,dropped,tid:Process.getCurrentThreadId()};}finally{phase=null;}
},beginSession(){const result=api.begin();return {result,active:Boolean(api.active()),tid:Process.getCurrentThreadId()};},wrongReceiver(project){return api.track(ptr(project),0).toString();}};
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True)
    p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--mutation',action='store_true')
    p.add_argument('--history-worker',action='store_true',help='Use fixed public history C exports from a worker; implies --mutation')
    args=p.parse_args();out=args.out.resolve()
    if args.history_worker:args.mutation=True
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use new captures output')
    out.mkdir(parents=True);audit=Audit(out);report,must=audit.report,audit.must
    report.update(tool_sha256=sha(Path(__file__)),python=sys.version,frida=frida.__version__,mutation=args.mutation,history_worker=args.history_worker,history_calls=[],phases=[],limits=['Listener identities and finish descendants; one verified onset edit/history only with --mutation. No universal asynchronous/UI/undo proof.'])
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    process=session=script=None;messages=[];needs_restore=False;copy=None
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    reads.RPC_READS|={'ui.open_project'}
    try:
        owned= json.loads(args.owned_report.read_text(encoding='utf-8'));before=snapshot();copy=Path(owned['fixture']['copy'])
        must('ownership',[before,args.pid,owned['status'],owned['creation_flags']],[owned['after'],owned['new_pid'],'deployed_and_open_readback_passed','DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'])
        must('owned report inside captures',args.owned_report.resolve().is_relative_to(ROOT/'captures'),True)
        must('fixture',copy.is_relative_to(ROOT/'captures') and sha(copy)==sha(source)==owned['fixture']['sha256'],True)
        process=Process(args.pid);must('DLL',[sha(ROOT/'adapter/dwmapi.dll'),sha(process.path.with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        report['ownership']={'path':str(args.owned_report.resolve()),'sha256':sha(args.owned_report)}
        reads.FIXTURE=copy;audit.run(False)
        locations={'post':BATCH/'static-v1/nestedNotify.json','dispatch':BATCH/'dispatch-static-v1/dispatchOperation.json','finish':ROOT/'captures/revalidation-20261018/session-foundation-v1/static-v1/finish.json','duration':ROOT/'captures/revalidation-20261018/root-reads-v1/static-v1/durationCore.json'}
        evidence={}
        for key,path in locations.items():
            row=json.loads(path.read_text(encoding='utf-8'));evidence[key]={'va':row['va'],'hex':row['bytes_hex']}
        if args.mutation:
            reads.RPC_READS|={'sv_undo','sv_redo'};reads.GETTERS|={'setOnset','newUndoRecord'}
            for i,name in enumerate(('firstListener','secondListener','scriptListener','thirdListener')):locations['listener'+str(i)]=BATCH/'listeners-static-v1'/(name+'.json')
            for name,relative in [('prepare','note-time-v1/static-v1/0x140c109b0.json'),('commit','note-time-v1/static-v1/0x140c104f0.json'),('newUndo','notification-chain-v1/static-v1/projectNewUndo.json')]:locations[name]=ROOT/'captures/revalidation-20261018'/relative
            for key,path in locations.items():
                row=json.loads(path.read_text(encoding='utf-8'));evidence[key]={'va':row['va'],'hex':row['bytes_hex']}
        if args.history_worker:
            for key,relative in [('cast','root-reads-v1/static-v1/dynamicCast.json'),('undo','note-time-v1/static-v1/0x140f4a640.json'),('redo','note-time-v1/static-v1/0x140f4a4b0.json')]:
                row=json.loads((ROOT/'captures/revalidation-20261018'/relative).read_text(encoding='utf-8'));evidence[key]={'va':row['va'],'hex':row['bytes_hex']}
        js=JS
        for key,value in [('EVIDENCE',evidence),('GUI',window_threads(args.pid)),('LISTS',['0x14191db58','0x14191db40','0x14191db88']),('ADAPTER',str(process.path.with_name('dwmapi.dll'))),('HISTORY_WORKER',args.history_worker)]:js=js.replace(key,json.dumps(value))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['identity']=script.exports_sync.identity()
        must('instrumentation initialization',messages,[])
        report['listeners']=script.exports_sync.read_lists();audit.save()
        row=report['listeners'];must('enumeration worker',row['tid'] not in report['identity']['gui'],True);must('one GUI snapshot',len(row['events']),1);must('snapshot GUI',row['events'][0]['tid'] in report['identity']['gui'],True)
        must('three lists',len(row['events'][0]['lists']),3);must('snapshot drops',row['dropped'],0)
        if args.mutation:
            expected_callbacks=[evidence['listener'+str(i)]['va'] for i in range(4)]
            must('verified listeners',[r['callback'] for a in row['events'][0]['lists'] for r in a['rows']],expected_callbacks)
            fixture=json.loads(source.read_bytes().rstrip(b'\0'));group_index,saved=next((i,g) for i,g in enumerate(fixture['library']) if len(g['notes'])>1 and g['notes'][1]['onset']>g['notes'][0]['onset']+16)
            report['selected_file_note']={'group_index':group_index,'uuid':saved['uuid'],'index':0,'note':saved['notes'][0]}
            project=audit.obj('getProject');group=audit.obj('getNoteGroup',project,[group_index+1]);must('group UUID',audit.call('getUUID',group),saved['uuid']);note=audit.obj('getNote',group,[1])
            original=saved['notes'][0]['onset'];changed=original+16
            must('original file onset',audit.call('getOnset',note),original)
            def history(operation,raw,expected):
                row=script.exports_sync.history(operation,raw);report['history_calls'].append(row);audit.save();label=operation+raw
                must(label+' result',row['result'],expected);must(label+' worker',row['tid'] not in report['identity']['gui'],True);must(label+' GUI',all(e['tid'] in report['identity']['gui'] for e in row['events']),True);must(label+' drops',row['dropped'],0)
                return row
            needs_restore=True
            if args.history_worker:
                wrong=script.exports_sync.wrong_receiver(report['listeners']['project']);report['wrong_receiver']=wrong
                for operation,raw,result in [('newRecord','0x0',-2),('newRecord',wrong,-3),('undo',wrong,False),('redo','0x0',False)]:
                    row=history(operation,raw,result);must('rejection no history entry',all(e['kind']=='Project.cast' for e in row['events']),True)
                for operation in ('undo','redo'):
                    row=history(operation,report['listeners']['project'],False)
                    must('empty history state '+operation,row['after'],row['before']);must('empty history no finish '+operation,any(e['kind']=='finish.enter' for e in row['events']),False)
                    must('empty history native bool '+operation,[e['result'] for e in row['events'] if e['kind']==operation+'.leave'],[False])
                row=history('newRecord',report['listeners']['project'],0)
                must('new boundary count',row['after']['count'],row['before']['count']+1);must('boundary pending',[e['pending'] for e in row['events'] if e['kind']=='newUndo.leave'],[1]);must('boundary no notifications',any(e['kind']=='dispatch.enter' for e in row['events']),False)
            script.exports_sync.arm_mutation()
            if not args.history_worker:audit.call('newUndoRecord',project)
            audit.call('setOnset',note,[changed]);captured=script.exports_sync.take_mutation();report['phases'].append({'label':'setOnset','capture':captured});audit.save()
            must('changed onset',audit.call('getOnset',note),changed)
            def validate_chain(label,capture):
                must(label+' no drops',capture['dropped'],0);must(label+' all GUI',all(e['tid'] in report['identity']['gui'] for e in capture['events']),True)
                dispatches=[e for e in capture['events'] if e['kind']=='dispatch.enter' and e['table']=='0x14159cc90']
                must(label+' note change delivered',bool(dispatches),True)
                first=dispatches[0];callbacks=[e for e in capture['events'] if e['kind']=='listener.enter' and e['operation']==first['operation']]
                must(label+' all four listeners',[e['name'] for e in callbacks],['listener0','listener1','listener2','listener3'])
                must(label+' equal owned path copies',all(e['path']==first['path'] for e in callbacks),True)
                must(label+' path rooted',first['rooted'],1)
                must(label+' project route',first['path'][0][-1],callbacks[0]['projectId'])
                must(label+' current project',callbacks[0]['documentProject'],report['listeners']['project'])
                returned=[e for e in capture['events'] if e['kind']=='listener.leave' and e['operation']==first['operation']]
                must(label+' listeners returned',[e['name'] for e in returned],['listener0','listener1','listener2','listener3'])
            validate_chain('setter',captured)
        must('active before finish',audit.request('session.status')['active'],True)
        needs_restore=True;report['finish']=script.exports_sync.finish();audit.save();row=report['finish']
        must('finish result',row['result'],0);must('finish worker',row['tid'] not in report['identity']['gui'],True)
        must('finish sequence',[e['kind'] for e in row['events']],['finish.enter','finish.leave']);must('finish GUI',all(e['tid'] in report['identity']['gui'] for e in row['events']),True)
        must('finish count only',[row['after']['active'],row['after']['count']],[False,row['before']['count']+1]);must('finish drops',row['dropped'],0)
        if args.mutation:
            if args.history_worker:
                report['active_history_begin']=script.exports_sync.begin_session();must('active history begin',report['active_history_begin']['result'],0);must('active history bracket',report['active_history_begin']['active'],True)
            for label,method,key,value in [('undo','sv_undo','undone',original),('redo','sv_redo','redone',changed),('undo-final','sv_undo','undone',original)]:
                if args.history_worker:
                    row=history('redo' if method=='sv_redo' else 'undo',report['listeners']['project'],True);result={key:row['result']};capture={'events':row['events'],'dropped':row['dropped']}
                    expected_native='redo' if method=='sv_redo' else 'undo';entries=[e for e in row['events'] if e['kind']==expected_native+'.enter'];returns=[e for e in row['events'] if e['kind']==expected_native+'.leave']
                    must(label+' native history count',[len(entries),len(returns)],[1,1]);must(label+' cursor direction',returns[0]['index']-entries[0]['index'],1 if expected_native=='redo' else -1)
                    must(label+' only active history finishes',len([e for e in row['events'] if e['kind']=='finish.enter']),int(row['before']['active']))
                    must(label+' finish state',row['after']['active'],False);must(label+' finish count',row['after']['count'],row['before']['count']+int(row['before']['active']))
                else:
                    script.exports_sync.arm_mutation();result=audit.request(method);capture=script.exports_sync.take_mutation()
                report['phases'].append({'label':label,'result':result,'capture':capture});audit.save()
                must(label+' result',result[key],True);must(label+' readback',audit.call('getOnset',note),value);validate_chain(label,capture)
            for handle in (note,group,project):audit.free(handle)
            must('all handles freed',len(audit.handles),0)
        must('messages',messages,[]);report['status']='notification_history_passed' if args.history_worker else 'notification_mutation_passed' if args.mutation else 'notification_readonly_passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if needs_restore and copy:
            try:
                report['restore_result']=audit.request('ui.open_project',{'path':str(copy)});report['restored_info']=audit.request('sv_get_project_info');must('restore path',str(Path(report['restored_info']['fileName']).resolve()),str(copy.resolve()))
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if script:script.unload()
        if session:session.detach()
        if process:
            try:must('survival10s',list(process.state(10000)),[True,None])
            finally:process.close()
        report.update(after=snapshot(),messages=messages)
        if report.get('before')!=report['after']:report['status']='identity_changed'
        if 'fixture' in report and not audit.check('source and copy unchanged',[sha(source),sha(copy) if copy else None],[report['fixture']['sha256']]*2):report['status']='fixture_changed'
        audit.save();audit.log.close();print(json.dumps(dict(status=report['status'],RPC=report['calls'],checks=len(report['checks']))))
    return 0 if report['status'] in ('notification_readonly_passed','notification_mutation_passed','notification_history_passed') else 1


if __name__=='__main__':raise SystemExit(main())
