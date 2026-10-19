"""Replay bounded notifications/history from raw calls and independent file data."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from audit_c_abi_ida import without_comments
from verify_structured_boundary_evidence import exports

ROOT,sha=reads.ROOT,reads.sha
BATCH=ROOT/'captures/revalidation-20261018/notification-chain-v1'
def load(path):return json.loads(path.read_text(encoding='utf-8-sig').rstrip('\0'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--content',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--checkpoint',action='store_true')
    args=parser.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use new captures output')
    out.mkdir(parents=True);shutil.copyfile(Path(__file__),out/'tool.py');checks=[]
    def persist(status,**extra):
        (out/'report.json').write_text(json.dumps(dict(status=status,checks=checks,**extra),ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
    original_hook=sys.excepthook
    def failed(kind,error,tb):persist('verifier_error',failure=repr(error));original_hook(kind,error,tb)
    sys.excepthook=failed
    def check(label,actual,expected):checks.append(dict(path=label,actual=actual,expected=expected,passed=actual==expected))
    owned=load(BATCH/'deployment-v1/report.json');fixture=load(ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp')
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    for directory in ('static-v1','dispatch-static-v1','listeners-static-v1'):
        for path in (BATCH/directory).glob('*.json'):
            row=load(path)
            if 'bytes_hex' in row:check('input bytes '+path.name,row['bytes_hex'],image[int(row['va'],16)-0x140000000:int(row['end_va'],16)-0x140000000].hex())
    worker=None
    for name in ('readonly-v1','mutation-v1','history-worker-v1','history-worker-v2'):
        directory=BATCH/name;run=load(directory/'report.json');prefix=name+' '
        check(prefix+'status',run['status'],'notification_history_passed' if name.startswith('history') else 'notification_readonly_passed')
        check(prefix+'tool',sha(directory/'tool.py'),run['tool_sha256']);check(prefix+'identity',run['before'],run['after']);check(prefix+'messages',run['messages'],[])
        check(prefix+'source preserved',sha(ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'),run['fixture']['sha256'])
        check(prefix+'restored',Path(run['restored_info']['fileName']).resolve(),Path(run['fixture']['path']).resolve())
        check(prefix+'finish descendants',[e['kind'] for e in run['finish']['events']],['finish.enter','finish.leave'])
        check(prefix+'finish counter',run['finish']['after'],dict(active=False,count=run['finish']['before']['count']+1))
        check(prefix+'snapshot GUI',run['listeners']['events'][0]['tid'] in run['identity']['gui'],True)
        lists=run['listeners']['events'][0]['lists'];callbacks=[r['callback'] for a in lists for r in a['rows']]
        check(prefix+'actual listener order',callbacks,['0x140a80b10','0x140ac39d0','0x140bd6070','0x140dab1f0'])
        if name!='readonly-v1':
            check(prefix+'mutation flag',run['mutation'],True);check(prefix+'phase coverage',[r['label'] for r in run['phases']],['setOnset','undo','redo','undo-final'])
            selected=run['selected_file_note'];group=fixture['library'][selected['group_index']];note=group['notes'][selected['index']]
            check(prefix+'file group UUID',selected['uuid'],group['uuid']);check(prefix+'file note',selected['note'],note)
            for phase in run['phases']:
                events=phase['capture']['events'];label=prefix+phase['label']+' ';check(label+'all GUI',all(e['tid'] in run['identity']['gui'] for e in events),True);check(label+'no drops',phase['capture']['dropped'],0)
                stack=[];completed=[]
                for event in events:
                    if event['kind']=='dispatch.enter':stack.append(dict(start=event,entries=[],returns=[]))
                    elif event['kind']=='listener.enter':
                        check(label+'listener has dispatch',bool(stack),True)
                        if stack:stack[-1]['entries'].append(event)
                    elif event['kind']=='listener.leave':
                        if stack:stack[-1]['returns'].append(event)
                    elif event['kind']=='dispatch.leave':
                        frame=stack.pop();start=frame['start'];check(label+'dispatch identity',event['operation'],start['operation'])
                        entries,returns=frame['entries'],frame['returns'];expected_listeners=[] if start['async'] else ['listener0','listener1','listener2','listener3']
                        check(label+'sync delivery / async enqueue',[e['name'] for e in entries],expected_listeners);check(label+'matching callback returns',[e['name'] for e in returns],expected_listeners)
                        check(label+'equal descriptor',all(e['operation']==start['operation'] and e['table']==start['table'] for e in entries),True)
                        check(label+'equal owned path copies',all(e['path']==start['path'] for e in entries),True)
                        # The listener lists also receive changes from other roots.
                        # Require the active Project route for the known Note op;
                        # Document's static filter ignores mismatching other roots.
                        if start['table']=='0x14159cc90':
                            check(label+'note is synchronous',start['async'],0)
                            check(label+'note rooted',start['rooted'],1)
                            check(label+'correct Note project route',start['path'][0][-1],entries[0]['projectId'])
                        completed.append(frame)
                check(label+'all dispatch returned',stack,[])
                check(label+'note change kind',any(f['start']['table']=='0x14159cc90' for f in completed),True)
        frames=[json.loads(line) for line in (directory/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check(prefix+'RPC count',len(frames),run['calls'])
        onsets=[];setter_args=[]
        for i,row in enumerate(frames):
            q=response=None;q=row['request'];response=json.loads(row['response'])
            check(prefix+f'RPC{i} transport',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None]);check(prefix+f'RPC{i} encoding',json.loads(row['request_json']),q)
            if q['method']=='bridge.call':
                if q['params']['method']=='getOnset':onsets.append(response['result'])
                if q['params']['method']=='setOnset':setter_args.append(q['params']['args'])
        if name!='readonly-v1':
            original=run['selected_file_note']['note']['onset'];check(prefix+'raw onset round trip',onsets,[original,original+16,original,original+16,original]);check(prefix+'raw setter',setter_args,[[original+16]])
        if name.startswith('history'):
            check(prefix+'current deployment',[run['before'],run['after']],[owned['after']]*2)
        if name=='history-worker-v2':worker=run
    calls=worker['history_calls'];check('ten C history calls',len(calls),10)
    check('C results',[r['result'] for r in calls],[-2,-3,False,False,False,False,0,True,True,True])
    expected_operations=['newRecord','newRecord','undo','redo','undo','redo','newRecord','undo','redo','undo']
    check('C operation sequence',[r['operation'] for r in calls],expected_operations)
    manager=next(e['manager'] for e in calls[6]['events'] if e['kind']=='newUndo.enter')
    for i,row in enumerate(calls):
        label=f'C{i} ';events=row['events'];check(label+'worker',row['tid'] not in worker['identity']['gui'],True);check(label+'GUI',all(e['tid'] in worker['identity']['gui'] for e in events),True);check(label+'drops',row['dropped'],0)
        casts=[e for e in events if e['kind']=='Project.cast'];check(label+'cast count',len(casts),0 if i in (0,3) else 1)
        for cast in casts:
            check(label+'RTTI',[cast['delta'],cast['source'],cast['target'],cast['flags']],[0,'0x1418ae200','0x1418c6a80',0])
            check(label+'typed Project result',cast['result'],'0x0' if i in (1,2) else worker['listeners']['project'])
        if i<4:check(label+'no native history',all(e['kind']=='Project.cast' for e in events),True)
        elif i==6:
            check(label+'next boundary pending',[e['pending'] for e in events if e['kind']=='newUndo.leave'],[1]);check(label+'boundary count',row['after']['count'],row['before']['count']+1)
            check(label+'no invented notification',any(e['kind']=='dispatch.enter' for e in events),False)
        else:
            op=row['operation'];start=next(e for e in events if e['kind']==op+'.enter');end=next(e for e in events if e['kind']==op+'.leave')
            check(label+'same manager',[start['manager'],end['manager']],[manager]*2);check(label+'native bool',end['result'],i>=7)
            check(label+'cursor direction',end['index']-start['index'],0 if i<7 else 1 if op=='redo' else -1)
            check(label+'finish only after applied active',len([e for e in events if e['kind']=='finish.enter']),int(i>=7 and row['before']['active']))
            if i<7:check(label+'empty state unchanged',row['after'],row['before'])
    def macros(path):return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',path.read_text(encoding='utf-8'),re.M)}
    old=macros(BATCH/'before-v1/sdk/backend/live/sv_layout.h');now=macros(ROOT/'sdk/backend/live/sv_layout.h');old['SV_UNDO_MANAGER_ACCESS_BYTES']='0x8A';check('only manager span added',now,old)
    normalize=lambda p:re.sub(r'\s+','',without_comments(p.read_text(encoding='utf-8')))
    check('public C contract unchanged',normalize(ROOT/'sdk/include/sv_sdk.h'),normalize(BATCH/'before-v1/sdk/include/sv_sdk.h'))
    check('numeric consumer annotations only',normalize(ROOT/'sdk/backend/live/sv_access.c'),normalize(BATCH/'before-v1/sdk/backend/live/sv_access.c'))
    check('PE exports unchanged',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
    for row in load(BATCH/'built-sources-v1.json'):
        saved=BATCH/'built-sources-v1'/row['path'];check('build snapshot '+row['path'],sha(saved),row['sha256']);check('built code '+row['path'],normalize(ROOT/row['path']),normalize(saved))
    for name,marker in [('sdk-build-v1.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check(name,marker in (BATCH/name).read_text(encoding='utf-8',errors='replace'),True)
    check('new isolated history','History GUI/type/ownership boundaries: 0 failures; 2 native boundaries, 4 steps' in (BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    check('first failure preserved','maybe-uninitialized' in (BATCH/'native-regressions-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    check('second failure preserved','12 failures; 0 native boundaries, 0 steps' in (BATCH/'native-regressions-v2.log').read_text(encoding='utf-8',errors='replace'),True)
    if args.content:
        content=load(args.content/'report.json');frames=[json.loads(line) for line in (args.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()];check('content result',content['status'],'passed');check('content deployment',[content['before'],content['after']],[owned['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
            def save(self):pass
            def request(self,method,params=None):
                row=frames[self.index];self.index+=1;q=row['request'];response=json.loads(row['response']);check(f'contentRPC{self.index} request',[q['method'],q['params']],[method,params or {}]);check(f'contentRPC{self.index} response',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None]);return response['result']
        original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before'];replay=Replay();replay.run(True);checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('all raw content',replay.index,len(frames))
        finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
    if args.live:
        check('current identity',snapshot(),owned['after']);check('current DLL',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(owned['after']['path']).with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
    if args.checkpoint:
        checkpoint=load(BATCH/'ida-checkpoint-v1.json');check('IDA saved',[checkpoint['status'],checkpoint['readback_count']],['saved_and_readback_passed',15]);check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256']);check('IDA annotations',sha(Path(checkpoint['notes_path'])),checkpoint['notes_sha256'])
    sources=[]
    for name in ('sdk/backend/live/sv_cores.c','sdk/backend/live/sv_access.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h','sdk/tests/run_native_regressions.py','sdk/tests/test_history_boundary.c','sdk/tests/test_native_names.c','sdk/tests/test_native_offsets.c','sdk/tests/test_layout_semantics.c','tools/probe_notification_chain.py','tools/verify_notification_chain.py','tools/annotate_notification_chain_ida.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md'):
        dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest);sources.append(dict(path=name,sha256=sha(dest)))
    status='passed' if all(c['passed'] for c in checks) else 'failed';persist(status,sources=sources,tool_sha256=sha(Path(__file__)))
    print(json.dumps(dict(status=status,checks=len(checks),failures=[c['path'] for c in checks if not c['passed']])))
    return 0 if status=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
