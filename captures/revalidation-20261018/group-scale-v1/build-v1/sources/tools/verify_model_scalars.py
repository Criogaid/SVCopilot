"""Replay scalar C/native/file evidence, original failures and final snapshots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

ROOT,sha=reads.ROOT,reads.sha
BATCH=ROOT/'captures/revalidation-20261018/model-scalars-v1'


def load(path):return json.loads(path.read_bytes().rstrip(b'\0'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--live',action='store_true')
    p.add_argument('--checkpoint',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW output below captures')
    out.mkdir(parents=True);checks=[];runs=[]
    def check(label,actual,expected):checks.append(dict(path=label,actual=actual,expected=expected,passed=actual==expected))
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';fixture=load(source)
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
    def macros(s):return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',s,re.M)}
    check('layout constants unchanged',macros(header),macros((BATCH/'before-v1/sv_layout.h').read_text(encoding='utf-8')))
    for item in load(BATCH/'before-v1/manifest.json'):
        check('before '+item['path'],sha(BATCH/'before-v1'/item['path']),item['sha256'])
    from audit_c_abi_ida import without_comments
    check('public header code unchanged',re.sub(r'\s+','',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))),
          re.sub(r'\s+','',without_comments((BATCH/'before-v1/sv_sdk.h').read_text(encoding='utf-8'))))
    td={k:hex(int(re.search(r'^#define[ \t]+SV_TD_'+v+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16))
        for k,v in {'source':'NESTED_OBJECT','ref':'GROUP_REF','track':'TRACK','mixer':'MIXER'}.items()}
    keytype={'refTime':'ref','refPitch':'ref','mixerGain':'mixer','mixerPan':'mixer','mixerMute':'track','mixerSolo':'track','trackBounced':'track'}
    counts={'refTime':42,'refPitch':42,'mixerGain':11,'mixerPan':11,'mixerMute':11,'mixerSolo':11,'trackBounced':11}
    for file in (BATCH/'static-v1').glob('*.json'):
        data=load(file)
        if 'bytes_hex' in data:
            lo,hi=int(data['va'],16)-0x140000000,int(data['end_va'],16)-0x140000000
            check('static '+file.stem,data['bytes_hex'],image[lo:hi].hex())
    for name,baseline in [('baseline-v2',True)]+([('sdk-live-v1',False)] if args.live else []):
        directory=BATCH/name;flow=load(directory/'report.json');prefix=name+':'
        check(prefix+'status',flow['status'],'scalar_baseline' if baseline else 'scalar_reads_passed')
        check(prefix+'recorded checks',all(c['passed'] for c in flow['checks']),True)
        check(prefix+'identity',flow['after'],flow['before']);check(prefix+'messages',flow['instrumentation_messages'],[])
        check(prefix+'source',flow['source_after_sha256'],sha(source));check(prefix+'copy',sha(Path(flow['fixture']['path'])),sha(source))
        owned=load(Path(flow['ownership']['path']));check(prefix+'ownership hash',sha(Path(flow['ownership']['path'])),flow['ownership']['sha256'])
        check(prefix+'owned identity',flow['before'],owned['after'])
        check(prefix+'DLLs',[e['sha256'] for e in flow['disk_files']],[owned['installed_after_sha256']]*2)
        check(prefix+'tool snapshot',sha(directory/'tool.py'),flow['tool_sha256'])
        check(prefix+'coverage',dict(Counter(r['key'] for r in flow['reads'])),counts)
        guards=json.JSONDecoder().raw_decode((directory/'probe.js').read_text(encoding='utf-8').split('const evidence=',1)[1])[0]
        check(prefix+'loaded byte guards',sorted(guards),sorted([*keytype,'dynamicCast']))
        for key,row in guards.items():
            check(prefix+'guard '+key,row['hex'],image[int(row['va'],16)-0x140000000:int(row['end'],16)-0x140000000].hex())
        frames=[json.loads(r) for r in (directory/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        official_values=[]
        for frame in frames:
            if frame['request']['method']=='bridge.call' and frame['request']['params']['method'] in {'getTimeOffset','getPitchOffset','getGainDecibel','getPan','isMuted','isSolo','isBounced'}:
                official_values.append(json.loads(frame['response'])['result'])
        check(prefix+'raw RPC sequence',official_values,[r['official'] for r in flow['reads']])
        for row in flow['reads']:
            label=prefix+row['label'];key=row['key'];ti=int(re.search(r'tracks\[(\d+)\]',row['label'])[1]);t=fixture['tracks'][ti]
            if key.startswith('ref'):
                ri=int(re.search(r'refs\[(\d+)\]',row['label'])[1]);ref=[t['mainRef'],*t['groups']][ri]
                expected=ref.get('blickOffset' if key=='refTime' else 'pitchOffset',0)
            elif key=='trackBounced':expected=None
            else:expected=t['mixer'].get({'mixerGain':'gainDecibel','mixerPan':'pan','mixerMute':'mute','mixerSolo':'solo'}[key],False if key in ('mixerMute','mixerSolo') else 0)
            check(label+'.oracle scope',row['file_oracle'],key!='trackBounced')
            if key!='trackBounced':check(label+'.file',row['official'],expected);check(label+'.recorded expectation',row['expected'],expected)
            capture=row['capture'];worker=row['worker'];check(label+'.one event',len(capture['rows']),1);guirow=capture['rows'][0]
            result=str(row['official']) if key=='refTime' else row['official']
            check(label+'.GUI C',guirow['C'],result);check(label+'.worker C',worker['C'],result)
            check(label+'.worker receiver',worker['receiver'],guirow['receiver'])
            check(label+'.GUI caller',guirow['tid'] in flow['identity']['gui'],True);check(label+'.worker caller',worker['tid'] not in flow['identity']['gui'],True)
            chain=[td['track'],td['mixer']] if key in ('mixerMute','mixerSolo') else [] if baseline else [td[keytype[key]]]
            check(label+'.worker casts',[e['target'] for e in worker['events']],chain)
            for i,e in enumerate(worker['events']):
                check(label+f'.cast{i}.thread',e['tid'] in flow['identity']['gui'],True)
                check(label+f'.cast{i}.ABI',[e['source'],e['delta'],e['flags']],[td['source'],0,0])
                check(label+f'.cast{i}.receiver',e['raw'],guirow['receiver'] if i==0 else guirow['raw'])
                check(label+f'.cast{i}.typed',e['typed'],guirow['raw'] if i==len(chain)-1 else guirow['receiver'])
            check(label+'.drops',worker['dropped'],0)
        check(prefix+'bounds',len(flow['bounds']),0 if baseline else 14)
        for i,row in enumerate(flow['bounds']):
            check(prefix+f'bound{i}.zero',row['C'],'0' if row['key']=='refTime' else 0)
            check(prefix+f'bound{i}.GUI',all(e['tid'] in flow['identity']['gui'] for e in row['events']),True)
            check(prefix+f'bound{i}.reject RTTI',[e['target'] for e in row['events']],[] if row['reason']=='NULL' else [td[keytype[row['key']]]])
            if row['reason']=='wrong type':check(prefix+f'bound{i}.cast NULL',row['events'][0]['typed'],'0x0')
        runs.append({'path':str(directory),'sha256':sha(directory/'report.json'),'RPC':flow['calls'],'C':2*len(flow['reads'])+len(flow['bounds']),'checks':len(flow['checks'])})
    failure=load(BATCH/'baseline-v1/report.json')
    check('preserve tool failure',failure['status'],'failed');check('failure scope',[c['path'] for c in failure['checks'] if not c['passed']],['tracks[0].mute.GUI.targets'])
    if args.live:
        deploy=load(BATCH/'deployment-v1/report.json');check('current identity',snapshot(),deploy['after'])
        check('current DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(deploy['after']['path']).with_name('dwmapi.dll'))],[deploy['installed_after_sha256']]*2)
        for file,marker in [('sdk-build-v1.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check(file,marker in (BATCH/file).read_text(encoding='utf-8',errors='replace'),True)
        check('production scalar boundaries','Model scalar boundaries: 0 failures' in (BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    if args.checkpoint:
        from verify_structured_boundary_evidence import exports
        check('export names unchanged',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
        checkpoint=load(BATCH/'ida-checkpoint-v1.json')
        check('IDA saved',[checkpoint['status'],checkpoint['readback_count']],['saved_and_readback_passed',7])
        check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256'])
        check('IDA notes',sha(BATCH/'ida-notes-v1.json'),checkpoint['notes_sha256'])
        flow=load(BATCH/'content-live-v1/report.json');frames=[json.loads(r) for r in (BATCH/'content-live-v1/rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('content status',[flow['status'],flow['calls'],len(flow['checks'])],['passed',4907,3770])
        check('content identity',[flow['before'],flow['after']],[deploy['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=frames[self.index];self.index+=1;q,response=row['request'],json.loads(row['response'])
                check('contentRPC'+str(self.index)+'.request',[q['method'],q['params']],[method,params or {}])
                check('contentRPC'+str(self.index)+'.transport',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None])
                return response['result']
        original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(flow['fixture']['path']);reads.snapshot=lambda:flow['before']
            replay=Replay();replay.run(True);checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks'])
            check('content replay coverage',replay.index,len(frames));check('content file comparisons',len(replay.report['checks']),3770)
        finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
    files=['sdk/backend/live/sv_access.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h','sdk/tests/test_layout_semantics.c','tools/probe_model_scalars.py','tools/extract_model_scalars_ida.py','tools/verify_model_scalars.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']
    snapshots=[]
    for name in files:
        dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest);snapshots.append({'path':name,'sha256':sha(dest)})
    result={'status':'passed' if all(c['passed'] for c in checks) else 'failed','checks':checks,'runs':runs,'snapshots':snapshots,'tool_sha256':sha(Path(__file__))}
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'checks':len(checks),'failures':[c for c in checks if not c['passed']]}))
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
