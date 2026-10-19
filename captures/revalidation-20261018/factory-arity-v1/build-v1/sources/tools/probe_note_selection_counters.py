"""Check real Note selection snapshots, public reads and parent counters.

Only an ownership-proven byte-exact sample. Official selectNote supplies the
real selection; GUI-native prepare/move/commit changes model fields internally.
Never calls the known-bad SDK numeric setters or fabricates controller events.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads
import sys
sys.path.insert(0,str(reads.ROOT/'sdk/tests'))
from test_bridge_live import Process

JS=r"""
const evidence=EVIDENCE,layout=LAYOUT,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Module identity mismatch');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes mismatch '+e.va);
}
const options={exceptions:'propagate',scheduling:'cooperative'};
const signatures={project:['sv_get_current_project','pointer',[]],editor:['sv_get_main_editor','pointer',[]],
 track:['sv_project_get_track','pointer',['pointer','int']],ref:['sv_track_get_group_ref','pointer',['pointer','int']],
 group:['sv_group_ref_get_target','pointer',['pointer']],note:['sv_note_group_get_note','pointer',['pointer','int']],
 pitch:['sv_note_get_pitch','double',['pointer']],onset:['sv_note_get_onset','int64',['pointer']],duration:['sv_note_get_duration','int64',['pointer']],
 setGroup:['sv_editor_set_current_group','int',['pointer','pointer']],boundary:['sv_project_new_undo_record','int',['pointer']],
 undo:['sv_project_undo','bool',['pointer']],redo:['sv_project_redo','bool',['pointer']],
 dispatch:['sv_run_on_main_thread','bool',['pointer','pointer']]};
const api=Object.fromEntries(Object.entries(signatures).map(([k,[name,result,args]])=>[k,new NativeFunction(adapter.getExportByName(name),result,args,options)]));
const prepare=new NativeFunction(ptr(layout.prepare),'void',['pointer','uint8'],options);
const move=new NativeFunction(ptr(layout.move),'void',['pointer','int64','int','pointer','pointer'],options);
const commit=new NativeFunction(ptr(layout.commit),'void',['pointer'],options);
const unfinished=new NativeFunction(ptr(layout.unfinished),'bool',['pointer'],options);
let selection=null,armed=false,casts=[],phase=null,events=[],dropped=0,request=null,result=null,outstanding=false;
function emit(e){if(events.length<8192)events.push({...e,phase,tid:Process.getCurrentThreadId()});else dropped++;}
Interceptor.attach(ptr(evidence.cast.va),{
 onEnter(a){this.capture=armed && this.returnAddress.compare(ptr(evidence.selectionGetter.va))>=0 && this.returnAddress.compare(ptr(evidence.selectionGetter.end))<0 && a[2].equals(ptr(layout.sourceTD)) && a[3].equals(ptr(layout.selectionTD));},
 onLeave(v){if(this.capture)casts.push({raw:v.toString(),tid:Process.getCurrentThreadId()});}
});
for(const kind of ['prepare','move','commit'])Interceptor.attach(ptr(layout[kind]),{
 onEnter(a){if(!phase)return;emit({kind:'selection.'+kind,self:a[0].toString(),flag:kind==='prepare'?(a[1].toInt32()&255):null,
  delta:kind==='move'?a[1].toString():null,pitchDelta:kind==='move'?a[2].toInt32():null,ref:kind==='move'?a[4].toString():null});}
});
for(const kind of ['notePrepare','noteCommit'])Interceptor.attach(ptr(evidence[kind].va),{
 onEnter(a){this.active=phase && gui.includes(Process.getCurrentThreadId());if(!this.active)return;
  this.group=a[0];this.index=a[1].toInt32();emit({kind:kind+'.enter',group:this.group.toString(),index:this.index,
    count:this.group.add(layout.groupCount).readS32(),target:kind==='noteCommit'?a[2].toInt32():null,record:kind==='noteCommit'?(a[3].toInt32()&255):null});},
 onLeave(){if(this.active)emit({kind:kind+'.leave',group:this.group.toString(),index:this.index,count:this.group.add(layout.groupCount).readS32()});}
});
Interceptor.attach(ptr(evidence.notify.va),{onEnter(a){if(phase && gui.includes(Process.getCurrentThreadId()))emit({kind:'notify',source:a[0].toString(),async:a[2].toInt32()&255});}});
function state(req){
 if(!gui.includes(Process.getCurrentThreadId()))throw Error('Not GUI');
 const editor=api.editor(),track=api.track(api.project(),req.ti),ref=api.ref(track,req.ri),group=api.group(ref);
 if(!selection||!selection.equals(editor.add(layout.embedded)))throw Error('Wrong selection object');
 const handle=selection.add(layout.refHandle).readPointer(),token=handle.add(0x28).readPointer();
 if(token.isNull()||token.add(8).readS32()===0||!handle.add(0x10).readPointer().readPointer().equals(ref))throw Error('Wrong bound selection ref');
 const ns=selection.add(layout.notes),n=ns.add(layout.selectedCount).readS32(),data=ns.add(layout.selectedData).readPointer(),selected=[];
 if(n<0||n>64)throw Error('Selection count budget');for(let i=0;i<n;i++)selected.push(data.add(i*8).readPointer().toString());
 const notes=[];for(let i=0;i<req.expected.length;i++){
  const note=api.note(group,i);if(note.isNull())throw Error('Missing actual C Note');
  notes.push({index:i,raw:note.toString(),canonical:{pitch:note.add(layout.pitch).readS32(),onset:note.add(layout.onset).readS64().toString(),duration:note.add(layout.duration).readS64().toString()},
   publicC:{pitch:api.pitch(note),onset:api.onset(note).toString(),duration:api.duration(note).toString()},active:note.add(layout.active).readU8(),clone:note.add(layout.clone).readPointer().toString(),
   savedOnset:note.add(layout.savedOnset).readS64().toString(),savedDuration:note.add(layout.savedDuration).readS64().toString()});
 }
 return {tid:Process.getCurrentThreadId(),editor:editor.toString(),selection:selection.toString(),noteSelection:ns.toString(),track:track.toString(),ref:ref.toString(),group:group.toString(),
  groupCount:group.add(layout.groupCount).readS32(),childCount:group.add(layout.childCount).readS32(),trackCount:track.add(layout.trackCount).readS32(),unfinished:unfinished(selection),selected,notes};
}
function fileMatches(s,req){return s.notes.length===req.expected.length && s.notes.every((n,i)=>Object.keys(req.expected[i]).every(k=>String(n.publicC[k])===String(req.expected[i][k]) && String(n.canonical[k])===String(req.expected[i][k])));}
const callback=new NativeCallback(function(){
 const req=request;request=null;events=[];dropped=0;phase=req.action;const r={request:req};
 try{
  r.before=state(req);
  const wanted=req.indices.map(i=>r.before.notes[i].raw);
  if(JSON.stringify([...r.before.selected].sort())!==JSON.stringify([...wanted].sort()))throw Error('Actual selection differs from intended Notes');
  const ns=selection.add(layout.notes);
  if(req.action==='prepare'){
   if(outstanding||r.before.groupCount!==0||r.before.childCount!==0||r.before.trackCount!==0||r.before.unfinished||r.before.notes.some(n=>n.active||n.clone!=='0x0')||!fileMatches(r.before,req))throw Error('Preflight requires canonical sample, no pending edits');
   phase='boundary';r.boundary=api.boundary(api.project());if(r.boundary!==0)throw Error('History boundary rejected');
   phase=req.action;outstanding=true;prepare(ns,0);
  }else if(req.action==='move'){
   if(!outstanding||r.before.groupCount!==req.indices.length)throw Error('Missing prepared Notes');
   move(ns,new Int64(req.delta),req.pitchDelta,ptr(0),ptr(r.before.ref));
  }else if(req.action==='commit'||req.action==='cleanup'){
   if(outstanding){commit(ns);outstanding=false;}
  }else if(req.action==='undo'||req.action==='redo'){
   if(outstanding)throw Error('History while pending');r.history=api[req.action](api.project());
  }else if(req.action!=='before' && req.action!=='read')throw Error('Unknown action');
  r.after=state(req);
 }catch(error){r.failure=String(error);}
 finally{r.events=events;r.dropped=dropped;phase=null;result=r;}
},'void',[]);
rpc.exports={identity(){return {host:host.path,adapter:adapter.path,gui};},armSelection(){armed=true;casts=[];},
 selectionCapture(){armed=false;if(casts.length!==1||casts[0].raw==='0x0')throw Error('No unique official selection');selection=ptr(casts[0].raw);return casts;},
 selectGroup(ti,ri){return api.setGroup(api.editor(),api.ref(api.track(api.project(),ti),ri));},
 step(req){request=req;result=null;if(!api.dispatch(callback,ptr(0))||request||!result)throw Error('Incomplete synchronous dispatch');return result;}
};
"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int,required=True);parser.add_argument('--owned-report',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();root=reads.ROOT;out=args.out.resolve()
    if out.exists() or not out.is_relative_to(root/'captures'):raise SystemExit('Use new captures directory')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','checks':[],'calls':[],'cases':[],
      'limits':['Real Note-selection subcontroller only; no GUI event simulation/full event controller or second child-snapshot counter live proof.',
                'Positive nonoverlapping +16 local blick/+1 semitone on one/two selected Notes; no resize, collision or invalid-delta coverage.']}
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'path':label,'passed':bool(value)});save()
        if not value:raise RuntimeError(label)
    def rpc(method,params=None):
        permitted={'getMainEditor','getSelection','getSelectedPoints','hasSelectedNotes','hasUnfinishedEdits','getCurrentGroup','getTarget','getUUID','getNote','Note.getPitch','Note.getOnset','Note.getDuration','selectNote','getSelectedNotes','getTimeOffset'}
        if method not in {'sv_get_project_info','ui.open_project','bridge.call','bridge.free'} or (method=='bridge.call' and params['method'] not in permitted):raise ValueError((method,params))
        row={'request':{'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            conn.request('POST','/',json.dumps(row['request']).encode(),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode());frame=json.loads(raw)
            if response.status!=200 or len(raw)>65536 or frame.get('id')!=row['request']['id'] or 'error' in frame:raise RuntimeError(frame)
            return frame['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:conn.close();save()
    def call(method,handle=None,args=None):
        params={'method':method,'args':args or []}
        if handle is not None:params['handle']=handle
        return rpc('bridge.call',params)
    handles=[]
    def own(value):
        if not isinstance(value,dict) or type(value.get('__handle__')) is not int:raise RuntimeError(value)
        h=value['__handle__'];handles.append(h);return h
    def obj(*args):return own(call(*args))
    def official(notes):return [{'pitch':call('Note.getPitch',n),'onset':str(call('Note.getOnset',n)),'duration':str(call('Note.getDuration',n))} for n in notes]
    process=session=script=None;restore=None;need_restore=False;messages=[];current_request=None
    try:
        report['before']=snapshot();owned_path=args.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership',owned_path.is_relative_to(root/'captures') and report['before']==owned['after'] and args.pid==owned['new_pid'] and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=Process(args.pid);restore=Path(owned['fixture']['copy']).resolve();source=root/'Synthesizer V Studio 2 Pro - Sample Project.svp'
        report.update(ownership=str(owned_path),source_sha256=reads.sha(source),adapter_sha256=reads.sha(root/'adapter/dwmapi.dll'))
        check('DLL identity',report['adapter_sha256']==reads.sha(process.path.with_name('dwmapi.dll'))==owned['installed_after_sha256'])
        check('sample exact',restore.is_relative_to(root/'captures') and reads.sha(restore)==reads.sha(source)==owned['fixture']['sha256'])
        check('loaded fixture',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
        fixture=json.loads(restore.read_bytes().rstrip(b'\0'));group=next(g for g in fixture['library'] if g['uuid']=='f414bf62-a074-4a67-9d48-041c6cb08bd0')
        refs=[(ti,ri+1,r) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups']) if r['groupID']==group['uuid']];check('unique reference',len(refs)==1);ti,ri,ref=refs[0]
        expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration'])} for n in group['notes']]
        indices=[i for i,n in enumerate(group['notes']) if n['pitch']<127 and (i+1==len(group['notes']) or n['onset']+n['duration']+16<group['notes'][i+1]['onset'])]
        check('two nonoverlap targets',len(indices)>=2);targets=indices[:2];report.update(target={'ti':ti,'ri':ri,'uuid':group['uuid'],'indices':targets},expected=expected)
        batch=root/'captures/revalidation-20261018';here=batch/'selection-parent-counters-v1'
        paths={'cast':batch/'curve-sdk-v2/type-guard/dynamic_cast.json','selectionGetter':batch/'selected-points-controller-v1/selection-static-v3/get_selected_points.json',
          'prepare':here/'static-v1/note_selection_prepare.json','commit':here/'static-v1/note_selection_commit.json','move':here/'static-v4/note_selection_move.json',
          'selectNote':here/'static-v4/select_note_body.json','notePrepare':batch/'note-time-v1/static-v1/0x140c109b0.json','noteCommit':batch/'note-time-v1/static-v1/0x140c104f0.json',
          'notify':batch/'notification-chain-v1/static-v1/nestedNotify.json','unfinished':batch/'selected-points-controller-v1/selection-static-v1/has_unfinished.json'}
        evidence={};report['static_evidence']={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding='utf-8'));check('static bytes '+key,row['bytes_equal_flat_rva']);evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']};report['static_evidence'][key]={'path':str(path),'sha256':reads.sha(path)}
        header=(root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        names={'prepare':'SV_VA_NOTE_SELECTION_PREPARE','move':'SV_VA_NOTE_SELECTION_MOVE','commit':'SV_VA_NOTE_SELECTION_COMMIT','unfinished':'SV_VA_SELECTION_HAS_UNFINISHED',
          'sourceTD':'SV_TD_NESTED_OBJECT','selectionTD':'SV_TD_TRACK_SELECTION','embedded':'SV_EDITOR_FIELD_SELECTION','refHandle':'SV_SELECTION_FIELD_REF_HANDLE',
          'notes':'SV_SELECTION_FIELD_NOTES','selectedData':'SV_NOTE_SELECTION_FIELD_DATA','selectedCount':'SV_NOTE_SELECTION_FIELD_COUNT','groupCount':'SV_GROUP_FIELD_UNFINISHED_EDITS',
          'childCount':'SV_GROUP_FIELD_CHILD_SNAPSHOTS','trackCount':'SV_TRACK_FIELD_UNFINISHED_EDITS','pitch':'SV_NOTE_FIELD_PITCH','onset':'SV_NOTE_FIELD_ONSET','duration':'SV_NOTE_FIELD_DURATION',
          'clone':'SV_NOTE_FIELD_PITCH_SNAPSHOT','active':'SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE','savedOnset':'SV_NOTE_FIELD_SNAPSHOT_ONSET','savedDuration':'SV_NOTE_FIELD_SNAPSHOT_DURATION'}
        layout={k:int(re.search(r'^#define[ \t]+'+n+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16) for k,n in names.items()}
        for key in ('prepare','move','commit','unfinished','sourceTD','selectionTD'):layout[key]=hex(layout[key])
        report.update(layout=layout,gui=window_threads(args.pid));javascript=JS.replace('EVIDENCE',json.dumps(evidence)).replace('LAYOUT',json.dumps(layout)).replace('GUI',json.dumps(report['gui'])).replace('ADAPTER',json.dumps(str(process.path.with_name('dwmapi.dll'))))
        (out/'probe.js').write_text(javascript,encoding='utf-8');session=frida.attach(args.pid);script=session.create_script(javascript);script.on('message',lambda m,d:messages.append(m));script.load();report['module_identity']=script.exports_sync.identity()
        for label,chosen in [('single',targets[:1]),('pair',targets)]:
            case={'label':label,'indices':chosen,'states':[]};report['cases'].append(case)
            editor=obj('getMainEditor');sel=obj('getSelection',editor);check(label+' initially idle',call('hasUnfinishedEdits',sel) is False and call('hasSelectedNotes',sel) is False)
            script.exports_sync.arm_selection();check(label+' initial curve keys',call('getSelectedPoints',sel,['mouthOpening'])==[]);case['selection_cast']=script.exports_sync.selection_capture()
            need_restore=True;check(label+' C group selection',script.exports_sync.select_group(ti,ri)==0);gh=obj('getTarget',obj('getCurrentGroup',editor));check(label+' file UUID',call('getUUID',gh)==group['uuid'])
            note_handles=[obj('getNote',gh,[i+1]) for i in range(len(expected))]
            for i in chosen:call('selectNote',sel,[{'__handle__':note_handles[i]}])
            selected=call('getSelectedNotes',sel);selected_handles=[own(v) for v in selected];case['official_selected']=official(selected_handles)
            check(label+' official selected Notes',case['official_selected']==[expected[i] for i in chosen])
            current_request={'ti':ti,'ri':ri,'indices':chosen,'expected':expected,'delta':'16','pitchDelta':1}
            for action in ['before','prepare','move','commit']:
                response=script.exports_sync.step({**current_request,'action':action});state=response.get('after');row={'action':action,'response':response};case['states'].append(row);save()
                check(label+' '+action+' completed','failure' not in response and response['dropped']==0)
                transient=action in ('prepare','move');moved=action in ('move','commit');canonical=[dict(n) for n in expected]
                for i in chosen:
                    if moved:canonical[i].update(pitch=expected[i]['pitch']+1,onset=str(int(expected[i]['onset'])+16))
                check(label+' '+action+' group count',state['groupCount']==(len(chosen) if transient else 0))
                check(label+' '+action+' unrelated counters',state['childCount']==state['trackCount']==0)
                check(label+' '+action+' unfinished',state['unfinished']==int(transient))
                check(label+' '+action+' canonical',[n['canonical'] for n in state['notes']]==canonical)
                visible=canonical if action=='commit' else expected
                check(label+' '+action+' public C',[n['publicC'] for n in state['notes']]==visible)
                row['official']=official(note_handles);check(label+' '+action+' official',row['official']==visible)
                row['official_unfinished']=call('hasUnfinishedEdits',sel);check(label+' '+action+' official unfinished',row['official_unfinished']==transient)
                for i,n in enumerate(state['notes']):check(label+' '+action+f' snapshot {i}',n['active']==int(transient and i in chosen) and (n['clone']!='0x0')==(transient and i in chosen))
            case['history']=[]
            for action in ['undo','redo','undo']:
                response=script.exports_sync.step({**current_request,'action':action});row={'action':action,'response':response};case['history'].append(row);save()
                check(label+' '+action+' succeeded','failure' not in response and response.get('history') and response['dropped']==0)
                wanted=[dict(n) for n in expected]
                if action=='redo':
                    for i in chosen:wanted[i].update(pitch=expected[i]['pitch']+1,onset=str(int(expected[i]['onset'])+16))
                check(label+' '+action+' C',[n['publicC'] for n in response['after']['notes']]==wanted)
                row['official']=official(note_handles);check(label+' '+action+' official',row['official']==wanted)
                check(label+' '+action+' no unfinished',response['after']['groupCount']==0 and not response['after']['unfinished'])
            for h in reversed(handles):rpc('bridge.free',{'handle':h})
            handles.clear();current_request=None;rpc('ui.open_project',{'path':restore.as_posix()})
        check('Frida messages',messages==[]);report['status']='passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if current_request and script:
            try:report['cleanup']=script.exports_sync.step({**current_request,'action':'cleanup'})
            except Exception as exc:report['cleanup_failure']=repr(exc)
        for h in reversed(handles):
            try:rpc('bridge.free',{'handle':h})
            except Exception as exc:report.setdefault('cleanup_failures',[]).append(repr(exc))
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check('identity before restore',snapshot()==report['before'] and process.state()[0]);check('owned path before restore',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
                rpc('ui.open_project',{'path':restore.as_posix()});check('restored path',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if process:
            alive,code=process.state(10000);check('survival 10s',alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages);check('identity unchanged',report.get('before')==report['after'])
        check('source unchanged',report.get('source_sha256')==reads.sha(root/'Synthesizer V Studio 2 Pro - Sample Project.svp'))
        if restore:check('copy unchanged',reads.sha(restore)==report['source_sha256'])
        check('cleanup successful',not report.get('cleanup_failure') and not report.get('cleanup_failures') and 'failure' not in report.get('cleanup',{}));save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'calls':len(report['calls'])}),flush=True)


if __name__=='__main__':main()
