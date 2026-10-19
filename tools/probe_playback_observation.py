"""Read and test seek consumer state using native GUI snapshots, without hooks."""
import argparse
import copy
from fractions import Fraction
import http.client
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
from probe_playback_reads import ROOT,BATCH,load,sha,number,transport
from probe_track_retention import equal
from revalidate_live_readonly import snapshot

def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]

def observation_ranges(transport_read=False,init_read=False):
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert sha(ROOT/'captures/synthv-unpacked-fixed.exe')=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    files=[('static-v1',name) for name in ('getStatusClosure','getStatusBody','getPlayheadClosure','getPlayheadBody','seekClosure','seekBody','PLAYBACK_HEAD_NATIVE')]
    files += [('control-sample-static-v1',name) for name in ('samplePositionGet','samplePositionSet')]
    files += [('control-stream-static-v1','streamSetPosition'),('control-embedded-static-v2','sourceReset'),('control-embedded-static-v2','positionReset')]
    files += [('notification-static-v3',name) for name in ('notifyNested','nestedPath','dispatchOperation','eventConsumer_140a80b10','eventConsumer_140dab1f0','eventConsumer_140ccdda0')]
    files += [('notification-static-v2','consumerUpdateCCDA90'),('notification-event-fields-v1','seekScrollConsumer')]
    if transport_read:
        files=[('static-v1',name) for name in ('getStatusClosure','getStatusBody','getPlayheadClosure','getPlayheadBody',
            'playClosure','playBody','pauseClosure','pauseBody','PLAYBACK_HEAD_NATIVE','PLAYBACK_PLAY_NATIVE','PLAYBACK_PAUSE_NATIVE')]
        files += [('static-v2','pauseFallback')]
        files += [('transport-dependencies-static-v1',name) for name in ('nativeRootLookup','audioWrapperCtor','audioWrapperPrepare')]
        files += [('transport-dependencies-static-v3',name) for name in ('streamSuspend','streamStop','streamResume','audioWrapperInit')]
        files += [('notification-static-v3',name) for name in ('eventConsumer_140a80b10','eventConsumer_140dab1f0')]
        files += [('notification-static-v2','consumerUpdateCCDA90'),('notification-event-fields-v1','seekScrollConsumer')]
    if init_read:
        files += [('init-dependencies-static-v1',name) for name in ('sampleInit','streamInit','sourceInit','positionInit')]
    ranges={};evidence=[]
    for folder,label in files:
        path=BATCH/folder/(label+'.json');row=load(path);ea=int(row['va'],16)
        ranges[ea]={'address':ea,'label':label,'hex':row['bytes_hex']}
        evidence.append({'path':str(path),'sha256':sha(path)})
    table_phases=('transport-dependencies-static-v1','transport-dependencies-static-v3') if transport_read else ('control-sample-static-v1','control-stream-static-v1','control-embedded-static-v1')
    if init_read:table_phases+=('init-dependencies-static-v1',)
    for folder in table_phases:
        path=BATCH/folder/'index.json'
        for row in load(path)['tables']:
            ea=int(row['va'],16);ranges[ea]={'address':ea,'label':'interface-'+row['va'],'hex':row['bytes_hex']}
        evidence.append({'path':str(path),'sha256':sha(path)})
    path=BATCH/'notification-observation-static-v1/layout.json'
    for row in load(path)['regions']:ranges[row['address']]=row
    evidence.append({'path':str(path),'sha256':sha(path)})
    for row in ranges.values():
        ea=row['address'];raw=bytes.fromhex(row['hex'])
        assert raw==image[ea-0x140000000:ea-0x140000000+len(raw)]
    assert len(ranges)<=64
    return list(ranges.values()),evidence

def panel(state):
    rows=[row['timeDisplay'] for vector in state['playbackObservation']['lists'] for row in vector['rows'] if 'timeDisplay' in row]
    assert len(rows)==1 and rows[0]['readable'] and rows[0]['playback']==state['playbackRead']['object']
    return rows[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--mutate',action='store_true');p.add_argument('--read-gate',type=Path)
    p.add_argument('--transport-read',action='store_true',help='Only read play/pause dependency fields and loaded functions')
    p.add_argument('--init-read',action='store_true',help='Also read init context/embedded methods; implies transport-read')
    p.add_argument('--deployed-artifact',type=Path,help='Captured DLL matching the exact owned deployment, for predeploy reads')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    if a.init_read:a.transport_read=True
    if a.transport_read and a.mutate:p.error('--transport-read cannot mutate')
    if a.deployed_artifact and not (a.transport_read and not a.mutate):p.error('Captured deployment applies to readonly transport only')
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','mode':'init-read' if a.init_read else 'transport-read' if a.transport_read else 'seek' if a.mutate else 'read','calls':[],'steps':[],'checks':[],
            'limits':['Consumer-state observations only; no callback entry/exit, painting or audio proof.',
                      'Paused single-tempo sample and selected exact positions; no arbitrary time-axis/extreme/pending/stale proof.']}
    pending=dirty=admitted=restored=False;process=None;baseline=None;current=None
    def save():
        report.update(pending_remote_completion=pending,restored=restored)
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,actual,wanted=True):
        ok=equal(actual,wanted);report['checks'].append({'label':label,'passed':ok})
        if not ok:report['difference']={'label':label,'actual':actual,'expected':wanted};save();raise AssertionError(label)
    def rpc(method,params=None):
        check('exact process alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':q};report['calls'].append(row);conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'))
            result=json.loads(raw);check('RPC '+method,response.status==200 and len(raw)<=65536 and result.get('id')==q['id'] and 'error' not in result)
            return result['result']
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
    def finish(label):
        if rpc('session.status')['active']:check(label+' finish',rpc('session.finish')['ok'])
        check(label+' inactive',rpc('session.status')['active'],False)
    def native(label,seconds=None,explicit=False,expected_status=0):
        nonlocal pending,dirty
        check(label+' identity',snapshot(),owner['after']);finish(label+' before')
        n=len(report['steps']);request,target=out/f'{n:03d}-request.json',out/f'{n:03d}-native.json'
        q={'action':'read' if seconds is None else 'seek','argument':'project','index':0,'explicit':explicit,
           'extended':True,'voiceState':True,'localDatabase':True,'playbackRead':True,'playbackObservation':True,
           'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}
        if a.transport_read:q['playbackTransportRead']=True
        if a.init_read:q['playbackInitRead']=True
        if seconds is not None:q['playbackSeek']={'bits':bits(seconds),'target':'valid','cold':False}
        request.write_text(json.dumps(q)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request)};report['steps'].append(row)
        pending=True;dirty=dirty or (seconds is not None and expected_status==0);save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):pending=False
        check(label+' native terminal',run.returncode==0 and not pending and 'run terminal 0\n' in run.stdout)
        result=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' native status',[result[k] for k in ('snapshotValid','setupStatus','status','cleanupStatus')],[True,0,expected_status,0])
        check(label+' GUI identity',result['pid']==report['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        check(label+' loaded ranges',len(result['loadedByteChecks']),len(ranges))
        for requested,observed in zip(ranges,result['loadedByteChecks']):check(label+' bytes '+requested['label'],[observed['match'],observed['actualHex']],[True,requested['hex']])
        finish(label+' after')
        return result
    def stable(label,state):
        check(label+' tracks',state['tracks'],baseline['tracks'])
        check(label+' history',{k:v for k,v in state['history'].items() if k!='windowTitle'},{k:v for k,v in baseline['history'].items() if k!='windowTitle'})
        observation=state['playbackObservation'];check(label+' listeners',[observation['mainListenerCount'],observation['uiListenerCount']],[1,1])
        check(label+' same listener identities',observation['lists'],baseline['playbackObservation']['lists']) if not a.mutate else None
        check(label+' same time display',panel(state)['object'],panel(baseline)['object'])
        if a.transport_read:
            check(label+' transport dependencies unchanged',state['playbackTransport'],baseline['playbackTransport'])
            check(label+' native root same document',state['playbackTransport']['root'],state['playbackObservation']['document'])
    def expected(label,state,seconds):
        raw=state['playbackRead'];check(label+' paused',[raw['rawStatus'],raw['override']],[4,0])
        check(label+' exact head',[raw[k] for k in ('sdkHeadBits','startBits','pausedBits')],[bits(seconds)]*3)
        check(label+' four sample positions',[raw[k] for k in ('samplePosition','streamPosition','sourceResetPosition','positionResetPosition')],[math.trunc(seconds*raw['rate'])]*4)
        wanted=int(Fraction.from_float(seconds)*Fraction(str(tempo))*705600000/60)
        check(label+' independent file seek blick',state['playbackObservation']['lastSeekBlick'],wanted)
        clock=panel(baseline)['clock']+math.trunc(seconds*1000)-math.trunc(original*1000)
        check(label+' independent display milliseconds',panel(state)['clock'],clock)
    try:
        owner=load(a.owned_report);check('owned deployment',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),ownership={'path':str(a.owned_report.resolve()),'sha256':sha(a.owned_report)})
        prior=load(BATCH/'seek-live-v2/report.json');check('same owned process FILETIME',report['creation_filetime'],prior['creation_filetime'])
        fixture_path=Path(owner['fixture']['copy']);fixture=load(fixture_path)
        for path in (fixture_path,Path(owner['fixture']['source'])):check('fixture '+str(path),sha(path),owner['fixture']['sha256'])
        artifact=ROOT/'adapter/dwmapi.dll'
        if a.deployed_artifact:
            artifact=a.deployed_artifact.resolve();check('captured deployed artifact',artifact.is_relative_to(ROOT/'captures'))
            report['deployed_artifact']={'path':str(artifact),'sha256':sha(artifact)}
            report['local_candidate']={'path':str(ROOT/'adapter/dwmapi.dll'),'sha256':sha(ROOT/'adapter/dwmapi.dll')}
        for path in (artifact,process.path.with_name('dwmapi.dll')):check('DLL '+str(path),sha(path),owner['installed_after_sha256'])
        check('loaded fixture',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(fixture_path.resolve()))
        check('single positive tempo fixture',len(fixture['time']['tempo'])==1 and fixture['time']['tempo'][0]['position']==0 and fixture['time']['tempo'][0]['bpm']>0)
        tempo=fixture['time']['tempo'][0]['bpm'];report['fixture_tempo']=tempo
        helpers=a.helpers.resolve();build=load(helpers/'report.json');check('built helper',build['status']=='passed' and build['features']==['playback'])
        for row in build['sources']+build['outputs']:check('helper hash '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        ranges,report['static_evidence']=observation_ranges(a.transport_read,a.init_read);report['range_count']=len(ranges);admitted=True
        first=native('baseline');baseline=copy.deepcopy(first['before']);original=number(baseline['playbackRead']['sdkHeadBits']);current=original
        report.update(baseline=baseline,original_head_bits=bits(original))
        # Strict linkage to the prior independent saved-file/actual-C read proof.
        previous=load(prior['steps'][-1]['output'])
        check('full captured model matches independently verified file',baseline['tracks'],previous['after']['tracks'])
        for side in ('before','after'):stable('baseline '+side,first[side]);expected('baseline '+side,first[side],original)
        if a.mutate:
            check('independent read gate supplied',a.read_gate is not None)
            gate=load(a.read_gate);check('independent read gate',gate['status']=='passed_seek_observer_raw_read_gate' and all(row['passed'] for row in gate['checks']))
            report['read_gate']={'path':str(a.read_gate.resolve()),'sha256':sha(a.read_gate)}
            for label,seconds,explicit,status in (('ordinary',4.25,False,0),('equal',4.25,False,0),('explicit',8.5,True,0),('negative',-1.0,False,-3),('restore',original,False,0)):
                value=native(label,seconds,explicit,status)
                for side,wanted in (('before',current),('after',current if status else seconds)):
                    stable(label+' '+side,value[side]);expected(label+' '+side,value[side],wanted)
                call=value['playbackSeek'];check(label+' worker',call['thread'],value['worker'])
                check(label+' explicit session retained',[call['activeBefore'],call['activeAfter']],[explicit,explicit])
                if not status:current=seconds
                print(label+' consumer state checked',flush=True)
        else:
            second=native('idle-read')
            for side in ('before','after'):stable('idle '+side,second[side]);expected('idle '+side,second[side],original)
        final=native('final-read')
        for side in ('before','after'):stable('final '+side,final[side]);expected('final '+side,final[side],original)
        check('restored complete observation',final['after']['playbackObservation'],baseline['playbackObservation'])
        dirty=False;restored=True
        report['status']='passed_transport_dependency_read_gate' if a.transport_read else 'passed_seek_consumer_state_live_callbacks_unobserved' if a.mutate else 'passed_seek_observer_read_gate'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        try:
            if admitted and process and not pending and process.state()==(True,None):
                if dirty and baseline is not None:
                    recovered=native('failure-recovery',original)
                    for side in ('after',):
                        stable('recovery '+side,recovered[side]);expected('recovery '+side,recovered[side],original)
                    check('full observation recovered',recovered['after']['playbackObservation'],baseline['playbackObservation'])
                    restored=True;dirty=False
                finish('final cleanup');check('10s survival',process.state(10000),(True,None))
                check('final exact identity',snapshot(),owner['after'])
                for key in ('source','copy'):check('final fixture '+key,sha(owner['fixture'][key]),owner['fixture']['sha256'])
        finally:
            if process:process.close()
            save()
    print(json.dumps({'status':report['status'],'steps':len(report['steps']),'ranges':report['range_count'],'restored':restored}))

if __name__=='__main__':main()
