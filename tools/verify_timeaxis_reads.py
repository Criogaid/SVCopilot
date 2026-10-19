"""Replay TimeAxis raw RPC, C output, typed-thread boundaries and fixture math."""
import argparse
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from probe_scalar_boundaries import tempo_marks,meter_marks,meter_wire
from revalidate_live_readonly import snapshot
from audit_c_abi_ida import without_comments

ROOT,sha=reads.ROOT,reads.sha
BATCH=ROOT/'captures/revalidation-20261018/timeaxis-reads-v1'


def load(path):return json.loads(path.read_bytes().rstrip(b'\0'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path)
    p.add_argument('--live',action='store_true');p.add_argument('--checkpoint',action='store_true')
    p.add_argument('--historical',action='store_true',help='Replay captured identity and frozen sources; require unchanged TimeAxis readers/layout without claiming current process/build identity')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW output below captures')
    out.mkdir(parents=True);checks=[];runs=[]
    def check(label,actual,expected):checks.append(dict(path=label,actual=actual,expected=expected,passed=actual==expected))
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';fixture=load(source);image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
    def macros(s):return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',s,re.M)}
    old_macros=macros((BATCH/'before-v1/sv_layout.h').read_text(encoding='utf-8'))
    relevant={k:v for k,v in old_macros.items() if k.startswith(('SV_TA_','SV_TIMEAXIS_')) or k=='SV_TD_TIMEAXIS'} if args.historical else old_macros
    check('relevant constants unchanged',{k:macros(header).get(k) for k in relevant},relevant)
    for row in load(BATCH/'before-v1/manifest.json'):check('before '+row['path'],sha(BATCH/'before-v1'/row['path']),row['sha256'])
    if args.historical:
        from verify_track_removal_native import function_tokens
        frozen=BATCH/'verification-live-v1'
        manifest=load(frozen/'report.json')
        for row in manifest['sources']:check('frozen source '+row['path'],sha(frozen/'sources'/row['path']),row['sha256'])
        path='sdk/backend/live/sv_access.c'
        for name in ('nav_typed','timeaxis_read_main','timeaxis_read','sv_timeaxis_get_tempo_count','sv_timeaxis_get_meter_count','sv_timeaxis_get_tempo','sv_timeaxis_get_meter'):
            check('current reader '+name,function_tokens(ROOT/path,name),function_tokens(frozen/'sources'/path,name))
    else:
        check('public code unchanged',re.sub(r'\s+','',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))),re.sub(r'\s+','',without_comments((BATCH/'before-v1/sv_sdk.h').read_text(encoding='utf-8'))))
    sourceTD,axisTD='0x1418ae200','0x1418b6280'
    for name,baseline in [('baseline-v1',True)]+([('sdk-live-v1',False),('markers-live-v1',False)] if args.live else []):
        directory=BATCH/name;flow=load(directory/'report.json');prefix=name+':'
        check(prefix+'status',flow['status'],'timeaxis_baseline' if baseline else 'timeaxis_reads_passed')
        check(prefix+'recorded checks',all(c['passed'] for c in flow['checks']),True)
        check(prefix+'identity',flow['after'],flow['before']);check(prefix+'source',flow['source_after_sha256'],sha(source))
        check(prefix+'messages',flow['instrumentation_messages'],[]);check(prefix+'tool snapshot',sha(directory/'tool.py'),flow['tool_sha256'])
        owned=load(Path(flow['ownership']['path']));check(prefix+'ownership hash',sha(Path(flow['ownership']['path'])),flow['ownership']['sha256'])
        check(prefix+'owned identity',flow['before'],owned['after']);check(prefix+'copy',sha(Path(owned['fixture']['copy'])),sha(source))
        check(prefix+'DLLs',[r['sha256'] for r in flow['disk_files']],[owned['installed_after_sha256']]*2)
        for row in flow['static']:check(prefix+'static hash '+row['path'],sha(Path(row['path'])),row['sha256'])
        guard=json.JSONDecoder().raw_decode((directory/'probe.js').read_text(encoding='utf-8').split('const evidence=',1)[1])[0]
        check(prefix+'guard coverage',sorted(guard),sorted(['dynamicCast','meter','project','tempo']+([] if baseline else ['tempoBuilder','meterBuilder'])))
        for key,row in guard.items():check(prefix+'loaded byte guard '+key,row['hex'],image[int(row['va'],16)-0x140000000:int(row['end'],16)-0x140000000].hex())
        # Descriptor-builder bytes are independently linked by the official list
        # loops; they establish the struct mapping without inherited IDA types.
        for key in ('tempoBuilder','meterBuilder'):
            row=load(ROOT/'captures/revalidation-20261018/model-scalars-v1/static-v1'/(key+'.json'))
            check(prefix+'builder '+key,row['bytes_hex'],image[int(row['va'],16)-0x140000000:int(row['end_va'],16)-0x140000000].hex())
        cases={'sample':fixture}
        if flow['markers']:
            marker=load(Path(flow['marker_fixture']['path']));check(prefix+'marker bytes',sha(Path(flow['marker_fixture']['path'])),flow['marker_fixture']['sha256'])
            check(prefix+'only time changed',{k:v for k,v in marker.items() if k!='time'},{k:v for k,v in fixture.items() if k!='time'})
            cases['timing-markers']=marker;check(prefix+'restored path',str(Path(flow['restored_info']['fileName']).resolve()),str(Path(owned['fixture']['copy']).resolve()))
        check(prefix+'cases',[c['name'] for c in flow['cases']],list(cases))
        normal_c=cast_count=0
        for case in flow['cases']:
            data=cases[case['name']];check(prefix+case['name']+'.time',case['time'],data['time'])
            check(prefix+case['name']+'.kinds',[r['kind'] for r in case['reads']],['tempo','meter'])
            for row in case['reads']:
                kind=row['kind'];label=prefix+case['name']+kind
                expected=tempo_marks(data['time']) if kind=='tempo' else [meter_wire(m) for m in meter_marks(data['time'])]
                check(label+'.official count',len(row['official']),len(expected))
                for i,(actual,wanted) in enumerate(zip(row['official'],expected)):
                    check(label+str(i)+'.keys',sorted(actual),sorted(wanted))
                    for key,v in wanted.items():check(label+str(i)+key,abs(actual[key]-v)<1e-8 if key=='positionSeconds' else actual[key],True if key=='positionSeconds' else v)
                c_expected=[dict(blick=str(m['position']),bpm=m['bpm']) for m in expected] if kind=='tempo' else [dict(blick=str(m['positionBlick']),measure=m['position'],numerator=m['numerator'],denominator=m['denominator']) for m in expected]
                for phase,calls in [('GUI',row['gui']['sdk']),('worker',row['worker'])]:
                    normal_c+=len(calls);check(label+phase+'.count',calls[0]['value'],len(expected));check(label+phase+'.coverage',len(calls),len(expected)+1)
                    check(label+phase+'.entries',[c['value'] for c in calls[1:]],c_expected)
                    for index,c in enumerate(calls):
                        detail=label+phase+str(index);req=c['request'];check(detail+'.receiver',req['receiver'],row['gui']['raw']);check(detail+'.caller',c['tid'] in flow['identity']['gui'],phase=='GUI')
                        check(detail+'.kind',req['kind'],kind);check(detail+'.drops',c['dropped'],0)
                        if index:check(detail+'.success',[c['rc'],c['tail']],[0,True]);check(detail+'.index',req['index'],index-1)
                        if phase=='worker':
                            check(detail+'.cast targets',[e['target'] for e in c['events']],[] if baseline else [axisTD])
                            for e in c['events']:
                                cast_count+=1;check(detail+'.cast ABI',[e['source'],e['delta'],e['flags']],[sourceTD,0,0]);check(detail+'.cast receiver',[e['raw'],e['typed']],[row['gui']['raw']]*2);check(detail+'.cast GUI',e['tid'] in flow['identity']['gui'],True)
        check(prefix+'bounds coverage',len(flow['bounds']),len(cases)*(12 if baseline else 16))
        for i,row in enumerate(flow['bounds']):
            req=row['request'];label=prefix+f'bound{i}';is_count=req.get('count',False)
            value=row['value'] if is_count else row['rc']
            normal=not is_count and req['receiver']!='0x0' and not req.get('nullOut') and req.get('index',0)>=0
            wrong=not baseline and (is_count and req['receiver']!='0x0' or normal and req['index']==0)
            expected=0 if is_count else -3 if req['receiver']=='0x0' or req.get('nullOut') or req['index']<0 or wrong else -7
            check(label+'.expected error',row['expected'],expected);check(label+'.C error',value,expected)
            if not is_count:check(label+'.unchanged',row['unchanged'],True)
            expected_casts=[] if baseline or (not normal and not (is_count and req['receiver']!='0x0')) else [axisTD]
            check(label+'.cast targets',[e['target'] for e in row['events']],expected_casts)
            for e in row['events']:
                cast_count+=1;check(label+'.GUI',e['tid'] in flow['identity']['gui'],True);check(label+'.typed',e['typed'],'0x0' if wrong else e['raw'])
        frames=[json.loads(r) for r in (directory/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        actual_values=[json.loads(f['response'])['result'] for f in frames if f['request']['method']=='bridge.call' and f['request']['params']['method'] in ('getAllTempoMarks','getAllMeasureMarks')]
        check(prefix+'raw RPC official sequence',actual_values,[r['official'] for c in flow['cases'] for r in c['reads']])
        for i,frame in enumerate(frames):
            response=json.loads(frame['response']);check(prefix+f'RPC{i}.transport',[frame['http_status'],response.get('id'),response.get('error'),frame.get('failure')],[200,frame['request']['id'],None,None])
        runs.append(dict(name=name,RPC=flow['calls'],normal_C=normal_c,bound_C=len(flow['bounds']),worker_casts=cast_count))
    if args.live:
        deploy=load(BATCH/'deployment-v1/report.json')
        if not args.historical:
            check('current identity',snapshot(),deploy['after'])
            check('current DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(deploy['after']['path']).with_name('dwmapi.dll'))],[deploy['installed_after_sha256']]*2)
        for file,marker in [('sdk-build-v1.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check(file,marker in (BATCH/file).read_text(encoding='utf-8',errors='replace'),True)
        check('isolated boundaries','TimeAxis read boundaries: 0 failures' in (BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    if args.checkpoint:
        from verify_structured_boundary_evidence import exports
        check('exports unchanged',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
        checkpoint=load(BATCH/'ida-checkpoint-v1.json');check('IDA saved',[checkpoint['status'],checkpoint['readback_count']],['saved_and_readback_passed',4])
        check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256']);check('IDA notes',sha(BATCH/'ida-notes-v1.json'),checkpoint['notes_sha256'])
        content=load(BATCH/'content-live-v1/report.json');frames=[json.loads(r) for r in (BATCH/'content-live-v1/rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('content status',[content['status'],content['calls'],len(content['checks'])],['passed',4907,3770]);check('content identity',[content['before'],content['after']],[deploy['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=frames[self.index];self.index+=1;q,response=row['request'],json.loads(row['response'])
                check('contentRPC'+str(self.index)+'.request',[q['method'],q['params']],[method,params or {}]);check('contentRPC'+str(self.index)+'.transport',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None]);return response['result']
        old_fixture,old_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before'];replay=Replay();replay.run(True)
            checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('content raw coverage',replay.index,len(frames))
        finally:reads.FIXTURE,reads.snapshot=old_fixture,old_snapshot
        scalar_dir=BATCH/'scalar-regression-v1';scalar=load(scalar_dir/'report.json')
        check('scalar regression status',[scalar['status'],scalar['calls'],len(scalar['checks']),len(scalar['reads']),len(scalar['bounds'])],['scalar_reads_passed',272,1285,139,14])
        check('scalar regression identity',[scalar['before'],scalar['after']],[deploy['after']]*2)
        check('scalar regression checks',all(c['passed'] for c in scalar['checks']),True)
        check('scalar regression tool',sha(scalar_dir/'tool.py'),scalar['tool_sha256'])
        scalar_frames=[json.loads(r) for r in (scalar_dir/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        scalar_values=[json.loads(r['response'])['result'] for r in scalar_frames if r['request']['method']=='bridge.call' and r['request']['params']['method'] in ('getTimeOffset','getPitchOffset','getGainDecibel','getPan','isMuted','isSolo','isBounced')]
        check('scalar raw sequence',scalar_values,[r['official'] for r in scalar['reads']])
        for row in scalar['reads']:
            label='scalar.'+row['label'];key=row['key'];ti=int(re.search(r'tracks\[(\d+)\]',row['label'])[1]);track=fixture['tracks'][ti]
            if key.startswith('ref'):
                ri=int(re.search(r'refs\[(\d+)\]',row['label'])[1]);ref=[track['mainRef'],*track['groups']][ri]
                wanted=ref.get('blickOffset' if key=='refTime' else 'pitchOffset',0)
            elif key!='trackBounced':wanted=track['mixer'].get({'mixerGain':'gainDecibel','mixerPan':'pan','mixerMute':'mute','mixerSolo':'solo'}[key],False if key in ('mixerMute','mixerSolo') else 0)
            if key!='trackBounced':check(label+'.file',row['official'],wanted)
            guirow=row['capture']['rows'][0];worker=row['worker'];result=str(row['official']) if key=='refTime' else row['official']
            check(label+'.C',[guirow['C'],worker['C']],[result]*2)
            check(label+'.GUI casts',all(e['tid'] in scalar['identity']['gui'] for e in worker['events']),True)
            check(label+'.typed',worker['events'][-1]['typed'],guirow['raw'])
    files=[] if args.historical else ['sdk/backend/live/sv_access.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h','sdk/tests/test_layout_semantics.c','tools/probe_timeaxis_reads.py','tools/verify_timeaxis_reads.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']
    sources=[]
    for name in files:
        dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest);sources.append(dict(path=name,sha256=sha(dest)))
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,runs=runs,sources=sources,tool_sha256=sha(Path(__file__)))
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],checks=len(checks),runs=runs,failures=[c['path'] for c in checks if not c['passed']])))
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
