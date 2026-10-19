"""Verify real selected-point prepare/commit, never simulate GUI events.

Uses an ownership-proven sample host. Official bridge handles keep the editor,
selection, reference, group and curve alive. Observes official typed casts;
raw diagnostic reads and native calls run in a synchronous GUI callback.
The curve-only controller methods are distinct from a full GUI drag pipeline.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re

import frida
import probe_automation_overlay as overlay
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads
from test_bridge_live import Process


JS = r"""
const selectionLayout=SELECTION_LAYOUT;
let selectionArmed=false,selectionCasts=[],selectionRaw=null,controllerRequest=null,controllerResult=null,trackedKeyBuffer=null;
const selectionPrepare=new NativeFunction(ptr(selectionLayout.prepare),'void',['pointer'],nativeOptions);
const selectionCommit=new NativeFunction(ptr(selectionLayout.commit),'void',['pointer'],nativeOptions);
const selectionUnfinished=new NativeFunction(ptr(selectionLayout.unfinished),'bool',['pointer'],nativeOptions);
const nativeSelectPoints=new NativeFunction(ptr(selectionLayout.select),'void',['pointer','pointer','pointer'],nativeOptions);
const setBlickCapacity=new NativeFunction(ptr(selectionLayout.capacity),'void',['pointer','int'],nativeOptions);
const hostFree=new NativeFunction(ptr(selectionLayout.free),'void',['pointer'],nativeOptions);
const selectGroupApi=new NativeFunction(adapter.getExportByName('sv_editor_set_current_group'),'int',['pointer','pointer'],nativeOptions);
const editorApi=new NativeFunction(adapter.getExportByName('sv_get_main_editor'),'pointer',[],nativeOptions);
const trackApi=new NativeFunction(adapter.getExportByName('sv_project_get_track'),'pointer',['pointer','int'],nativeOptions);
const refApi=new NativeFunction(adapter.getExportByName('sv_track_get_group_ref'),'pointer',['pointer','int'],nativeOptions);
Interceptor.attach(ptr(evidence.cast.va),{
 onEnter(a){this.capture=selectionArmed && inRange(this.returnAddress,evidence.selectionGetter) &&
  a[2].equals(ptr(selectionLayout.sourceTD)) && a[3].equals(ptr(selectionLayout.td));
  if(this.capture)this.source=a[0].toString();},
 onLeave(v){if(this.capture)selectionCasts.push({source:this.source,typed:v.toString(),tid:Process.getCurrentThreadId()});}
});
for(const kind of ['prepare','commit'])Interceptor.attach(ptr(selectionLayout[kind]),{
 onEnter(a){if(phase)append({kind:'selection.'+kind,phase,label:current,tid:Process.getCurrentThreadId(),self:a[0].toString()});}
});
Interceptor.attach(ptr(selectionLayout.select),{onEnter(a){if(phase)append({kind:'selection.select',phase,label:current,tid:Process.getCurrentThreadId(),
 self:a[0].toString(),type:a[1].readU32(),suffix:a[1].add(8).readPointer().toString(),header:a[2].toString(),buffer:a[2].readPointer().toString(),count:a[2].add(12).readS32()});}});
Interceptor.attach(ptr(selectionLayout.free),{onEnter(a){if(phase==='selectNative' && trackedKeyBuffer && a[0].equals(trackedKeyBuffer) && guiThreads.includes(Process.getCurrentThreadId()))append({kind:'hostFree',phase,label:current,tid:Process.getCurrentThreadId(),buffer:a[0].toString()});}});
function selectionState(){
 const self=selectionRaw, editor=editorApi();
 if(!guiThreads.includes(Process.getCurrentThreadId()) || !self || !self.equals(editor.add(selectionLayout.embedded)) ||
    !self.readPointer().equals(ptr(selectionLayout.vtable)))throw Error('Selection identity/thread mismatch');
 const handle=self.add(selectionLayout.refHandle).readPointer();
 let bound=ptr(0),cell=ptr(0),token=ptr(0);
 if(!handle.isNull()){
  token=handle.add(0x28).readPointer();
  if(!token.isNull() && token.add(8).readS32()!==0){cell=handle.add(0x10).readPointer();bound=cell.readPointer();}
 }
 const count=self.add(selectionLayout.setCount).readS32(),data=self.add(selectionLayout.sets).readPointer(),sets=[];
 if(count<0 || count>128)throw Error('Selection set budget');
 for(let i=0;i<count;i++){
  const set=data.add(i*8).readPointer(),n=set.add(selectionLayout.keyCount).readS32(),keys=[];
  if(n<0 || n>1024)throw Error('Selection key budget');
  const keyData=set.add(selectionLayout.keys).readPointer();
  for(let j=0;j<n;j++)keys.push(keyData.add(j*8).readS64().toString());
  sets.push({raw:set.toString(),type:set.add(selectionLayout.type).readU32(),suffix:set.add(selectionLayout.suffix).readPointer().readUtf8String(),keys});
 }
 return {self:self.toString(),editor:editor.toString(),handle:handle.toString(),cell:cell.toString(),token:token.toString(),bound:bound.toString(),sets,
  unfinished:selectionUnfinished(self),tid:Process.getCurrentThreadId()};
}
const controllerCallback=new NativeCallback(function(){
 const request=controllerRequest;controllerRequest=null;
 const result={request,snapshots:[]};let prepared=false,committed=false;
 current=request.label;events=[];dropped=0;
 try{
  phase='preflight';const before=selectionState();result.before=before;
  const ref=refApi(trackApi(projectApi(),request.ti),request.ri);
  if(before.bound!==ref.toString() || before.unfinished)throw Error('Wrong bound ref or existing edit');
  const selected=before.sets.filter(s=>s.keys.length>0);
  if(request.mode==='inspect') {result.inspected=true;return;}
  if(request.mode==='select'){
   if(selected.length!==0)throw Error('Selection already nonempty');
  }else if(selected.length!==1 || selected[0].type!==8 || selected[0].suffix!=='' || JSON.stringify(selected[0].keys)!==JSON.stringify(request.keys))
   throw Error('Selection does not match requested keys');
  const found=captures.filter(c=>c.label===request.label && c.typed!=='0x0');
  if(found.length!==1)throw Error('No unique official Automation cast');
  const curve=ptr(found[0].typed);lastCurve=curve;result.curve=curve.toString();result.captures=found;
  function snap(name){const s=curveSnapshot(curve,name);s.selection=selectionState();result.snapshots.push(s);}
  snap('before');
  if(events.filter(e=>e.kind==='ownedPoints').length!==result.snapshots[0].count+2)throw Error('Missing preflight getter events');
  const canonical=result.snapshots[0].points;
  if(canonical.length!==request.expected.length || canonical.some((p,i)=>p[0]!==request.expected[i][0] || Math.abs(p[1]-request.expected[i][1])>1e-6) || result.snapshots[0].trees.selected.length!==0)
   throw Error('File/native/C preflight differs');
  if(request.mode==='select'){
   if(!request.keys.length || request.keys.some(k=>!canonical.some(p=>p[0]===k)))throw Error('Nonexistent key');
   const header=Memory.alloc(16),param=Memory.alloc(16);header.writeByteArray(Array(16).fill(0));param.writeByteArray(Array(16).fill(0));
   param.writeU32(8);param.add(8).writePointer(ptr(selectionLayout.empty));
   phase='allocateSelectionKeys';setBlickCapacity(header,request.keys.length);
   const buffer=header.readPointer();let transferred=false;
   try{
    if(buffer.isNull()||header.add(8).readS32()<request.keys.length)throw Error('Host key allocation failed');
    request.keys.forEach((k,i)=>buffer.add(i*8).writeS64(new Int64(k)));header.add(12).writeS32(request.keys.length);
    result.argument={header:header.toString(),buffer:buffer.toString(),count:request.keys.length,suffix:selectionLayout.empty};
    phase='selectNative';trackedKeyBuffer=buffer;transferred=true;nativeSelectPoints(selectionRaw,param,header);trackedKeyBuffer=null;
    result.consumedCount=header.add(12).readS32();snap('selected');result.selected=true;
   }finally{trackedKeyBuffer=null;if(!transferred&&!buffer.isNull()){phase='cleanupSelectionKeys';hostFree(buffer);}}
   return;
  }
  phase='boundary';result.boundary=boundaryApi(projectApi());if(result.boundary!==0)throw Error('History boundary failed');
  phase='prepareController';prepared=true;selectionPrepare(selectionRaw);snap('staged');
  phase='shiftNative';shift(curve,new Int64(request.delta),0);snap('shifted');
  phase='commitController';selectionCommit(selectionRaw);committed=true;snap('committed');
 }catch(error){result.failure=String(error);}
 finally{
  if(prepared&&!committed){phase='cleanupController';selectionCommit(selectionRaw);result.cleanupCommit=true;}
  result.events=events;result.dropped=dropped;phase=null;current=null;controllerResult=result;
 }
},'void',[]);
Object.assign(rpc.exports,{
 armSelection(){selectionArmed=true;selectionCasts=[];},
 selectionCapture(){selectionArmed=false;if(selectionCasts.length!==1||selectionCasts[0].typed==='0x0')throw Error('No unique official selection cast');
  selectionRaw=ptr(selectionCasts[0].typed);return selectionCasts;},
 selectGroup(ti,ri){return selectGroupApi(editorApi(),refApi(trackApi(projectApi(),ti),ri));},
 controller(request){controllerRequest=request;controllerResult=null;
  if(!dispatchApi(controllerCallback,ptr(0))||controllerRequest||!controllerResult)throw Error('GUI callback incomplete');
  return controllerResult;}
});
"""


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid',type=int,required=True)
    parser.add_argument('--owned-report',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--inspect-only',action='store_true')
    args=parser.parse_args();root=reads.ROOT;out=args.out.resolve()
    if out.exists() or not out.is_relative_to(root/'captures'):raise SystemExit('Use new captures directory')
    out.mkdir(parents=True)
    report={'utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','checks':[],'calls':[],'cases':[],
            'limits':['Curve-only selection prepare/commit, not full GUI drag/Note pipeline or parent counters.',
                      'BFE400 native selection input/ownership exercised; official selectPoints BODY and bridge list inputs not exercised.',
                      'Partial2/all4 existing keys; +16 blick and zero value delta. No collisions or general ownership/ABA proof.']}
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    for name,module in [('overlay-owner.py',overlay),('sdk-owner.py',overlay.sdk)]:
        (out/name).write_bytes(Path(module.__file__).read_bytes())
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'path':label,'passed':bool(value)});save()
        if not value:raise RuntimeError(label)
    def rpc(method,params=None):
        allowed={'getMainEditor','getSelection','getSelectedPoints','hasUnfinishedEdits','getCurrentGroup','getCurrentTrack',
                 'getProject','getNoteGroup','getUUID','getTimeOffset','getTarget','getParameter','getType','getAllPoints'}
        if method not in {'sv_get_project_info','ui.open_project','bridge.call','bridge.free'}:raise ValueError(method)
        if method=='bridge.call' and params['method'] not in allowed:raise ValueError(params)
        row={'request':{'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            conn.request('POST','/',json.dumps(row['request']).encode(),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode());frame=json.loads(raw)
            if response.status!=200 or len(raw)>65536 or frame.get('id')!=row['request']['id'] or 'error' in frame:raise RuntimeError(frame)
            return frame['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:conn.close();save()
    def call(method,handle=None,args=None):
        params={'method':method,'args':args or []}
        if handle is not None:params['handle']=handle
        return rpc('bridge.call',params)
    handles=[]
    def obj(method,handle=None,args=None):
        value=call(method,handle,args)
        if not isinstance(value,dict) or type(value.get('__handle__')) is not int:raise RuntimeError(value)
        handles.append(value['__handle__']);return handles[-1]
    def equal(actual,expected):return len(actual)==len(expected) and all(str(a[0])==str(b[0]) and abs(a[1]-b[1])<1e-6 for a,b in zip(actual,expected))
    process=session=script=None;restore=None;need_restore=False;messages=[]
    try:
        report['before']=snapshot();owned_path=args.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership',owned_path.is_relative_to(root/'captures') and report['before']==owned['after'] and args.pid==owned['new_pid'] and
              owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=Process(args.pid);restore=Path(owned['fixture']['copy']).resolve();source=root/'Synthesizer V Studio 2 Pro - Sample Project.svp'
        report.update(ownership=str(owned_path),source_sha256=reads.sha(source),adapter_sha256=reads.sha(root/'adapter/dwmapi.dll'))
        check('DLL hashes',report['adapter_sha256']==reads.sha(process.path.with_name('dwmapi.dll'))==owned['installed_after_sha256'])
        check('byte exact sample',restore.is_relative_to(root/'captures') and reads.sha(restore)==reads.sha(source)==owned['fixture']['sha256'])
        check('loaded copy',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
        fixture=json.loads(restore.read_bytes().rstrip(b'\0'));gi,group=next((i,g) for i,g in enumerate(fixture['library']) if len(g['parameters']['mouthOpening']['points'])>=8)
        refs=[(ti,ri+1,ref) for ti,t in enumerate(fixture['tracks']) for ri,ref in enumerate(t.get('groups',[])) if ref['groupID']==group['uuid']]
        check('unique file reference',len(refs)==1);ti,ri,ref=refs[0]
        flat=group['parameters']['mouthOpening']['points'];expected=[[str(flat[i]),flat[i+1]] for i in range(0,len(flat),2)]
        check('noncolliding delta',all(int(a[0])+16<int(b[0]) for a,b in zip(expected,expected[1:])))
        report.update(target={'ti':ti,'ri':ri,'uuid':group['uuid'],'offset':ref.get('blickOffset',0)},expected=expected)
        batch=root/'captures/revalidation-20261018';auto=batch/'automation-overlay-v1';here=batch/'selected-points-controller-v1'
        paths={'type':batch/'curve-sdk-v2/static/getType_body.json','points':auto/'paths-static-v1/get_all_points.json',
          'cast':batch/'curve-sdk-v2/type-guard/dynamic_cast.json','arrayRelease':batch/'curve-sdk-v1/var-lifetime-static/cleanup_ref.json',
          'stringRelease':batch/'curve-sdk-v1/ownership-v1/static-confirmation-v2/string_cleanup.json',
          'notify':batch/'notification-chain-v1/static-v1/nestedNotify.json','stage':auto/'tree-users-static-v1/tree_stage.json',
          'shift':auto/'tree-users-static-v1/tree_restore.json','commit':auto/'tree-users-static-v1/tree_move.json',
          'prepareController':auto/'selection-static-v1/select_curve_points.json','commitController':auto/'selection-static-v1/commit_selection.json',
          'selectionGetter':here/'selection-static-v3/get_selected_points.json','unfinished':here/'selection-static-v1/has_unfinished.json',
          'selectPointsBody':here/'selection-static-v3/select_points.json','selectPointsNative':here/'selection-static-v3/select_points_native.json',
          'setCapacity':here/'argument-static-v1/reserve_blick_array.json','hostFree':here/'argument-static-v1/host_free.json'}
        evidence={};report['static_evidence']={}
        for key,path in paths.items():
            row=json.loads(path.read_text(encoding='utf-8'));check('static bytes '+key,row['bytes_equal_flat_rva'])
            evidence[key]={'va':row['va'],'end':row['end_va'],'hex':row['bytes_hex']};report['static_evidence'][key]={'path':str(path),'sha256':reads.sha(path)}
        header=(root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        def macro(name):return int(re.search(r'^#define[ \t]+'+name+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16)
        layout={key:macro(name) for key,name in {
          'stage':'SV_VA_AUTO_STAGE_SELECTED','shift':'SV_VA_AUTO_SHIFT_SELECTED','commit':'SV_VA_AUTO_COMMIT_SELECTED',
          'base':'SV_AUTO_FIELD_BASE_TREE','selected':'SV_AUTO_FIELD_OVERLAY_TREE','original':'SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE','working':'SV_AUTO_FIELD_WORKING_TREE',
          'left':'SV_AUTO_NODE_LEFT','parent':'SV_AUTO_NODE_PARENT','right':'SV_AUTO_NODE_RIGHT','nil':'SV_AUTO_NODE_NIL','blick':'SV_AUTO_NODE_BLICK','value':'SV_AUTO_NODE_VALUE',
          'arrayElements':'SV_ARRAY_FIELD_ELEMENTS','arrayCount':'SV_ARRAY_FIELD_COUNT','arrayTag':'SV_THUNK_TAG_ARRAY','int64Tag':'SV_THUNK_TAG_INT64','doubleTag':'SV_THUNK_TAG_DOUBLE'}.items()}
        for key in ('stage','shift','commit','arrayTag','int64Tag','doubleTag'):layout[key]=hex(layout[key])
        selection={key:macro(name) for key,name in {
          'prepare':'SV_VA_SELECTION_STAGE_POINTS','commit':'SV_VA_SELECTION_COMMIT_POINTS','unfinished':'SV_VA_SELECTION_HAS_UNFINISHED',
          'select':'SV_VA_SELECTION_SELECT_POINTS','capacity':'SV_VA_BLICK_ARRAY_SET_CAPACITY','free':'SV_VA_HOST_FREE','empty':'SV_VA_EMPTY_STRING_SINGLETON',
          'embedded':'SV_EDITOR_FIELD_SELECTION','td':'SV_TD_TRACK_SELECTION','sourceTD':'SV_TD_NESTED_OBJECT','vtable':'SV_VT_TRACK_SELECTION',
          'refHandle':'SV_SELECTION_FIELD_REF_HANDLE','sets':'SV_SELECTION_FIELD_POINT_SETS','setCount':'SV_SELECTION_FIELD_SET_COUNT',
          'type':'SV_POINT_SET_FIELD_TYPE','suffix':'SV_POINT_SET_FIELD_SUFFIX','keys':'SV_POINT_SET_FIELD_KEYS','keyCount':'SV_POINT_SET_FIELD_KEY_COUNT'}.items()}
        for key in ('prepare','commit','unfinished','select','capacity','free','empty','td','sourceTD','vtable'):selection[key]=hex(selection[key])
        report.update(layout=layout,selection_layout=selection,gui=window_threads(args.pid))
        javascript=overlay.sdk.JAVASCRIPT.replace('EVIDENCE',json.dumps(evidence)).replace('GUITHREADS',json.dumps(report['gui'])).replace('ADAPTERPATH',json.dumps(str(process.path.with_name('dwmapi.dll'))))
        javascript+=overlay.JS.replace('LAYOUT',json.dumps(layout)).replace('HEADER',json.dumps({'size':16,'data':0,'capacity':8,'count':12}))
        javascript+=JS.replace('SELECTION_LAYOUT',json.dumps(selection));(out/'probe.js').write_text(javascript,encoding='utf-8')
        session=frida.attach(args.pid);script=session.create_script(javascript);script.on('message',lambda m,d:messages.append(m));script.load()
        report['module_identity']=script.exports_sync.identity()
        editor=obj('getMainEditor');sel=obj('getSelection',editor)
        check('initial no unfinished',call('hasUnfinishedEdits',sel) is False)
        script.exports_sync.arm_selection();report['initial_keys']=call('getSelectedPoints',sel,['mouthOpening']);report['selection_cast']=script.exports_sync.selection_capture()
        need_restore=True;check('actual C select group',script.exports_sync.select_group(ti,ri)==0)
        current_ref=obj('getCurrentGroup',editor);current_group=obj('getTarget',current_ref)
        check('official selected UUID',call('getUUID',current_group)==group['uuid']);check('official selected offset',call('getTimeOffset',current_ref)==ref.get('blickOffset',0))
        inspected=script.exports_sync.controller({'mode':'inspect','label':'inspect','ti':ti,'ri':ri});report['inspection']=inspected
        check('inspect successful','failure' not in inspected and inspected.get('inspected') and not inspected['before']['unfinished'])
        check('empty initial point selection',all(not s['keys'] for s in inspected['before']['sets']))
        if not args.inspect_only:
            curve=obj('getParameter',current_group,['mouthOpening'])
            for label,keys in [('partial',[p[0] for p in expected[1:3]]),('all',[p[0] for p in expected])]:
                case={'label':label,'keys':keys};report['cases'].append(case)
                script.exports_sync.arm(label);check(label+' initial type',call('getType',curve)=='mouthOpening')
                case['selection_response']=script.exports_sync.controller({'mode':'select','label':label,'ti':ti,'ri':ri,'keys':keys,'expected':expected})
                selection_result=case['selection_response'];save()
                check(label+' native selection','failure' not in selection_result and selection_result.get('selected') and selection_result['consumedCount']==0)
                check(label+' transferred key buffer freed once',sum(e['kind']=='hostFree' and e['phase']=='selectNative' and e['buffer']==selection_result['argument']['buffer'] for e in selection_result['events'])==1)
                check(label+' selection leaves curve unchanged',equal(selection_result['snapshots'][-1]['points'],expected) and not selection_result['snapshots'][-1]['selection']['unfinished'])
                case['selected_before']=call('getSelectedPoints',sel,['mouthOpening']);check(label+' official selected keys',[str(k) for k in case['selected_before']]==keys)
                script.exports_sync.arm(label);check(label+' type',call('getType',curve)=='mouthOpening')
                result=script.exports_sync.controller({'mode':'edit','label':label,'ti':ti,'ri':ri,'keys':keys,'delta':'16','expected':expected});case['response']=result;save()
                check(label+' controller completed','failure' not in result and len(result['snapshots'])==4 and result['dropped']==0)
                for kind in ('prepare','commit'):check(label+' controller event '+kind,any(e['kind']=='selection.'+kind and e['self']==report['selection_cast'][0]['typed'] for e in result['events']))
                for kind in ('stage','shift','commit'):check(label+' curve event '+kind,any(e['kind']=='native.'+kind and e['curve']==result['curve'] for e in result['events']))
                shifted=sorted([[str(int(t)+16) if t in keys else t,v] for t,v in expected],key=lambda p:int(p[0]));case['shifted_expected']=shifted
                for snap in result['snapshots']:
                    state=snap['stage'];transient=state in ('staged','shifted');logical=shifted if state in ('shifted','committed') else expected
                    check(label+' '+state+' logical',equal(sorted(snap['trees']['base']+snap['trees']['selected'],key=lambda p:int(p[0])),logical))
                    check(label+' '+state+' public C',equal(snap['points'],[] if transient and label=='all' else logical))
                    check(label+' '+state+' unfinished',snap['selection']['unfinished']==transient)
                    active=[s for s in snap['selection']['sets'] if s['keys']]
                    expected_keys=[] if transient else [str(int(k)+16) for k in keys] if state=='committed' else keys
                    check(label+' '+state+' selection keys',[k for s in active for k in s['keys']]==expected_keys)
                    check(label+' '+state+' GUI and bounds',snap['tid'] in report['gui'] and snap['onePast']==-7 and snap['untouched'])
                case['selected_after']=call('getSelectedPoints',sel,['mouthOpening']);check(label+' official moved keys',[str(k) for k in case['selected_after']]==[str(int(k)+16) for k in keys])
                check(label+' official finished',call('hasUnfinishedEdits',sel) is False)
                case['history']=[]
                for op,reference in [('undo',expected),('redo',shifted),('undo',expected)]:
                    row=script.exports_sync.history(op);case['history'].append(row);check(label+' history '+op,row['value'])
                    row['read']=script.exports_sync.read_snapshot(label+'.'+op);row['official']=call('getAllPoints',curve)
                    check(label+' history complete trace '+op,row['read']['dropped']==0 and sum(e['kind']=='ownedPoints' for e in row['read']['events'])==row['read']['snapshot']['count']+2)
                    check(label+' history C '+op,equal(row['read']['snapshot']['points'],reference));check(label+' history official '+op,equal(row['official'],reference))
                # Undo restores model points, not the selection list. Reload the
                # byte-exact copy between cases, releasing every owner first.
                for h in reversed(handles):rpc('bridge.free',{'handle':h})
                handles.clear();rpc('ui.open_project',{'path':restore.as_posix()})
                if label=='partial':
                    editor=obj('getMainEditor');sel=obj('getSelection',editor)
                    check('second initial no unfinished',call('hasUnfinishedEdits',sel) is False)
                    script.exports_sync.arm_selection();call('getSelectedPoints',sel,['mouthOpening']);report['second_selection_cast']=script.exports_sync.selection_capture()
                    check('second C group selection',script.exports_sync.select_group(ti,ri)==0)
                    current_ref=obj('getCurrentGroup',editor);current_group=obj('getTarget',current_ref);curve=obj('getParameter',current_group,['mouthOpening'])
                    check('second selected UUID',call('getUUID',current_group)==group['uuid'])
        check('Frida messages empty',messages==[]);report['status']='inspection_passed' if args.inspect_only else 'passed_with_official_read_limit'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        for h in reversed(handles):
            try:rpc('bridge.free',{'handle':h})
            except Exception as exc:report.setdefault('cleanup_failures',[]).append(repr(exc))
        if script:script.unload()
        if session:session.detach()
        if need_restore:
            try:
                check('identity before restore',snapshot()==report['before'] and process.state()[0])
                check('owned path before restore',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
                rpc('ui.open_project',{'path':restore.as_posix()});check('restored path',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
        if process:
            alive,code=process.state(10000);check('survival 10s',alive and code is None);process.close()
        report.update(after=snapshot(),messages=messages)
        check('identity unchanged',report.get('before')==report['after'])
        check('source unchanged',report.get('source_sha256')==reads.sha(root/'Synthesizer V Studio 2 Pro - Sample Project.svp'))
        if restore:check('copy unchanged',reads.sha(restore)==report['source_sha256'])
        check('owners released',not report.get('cleanup_failures'));save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'cases':len(report['cases'])}),flush=True)


if __name__=='__main__':main()
