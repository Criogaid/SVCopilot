"""Verify repaired global factories and pre-native arity refusals on owned host.

Native snapshots and an actual exported C Note create/discard preserve full
sample state. No attachment, setters, undo, hooks or simulated input.
"""
import argparse
import copy
import http.client
import json
from pathlib import Path
import shutil
import struct
import subprocess
import time
import probe_track_removal_native as transport
from probe_track_retention import equal, fx_values, resolved_database
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/factory-arity-v1'
def load(p): return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p): return transport.reads.sha(Path(p))
def model(v):
    v = copy.deepcopy(v); v.pop('sessionActive'); return v


def file_projection(actual, fixture, check):
    """Independent file expectation, retaining exact float32 control values."""
    tracks = copy.deepcopy(actual['tracks'])
    library = {g['uuid']: g for g in fixture['library']}
    f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]
    for ti, track in enumerate(tracks):
        saved = fixture['tracks'][ti]; mixer = track.pop('mixer')
        for k in ('gainDecibel', 'pan', 'mute', 'solo'): check('file mixer ' + k, equal(mixer[k], saved['mixer'][k]))
        check('file FX', equal(mixer['fxValues'], fx_values(saved['mixer']['fxParams'])))
        for ri, ref in enumerate(track['refs']):
            group = saved['mainGroup'] if ri == 0 else library[saved['groups'][ri-1]['groupID']]
            controls = ref.pop('pitchControlsRaw', None); expected = []
            for x in group['pitchControls']:
                item = {'type': x['type'], 'pos': x['pos'], 'pitch': f32(x['pitch'])}
                if x['type'] == 'curve': item['points'] = [[x['points'][i], f32(x['points'][i+1])] for i in range(0, len(x['points']), 2)]
                expected.append(item)
            for item in controls or []:
                check('native control nonnull', item.pop('object') != 0)
                if item['type'] == 'curve':
                    check('native full curve getter', item.pop('officialPoints') == item['points'])
                    check('native owned curve result', [item.pop('officialStatus'), item.pop('officialReleaseStatus'), item.pop('officialTag')] == [0, 0, 0x1415C0E50])
            if controls is not None: check('file full controls', controls == expected)
            check('file effective database', ref.pop('database') == resolved_database(saved, ri))
            check('file local database', ref.pop('localDatabase') == ([saved['mainRef']] + saved['groups'])[ri]['database'])
            ref.pop('voiceState')
        track['refs'][0]['uuid'] = saved['mainGroup']['uuid']
    check('full file track/reference/note projection', equal(tracks, transport.projection(fixture)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('owned-report', 'helpers', 'out'): p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--resume-report', type=Path, help='Resume only the retained sessionActive-only comparison failure after terminal native cleanup')
    a = p.parse_args(); out = a.out.resolve(); helpers = a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists(); out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    r = {'status': 'incomplete', 'inputs': [], 'checks': [], 'calls': [], 'steps': [], 'factories': [],
         'pending_remote_completion': False, 'restored': False,
         'limits': ['SV.create Point/Curve defaults and Note optional getter paths only; no universal optional-argument coercion or arbitrary factory classes.',
                    'Legacy success admission is offline; live legacy exercises only pre-native arity refusals.',
                    'Cleanup calls and survival do not trace individual native frees. No setter/undo/observer/audio proof.']}
    process = None; handles = []; owned_session = False
    def save(): (out / 'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    def check(label, value): r['checks'].append({'label': label, 'passed': bool(value)}); save(); assert value, label
    def same(label, x, y):
        if not equal(x, y): r['difference'] = {'label': label, 'actual': x, 'expected': y}
        check(label, equal(x, y))
    def retained(path): path = Path(path).resolve(); r['inputs'].append({'path': str(path), 'sha256': sha(path)}); return load(path)
    def rpc(method, params=None, error=None):
        same('exact listener before ' + method, snapshot(), owner['after']); same('held process alive', process.state(), (True, None))
        q = {'jsonrpc': '2.0', 'id': len(r['calls']) + 1, 'method': method, 'params': params or {}}
        row = {'request': q}; r['calls'].append(row); save()
        c = http.client.HTTPConnection('127.0.0.1', 28765, timeout=15)
        try:
            c.request('POST', '/', json.dumps(q).encode('utf-8'), {'Content-Type': 'application/json'})
            response = c.getresponse(); raw = response.read(262145)
            row.update(http_status=response.status, response=raw.decode('utf-8')); v = json.loads(raw)
            check('RPC envelope', response.status == 200 and v.get('id') == q['id'] and len(raw) <= 262144)
            if error is not None: same('expected refusal', v['error']['code'], error); return v['error']
            check('RPC success ' + method, 'error' not in v); return v['result']
        finally: c.close(); save()
    def call(method, args=None, handle=None, error=None):
        params = {'method': method, 'args': args or []}
        if handle is not None: params['handle'] = handle
        return rpc('bridge.call', params, error)
    def free(h): rpc('bridge.free', {'handle': h}); handles.remove(h)
    def finish():
        if rpc('session.status')['active']: same('finish owned session', rpc('session.finish')['ok'], True)
        same('inactive', rpc('session.status')['active'], False)
    def validate_native(label, query, result, step):
        check(label + ' terminal', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
        check(label + ' GUI', result['snapshotValid'] and result['pid'] == r['pid'] and result['guiBefore'] == result['guiAfter'] != result['worker'])
        same(label + ' statuses', [result[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0])
        check(label + ' loaded original bytes', len(ranges) == len(result['loadedByteChecks']) and all(x['match'] and x['actualHex'] == y['hex'] for x, y in zip(result['loadedByteChecks'], ranges)))
        same(label + ' preserved full model', model(result['before']), model(result['after']))
        # session_end destroys the factory owner. The subsequent SDK root
        # snapshot rebuilds an active environment; finish it explicitly below.
        if query['action'] == 'note':
            same(label + ' inactive at call return', result['noteWrite']['activeAfterCall'], False)
            same(label + ' snapshot rebuilds session', [result['before']['sessionActive'], result['after']['sessionActive']], [False, True])
        else: same(label + ' session preserved', result['before']['sessionActive'], result['after']['sessionActive'])
        file_projection(result['after'], fixture, check)
    def native(label, action='read'):
        finish()
        request = out / (label + '-request.json'); target = out / (label + '-native.json')
        query = {'action': action, 'argument': 'project', 'index': 0, 'extended': True, 'voiceState': True,
                 'localDatabase': True, 'pitchControlsRead': action != 'note', 'expectedPath': str(copy_path),
                 'output': str(target), 'ranges': ranges}
        if action == 'note': query['noteWrite'] = {'operation': 'discard', 'track': 0, 'ref': 1}
        request.write_text(json.dumps(query) + '\n', encoding='utf-8')
        step = {'label': label, 'request': str(request), 'request_sha256': sha(request)}; r['steps'].append(step)
        r['pending_remote_completion'] = True; save()
        v = subprocess.run([str(helpers / 'probe_track_removal_native.exe'), str(r['pid']), str(process.path), str(r['creation_filetime']),
                            str(helpers / 'probe_track_removal_native.dll'), str(request)], capture_output=True, text=True, encoding='utf-8', timeout=110)
        step.update(driver_exit=v.returncode, driver_stdout=v.stdout, driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'): r['pending_remote_completion'] = False
        check(label + ' terminal', v.returncode == 0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result = load(target); step.update(output=str(target), output_sha256=sha(target))
        validate_native(label, query, result, step); finish(); return result
    try:
        owner = retained(a.owned_report)
        check('fresh exact-owned deployment', owner['status'] == 'deployed_and_open_readback_passed' and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and owner['after_spawn'] == owner['after'])
        same('exact listener', snapshot(), owner['after']); process = transport.Process(owner['new_pid'])
        r.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process))
        prior = retained(a.resume_report) if a.resume_report else None
        if prior:
            check('exact closed comparison failure', prior['failure'] == "AssertionError('exported-c-note preserved full capture')" and not prior['pending_remote_completion'] and prior['identity'] == r['identity'] and prior['creation_filetime'] == r['creation_filetime'] and len(prior['steps']) == 2 and len(prior['factories']) == 4)
            r['resumed_from'] = {'path': str(a.resume_report.resolve()), 'sha256': sha(a.resume_report)}
            r['calls'] = copy.deepcopy(prior['calls']); r['steps'] = copy.deepcopy(prior['steps']); r['factories'] = copy.deepcopy(prior['factories'])
        for path in (ROOT / 'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): same('product hash', sha(path), owner['installed_after_sha256'])
        source = Path(owner['fixture']['source']); copy_path = Path(owner['fixture']['copy']); fixture = retained(source)
        for path in (source, copy_path): same('fixture hash', sha(path), owner['fixture']['sha256'])
        boundary = retained(BATCH / 'boundaries-v2/report.json'); same('offline gate', boundary['status'], 'passed_actual_bridge_and_legacy_arity_boundaries')
        ranges = []
        for directory, status in (('pitch-controls-v1/static-replay-v2', 'passed_pitch_control_read_static'),
                                  ('pitch-control-mutations-v1/static-replay-v2', 'passed_pitch_control_factory_and_mutation_static')):
            gate = retained(ROOT / 'captures/revalidation-20261018' / directory / 'report.json')
            check('static gate', gate['status'] == status and all(x['passed'] for x in gate['checks']))
            for x in gate['inputs']: same('static retained', sha(x['path']), x['sha256'])
            ranges.extend(gate['ranges'])
        helper = retained(helpers / 'report.json'); same('helper status', helper['status'], 'passed'); same('helper features', helper['features'], ['pitch-controls-read', 'notes'])
        for x in helper['sources'] + helper['outputs']: same('helper frozen hash', sha(x.get('snapshot', x['path'])), x['sha256'])
        same('loaded owned copy', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(copy_path.resolve()))
        owned_session = True; finish()
        if prior:
            retained_native = []
            for step in r['steps']:
                same('resumed request bytes', sha(step['request']), step['request_sha256']); query = retained(step['request'])
                same('resumed output bytes', sha(step['output']), step['output_sha256']); result = retained(step['output'])
                validate_native('retained-' + step['label'], query, result, step); retained_native.append(result)
            baseline = retained_native[0]['after']
        else: baseline = native('baseline')['after']
        # Rejections occur before bridge session/native entry, preserving state.
        for args in (() if prior else ([], ['PitchControlPoint', False, False])):
            before = rpc('session.status'); err = call('SV.create', args, error=-32002)
            check('bridge range error', 'wants 1..2 args' in err['message']); same('refusal session unchanged', rpc('session.status'), before)
        for kind in (() if prior else ('PitchControlPoint', 'PitchControlCurve')):
            for count in (1, 2):
                args = [kind] + ([False] if count == 2 else [])
                value = call('SV.create', args); h = value['__handle__']; handles.append(h)
                row = {'kind': kind, 'argc': count, 'handle': h, 'reads': {}}; r['factories'].append(row)
                # Generic SV.create returns Object; explicitly qualified verified
                # getters provide exact Point/Curve type checks in native BODY.
                for method, want in (('getPosition', 0), ('getPitch', 0)):
                    got = call(kind + '.' + method, handle=h); row['reads'][method] = got; same('factory default ' + method, got, want)
                if kind == 'PitchControlCurve':
                    row['reads']['getPoints'] = call(kind + '.getPoints', handle=h); same('empty curve', row['reads']['getPoints'], [])
                free(h)
        # Native Note C owner still uses argc2 internally; verify it was not
        # stranded by the private metadata migration, then discard via session_end.
        note = retained_native[1] if prior else native('exported-c-note', 'note')
        basic = copy.deepcopy(baseline)
        for track in basic['tracks']:
            for ref in track['refs']: ref.pop('pitchControlsRaw')
        same('C factory model stable', model(note['after']), model(basic))
        defaults = {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True}
        for key in ('created', 'configured'): same('C Note ' + key, note['noteWrite'][key], defaults)
        for key in ('configurationStatus', 'callStatus', 'ownerCleanupStatus'): same('C Note ' + key, note['noteWrite'][key], 0)
        # Legacy requires an environment first. Bridge getter creates only our
        # owned read session; release its native result before testing refusals.
        value = call('getProject'); h = value['__handle__']; handles.append(h); free(h)
        for steps in ('SV.create', 'SV.create:s=PitchControlPoint,i=0,i=0'):
            before = rpc('session.status'); err = rpc('invoke.chain', {'steps': steps}, error=-32001)
            check('legacy range error', 'wants 1..2 args' in err['message']); same('legacy refusal session unchanged', rpc('session.status'), before)
        final = native('final')['after']; same('full final restoration', final, baseline); finish()
        for path in (source, copy_path): same('final fixture hash', sha(path), owner['fixture']['sha256'])
        time.sleep(10); same('10s survival', process.state(), (True, None))
        r.update(status='passed_live_factory_arities', restored=True)
    except Exception as exc: r['failure'] = repr(exc); raise
    finally:
        if process and owned_session and not r['pending_remote_completion']:
            for h in reversed(handles[:]): free(h)
            finish()
        if process: process.close()
        save()
    print(json.dumps({'status': r['status'], 'steps': len(r['steps']), 'calls': len(r['calls']), 'checks': len(r['checks'])}))


if __name__ == '__main__': main()
