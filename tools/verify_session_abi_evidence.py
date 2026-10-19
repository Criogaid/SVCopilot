"""Independently replay session evidence, content RPCs and source/build identity."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_root_reads import file_reference_ends
from audit_c_abi_ida import without_comments
from verify_structured_boundary_evidence import exports
from verify_track_removal_native import function_tokens
from verify_model_scalars import compare_scalar_consumers, compare_scalar_abi

ROOT, sha = reads.ROOT, reads.sha
BATCH = ROOT / 'captures/revalidation-20261018/session-foundation-v1'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig').rstrip('\0'))


def session_discard_tokens(path):
    """Compare the pre-existing disposal path with an empty C-factory owner list.

    Remove only this exact new guard. Any changed guard or adjacent statement
    stays visible. Nonempty retained-owner disposal is a separate acceptance.
    """
    tokens=function_tokens(path,'session_discard_gui')
    needle=re.findall(r'\w+|[^\w\s]',
        'sv_error_t owned_cleanup = host_created_models_clear(); '
        'if (owned_cleanup != SV_OK) return owned_cleanup;')
    sites=[i for i in range(len(tokens)) if tokens[i:i+len(needle)]==needle]
    if len(sites)>1:raise ValueError('Ambiguous session owner cleanup')
    if sites:del tokens[sites[0]:sites[0]+len(needle)]
    return tokens


def compare_session_consumers(check):
    frozen=BATCH/'built-sources-v2'
    names=('sv_observer_release','sv_observer_on_finish','sv_observer_runtime_error',
           'sv_observer_compile_error','sv_observer_invocation_error',
           'sv_session_is_active','sv_session_commit_count','sv_session_env',
           'sv_resolve_document_from_tree','session_document_gui','session_wire_gui',
           'session_begin_gui','session_finish_gui','session_end_gui','session_eval_gui',
           'session_call_main','session_call','sv_session_begin','sv_session_finish',
           'sv_session_end','sv_session_wire','sv_session_document','sv_session_eval')
    private=tuple(n for n in names if n.startswith('sv_') and not n.startswith('sv_session_'))
    relative='sdk/backend/live/sv_cores.c'
    for name in names+('session_discard_gui',):
        def signature(path):
            code=without_comments(path.read_text(encoding='utf-8'))
            return re.search(r'^[^\r\n;{}]*\b'+name+r'\s*\([^;{}]*\)\s*\{',code,re.M).group().split()
        check('complete session definition signature '+name,signature(ROOT/relative),signature(frozen/relative))
    for name in private:
        check('unchanged private session consumer '+name,function_tokens(ROOT/relative,name),function_tokens(frozen/relative,name))
    compare_scalar_consumers(frozen,{relative:tuple(n for n in names if n not in private),
        'sdk/backend/live/sv_layout.h':('sv_memory_readable','sv_is_valid_ptr')},check)
    check('empty-owner discard path',session_discard_tokens(ROOT/relative),session_discard_tokens(frozen/relative))
    compare_scalar_abi(frozen,set(function_tokens(frozen/relative,'session_discard_gui')),check)
    old=without_comments((frozen/relative).read_text(encoding='utf-8'))
    current=without_comments((ROOT/relative).read_text(encoding='utf-8'))
    for pattern in (r'typedef enum \{ SESSION_BEGIN,.*?\} SessionOperation;',
                    r'typedef struct \{ SessionOperation.*?\} SessionCall;',
                    r'static sv_error_t s_eval_status = .*?;',
                    r'static const SvHostScriptObserverVtable.*?s_svObserver = .*?;'):
        check('session private dispatch/observer layout',re.search(pattern,current,re.S).group().split(),re.search(pattern,old,re.S).group().split())
    pattern=r'typedef struct \{[^{}]*\} SvHostScriptObserverVtable;'
    check('complete five-slot observer type',re.search(pattern,without_comments((ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')),re.S).group().split(),
          re.search(pattern,without_comments((frozen/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')),re.S).group().split())
    track=without_comments((ROOT/'sdk/backend/live/sv_track.c').read_text(encoding='utf-8'))
    check('C-factory owner list initially empty','static CreatedOwner* s_created_models;' in track,True)
    expected='host_created_models_clear(void) { while (s_created_models) { sv_error_t status = created_owner_remove(s_created_models->raw); if (status != SV_OK) return status; } return SV_OK; }'
    check('empty list has no calls or effects',function_tokens(ROOT/'sdk/backend/live/sv_track.c','host_created_models_clear'),re.findall(r'\w+|[^\w\s]',expected))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--run', type=Path, default=BATCH/'sdk-live-v5')
    p.add_argument('--deployment', type=Path, default=BATCH/'deployment-v2/report.json')
    p.add_argument('--content', type=Path)
    p.add_argument('--live', action='store_true')
    p.add_argument('--checkpoint', action='store_true')
    p.add_argument('--historical', action='store_true', help='Reuse unchanged scoped session consumers; no host calls')
    p.add_argument('--artifact',type=Path,help='Retained DLL matching the historical deployment')
    args = p.parse_args(); out = args.out.resolve()
    if args.historical and (args.live or args.checkpoint or not args.artifact):p.error('Historical replay requires --artifact and no live/checkpoint')
    if out.exists() or not out.is_relative_to(ROOT/'captures'):
        raise SystemExit('Use new captures output')
    out.mkdir(parents=True); checks = []
    shutil.copyfile(Path(__file__), out/'tool.py')
    original_hook = sys.excepthook
    def record_failure(kind, error, traceback):
        (out/'report.json').write_text(json.dumps(dict(status='verifier_error',failure=repr(error),checks=checks),ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
        original_hook(kind,error,traceback)
    sys.excepthook = record_failure
    def check(label, actual, expected):
        checks.append(dict(path=label, actual=actual, expected=expected, passed=actual == expected))
    owned, run = load(args.deployment), load(args.run/'report.json')
    fixture = ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
    expected = load(fixture); ends = file_reference_ends(expected)
    check('deployment', owned['status'], 'deployed_and_open_readback_passed')
    check('detached flags', owned['creation_flags'], 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
    check('live result', run['status'], 'session_reconstruction_passed')
    check('run identity', [run['before'], run['after']], [owned['after']]*2)
    check('run owner', run['ownership']['sha256'], sha(args.deployment))
    check('tool snapshot', sha(args.run/'tool.py'), run['tool_sha256'])
    check('instrumentation', run['instrumentation_messages'], [])
    check('file oracle', run['file_reference_ends'], ends)
    check('fixtures', [sha(fixture), sha(Path(owned['fixture']['copy'])), run['source_after_sha256']], [owned['fixture']['sha256']]*3)
    for index, case in enumerate(run['cases']):
        events = case['capture']['events']; prefix = f'reconstruction{index} '
        check(prefix+'sequence', [e['kind'] for e in events], ['finish.enter','finish.leave','release.enter','dtor.enter','release.leave','ctor.enter','baseCtor.leave','ctor.leave','SDK.begin.leave'])
        check(prefix+'GUI', all(e['tid'] in run['identity']['gui'] for e in events), True)
        check(prefix+'ctor observer', [events[6]['observer'], events[7]['state']['observer']], ['0x0']*2)
        check(prefix+'returns self', events[7]['result'], events[5]['env'])
        check(prefix+'actual wire', case['capture']['state']['document'] != '0x0', True)
        check(prefix+'installed observer', events[8]['state']['observer'] != '0x0', True)
    check('two reconstructions', len(run['cases']), 2)
    baseline = load(BATCH/'baseline-v1/report.json')
    check('baseline passed', baseline['status'], 'session_reconstruction_passed')
    check('baseline preserved tool', sha(BATCH/'baseline-v1/tool.py'), baseline['tool_sha256'])
    check('baseline identity', baseline['before'], baseline['after'])
    check('baseline reconstructions', len(baseline['cases']), 2)
    for i, case in enumerate(baseline['cases']):
        events = case['capture']['events']
        check(f'baseline{i} real document NULL', case['capture']['state']['document'], '0x0')
        check(f'baseline{i} observer ctor initialized', [events[6]['observer'],events[7]['state']['observer']], ['0x0']*2)
        check(f'baseline{i} fallback still reads', case['info']['trackCount'], len(expected['tracks']))
    operations = run['operations']; errors = []; evals = []
    expected_operations = [('end',0),('finish',-1),('wire',-1),('eval',0),('end',0),('begin',0),('begin',0),('wire',0),('document',operations[7]['after']['state']['document']),('eval',0),('eval',0),('eval',-99),('eval',0),('eval',-99),('eval',0),('eval',-99),('eval',0),('eval',-99),('eval',0),('eval',0),('finish',-1),('begin',0),('end',0),('eval_invalid_utf8',-3),('eval',-3),('eval_null',-3)]
    check('complete C sequence', [(row['operation'],row['result']) for row in operations], expected_operations)
    check('cold eval starts empty', operations[3]['before']['state'], None)
    check('nested begin reuses env', operations[6]['after']['state']['env'],operations[5]['after']['state']['env'])
    for i, row in enumerate(operations):
        prefix = f'C{i+1} '; events = row['events']; op = row['operation']
        check(prefix+'worker', row['tid'] not in run['identity']['gui'], True)
        check(prefix+'no drops', row['dropped'], 0)
        check(prefix+'GUI', all(e['tid'] in run['identity']['gui'] for e in events if e['kind'] != 'SDK.begin.leave'), True)
        if op == 'eval' and row['source']:
            evals.append(row); start = [e for e in events if e['kind']=='source.enter']; end = [e for e in events if e['kind']=='source.leave']; helper = [e for e in events if e['kind']=='sourceHelper.leave']
            check(prefix+'source count', [len(start),len(end),len(helper)], [1]*3)
            check(prefix+'source bytes', start[0]['source'], row['source'])
            callbacks = [e for e in events if e['kind'].startswith('observer.')]
            if row['result'] == -99:
                errors.append(row)
                check(prefix+'one error callback', len(callbacks), 1)
                check(prefix+'callback identity', [callbacks[0]['env'],callbacks[0]['observer']], [start[0]['env'],row['before']['state']['observer']] if row['before']['state'] else [start[0]['env'],callbacks[0]['observer']])
                check(prefix+'callback slot', callbacks[0]['slot'], {'observer.compile':3,'observer.runtime':2,'observer.invocation':4}[callbacks[0]['kind']])
                check(prefix+'failed helper', helper[0]['success'], False)
                check(prefix+'inactive/null', [row['after']['active'],row['after']['state']], [False,None])
                check(prefix+'no fake finish', row['after']['commits'], row['before']['commits'])
                cleanup = [e for e in events if e['kind'] in ('source.leave','release.enter','dtor.enter','release.leave','finish.enter')]
                check(prefix+'cleanup sequence', [e['kind'] for e in cleanup], ['source.leave','release.enter','dtor.enter','release.leave'])
                check(prefix+'cleanup receiver', [e['env'] for e in cleanup], [start[0]['env']]*4)
                if callbacks[0]['kind'] != 'observer.compile':
                    check(prefix+'native retained frame', [end[0]['stack']['status'],end[0]['stack']['baseFrame']], [2,False])
                else:
                    check(prefix+'compile stack balanced', end[0]['stack'], start[0]['stack'])
                following = operations[i+1]
                if following['operation'] == 'eval' and following['source']:
                    check(prefix+'recovery result', following['result'], 0)
                    check(prefix+'recovery ctor', len([e for e in following['events'] if e['kind']=='ctor.enter']), 1)
            else:
                check(prefix+'successful eval', row['result'], 0)
                check(prefix+'successful helper', helper[0]['success'], True)
                check(prefix+'no errors', callbacks, [])
                check(prefix+'stack height', end[0]['stack']['height'], start[0]['stack']['height'])
                check(prefix+'frame', end[0]['stack']['ci'], start[0]['stack']['ci'])
                if row['source'] == 'SV:finish()':
                    check(prefix+'finish counter', row['after']['commits'],row['before']['commits']+1)
                    check(prefix+'finish inactive', row['after']['active'],False)
        elif op.startswith('eval'):
            check(prefix+'invalid code',row['result'],-3); check(prefix+'no native entry', events, [])
    check('error classes', [[e['kind'] for e in row['events'] if e['kind'].startswith('observer.')][0] for row in errors], ['observer.compile','observer.runtime','observer.invocation','observer.runtime'])
    check('long tail failure', len(errors[-1]['source'])>17000 and errors[-1]['source'].endswith('error("long-source-tail-marker")'), True)
    check('file-backed Lua read', any(f'getNumTracks() == {len(expected["tracks"])}' in r['source'] and str(max(e['end'] for e in ends)) in r['source'] for r in evals), True)
    check('source finish exercised', any(r['source']=='SV:finish()' for r in evals), True)
    check('invalid paths', {r['operation'] for r in operations if r['result']==-3}, {'eval','eval_null','eval_invalid_utf8'})
    check('restored path', Path(run['restored_info']['fileName']).resolve(), Path(owned['fixture']['copy']).resolve())
    # Replay raw transport fields independently of saved check booleans.
    frames = [json.loads(line) for line in (args.run/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
    check('raw RPC count', len(frames), run['calls'])
    for i, frame in enumerate(frames):
        response = json.loads(frame['response'])
        check(f'RPC{i} transport', [frame['http_status'],response.get('id'),response.get('error'),frame.get('failure')], [200,frame['request']['id'],None,None])
        check(f'RPC{i} serialized request', json.loads(frame['request_json']), frame['request'])
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    for directory in ('static-v1','dependencies-static-v1','completion-static-v1','lua-stack-static-v1','lua-stack-static-v3'):
        for path in (BATCH/directory).glob('*.json'):
            data = load(path)
            if isinstance(data,dict) and 'bytes_hex' in data:
                check('native bytes '+str(path.relative_to(BATCH)),data['bytes_hex'],image[int(data['va'],16)-0x140000000:int(data['end_va'],16)-0x140000000].hex())
    def macros(path):
        return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',path.read_text(encoding='utf-8'),re.M)}
    normalize=lambda path:re.sub(r'\s+','',without_comments(path.read_text(encoding='utf-8')))
    if args.historical:
        compare_session_consumers(check)
        artifact=args.artifact.resolve()
        check('captured DLL under captures',artifact.is_relative_to(ROOT/'captures'),True)
        check('captured historical DLL',sha(artifact),owned['installed_after_sha256'])
        check('session exports present',all(name in exports(artifact) and name in exports(ROOT/'adapter/dwmapi.dll') for name in
              ('sv_session_begin','sv_session_finish','sv_session_end','sv_session_wire','sv_session_eval','sv_session_env','sv_session_document','sv_session_is_active','sv_session_commit_count')),True)
        # No C factory owners are created in these retained read/error scripts.
        check('fixed non-mutating eval sources',[r['source'] for r in evals],['return 7','session_marker = 123; return 1, 2','assert(session_marker == 123)','local =',
              'assert(1 + 1 == 2); assert(session_marker == nil)','error("session-runtime-marker")','assert(SV:getProject():getNumTracks() == 11)',
              'SV:getProject():getTrack(2147483647)','assert(SV:getProject():getNumTracks() == 11)',
              '-- '+'x'*17000+'\nerror("long-source-tail-marker")',
              'assert(SV:getProject():getNumTracks() == 11); assert(math.abs(SV:getProject():getDuration() - 249182796799) <= 1)','SV:finish()'])
    else:
        old=macros(BATCH/'before-v1/sdk/backend/live/sv_layout.h'); new=macros(ROOT/'sdk/backend/live/sv_layout.h')
        old['SV_OBSERVER_VTABLE_SLOTS']='5'; check('macros only observer2->5', new,old)
        check('public code stable',normalize(ROOT/'sdk/include/sv_sdk.h'),normalize(BATCH/'before-v1/sdk/include/sv_sdk.h'))
        check('exports stable',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
    for row in load(BATCH/'built-sources-v2.json'):
        path=BATCH/'built-sources-v2'/row['path']; check('build snapshot '+row['path'],sha(path),row['sha256'])
        if not args.historical:check('compiled code '+row['path'],normalize(ROOT/row['path']),normalize(path))
    for name, marker in (('sdk-build-v3.log','SDK Build SUCCESS:'),('adapter-build-v2.log','Build SUCCESS:')):
        check('build '+name,marker in (BATCH/name).read_text(encoding='utf-8',errors='replace'),True)
    check('isolated regression','Session lifecycle boundaries: 0 failures; 7/7 environments released; 11 source calls' in (BATCH/'sdk-build-v3.log').read_text(encoding='utf-8',errors='replace'),True)
    for name in ('sdk-live-v1','sdk-live-v2','sdk-live-v3','sdk-live-v4'):
        failure=load(BATCH/name/'report.json');check('failure preserved '+name,failure['status'],'failed');check('failure source snapshot '+name,sha(BATCH/name/'tool.py'),failure['tool_sha256'])
    if args.content:
        content=load(args.content/'report.json'); frames=[json.loads(line) for line in (args.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('content result',content['status'],'passed');check('content identity',[content['before'],content['after']],[owned['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                frame=frames[self.index];self.index+=1;response=json.loads(frame['response']);q=frame['request']
                check(f'contentRPC{self.index} request',[q['method'],q['params']],[method,params or {}]);check(f'contentRPC{self.index} transport',[frame['http_status'],response.get('id'),response.get('error'),frame.get('failure')],[200,q['id'],None,None]);return response['result']
        original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before']; replay=Replay();replay.run(True); checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('content raw coverage',replay.index,len(frames))
        finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
    if args.live:
        check('live identity',snapshot(),owned['after']);check('live DLL',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(owned['after']['path']).with_name('dwmapi.dll'))],[owned['installed_after_sha256']]*2)
    if args.checkpoint:
        checkpoint=load(BATCH/'ida-checkpoint-v1.json');check('IDA saved',checkpoint['status'],'saved_and_readback_passed');check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256']);check('IDA readback count',checkpoint['readback_count'],15);check('IDA notes',sha(Path(checkpoint['notes_path'])),checkpoint['notes_sha256'])
    sources=[]
    for name in ('sdk/backend/live/sv_cores.c','sdk/backend/live/sv_access.c','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_rpc_legacy.c','sdk/include/sv_sdk.h','sdk/tests/test_session_lifecycle.c','sdk/tests/run_native_regressions.py','tools/probe_session_lifecycle.py','tools/verify_session_abi_evidence.py','tools/annotate_session_abi_ida.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md'):
        path=ROOT/name if args.historical else out/'sources'/name
        if not args.historical:path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,path)
        sources.append(dict(path=name,sha256=sha(path)))
    # Convert Path values before persisting the check ledger.
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,sources=sources,tool_sha256=sha(Path(__file__)),
                limits=['Historical read-only lifecycle/error/finish with empty retained C-factory owner list; no new host calls, async/yield or repaint/model-undo proof.'] if args.historical else [])
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],checks=len(checks),failures=[c['path'] for c in checks if not c['passed']])))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
