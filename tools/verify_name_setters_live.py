"""Independent replay of retained C names/history and official read responses.

Rebuilds expected transitions from raw requests and the independent fixture;
does not use the controller's passed flags. Never contacts the host.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

from probe_track_retention import equal, fx_values, resolved_database
from probe_track_removal_native import projection
from verify_model_scalars import compare_scalar_consumers,compare_model_setter_owner
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/name-setters-v1'
FIELDS = ('gainDecibel', 'pan', 'mute', 'solo', 'bounced')
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
p = argparse.ArgumentParser()
for name in ('live', 'sources', 'out'): p.add_argument('--'+name, type=Path, required=True)
p.add_argument('--prefix', action='store_true', help='Replay only captured terminal steps of a still-running controller')
p.add_argument('--reuse-current',action='store_true',help='Require unchanged name consumers and equivalent reachable shared owner')
a = p.parse_args(); out = a.out.resolve()
assert all(path.resolve().is_relative_to(BATCH) for path in (a.live, a.sources, out)) and not out.exists()
out.mkdir(parents=True); (out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'counts': {'changes': 0, 'equal': 0, 'history': 0, 'refusals': 0},
          'limits': ['Independent captured-case replay; not unobserved lifetime/pending states, audio or atomic ownership trace.']}
def check(label, actual, wanted=True):
    passed = equal(actual, wanted); report['checks'].append({'label': label, 'passed': passed})
    if not passed: report['difference'] = {'label': label, 'actual': actual, 'expected': wanted}
    assert passed, label
def retained(path, digest=None):
    report['inputs'].append({'path': str(path), 'sha256': sha(path)})
    if digest: check('hash '+str(path), sha(path), digest)
    return load(path)
try:
    live = retained(a.live/'report.json')
    shared_mode = live.get('mode') == 'shared_continuation'
    if not a.prefix:
        check('terminal pass', live['status'], 'passed'); check('no unobserved remote', live['pending_remote_completion'], False)
    manifest = retained(a.sources/'manifest.json'); frozen = {r['path']: r['sha256'] for r in manifest}
    for row in manifest: check('frozen '+row['path'], sha(a.sources/row['path']), row['sha256'])
    if a.reuse_current:
        if a.prefix:raise ValueError('Current acceptance requires terminal complete evidence')
        compare_scalar_consumers(a.sources,{
            'sdk/backend/live/sv_access.c':['sv_track_set_name','sv_note_group_set_name','sv_track_get_name','sv_note_group_get_name','sv_note_group_get_uuid',
                                          'model_text_read_main','model_read_text','copy_host_text_field','nav_typed'],
            'sdk/backend/live/sv_scalar_setters.cpp':['host_set_name','host_set_values','set_values'],
            'sdk/backend/live/sv_cores.c':['session_wire_gui','session_begin_gui','session_finish_gui','session_call_main','session_call','sv_project_new_undo_record'],
        },check)
        for name in ('ModelTextKind','ModelTextRead'):
            def aggregate(path):return re.search(r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;',without_comments(path.read_text())).group().split()
            relative='sdk/backend/live/sv_access.c';check('name callback '+name,aggregate(ROOT/relative),aggregate(a.sources/relative))
        relative='sdk/backend/live/sv_caller_text.h'
        check('caller name lifetime owner',without_comments((ROOT/relative).read_text()),without_comments((a.sources/relative).read_text()))
        compare_model_setter_owner(a.sources,retained(BATCH/'static-v1/methods.json'),check)
        report['applicability_tool']={'path':'tools/verify_model_scalars.py','sha256':sha(ROOT/'tools/verify_model_scalars.py')}
        report['reuse_limits']=['Track/Group-only callers and unchanged HostSetter defaults make added Playback/TimeAxis guards unreachable; fixed1 arity admission remains equivalent.',
            'All remaining common-owner executable tokens match; no extra live matrix, direct core/atomic lifetime, arbitrary pending/stale or audible proof. Shared thunk type consolidation uses the separately revalidated current Note string path.']
        # Current String/self-wrapper machinery was exercised and independently
        # checked in the Note batch. Do not claim its old typedefs are identical.
        note=retained(ROOT/'captures/revalidation-20261018/note-text-setters-v1/current-reuse-final-v2-20261019/report.json')
        check('shared current String owner accepted',note['status']=='passed' and all(row['passed'] for row in note['checks']))
        scalar=retained(note['current_representative']['path'],note['current_representative']['sha256'])
        for relative in ('sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/backend/live/sv_cores.c'):
            check('same accepted shared owner '+relative,sha(ROOT/relative),scalar['product_sources'][relative])
    check('controller frozen identity', sha(a.live/'tool.py'), frozen['tools/probe_name_setters.py'])
    owner = retained(live['ownership']['path'], live['ownership']['sha256'])
    check('owned process identity', [live['pid'], live['identity']], [owner['new_pid'], owner['after']])
    check('deployment terminal', owner['status'], 'deployed_and_open_readback_passed')
    check('detached host', owner['creation_flags'], 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
    check('captured built DLL', frozen['adapter/dwmapi.dll'], owner['installed_after_sha256'])
    for kind in ('source', 'copy'): check('unchanged fixture '+kind, sha(owner['fixture'][kind]), owner['fixture']['sha256'])
    fixture = retained(owner['fixture']['copy']); library = {g['uuid']: g for g in fixture['library']}
    build_path = Path(live['helper_build']['path']); build = retained(build_path, live['helper_build']['sha256'])
    check('native feature/build', [build['status'], build['features']], ['passed', ['names']])
    check('native builder frozen', sha(build_path.parent/'tool.py'), frozen['tools/build_track_removal_probe.py'])
    for row in build['sources']+build['outputs']:
        check('native input/output '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
    check('actual compiled helper', sha(build_path.parent/'src/probe_track_removal_native.c'), frozen['adapter/tests/probe_track_removal_native.c'])
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    check('authoritative image', hashlib.sha256(image).hexdigest(), 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    known_ranges = {}
    for row in live['static_evidence']:
        evidence = retained(row['path'], row['sha256']); start, end = int(evidence['va'],16), int(evidence['end_va'],16)
        check('whole static '+evidence['label'], evidence['bytes_hex'], image[start-0x140000000:end-0x140000000].hex())
        known_ranges[start] = evidence['bytes_hex']
    check('16 whole functions', len(known_ranges), 16)
    base = copy.deepcopy(live['baseline']); ordinary = copy.deepcopy(base)
    for t, track in enumerate(ordinary):
        track['refs'][0]['uuid'] = fixture['tracks'][t]['mainGroup']['uuid']; mix = track.pop('mixer'); saved = fixture['tracks'][t]
        for field in FIELDS[:-1]: check('file mixer '+field, mix[field], saved['mixer'][field])
        check('file all26 FX', mix['fxValues'], fx_values(saved['mixer']['fxParams']))
        for j, ref in enumerate(track['refs']):
            check('file effective descriptor', ref['database'], resolved_database(saved, j))
            check('file all local descriptor fields', ref['localDatabase'], ([saved['mainRef']]+saved['groups'])[j]['database'])
            for key in ('database', 'localDatabase', 'voiceState'): ref.pop(key)
    check('independent file full Note/ref projection', ordinary, projection(fixture))
    expected = copy.deepcopy(base); history = {}; cursor = 0; states = []; writes = []
    def read_name(state, query):
        t, r = query['track'], query['ref']
        return state[t]['name'] if query['kind'] == 'track' else state[t]['refs'][r]['name']
    def assign(state, query, name):
        t, r = query['track'], query['ref']
        if query['kind'] == 'track': state[t]['name'] = name
        else:
            uuid = state[t]['refs'][r]['uuid']
            for track in state:
                for ref in track['refs']:
                    if ref['uuid'] == uuid: ref['name'] = name
    for n, step in enumerate(live['steps']):
        if a.prefix and 'output' not in step: break
        q = retained(step['request'], step['request_sha256']); value = retained(step['output'], step['output_sha256'])
        check(f'{n} terminal driver', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
        check(f'{n} exact path', value['before']['path'], owner['fixture']['copy'])
        check(f'{n} GUI and setup', [value['pid'], value['snapshotValid'], value['guiBefore'] == value['guiAfter'] != value['worker'], value['setupStatus'], value['cleanupStatus']], [live['pid'], True, True, 0, 0])
        check(f'{n} full loaded set', {r['address']: r['hex'] for r in q['ranges']}, known_ranges)
        check(f'{n} full loaded count', len(value['loadedByteChecks']), len(known_ranges))
        for source, actual in zip(q['ranges'], value['loadedByteChecks']):
            check(f'{n} loaded '+source['label'], [actual['match'], actual['actualHex']], [True, known_ranges[source['address']]])
        check(f'{n} before all captured content', value['before']['tracks'], expected)
        check(f'{n} before cursor', value['before']['history']['cursor'], cursor)
        action = q['action']; status = 0
        if action == 'name':
            query = q['nameWrite']; writes.append(q); receiver = query.get('receiver', 'valid')
            status = -2 if receiver == 'null' else -3 if receiver == 'wrong' or query.get('invalidUtf8') else 0
            result = value['nameWrite']; old = read_name(expected, query)
            check(f'{n} session retention', result['activeAfterCall'], q['explicit'])
            check(f'{n} borrowed NULL text', result['nullText'], query['value'] is None)
            if query['value'] is not None:
                raw = bytearray(query['value'].encode('utf-8')+b'\0')
                if query.get('invalidUtf8'): raw[0] = 255
                check(f'{n} actual input bytes', result['callerBeforeHex'], raw.hex())
                check(f'{n} caller poisoned', result['callerAfterHex'], (b'\xdd'*len(raw)).hex())
            check(f'{n} afterCall GUI', result['afterCall']['gui'], value['guiBefore'])
            if status == 0:
                name = query['value'] or ''; history = {i: row for i, row in history.items() if i < cursor}
                history[cursor] = (query, old, name); cursor += 1; assign(expected, query, name)
                report['counts']['equal' if name == old else 'changes'] += 1
                if query.get('cold'):
                    check(f'{n} cold reset', result['coldResetStatus'], 0)
                    check(f'{n} cold NULL', [result['coldBeforeCall'][k] for k in ('env', 'document', 'active')], [0, 0, False])
                    check(f'{n} cold wire/finish', result['afterCall']['env'] != 0 and result['afterCall']['document'] == value['before']['history']['document'] and not result['afterCall']['active'])
            else:
                report['counts']['refusals'] += 1
                check(f'{n} refusal full history', {k:v for k,v in value['after']['history'].items() if k != 'windowTitle'}, {k:v for k,v in value['before']['history'].items() if k != 'windowTitle'})
            check(f'{n} C getter after caller freed', result['afterSdk'], read_name(expected, query))
        elif action in ('undo', 'redo'):
            slot = cursor-1 if action == 'undo' else cursor; check(f'{n} known action', slot in history)
            query, old, name = history[slot]; assign(expected, query, old if action == 'undo' else name)
            cursor += -1 if action == 'undo' else 1; report['counts']['history'] += 1
        else: check(f'{n} only known action', action, 'read')
        check(f'{n} independent C status', value['status'], status)
        check(f'{n} after cursor', value['after']['history']['cursor'], cursor)
        check(f'{n} dirty stamp', value['after']['history']['stampMismatch'], cursor != 0)
        check(f'{n} after all captured content', value['after']['tracks'], expected)
        states.append((step['rpc_cursor'], copy.deepcopy(expected)))
    if not a.prefix:
        check('entire final restored', expected, base); check('saved cursor restored', cursor, 0)
        check('independent matrix counts', report['counts'], {'changes': 4, 'equal': 1, 'history': 15, 'refusals': 3} if shared_mode else {'changes': 12, 'equal': 3, 'history': 45, 'refusals': 9})
        check('full native steps', len(live['steps']), 25 if shared_mode else 71)
    targets = {(q['nameWrite']['kind'], q['nameWrite']['track'], q['nameWrite']['ref']) for q in writes}
    if not a.prefix:
        if shared_mode:
            occurrences = {}
            for t, saved in enumerate(fixture['tracks']):
                for r, ref in enumerate(saved['groups'], 1): occurrences.setdefault(ref['groupID'], []).append((t,r))
            uuid, positions = max(occurrences.items(), key=lambda item: len(item[1]))
            check('shared UUID independent file oracle', len(positions) > 1 and live['shared_group']['uuid'] == uuid)
            check('shared reference positions', live['shared_group']['positions'], [list(at) for at in positions])
            check('shared target exact', targets == {('group', *positions[0])})
        else: check('three exact targets', targets == {('track',6,0), ('group',6,0), ('group',6,1)})
    for kind, t, r in (() if a.prefix else targets):
        accepted = [q for q in writes if (q['nameWrite']['kind'],q['nameWrite']['track'],q['nameWrite']['ref']) == (kind,t,r) and q['nameWrite'].get('receiver') == 'valid' and not q['nameWrite'].get('invalidUtf8')]
        check('five accepted strings per target', len(accepted), 5)
        check('cold UTF8 and explicit empty/equal', sum(q['nameWrite'].get('cold',False) for q in accepted) == 1 and sum(q['explicit'] for q in accepted) == 2)
        texts = [q['nameWrite']['value'] for q in accepted]
        check('Unicode/control/long/empty/NULL exercised', None in texts and '' in texts and any(x is not None and '🎵' in x and '\n' in x and '"' in x and '\\' in x for x in texts) and any(x and len(x.encode('utf-8')) > 255 for x in texts))
    # Resolve official handles from the raw request sequence. Expected names
    # follow the reconstructed C history, never controller labels/check flags.
    handles = {}; state_index = -1; decoded = []; rpc_expected = base
    for i, row in enumerate(live['calls']):
        q = row['request']; response = json.loads(row['response'])
        check(f'RPC{i} envelope', row['http_status'] == 200 and response.get('id') == q['id'] and 'error' not in response)
        while state_index+1 < len(states) and states[state_index+1][0] <= i: state_index += 1
        if state_index >= 0: rpc_expected = states[state_index][1]
        result = response['result']; decoded.append(result)
        if q['method'] == 'bridge.free':
            handle = str(q['params']['handle']); check(f'RPC{i} known free', handle in handles); handles.pop(handle)
        elif q['method'] == 'bridge.call':
            params = q['params']; method = params['method']; args = params.get('args', []); parent = handles.get(str(params.get('handle')))
            description = None; wanted = None; scalar = True
            if method == 'getProject': description = ('project',)
            elif method == 'getTrack': check('Track parent', parent, ('project',)); description = ('track', args[0]-1)
            elif method == 'getMixer': description = ('mixer', parent[1])
            elif method == 'getGroupReference': description = ('ref', parent[1], args[0]-1)
            elif method == 'getTarget':
                _, t, r = parent; description = ('group', t, r, fixture['tracks'][t]['mainGroup'] if r == 0 else library[fixture['tracks'][t]['groups'][r-1]['groupID']])
            elif method == 'getNoteGroup': description = ('library_unknown', args[0]-1)
            elif method == 'getNote': description = ('note', parent[-1]['notes'][args[0]-1])
            elif method == 'getParameter': description = ('curve', args[0], parent[-1]['parameters'][args[0]])
            elif method == 'getNumNoteGroupsInLibrary': wanted = len(library)
            elif method == 'getUUID':
                if parent[0] == 'library_unknown':
                    check('library UUID exists', result in library); handles[str(params['handle'])] = ('library', result, library[result]); scalar = False
                else: wanted = rpc_expected[parent[1]]['refs'][parent[2]]['uuid']
            elif method == 'getName':
                if parent[0] == 'track': wanted = rpc_expected[parent[1]]['name']
                elif parent[0] == 'group': wanted = rpc_expected[parent[1]]['refs'][parent[2]]['name']
                else:
                    matches = [ref['name'] for track in rpc_expected for ref in track['refs'] if ref['uuid'] == parent[1]]
                    wanted = matches[0] if matches else parent[-1].get('name', '')
            elif method == 'getDisplayColor': wanted = fixture['tracks'][parent[1]]['dispColor']
            elif method == 'getNumNotes': wanted = len(parent[-1]['notes'])
            elif method == 'getAttributes':
                wanted = copy.deepcopy(parent[1].get('attributes', {})); wanted.setdefault('phonemes', []); wanted.setdefault('languageOverride', ''); wanted.setdefault('phonesetOverride', '')
                for phoneme in wanted['phonemes']:
                    if 'alt' in phoneme: check('file-only alt', phoneme.pop('alt'), 0)
            elif method == 'getAllPoints': wanted = list(map(list, zip(parent[2]['points'][::2], parent[2]['points'][1::2])))
            elif method == 'getType': wanted = parent[1]
            elif method == 'getInterpolationMethod': wanted = parent[2]['mode']
            elif method == 'getFxParams': wanted = fixture['tracks'][parent[1]]['mixer']['fxParams']
            elif method == 'getVoice': wanted = live['visible_voices'][parent[1]][parent[2]]
            elif method in ('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced'):
                field = dict(zip(('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced'), FIELDS))[method]; wanted = base[parent[1]]['mixer'][field]
            else: raise AssertionError('Unreviewed official method '+method)
            if description is not None:
                handle = str(result['__handle__']); check(f'RPC{i} fresh handle', handle not in handles); handles[handle] = description
            elif scalar: check(f'RPC{i} independent '+method, result, wanted)
    if not a.prefix: check('no leaked handles', handles, {})
    raw_calls = [json.loads(line) for line in (a.live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
    check('append-only raw RPC log', raw_calls[:len(live['calls'])] if a.prefix else raw_calls, live['calls'])
    last_status = next(decoded[i] for i in range(len(decoded)-1,-1,-1) if live['calls'][i]['request']['method'] == 'session.status')
    if not a.prefix:
        check('inactive after last read', last_status['active'], False)
        check('two full official passes', len(live['official_passes']), 2)
    for entry in live['official_passes']:
        subset = live['calls'][entry['rpc_begin']:entry['rpc_end']]
        methods = [row['request']['params']['method'] for row in subset if row['request']['method'] == 'bridge.call']
        for method, count in (('getAttributes',451), ('getAllPoints',351), ('getFxParams',11), ('getVoice',42), ('getDisplayColor',11)):
            check(entry['label']+' full '+method, methods.count(method), count)
    report['status'] = 'passed_retained_prefix_only' if a.prefix else 'passed_independent_name_raw_replay'
finally: (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))
