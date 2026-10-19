"""Replay raw C setter/history outputs independently of controller checks.

No host calls. Reconstructs Mixer history using before/after values and known
undoable action semantics; bounced remains outside those snapshots.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct

from probe_track_retention import equal, fx_values, resolved_database
from probe_track_removal_native import projection
from verify_model_scalars import compare_scalar_consumers,compare_model_setter_owner

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'
FIELDS = ('gainDecibel', 'pan', 'mute', 'solo', 'bounced')
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
p = argparse.ArgumentParser()
p.add_argument('--live', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--prefix', action='store_true', help='Replay only already retained terminal steps of a running matrix')
p.add_argument('--reuse-current',action='store_true',help='Require unchanged scalar consumers and equivalent reachable shared owner')
a = p.parse_args()
out = a.out.resolve()
assert a.live.resolve().is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True)
(out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'counts': {'changes': 0, 'equal': 0, 'history': 0, 'refusals': 0},
          'limits': ['Independent raw replay of captured cases, not unobserved host states, audio, pending or arbitrary lifetime proof.']}
def check(label, actual, wanted=True):
    passed = equal(actual, wanted)
    report['checks'].append({'label': label, 'passed': passed})
    if not passed: report['difference'] = {'label': label, 'actual': actual, 'expected': wanted}
    assert passed, label
def retained(path, digest=None):
    path = Path(path)
    report['inputs'].append({'path': str(path), 'sha256': sha(path)})
    if digest: check('hash '+str(path), sha(path), digest)
    return load(path)
try:
    live = retained(a.live/'report.json')
    boolean_mode = live.get('mode') == 'boolean_continuation'
    # Replay the source/product applicable to this historical capture. A later
    # name-setter build or helper feature must not invalidate old evidence.
    scoped = BATCH/('boolean-final-v1' if boolean_mode else 'final-implementation-v1')
    manifest = {r['path']: r['sha256'] for r in retained(scoped/'manifest.json')}
    if a.reuse_current:
        if a.prefix:raise ValueError('Current acceptance requires terminal complete evidence')
        built=BATCH/('boolean-before-v1' if boolean_mode else 'final-implementation-v1')
        source_manifest={row['path']:row['sha256'] for row in retained(built/'manifest.json')}
        selected={
            'sdk/backend/live/sv_access.c':['sv_track_set_bounced','sv_track_set_muted','sv_track_set_solo','model_scalar_main','model_scalar_read',
                                          'sv_mixer_get_gain_db','sv_mixer_get_pan','sv_track_is_bounced','sv_track_is_muted','sv_track_is_solo','nav_typed'],
            'sdk/backend/live/sv_live.c':['sv_mixer_set_gain_db','sv_mixer_set_pan'],
            'sdk/backend/live/sv_scalar_setters.cpp':['host_set_values','set_values','host_set_track_mixer_value'],
            'sdk/backend/live/sv_cores.c':['session_wire_gui','session_begin_gui','session_finish_gui','session_call_main','session_call','sv_project_new_undo_record'],
        }
        for relative in [*selected,'sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h']:
            check('retained compiled scalar source '+relative,sha(built/relative),source_manifest[relative])
        compare_scalar_consumers(built,selected,check)
        compare_model_setter_owner(built,retained(BATCH/'static-v1/methods.json'),check,mixer=True)
        report['applicability_tool']={'path':'tools/verify_model_scalars.py','sha256':sha(ROOT/'tools/verify_model_scalars.py')}
        report['reuse_limits']=['Fixed Track/Mixer calls and unchanged HostSetter defaults make added Playback/TimeAxis/Group-only guards unreachable; fixed1 catalogue admission remains equivalent.',
            'All remaining common-owner executable tokens match. Bounced remains officially non-undoable; no synthetic undo or new pending/stale/atomic/audio acceptance.']
    for relative in ('tools/probe_mixer_setters.py', 'tools/build_track_removal_probe.py', 'adapter/dwmapi.dll'):
        check('scoped frozen '+relative, sha(scoped/relative), manifest[relative])
    controller_source = scoped/'tools/probe_mixer_setters.py'
    check('retained controller matches scoped source', sha(a.live/'tool.py'), sha(controller_source))
    if not a.prefix:
        check('live terminal', live['status'], 'passed')
        check('no pending native', live['pending_remote_completion'], False)
    owner = retained(live['ownership']['path'], live['ownership']['sha256'])
    check('exact ownership', [live['pid'], live['identity']], [owner['new_pid'], owner['after']])
    for name in ('source', 'copy'): check('unchanged source/copy '+name, sha(owner['fixture'][name]), owner['fixture']['sha256'])
    check('captured live product SHA', sha(scoped/'adapter/dwmapi.dll'), owner['installed_after_sha256'])
    build = retained(live['helper_build']['path'], live['helper_build']['sha256'])
    check('helper built feature', [build['status'], build['features']], ['passed', ['mixer']])
    check('helper builder scoped source', sha(Path(live['helper_build']['path']).parent/'tool.py'), sha(scoped/'tools/build_track_removal_probe.py'))
    for row in build['sources']+build['outputs']: check('helper frozen '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    check('authoritative image SHA', hashlib.sha256(image).hexdigest(), 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    for row in live['static_evidence']:
        e = retained(row['path'], row['sha256'])
        check('whole static '+e['label'], e['bytes_hex'], image[int(e['va'],16)-0x140000000:int(e['end_va'],16)-0x140000000].hex())
    cases = {}
    for row in live['fixtures']: check('retained fixture hash', sha(row['path']), row['sha256'])
    for row in live['cases']:
        fixture = retained(row['path'])
        key = str(Path(row['path']).resolve())
        cases[key] = (row, fixture)
        base = copy.deepcopy(row['baseline'])
        for t, track in enumerate(base):
            track['refs'][0]['uuid'] = fixture['tracks'][t]['mainGroup']['uuid']
            mix = track.pop('mixer')
            for field in FIELDS[:-1]: check('independent file scalar '+field, mix[field], fixture['tracks'][t]['mixer'][field])
            check('independent all FX', mix['fxValues'], fx_values(fixture['tracks'][t]['mixer']['fxParams']))
            for j, ref in enumerate(track['refs']):
                check('independent effective descriptor', ref['database'], resolved_database(fixture['tracks'][t], j))
                for name in ('database', 'localDatabase', 'voiceState'): ref.pop(name)
        check('independent all notes/references', base, projection(fixture))
    if len(cases) == 2:
        original = next(f for c, f in cases.values() if c['name'] == 'sample')
        varied = copy.deepcopy(next(f for c, f in cases.values() if c['name'] == 'fx-varied'))
        for saved, track in zip(original['tracks'], varied['tracks']): track['mixer']['fxParams'] = copy.deepcopy(saved['mixer']['fxParams'])
        check('independent FX-only fixture relationship', varied, original)
    expected = path = None
    histories = {}
    rpc_states = []
    def normalized(value, fixture):
        value = copy.deepcopy(value)
        for t, track in enumerate(value): track['refs'][0]['uuid'] = fixture['tracks'][t]['mainGroup']['uuid']
        return value
    for n, row in enumerate(live['steps']):
        if a.prefix and 'output' not in row: break
        q = retained(row['request'], row['request_sha256'])
        value = retained(row['output'], row['output_sha256'])
        check(f'{n} driver', row['driver_exit'] == 0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n'))
        check(f'{n} GUI/status', [value['pid'], value['snapshotValid'], value['guiBefore'] == value['guiAfter'] != value['worker'],
                                value['setupStatus'], value['status'], value['cleanupStatus']], [live['pid'], True, True, 0, row['expected_status'], 0])
        for evidence, observed in zip(q['ranges'], value['loadedByteChecks']):
            start = evidence['address']-0x140000000
            check(f'{n} loaded '+evidence['label'], [observed['match'], observed['actualHex']], [True, image[start:start+len(evidence['hex'])//2].hex()])
        check(f'{n} full range count', len(value['loadedByteChecks']), 20)
        next_path = str(Path(q['expectedPath']).resolve())
        # The controller saves the completed initial native result before
        # publishing that case's baseline. A concurrent prefix stops there.
        if a.prefix and next_path not in cases: break
        if path != next_path:
            path = next_path; case, fixture = cases[path]
            expected = copy.deepcopy(case['baseline']); histories = {}
            loaded_main_uuids = [track['refs'][0]['uuid'] for track in value['before']['tracks']]
        check(f'{n} main UUID unchanged before', [track['refs'][0]['uuid'] for track in value['before']['tracks']], loaded_main_uuids)
        check(f'{n} before entire content', normalized(value['before']['tracks'], fixture), normalized(expected, fixture))
        action = q['action']; cursor = value['before']['history']['cursor']; delta = 0
        if action == 'mixer':
            query = q['mixerWrite']; field, t = query['field'], query['track']
            target = query.get('target', 'valid')
            wanted_status = -2 if target == 'null' else -3 if target == 'wrong' else 0
            if target == 'valid' and field in FIELDS[:2]:
                number = struct.unpack('<d', struct.pack('<Q', query['bits']))[0] if 'bits' in query else query['value']
                bound = 24 if field == 'gainDecibel' else 1
                if not math.isfinite(number) or not -bound <= number <= bound: wanted_status = -3
            check(f'{n} independent typed/domain status', value['status'], wanted_status)
            check(f'{n} session retention', value['mixerWrite']['activeAfterCall'], q['explicit'])
            if value['status'] == 0:
                old = copy.deepcopy(expected[t]['mixer']); expected[t]['mixer'][field] = query['value']
                report['counts']['equal' if old[field] == query['value'] else 'changes'] += 1
                if field != 'bounced':
                    delta = 1
                    histories = {i: entry for i, entry in histories.items() if i < cursor}
                    histories[cursor] = (t, old, copy.deepcopy(expected[t]['mixer']))
                if query.get('cold'):
                    result = value['mixerWrite']; before = result['coldBeforeCall']; after = result['afterCall']
                    check(f'{n} cold NULL/idle', [result['coldResetStatus'], before['env'], before['document'], before['active']], [0, 0, 0, False])
                    check(f'{n} cold wire/implicit finish', after['env'] != 0 and after['document'] == value['before']['history']['document'] and after['active'] is False)
            else: report['counts']['refusals'] += 1
            if field == 'bounced' or value['status'] != 0:
                check(f'{n} full history identity unchanged',
                      {k: v for k, v in value['after']['history'].items() if k != 'windowTitle'},
                      {k: v for k, v in value['before']['history'].items() if k != 'windowTitle'})
        elif action in ('undo', 'redo'):
            delta = -1 if action == 'undo' else 1
            slot = cursor-1 if action == 'undo' else cursor
            check(f'{n} known owned history', slot in histories)
            t, old, new = histories[slot]
            bounced = expected[t]['mixer']['bounced']
            expected[t]['mixer'] = copy.deepcopy(old if action == 'undo' else new)
            expected[t]['mixer']['bounced'] = bounced
            report['counts']['history'] += 1
        check(f'{n} cursor', value['after']['history']['cursor'], cursor+delta)
        check(f'{n} saved history dirty', value['after']['history']['stampMismatch'], cursor+delta != 0)
        check(f'{n} main UUID unchanged after', [track['refs'][0]['uuid'] for track in value['after']['tracks']], loaded_main_uuids)
        check(f'{n} after entire content', normalized(value['after']['tracks'], fixture), normalized(expected, fixture))
        rpc_states.append((row['rpc_cursor'], path, copy.deepcopy(expected)))
    if not a.prefix:
        check('case coverage', [r['name'] for r in live['cases']], ['sample'] if boolean_mode else ['sample', 'fx-varied'])
        check('last fixture is restored sample', path, str(Path(owner['fixture']['copy']).resolve()))
        check('independent matrix counts', report['counts'], {'changes': 4, 'equal': 0, 'history': 12, 'refusals': 0} if boolean_mode else {'changes': 15, 'equal': 5, 'history': 51, 'refusals': 20})
        if boolean_mode:
            queries = [retained(row['request']) for row in live['steps']]
            writes = [q for q in queries if q['action'] == 'mixer']
            check('four explicit C writes', len(writes), 4)
            for field in ('mute', 'solo'):
                selected = [q for q in writes if q['mixerWrite']['field'] == field]
                check(field+' explicit both boolean directions', len(selected) == 2 and all(q['explicit'] and type(q['mixerWrite']['value']) is bool for q in selected) and
                      {q['mixerWrite']['value'] for q in selected} == {False, True})
    # Re-evaluate raw RPC getter outcomes against explicit recorded queries.
    decoded = []; handles = {}; state_index = -1; rpc_path = str(Path(owner['fixture']['copy']).resolve())
    for i, row in enumerate(live['calls']):
        response = json.loads(row['response']); q = row['request']
        check(f'RPC {i} envelope', row['http_status'] == 200 and response['id'] == q['id'] and 'error' not in response)
        while state_index+1 < len(rpc_states) and rpc_states[state_index+1][0] <= i: state_index += 1
        if state_index >= 0: _, rpc_path, rpc_expected = rpc_states[state_index]
        else: rpc_expected = cases[rpc_path][0]['baseline']
        case, rpc_fixture = cases[rpc_path]; library = {g['uuid']: g for g in rpc_fixture['library']}
        result = response['result']
        if q['method'] == 'ui.open_project':
            check('no leaked handles before open', handles, {})
        if q['method'] == 'bridge.free':
            handle = str(q['params']['handle']); check(f'RPC {i} known free', handle in handles); handles.pop(handle)
        if q['method'] == 'bridge.call':
            params = q['params']; method = params['method']; args = params.get('args', [])
            parent = handles.get(str(params.get('handle')))
            description = None; wanted = None; scalar = True
            if method == 'getProject': description = ('project',)
            elif method == 'getTrack':
                check('getTrack parent', parent, ('project',)); description = ('track', args[0]-1)
            elif method == 'getMixer': description = ('mixer', parent[1])
            elif method == 'getGroupReference': description = ('ref', parent[1], args[0]-1)
            elif method == 'getTarget':
                _, t, r = parent; saved = rpc_fixture['tracks'][t]
                description = ('group', saved['mainGroup'] if r == 0 else library[saved['groups'][r-1]['groupID']])
            elif method == 'getNoteGroup': description = ('library_unknown', args[0]-1)
            elif method == 'getNote': description = ('note', parent[1]['notes'][args[0]-1])
            elif method == 'getParameter': description = ('curve', args[0], parent[1]['parameters'][args[0]])
            elif method == 'getNumNoteGroupsInLibrary': wanted = len(library)
            elif method == 'getUUID':
                if parent[0] == 'library_unknown':
                    check(f'RPC {i} UUID in independent library', result in library)
                    handles[str(params['handle'])] = ('group', library[result]); scalar = False
                else:
                    # Main group UUIDs are regenerated on native load; extra
                    # groups keep the file UUID. Both are checked by C frames.
                    saved_group = parent[1]
                    if saved_group['uuid'] in library: wanted = saved_group['uuid']
                    else:
                        t = next(t for t, saved in enumerate(rpc_fixture['tracks']) if saved['mainGroup'] is saved_group)
                        wanted = case['baseline'][t]['refs'][0]['uuid']
            elif method == 'getName': wanted = parent[1].get('name', '')
            elif method == 'getNumNotes': wanted = len(parent[1]['notes'])
            elif method == 'getAttributes':
                wanted = copy.deepcopy(parent[1].get('attributes', {}))
                wanted.setdefault('phonemes', []); wanted.setdefault('languageOverride', ''); wanted.setdefault('phonesetOverride', '')
                for phoneme in wanted['phonemes']:
                    if 'alt' in phoneme: check('file-only alt zero', phoneme.pop('alt'), 0)
            elif method == 'getAllPoints': wanted = list(map(list, zip(parent[2]['points'][::2], parent[2]['points'][1::2])))
            elif method == 'getType': wanted = parent[1]
            elif method == 'getInterpolationMethod': wanted = parent[2]['mode']
            elif method == 'getFxParams': wanted = rpc_fixture['tracks'][parent[1]]['mixer']['fxParams']
            elif method == 'getVoice': wanted = case['visible_voices'][parent[1]][parent[2]]
            elif method in ('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced'):
                field = dict(zip(('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced'), FIELDS))[method]
                wanted = rpc_expected[parent[1]]['mixer'][field]
            else: raise AssertionError('Unexpected official method '+method)
            if description is not None:
                handle = str(result['__handle__']); check(f'RPC {i} new handle', handle not in handles)
                handles[handle] = description
            elif scalar: check(f'RPC {i} independent '+method, result, wanted)
        decoded.append(result)
    check('all bridge handles released', handles, {})
    raw_calls = [json.loads(line) for line in (a.live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
    check('raw append log matches retained RPCs', raw_calls[:len(live['calls'])] if a.prefix else raw_calls, live['calls'])
    # Final status request comes after the final native read and its finish.
    last_status = next(decoded[i] for i in range(len(decoded)-1,-1,-1) if live['calls'][i]['request']['method'] == 'session.status')
    if not a.prefix:
        check('final inactive', last_status['active'], False)
        check('full official pass count', len(live['official_passes']), 2 if boolean_mode else 4)
    for entry in live['official_passes']:
        subset = live['calls'][entry['rpc_begin']:entry['rpc_end']]
        methods = [r['request']['params'].get('method') for r in subset if r['request']['method'] == 'bridge.call']
        check(entry['label']+' all451 attrs', methods.count('getAttributes'), 451)
        check(entry['label']+' all351 curves', methods.count('getAllPoints'), 351)
        check(entry['label']+' all11 FX', methods.count('getFxParams'), 11)
        returned_uuids = [json.loads(r['response'])['result'] for r in subset if r['request']['method'] == 'bridge.call' and r['request']['params']['method'] == 'getUUID']
        check(entry['label']+' all28 library UUIDs', len(set(returned_uuids[:28])), 28)
    report['status'] = 'passed_retained_prefix_only' if a.prefix else 'passed_independent_raw_mixer_replay'
finally:
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))
