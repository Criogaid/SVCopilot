"""Actual exported C seek on an exact owned sample copy, with native recovery.

No play/pause, hooks, raw model writes or simulated input. A single verified
Note pitch action supplies nextTransaction=0; undo/redo/undo proves seek did
not consume or split that action. Native reopen clears disposable history.
"""
import argparse
import copy
from datetime import datetime,timezone
import http.client
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess

from probe_playback_reads import BATCH,ROOT,collect_ranges,load,sha,number,transport
from probe_track_retention import equal
from revalidate_live_readonly import snapshot

def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','reads','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'checks':[],'steps':[],'calls':[],
            'limits':['Paused transport only; no play/pause/loop/audio/pending/stale/foreign-state manufacture.',
                      'No listener entry/exit hooks or repaint completion observation. Official notification path has static evidence; direct callback observation remains pending.',
                      'Captured Note/ref/mixer/FX/DB/voice retention; not a new exhaustive attributes/automation pass.']}
    process=owner=fixture_path=baseline=None;pending=admitted=False;dirty=False;restored=False
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,actual,wanted):
        ok=equal(actual,wanted);report['checks'].append({'label':label,'passed':ok})
        if not ok:report['difference']={'label':label,'actual':actual,'expected':wanted};save();raise AssertionError(label)
    def rpc(method,params=None):
        check('exact host alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':q};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'))
            value=json.loads(raw);check('RPC '+method,response.status==200 and len(raw)<=65536 and value.get('id')==q['id'] and 'error' not in value,True)
            return value['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
    def finish(label):
        if rpc('session.status')['active']:check(label+' finish',rpc('session.finish')['ok'],True)
        check(label+' inactive',rpc('session.status')['active'],False)
    def native(label,action='read',explicit=False,**extras):
        nonlocal pending,dirty
        check(label+' identity',snapshot(),owner['after']);finish(label+' before')
        n=len(report['steps']);request,target=out/f'{n:03d}-request.json',out/f'{n:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,'localDatabase':True,
           'playbackRead':True,'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}|extras
        request.write_text(json.dumps(q)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
        pending=True
        if action in ('seek','seed'):dirty=True
        save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                            str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):pending=False
        check(label+' remote terminal/unload',run.returncode==0 and not pending and 'run terminal 0\n' in run.stdout,True)
        value=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' snapshots',[value['pid'],value['guiBefore']==value['guiAfter']!=value['worker'],value['snapshotValid'],value['setupStatus'],value['cleanupStatus']],
                                [report['pid'],True,True,0,0])
        check(label+' range count',len(value['loadedByteChecks']),32)
        for observed,expected in zip(value['loadedByteChecks'],ranges):
            check(label+' loaded '+expected['label'],[observed['match'],observed['actualHex']],[True,expected['hex']])
        report['last_native']=str(target)
        return value
    def stable(label,value,expected_tracks):
        for side in ('before','after'):
            check(label+' '+side+' tracks',value[side]['tracks'],expected_tracks)
        check(label+' history retained',{k:v for k,v in value['after']['history'].items() if k!='windowTitle'},
              {k:v for k,v in value['before']['history'].items() if k!='windowTitle'})
    def head(label,raw,wanted):
        wanted_bits=bits(wanted);samples=int(wanted*raw['rate'])
        check(label+' paused native state',[raw['rawStatus'],raw['override'],raw['rate']>0],[4,0,True])
        check(label+' precise head/cache bits',[raw[k] for k in ('sdkHeadBits','pausedBits','startBits')],[wanted_bits]*3)
        check(label+' nested sample positions',[raw[k] for k in ('samplePosition','streamPosition','sourceResetPosition','positionResetPosition')],[samples]*4)
        check(label+' source identity',raw['sampleSource'],raw['stream'])
    def official(label,wanted):
        h=rpc('bridge.call',{'method':'SV.getPlayback','args':[]})['__handle__']
        try:
            check(label+' official status',rpc('bridge.call',{'method':'PlaybackControl.getStatus','handle':h,'args':[]}),'stopped')
            check(label+' official exact head bits',bits(rpc('bridge.call',{'method':'PlaybackControl.getPlayhead','handle':h,'args':[]})),bits(wanted))
        finally:check(label+' free',rpc('bridge.free',{'handle':h})['freed'],True)
        finish(label+' after official')
    def seek(label,seconds,status=0,target='valid',explicit=False,cold=False):
        nonlocal current
        value=native(label,'seek',explicit,playbackSeek={'bits':bits(seconds),'target':target,'cold':cold})
        check(label+' C status',value['status'],status);stable(label,value,expected_tracks)
        for side,wanted in (('before',current),('after',(0.0 if seconds==0 else seconds) if status==0 else current)):
            head(label+' '+side,value[side]['playbackRead'],wanted)
        call=value['playbackSeek']
        check(label+' worker',[call['thread'],call['status'],call['inputBits']],[value['worker'],status,bits(seconds)])
        check(label+' session retained',[call['activeBefore'],call['activeAfter']],[explicit,explicit])
        check(label+' implicit finish count',call['commitsAfter']-call['commitsBefore'],int(status==0 and not explicit))
        if cold:
            check(label+' cold start',[call['coldResetStatus'],call['envBefore']],[0,0])
            check(label+' cold env after',bool(call['envAfter']),status==0)
        else:check(label+' retained environment',call['envAfter'],call['envBefore'])
        if status==0:current=0.0 if seconds==0 else seconds
        check(label+' worker exact head',call['headAfterBits'],bits(current))
        official(label,current);save();print(label+' verified',flush=True)
        return value
    try:
        owner=load(a.owned_report);check('ownership',a.owned_report.resolve().is_relative_to(BATCH) and owner['status']=='deployed_and_open_readback_passed',True)
        check('ownership detached',owner['creation_flags'],'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),ownership={'path':str(a.owned_report.resolve()),'sha256':sha(a.owned_report)})
        fixture_path=Path(owner['fixture']['copy']).resolve()
        for path in (fixture_path,Path(owner['fixture']['source'])):check('fixture '+str(path),sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('DLL '+str(path),sha(path),owner['installed_after_sha256'])
        reads=load(a.reads);check('fresh independent read gate',reads['status']=='passed_raw_playback_read_replay' and not reads['pending'],True)
        report['read_gate']={'path':str(a.reads.resolve()),'sha256':sha(a.reads)}
        read_live=load(BATCH/'seek-read-live-v1/report.json')
        check('same reader host',read_live['pid'],report['pid']);check('read journal closed',read_live['pending_remote_completion'],False)
        baseline=copy.deepcopy(read_live['baseline']);expected_tracks=copy.deepcopy(baseline)
        helpers=a.helpers.resolve();build=load(helpers/'report.json')
        check('helpers',helpers.is_relative_to(BATCH) and build['status']=='passed' and build['features']==['playback'],True)
        for row in build['sources']+build['outputs']:check('helper '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        ranges,report['static_evidence']=collect_ranges(True,True,True);admitted=True
        first=native('baseline');check('baseline status',first['status'],0)
        check('baseline after reopen matches file-read proof',first['before']['tracks'],baseline)
        fixture=load(fixture_path)
        for t,track in enumerate(first['before']['tracks']):check('file main UUID '+str(t),track['refs'][0]['uuid'],fixture['tracks'][t]['mainGroup']['uuid'])
        baseline=copy.deepcopy(first['before']['tracks']);expected_tracks=copy.deepcopy(baseline)
        stable('baseline',first,baseline)
        original=number(first['before']['playbackRead']['pausedBits']);current=original;report['original_head_bits']=bits(original)
        head('baseline',first['after']['playbackRead'],original)
        initial_history=first['before']['history'];check('empty initial history',[initial_history[k] for k in ('count','cursor','currentStamp','savedStamp')],[0,0,0,0])
        report['baseline_history']=initial_history;report['baseline_tracks']=baseline
        seek('ordinary',4.25);seek('equal',4.25);seek('fraction',0.123456789);seek('preseed-restore',original)
        selected=next((t,r) for t,track in enumerate(baseline) for r,ref in enumerate(track['refs']) if r and ref['notes'])
        t,r=selected;source=baseline[t]['refs'][r];old_pitch=source['notes'][0]['pitch'];new_pitch=old_pitch+1 if old_pitch<127 else old_pitch-1
        aliases=0
        for track in expected_tracks:
            for ref in track['refs']:
                if ref['uuid']==source['uuid']:ref['notes'][0]['pitch']=new_pitch;aliases+=1
        report['seed']={'track':t,'ref':r,'note':0,'uuid':source['uuid'],'old_pitch':old_pitch,'new_pitch':new_pitch,'aliases':aliases}
        seeded=native('seed-next-transaction-zero','seed',playbackSeed={'track':t,'ref':r,'note':0,'pitch':new_pitch})
        check('seed status',seeded['status'],0);check('seed initial tracks',seeded['before']['tracks'],baseline)
        check('seed expected aliases',seeded['after']['tracks'],expected_tracks)
        seeded_history=seeded['after']['history'];check('seed actual history',[seeded_history['cursor'],seeded_history['count'],seeded_history['nextTransaction'],seeded_history['stampMismatch']],[1,1,0,True])
        report['seeded_history']=seeded_history
        seek('explicit-boundary-zero',8.5,explicit=True)
        seek('cold-success-boundary-zero',3.125,cold=True)
        seek('negative',-1,status=-3,cold=True)
        seek('nan',float('nan'),status=-3,cold=True)
        seek('positive-infinity',float('inf'),status=-3,cold=True)
        seek('negative-infinity',-float('inf'),status=-3,cold=True)
        seek('sample-overflow',1e300,status=-3,cold=True)
        seek('null',1,status=-2,target='null',cold=True)
        seek('wrong-project',1,status=-3,target='wrong',cold=True)
        seek('explicit-invalid',float('inf'),status=-3,explicit=True)
        seek('signed-zero',-0.0)
        seek('restore-head',original)
        for label,action,wanted in (('undo-seed','undo',baseline),('redo-seed','redo',expected_tracks),('undo-seed-final','undo',baseline)):
            value=native(label,action);check(label+' status',value['status'],0)
            check(label+' model',value['after']['tracks'],wanted);head(label,value['after']['playbackRead'],original)
            official(label,original)
        finish('before native reopen')
        check('native reopen',rpc('ui.open_project',{'path':str(fixture_path)})['status'],'ok')
        finish('after native reopen')
        final=native('restored-after-reopen');check('restored status',final['status'],0)
        check('full restored captured fields',final['after']['tracks'],baseline)
        check('restored history',[final['after']['history'][k] for k in ('count','cursor','currentStamp','savedStamp','stampMismatch')],[0,0,0,0,False])
        head('final head',final['after']['playbackRead'],original);official('final',original)
        dirty=False;restored=True;report['status']='passed_seek_scoped_live_callback_observation_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        try:
            if process and admitted and not pending and process.state()==(True,None):
                if dirty:
                    finish('failure recovery before reopen')
                    check('failure recovery reopen',rpc('ui.open_project',{'path':str(fixture_path)})['status'],'ok')
                    finish('failure recovery after reopen')
                    recovered=native('failure-recovery-read')
                    check('recovery status',recovered['status'],0)
                    check('recovered captured model',recovered['after']['tracks'],baseline)
                    head('recovered head',recovered['after']['playbackRead'],number(report['original_head_bits']))
                    restored=True
                finish('final cleanup');check('10s survival',process.state(10000),(True,None))
                for path in (fixture_path,Path(owner['fixture']['source'])):check('unchanged source/copy',sha(path),owner['fixture']['sha256'])
        except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
        finally:
            report.update(pending_remote_completion=pending,restored=restored)
            if process:process.close()
            save();print(json.dumps({'status':report['status'],'native_steps':len(report['steps']),'restored':restored}),flush=True)
    if report['status']!='passed_seek_scoped_live_callback_observation_pending':raise SystemExit(1)

if __name__=='__main__':main()
