"""Independently replay public C Track observations and raw restored content.

No host calls except read-only current process identity. Expected saved content
comes from SVP; expected C mutations come from requests and the public contract,
not the probe's pass booleans or its expected_state annotations.
"""
import argparse
import copy
import json
from pathlib import Path
import re

import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from audit_c_abi_ida import without_comments

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'


def verify_consumer_static(path, load, check):
    """Reuse current static wiring and an immutable independent C oracle."""
    from annotate_track_creation_c_ida import CONSUMER_FUNCTIONS
    from revalidate_binding_string_current import tokens
    from verify_track_removal_native import function_tokens
    static = load(path)
    image = Path(static['image'])
    check('current library/parent static capture', static['status'] == 'passed_library_parent_static')
    check('original image identity', reads.sha(image) == static['image_sha256'])
    check('authoritative static database', Path(static['idb']) == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
    raw = image.read_bytes()
    check('complete selected function set', {row['label'] for row in static['functions']} == set(CONSUMER_FUNCTIONS))
    for row in static['functions']:
        body = load(row['path']);a,b = int(body['va'],16),int(body['end_va'],16)
        check('retained complete function '+row['label'], reads.sha(Path(row['path'])) == row['sha256'] and
              a == CONSUMER_FUNCTIONS[row['label']] and body['bytes_hex'] == raw[a-0x140000000:b-0x140000000].hex())
    for row in static['tables']:
        a = int(row['va'],16)-0x140000000
        check('current native table prefix '+row['label'], row['bytes_hex'] == raw[a:a+len(row['bytes_hex'])//2].hex())
    # This frozen checker independently reconstructed actual C Note edits,
    # history and restoration. Reuse it and all of its immutable inputs;
    # do not re-run its obsolete whole-source identity assertions today.
    prior = ROOT/'captures/revalidation-20261019/thunk-errors/replay-v2'
    oracle = load(prior/'report.json')
    check('independent C Note oracle', oracle['status'] == 'passed_shared_thunk_replacement_and_raw_terminals')
    check('same independent oracle verifier', reads.sha(prior/'tool.py') == reads.sha(ROOT/'tools/verify_thunk_error_boundary.py'))
    for source,digest in oracle['inputs'].items():
        check('immutable C oracle input '+source, reads.sha(Path(source)) == digest)
    built = ROOT/'captures/revalidation-20261019/thunk-errors/build-v1'
    manifest = load(built/'report.json')
    for relative in ('sdk/backend/live/sv_scalar_setters.cpp', 'sdk/backend/live/sv_thunk.c'):
        frozen = built/'sources'/relative
        check('compiled parent/boundary owner '+relative, reads.sha(frozen) == next(row['sha256'] for row in manifest['sources'] if row['path'] == relative))
        if relative.endswith('.cpp'):
            check('entire parent/transaction consumer preserved', tokens(frozen.read_text(encoding='utf8')) == tokens((ROOT/relative).read_text(encoding='utf8')))
        else:
            for name in ('sv_thunk_invoke','sv_thunk_native_operation','sv_thunk_native_release','sv_thunk_wrap_object','sv_thunk_probe_wrapper'):
                check('shared boundary preserved '+name, function_tokens(frozen,name) == function_tokens(ROOT/relative,name))
            before = function_tokens(frozen,'sv_thunk_result_kind')
            after = ' '.join(function_tokens(ROOT/relative,'sv_thunk_result_kind'))
            addition = ' '.join(tokens('if (r->tag == SV_THUNK_TAG_NULL) return SV_THUNK_NULL;'))
            check('only added independent NULL classification', after.count(addition) == 1 and after.replace(addition,'').split() == before)
    header = (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf8')
    declaration = re.search(r'typedef\s+void\s*\*\s*\(\*SvHostParentQueryFn\)\([^;]+;', without_comments(header))
    check('effective borrowed parent signature', declaration is not None and tokens(declaration[0]) == tokens('typedef void* (*SvHostParentQueryFn)(void* nested_object);'))
    macros = dict(re.findall(r'^#define\s+(SV_\w+)\s+([^\r\n]+)', without_comments(header), re.M))
    for name,value in {'SV_NESTED_SLOT_GET_PARENT':'3', 'SV_NESTED_FIELD_INDEX_PROVIDER':'0x28',
                       'SV_REF_FIELD_TARGET_UUID':'0x48', 'SV_GROUP_FIELD_UUID':'0x40'}.items():
        check('selected native field/slot '+name, macros.get(name,'').strip() == value)


def verify_product(directory, report, load, check):
    """Production RPC calls C factories; native snapshots supply C readback."""
    run=load(directory/'report.json');owner=load(run['inputs'][0]['path'])
    fixture=load(owner['fixture']['source']);count=len(fixture['tracks'])
    check('closed current Track product run',run['status']=='passed_production_C_track_creation_and_history' and run['restored'] and not run['pending_remote_completion'])
    check('exact captured owner',run['identity']==owner['after'] and run['pid']==owner['new_pid'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
    for row in run['inputs']:check('retained product input '+row['path'],reads.sha(Path(row['path']))==row['sha256'])
    for path,digest in run['sources'].items():
        retained=directory/'tool.py' if path=='tools/probe_sdk_product.py' else ROOT/path
        check('product source/controller provenance '+path,reads.sha(retained)==digest)
    for path in (ROOT/'adapter/dwmapi.dll',Path(run['identity']['path']).with_name('dwmapi.dll')):
        check('current product DLL '+str(path),reads.sha(path)==owner['installed_after_sha256'])
    for path in (Path(owner['fixture']['source']),Path(owner['fixture']['copy'])):
        check('current byte-exact fixture',reads.sha(path)==owner['fixture']['sha256'])
    # Bind the wire operation to the actual public C calls. The old compiled
    # RPC owner was already observed calling those exports; it remains equal.
    from verify_track_removal_native import function_tokens
    built=BATCH/'c-built-sources-v2';manifest=load(built/'manifest.json')
    relative='sdk/backend/live/sv_rpc_legacy.c'
    check('compiled RPC owner retained',reads.sha(built/relative)==next(row['sha256'] for row in manifest if row['path']==relative))
    for name in ('add_track_rpc','add_track_rpc_main'):
        check('production C wire owner '+name,function_tokens(ROOT/relative,name)==function_tokens(built/relative,name))
    calls=[];opens=[];counts=[];names=[];active={}
    for row in run['calls']:
        q=row['request'];v=json.loads(row['response']);method=q['method'];params=q['params']
        check('raw Track RPC envelope',row['http_status']==200 and v.get('id')==q['id'])
        if method=='sv_add_track':calls.append((params,v))
        else:check('nonmutation RPC success','error' not in v)
        if method=='ui.open_project':opens.append(params)
        if method=='bridge.call':
            result=v['result'];op=params['method']
            if isinstance(result,dict) and '__handle__' in result:
                check('distinct owned observation token',result['__handle__'] not in active);active[result['__handle__']]=op
            elif op=='getNumTracks':counts.append(result)
            elif op=='getName':names.append(result)
            elif op=='getNumGroups':check('official default main Ref',result==1)
            elif op=='getNumNotes':check('official empty default main',result==0)
        elif method=='bridge.free':check('observation owner freed',active.pop(params['handle'],None) is not None)
    check('one pre-C refusal and one C creation',len(calls)==2 and calls[0][0]=={'name':12} and calls[0][1]['error']['code']==-32602 and 'error' not in calls[1][1])
    name=calls[1][0]['name']
    check('actual C creation response',calls[1][1]['result']=={'status':'ok','trackIndex':count,'trackName':name})
    check('official independent count sequence',counts==[count+1,count,count+1,count])
    check('official Unicode names',names==[name,name])
    check('no retained observation tokens',not active)
    check('one exact owned reopen',opens==[{'path':owner['fixture']['copy']}])
    check('final inactive',run['calls'][-1]['request']['method']=='session.status' and json.loads(run['calls'][-1]['response'])['result']['active'] is False)
    labels=['track-baseline','track-rejected','track-added','track-history-0-undo','track-history-1-redo','track-history-2-undo','track-final']
    check('representative native sequence',[row['label'] for row in run['steps']]==labels)
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();baseline=None
    before_presence=[False,False,True,True,False,True,False];after_presence=[False,False,True,False,True,False,False]
    for index,step in enumerate(run['steps']):
        query,value=load(step['request']),load(step['output'])
        check('retained native request/output',reads.sha(Path(step['request']))==step['request_sha256'] and reads.sha(Path(step['output']))==step['output_sha256'])
        check('native terminal and GUI',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n') and
              value['pid']==run['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and all(value[k]==0 for k in ('setupStatus','status','cleanupStatus')))
        check('native fixture identity',Path(query['expectedPath']).resolve()==Path(owner['fixture']['copy']).resolve())
        check('native operation sequence',query['action']==(['read']*3+['undo','redo','undo','read'])[index])
        check('native complete ABI range count',len(query['ranges'])==len(value['loadedByteChecks'])==9)
        for wanted,actual in zip(query['ranges'],value['loadedByteChecks']):
            address=wanted['address']-0x140000000
            check('native original full range '+wanted['label'],actual['match'] and actual['actualHex']==wanted['hex']==image[address:address+len(wanted['hex'])//2].hex())
        if baseline is None:
            baseline=value['before'];from probe_factory_arities import file_projection
            file_projection(baseline,fixture,check)
        for phase,present in (('before',before_presence[index]),('after',after_presence[index])):
            state=value[phase];prefix=step['label']+'/'+phase
            check(prefix+' count and existing whole model',len(state['tracks'])==count+int(present) and state['tracks'][:count]==baseline['tracks'])
            check(prefix+' history/dirty',state['history']['cursor']==int(present) and state['history']['stampMismatch']==present)
            if present:
                track=state['tracks'][-1];ref=track['refs'][0]
                check(prefix+' C Track defaults/name',[track['name'],track['index'],len(track['refs']),ref['offset'],ref['pitchOffset'],ref['notes']]==[name,count,1,0,0,[]])
        if index in (0,1):check('initial/refused history preserved',value['before']['history']==value['after']['history']==baseline['history'])
        if index==len(labels)-1:check('final clean full history',[value['after']['history'][k] for k in ('count','cursor','stampMismatch')]==[0,0,False])
    report['counts']={'creations':1,'history':3,'refusals':1,'native_snapshots':len(run['steps'])}
    report['limits']=['Production RPC -> public C create/add; C readback/official/history/cleanup. No direct worker factory or atomic lifetime trace.',
                      'This current product run does not newly cover main-ref attachment or all Track inputs/topologies.']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--content', type=Path)
    parser.add_argument('--sources', type=Path)
    parser.add_argument('--built-sources', type=Path)
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--product',action='store_true',help='Replay current production C Track path and native readback/history')
    parser.add_argument('--historical',action='store_true',help='Replay old C cases and sign unchanged library/main-ref attachment consumers, without current process/global-build identity')
    parser.add_argument('--consumer-static', type=Path, help='With historical, verify current library/parent static capture and reused C parent oracle')
    args = parser.parse_args()
    if args.product and any((args.historical,args.built_sources,args.sources,args.checkpoint,args.content)):parser.error('Product replay is separate from historical/source/checkpoint replay')
    if args.historical and (args.product or not args.built_sources or args.sources or args.checkpoint):parser.error('Historical reuse requires --built-sources and excludes product/current-source/IDB checks')
    if args.consumer_static and not args.historical:parser.error('--consumer-static requires --historical')
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):
        raise SystemExit('Use NEW output below object-creation-v1')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'artifacts': [], 'counts': {'steps': 0, 'C_calls': 0, 'events': 0, 'track_snapshots': 0, 'ref_snapshots': 0}}

    def check(label, condition):
        report['checks'].append({'path': label, 'passed': bool(condition)})

    def load(path):
        path = Path(path).resolve()
        report['artifacts'].append({'path': str(path), 'sha256': reads.sha(path)})
        return json.loads(path.read_bytes().rstrip(b'\0'))

    try:
        if args.product:
            verify_product(args.live,report,load,check)
            report['status']='passed_current_production_C_track_creation' if all(c['passed'] for c in report['checks']) else 'failed'
            print(json.dumps({'status':report['status'],'counts':report['counts']}))
            return report['status']!='passed_current_production_C_track_creation'
        live = load(args.live / 'report.json')
        owned = load(live['ownership'])
        source = load(reads.FIXTURE)
        check('probe terminal', live['status'] == 'passed' and live['c_sdk'] and not live['messages'] and all(c['passed'] for c in live['checks']))
        check('exact captured owner', owned['after'] == live['before'] == live['after'] and (args.historical or live['after'] == snapshot()) and owned['new_pid'] == live['before']['pid'] and owned['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('owner report retained', reads.sha(Path(live['ownership'])) == live['ownership_sha256'])
        check('source/copy exact', reads.sha(reads.FIXTURE) == owned['fixture']['sha256'] == reads.sha(Path(owned['fixture']['copy'])))
        if not args.historical:check('adapter exact', reads.sha(ROOT / 'adapter/dwmapi.dll') == reads.sha(Path(owned['after']['path']).with_name('dwmapi.dll')) == owned['installed_after_sha256'])
        check('actual C helper source', reads.sha(args.live / 'c_cases.py') == live['c_cases_sha256'])
        check('actual executed probe source', reads.sha(args.live / 'tool.py') == reads.sha(ROOT / 'tools/probe_object_factory.py'))
        check('actual executed cases current', reads.sha(args.live / 'c_cases.py') == reads.sha(ROOT / 'tools/probe_track_creation_cases.py'))
        event_stream = [json.loads(line) for line in (args.live / 'native-events.jsonl').read_text(encoding='utf-8').splitlines()]
        expected_stream = [{'native_event': event, 'phase': row['request']['label'], 'sequence': j}
                           for row in live['steps'] for j, event in enumerate(row['events'])]
        check('persisted raw native stream equals reported events', event_stream == expected_stream)
        for retained in ('rpc.jsonl', 'native-events.jsonl', 'probe.js', 'tool.py', 'c_cases.py'):
            path = args.live / retained
            report['artifacts'].append({'path': str(path.resolve()), 'sha256': reads.sha(path)})
        raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('fixed input', reads.sha(ROOT / 'captures/synthv-unpacked-fixed.exe') == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for key, item in live['static_evidence'].items():
            e = load(item['path'])
            check('static hash ' + key, reads.sha(Path(item['path'])) == item['sha256'])
            check('complete native input bytes ' + key, e['bytes_hex'] == raw[int(e['va'], 16)-0x140000000:int(e['end_va'], 16)-0x140000000].hex())

        held, added, present = None, None, False
        track_lifetimes, tracked_lifetimes, destroyed_lifetimes = {}, {}, set()
        def state(label, value, extra, expected_held):
            check(label + ' GUI read', value['tid'] in live['gui'])
            check(label + ' track count', len(value['tracks']) == len(source['tracks']) + int(extra))
            for i, (actual, wanted) in enumerate(zip(value['tracks'], source['tracks'])):
                report['counts']['track_snapshots'] += 1
                prefix = label + f'/track{i}'
                check(prefix + ' name/index/parent', [actual['name'], actual['index'], actual['parent']] == [wanted.get('name', ''), i, value['project']])
                check(prefix + ' main', actual['mainUUID'] == wanted['mainGroup']['uuid'] and actual['mainNotes'] == len(wanted['mainGroup']['notes']) and actual['mainParent'] == actual['raw'])
                expected = [{'uuid': wanted['mainGroup']['uuid'], 'time': str(wanted['mainRef'].get('blickOffset', 0)), 'pitch': wanted['mainRef'].get('pitchOffset', 0)}]
                expected += [{'uuid': r['groupID'], 'time': str(r.get('blickOffset', 0)), 'pitch': r.get('pitchOffset', 0)} for r in wanted['groups']]
                check(prefix + ' ref count', actual['groups'] == len(actual['refs']) == len(expected))
                for j, (ref, wanted_ref) in enumerate(zip(actual['refs'], expected)):
                    report['counts']['ref_snapshots'] += 1
                    check(prefix + f'/ref{j}', {k: ref[k] for k in ('uuid', 'time', 'pitch')} == wanted_ref)
            def new_track(prefix, actual, expected, attached):
                check(prefix + ' name/index/count/parents', [actual['name'], actual['index'], actual['groups'], actual['parent'], actual['mainParent'], actual['mainNotes']] == [expected['name'], len(source['tracks']) if attached else -1, expected['groups'], value['project'] if attached else '0x0', actual['raw'], 0])
                check(prefix + ' stable generated UUID', actual['mainUUID'] == expected['uuid'] and bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', actual['mainUUID'])) and actual['mainUUID'] not in {t['mainGroup']['uuid'] for t in source['tracks']})
                check(prefix + ' main target ownership', actual['refs'][0]['target'] == actual['mainGroup'] and actual['refs'][0]['uuid'] == expected['uuid'])
                if expected['groups'] == 2:
                    uuid = source['library'][0]['uuid'] if expected.get('library') else expected['uuid']
                    check(prefix + ' extra target', {k: actual['refs'][1][k] for k in ('uuid', 'time', 'pitch')} == {'uuid': uuid, 'time': '0', 'pitch': 0})
            if extra and len(value['tracks']) > len(source['tracks']):
                new_track(label + ' added', value['tracks'][-1], added, True)
            check(label + ' held presence', (value.get('held') is not None) == (expected_held is not None))
            if expected_held and value.get('held'):
                check(label + ' held raw pointer', value['held']['raw'] == expected_held['raw'])
                new_track(label + ' held', value['held'], expected_held, expected_held.get('attached', False))

        for i, row in enumerate(live['steps']):
            q, events = row['request'], row['events']
            action, label = q['action'], f'step{i}:{q["label"]}'
            report['counts']['steps'] += 1
            report['counts']['events'] += len(events)
            for j, event in enumerate(events):
                raw_pointer = event.get('raw')
                if event['kind'] == 'track.lifecycle.constructed':
                    generation = event['generation']
                    check(label + f' event{j} constructor identity', event['returned'] == raw_pointer and
                          generation == track_lifetimes.get(raw_pointer, 0) + 1)
                    track_lifetimes[raw_pointer] = generation
                    if event['factory']:
                        tracked_lifetimes[raw_pointer] = generation
                elif event['kind'] == 'model.delete.enter' and event['type'] == 'Track':
                    generation = event.get('generation')
                    check(label + f' event{j} exact destructor lifetime', generation == track_lifetimes.get(raw_pointer)
                          and event.get('trackedGeneration') == tracked_lifetimes.get(raw_pointer))
                    identity = (raw_pointer, generation)
                    check(label + f' event{j} no repeated lifetime destruction', identity not in destroyed_lifetimes)
                    destroyed_lifetimes.add(identity)
            c_events = [e for e in events if e['kind'].startswith('C.')]
            report['counts']['C_calls'] += sum(e['kind'].endswith('.enter') for e in c_events)
            check(label + ' zero loss/GUI native', row['dropped'] == 0 and row['worker'] not in live['gui'] and all(e['tid'] in live['gui'] or (e['kind'].startswith('C.') and e['tid'] == row['worker']) for e in events))
            state(label + ' before', row['before'], present, held)
            def c_call(key, expected):
                entering = [e for e in c_events if e['kind'] == 'C.' + key + '.enter']
                leaving = [e for e in c_events if e['kind'] == 'C.' + key + '.leave']
                check(label + ' actual C ' + key, len(entering) == len(leaving) == 1 and leaving[0]['value'] == expected)
                return entering[0] if entering else {}
            if action in ('create', 'officialCreate'):
                check(label + ' no prior exposed owner', held is None and not present)
                made = [e for e in events if e['kind'] == 'track.constructed']
                check(label + ' actual ctor', len(made) == 1 and made[0]['raw'] == made[0]['returned'])
                got = row['after'].get('held') or {}
                if action == 'create':
                    expected_name = q['name'] or ''
                    check(label + ' public pointer', bool(made) and row['status'] == made[0]['raw'] == got.get('raw') != '0x0')
                    entry = c_call('createTrack', row['status'])
                    check(label + ' actual UTF8 input', entry.get('name') == q['name'])
                    check(label + ' implicit/explicit active', row['after']['session']['active'] == row['before']['session']['active'])
                else:
                    expected_name = json.loads(re.search(r'setName\(("(?:\\.|[^"\\])*")\)', q['source'])[1])
                    check(label + ' official success', row['status'] == 0 and not c_events and 'getNoteGroup(1)' in q['source'])
                held = {'raw': got.get('raw'), 'uuid': got.get('mainUUID'), 'name': expected_name, 'groups': 2 if action == 'officialCreate' else 1, 'library': action == 'officialCreate', 'C_created': action == 'create', 'generation': made[0].get('generation') if made else None}
                check(label + ' factory lifetime identified', held['generation'] == tracked_lifetimes.get(held['raw']) and held['generation'] is not None)
                check(label + ' owner alive on return', not any(e['kind'] == 'model.delete.enter' and e['raw'] == held['raw'] for e in events))
            elif action in ('add', 'main'):
                which = q.get('argument')
                expected = -2 if which == 'null' or q.get('projectNull') else -3 if which in ('project', 'attached') else -2 if held is None else -4 if action == 'add' and held['groups'] == 2 and not held.get('library') else 0 if action == 'add' else 1
                check(label + ' typed C result', row['status'] == expected)
                entry = c_call('addTrack' if action == 'add' else 'addMain', expected)
                if expected < 0:
                    check(label + ' no mutation BODY/core/factory', not any(e['kind'] in ('addTrackBody.enter', 'addTrackCore.enter', 'addRefBody.enter', 'addRefCore.enter', 'factory.enter') for e in events))
                else:
                    check(label + ' C argument exact', held is not None and entry.get('track') == held['raw'])
                    key = 'addTrackCore' if action == 'add' else 'addRefCore'
                    receiver = row['before']['project'] if action == 'add' else held['raw']
                    enters = [e for e in events if e['kind'] == key + '.enter' and e['receiver'] == receiver]
                    leaves = [e for e in events if e['kind'] == key + '.leave' and e['receiver'] == receiver]
                    index = len(source['tracks']) if action == 'add' else 1
                    check(label + ' holder and C index', len(enters) == len(leaves) == 1 and enters[0]['insertion'] == (-1 if action == 'add' else 0) and enters[0]['undo'] == 1 and leaves[0]['holder'] == '0x0' and leaves[0]['value'] == index)
                    bodies = [e for e in events if e['kind'] == ('addTrackBody.leave' if action == 'add' else 'addRefBody.leave')]
                    check(label + ' BODY Lua index base', len(bodies) == 1 and bodies[0]['tag'] == '0x1415c0f80' and bodies[0]['value'] == index + 1)
                    if action == 'add':
                        check(label + ' model transfers alive', not any(e['kind'] == 'model.delete.enter' and e['raw'] == held['raw'] for e in events))
                        held['attached'] = True
                        added, present = copy.deepcopy(held), True
                        check(label + ' exact appended raw', row['after']['tracks'][-1]['raw'] == held['raw'])
                    else:
                        held['groups'] = 2
            elif action in ('end', 'evalError', 'reload'):
                if action != 'reload':
                    check(label + ' lifecycle result', row['status'] == (-99 if action == 'evalError' else 0))
                    check(label + ' environment discarded', row['after']['session'] == {'env': '0x0', 'active': False})
                else:
                    check(label + ' reload exact copy', row['status'].get('status') == 'ok' and row['status'].get('trackCount') == len(source['tracks']) and Path(row['status']['fileName']).resolve() == Path(owned['fixture']['copy']).resolve())
                    present = False
                if held:
                    deleted = [e for e in events if e['kind'] == 'model.delete.enter' and e['raw'] == held['raw']
                               and e.get('generation') == held['generation']]
                    check(label + ' actual owner disposal', len(deleted) == int(not held.get('attached', False)))
                held = None
            elif action in ('undo', 'redo'):
                check(label + ' C history result', row['status'] == 1)
                check(label + ' valid history transition', bool(added) and present == (action == 'undo'))
                present = action == 'redo'
                if action == 'redo':
                    fresh = row['after']['tracks'][-1]['mainUUID']
                    check(label + ' official reconstruction UUID', fresh != added['uuid'] and bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', fresh)))
                    added['uuid'] = fresh
                    cores = [e for e in events if e['kind'] == 'addTrackCore.enter' and e['receiver'] == row['before']['project']]
                    check(label + ' native redo reinsert', len(cores) == 1 and cores[0]['undo'] == 0)
                held = None
            elif action in ('begin', 'finish', 'read'):
                check(label + ' C lifecycle/read result', row['status'] == 0)
                if action != 'read':
                    check(label + ' session active semantics', row['after']['session']['active'] == (action == 'begin'))
                if held:
                    check(label + ' finish/read retains owner', not any(e['kind'] == 'model.delete.enter' and e['raw'] == held['raw'] for e in events))
            elif action == 'rpc':
                name = q['params']['name']
                check(label + ' actual wire result', row['status'] == {'status': 'ok', 'trackIndex': len(source['tracks']), 'trackName': name})
                made = [e for e in events if e['kind'] == 'track.constructed']
                check(label + ' native factory', len(made) == 1)
                create = c_call('createTrack', made[0]['raw'] if made else None)
                check(label + ' decoded actual C input', create.get('name') == name)
                c_call('addTrack', 0)
                actual = row['after']['tracks'][-1]
                added = {'raw': actual['raw'], 'uuid': actual['mainUUID'], 'name': name, 'groups': 1}
                present = True
                check(label + ' implicit wire finish', not row['before']['session']['active'] and not row['after']['session']['active'])
            else:
                check(label + ' recognized action', False)
            state(label + ' after', row['after'], present, held)

        check('restored baseline transition', not present and held is None)
        check('all intended cases', [c['label'] for c in live['cases']] == ['implicit-create-dispose', 'explicit-create-attach-history', 'detached-main-rejected-project', 'populated-official-C-attach', 'error-discards-C-owner', 'reload-discards-C-owner', 'RPC-actual-C-create-attach'])
        frames = [json.loads(line) for line in (args.live / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('all live raw frames retained', len(frames) == live['calls'])
        for i, item in enumerate(frames):
            frame = json.loads(item['response'])
            check(f'raw RPC{i}', json.loads(item['request_json']) == item['request'] and item['http_status'] == 200 and not item.get('failure') and frame.get('id') == item['request']['id'] and 'error' not in frame)
        wire = [f for f in frames if f['request']['method'] == 'sv_add_track']
        check('one actual decoded wire mutation', len(wire) == 1 and wire[0]['request']['params'] == next(s['request']['params'] for s in live['steps'] if s['request']['action'] == 'rpc'))
        old_header = (BATCH / 'c-before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        current_header = (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        def macros(text):
            return {m[1]: m[2].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(text), re.M)}
        old, new = macros(old_header), macros(current_header)
        if not args.historical:
            check('original macro values retained', all(new.get(k) == v for k, v in old.items()))
            check('one reviewed target UUID macro', {k: v for k, v in new.items() if k not in old} == {'SV_REF_FIELD_TARGET_UUID': '0x48'})
        def tokens(text):
            return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S', without_comments(text))
        if not args.historical:
            check('public noncomment ABI unchanged', tokens((BATCH / 'c-before-v1/sdk/include/sv_sdk.h').read_text(encoding='utf-8')) == tokens((ROOT / 'sdk/include/sv_sdk.h').read_text(encoding='utf-8')))
            check('generated catalogue unchanged', reads.sha(BATCH / 'c-before-v1/sdk/backend/live/sv_thunk_tables.c') == reads.sha(ROOT / 'sdk/backend/live/sv_thunk_tables.c'))
        import pefile
        public = set(re.findall(r'\b(sv_[A-Za-z0-9_]+)\s*\(', without_comments((ROOT / 'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))))
        report['exports'] = {}
        for relative in ('adapter/dwmapi.dll', 'sdk/lib/sv_mock.dll'):
            with pefile.PE(str(ROOT / relative), fast_load=True) as binary:
                binary.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
                exports = {s.name.decode('ascii') for s in binary.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
            report['exports'][relative] = {'sha256': reads.sha(ROOT / relative), 'public_count': len(public),
                                           'missing': sorted(public - exports), 'names': sorted(exports)}
        check('all current public adapter exports present', not report['exports']['adapter/dwmapi.dll']['missing'])
        if args.built_sources:
            manifest = load(args.built_sources / 'manifest.json')
            for item in manifest:
                archived = args.built_sources / item['path']
                check('retained build snapshot ' + item['path'], reads.sha(archived) == item['sha256'])
                relative = Path(item['path'])
                if not args.historical and (relative.parts[0] in ('sdk', 'adapter') and relative.suffix in ('.c', '.cpp', '.h', '.def', '.bat')):
                    check('live-tested product tokens ' + item['path'], tokens(archived.read_text(encoding='utf-8')) ==
                          tokens((ROOT / relative).read_text(encoding='utf-8')))
                elif not args.historical and relative.suffix in ('.dll', '.a'):
                    check('live-tested binary exact ' + item['path'], reads.sha(ROOT / relative) == item['sha256'])
            if args.historical:
                from verify_track_removal_native import function_tokens
                path='sdk/backend/live/sv_track.c';previous=args.built_sources/path;current=ROOT/path
                check('historical compiled adapter',reads.sha(args.built_sources/'adapter/dwmapi.dll')==owned['installed_after_sha256'])
                names=('track_typed','track_invoke','track_release','track_session_begin','track_session_finish',
                       'track_factory','track_main_target','sv_track_add_main_group_ref',
                       'track_validate_library','sv_project_add_track')
                for name in names:check('unchanged attachment consumer '+name,function_tokens(previous,name)==function_tokens(current,name))
                lookup=' '.join(function_tokens(previous,'track_method'))
                old_guard='sv_thunk_tables [ i ] . arity = = count'
                new_guard='sv_thunk_arity_known_accepts ( & sv_thunk_tables [ i ] , count )'
                check('one original exact arity guard',lookup.count(old_guard)==1)
                check('only reviewed arity lookup change',lookup.replace(old_guard,new_guard).split()==function_tokens(current,'track_method'))
                # The attachment body changed only the owner name. In the
                # main_ref branch that cleanup is skipped; the factory owner
                # implementation is also equal under these explicit renames.
                renames={'track_owner_remove':'created_owner_remove','TrackOwner':'CreatedOwner','s_created_tracks':'s_created_models'}
                for before,after in (('track_attach_main','track_attach_main'),('track_owner_remove','created_owner_remove')):
                    expected=[renames.get(t,t) for t in function_tokens(previous,before)]
                    check('renamed owner only '+after,expected==function_tokens(current,after))
                declarations=[]
                for name,file in (('TrackOwner',previous),('CreatedOwner',current)):
                    source=without_comments(file.read_text(encoding='utf-8'))
                    declaration=re.search(r'typedef struct '+name+r'\s*\{[^}]*\}\s*'+name+r';',source)[0]
                    declarations.append(tokens(declaration.replace(name,'ModelOwner')))
                check('owner aggregate preserved',declarations[0]==declarations[1])
                needed=set(t for name in names+('track_attach_main',) for t in function_tokens(previous,name) if t.startswith('SV_'))
                retained_macros=macros((args.built_sources/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
                check('attachment constants preserved',all(new.get(k)==v for k,v in retained_macros.items() if k in needed))
                previous_table=(args.built_sources/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
                current_table=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
                for name,argc in (('SV.create',2),('Track.getGroupReference',1),('NoteGroupReference.getTarget',0),('Track.addGroupReference',1),
                                  ('Project.getNumNoteGroupsInLibrary',0),('Project.getNoteGroup',1),('Project.addTrack',1)):
                    before=re.search(r'\{\s*"'+re.escape(name)+r'",\s*(0x[0-9a-f]+)ULL,\s*(\d+),',previous_table,re.I)
                    after=re.search(r'\{\s*"'+re.escape(name)+r'",\s*(0x[0-9a-f]+)ULL,\s*(\d+),\s*(\d+),',current_table,re.I)
                    check('same attachment table/admission '+name,before and after and int(before[1],16)==int(after[1],16) and int(before[2])==argc and int(after[2])<=argc<=int(after[3]))
                check('known inclusive C admission','sv_thunk_arity_known_accepts' in function_tokens(current,'track_method'))
                report['limits']=['Retained C matrix is historical evidence. Current applicability signed for library-aware Project attachment and main-ref attachment consumers with compatible fixed arguments only.',
                                  'Current Track factory/RPC and owner transfer are accepted by the separate current-product report; no new atomic lifetime or all-topology proof.']
                if args.consumer_static:
                    verify_consumer_static(args.consumer_static, load, check)
                    report['limits'].append('Parent slot/three primary-vtable prefixes and constructors are static proof; unchanged full scalar owner reuses actual C Note/history evidence, not new Automation/Ref/pending live coverage.')
        if args.content:
            content = load(args.content / 'report.json')
            check('restored content terminal', content['status'] == 'passed' and all(c['passed'] for c in content['checks']) and content['before'] == content['after'] == live['after'])
            frames = [json.loads(line) for line in (args.content / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            class Replay(reads.Audit):
                def __init__(self):
                    self.report, self.index, self.require_adapter_match = {'checks': []}, 0, True
                def save(self):
                    pass
                def request(self, method, params=None):
                    item = frames[self.index]
                    self.index += 1
                    q, frame = item['request'], json.loads(item['response'])
                    check(f'contentRPC{self.index} request', (q['method'], q['params']) == (method, params or {}) and json.loads(item['request_json']) == q)
                    check(f'contentRPC{self.index} response', item['http_status'] == 200 and frame.get('id') == q['id'] and 'error' not in frame and not item.get('failure'))
                    return frame['result']
            original_fixture, original_snapshot = reads.FIXTURE, reads.snapshot
            try:
                reads.FIXTURE, reads.snapshot = Path(content['fixture']['path']), lambda: content['before']
                replay = Replay()
                replay.run(True)
                report['checks'].extend({**c, 'path': 'content.' + c['path']} for c in replay.report['checks'])
                check('all raw content replayed', replay.index == len(frames) == content['calls'])
            finally:
                reads.FIXTURE, reads.snapshot = original_fixture, original_snapshot
        if args.sources:
            manifest = load(args.sources / 'manifest.json')
            for item in manifest:
                check('archived source ' + item['path'], reads.sha(args.sources / item['path']) == item['sha256'])
                check('current source ' + item['path'], reads.sha(ROOT / item['path']) == item['sha256'])
        if args.checkpoint:
            cp = load(args.checkpoint)
            check('IDA saved/readback', cp['status'] == 'saved_and_readback_passed' and reads.sha(Path(cp['idb_path'])) == cp['idb_sha256'] and reads.sha(Path(cp['notes_path'])) == cp['notes_sha256'])
        report['status'] = 'passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
