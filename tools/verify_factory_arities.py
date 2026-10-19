"""Replay raw factory arity/native cleanup evidence without any host access."""
import argparse
import copy
import json
from pathlib import Path
import shutil
from probe_factory_arities import ROOT, BATCH, sha, load
from probe_track_removal_native import projection
from probe_track_retention import equal


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists(); out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'checks': [], 'inputs': [], 'counts': {}}
    def check(s, v): r['checks'].append({'label': s, 'passed': bool(v)}); assert v, s
    def retained(path): path = Path(path).resolve(); r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return load(path)
    try:
        live = retained(a.live)
        check('closed live run', live['status'] == 'passed_live_factory_arities' and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for row in live['inputs']: check('retained input ' + row['path'], sha(row['path']) == row['sha256'])
        owner = retained(live['inputs'][0]['path']); fixture = retained(owner['fixture']['source'])
        check('owned host identity', owner['after'] == live['identity'] and owner['new_pid'] == live['pid'] and live['creation_filetime'] > 0)
        check('source and copy unchanged', sha(owner['fixture']['source']) == sha(owner['fixture']['copy']) == owner['fixture']['sha256'])
        native = []
        for step in live['steps']:
            check('request hash', sha(step['request']) == step['request_sha256']); req = retained(step['request'])
            check('output hash', sha(step['output']) == step['output_sha256']); v = retained(step['output']); native.append(v)
            check('terminal driver', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('native GUI and status', v['snapshotValid'] and v['guiBefore'] == v['guiAfter'] != v['worker'] and v['pid'] == live['pid'] and [v[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0])
            before = copy.deepcopy(v['before']); after = copy.deepcopy(v['after'])
            before.pop('sessionActive'); after.pop('sessionActive')
            check('no model mutation', before == after)
            if req['action'] == 'note':
                check('discard inactive then root snapshot recreates session', not v['noteWrite']['activeAfterCall'] and not v['before']['sessionActive'] and v['after']['sessionActive'])
            else: check('read session preserved', v['before']['sessionActive'] == v['after']['sessionActive'])
            check('loaded original image ranges', len(req['ranges']) == len(v['loadedByteChecks']) and all(x['match'] and x['actualHex'] == y['hex'] for x, y in zip(v['loadedByteChecks'], req['ranges'])))
            check('intended native request', req['action'] in ('read', 'note') and req['expectedPath'] == owner['fixture']['copy'])
            basic = copy.deepcopy(v['after']['tracks'])
            for ti, t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for k in ('database', 'localDatabase', 'voiceState', 'pitchControlsRaw'): ref.pop(k, None)
                t['refs'][0]['uuid'] = fixture['tracks'][ti]['mainGroup']['uuid']
            check('independent file tracks notes and references', equal(basic, projection(fixture)))
        check('three native captures', len(native) == 3)
        check('full baseline final unchanged', native[0]['after'] == native[2]['after'])
        baseline = copy.deepcopy(native[0]['after'])
        for t in baseline['tracks']:
            for ref in t['refs']: ref.pop('pitchControlsRaw')
        note_model = copy.deepcopy(native[1]['after']); note_model.pop('sessionActive'); baseline.pop('sessionActive')
        check('C owner leaves full captured state', note_model == baseline)
        note = native[1]['noteWrite']; defaults = {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True}
        check('C Note canonical defaults and release', note['created'] == note['configured'] == defaults and all(note[k] == 0 for k in ('configurationStatus', 'callStatus', 'ownerCleanupStatus')) and not note['activeAfterCall'])
        factories = []; bridge_errors = []; legacy_errors = []; freed = []; active = {}
        for row in live['calls']:
            q = row['request']; v = json.loads(row['response']); params = q['params']
            check('raw RPC envelope', row['http_status'] == 200 and v['id'] == q['id'])
            method = q['method']
            if method == 'bridge.call' and params['method'] == 'SV.create':
                argc = len(params['args'])
                if argc in (1, 2):
                    check('global receiver and owning handle', 'handle' not in params and 'error' not in v and v['result']['__handle__'] > 0)
                    token = v['result']['__handle__']; active[token] = params['args'][0]
                    factories.append((params['args'][0], argc, token))
                else:
                    check('invalid bridge count safely rejected', argc in (0, 3) and v['error']['code'] == -32002 and 'wants 1..2 args' in v['error']['message'])
                    bridge_errors.append(argc)
            elif method == 'bridge.call' and params.get('handle') in active:
                check('official typed factory getter', params['method'].startswith(active[params['handle']] + '.'))
                check('factory getter result', v.get('result') == ([] if params['method'].endswith('getPoints') else 0))
            elif method == 'invoke.chain':
                check('legacy safe range error valid JSON', v['error']['code'] == -32001 and 'wants 1..2 args' in v['error']['message']); legacy_errors.append(params['steps'])
            elif method == 'bridge.free':
                freed.append(params['handle']); active.pop(params['handle'], None)
            else: check('other RPC success', 'error' not in v)
        check('all four factories', [(k, n) for k, n, _ in factories] == [(k, n) for k in ('PitchControlPoint', 'PitchControlCurve') for n in (1, 2)])
        check('factory handles released', not active and all(h in freed for _, _, h in factories))
        check('both invalid counts on both routes', bridge_errors == [0, 3] and len(legacy_errors) == 2)
        r['counts'] = {'factories': len(factories), 'bridge_refusals': len(bridge_errors), 'legacy_refusals': len(legacy_errors), 'native_c_factories': 1, 'native_snapshots': len(native)}
        r['status'] = 'passed_raw_factory_arity_replay'
    finally: (out / 'report.json').write_text(json.dumps(r, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status'], 'checks': len(r['checks']), 'counts': r['counts']}))


if __name__ == '__main__': main()
