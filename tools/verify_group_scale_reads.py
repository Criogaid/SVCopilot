"""Independently replay raw RPC, fixture and native scale evidence, offline."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-scale-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes().rstrip(b'\0'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    live, out = args.live.resolve(), args.out.resolve()
    root_batch = ROOT / 'captures/revalidation-20261018/group-roots-v1'
    check_batch = root_batch if live.is_relative_to(root_batch) else BATCH
    assert live.is_relative_to(check_batch) and out.is_relative_to(check_batch) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'checks': 0, 'inputs': [], 'scale_reads': 0, 'native_steps': 0,
              'limits': ['Root C only, no setter/undo, arbitrary temporary edit state, malformed input or new public typed scale API.']}

    def check(label, value):
        report['checks'] += 1
        if not value:
            report['failed_check'] = label
            raise AssertionError(label)

    def same(label, actual, expected):
        if isinstance(expected, dict):
            check(label + ' keys', isinstance(actual, dict) and actual.keys() == expected.keys())
            for key, value in expected.items(): same(label + '/' + key, actual[key], value)
        elif isinstance(expected, list):
            check(label + ' length', isinstance(actual, list) and len(actual) == len(expected))
            for i, (x, y) in enumerate(zip(actual, expected)): same(label + '/' + str(i), x, y)
        elif isinstance(expected, bool): check(label, type(actual) is bool and actual == expected)
        elif isinstance(expected, float):
            check(label, type(actual) in (int, float) and math.isfinite(actual) and math.isclose(actual, expected, rel_tol=1e-7, abs_tol=1e-7))
        else: check(label, actual == expected)

    def retained(path):
        path = Path(path).resolve()
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def read(path): return load(retained(path))
    def f32(value): return struct.unpack('<f', struct.pack('<f', value))[0]

    def fx(f):
        room, eq, comp, rev = (f[key] for key in ('room', 'postRoomEq', 'compressor', 'reverb'))
        return ([room[k] for k in ('enabled', 'positionX', 'positionY', 'size', 'reflectionGain')] + [eq['enabled']] +
                [f32(row[k]) for row in eq['filters'] for k in ('freq', 'gain', 'q')] +
                [eq['lowShelf'][k] for k in ('freq', 'gain')] + [comp[k] for k in ('enabled', 'attack', 'ratio', 'threshold')] +
                [rev['enabled'], {'clean': 0, 'hall': 1, 'room': 2}[rev['type']]] +
                [f32(rev[k]) for k in ('preDelay', 'decay', 'dryWetRatio')])

    def effective_db(track, r):
        local = copy.deepcopy(([track['mainRef']] + track['groups'])[r]['database'])
        result = copy.deepcopy(track['mainRef']['database']) if r and not local['name'] else local
        if r and not local['name']:
            if local['languageOverride']:
                for key in ('languageOverride', 'phonesetOverride'): result[key] = local[key]
            if local['version'] != '-2': result['version'] = local['version']
        if result['version'] == '-2': result['version'] = '-1'
        return result

    def group_for(fixture, t, r):
        track = fixture['tracks'][t]
        if r == 0: return track['mainGroup']
        uuid = track['groups'][r - 1]['groupID']
        return next(group for group in fixture['library'] if group['uuid'] == uuid)

    try:
        raw = read(live / 'report.json')
        root_matrix = raw.get('matrix', 'types') == 'roots'
        if root_matrix: report['limits'] = ['All12 canonical roots with mixed15 types, not all180 pairs, aliases, invalid roots, setters/undo or temporary edits.']
        check('terminal and restored controller', raw['status'] == 'passed' and raw['restored'] is True and raw['pending_remote_completion'] is False)
        check('all controller checks', all(row['passed'] for row in raw['checks']))
        owner = read(raw['ownership']['path'])
        same('owner report digest', sha(Path(raw['ownership']['path'])), raw['ownership']['sha256'])
        same('process identity', raw['identity'], owner['after'])
        check('owned detached PID', raw['pid'] == owner['new_pid'] and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        source = read(raw['fixtures']['copy'])
        same('retained source bytes', sha(Path(raw['fixtures']['copy'])), owner['fixture']['sha256'])
        same('source unchanged', sha(Path(owner['fixture']['source'])), owner['fixture']['sha256'])
        baseline = Path(owner['fixture']['copy']).resolve()
        same('owned copy unchanged', sha(baseline), owner['fixture']['sha256'])
        variant_path = Path(raw['fixtures']['variant']).resolve()
        variant = read(variant_path)
        same('variant retained digest', sha(variant_path), raw['fixtures']['variant_sha256'])
        gate = read(BATCH / 'static-replay-v3/report.json')
        types = {row['name']: row['raw'] for row in gate['type_names']}
        roots = {'C': 0}
        root_entries = [{'raw': 0, 'name': 'C'}]
        if root_matrix:
            root_gate_path = Path(raw['root_evidence']['path'])
            root_gate = read(root_gate_path)
            same('root static evidence digest', sha(root_gate_path), raw['root_evidence']['sha256'])
            check('root static closed', root_gate['status'] == 'passed_static_root_initialization_and_mapping' and all(row['passed'] for row in root_gate['checks']))
            for row in root_gate['inputs']: same('root static input digest', sha(retained(row['path'])), row['sha256'])
            root_entries = root_gate['root_names']
            roots = {entry['name']: entry['raw'] for entry in root_entries}
            same('12 root enum values', sorted(roots.values()), list(range(12)))
        same('15 enums', sorted(types.values()), list(range(15)))
        restored = copy.deepcopy(variant)
        differences = []
        for i, group in enumerate(variant['library']):
            if group['musicalScale'] != source['library'][i]['musicalScale']: differences.append(i)
            restored['library'][i]['musicalScale'] = source['library'][i]['musicalScale']
        if root_matrix:
            for t, track in enumerate(variant['tracks']):
                same('main group root/type assignment', track['mainGroup']['musicalScale'],
                     {'type': gate['type_names'][(t + 4) % len(types)]['name'], 'root': root_entries[(t + 1) % len(roots)]['name']})
                restored['tracks'][t]['mainGroup']['musicalScale'] = source['tracks'][t]['mainGroup']['musicalScale']
        same('only scale keys differ in variant', restored, source)
        same('14 changed library groups', differences, list(range(1, 15)))
        same('15 canonical type values in fixture', [group['musicalScale'] for group in variant['library'][:15]],
             [{'type': row['name'], 'root': root_entries[i % len(roots)]['name']} for i, row in enumerate(gate['type_names'])])
        fixtures = {str(baseline): source, str(variant_path): variant}
        image = retained(ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        native = []
        observed_types = set()
        observed_roots = set()
        check('five native steps', len(raw['steps']) == 5)
        for index, step in enumerate(raw['steps']):
            request_path = retained(step['request'])
            same('request hash', sha(request_path), step['request_sha256'])
            query = load(request_path)
            same('read-only native action', query['action'], 'read')
            check('scale read requested', query['groupScaleRead'] is True)
            path = str(Path(query['expectedPath']).resolve())
            fixture = fixtures[path]
            target = retained(step['output'])
            same('output hash', sha(target), step['output_sha256'])
            same('request output target', str(Path(query['output']).resolve()), str(target))
            check('load/run/unload terminal', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and
                  step['driver_stdout'].endswith('unload terminal 1\n'))
            value = load(target)
            check('valid actual GUI snapshot', value['pid'] == raw['pid'] and value['snapshotValid'] is True and value['guiBefore'] == value['guiAfter'] != value['worker'])
            same('native setup/run/cleanup statuses', [value[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0])
            same('loaded evidence count', len(value['loadedByteChecks']), len(query['ranges']))
            for expected, observed in zip(query['ranges'], value['loadedByteChecks']):
                same('loaded byte label', observed['label'], expected['label'])
                expected_hex = image[expected['address'] - 0x140000000:expected['address'] - 0x140000000 + len(expected['hex']) // 2].hex()
                same('original file range', expected['hex'], expected_hex)
                same('loaded bytes', observed['actualHex'], expected_hex)
                check('loaded bytes match', observed['match'] is True)
            for key in ('tracks', 'history', 'current'): same('native read preserves ' + key, value['after'][key], value['before'][key])
            state = value['after']
            same('file track count', len(state['tracks']), len(fixture['tracks']))
            for t, actual in enumerate(state['tracks']):
                saved = fixture['tracks'][t]
                same('track identity', [actual['name'], actual['index']], [saved.get('name', ''), t])
                for key in ('gainDecibel', 'pan', 'mute', 'solo'): same('file mixer ' + key, actual['mixer'][key], saved['mixer'][key])
                same('full file FX', actual['mixer']['fxValues'], fx(saved['mixer']['fxParams']))
                same('file ref count', len(actual['refs']), len(saved['groups']) + 1)
                for r, ref in enumerate(actual['refs']):
                    group = group_for(fixture, t, r)
                    saved_ref = ([saved['mainRef']] + saved['groups'])[r]
                    scale = ref['musicalScaleRaw']
                    same('file/native musical scale', [scale['type'], scale['root']], [types[group['musicalScale']['type']], roots[group['musicalScale']['root']]])
                    observed_types.add(scale['type'])
                    observed_roots.add(scale['root'])
                    check('typed receivers', scale['model'] > 0 and scale['typed'] > 0)
                    same('file group name', ref['name'], group.get('name', ''))
                    if r: same('library group identity', ref['uuid'], group['uuid'])
                    same('reference offsets', [ref['offset'], ref['pitchOffset']], [saved_ref.get('blickOffset', 0), saved_ref.get('pitchOffset', 0)])
                    same('effective DB', ref['database'], effective_db(saved, r))
                    same('local DB', ref['localDatabase'], saved_ref['database'])
                    expected_notes = [{'pitch': n['pitch'], 'onset': n['onset'], 'duration': n['duration'], 'lyrics': n.get('lyrics', ''),
                                       'phonemes': n.get('phonemes', ''), 'detune': n.get('detune', 0),
                                       'language': n.get('attributes', {}).get('languageOverride', '')} for n in group['notes']]
                    same('full seven Note file fields', ref['notes'], expected_notes)
            native.append(value)
            report['native_steps'] += 1
        same('native nonzero type coverage', sorted(observed_types), list(range(15)))
        same('native root value coverage', sorted(observed_roots), list(range(len(roots))))
        report['observed_roots'] = sorted(observed_roots)
        for a, b in ((0, 1), (2, 3)):
            for key in ('tracks', 'history', 'current'): same('getter interval preserves ' + key, native[a]['after'][key], native[b]['after'][key])
        calls_path = retained(live / 'rpc.jsonl')
        calls = [json.loads(line) for line in calls_path.read_text(encoding='utf-8').splitlines()]
        same('RPC raw journal and report', calls, raw['calls'])
        active = source
        handles = {}
        per_case = [0, 0]
        opens = []
        for row in calls:
            request, response = row['request'], json.loads(row['response'])
            check('RPC envelope', row['http_status'] == 200 and response['id'] == request['id'] and 'error' not in response)
            result, method, params = response['result'], request['method'], request['params']
            if method == 'ui.open_project':
                check('no live handles across load', not handles)
                path = str(Path(params['path']).resolve())
                active = fixtures[path]
                opens.append(path)
            elif method == 'bridge.free':
                check('free only live handle', params['handle'] in handles)
                del handles[params['handle']]
            elif method == 'bridge.call':
                name, argv = params['method'], params['args']
                context = handles.get(params.get('handle'))
                expected = None
                if name == 'getProject': expected = ('project',)
                elif name == 'getNumTracks': same('official numTracks', result, len(active['tracks']))
                elif name == 'getNumNoteGroupsInLibrary': same('official numLibrary', result, len(active['library']))
                elif name == 'getNoteGroup': expected = ('group', active['library'][argv[0] - 1])
                elif name == 'getUUID': same('official group UUID', result, context[1]['uuid'])
                elif name == 'getTrack': expected = ('track', argv[0] - 1)
                elif name == 'getGroupReference': expected = ('reference', context[1], argv[0] - 1)
                elif name == 'getTarget': expected = ('group', group_for(active, context[1], context[2]))
                elif name == 'getScale':
                    check('group receiver', context[0] == 'group')
                    same('official vs independent file musicalScale', result, context[1]['musicalScale'])
                    report['scale_reads'] += 1
                    per_case[0 if active is source else 1] += 1
                else: raise AssertionError('unexpected bridge method ' + name)
                if expected:
                    handle = result['__handle__']
                    check('new owned handle', handle not in handles)
                    handles[handle] = expected
            else: check('only expected bookkeeping RPC', method in ('sv_get_project_info', 'session.status', 'session.finish'))
        check('all acquired handles freed', not handles)
        same('variant and restoration loads', opens, [str(variant_path), str(baseline)])
        same('70 getter reads per case', per_case, [70, 70])
        same('controller count reconciliation', raw['counts'], {'scale_reads': report['scale_reads'], 'native_steps': report['native_steps']})
        same('final session inactive', json.loads(calls[-1]['response'])['result']['active'], False)
        report['status'] = 'passed_raw_scale_reads_and_restoration'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({key: report[key] for key in ('status', 'checks', 'scale_reads', 'native_steps')}))


if __name__ == '__main__': main()
