"""Independently replay actual C seek requests, raw positions and undo state.

No host calls. Baseline links to the separately recomputed file/read proof;
mutation expectations come from request values and the one Note action.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]
def number(value):return struct.unpack('<d',struct.pack('<Q',value))[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('live','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--artifact',type=Path,help='Archived deployed DLL for historical replay, checked against captured ownership')
    a=p.parse_args();live,out=a.live.resolve(),a.out.resolve()
    assert live.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],'seeks':0,'changes':0,'equals':0,'refusals':0,'history_steps':0,
            'notification_callbacks_verified':False,
            'limits':['Paused sample only. Actual callback entry/exit or painting has not been observed.',
                      'No live extreme representable position, pending audio, stale/foreign handle or play/pause proof.']}
    def check(label,condition):report['checks'].append({'label':label,'passed':bool(condition)});assert condition,label
    def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def eq(label,actual,wanted):
        if isinstance(wanted,dict):
            check(label+' keys',isinstance(actual,dict) and actual.keys()==wanted.keys())
            for k,v in wanted.items():eq(label+'.'+k,actual[k],v)
        elif isinstance(wanted,list):
            check(label+' length',isinstance(actual,list) and len(actual)==len(wanted))
            for i,v in enumerate(wanted):eq(label+f'[{i}]',actual[i],v)
        elif isinstance(wanted,bool):check(label,type(actual) is bool and actual==wanted)
        elif isinstance(wanted,float):check(label,type(actual) in (int,float) and math.isfinite(actual) and math.isclose(actual,wanted,rel_tol=1e-7,abs_tol=1e-7))
        else:check(label,actual==wanted)
    def history(state):return {k:v for k,v in state['history'].items() if k!='windowTitle'}
    def head(label,state,wanted_bits):
        raw=state['playbackRead'];wanted=number(wanted_bits)
        check(label+' native paused',raw['rawStatus']==4 and raw['override']==0 and raw['rate']>0)
        check(label+' exact cache bits',all(raw[k]==wanted_bits for k in ('startBits','pausedBits','sdkHeadBits')))
        samples=math.trunc(wanted*raw['rate'])
        check(label+' four independent positions',all(raw[k]==samples for k in ('samplePosition','streamPosition','sourceResetPosition','positionResetPosition')))
        check(label+' source identity',raw['sampleSource']==raw['stream']!=0)
    try:
        row=retained(live/'report.json');owner=retained(row['ownership']['path'])
        check('raw controller closed',row['status']=='passed_seek_scoped_live_callback_observation_pending' and row['restored'] is True and row['pending_remote_completion'] is False)
        check('ownership hash',sha(row['ownership']['path'])==row['ownership']['sha256'])
        check('host identity',row['pid']==owner['new_pid'] and row['identity']==owner['after'])
        check('detached ownership',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        for name in ('source','copy'):check('fixture '+name,sha(owner['fixture'][name])==owner['fixture']['sha256'])
        artifacts=(ROOT/'adapter/dwmapi.dll',Path(owner['after']['path']).with_name('dwmapi.dll'))
        if a.artifact:
            artifact=a.artifact.resolve();check('historical artifact under captures',artifact.is_relative_to(ROOT/'captures'))
            artifacts=(artifact,);report['inputs'].append({'path':str(artifact),'sha256':sha(artifact)})
            report['limits'].append('Historical DLL supplied; original identity/loaded bytes replayed, current process observed separately.')
        for path in artifacts:
            check('current DLL '+str(path),sha(path)==owner['installed_after_sha256'])
        read_gate=retained(row['read_gate']['path']);check('read gate hash',sha(row['read_gate']['path'])==row['read_gate']['sha256'])
        check('independent file/read gate',read_gate['status']=='passed_raw_playback_read_replay' and not read_gate['pending'])
        for item in read_gate['inputs']:check('retained file/read input '+item['path'],sha(item['path'])==item['sha256'])
        read_live=retained(BATCH/'seek-read-live-v1/report.json')
        check('same read host',read_live['pid']==row['pid'] and read_live['pending_remote_completion'] is False)
        read_native=retained(read_live['steps'][0]['output']);read_baseline=copy.deepcopy(read_native['before']['tracks'])
        eq('reader baseline linked to file oracle',read_baseline,read_live['baseline'])
        first_native=retained(row['steps'][0]['output']);baseline=copy.deepcopy(first_native['before']['tracks'])
        eq('new baseline after reopen linked to file oracle',baseline,read_baseline)
        fixture=retained(owner['fixture']['copy'])
        for t,track in enumerate(baseline):check('file main UUID '+str(t),track['refs'][0]['uuid']==fixture['tracks'][t]['mainGroup']['uuid'])
        helper=retained(row['helper_build']['path']);check('helper hash',sha(row['helper_build']['path'])==row['helper_build']['sha256'])
        check('helper built',helper['status']=='passed' and helper['features']==['playback'])
        for item in helper['sources']+helper['outputs']:
            check('helper input/output '+item['path'],sha(item.get('snapshot',item['path']))==item['sha256'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();base=0x140000000
        check('authority image SHA',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        expected_ranges={}
        for phase in ('static-v1','static-v2','control-sample-static-v1','control-source-static-v1','control-stream-static-v1','control-stream-static-v2','control-embedded-static-v1','control-embedded-static-v2'):
            index=retained(BATCH/phase/'index.json')
            for f in index['functions']:
                body=retained(BATCH/phase/(f['label']+'.json'));start,end=int(body['va'],16),int(body['end_va'],16)
                check('IDA whole '+body['label'],bytes.fromhex(body['bytes_hex'])==image[start-base:end-base]);expected_ranges[start]=body['bytes_hex']
            if phase.startswith('control-'):
                for table in index['tables']:expected_ranges[int(table['va'],16)]=table['bytes_hex']
        undo=retained(ROOT/'captures/revalidation-20261018/notification-chain-v1/static-v1/projectNewUndo.json')
        expected_ranges[int(undo['va'],16)]=undo['bytes_hex']
        check('32 selected ranges',len(expected_ranges)==32)
        calls=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('raw journal equals report',calls==row['calls'])
        for c in calls:
            reply=json.loads(c['response']);check('RPC id/status',c['http_status']==200 and reply['id']==c['request']['id'] and 'error' not in reply)
        plan=[('baseline','read'),('ordinary','seek'),('equal','seek'),('fraction','seek'),('preseed-restore','seek'),
              ('seed-next-transaction-zero','seed'),('explicit-boundary-zero','seek'),('cold-success-boundary-zero','seek'),
              ('negative','seek'),('nan','seek'),('positive-infinity','seek'),('negative-infinity','seek'),('sample-overflow','seek'),
              ('null','seek'),('wrong-project','seek'),('explicit-invalid','seek'),('signed-zero','seek'),('restore-head','seek'),
              ('undo-seed','undo'),('redo-seed','redo'),('undo-seed-final','undo'),('restored-after-reopen','read')]
        check('complete action sequence',[(s['label'],load(s['request'])['action']) for s in row['steps']]==plan)
        original=row['original_head_bits'];current=original;expected=copy.deepcopy(baseline);seeded=None
        for i,(step,(label,action)) in enumerate(zip(row['steps'],plan)):
            q=retained(step['request']);value=retained(step['output'])
            check(label+' raw request/result hashes',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
            check(label+' exact fixture',Path(q['expectedPath']).resolve()==Path(owner['fixture']['copy']).resolve())
            check(label+' terminal/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' raw process/GUI',value['pid']==row['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] is True)
            check(label+' setup/cleanup',[value[k] for k in ('setupStatus','cleanupStatus')]==[0,0])
            check(label+' 32 loaded ranges',len(q['ranges'])==len(value['loadedByteChecks'])==32)
            for requested,observed in zip(q['ranges'],value['loadedByteChecks']):
                start=requested['address'];raw=bytes.fromhex(requested['hex'])
                check(label+' actual loaded '+requested['label'],expected_ranges[start]==requested['hex']==observed['actualHex'] and raw==image[start-base:start-base+len(raw)] and observed['match'] is True)
            if label!='restored-after-reopen':eq(label+' before model',value['before']['tracks'],expected)
            head(label+' before',value['before'],current)
            if action=='seek':
                report['seeks']+=1;query=q['playbackSeek'];seconds=number(query['bits']);call=value['playbackSeek']
                expected_status=-2 if query['target']=='null' else -3 if query['target']=='wrong' or not math.isfinite(seconds) or seconds<0 or seconds*value['before']['playbackRead']['rate']>=2**63 else 0
                check(label+' independently typed result',call['status']==value['status']==expected_status)
                check(label+' actual worker/input',call['thread']==value['worker'] and call['inputBits']==query['bits'])
                check(label+' explicit/implicit session',[call['activeBefore'],call['activeAfter']]==[q['explicit'],q['explicit']])
                check(label+' owned finish count',call['commitsAfter']-call['commitsBefore']==int(expected_status==0 and not q['explicit']))
                if query['cold']:
                    check(label+' actual cold env',call['coldResetStatus']==0 and call['envBefore']==0 and bool(call['envAfter'])==(expected_status==0))
                else:check(label+' existing env retained',call['envBefore']==call['envAfter']!=0)
                eq(label+' history unchanged',history(value['after']),history(value['before']))
                if seeded is not None:
                    check(label+' pending transaction stays zero',value['before']['history']['nextTransaction']==value['after']['history']['nextTransaction']==0)
                    check(label+' seeded action retained',value['after']['history']['count']==value['after']['history']['cursor']==1)
                if expected_status==0:
                    wanted=bits(0.0) if seconds==0 else query['bits']
                    report['equals' if current==wanted else 'changes']+=1;current=wanted
                else:report['refusals']+=1
                check(label+' exact worker readback',call['headAfterBits']==current)
            elif action=='seed':
                seed=q['playbackSeed'];ref=baseline[seed['track']]['refs'][seed['ref']]
                check('seed uses existing nonempty extra ref',seed['ref']>0 and bool(ref['notes']))
                check('seed actual exported C worker',value['playbackSeed']['thread']==value['worker'] and value['status']==value['playbackSeed']['status']==0)
                expected=copy.deepcopy(baseline)
                for track in expected:
                    for entry in track['refs']:
                        if entry['uuid']==ref['uuid']:entry['notes'][seed['note']]['pitch']=seed['pitch']
                seeded=value['after']['history'];check('undo action creates zero boundary',[seeded[k] for k in ('count','cursor','nextTransaction','stampMismatch')]==[1,1,0,True])
            elif action in ('undo','redo'):
                report['history_steps']+=1;check(label+' status',value['status']==0)
                expected=copy.deepcopy(baseline)
                if action=='redo':
                    seed=row['seed']
                    for track in expected:
                        for entry in track['refs']:
                            if entry['uuid']==seed['uuid']:entry['notes'][seed['note']]['pitch']=seed['new_pitch']
                check(label+' exact action/cursor',value['after']['history']['count']==1 and value['after']['history']['cursor']==int(action=='redo'))
                check(label+' dirty follows Note action',value['after']['history']['stampMismatch']==(action=='redo'))
            else:check(label+' read status',value['status']==0)
            head(label+' after',value['after'],current)
            actual=copy.deepcopy(value['after']['tracks'])
            if label=='restored-after-reopen':
                expected=copy.deepcopy(baseline)
                check('reopen clears history',[value['after']['history'][k] for k in ('count','cursor','savedStamp','currentStamp','stampMismatch')]==[0,0,0,0,False])
            eq(label+' after model',actual,expected)
            end=row['steps'][i+1]['rpc_cursor'] if i+1<len(row['steps']) else len(calls)
            official=[c for c in calls[step['rpc_cursor']:end] if c['request']['method']=='bridge.call']
            if action in ('seek','undo','redo') or label=='restored-after-reopen':
                check(label+' official getter route',[c['request']['params']['method'] for c in official]==['SV.getPlayback','PlaybackControl.getStatus','PlaybackControl.getPlayhead'])
                handle=json.loads(official[0]['response'])['result']['__handle__']
                check(label+' same getter handle',all(c['request']['params']['handle']==handle for c in official[1:]))
                check(label+' official stopped',json.loads(official[1]['response'])['result']=='stopped')
                check(label+' exact official head',bits(json.loads(official[2]['response'])['result'])==current)
                freed=[c for c in calls[step['rpc_cursor']:end] if c['request']['method']=='bridge.free']
                check(label+' handle released',len(freed)==1 and freed[0]['request']['params']['handle']==handle and json.loads(freed[0]['response'])['result']['freed'] is True)
        check('restored exact original head',current==original)
        sessions=[json.loads(c['response'])['result'] for c in calls if c['request']['method']=='session.status']
        check('final session inactive',sessions[-1]['active'] is False)
        check('one native reopen',len([c for c in calls if c['request']['method']=='ui.open_project'])==1)
        report['status']='passed_seek_raw_replay_callback_observation_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','seeks','changes','equals','refusals','history_steps')}|{'checks':len(report['checks'])}))

if __name__=='__main__':main()
