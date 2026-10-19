"""Actual exported C play/pause on an exact-owned sample copy; native recovery.

Uses the existing native worker/GUI snapshot helper and ownership transport.
No hooks, raw model writes, simulated input or standalone audio ABI calls.
"""
import argparse
import copy
import http.client
import json
import math
from pathlib import Path
import shutil
import subprocess
import time
from probe_playback_reads import ROOT,BATCH,load,sha,number,transport
from probe_playback_observation import observation_ranges
from probe_track_retention import equal
from revalidate_live_readonly import snapshot

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('owned-report','helpers','reads','read-gate','out'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--head-bracket-only',action='store_true',help='Target active C head/sample-counter coherence; no Note edits')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','checks':[],'steps':[],'calls':[],
            'limits':['Actual C controls and captured model/history/wrapper state, not audible output, pixel painting or every callback entry/exit.',
                      'Ordinary mode0, loop0/pauseBehavior0 sample. No runtime setting of internal flags, arbitrary pointer lifetime or device failures.']}
    process=owner=baseline=history=expected=fixture_path=None
    pending=dirty=admitted=restored=False
    def save():
        report.update(pending_remote_completion=pending,restored=restored)
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value,wanted=True):
        ok=equal(value,wanted);report['checks'].append({'label':label,'passed':ok})
        if not ok:report['difference']={'label':label,'actual':value,'expected':wanted};save();raise AssertionError(label)
    def rpc(method,params=None):
        check('exact owned process alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':q};report['calls'].append(row);conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'))
            value=json.loads(raw);check('RPC '+method,response.status==200 and len(raw)<=65536 and value.get('id')==q['id'] and 'error' not in value)
            return value['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
    def finish(label):
        if rpc('session.status')['active']:check(label+' finish',rpc('session.finish')['ok'])
        check(label+' inactive',rpc('session.status')['active'],False)
    def native(label,action='read',explicit=False,**extras):
        nonlocal pending,dirty
        check(label+' identity',snapshot(),owner['after']);finish(label+' before')
        n=len(report['steps']);request,target=out/f'{n:03d}-request.json',out/f'{n:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,'localDatabase':True,
           'playbackRead':True,'playbackObservation':True,'playbackTransportRead':True,'playbackInitRead':True,
           'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}|extras
        request.write_text(json.dumps(q)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request)};report['steps'].append(row)
        pending=True;dirty=dirty or action in ('control','seed');save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):pending=False
        check(label+' remote completed/unloaded',run.returncode==0 and not pending and 'run terminal 0\n' in run.stdout)
        value=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' snapshots/setup/cleanup',[value['snapshotValid'],value['setupStatus'],value['cleanupStatus']],[True,0,0])
        check(label+' actual worker/GUI',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'])
        check(label+' complete loaded range count',len(value['loadedByteChecks']),len(ranges))
        for requested,actual in zip(ranges,value['loadedByteChecks']):check(label+' loaded '+requested['label'],[actual['match'],actual['actualHex']],[True,requested['hex']])
        finish(label+' after');return value
    def model(label,value,tracks,history_state=None):
        for side in ('before','after'):
            check(label+' '+side+' captured model',value[side]['tracks'],tracks)
            if history_state is not None:
                check(label+' '+side+' history',{k:v for k,v in value[side]['history'].items() if k!='windowTitle'},
                      {k:v for k,v in history_state.items() if k!='windowTitle'})
    def official(label,status,zero=False):
        h=rpc('bridge.call',{'method':'SV.getPlayback','args':[]})['__handle__']
        try:
            check(label+' official status',rpc('bridge.call',{'method':'PlaybackControl.getStatus','handle':h,'args':[]}),status)
            head=rpc('bridge.call',{'method':'PlaybackControl.getPlayhead','handle':h,'args':[]})
            check(label+' official finite head',isinstance(head,(float,int)) and math.isfinite(head) and head>=0)
            if zero:check(label+' official reset head',head,0)
        finally:check(label+' free official handle',rpc('bridge.free',{'handle':h})['freed'])
        finish(label+' official cleanup')
    def control(label,operation,explicit=False,target='valid',cold=False,status=0,no_op=False):
        value=native(label,'control',explicit,playbackControl={'operation':operation,'target':target,'cold':cold})
        check(label+' actual C result',value['status'],status);call=value['playbackControl']
        check(label+' actual C worker/call completion',[call['thread'],call['called'],call['completed'],call['status']],[value['worker'],True,True,status])
        check(label+' session retention',[call['activeBefore'],call['activeAfter']],[explicit,explicit])
        check(label+' session commits',call['commitsAfter']-call['commitsBefore'],int(status==0 and not no_op and not explicit))
        if cold:
            check(label+' cold disposal',[call['coldResetStatus'],call['envBefore']],[0,0])
            check(label+' cold environment admission',bool(call['envAfter']),status==0 and not no_op)
        model(label,value,expected,history)
        if status==0:
            playing=operation=='play';raw=value['after']['playbackRead']
            check(label+' C/native status',[call['statusAfter'],raw['sdkStatus'],raw['rawStatus']],[1,1,0] if playing else [0,0,4])
            if not playing:check(label+' stopped caches',[raw['sdkHeadBits'],raw['pausedBits'],raw['startBits']],[0,0,0])
            official(label,'playing' if playing else 'stopped',not playing)
        print(label+' actual C checked',flush=True);return value
    try:
        owner=load(a.owned_report);check('exact owned detached deployment',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('current identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),ownership={'path':str(a.owned_report.resolve()),'sha256':sha(a.owned_report)})
        fixture_path=Path(owner['fixture']['copy']);fixture=load(fixture_path)
        for path in (fixture_path,Path(owner['fixture']['source'])):check('fixture '+str(path),sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('deployed DLL '+str(path),sha(path),owner['installed_after_sha256'])
        reads=load(a.reads);gate=load(a.read_gate)
        check('independent C/file read gate',reads['status']=='passed' and reads['pid']==report['pid'] and reads['creation_filetime']==report['creation_filetime'] and reads['pending_remote_completion'] is False and gate['status']=='passed_raw_playback_read_replay' and not gate['pending'] and all(c['passed'] for c in gate['checks']))
        report['read_gate']={'path':str(a.read_gate.resolve()),'sha256':sha(a.read_gate)}
        report['reads']={'path':str(a.reads.resolve()),'sha256':sha(a.reads)}
        helpers=a.helpers.resolve();build=load(helpers/'report.json');check('native helper built',build['status']=='passed' and build['features']==['playback'])
        for row in build['sources']+build['outputs']:check('helper '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        ranges,report['static_evidence']=observation_ranges(True,True);admitted=True
        first=native('baseline');baseline=copy.deepcopy(first['before']['tracks']);expected=copy.deepcopy(baseline);history=copy.deepcopy(first['before']['history'])
        report.update(baseline_tracks=baseline,baseline_history=history);check('fresh file-backed baseline',baseline,reads['baseline'])
        check('strict main UUIDs',[t['refs'][0]['uuid'] for t in baseline],[t['mainGroup']['uuid'] for t in fixture['tracks']])
        check('initial stopped/head/wrapper',[first['before']['playbackRead']['rawStatus'],first['before']['playbackRead']['sdkHeadBits'],first['before']['playbackTransport']['wrapper']],[4,0,0])
        check('initial history count/cursor',[history['count'],history['cursor']],[0,0]);model('baseline',first,baseline,history)
        if a.head_bracket_only:
            report['mode']='head-bracket'
            control('bracket-play','play')
            for attempt in range(3):
                value=native('bracket-read-'+str(attempt));model('bracket',value,expected,history)
                for side in ('before','after'):
                    raw=value[side]['playbackRead'];head=number(raw['sdkHeadBits'])
                    check('bracket active native/C status',[raw['rawStatus'],raw['sdkStatus'],raw['override']],[0,1,0])
                    check('counter brackets readable/ordered',raw['headSampleBracketReadable'] and 0<=raw['headSamplesBefore']<=raw['headSamplesAfter'])
                    check('C head in independently observed counter interval',raw['headSamplesBefore']/raw['rate']<=head<=raw['headSamplesAfter']/raw['rate'])
            control('bracket-pause','pause')
            rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('bracket-restored');model('bracket restored',final,baseline)
            check('bracket restored history/head',[final['after']['history']['count'],final['after']['history']['cursor'],final['after']['playbackRead']['rawStatus'],final['after']['playbackRead']['sdkHeadBits']],[0,0,4,0])
            restored=True;dirty=False;report['status']='passed_actual_c_head_bracket_scoped'
            print(json.dumps({'status':report['status'],'steps':len(report['steps'])}),flush=True)
            return
        for operation in ('play','pause'):
            for target,status in (('null',-2),('wrong',-3)):
                control(operation+'-'+target,operation,target=target,cold=True,status=status)
        control('paused-noop','pause',cold=True,no_op=True);control('explicit-paused-noop','pause',explicit=True,no_op=True)
        t,r=next((t,r) for t,track in enumerate(baseline) for r,ref in enumerate(track['refs']) if r and ref['notes'])
        ref=baseline[t]['refs'][r];old=ref['notes'][0]['pitch'];new=old+1 if old<127 else old-1
        for track in expected:
            for alias in track['refs']:
                if alias['uuid']==ref['uuid']:alias['notes'][0]['pitch']=new
        report['seed']={'track':t,'ref':r,'note':0,'uuid':ref['uuid'],'old_pitch':old,'new_pitch':new}
        seed=native('seed','seed',playbackSeed={'track':t,'ref':r,'note':0,'pitch':new});check('seed C result',seed['status'],0)
        check('seed exact model',seed['after']['tracks'],expected);history=copy.deepcopy(seed['after']['history']);report['seeded_history']=history
        check('seed owns one history action',[history['count'],history['cursor'],history['nextTransaction']],[1,1,0])
        played=control('cold-new-wrapper','play',cold=True);wrapper=played['after']['playbackTransport']['wrapper']
        check('native wrapper created',wrapper!=0);report['wrapper']=wrapper
        deadline=time.monotonic()+10;progress=None
        for attempt in range(12):
            progress=native('playing-read-'+str(attempt));model('playing',progress,expected,history)
            raw=progress['after']['playbackRead'];check('playing raw/C status',[raw['rawStatus'],raw['sdkStatus']],[0,1])
            head=number(raw['sdkHeadBits']);check('playing finite head',math.isfinite(head) and head>=0)
            if head>0:break
            if time.monotonic()>=deadline:break
            time.sleep(0.15)
        check('actual C playhead advanced',head>0)
        report['advanced_head_bits']=raw['sdkHeadBits']
        control('ordinary-stop-to-start','pause');control('repeated-pause-noop','pause',no_op=True)
        repeated=control('explicit-wrapper-reuse','play',explicit=True)
        check('native wrapper reused',repeated['after']['playbackTransport']['wrapper'],wrapper)
        control('explicit-stop-to-start','pause',explicit=True)
        for label,action,tracks,cursor in (('undo-seed','undo',baseline,0),('redo-seed','redo',expected,1),('restore-seed','undo',baseline,0)):
            value=native(label,action);check(label+' result',value['status'],0);check(label+' model',value['after']['tracks'],tracks)
            check(label+' original action cursor',[value['after']['history']['count'],value['after']['history']['cursor']],[1,cursor])
        rpc('ui.open_project',{'path':str(fixture_path)})
        final=native('final-restored-read');model('final restored',final,baseline)
        check('history cleared after native reopen',[final['after']['history']['count'],final['after']['history']['cursor']],[0,0])
        check('restored stopped/head',[final['after']['playbackRead']['rawStatus'],final['after']['playbackRead']['sdkHeadBits']],[4,0])
        official('final','stopped',True);restored=True;dirty=False
        report['status']='passed_actual_c_playback_control_scoped'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        try:
            if admitted and process and not pending and process.state()==(True,None):
                if dirty:
                    recovered=native('failure-pause','control',playbackControl={'operation':'pause','target':'valid','cold':False})
                    check('recovery pause result',recovered['status'],0)
                    rpc('ui.open_project',{'path':str(fixture_path)})
                    recovered=native('failure-restored-read');model('failure recovered',recovered,baseline)
                    check('recovery stopped/head',[recovered['after']['playbackRead']['rawStatus'],recovered['after']['playbackRead']['sdkHeadBits']],[4,0])
                    restored=True;dirty=False
                finish('final cleanup');check('10s owned survival',process.state(10000),(True,None));check('final exact identity',snapshot(),owner['after'])
                for key in ('source','copy'):check('final fixture '+key,sha(owner['fixture'][key]),owner['fixture']['sha256'])
        except Exception as exc:report.update(cleanup_failure=repr(exc),status='cleanup_failed');raise
        finally:
            if process:process.close()
            save()
    print(json.dumps({'status':report['status'],'steps':len(report['steps']),'restored':restored}))

if __name__=='__main__':main()
