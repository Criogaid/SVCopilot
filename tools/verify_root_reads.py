"""Replay root/project/editor ABI evidence from raw calls, file and checkpoints."""
import argparse
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_root_reads import file_reference_ends
from audit_c_abi_ida import without_comments

ROOT,sha=reads.ROOT,reads.sha
BATCH=ROOT/'captures/revalidation-20261018/root-reads-v1'


def load(path):return json.loads(path.read_bytes().rstrip(b'\0'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--live',action='store_true');p.add_argument('--checkpoint',action='store_true')
    p.add_argument('--retention-run',type=Path,default=BATCH/'retention-live-v2')
    p.add_argument('--current-deployment',type=Path,default=BATCH/'deployment-v1/report.json')
    p.add_argument('--content-run',type=Path,default=BATCH/'content-live-v1')
    p.add_argument('--rejections',type=Path)
    p.add_argument('--historical',action='store_true',help='Replay retained calls without current process/IDB identity; require unchanged scoped readers and later session wiring')
    args=p.parse_args();out=args.out.resolve()
    if args.historical and (args.checkpoint or args.rejections):raise SystemExit('Historical root reuse excludes global checkpoint/content and project-open rejection scope')
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW captures output')
    out.mkdir(parents=True);checks=[];runs=[]
    def check(label,actual,expected):checks.append(dict(path=label,actual=actual,expected=expected,passed=actual==expected))
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';fixture=load(source);image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();expected_ends=file_reference_ends(fixture);expected_duration=max([0,*[r['end'] for r in expected_ends]])
    def macros(s):return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',s,re.M)}
    header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8');old=macros((BATCH/'before-v1/sv_layout.h').read_text(encoding='utf-8'));now=macros(header)
    if args.historical:
        from verify_track_removal_native import function_tokens
        frozen=BATCH/'verification-v2'
        session=ROOT/'captures/revalidation-20261018/session-foundation-v1'
        text=ROOT/'captures/revalidation-20261018/model-text-v1/verification-v3'
        for directory in (frozen,text):
            for row in load(directory/'report.json')['sources']:
                check('retained source '+str(directory.name)+'/'+row['path'],sha(directory/'sources'/row['path']),row['sha256'])
        for row in load(session/'built-sources-v2.json'):
            check('session compiled source '+row['path'],sha(session/'built-sources-v2'/row['path']),row['sha256'])
        selected={
            'sdk/backend/live/sv_access.c':('nav_typed','nav_array_entry','nav_track_ref','nav_pointer_main','nav_pointer_read',
                'sv_editor_get_current_track','sv_editor_get_current_group','project_duration_main','sv_project_get_duration',
                'copy_host_text_field','model_text_read_main','model_read_text','sv_project_get_file_name','root_read',
                'sv_get_current_project','sv_get_playback_control','sv_get_main_editor'),
        }
        for path,names in selected.items():
            for name in names:
                check('current root consumer '+name,function_tokens(ROOT/path,name),function_tokens(frozen/'sources'/path,name))
        # Cold root wiring was repaired after the root batch. Reuse its later
        # compiled source, not the superseded root_read_main implementation.
        path='sdk/backend/live/sv_access.c'
        check('later cold root wiring',function_tokens(ROOT/path,'root_read_main'),function_tokens(session/'built-sources-v2'/path,'root_read_main'))
        path='sdk/backend/live/sv_cores.c'
        session_names=('sv_resolve_document_from_tree','session_document_gui','session_wire_gui','session_begin_gui',
               'session_call_main','session_call','sv_session_begin','sv_session_wire','sv_session_document')
        for name in session_names:
            check('current root session dependency '+name,function_tokens(ROOT/path,name),function_tokens(session/'built-sources-v2'/path,name))
        for name in ('sv_memory_readable','sv_is_host_object'):
            path='sdk/backend/live/sv_layout.h'
            check('common receiver guard '+name,function_tokens(ROOT/path,name),function_tokens(session/'built-sources-v2'/path,name))
        for relative,previous,names in (
            ('sdk/backend/live/sv_access.c',frozen/'sources',('NavPointerOp','NavPointerRead','ProjectDurationRead','ModelTextKind','ModelTextRead','RootReadOp','RootRead')),
            ('sdk/backend/live/sv_cores.c',session/'built-sources-v2',('SessionOperation','SessionCall')),
        ):
            for name in names:
                pattern=r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;'
                def aggregate(path):return re.sub(r'\s+','',re.search(pattern,without_comments(path.read_text(encoding='utf-8')))[0])
                check('reader callback layout '+name,aggregate(ROOT/relative),aggregate(previous/relative))
        later=load(session/'sdk-live-v5/report.json');deployment=load(session/'deployment-v2/report.json')
        check('later session capture status',later['status'],'session_reconstruction_passed')
        check('later session exact identity',[later['before'],later['after']],[deployment['after']]*2)
        check('later session tool',sha(session/'sdk-live-v5/tool.py'),later['tool_sha256'])
        check('later session owner',sha(session/'deployment-v2/report.json'),later['ownership']['sha256'])
        check('later session fixture',later['source_after_sha256'],sha(source))
        check('later session reconstruction cases',len(later['cases']),2)
        for i,case in enumerate(later['cases']):
            events=case['capture']['events'];prefix=f'later cold root{i} '
            check(prefix+'sequence',[e['kind'] for e in events],['finish.enter','finish.leave','release.enter','dtor.enter','release.leave','ctor.enter','baseCtor.leave','ctor.leave','SDK.begin.leave'])
            check(prefix+'GUI',all(e['tid'] in later['identity']['gui'] for e in events),True)
            check(prefix+'actual document wired',case['capture']['state']['document']!='0x0',True)
            check(prefix+'observer',[events[6]['observer'],events[7]['state']['observer'],events[8]['state']['observer']!='0x0'],['0x0','0x0',True])
            check(prefix+'file tracks',case['info']['trackCount'],len(fixture['tracks']))
        check('caller text owner unchanged',without_comments((ROOT/'sdk/backend/live/sv_caller_text.h').read_text()),
              without_comments((text/'sources/sdk/backend/live/sv_caller_text.h').read_text()))
        # Check constants and host call types used by these functions only.
        # Global counts, new FX declarations and unrelated later setters do
        # not invalidate unchanged root readers.
        bodies=[]
        for path,names in selected.items():
            bodies.extend(' '.join(function_tokens(ROOT/path,name)) for name in names)
        bodies.extend(' '.join(function_tokens(ROOT/'sdk/backend/live/sv_cores.c',name)) for name in session_names)
        bodies.append(' '.join(function_tokens(ROOT/'sdk/backend/live/sv_access.c','root_read_main')))
        tokens=set(re.findall(r'\b(?:SV_\w+|Sv\w+)\b',' '.join(bodies)))
        later_header=(session/'built-sources-v2/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        prior=macros(later_header)
        relevant={k:v for k,v in prior.items() if k in tokens}
        check('used root/session constants unchanged',{k:now.get(k) for k in relevant},relevant)
        for name in sorted(t for t in tokens if t.startswith('SvHost')):
            pattern=r'typedef[^;]*\(\*'+re.escape(name)+r'\)[^;]*;'
            def signature(source):
                match=re.search(pattern,without_comments(source));return re.sub(r'\s+','',match[0]) if match else None
            check('retained host signature exists '+name,signature(later_header) is not None,True)
            check('used host signature '+name,signature(header),signature(later_header))
        for name in ('sv_get_current_project','sv_get_main_editor','sv_get_playback_control','sv_editor_get_current_track',
                     'sv_editor_get_current_group','sv_project_get_duration','sv_project_get_file_name'):
            pattern=r'^[^\n;{}]*\b'+name+r'\s*\([^;{}]*\)\s*;'
            def declaration(path):return re.sub(r'\s+','',re.search(pattern,without_comments(path.read_text(encoding='utf-8')),re.M)[0])
            check('public declaration '+name,declaration(ROOT/'sdk/include/sv_sdk.h'),declaration(frozen/'sources/sdk/include/sv_sdk.h'))
    else:
        check('old269 macros unchanged',{k:now.get(k) for k in old},old);check('two added macros',{k:now[k] for k in now.keys()-old.keys()},{'SV_TD_MAIN_EDITOR':'0x1418C8DA8ULL','SV_EDITOR_ACCESS_BYTES':'0x270'})
        check('public header code unchanged',re.sub(r'\s+','',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))),re.sub(r'\s+','',without_comments((BATCH/'before-v1/sv_sdk.h').read_text(encoding='utf-8'))))
    for row in load(BATCH/'before-v1/manifest.json'):check('before '+row['path'],sha(BATCH/'before-v1'/row['path']),row['sha256'])
    for directory in ('static-v1','reference-end-static-v1','reference-time-static-v1','reference-default-end-static-v1','reference-last-note-static-v1','playback-type-static-v1'):
        for path in (BATCH/directory).glob('*.json'):
            row=load(path)
            if isinstance(row,dict) and 'bytes_hex' in row:check('static '+str(path.relative_to(BATCH)),row['bytes_hex'],image[int(row['va'],16)-0x140000000:int(row['end_va'],16)-0x140000000].hex())
    if args.historical:
        catalogue=load(ROOT/'captures/thunk-tables.json')
        methods=load(BATCH/'static-v1/methods.json')
        tables=load(BATCH/'static-v1/index.json')['tables']
        check('root closure table coverage',len(tables),7)
        generated=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
        for row in tables:
            address=int(row['va'],16)
            check('root closure original bytes '+row['va'],row['bytes_hex'],image[address-0x140000000:address-0x140000000+24].hex())
        for row in methods.values():
            check('root catalogue address '+row['name'],int(catalogue[row['name']],16),int(row['table'],16))
            match=re.search(r'\{\s*"'+re.escape(row['name'])+r'"\s*,\s*(0x[0-9a-fA-F]+)ULL\s*,\s*(\d+)\s*,\s*(\d+)',generated)
            check('root generated address/arity '+row['name'],[int(match[1],16),int(match[2]),int(match[3])] if match else None,[int(row['table'],16),0,0])
        for directory in ('static-v1','dependencies-static-v1','completion-static-v1'):
            for path in (session/directory).glob('*.json'):
                row=load(path)
                if isinstance(row,dict) and 'bytes_hex' in row:check('session static '+str(path.relative_to(session)),row['bytes_hex'],image[int(row['va'],16)-0x140000000:int(row['end_va'],16)-0x140000000].hex())
    targets={'projectRoot':['0x1418c6a80'],'editorRoot':['0x1418c8da8'],'playbackRoot':['0x1418ae9e0'],'currentTrack':['0x1418c8da8','0x1418af0d8'],'currentGroup':['0x1418c8da8','0x1418ae180'],'fileName':['0x1418c6a80'],'duration':['0x1418c6a80']}
    for directory,fixed in [(BATCH/'baseline-v3',False)]+([(BATCH/'sdk-live-v1',True),(args.retention_run.resolve(),True)] if args.live else []):
        name=str(directory.relative_to(ROOT/'captures'));flow=load(directory/'report.json');prefix=name+':'
        check(prefix+'status',flow['status'],'root_reads_passed' if fixed else 'root_baseline_passed');check(prefix+'checks',all(c['passed'] for c in flow['checks']),True)
        check(prefix+'tool snapshot',sha(directory/'tool.py'),flow['tool_sha256']);check(prefix+'identity',flow['before'],flow['after']);check(prefix+'source',flow['source_after_sha256'],sha(source));check(prefix+'messages',flow['instrumentation_messages'],[])
        owned=load(Path(flow['ownership']['path']));check(prefix+'ownership hash',sha(Path(flow['ownership']['path'])),flow['ownership']['sha256']);check(prefix+'owned identity',flow['before'],owned['after']);check(prefix+'copy',sha(Path(owned['fixture']['copy'])),sha(source))
        check(prefix+'disk DLL evidence',[r['sha256'] for r in flow['disk_files']],[owned['installed_after_sha256']]*2)
        guards=json.JSONDecoder().raw_decode((directory/'probe.js').read_text(encoding='utf-8').split('const evidence=',1)[1])[0]
        check(prefix+'guard count',len(guards),11 if fixed else 10)
        for key,row in guards.items():check(prefix+'loaded guard '+key,row['hex'],image[int(row['va'],16)-0x140000000:int(row['end'],16)-0x140000000].hex())
        frames=[json.loads(r) for r in (directory/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        calls=[r for r in frames if r['request']['method']=='bridge.call'];observed_methods=[r['request']['params']['method'] for r in calls]
        cursor=0;casts_count=end_count=0
        check(prefix+'normal coverage',[r['key'] for r in flow['reads'][:7]],['projectRoot','fileName','duration','editorRoot','currentTrack','currentGroup','playbackRoot'])
        for row in flow['reads']:
            key=row['key'];label=prefix+key+str(cursor);cap=row['capture'];check(label+'.one event',len(cap['rows']),1);event=cap['rows'][0];worker=row['worker']
            check(label+'.no dropped events',[cap['dropped'],worker['dropped']],[0,0])
            wanted_method={'projectRoot':'getProject','fileName':'getFileName','duration':'getDuration','editorRoot':'getMainEditor','currentTrack':'getCurrentTrack','currentGroup':'getCurrentGroup','playbackRoot':'getPlayback'}[key]
            while cursor<len(calls) and calls[cursor]['request']['params']['method']!=wanted_method:cursor+=1
            check(label+'.raw RPC present',cursor<len(calls),True)
            frame=calls[cursor];cursor+=1;result=json.loads(frame['response'])['result']
            check(label+'.official raw RPC',row['official'],result['__handle__'] if isinstance(result,dict) and '__handle__' in result else result)
            check(label+'.GUI caller',event['tid'] in flow['identity']['gui'],True);check(label+'.worker caller',worker['tid'] not in flow['identity']['gui'],True)
            if key.endswith('Root'):check(label+'.C',[event['C'],worker['C']],[event['raw']]*2)
            elif key in ('currentTrack','currentGroup'):check(label+'.C',[event['C'],worker['C']],[event['child']]*2)
            elif key=='fileName':
                check(label+'.C',[event['C']['text'],worker['C']['text']],[row['official']]*2)
                check(label+'.path is exact copy',sha(Path(row['official'])),sha(source))
                check(label+'.SDK owns text',[event['C']['pointer']!=event['nativeText'],worker['C']['pointer']!=event['nativeText']],[fixed]*2)
            else:
                check(label+'.C',[int(event['C']),int(worker['C'])],[row['official']]*2);check(label+'.independent file',abs(row['official']-expected_duration)<=1,True)
                check(label+'.42 Ref slots',len(event['referenceEndSlots']),len(expected_ends))
                for slot in event['referenceEndSlots']:check(label+'.Ref end slot',slot['end'],'0x140766650')
            if fixed:
                casts=[e for e in worker['events'] if e['kind']=='cast'];casts_count+=len(casts)
                check(label+'.cast targets',[e['target'] for e in casts],targets[key])
                for i,e in enumerate(casts):
                    check(label+f'.cast{i}.ABI',[e['source'],e['delta'],e['flags']],['0x1418ae200',0,0]);check(label+f'.cast{i}.GUI',e['tid'] in flow['identity']['gui'],True)
                    check(label+f'.cast{i}.receiver',e['raw'],event['raw'] if i==0 else event['child']);check(label+f'.cast{i}.typed',e['typed'],e['raw'])
                check(label+'.all native GUI',all(e['tid'] in flow['identity']['gui'] for e in worker['events']),True)
                if key=='duration':
                    ends=[e for e in worker['events'] if e['kind']=='referenceEnd'];end_count+=len(ends);check(label+'.end coverage',len(ends),len(expected_ends))
                    for slot,e,wanted in zip(event['referenceEndSlots'],ends,expected_ends):
                        check(label+str(wanted)+'.order',[slot['track'],slot['ref'],e['raw']],[wanted['track'],wanted['ref'],slot['raw']]);check(label+str(wanted)+'.file end',abs(int(e['value'])-wanted['end'])<=(1 if wanted['source']=='audio metadata via tempo' else 0),True)
            elif key=='editorRoot':check(label+'.old window helper on worker',[e['tid'] for e in worker['events'] if e['kind']=='activeWindow'],[worker['tid']])
        check(prefix+'bounds',len(flow['bounds']),8 if fixed else 0)
        for i,row in enumerate(flow['bounds']):
            check(prefix+f'bound{i}.neutral',row['C']['text'] if row['key']=='fileName' else row['C'],'' if row['key']=='fileName' else '0' if row['key']=='duration' else '0x0')
            check(prefix+f'bound{i}.GUI',all(e['tid'] in flow['identity']['gui'] for e in row['events']),True)
        check(prefix+'file reference oracle',flow['file_reference_ends'],expected_ends)
        for i,frame in enumerate(frames):
            response=json.loads(frame['response']);check(prefix+f'RPC{i}.transport',[frame['http_status'],response.get('id'),response.get('error'),frame.get('failure')],[200,frame['request']['id'],None,None])
        if flow.get('retention'):
            unicode_open=next(f for f in frames if f['request']['method']=='ui.open_project' and f['request']['params']['path']==flow['unicode_fixture']['path'])
            check(prefix+'wire request saved',json.loads(unicode_open['request_json']),unicode_open['request'])
            check(prefix+'exact wire encoding',unicode_open['request_json'],json.dumps(unicode_open['request'],allow_nan=False,ensure_ascii=flow['wire_ensure_ascii']))
            check(prefix+'literal Unicode mode',Path(flow['unicode_fixture']['path']).name in unicode_open['request_json'],not flow['wire_ensure_ascii'])
            check(prefix+'Unicode fixture',sha(Path(flow['unicode_fixture']['path'])),sha(source));check(prefix+'original retained',flow['retained_original'],flow['reads'][1]['worker']['C']['text'])
            check(prefix+'Unicode retained',flow['retained_unicode'],str(Path(flow['unicode_fixture']['path'])));check(prefix+'restored path',str(Path(flow['restored_info']['fileName']).resolve()),str(Path(owned['fixture']['copy']).resolve()))
        runs.append(dict(name=name,RPC=flow['calls'],C_calls=2*len(flow['reads'])+len(flow['bounds']),normal_worker_casts=casts_count,observed_reference_ends=end_count))
    failure=load(BATCH/'baseline-v1/report.json');check('preserve RPC class failure',failure['status'],'failed');check('failed baseline all checks passed',all(c['passed'] for c in failure['checks']),True);check('RPC failure reason','-32606' in failure['failure'],True)
    check('failed SDK v1 preserved','Native name cores: 17 failures' in (BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    if args.live:
        failure=load(BATCH/'retention-live-v1/report.json');check('escaped Unicode failure preserved',failure['status'],'failed');check('escaped Unicode error','sdkCode -3' in failure['failure'],True)
        check('escaped Unicode failure restored',str(Path(failure['restored_info']['fileName']).resolve()),str(Path(load(BATCH/'deployment-v1/report.json')['fixture']['copy']).resolve()))
        failed_frames=[json.loads(r) for r in (BATCH/'retention-live-v1/rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        rejected=[f for f in failed_frames if f['request']['method']=='ui.open_project' and 'error' in json.loads(f['response'])]
        check('exactly one rejected Unicode open',len(rejected),1)
        check('failed path was Unicode fixture',rejected[0]['request']['params']['path'],failure['unicode_fixture']['path'])
        if not args.historical:
            owned=load(args.current_deployment);check('current identity',snapshot(),owned['after']);check('current DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(owned['after']['path']).with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
        for name,marker in [('sdk-build-v2.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check(name,marker in (BATCH/name).read_text(encoding='utf-8',errors='replace'),True)
    if args.checkpoint:
        from verify_structured_boundary_evidence import exports
        check('exports unchanged',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
        checkpoint=load(BATCH/'ida-checkpoint-v1.json');check('IDA saved',[checkpoint['status'],checkpoint['readback_count']],['saved_and_readback_passed',15]);check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256']);check('IDA notes',sha(BATCH/'ida-notes-v1.json'),checkpoint['notes_sha256'])
        notes=load(BATCH/'ida-notes-v1.json');check('IDA note count',len(notes),15)
        for row in notes:check('IDA preserved old comment '+row['va'],row['after'].startswith(row['before']),True)
        content=load(args.content_run/'report.json');frames=[json.loads(r) for r in (args.content_run/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('content status',[content['status'],content['calls'],len(content['checks'])],['passed',4907,3770]);check('content identity',[content['before'],content['after']],[owned['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=frames[self.index];self.index+=1;q,response=row['request'],json.loads(row['response'])
                check('contentRPC'+str(self.index)+'.request',[q['method'],q['params']],[method,params or {}]);check('contentRPC'+str(self.index)+'.transport',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None]);return response['result']
        original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before'];replay=Replay();replay.run(True);checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('raw content coverage',replay.index,len(frames))
        finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
    if args.rejections:
        project_batch=args.rejections.parent
        for row in load(project_batch/'before-v1/manifest.json'):check('project before '+row['path'],sha(project_batch/'before-v1'/row['path']),row['sha256'])
        for row in load(project_batch/'built-sources-v1.json'):
            built=project_batch/'built-sources-v1'/row['path'];check('built source hash '+row['path'],sha(built),row['sha256'])
            current=ROOT/row['path']
            # Comment stripping preserves source line numbers; added comment
            # lines are not a code change. Keep nonempty code lines/literals.
            check('no functional post-build edit '+row['path'],
                  [line for line in without_comments(current.read_text(encoding='utf-8')).splitlines() if line.strip()],
                  [line for line in without_comments(built.read_text(encoding='utf-8')).splitlines() if line.strip()])
        for name,marker in [('sdk-build-v2.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check('project '+name,marker in (project_batch/name).read_text(encoding='utf-8',errors='replace'),True)
        check('project offline slice test','Project-open JSON boundary: 0 failures; 8 SDK calls, 7 handle resets' in (project_batch/'sdk-build-v2.log').read_text(encoding='utf-8',errors='replace'),True)
        for name in ('sdk/core/sv_bridge_json.c','sdk/core/sv_bridge_json.h'):check('shared owner unchanged '+name,sha(ROOT/name),sha(project_batch/'before-v1'/name))
        flow=load(args.rejections/'report.json');check('rejections passed',flow['status'],'project_open_rejections_passed')
        check('rejections checks',all(c['passed'] for c in flow['checks']),True);check('rejections identity',flow['before'],flow['after'])
        check('rejections current deployment',flow['after'],load(args.current_deployment)['after'])
        check('rejections tool',sha(args.rejections/'tool.py'),flow['tool_sha256']);check('rejections original handle filename',flow['loaded_before'],flow['loaded_after'])
        frames=[json.loads(r) for r in (args.rejections/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        opens=[r for r in frames if r['request']['method']=='ui.open_project'];check('rejections case count',[len(opens),len(flow['cases'])],[13,13])
        for i,(frame,row) in enumerate(zip(opens,flow['cases'])):
            response=json.loads(frame['response']);missing=i==len(opens)-1
            check(f'reject{i} params',frame['request']['params'],row['params']);check(f'reject{i} wire',json.loads(frame['request_json']),frame['request'])
            check(f'reject{i} raw error',response['error'],row['error']);check(f'reject{i} code',response['error']['code'],-32000 if missing else -32602)
            check(f'reject{i} SDK/native entries',[e['kind'] for e in row['events']],['SDK'] if missing else [])
            if missing:check('missing SDK exact path',row['events'][0]['path'],frame['request']['params']['path'])
            check(f'reject{i} transport',[frame['http_status'],response['id']],[200,frame['request']['id']])
    files=['sdk/backend/live/sv_access.c','sdk/backend/live/sv_cores.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h','sdk/tests/test_layout_semantics.c','sdk/tests/test_note_text_reads.c','sdk/tests/test_native_names.c','sdk/tests/test_native_offsets.c','tools/extract_root_reads_ida.py','tools/probe_root_reads.py','tools/verify_root_reads.py','tools/revalidate_sample_reads.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md'];sources=[]
    if args.historical:files=[]
    if args.rejections:files+=['sdk/backend/live/sv_rpc_legacy.c','sdk/core/sv_bridge_json.c','sdk/core/sv_bridge_json.h','sdk/tests/test_rpc_project.c','sdk/tests/run_native_regressions.py','tools/probe_project_open_json.py','docs/BRIDGE_JSON.md']
    for name in files:
        dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest);sources.append(dict(path=name,sha256=sha(dest)))
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,runs=runs,sources=sources,tool_sha256=sha(Path(__file__)),inputs={'retention':str(args.retention_run.resolve()),'deployment':str(args.current_deployment.resolve()),'content':str(args.content_run.resolve()),'rejections':str(args.rejections.resolve()) if args.rejections else None})
    report['historical_reuse']=args.historical
    report['limits']=['Seven root/editor/project readers only; borrowed model lifetime and host startup/multiwindow behavior remain outside this evidence.',
                      'Later cold wiring is matched to compiled session sources and warm-process reconstruction events; no new session error/discard or mutation acceptance.',
                      'Historical process/build identities are capture provenance, not current listener identity.'] if args.historical else []
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],checks=len(checks),runs=runs,failures=[c['path'] for c in checks if not c['passed']])))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
