"""Exact-owned fixed-tree FX closure admission and scoped mutation matrix.

Uses the native worker/GUI transport and exported full C getter. Native FX
mutation invokes the verified official closure, not a new public C setter.
No hooks, arbitrary dictionaries, raw host-model writes or source-file edits.
"""
import argparse
import copy
import hashlib
import http.client
import json
from pathlib import Path
import shutil
import struct
import subprocess
import math

import probe_track_removal_native as transport
from probe_track_retention import fx_values
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/fx-setters-v1'
ALL=(1<<26)-1
BOOLS={0,5,17,21}

def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def f32(value):return struct.unpack('<f',struct.pack('<f',value))[0]
def stored(values):return [bool(v) if i in BOOLS else int(v) if i==22 else f32(v) for i,v in enumerate(values)]
def history(state):return {k:v for k,v in state['history'].items() if k!='windowTitle'}


def fx_ranges():
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    ranges={};evidence=[]
    def function(path):
        row=load(path);start,end=int(row['va'],16),int(row['end_va'],16)
        assert bytes.fromhex(row['bytes_hex'])==image[start-0x140000000:end-0x140000000]
        ranges[start]={'address':start,'label':row['label'],'hex':row['bytes_hex']};evidence.append({'path':str(path),'sha256':sha(path)})
    for directory in ('static-v1','static-v2','input-static-v1','input-static-v2','input-tag-static-v1','input-scalar-static-v1'):
        index=load(BATCH/directory/'index.json')
        for row in index['functions']:function(BATCH/directory/(row['label']+'.json'))
        for table in index['tables']:
            address=int(table['va'],16);raw=bytes.fromhex(table['bytes_hex'])
            assert raw==image[address-0x140000000:address-0x140000000+len(raw)]
            ranges[address]={'address':address,'label':'tag-or-closure-prefix-'+hex(address),'hex':table['bytes_hex']}
        evidence.append({'path':str(BATCH/directory/'index.json'),'sha256':sha(BATCH/directory/'index.json')})
    base=ROOT/'captures/revalidation-20261018'
    for relative in ('mixer-setters-v1/static-v3/mixerCopy.json','mixer-setters-v1/static-v3/actionUndo.json',
                     'mixer-setters-v1/static-v3/actionRedo.json','mixer-setters-v1/static-v3/actionFirstPerform.json',
                     'notification-chain-v1/static-v1/projectNewUndo.json',
                     'fx-sdk-v1/static-v1/fx_body.json','fx-sdk-v1/static-v1/fx_builder.json','fx-sdk-v1/static-v2/fx_filter.json',
                     'fx-sdk-v1/static-v3/cast.json'):
        function(base/relative)
    assert len(ranges)<=64
    return list(ranges.values()),evidence


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','out'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('reads','read-gate'):p.add_argument('--'+name,type=Path)
    p.add_argument('--public',action='store_true',help='Accept the deployed complete v2 C setter; reuse the native schema evidence')
    p.add_argument('--read-only',action='store_true');p.add_argument('--admission-report',type=Path);p.add_argument('--admission-gate',type=Path)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures' if a.public else BATCH) and not out.exists()
    if not a.public and not(a.reads and a.read_gate):p.error('Native diagnostic mode requires reads/read-gate')
    if not a.public and not a.read_only and not(a.admission_report and a.admission_gate):p.error('Mutation requires completed independent tree admission report and gate')
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','mode':'read-only' if a.read_only else 'scoped-native-matrix','checks':[],'steps':[],'calls':[],
            'limits':['Fixed diagnostic native closure input, not public legacy C FX setter support.',
                      'Own Identifier release operations and tree poisoning, not global exact refcount/free or arbitrary input lifetimes.',
                      'Captured model/history and official/C values; no per-callback trace, painting or audible DSP proof.']}
    process=owner=fixture_path=baseline=None;admitted=pending=mutated=restored=False
    def save():
        report.update(pending_remote_completion=pending,restored=restored)
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    def check(label,value,wanted=True):
        ok=value==wanted;report['checks'].append({'label':label,'passed':ok})
        if not ok:report['difference']={'label':label,'actual':value,'expected':wanted};save();raise AssertionError(label)
    def rpc(method,params=None,error=None):
        nonlocal pending
        check('exact owned process alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}};row={'request':q};report['calls'].append(row)
        connection=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        pending=True;save()
        try:
            connection.request('POST','/',json.dumps(q).encode(),{'Content-Type':'application/json'})
            response=connection.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode())
            frame=json.loads(raw);check('RPC envelope '+method,response.status==200 and len(raw)<=65536 and frame.get('id')==q['id'])
            pending=False;check('RPC error '+method,frame.get('error',{}).get('code'),error)
            return frame['result'] if error is None else frame['error']
        finally:
            connection.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row)+'\n')
    def finish(label):
        if rpc('session.status')['active']:check(label+' finish',rpc('session.finish')['ok'])
        check(label+' inactive',rpc('session.status')['active'],False)
    def native(label,action='read',query=None,explicit=False,status=0):
        nonlocal pending,mutated
        check(label+' current identity',snapshot(),owner['after']);finish(label+' before')
        index=len(report['steps']);request=out/f'{index:03d}-request.json';target=out/f'{index:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'expectedPath':str(fixture_path),'output':str(target),
           'explicit':explicit,'extended':True,'voiceState':True,'localDatabase':True,'ranges':ranges}
        if query is not None:q['fxWrite']=query
        request.write_text(json.dumps(q)+'\n',encoding='utf-8');row={'label':label,'request':str(request),'request_sha256':sha(request)};report['steps'].append(row)
        pending=True;mutated=mutated or action=='fx-public' or action=='fx' and query['mode']=='invoke';save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                            str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):pending=False
        check(label+' remote terminal',run.returncode==0 and not pending and 'run terminal 0\n' in run.stdout)
        value=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' native snapshot/status',[value['snapshotValid'],value['setupStatus'],value['status'],value['cleanupStatus']],[True,0,status,0])
        check(label+' GUI affinity',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'])
        check(label+' loaded range count',len(value['loadedByteChecks']),len(ranges))
        for requested,actual in zip(ranges,value['loadedByteChecks']):check(label+' loaded '+requested['label'],[actual['match'],actual['actualHex']],[True,requested['hex']])
        finish(label+' after');print(label+' terminal/readback checked',flush=True);return value
    def model(label,state,wanted):check(label+' complete captured model',state['tracks'],wanted)
    def official_fx(wanted):
        def call(method,handle=None,args=None):
            q={'method':method,'args':args or []}
            if handle is not None:q['handle']=handle
            return rpc('bridge.call',q)
        handles=[]
        try:
            project=call('SV.getProject')['__handle__'];handles.append(project)
            track=call('Project.getTrack',project,[1])['__handle__'];handles.append(track)
            mixer=call('Track.getMixer',track)['__handle__'];handles.append(mixer)
            check('official FX exact f32 values',fx_values(call('TrackMixer.getFxParams',mixer)),wanted)
        finally:
            for handle in reversed(handles):check('free official handle',rpc('bridge.free',{'handle':handle})['freed'])
            finish('official FX')
    def query(values,mask=ALL,mode='invoke',target='valid'):
        return {'track':0,'mask':mask,'mode':mode,'target':target,'values':values}
    try:
        owner=load(a.owned_report);check('owned detached deployment',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('owned identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),ownership={'path':str(a.owned_report.resolve()),'sha256':sha(a.owned_report)})
        fixture_path=Path(owner['fixture']['copy']);fixture=load(fixture_path)
        for path in (fixture_path,Path(owner['fixture']['source'])):check('fixture '+str(path),sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('deployed DLL '+str(path),sha(path),owner['installed_after_sha256'])
        if not a.public:
            reads=load(a.reads);gate=load(a.read_gate)
            check('independent earlier C/file gate',reads['status']=='passed' and reads['pid']==report['pid'] and reads['creation_filetime']==report['creation_filetime'] and
                  reads['pending_remote_completion'] is False and gate['status']=='passed_raw_playback_read_replay' and not gate['pending'] and all(c['passed'] for c in gate['checks']))
            report['reads']={'path':str(a.reads.resolve()),'sha256':sha(a.reads)};report['read_gate']={'path':str(a.read_gate.resolve()),'sha256':sha(a.read_gate)}
        helpers=a.helpers.resolve();build=load(helpers/'report.json');check('frozen helper build',build['status']=='passed' and build['features']==['fx'])
        for row in build['sources']+build['outputs']:check('helper source/output '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        if not a.read_only and not a.public:
            admission=load(a.admission_report);admission_gate=load(a.admission_gate)
            check('closed independently replayed tree admission',admission['status']=='passed_readonly_fixed_fx_tree' and admission['restored'] and not admission['pending_remote_completion'] and
                  admission_gate['status']=='passed_raw_fixed_fx_tree_admission' and all(c['passed'] for c in admission_gate['checks']) and
                  admission['helper_build']==report['helper_build'] and admission['creation_filetime']==report['creation_filetime'])
            for item in admission_gate['inputs']:check('admission retained input '+item['path'],sha(item['path']),item['sha256'])
            report['admission']={'path':str(a.admission_report.resolve()),'sha256':sha(a.admission_report)}
            report['admission_gate']={'path':str(a.admission_gate.resolve()),'sha256':sha(a.admission_gate)}
        ranges,report['static_evidence']=fx_ranges();admitted=True
        first=native('baseline');baseline=copy.deepcopy(first['before']['tracks']);report['baseline']=baseline
        if a.public:
            from probe_factory_arities import file_projection
            file_projection(first['before'],fixture,lambda label,ok:check(label,ok))
        else:check('fresh complete model equals independently file-backed gate',baseline,reads['baseline'])
        model('baseline after',first['after'],baseline)
        check('fresh empty history',[first['before']['history']['count'],first['before']['history']['cursor']],[0,0])
        for index,track in enumerate(fixture['tracks']):
            check('file FX exact float projection '+str(index),baseline[index]['mixer']['fxValues'],stored(fx_values(track['mixer']['fxParams'])))
        original=baseline[0]['mixer']['fxValues']
        official_fx(original)
        if a.public:
            report['mode']='exported-v2-C'
            report['limits']=['Complete exported C v2 writes, reads, captured model/history and official getter; no audible DSP or arbitrary stale/lifetime proof.',
                              'Legacy schema is incompatible; flat bridge/legacy arguments cannot carry the nested native setter input.']
            report['sources']={str(path):sha(path) for path in (
                ROOT/'sdk/backend/live/sv_fx.c',ROOT/'sdk/backend/live/sv_fx_input.h',
                ROOT/'sdk/backend/live/sv_scalar_setters.cpp',ROOT/'sdk/core/sv_fx_contract.h',ROOT/'sdk/include/sv_sdk.h')}
            changed=[True,-.375,.625,22.25,-3.125,True,241.75,3.25,1.125,1234.5,-2.5,2.25,8765.25,4.75,.875,88.5,-1.25,True,.125,7.5,-18.25,True,2,.075,2.75,.375]
            endpoints=changed.copy();endpoints[8]=endpoints[24]=f32(.1);endpoints[23]=f32(.2)
            for label,values,explicit in [('C-full-change',changed,False),('C-stored-endpoints',endpoints,True),('C-equal-roundtrip',original,False)]:
                wanted=copy.deepcopy(baseline);wanted[0]['mixer']['fxValues']=stored(values)
                item=native(label,'fx-public',query(values),explicit=explicit);info=item['fxPublic']
                check(label+' C success/input ownership',[info['status'],info['inputUnchanged']],[0,True])
                check(label+' session ownership',[info['activeBefore'],info['activeAfter']],[explicit,explicit])
                check(label+' undo/finish bookkeeping',info['commitsAfter']-info['commitsBefore'],1 if explicit else 2)
                model(label+' before',item['before'],baseline);model(label+' after',item['after'],wanted)
                check(label+' history action',item['after']['history']['cursor'],item['before']['history']['cursor']+1)
                official_fx(wanted[0]['mixer']['fxValues'])
                for action,expected in [('undo',baseline),('redo',wanted),('undo',baseline)]:
                    value=native(label+'-'+action,action);model(label+' '+action,value['after'],expected)
                    check(label+' '+action+' cursor',value['after']['history']['cursor'],value['before']['history']['cursor']+(-1 if action=='undo' else 1))
            for label,update,code in [('range',{'values':original[:3]+[4.99]+original[4:]},-3),
                                      ('endpoint-neighbor',{'values':original[:23]+[math.nextafter(f32(.2),math.inf)]+original[24:]},-3),
                                      ('nan',{'invalid':'nan'},-3),('null',{'target':'null'},-2),('wrong',{'target':'wrong'},-3)]:
                item=native('C-reject-'+label,'fx-public',{**query(original),**update});info=item['fxPublic']
                check(label+' C rejection/input preserved',[info['status'],info['inputUnchanged']],[code,True])
                check(label+' no session/history bookkeeping',info['commitsBefore'],info['commitsAfter'])
                model(label+' unchanged',item['after'],baseline);check(label+' unchanged history',history(item['before']),history(item['after']))
            # Flat RPCs cannot safely express the nested DynamicObject schema.
            rpc('bridge.call',{'method':'TrackMixer.setFxParams','args':[1]},error=-32601)
            rpc('invoke.chain',{'steps':'TrackMixer.setFxParams:d=1'},error=-32001)
            finish('C matrix restore');rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('C-final-restored');model('C full native reopen',final['after'],baseline)
            check('C restored clean history',[final['after']['history']['count'],final['after']['history']['cursor']],[0,0])
            restored=True;mutated=False;report['status']='passed_exported_fx_v2_setter';return
        if a.read_only:
            for label,mask in [('full-tree',ALL),('room-one',1<<3),('filter-one',1<<10),('reverb-one',1<<22),('empty-tree',0)]:
                item=native(label,'fx',query(original,mask,'admit'));model(label+' before',item['before'],baseline);model(label+' after',item['after'],baseline)
                check(label+' history retained',history(item['before']),history(item['after']))
                info=item['fxWrite'];check(label+' not invoked',info['called'],False)
                check(label+' owned keys released',info['keysCreated'],info['keysReleased'])
                check(label+' tree GUI',info['gui'],item['guiBefore'])
                check(label+' pending kept zero',[info['pendingBefore'],info['pendingAfter']],[0,0])
            final=native('readonly-restored');model('readonly final',final['after'],baseline)
            restored=True;report['status']='passed_readonly_fixed_fx_tree';save();return
        legacy=native('legacy-unsupported','fx',query(original,mode='legacy'),status=-6)
        model('legacy no effect',legacy['after'],baseline);check('legacy history retained',history(legacy['before']),history(legacy['after']))
        changed=[True,-.375,.625,22.25,-3.125,True,241.75,3.25,1.125,1234.5,-2.5,2.25,8765.25,4.75,.875,88.5,-1.25,True,.125,7.5,-18.25,True,2,.075,2.75,.375]
        lower=[False,-1.,-1.,5.,-15.,False,25.,-24.,.1,25.,-24.,.1,25.,-24.,.1,20.,-24.,False,0.,1.,-70.,False,0,0.,.1,0.]
        upper=[True,1.,1.,30.,15.,True,19500.,24.,18.,19500.,24.,18.,19500.,24.,18.,20000.,24.,True,.5,40.,12.,True,2,.2,10.,1.]
        cases=[('full-change',changed,ALL,False),('all-lower',lower,ALL,False),('all-upper',upper,ALL,False),
               ('equal-full',original,ALL,False),('explicit-sparse',changed,(1<<3)|(1<<10)|(1<<22),True),('empty-noop',original,0,False)]
        for label,values,mask,explicit in cases:
            wanted=copy.deepcopy(baseline);fx=stored(values)
            for i in range(26):
                if mask&(1<<i):wanted[0]['mixer']['fxValues'][i]=fx[i]
            item=native(label,'fx',query(values,mask),explicit=explicit);info=item['fxWrite']
            model(label+' before',item['before'],baseline);model(label+' after',item['after'],wanted)
            check(label+' native VOID',[info['called'],info['resultTag'],info['treeUnchangedAcrossCall']],[True,0x1415C0CC0,True])
            check(label+' owned key balance',info['keysCreated'],info['keysReleased'])
            check(label+' explicit retention',info['activeAfterCall'],explicit)
            # The exported counter includes newUndoRecord bookkeeping (+1)
            # as well as an implicitly owned finish callback (+1).
            check(label+' boundary plus finish counter',info['commitsAfter']-info['commitsBefore'],1 if explicit else 2)
            check(label+' history increments',item['after']['history']['cursor'],item['before']['history']['cursor']+1)
            official_fx(wanted[0]['mixer']['fxValues'])
            for action,expected in [('undo',baseline),('redo',wanted),('undo',baseline)]:
                value=native(label+'-'+action,action);model(label+' '+action,value['after'],expected)
                check(label+' '+action+' cursor',value['after']['history']['cursor'],value['before']['history']['cursor']+(-1 if action=='undo' else 1))
                official_fx(expected[0]['mixer']['fxValues'])
        finish('matrix restore');rpc('ui.open_project',{'path':str(fixture_path)})
        final=native('final-restored');model('full native reopen',final['after'],baseline)
        check('restored empty history',[final['after']['history']['count'],final['after']['history']['cursor']],[0,0])
        restored=True;mutated=False;report['status']='passed_scoped_native_fx_setter_matrix'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if admitted and not pending and process and process.state()==(True,None):
            try:
                finish('final session')
                if mutated and baseline is not None:
                    rpc('ui.open_project',{'path':str(fixture_path)});cleanup=native('failure-restored')
                    model('failure recovery',cleanup['after'],baseline);check('failure restored history',cleanup['after']['history']['cursor'],0);restored=True;mutated=False
                for path in (fixture_path,Path(owner['fixture']['source'])):check('unmodified final fixture '+str(path),sha(path),owner['fixture']['sha256'])
            except Exception as exc:report['cleanup_failure']=repr(exc)
        if process:process.close()
        save();print(json.dumps({'status':report['status'],'steps':len(report['steps']),'restored':restored,'pending':pending}),flush=True)


if __name__=='__main__':main()
