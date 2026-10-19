"""Replay retained Playback reads independently; never contacts the host.

Recomputes status/head branches and file expectations from raw observations,
not the controller's check list. Sample-counter branches remain unresolved.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/playback-v1'

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def bits(value): return struct.unpack('<Q', struct.pack('<d', value))[0]
def number(value): return struct.unpack('<d', struct.pack('<Q', value))[0]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--source-state', action='store_true', help='Replay extended read-only sample/source observations')
    p.add_argument('--stream-state', action='store_true', help='Replay stream and embedded source observations and whole ranges')
    p.add_argument('--artifact',type=Path,help='Archived deployed DLL for historical replay, checked against captured ownership')
    a = p.parse_args();a.source_state=a.source_state or a.stream_state
    live, out = a.live.resolve(), a.out.resolve()
    assert live.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status':'incomplete','checks':[], 'inputs':[], 'branches':[], 'pending':[],
              'limits':['No host calls. Captured state only; no new playing, looping, pending, stale or lifetime proof.',
                        'Voice bits and bounced are retained across captures; file comparison covers Note/ref/mixer/FX/DB.']}
    def check(label, condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        assert condition, label
    def retained(path):
        path = Path(path); report['inputs'].append({'path':str(path),'sha256':sha(path)})
        return load(path)
    def eq(label, actual, expected):
        if isinstance(expected, dict):
            check(label+' keys', isinstance(actual, dict) and actual.keys()==expected.keys())
            for key, value in expected.items(): eq(label+'.'+key, actual[key], value)
        elif isinstance(expected, list):
            check(label+' length', isinstance(actual, list) and len(actual)==len(expected))
            for i, value in enumerate(expected): eq(label+f'[{i}]', actual[i], value)
        elif isinstance(expected, bool): check(label, type(actual) is bool and actual==expected)
        elif isinstance(expected, float):
            check(label, type(actual) in (int,float) and math.isfinite(actual) and
                  math.isclose(actual, expected, rel_tol=1e-7, abs_tol=1e-7))
        else: check(label, actual==expected)
    try:
        row = retained(live/'report.json')
        owner = retained(row['ownership']['path'])
        check('ownership report hash', sha(row['ownership']['path'])==row['ownership']['sha256'])
        check('ownership deployed', owner['status']=='deployed_and_open_readback_passed')
        check('exact identity', row['pid']==owner['new_pid'] and row['identity']==owner['after'])
        check('detached flags', owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('no pending', row['pending_remote_completion'] is False)
        fixture = retained(owner['fixture']['copy']); retained(owner['fixture']['source'])
        for name in ('source','copy'):
            check('fixture hash '+name, sha(owner['fixture'][name])==owner['fixture']['sha256'])
        artifacts=(ROOT/'adapter/dwmapi.dll', Path(owner['after']['path']).with_name('dwmapi.dll'))
        if a.artifact:
            artifact=a.artifact.resolve();check('historical artifact under captures',artifact.is_relative_to(ROOT/'captures'))
            artifacts=(artifact,);report['inputs'].append({'path':str(artifact),'sha256':sha(artifact)})
            report['limits'].append('Historical DLL supplied; original identity/loaded bytes replayed, current process observed separately.')
        for path in artifacts:
            check('DLL hash '+str(path), sha(path)==owner['installed_after_sha256'])
        helper = retained(row['helper_build']['path'])
        check('helper report hash',sha(row['helper_build']['path'])==row['helper_build']['sha256'])
        check('helper built',helper['status']=='passed' and helper['features']==['playback'])
        for source in helper['sources']+helper['outputs']:
            check('helper input/output '+source['path'],sha(source.get('snapshot',source['path']))==source['sha256'])
        raw = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative image SHA',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        expected_ranges = {}
        phases=('static-v1','static-v2')+(('control-sample-static-v1','control-source-static-v1') if a.source_state else ())
        if a.stream_state:phases+=('control-stream-static-v1','control-stream-static-v2','control-embedded-static-v1','control-embedded-static-v2')
        for phase in phases:
            index = retained(BATCH/phase/'index.json')
            for f in index['functions']:
                body = retained(BATCH/phase/(f['label']+'.json'))
                lo,hi = int(body['va'],16),int(body['end_va'],16)
                check('IDA bytes '+body['label'],bytes.fromhex(body['bytes_hex'])==raw[lo-0x140000000:hi-0x140000000])
                expected_ranges[lo] = body['bytes_hex']
            if a.source_state and phase.startswith('control-'):
                for table in index['tables']:
                    start=int(table['va'],16);prefix=bytes.fromhex(table['bytes_hex'])
                    check('sample table prefix',prefix==raw[start-0x140000000:start-0x140000000+len(prefix)])
                    expected_ranges[start]=table['bytes_hex']
        range_count=31 if a.stream_state else 20 if a.source_state else 15
        check('complete selected functions/table prefix',len(expected_ranges)==range_count)
        calls = [json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('RPC raw journal equals report',calls==row['calls'])
        for call in calls:
            reply=json.loads(call['response'])
            check('RPC id/status',call['http_status']==200 and reply['id']==call['request']['id'] and 'error' not in reply)
        check('three rounds',len(row['steps'])==3)
        baseline=history=None
        library={g['uuid']:g for g in fixture['library']}
        for i,(step,label,explicit,cold) in enumerate(zip(row['steps'],('ordinary','explicit','cold_no_env'),(False,True,False),(False,False,True))):
            check('round '+label,step['label']==label)
            q=retained(step['request']); value=retained(step['output'])
            check(label+' raw hashes',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
            check(label+' read-only request',q['action']=='read' and q['playbackRead'] is True and q['explicit'] is explicit and q['coldRead'] is cold)
            check(label+' fixture path',Path(q['expectedPath']).resolve()==Path(owner['fixture']['copy']).resolve())
            check(label+' completed remote/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' native success',value['pid']==row['pid'] and value['snapshotValid'] is True and
                  value['guiBefore']==value['guiAfter']!=value['worker'] and [value[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check(label+' loaded ranges',len(q['ranges'])==len(value['loadedByteChecks'])==range_count)
            for requested,observed in zip(q['ranges'],value['loadedByteChecks']):
                check(label+' loaded '+requested['label'],requested['hex']==expected_ranges[requested['address']]==observed['actualHex'] and observed['match'] is True)
            worker=value['workerPlaybackRead']
            check(label+' worker',worker['thread']==value['worker'])
            check(label+' session neutral',[worker['activeBefore'],worker['activeAfter']]==[explicit,explicit])
            check(label+' invalid receivers',[worker[k] for k in ('nullStatus','nullHeadBits','wrongStatus','wrongHeadBits')]==[0,0,0,0])
            if cold:check(label+' environment neutral',[worker[k] for k in ('coldResetStatus','envBefore','envAfter')]==[0,0,0])
            for side in ('before','after'):
                state=value[side]; head=state['playbackRead']
                status={0:1,3:3}.get(head['rawStatus'],0)
                check(label+side+' status',head['sdkStatus']==worker['status']==status)
                if head['override']: branch,wanted='override',head['overrideBits']
                elif not head['stream']: branch,wanted='null_stream',0
                elif not head['rateReadable']: branch,wanted='unreadable_stream',0
                elif head['rawStatus']==4: branch,wanted='native_paused',head['pausedBits']
                else: branch,wanted='samples_pending',None
                report['branches'].append({'round':label,'side':side,'branch':branch,'rawStatus':head['rawStatus'],'rate':head.get('rate')})
                if wanted is None:report['pending'].append({'round':label,'side':side})
                else:check(label+side+' exact head bits',head['sdkHeadBits']==worker['headBits']==wanted)
                check(label+side+' playback object',head['object']!=0)
                if a.source_state:
                    check(label+side+' source equals stream',head['sampleSourceReadable'] is True and head['sampleSource']==head['stream']!=0)
                    check(label+side+' sample count readable',head['samplePositionReadable'] is True and type(head['samplePosition']) is int)
                    for field,hexfield in (('sampleMethod','sampleMethodHex'),('streamSetPositionMethod','streamSetPositionMethodHex')):
                        start=head[field]-0x140000000;captured=bytes.fromhex(head[hexfield])
                        check(label+side+' actual method bytes '+field,0<=start<len(raw) and captured==raw[start:start+len(captured)])
                    for field,slot,method in (('sampleVtable',5,'sampleMethod'),('streamVtable',4,'streamSetPositionMethod')):
                        start=head[field]-0x140000000+slot*8
                        check(label+side+' actual table slot '+field,0<=start<len(raw)-8 and int.from_bytes(raw[start:start+8],'little')==head[method])
                if a.stream_state:
                    check(label+side+' positive block size',head['streamBlockSize']>0)
                    for key in ('sourceReset','positionReset'):
                        start=head[key+'Vtable']-0x140000000+4*8;method=head[key+'Method']
                        check(label+side+' embedded slot '+key,0<=start<len(raw)-8 and int.from_bytes(raw[start:start+8],'little')==method)
                        code=bytes.fromhex(head[key+'MethodHex']);start=method-0x140000000
                        check(label+side+' embedded method bytes '+key,0<=start<len(raw)-len(code) and raw[start:start+len(code)]==code)
                if baseline is None:baseline=copy.deepcopy(state['tracks'])
                eq(label+side+' retained tracks',state['tracks'],baseline)
                h={k:v for k,v in state['history'].items() if k!='windowTitle'}
                if history is None:history=h
                eq(label+side+' retained history',h,history)
            end=row['steps'][i+1]['rpc_cursor'] if i+1<len(row['steps']) else len(calls)
            observed_calls=calls[step['rpc_cursor']:end]
            bridge=[c for c in observed_calls if c['request']['method']=='bridge.call']
            check(label+' official route',[c['request']['params']['method'] for c in bridge]==['SV.getPlayback','PlaybackControl.getStatus','PlaybackControl.getPlayhead'])
            handle=json.loads(bridge[0]['response'])['result']['__handle__']
            check(label+' official handle',all(c['request']['params']['handle']==handle for c in bridge[1:]))
            head=value['after']['playbackRead']
            check(label+' official status',json.loads(bridge[1]['response'])['result']=={0:'stopped',1:'playing',3:'looping'}[head['sdkStatus']])
            check(label+' official head bits',bits(json.loads(bridge[2]['response'])['result'])==head['sdkHeadBits'])
            frees=[c for c in observed_calls if c['request']['method']=='bridge.free']
            check(label+' official freed',len(frees)==1 and frees[0]['request']['params']['handle']==handle and json.loads(frees[0]['response'])['result']['freed'] is True)
        check('file track count',len(baseline)==len(fixture['tracks'])==11)
        refs=notes=0
        for t,(track,saved) in enumerate(zip(baseline,fixture['tracks'])):
            eq(f't{t} name/index',[track['name'],track['index']],[saved.get('name',''),t])
            local_refs=[saved['mainRef']]+saved['groups']; check(f't{t} refs',len(track['refs'])==len(local_refs))
            for r,(ref,local) in enumerate(zip(track['refs'],local_refs)):
                refs+=1; group=saved['mainGroup'] if r==0 else library[local['groupID']]
                eq(f't{t}r{r} offsets/name',[ref['offset'],ref['pitchOffset'],ref['name']],[local.get('blickOffset',0),local.get('pitchOffset',0),group.get('name','')])
                if r:check(f't{t}r{r} UUID',ref['uuid']==group['uuid'])
                else:check(f't{t} main runtime UUID present',bool(ref['uuid']))
                check(f't{t}r{r} note count',len(ref['notes'])==len(group['notes']))
                for n,(note,source) in enumerate(zip(ref['notes'],group['notes'])):
                    notes+=1
                    wanted={k:source.get(k,0 if k=='detune' else '') for k in ('pitch','onset','duration','lyrics','phonemes','detune')}
                    wanted['language']=source.get('attributes',{}).get('languageOverride','')
                    eq(f't{t}r{r}n{n}',note,wanted)
                eq(f't{t}r{r} local DB',ref['localDatabase'],local['database'])
                db=copy.deepcopy(local['database'])
                if r and not db['name']:
                    db=copy.deepcopy(saved['mainRef']['database'])
                    if local['database']['languageOverride']:
                        for k in ('languageOverride','phonesetOverride'):db[k]=local['database'][k]
                    if local['database']['version']!='-2':db['version']=local['database']['version']
                if db['version']=='-2':db['version']='-1'
                eq(f't{t}r{r} effective DB',ref['database'],db)
            mix=track['mixer']; fm=saved['mixer']
            for key in ('gainDecibel','pan','mute','solo'):eq(f't{t} mixer {key}',mix[key],fm[key])
            fx=fm['fxParams']; room,eqfx,comp,rev=(fx[k] for k in ('room','postRoomEq','compressor','reverb'))
            wanted=[room[k] for k in ('enabled','positionX','positionY','size','reflectionGain')]+[eqfx['enabled']]
            for f in eqfx['filters']:wanted.extend(f[k] for k in ('freq','gain','q'))
            wanted.extend(eqfx['lowShelf'][k] for k in ('freq','gain'))
            wanted.extend(comp[k] for k in ('enabled','attack','ratio','threshold'))
            wanted.extend([rev['enabled'],{'clean':0,'hall':1,'room':2}[rev['type']]])
            wanted.extend(rev[k] for k in ('preDelay','decay','dryWetRatio'))
            eq(f't{t} full FX',mix['fxValues'],wanted)
        sessions=[json.loads(c['response'])['result'] for c in calls if c['request']['method']=='session.status']
        check('final inactive',sessions[-1]['active'] is False)
        report.update(refs=refs,note_occurrences=notes, rounds=3,
                      status='partial_sample_oracle_pending' if report['pending'] else 'passed_raw_playback_read_replay')
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('status','rounds','refs','note_occurrences')}|{'checks':len(report['checks'])}))
    if report['pending']:raise SystemExit(2)

if __name__=='__main__':main()
