"""Verify actual numeric Note C exports against an owned sample copy.

Only C exports and previously verified real Note-selection prepare/commit are
called. No model memory writes, fabricated events, input simulation or saving.
Native hooks preserve bounded evidence; exceptions propagate to the host.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import sys

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads

sys.path.insert(0, str(reads.ROOT / 'sdk/tests'))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE,layout=LAYOUT,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong modules');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(b=>b.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const options={exceptions:'propagate',scheduling:'cooperative'};
const sig={project:['sv_get_current_project','pointer',[]],track:['sv_project_get_track','pointer',['pointer','int']],
 ref:['sv_track_get_group_ref','pointer',['pointer','int']],group:['sv_group_ref_get_target','pointer',['pointer']],note:['sv_note_group_get_note','pointer',['pointer','int']],
 count:['sv_note_group_get_num_notes','int',['pointer']],pitch:['sv_note_get_pitch','double',['pointer']],onset:['sv_note_get_onset','int64',['pointer']],duration:['sv_note_get_duration','int64',['pointer']],
 editor:['sv_get_main_editor','pointer',[]],setGroup:['sv_editor_set_current_group','int',['pointer','pointer']],
 undo:['sv_project_undo','bool',['pointer']],redo:['sv_project_redo','bool',['pointer']],
 begin:['sv_session_begin','int',[]],finish:['sv_session_finish','int',[]],end:['sv_session_end','int',[]],
 active:['sv_session_is_active','bool',[]],env:['sv_session_env','pointer',[]],commits:['sv_session_commit_count','int',[]],
 dispatch:['sv_run_on_main_thread','bool',['pointer','pointer']]};
for(const [key,name,grouped,type] of [['pitchBare','pitch',false,'double'],['pitchGroup','pitch',true,'double'],['onsetBare','onset',false,'int64'],['onsetGroup','onset',true,'int64'],['durationBare','duration',false,'int64'],['durationGroup','duration',true,'int64'],['direct','pitch_direct',false,'int']])
 sig[key]=['sv_note_set_'+name+(grouped?'_in_group':''),'int',grouped?['pointer','pointer',type]:['pointer',type]];
const api=Object.fromEntries(Object.entries(sig).map(([k,[name,r,a]])=>[k,new NativeFunction(adapter.getExportByName(name),r,a,options)]));
const prepareSelection=new NativeFunction(ptr(evidence.selectionPrepare.va),'void',['pointer','uint8'],options);
const commitSelection=new NativeFunction(ptr(evidence.selectionCommit.va),'void',['pointer'],options);
let phase=null,events=[],dropped=0,selection=null,selectionArmed=false,casts=[],pending=false,req=null,result=null,dispatchStack=[],cached=null;
function emit(e){if(events.length<4096)events.push({...e,phase,tid:Process.getCurrentThreadId()});else dropped++;}
function envState(){const e=api.env();return {active:Boolean(api.active()),commits:api.commits(),env:e.toString(),document:e.isNull()?null:e.add(layout.document).readPointer().toString()};}
for(const key of ['pitchBody','onsetBody','durationBody'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&gui.includes(Process.getCurrentThreadId());if(!this.capture)return;
  this.out=ptr(a[1].toString());const ctx=a[2],v=ctx.add(8).readPointer();emit({kind:key+'.enter',argc:ctx.add(16).readS32(),tag:v.readPointer().toString(),value:v.add(8).readS64().toString(),document:envState().document});},
 onLeave(){if(this.capture)emit({kind:key+'.leave',tag:this.out.readPointer().toString()});}
});
for(const key of ['prepare','commit'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&gui.includes(Process.getCurrentThreadId());if(!this.capture)return;
  this.g=ptr(a[0].toString());emit({kind:key+'.enter',group:this.g.toString(),index:a[1].toInt32(),count:this.g.add(layout.pending).readS32(),target:key==='commit'?a[2].toInt32():null,record:key==='commit'?a[3].toInt32()&255:null});},
 onLeave(){if(this.capture)emit({kind:key+'.leave',group:this.g.toString(),count:this.g.add(layout.pending).readS32()});}
});
for(const key of ['newUndo','finish','luaCtor'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&gui.includes(Process.getCurrentThreadId());if(this.capture){this.receiver=ptr(a[0].toString());emit({kind:key+'.enter',receiver:this.receiver.toString()});}},
 onLeave(){if(this.capture)emit({kind:key+'.leave',document:key==='luaCtor'?this.receiver.add(layout.document).readPointer().toString():null});}
});
for(const name of ['begin','finish'])Interceptor.attach(adapter.getExportByName('sv_session_'+name),{onEnter(){if(phase)emit({kind:'C.'+name});}});
for(const key of ['post','notify'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&gui.includes(Process.getCurrentThreadId());if(!this.capture)return;
  this.op=a[1].toString();if(key==='notify')dispatchStack.push(this.op);emit({kind:key+'.enter',receiver:a[0].toString(),operation:this.op,table:a[1].readPointer().toString()});},
 onLeave(){if(this.capture){emit({kind:key+'.leave',operation:this.op});if(key==='notify')dispatchStack.pop();}}
});
for(const key of ['listener0','listener1','listener2','listener3'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase)&&dispatchStack.length>0&&gui.includes(Process.getCurrentThreadId());if(this.capture){this.op=a[2].toString();emit({kind:'listener.enter',name:key,operation:this.op,receiver:a[0].toString()});}},
 onLeave(){if(this.capture)emit({kind:'listener.leave',name:key,operation:this.op});}
});
Interceptor.attach(ptr(evidence.cast.va),{
 onEnter(a){this.capture=selectionArmed&&this.returnAddress.compare(ptr(evidence.selectionGetter.va))>=0&&this.returnAddress.compare(ptr(evidence.selectionGetter.end))<0&&a[3].equals(ptr(layout.selectionTD));},
 onLeave(v){if(this.capture)casts.push({raw:v.toString(),tid:Process.getCurrentThreadId()});}
});
// Keep model owners alive throughout this run, with no project reload until
// cleanup. Re-querying the Project would itself lazily begin/wire an env and
// would invalidate the cold-call/rejection measurement.
function objects(r){if(!cached){const p=api.project(),t=api.track(p,r.ti),ref=api.ref(t,r.ri),g=api.group(ref),other=api.group(api.ref(api.track(p,0),0));if(p.isNull()||t.isNull()||ref.isNull()||g.isNull()||other.isNull())throw Error('Missing objects');cached={p,t,ref,g,other};}return cached;}
function read(r){
 if(!gui.includes(Process.getCurrentThreadId()))throw Error('Read outside GUI');
 const {p,t,ref,g}=objects(r),n=api.count(g);if(n!==r.count)throw Error('Wrong Note count');
 const notes=[];for(let i=0;i<n;i++){const raw=api.note(g,i);if(raw.isNull())throw Error('Missing Note');notes.push({raw:raw.toString(),pitch:api.pitch(raw),onset:api.onset(raw).toString(),duration:api.duration(raw).toString(),active:raw.add(layout.active).readU8()});}
 const manager=p.add(layout.manager).readPointer();return {tid:Process.getCurrentThreadId(),project:p.toString(),group:g.toString(),notes,pending:g.add(layout.pending).readS32(),session:envState(),
  history:{index:manager.add(0x84).readS32(),newTransaction:manager.add(0x88).readU8()}};
}
const callback=new NativeCallback(function(){const r=req;req=null;try{
 if(r.action==='prepare'||(r.action==='cleanup'&&pending)){
  const {g}=objects(r);if(!selection||!selection.equals(api.editor().add(layout.selection)))throw Error('No real selection');
  const ns=selection.add(layout.notes),count=ns.add(layout.selectionCount).readS32(),data=ns.add(layout.selectionData).readPointer();
  if(count!==1||!data.readPointer().equals(api.note(g,r.index)))throw Error('Selection is not target Note');
  if(r.action==='prepare'){if(pending||g.add(layout.pending).readS32()!==0)throw Error('Already pending');pending=true;prepareSelection(ns,0);}
  else if(pending){commitSelection(ns);pending=false;}
 }
 result=read(r);
}catch(e){result={failure:String(e)};}},'void',[]);
function readMain(r){req=r;result=null;if(!api.dispatch(callback,ptr(0))||req||!result||result.failure)throw Error('Dispatch failed '+JSON.stringify(result));return result;}
rpc.exports={identity(){return {host:host.path,adapter:adapter.path,gui};},
 armSelection(){selectionArmed=true;casts=[];},selectionCapture(){selectionArmed=false;if(casts.length!==1||casts[0].raw==='0x0')throw Error('No unique selection');selection=ptr(casts[0].raw);return casts;},
 selectGroup(r){const {ref}=objects(r);return api.setGroup(api.editor(),ref);},
 step(r){phase=r.label||r.action;events=[];dropped=0;dispatchStack=[];const before=readMain({...r,action:'read'}),worker=Process.getCurrentThreadId();let status=null;
 try{
  if(r.action==='set'){
   const {p,t,g}=objects(r);let note=api.note(g,r.index),group=g;
   if(r.receiver==='null')note=ptr(0);else if(r.receiver==='wrong')note=t;
   if(r.group==='null')group=ptr(0);else if(r.group==='wrongType')group=t;else if(r.group==='other')group=objects(r).other;
   const value=r.nonfinite==='nan'?NaN:r.nonfinite==='inf'?Infinity:r.kind.startsWith('pitch')||r.kind==='direct'?r.value:new Int64(r.value);
   status=r.kind.endsWith('Group')?api[r.kind](note,group,value):api[r.kind](note,value);
  }else if(r.action==='undo'||r.action==='redo')status=Boolean(api[r.action](objects(r).p));
  else if(['begin','finish','end'].includes(r.action))status=r.action==='finish'&&!api.active()?0:api[r.action]();
  else if(['prepare','cleanup'].includes(r.action))readMain(r);
  else if(r.action!=='read')throw Error('Unknown action');
  return {request:r,worker,status,before,after:readMain({...r,action:'read'}),events,dropped,pendingSelection:pending};
 }finally{phase=null;}
}};
"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int,required=True)
    parser.add_argument('--owned-report',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();root=reads.ROOT;out=args.out.resolve()
    if out.exists() or not out.is_relative_to(root/'captures'):raise SystemExit('Use new captures directory')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','checks':[],'calls':[],'steps':[],
      'limits':['Nonoverlapping sample Notes only; no detached live Note, deletion/reorder/collision, arbitrary stale-pointer or rendering completion claim.',
                'Integer widths beyond 2^53 and adjusted RTTI receivers have isolated-test coverage only.']}
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'path':label,'passed':bool(value)});save()
        if not value:raise RuntimeError(label)
    def rpc(method,params=None):
        row={'request':{'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            conn.request('POST','/',json.dumps(row['request']).encode(),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode());frame=json.loads(raw)
            if response.status!=200 or len(raw)>65536 or frame.get('id')!=row['request']['id'] or 'error' in frame:raise RuntimeError(frame)
            return frame['result']
        except Exception as e:row['failure']=repr(e);raise
        finally:conn.close();save()
    handles=[]
    def call(method,handle=None,values=None):
        allowed={'getMainEditor','getSelection','getSelectedPoints','getCurrentGroup','getTarget','getNote','getUUID','selectNote','Note.getPitch','Note.getOnset','Note.getDuration'}
        if method not in allowed:raise ValueError(method)
        p={'method':method,'args':values or []}
        if handle is not None:p['handle']=handle
        return rpc('bridge.call',p)
    def obj(method,handle=None,values=None):
        result=call(method,handle,values);h=result['__handle__'];handles.append(h);return h
    def numeric(s):return [{k:n[k] for k in ('pitch','onset','duration')} for n in s['notes']]
    process=session=script=None;restore=None;need_restore=False;messages=[];base=None;initialized=False
    try:
        report['before']=snapshot();owned_path=args.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership',owned_path.is_relative_to(root/'captures') and report['before']==owned['after'] and args.pid==owned['new_pid'] and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=Process(args.pid);restore=Path(owned['fixture']['copy']).resolve();source=reads.FIXTURE
        report.update(ownership=str(owned_path),ownership_sha256=reads.sha(owned_path),source_sha256=reads.sha(source),adapter_sha256=reads.sha(root/'adapter/dwmapi.dll'))
        check('DLL identity',report['adapter_sha256']==reads.sha(process.path.with_name('dwmapi.dll'))==owned['installed_after_sha256'])
        check('sample exact',restore.is_relative_to(root/'captures') and reads.sha(restore)==reads.sha(source)==owned['fixture']['sha256'])
        check('loaded fixture',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
        fixture=json.loads(restore.read_bytes().rstrip(b'\0'));g=next(g for g in fixture['library'] if g['uuid']=='f414bf62-a074-4a67-9d48-041c6cb08bd0')
        refs=[(ti,ri+1) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups']) if r['groupID']==g['uuid']]
        check('unique reference',len(refs)==1);ti,ri=refs[0]
        expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration'])} for n in g['notes']]
        targets=[i for i,n in enumerate(g['notes']) if 0<n['pitch']<126 and n['duration']>16 and (i+1==len(g['notes']) or n['onset']+n['duration']+16<g['notes'][i+1]['onset'])][:2]
        check('two safe targets',len(targets)==2);base={'ti':ti,'ri':ri,'count':len(expected),'index':targets[0]};report.update(target={**base,'indices':targets,'uuid':g['uuid']},expected=expected)
        batch=root/'captures/revalidation-20261018';here=batch/'note-numeric-setters-v1'
        paths={k:here/'static-v1'/('set_'+name+'.json') for k,name in [('pitchBody','pitch'),('onsetBody','onset'),('durationBody','duration')]}
        for name in ['pitch','onset','duration']:paths[name+'Invoker']=here/'static-v2'/(name+'_invoker.json')
        for k,p in {'prepare':'note-time-v1/static-v1/0x140c109b0.json','commit':'note-time-v1/static-v1/0x140c104f0.json','newUndo':'notification-chain-v1/static-v1/projectNewUndo.json',
          'post':'notification-chain-v1/static-v1/nestedNotify.json','notify':'notification-chain-v1/dispatch-static-v1/dispatchOperation.json',
          'finish':'session-foundation-v1/static-v1/finish.json','luaCtor':'session-foundation-v1/static-v1/luaCtor.json',
          'selectionPrepare':'selection-parent-counters-v1/static-v1/note_selection_prepare.json','selectionCommit':'selection-parent-counters-v1/static-v1/note_selection_commit.json',
          'selectionGetter':'selected-points-controller-v1/selection-static-v3/get_selected_points.json','cast':'curve-sdk-v2/type-guard/dynamic_cast.json'}.items():paths[k]=batch/p
        for i,n in enumerate(('firstListener','secondListener','scriptListener','thirdListener')):paths['listener'+str(i)]=batch/'notification-chain-v1/listeners-static-v1'/(n+'.json')
        evidence={};report['static_evidence']={}
        for k,p in paths.items():
            e=json.loads(p.read_text(encoding='utf-8'));check('static bytes '+k,e['bytes_equal_flat_rva']);evidence[k]={'va':e['va'],'end':e['end_va'],'hex':e['bytes_hex']};report['static_evidence'][k]={'path':str(p),'sha256':reads.sha(p)}
        header=(root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        names={'document':'SV_ENV_FIELD_DOCUMENT','pending':'SV_GROUP_FIELD_UNFINISHED_EDITS','active':'SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE','manager':'SV_PROJECT_FIELD_UNDO_MANAGER',
          'selection':'SV_EDITOR_FIELD_SELECTION','notes':'SV_SELECTION_FIELD_NOTES','selectionData':'SV_NOTE_SELECTION_FIELD_DATA','selectionCount':'SV_NOTE_SELECTION_FIELD_COUNT','selectionTD':'SV_TD_TRACK_SELECTION'}
        layout={k:int(re.search(r'^#define[ \t]+'+n+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16) for k,n in names.items()};layout['selectionTD']=hex(layout['selectionTD'])
        report.update(layout=layout,gui=window_threads(args.pid));js=JS
        for k,v in [('EVIDENCE',evidence),('LAYOUT',layout),('GUI',report['gui']),('ADAPTER',str(process.path.with_name('dwmapi.dll')))]:js=js.replace(k,json.dumps(v))
        (out/'probe.js').write_text(js,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(js);script.on('message',lambda m,d:messages.append(m));script.load();report['module_identity']=script.exports_sync.identity();initialized=True
        def step(action,label=None,**extra):
            row=script.exports_sync.step({**base,'action':action,'label':label or action,**extra});report['steps'].append(row);save();check((label or action)+' no drops',row['dropped']==0);check((label or action)+' worker',row['worker'] not in report['gui']);check((label or action)+' GUI events',all(e['tid'] in report['gui'] for e in row['events'] if not e['kind'].startswith('C.')));return row
        def matches(label,state,wanted):check(label,numeric(state)==wanted and state['pending']==0 and not any(n['active'] for n in state['notes']))
        need_restore=True;row=step('end','cold reset');check('cold end',row['status']==0 and row['after']['session']['env']=='0x0');matches('file baseline',row['after'],expected)
        official_notes=[]
        def official():
            if not official_notes:
                editor=obj('getMainEditor');gh=obj('getTarget',obj('getCurrentGroup',editor));check('official UUID',call('getUUID',gh)==g['uuid'])
                official_notes.extend(obj('getNote',gh,[i+1]) for i in range(len(expected)))
            return [{'pitch':call('Note.getPitch',n),'onset':str(call('Note.getOnset',n)),'duration':str(call('Note.getDuration',n))} for n in official_notes]
        variants=['pitchBare','pitchGroup','onsetBare','onsetGroup','durationBare','durationGroup','direct']
        cases=[(k,i,False,None) for k in variants for i in targets]+[('pitchBare',targets[0],False,0.0),('pitchGroup',targets[1],False,127.0),('durationBare',targets[1],True,None)]
        for number,(kind,index,explicit,override) in enumerate(cases):
            prop='pitch' if kind.startswith('pitch') or kind=='direct' else 'onset' if kind.startswith('onset') else 'duration'
            value=(expected[index]['pitch']+1+(0.75 if kind!='direct' else 0)) if prop=='pitch' else str(int(expected[index][prop])+(16 if prop=='onset' else -16))
            if override is not None:value=override
            label=f'case{number}:{kind}:{index}';wanted=[dict(n) for n in expected];wanted[index][prop]=int(value) if prop=='pitch' else value
            if explicit:check(label+' begin',step('begin',label+' begin')['status']==0)
            row=step('set',label,kind=kind,index=index,value=value);check(label+' status',row['status']==0);matches(label+' C',row['after'],wanted)
            check(label+' session ownership',row['after']['session']['active']==explicit and sum(e['kind']=='finish.enter' for e in row['events'])==int(not explicit))
            check(label+' invocation',sum(e['kind']==prop+'Body.enter' for e in row['events'])==1)
            check(label+' bracket',[(e['kind'],e['index']) for e in row['events'] if e['kind'] in ('prepare.enter','commit.enter')]==[('prepare.enter',index),('commit.enter',index)])
            check(label+' counters',[e['count'] for e in row['events'] if e['kind'] in ('prepare.enter','prepare.leave','commit.enter','commit.leave')]==[0,1,1,0])
            for e in row['events']:
                if e['kind']==prop+'Body.enter':check(label+' actual Var',e['argc']==1 and e['value']==str(wanted[index][prop]) and e['document'] not in (None,'0x0'))
            dispatches=[e for e in row['events'] if e['kind']=='notify.enter' and e['table']=='0x14159cc90'];check(label+' notification',bool(dispatches))
            first=dispatches[0]['operation'];check(label+' four listeners',[e['name'] for e in row['events'] if e['kind']=='listener.enter' and e['operation']==first]==['listener0','listener1','listener2','listener3'])
            if number==0:
                check('cold before',row['before']['session']['env']=='0x0');check('cold constructor NULL document',[e['document'] for e in row['events'] if e['kind']=='luaCtor.leave']==['0x0'])
            if explicit:check(label+' explicit finish',step('finish',label+' finish')['status']==0)
            if number==0:check('select actual target group',script.exports_sync.select_group(base)==0)
            check(label+' official',official()==wanted)
            # Bridge getter calls may open a session; finish it before history.
            finish=step('finish',label+' read finish');check(label+' read finish status',finish['status']==0)
            for op in ('undo','redo','undo'):
                h=step(op,label+' '+op);check(label+' '+op+' result',h['status'] is True);matches(label+' '+op+' C',h['after'],wanted if op=='redo' else expected)
                check(label+' '+op+' official',official()==(wanted if op=='redo' else expected));step('finish',label+' '+op+' read finish')
        # Invalid inputs must leave model, session and undo boundary untouched.
        step('end','rejection cold reset')
        for kind in variants:
            rejects=[{'receiver':'null','value':60,'error':-2},{'receiver':'wrong','value':60,'error':-3}]
            if kind.endswith('Group'):rejects += [{'group':'null','value':60,'error':-2},{'group':'wrongType','value':60,'error':-3},{'group':'other','value':60,'error':-3}]
            if kind.startswith('pitch'):rejects += [{'value':-0.1,'error':-3},{'value':127.1,'error':-3},{'value':0,'nonfinite':'nan','error':-3},{'value':0,'nonfinite':'inf','error':-3}]
            elif kind=='direct':rejects += [{'value':-1,'error':-3},{'value':128,'error':-3}]
            else:rejects += [{'value':'-1' if kind.startswith('onset') else '0','error':-3}]
            for j,r in enumerate(rejects):
                error=r.pop('error');row=step('set',f'reject:{kind}:{j}',kind=kind,**r);check(f'reject:{kind}:{j} typed error',row['status']==error)
                check(f'reject:{kind}:{j} no effects',row['before']==row['after'] and row['events']==[]);matches(f'reject:{kind}:{j} C',row['after'],expected)
        editor=obj('getMainEditor');sel=obj('getSelection',editor);script.exports_sync.arm_selection();check('initial point selection',call('getSelectedPoints',sel,['mouthOpening'])==[]);report['selection_cast']=script.exports_sync.selection_capture()
        gh=obj('getTarget',obj('getCurrentGroup',editor));n=obj('getNote',gh,[targets[0]+1]);call('selectNote',sel,[{'__handle__':n}]);step('finish','selection read finish')
        row=step('prepare','real pending prepare');check('real pending count',row['after']['pending']==1 and row['pendingSelection'])
        for kind in variants:
            value=60 if kind.startswith('pitch') or kind=='direct' else '16';row=step('set','pending:'+kind,kind=kind,value=value)
            check('pending '+kind+' NOT_READY',row['status']==-5);check('pending '+kind+' no effects',row['before']==row['after'] and row['events']==[])
        row=step('cleanup','real pending cleanup');check('pending cleaned',not row['pendingSelection']);matches('pending cleanup C',row['after'],expected)
        check('Frida messages',messages==[]);report['status']='passed'
    except Exception as e:report.update(status='failed',failure=repr(e));raise
    finally:
        if initialized and base:
            try:
                report['cleanup']=script.exports_sync.step({**base,'action':'cleanup','label':'finally cleanup'});save()
            except Exception as e:report['cleanup_failure']=repr(e)
        for h in reversed(handles):
            try:rpc('bridge.free',{'handle':h})
            except Exception as e:report.setdefault('cleanup_failures',[]).append(repr(e))
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check('identity before restore',snapshot()==report['before'] and process.state()[0]);check('owned path before restore',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
                rpc('ui.open_project',{'path':restore.as_posix()});check('restored path',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
            except Exception as e:report.update(status='restore_failed',restore_failure=repr(e))
        if process:
            alive,code=process.state(10000);check('survival 10s',alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages);check('identity unchanged',report.get('before')==report['after'])
        check('source unchanged',report.get('source_sha256')==reads.sha(reads.FIXTURE))
        if restore:check('copy unchanged',reads.sha(restore)==report['source_sha256'])
        check('cleanup successful',not report.get('cleanup_failure') and not report.get('cleanup_failures') and not report.get('cleanup',{}).get('pendingSelection'));save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'calls':len(report['calls']),'steps':len(report['steps'])}),flush=True)


if __name__=='__main__':main()
