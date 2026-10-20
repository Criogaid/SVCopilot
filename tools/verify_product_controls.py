"""Replay strict read/control RPC evidence from retained artifacts only.

Expected values come from the independent project, actual requests and exported
C snapshots. Producer check arrays and result summaries are not oracles.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]


def replay_scenarios(steps, queries, calls, baseline, fixture, check):
    def response(method, params=None, error=None, count=1):
        encoded = json.dumps(params or {}, sort_keys=True, ensure_ascii=False)
        selected = [(q, v) for q, v in calls if q['method'] == method
                    and json.dumps(q['params'], sort_keys=True, ensure_ascii=False) == encoded]
        check('wire count ' + method + ' ' + repr(params), len(selected) == count)
        check('wire status ' + method + ' ' + repr(params), all(v.get('error', {}).get('code') == error for _, v in selected))
        return selected

    def result(method, params=None):
        return response(method, params)[0][1]['result']

    def model(label, wanted=None):
        actual = steps[label]['after']
        check(label + ' complete tracks', actual['tracks'] == (baseline['tracks'] if wanted is None else wanted))
        for field in ('timeaxis', 'path'):
            check(label + ' unchanged ' + field, actual[field] == baseline[field])
        check(label + ' automation observation presence', ('automation' in actual) == ('automation' in baseline))
        if 'automation' in baseline:
            check(label + ' unchanged observed automation', actual['automation'] == baseline['automation'])
        check(label + ' completed native read', queries[label]['action'] == 'read')
        return actual

    def history(label, count, cursor):
        actual = steps[label]['after']['history']
        check(label + ' exact native history', [actual[k] for k in ('count', 'cursor', 'stampMismatch')]
              == [count, cursor, cursor != 0])

    tracks = fixture['tracks']; native_tracks = baseline['tracks']
    library = {group['uuid']: group for group in fixture['library']}
    saved_group = library[tracks[0]['groups'][1]['groupID']]
    saved_offset = tracks[0]['groups'][1]['blickOffset']
    check('independent nonzero-offset selected fixture', saved_offset != 0 and bool(saved_group['notes']))
    duration = result('bridge.call', {'method': 'Project.getDuration', 'args': [], 'handle':
                      result('bridge.call', {'method': 'getProject', 'args': []})['__handle__']})
    check('official duration is a valid integer', isinstance(duration, int) and not isinstance(duration, bool) and duration >= 0)
    # The controller queries project info once before its fixture checks and
    # the exercise queries it again. Both precede writes and use the same path.
    project_reads = [(q, v) for q, v in calls if q['method'] == 'sv_get_project_info' and 'result' in v]
    check('actual project info observations', len(project_reads) >= 1 and all(v['result'] == {
        'fileName': baseline['path'], 'durationBlick': duration, 'trackCount': len(tracks),
        'playbackStatus': 'STOPPED', 'playheadSeconds': 0} for _, v in project_reads))
    check('track metadata vs file and native main UUID', result('sv_get_track_info', {'trackIndex': 0}) == {
        'status': 'ok', 'name': tracks[0]['name'], 'numGroups': 1 + len(tracks[0]['groups']),
        'mainGroupUuid': native_tracks[0]['refs'][0]['uuid']})
    expected_notes = [{'p': n['pitch'], 'on': n['onset'], 'd': n['duration'], 'dt': n.get('detune', 0),
                       'l': n.get('lyrics', ''), 'ph': n.get('phonemes', ''),
                       'lang': n.get('attributes', {}).get('languageOverride', '')} for n in saved_group['notes'][:3]]
    check('bounded notes vs independent saved data', result('sv_get_notes', {'track': 0, 'ref': 2, 'max': 3}) == {
        'total': len(saved_group['notes']), 'notes': expected_notes})
    tempo, meter = fixture['time']['tempo'], fixture['time']['meter']
    check('TimeAxis counts vs saved arrays', result('sv_timeaxis_info') == {'tempoCount': len(tempo), 'meterCount': len(meter)})
    check('tempo fields vs saved array', result('sv_timeaxis_get_tempo', {'index': 0}) == {
        'index': 0, 'blick': tempo[0]['position'], 'bpm': tempo[0]['bpm']})
    check('fixture meter starts at origin', meter[0]['index'] == 0)
    check('meter fields vs saved array and origin', result('sv_timeaxis_get_meter', {'index': 0}) == {
        'index': 0, 'measure': 0, 'blick': 0, 'numerator': meter[0]['numerator'], 'denominator': meter[0]['denominator']})
    for method, params, code in (
            ('sv_get_track_info', {'trackIndex': False}, -32602),
            ('sv_get_notes', {'track': 0, 'ref': -2}, -32602), ('sv_get_notes', {'max': 257}, -32602),
            ('sv_timeaxis_get_tempo', {}, -32602), ('sv_timeaxis_get_meter', {'index': 0.0}, -32602),
            ('sv_get_track_info', {'trackIndex': len(tracks)}, -32007),
            ('sv_timeaxis_get_tempo', {'index': len(tempo)}, -32007),
            ('sv_select_track', {'index': False}, -32602), ('sv_select_track', {'trackIndex': len(tracks)}, -32002)):
        response(method, params, code)
    check('all reads and early refusals preserve full state', steps['controls-reads-clean']['after'] == baseline)
    # Empty history and subsequent successful wire undo/redo are distinguished;
    # the exact model snapshots below substantiate the successful transitions.
    undo = [v['result'] for q, v in calls if q['method'] == 'sv_undo']
    redo = [v['result'] for q, v in calls if q['method'] == 'sv_redo']
    check('raw undo empty/rename/compound/sparse results', undo == [{'status': 'ok', 'undone': False}] + [{'status': 'ok', 'undone': True}] * 8)
    check('raw redo empty/compound results', redo == [{'status': 'ok', 'redone': False}] + [{'status': 'ok', 'redone': True}] * 3)
    selections = [v['result'] for q, v in calls if q['method'] == 'sv_get_selection']
    check('actual selection observations and restoration', len(selections) == 4
          and selections[0]['trackIndex'] == baseline['current'] and selections[2] == selections[3] == selections[0])
    check('selection reports saved nonzero ref offset', selections[1] == {
        'status': 'ok', 'trackIndex': 0, 'hasGroup': True, 'groupTimeOffset': saved_offset})
    selected = model('controls-selection-changed')
    check('selection only changes current view', selected['current'] == 0 and selected['history'] == baseline['history'])
    check('selection complete restoration', steps['controls-selection-restored']['after'] == baseline)
    named = [(q, v) for q, v in calls if q['method'] == 'bridge.call' and q['params'].get('method') == 'Track.setName']
    check('one actual native name setter request', len(named) == 1 and len(named[0][0]['params']['args']) == 1)
    name = named[0][0]['params']['args'][0]
    check('quoted Unicode/control name exercised', isinstance(name, str) and '"' in name and '\n' in name and '🎵' in name)
    check('new record reports success', result('sv_new_undo_record') == {'status': 'ok'})
    check('selection returns full decoded track name', result('sv_select_track', {'index': 1}) == {'status': 'ok', 'trackIndex': 1, 'trackName': name})
    check('track read returns full decoded name', result('sv_get_track_info', {'trackIndex': 1}) == {
        'status': 'ok', 'name': name, 'numGroups': 1 + len(tracks[1]['groups']), 'mainGroupUuid': native_tracks[1]['refs'][0]['uuid']})
    renamed = copy.deepcopy(native_tracks); renamed[1]['name'] = name
    check('selected Unicode track actual C index', model('controls-name-changed', renamed)['current'] == 1)
    history('controls-name-changed', 1, 1)
    restored = model('controls-name-restored'); history('controls-name-restored', 1, 0)
    check('renamed selection restored', restored['current'] == baseline['current'])
    for params in ({'gainDb': -3.25, 'reverbMix': True}, {'gainDb': -3.25, 'shadow': {'pan': -0.25}}, {'pan': 1.01}):
        response('sv_set_mixer_params', params, -32602)
    check('mixer refusals preserve full state', steps['controls-mixer-refused']['after'] == restored)
    mix = struct.unpack('<f', struct.pack('<f', 0.3))[0]
    compound = result('sv_set_mixer_params', {'trackIndex': 0, 'gainDb': -3.25, 'pan': -0.25, 'reverbMix': 0.3})

    def mixed_state(label):
        actual = steps[label]['after']['tracks'][0]['mixer']
        check(label + ' coefficient/dB gain matches request', math.isfinite(actual['gainDecibel']) and abs(actual['gainDecibel'] + 3.25) <= 1e-12)
        expected = copy.deepcopy(native_tracks)
        expected[0]['mixer']['gainDecibel'] = actual['gainDecibel']
        expected[0]['mixer']['pan'] = -0.25; expected[0]['mixer']['fxValues'][-1] = mix
        model(label, expected); history(label, 3, 3)
        return actual

    actual = mixed_state('controls-mixer-changed')
    check('compound result is actual C readback', compound == {
        'status': 'ok', 'trackIndex': 0, 'gainDb': actual['gainDecibel'], 'pan': -0.25, 'reverbMix': mix})
    model('controls-mixer-undo'); history('controls-mixer-undo', 3, 0)
    mixed_state('controls-mixer-redo')
    model('controls-mixer-undo-final'); history('controls-mixer-undo-final', 3, 0)
    sparse_request, sparse_response = response('sv_set_mixer_params', {'pan': 0.5})[0]
    check('sparse pan response', sparse_response['result'] == {'status': 'ok', 'trackIndex': 0, 'pan': 0.5})
    following = next((v['result'] for q, v in calls if q['id'] > sparse_request['id'] and q['method'] == 'session.status'), None)
    check('sparse write preserves explicit caller session', following is not None and following['active'] is True)
    sparse = copy.deepcopy(native_tracks); sparse[0]['mixer']['pan'] = 0.5
    model('controls-pan-explicit', sparse); history('controls-pan-explicit', 1, 1)
    pan_restored = model('controls-pan-restored'); history('controls-pan-restored', 1, 0)
    check('seek response actual target', result('sv_playback_seek', {'seconds': 2.5}) == {'status': 'ok', 'playheadSeconds': 2.5})
    for params in ({}, {'seconds': True}, {'shadow': {'seconds': 0}}):
        response('sv_playback_seek', params, -32602)
    for label, expected in (('controls-seek', 2.5), ('controls-seek-refused', 2.5), ('controls-playback-restored', 0)):
        state = model(label); playback = state['playbackRead']
        check(label + ' actual exported C playback observation', queries[label]['playbackRead'] is True and playback['sdkStatus'] == 0
              and struct.unpack('<d', struct.pack('<Q', playback['sdkHeadBits']))[0] == expected)
        # playbackRead adds a diagnostic nextTransaction observation; it is
        # not present in snapshots captured without that optional observation.
        check(label + ' full common history retained', {k: v for k, v in state['history'].items() if k != 'nextTransaction'}
              == {k: v for k, v in pan_restored['history'].items() if k != 'nextTransaction'})
        check(label + ' unchanged transaction boundary', state['history']['nextTransaction'] == steps['controls-seek']['after']['history']['nextTransaction'])
    played = response('sv_playback_play')[0]
    paused = response('sv_playback_pause')[0]
    check('adjacent play/pause actual status responses', paused[0]['id'] == played[0]['id'] + 1
          and played[1]['result'] == {'status': 'ok', 'playbackStatus': 'PLAYING'}
          and paused[1]['result'] == {'status': 'ok', 'playbackStatus': 'STOPPED'})
    check('restore seek response', result('sv_playback_seek', {'seconds': 0}) == {'status': 'ok', 'playheadSeconds': 0})
    states = [v['result'] for q, v in calls if q['method'] == 'sv_playback_status']
    check('wire stopped position observations', states == [
        {'playbackStatus': 'STOPPED', 'playheadSeconds': 2.5}, {'playbackStatus': 'STOPPED', 'playheadSeconds': 0}])
    check('final selected track preserved', steps['controls-playback-restored']['after']['current'] == baseline['current'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    for name in ('verify_product_controls.py', 'verify_owner_publication.py', 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'Representative sample read, selection, mixer and transport behavior only; no arbitrary concurrent editing or lifetime guarantee.',
        'Playback checks use C and RPC state/position. No audible output, hardware audio initialization or waveform claim.']}

    def read(path):
        path = Path(path); data = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return json.loads(data.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build / 'report.json')
        check('complete successful frozen build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('all retained frozen ' + category, all(sha(args.build / category / row['path']) == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored run', run['status'] == 'passed_strict_product_reads_and_controls'
              and run['restored'] and not run['pending_remote_completion'])
        retained = []
        for row in run['inputs']:
            check('producer input bytes ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [v for v in retained if isinstance(v, dict) and v.get('status') == 'deployed_and_open_readback_passed']
        helpers = [v for v in retained if isinstance(v, dict) and 'features' in v and 'outputs' in v and 'sources' in v]
        check('one deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        check('exact detached process identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('retained deployed DLL from this build', sha(args.build / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product_sources = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('executed product sources match frozen build', bool(product_sources)
              and all(compiled.get(path) == digest for path, digest in product_sources.items()))
        tools = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_product_controls.py': 'exercise_product_controls.py'}
        check('all recorded source roles accounted for', set(run['sources']) == set(product_sources) | set(tools))
        for source, snapshot_name in tools.items():
            path = args.live / snapshot_name
            check('independent executed tool snapshot ' + source, sha(path) == run['sources'][source])
            report['inputs'][str(path.resolve())] = sha(path)
        check('native helper compiled sources and outputs', helper['status'] == 'passed'
              and {'playback', 'timeaxis'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs']))
        check('independent source and test-copy bytes', all(sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('unique native step labels', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        for row in run['steps']:
            check('raw request/output hashes ' + row['label'], sha(row['request']) == row['request_sha256'] and sha(row['output']) == row['output_sha256'])
            queries[row['label']] = read(row['request'])
        steps = verify_native_steps(run, read, check, image)
        baseline, final = steps['controls-initial']['after'], steps['controls-final']['after']
        file_projection(baseline, fixture, check)
        file_projection(final, fixture, lambda label, ok: check('final ' + label, ok))
        check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
              and [{k: v for k, v in row.items() if k != 'positionBlick'} for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
        final_model, initial_model = content(final), content(baseline)
        final_model.pop('playbackRead', None); initial_model.pop('playbackRead', None)
        check('complete model/history restored', final_model == initial_model and not final['sessionActive']
              and [final['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
        calls = []
        for row in run['calls']:
            request, response = row['request'], json.loads(row['response'])
            check('raw RPC envelope ' + str(request['id']), row['http_status'] == 200 and response.get('jsonrpc') == '2.0'
                  and response['id'] == request['id'] and (('result' in response) != ('error' in response)))
            if 'wire_json' in row:
                check('retained escaped wire meaning', json.loads(row['wire_json']) == request)
            calls.append((request, response))
        check('unique sequential wire IDs', [q['id'] for q, _ in calls] == list(range(1, len(calls) + 1)))
        statuses = [v['result'] for q, v in calls if q['method'] == 'session.status']
        check('final caller session inactive', statuses and statuses[-1]['active'] is False)
        replay_scenarios(steps, queries, calls, baseline, fixture, check)
        report['status'] = 'passed_product_controls_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
