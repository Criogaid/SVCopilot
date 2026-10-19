"""Exact-owned scale input/read gate followed by fixed official setter matrix."""
import argparse
import copy
import hashlib
import http.client
import json
from pathlib import Path
import shutil
import subprocess
import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot
from probe_note_attributes_write import model_semantic

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--read-only',action='store_true');p.add_argument('--read-report',type=Path);p.add_argument('--read-gate',type=Path)
    p.add_argument('--matrix',choices=('canonical','coercions'),default='canonical');a=p.parse_args()
    if not a.read_only and not(a.read_report and a.read_gate):p.error('Separate independent read/input gate required')
    batch=BATCH if a.matrix=='canonical' else ROOT/'captures/revalidation-20261018/scale-coercions-v1'
    out=a.out.resolve();assert out.is_relative_to(batch) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','matrix':a.matrix,'mode':'read-only' if a.read_only else 'setter','checks':[],'steps':[],'calls':[],'inputs':[],'restored':False,'pending_remote_completion':False,
       'limits':['Private diagnostic invokes verified closure; no new public scale C writer/catalogue exposure. State/history observations, not per-observer/render/audio or malformed nonobject proof.']}
    process=None;admitted=mutated=False;baseline=None
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,v,w):
        if v!=w:r['difference']={'label':s,'actual':v,'wanted':w}
        check(s,v==w)
    def evidence(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    def rpc(method,params=None):
        same('owner alive',process.state(),(True,None));q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}};row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True;save()
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(q).encode(),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'));frame=json.loads(raw)
            check('RPC '+method,response.status==200 and len(raw)<=65536 and frame.get('id')==q['id'] and 'error' not in frame)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return frame['result']
        finally:conn.close();save()
    def finish():
        if rpc('session.status')['active']:rpc('session.finish')
    def official(pair):
        handles=[]
        def call(method,handle=None,args=None):
            q={'method':method,'args':args or []}
            if handle is not None:q['handle']=handle
            return rpc('bridge.call',q)
        def obj(method,handle=None,args=None):
            h=call(method,handle,args)['__handle__'];handles.append(h);return h
        try:
            pr=obj('getProject');tr=obj('getTrack',pr,[target['track']+1]);ref=obj('getGroupReference',tr,[target['ref']+1]);gr=obj('getTarget',ref)
            same('bridge group identity',call('getUUID',gr),r['uuid']);same('bridge scale',call('getScale',gr),{'type':names[pair[0]],'root':roots[pair[1]]})
        finally:
            for h in reversed(handles):check('bridge handle release',rpc('bridge.free',{'handle':h})['freed'])
            finish()
    def native(label,action='read',mode=None,scale_target=None):
        nonlocal mutated
        same(label+' listener',snapshot(),owner['after']);finish();i=len(r['steps']);request=out/f'{i:03d}-request.json';output=out/f'{i:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'expectedPath':owner['fixture']['copy'],'output':str(output),'extended':True,'voiceState':True,'localDatabase':True,'groupScaleRead':True,
           'ranges':ranges,'scaleTarget':scale_target or target,'attributeTarget':target}
        if mode:q['scaleMode']=mode
        request.write_text(json.dumps(q)+'\n',encoding='utf-8');row={'label':label,'request':str(request),'request_sha256':sha(request)};r['steps'].append(row)
        r['pending_remote_completion']=True;mutated=mutated or (action=='scale' and mode not in ('admit','coerce-admit','inspect'));save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        if output.exists():row.update(output=str(output),output_sha256=sha(output))
        check(label+' terminal/unload',run.returncode==0 and not r['pending_remote_completion'] and 'run terminal 0\n' in run.stdout);v=load(output)
        same(label+' status',[v['snapshotValid'],v['setupStatus'],v['status'],v['cleanupStatus']],[True,0,0,0]);check(label+' GUI',v['pid']==r['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
        same(label+' range count',len(ranges),len(v['loadedByteChecks']))
        for expected,actual in zip(ranges,v['loadedByteChecks']):check(label+' original '+expected['label'],actual['match'] and actual['actualHex']==expected['hex'])
        save();print(label+' terminal/readback checked',flush=True);return v
    def expected(pair,delta=0):
        result=copy.deepcopy(baseline)
        for tr in result:
            for ref in tr['refs']:
                if ref['uuid']==r['uuid']:ref['musicalScaleRaw'].update(type=pair[0],root=pair[1]);ref['notes'][0]['pitch']+=delta
        return result
    def preserved(label,s,pair,delta=0):same(label+' full model',model_semantic(s['tracks']),model_semantic(expected(pair,delta)))
    try:
        owner=evidence(a.owned_report);audit=evidence(batch/'host-before-v1.json');same('owned listener',snapshot(),owner['after'])
        check('detached owned host',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process))
        same('current creation matches audited reference',r['creation_filetime'],audit['creation_filetime']);check('audited identity',audit['before']==audit['after']==owner['after'] and audit['status']=='read_only_transport_passed')
        fixture=evidence(owner['fixture']['copy']);library={g['uuid']:g for g in fixture['library']}
        for path in (owner['fixture']['copy'],owner['fixture']['source']):same('file '+path,sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('adapter '+str(path),sha(path),owner['installed_after_sha256'])
        target=selected=None
        for ti,tr in enumerate(fixture['tracks']):
            for ri,ref in enumerate([tr['mainRef']]+tr['groups']):
                group=tr['mainGroup'] if ri==0 else library[ref['groupID']]
                if group['notes'] and target is None:target={'track':ti,'ref':ri};selected=group
        check('attached sample target',target is not None);r.update(target=target,uuid=selected['uuid'])
        static=evidence(BATCH/'static-replay-v1/report.json');check('scale static gate',static['status']=='passed_scale_setter_static' and all(v['passed'] for v in static['checks']))
        for row in static['inputs']:same('retained static '+row['path'],sha(row['path']),row['sha256'])
        names=static['type_names'];roots=static['root_names'];scale=selected.get('musicalScale',{'type':'Major','root':'C'});original=[names.index(scale['type']),roots.index(scale['root'])];r['original']=original
        helpers=a.helpers.resolve();build=evidence(helpers/'report.json');check('dedicated scale helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write','scale-setters'])
        for row in build['sources']+build['outputs']:same('frozen helper '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        ranges=copy.deepcopy(static['ranges']);input_static=evidence(ROOT/'captures/revalidation-20261018/note-attributes-v1/input-static-replay-v1/report.json')
        if a.matrix=='coercions':
            coercions=evidence(batch/'static-replay-v1/report.json');check('scale coercion static gate',coercions['status']=='passed_scale_coercion_static' and all(v['passed'] for v in coercions['checks']))
            for row in coercions['inputs']:same('retained coercion static '+row['path'],sha(row['path']),row['sha256'])
            for row in coercions['ranges']:
                if row['address'] not in {v['address'] for v in ranges}:ranges.append(row)
        for row in input_static['ranges']:
            if row['address'] not in {v['address'] for v in ranges}:ranges.append(row)
        same('loaded sample',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(Path(owner['fixture']['copy']).resolve()))
        admitted=True;v=native('baseline');baseline=copy.deepcopy(v['before']['tracks']);r['baseline']=baseline;preserved('baseline',v['after'],original);official(original)
        if a.read_only:
            mode='coerce-admit' if a.matrix=='coercions' else 'admit'
            v=native('admit','scale',mode);same('admission entire snapshot',v['before'],v['after']);preserved('admit',v['after'],original)
            info=v['scaleProbe'];check('native admission complete',info['status']==info['finishStatus']==0 and len(info['typedCalls'] if a.matrix=='coercions' else info['admission'])==(18 if a.matrix=='coercions' else 5) and not info['calls'])
            v=native('main-admit','scale',mode,{'track':0,'ref':0});same('main admission entire snapshot',v['before'],v['after']);preserved('main admit',v['after'],original)
            final=native('final');preserved('final',final['after'],original);r.update(status='passed_scale_coercion_input_reads' if a.matrix=='coercions' else 'passed_scale_input_read_admission',restored=True);return
        reads=evidence(a.read_report);gate=evidence(a.read_gate);check('closed independent scale read/input gate',reads['status']==('passed_scale_coercion_input_reads' if a.matrix=='coercions' else 'passed_scale_input_read_admission') and reads['restored'] and not reads['pending_remote_completion'] and reads['creation_filetime']==r['creation_filetime'] and gate['status']==('passed_raw_scale_coercion_input_reads' if a.matrix=='coercions' else 'passed_raw_scale_input_reads') and all(v['passed'] for v in gate['checks']))
        for row in gate['inputs']:same('read admission retained '+row['path'],sha(row['path']),row['sha256'])
        if a.matrix=='coercions':
            for label,scale_target in (('coercions',target),('main-coercions',{'track':0,'ref':0})):
                v=native(label,'scale','coercions',scale_target);preserved(label,v['after'],original);same(label+' whole restored snapshot',v['before'],v['after'])
            finish();rpc('ui.open_project',{'path':owner['fixture']['copy']});v=native('final-restored');preserved('final native reopen',v['after'],original)
            same('final clean history',[v['after']['history']['count'],v['after']['history']['cursor']],[0,0]);r.update(status='passed_scale_coercion_matrix',restored=True);mutated=False;return
        for mode in ('matrix','pending'):
            v=native(mode,'scale',mode);preserved(mode,v['after'],original);same(mode+' whole restored snapshot',v['before'],v['after'])
            if mode=='matrix':
                v=native('main-matrix','scale','matrix',{'track':0,'ref':0});preserved('main matrix',v['after'],original);same('main matrix whole restored snapshot',v['before'],v['after'])
        v=native('seed','scale','seed');preserved('seed',v['after'],[8,6],1);same('single Note undo transaction',v['after']['history']['cursor'],v['before']['history']['cursor']+1);official([8,6])
        for action,label,delta in (('undo','undo',0),('redo','redo',1),('undo','undo-again',0)):
            v=native(label,action);preserved(label,v['after'],[8,6],delta)
            v=native(label+'-inspect','scale','inspect');preserved(label+' inspect',v['after'],[8,6],delta);official([8,6])
        finish();rpc('ui.open_project',{'path':owner['fixture']['copy']});v=native('final-restored');preserved('final native reopen',v['after'],original)
        same('final clean history',[v['after']['history']['count'],v['after']['history']['cursor']],[0,0]);r.update(status='passed_scale_setters_matrix',restored=True);mutated=False
    except Exception as exc:r.update(status='failed',failure=repr(exc));raise
    finally:
        if admitted and not r['pending_remote_completion'] and process and process.state()==(True,None):
            try:
                finish()
                if mutated:
                    rpc('ui.open_project',{'path':owner['fixture']['copy']});v=native('failure-restored');preserved('failure restore',v['after'],original);r['restored']=True
                for path in (owner['fixture']['copy'],owner['fixture']['source']):same('final fixture '+path,sha(path),owner['fixture']['sha256'])
                same('survived10 seconds',process.state(10000),(True,None))
            except Exception as exc:r['cleanup_failure']=repr(exc)
        if process:process.close()
        save();print(json.dumps({'status':r['status'],'steps':len(r['steps']),'restored':r['restored'],'pending':r['pending_remote_completion']}),flush=True)
if __name__=='__main__':main()
