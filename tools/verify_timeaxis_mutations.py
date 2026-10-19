"""Independent raw TimeAxis replay, build provenance and source snapshots.

No host mutation, deployment or instrumentation. --snapshot-build only retains
the current source inputs and build outputs; it does not itself prove a build.
"""
import argparse
import copy
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil

import pefile
from audit_c_abi_ida import without_comments
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/timeaxis-crud-v1'


def wanted_data(time):
    meters, position = [], 0
    prior = {'index': 0, 'numerator': 4, 'denominator': 4}
    for mark in time['meter']:
        beat, remainder = divmod(4 * 705600000, prior['denominator'])
        if remainder:
            raise ValueError('Replay does not claim nonintegral denominator coverage')
        position += (mark['index'] - prior['index']) * prior['numerator'] * beat
        meters.append({**mark, 'positionBlick': str(position)})
        prior = mark
    return {'tempo': [{**m, 'position': str(m['position'])} for m in time['tempo']], 'meter': meters}


def official_data(time):
    seconds, previous, tempos = Fraction(str(time.get('startTimeSeconds', 0))), None, []
    for mark in time['tempo']:
        if previous:
            seconds += Fraction((mark['position'] - previous['position']) * 60, 705600000) / Fraction(str(previous['bpm']))
        tempos.append({**mark, 'positionSeconds': float(seconds)})
        previous = mark
    return {'getAllTempoMarks': tempos, 'getAllMeasureMarks': [
        {'position': m['index'], 'numerator': m['numerator'], 'denominator': m['denominator'], 'positionBlick': int(m['positionBlick'])}
        for m in wanted_data(time)['meter']]}


def build_snapshot(out):
    files = list((ROOT / 'sdk/backend/live').glob('*.c')) + list((ROOT / 'sdk/backend/live').glob('*.cpp')) + list((ROOT / 'sdk/backend/live').glob('*.h'))
    files += list((ROOT / 'sdk/include').glob('*.h')) + list((ROOT / 'sdk/core').glob('*.[ch]'))
    files += [ROOT / p for p in ('sdk/third_party/yyjson/yyjson.c', 'sdk/third_party/yyjson/yyjson.h', 'sdk/build_sdk.bat', 'adapter/build.bat', 'adapter/dwmapi.def', 'adapter/src/main.c')]
    manifest = []
    for source in sorted(set(files)):
        relative = source.relative_to(ROOT)
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        manifest.append({'path': relative.as_posix(), 'sha256': reads.sha(target)})
    outputs = [{'path': p, 'sha256': reads.sha(ROOT / p)} for p in ('adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/sv_mock.dll')]
    (out / 'manifest.json').write_text(json.dumps({'sources': manifest, 'outputs': outputs}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'sources': len(manifest), 'outputs': len(outputs)}))


def final_snapshot(out):
    build_snapshot(out)
    manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    for rel in ('docs/C_ABI_REVALIDATION.md', 'docs/REVALIDATION.md', 'docs/SESSION_STATE.md',
                'sdk/tests/run_native_regressions.py', 'sdk/tests/test_note_numeric_setters.c', 'sdk/backend/live/AGENTS.md',
                'tools/probe_timeaxis_mutations.py', 'tools/verify_timeaxis_mutations.py', 'tools/annotate_timeaxis_mutations_ida.py'):
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
        manifest['sources'].append({'path': rel, 'sha256': reads.sha(target)})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    owned = json.loads((BATCH / 'deployment-v1/report.json').read_text(encoding='utf-8'))
    report = {'status': 'incomplete', 'goal_complete': False, 'checks': [], 'evidence': []}
    def check(label, passed):
        report['checks'].append({'path': label, 'passed': bool(passed)})
    for rel in ('verification-live-v1/report.json', 'verification-extension-v2/report.json', 'verification-v1/report.json'):
        path = BATCH / rel
        data = json.loads(path.read_text(encoding='utf-8'))
        check(rel + ' passed', data['status'] == 'passed' and all(c['passed'] for c in data['checks']))
        report['evidence'].append({'path': str(path), 'sha256': reads.sha(path)})
    report['identity'] = snapshot()
    check('current owned identity', report['identity'] == owned['after'])
    check('source/copy hashes', reads.sha(reads.FIXTURE) == owned['fixture']['sha256'] == reads.sha(Path(owned['fixture']['copy'])))
    check('DLL disk hashes', reads.sha(ROOT / 'adapter/dwmapi.dll') == owned['installed_after_sha256'] == reads.sha(Path(owned['after']['path']).with_name('dwmapi.dll')))
    built = json.loads((BATCH / 'built-sources-v1/manifest.json').read_text(encoding='utf-8'))
    for item in built['sources']:
        before, now = BATCH / 'built-sources-v1' / item['path'], ROOT / item['path']
        def characters(text):
            return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S', without_comments(text))
        check('same noncomment code/literals ' + item['path'], reads.sha(before) == item['sha256'] and characters(before.read_text(encoding='utf-8-sig')) == characters(now.read_text(encoding='utf-8-sig')))
    for item in built['outputs']:
        check('built artifact unchanged ' + item['path'], reads.sha(ROOT / item['path']) == item['sha256'])
    cp = json.loads((BATCH / 'ida-checkpoint-v1.json').read_text(encoding='utf-8'))
    check('saved IDA unchanged', reads.sha(Path(cp['idb_path'])) == cp['idb_sha256'] and cp['readback_count'] == 18)
    header = without_comments((ROOT / 'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))
    public = set(re.findall(r'\b(sv_\w+)\s*\([^;{}]*\)\s*;', header, re.S))
    exports = {s.name.decode() for s in pefile.PE(str(ROOT / 'adapter/dwmapi.dll')).DIRECTORY_ENTRY_EXPORT.symbols if s.name}
    report['missing_public_exports_lexical'] = sorted(public - exports)
    check('only two missing public exports', public - exports == {'sv_track_add_main_group_ref', 'sv_track_create'})
    for row in manifest['sources']:
        check('final source snapshot ' + row['path'], reads.sha(out / row['path']) == row['sha256'] == reads.sha(ROOT / row['path']))
    report['status'] = 'passed' if all(c['passed'] for c in report['checks']) else 'failed'
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'sources': len(manifest['sources']), 'missing': report['missing_public_exports_lexical']}))
    return report['status'] != 'passed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--snapshot-build', action='store_true')
    parser.add_argument('--snapshot-final', action='store_true')
    parser.add_argument('--live', type=Path)
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--content', type=Path)
    parser.add_argument('--historical', action='store_true', help='Replay retained capture identity/artifacts; compare only current TimeAxis consumers, not unrelated domains or the current process')
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):
        raise SystemExit('Use NEW output below timeaxis batch')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    if args.snapshot_final:
        return final_snapshot(out)
    if args.snapshot_build:
        build_snapshot(out)
        return 0
    if not args.live:
        raise SystemExit('--live required for replay')
    report = {'status': 'incomplete', 'checks': [], 'artifacts': [], 'counts': {'writes': 0, 'noops': 0, 'rejections': 0, 'history': 0, 'C_reads': 0, 'events': 0, 'official_values': 0}}

    def check(label, value):
        report['checks'].append({'path': label, 'passed': bool(value)})

    def load(path):
        path = Path(path).resolve()
        report['artifacts'].append({'path': str(path), 'sha256': reads.sha(path)})
        return json.loads(path.read_bytes().rstrip(b'\0'))

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    try:
        live = load(args.live / 'report.json')
        source = load(reads.FIXTURE)
        baseline, current = source['time'], copy.deepcopy(source['time'])
        check('terminal live', live['status'] == 'passed' and all(c['passed'] for c in live['checks']) and live['messages'] == [])
        check('independent initial file', live['baseline'] == baseline)
        owned = load(live['ownership'])
        check('ownership', owned['status'] == 'deployed_and_open_readback_passed' and owned['after'] == live['before'] == live['after']
              and (args.historical or owned['after'] == snapshot())
              and owned['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('source/copy unchanged', reads.sha(reads.FIXTURE) == live['source_sha256'] == reads.sha(Path(owned['fixture']['copy'])))
        check('captured DLL identity', live['adapter_sha256'] == owned['installed_after_sha256'])
        if not args.historical:
            check('current DLL identity', reads.sha(ROOT / 'adapter/dwmapi.dll') == live['adapter_sha256'] == reads.sha(Path(owned['after']['path']).with_name('dwmapi.dll')))
        exports = {s.name.decode() for s in pefile.PE(str(ROOT / 'adapter/dwmapi.dll')).DIRECTORY_ENTRY_EXPORT.symbols if s.name}
        check('four exports', {'sv_timeaxis_add_tempo_mark', 'sv_timeaxis_remove_tempo_mark', 'sv_timeaxis_add_meter_mark', 'sv_timeaxis_remove_meter_mark'} <= exports)
        for entry in owned['build_logs']:
            path = Path(entry['path'])
            check('build log unchanged ' + path.name, reads.sha(path) == entry['sha256'])
            check('build success ' + path.name, ('SDK Build SUCCESS:' if path.name.startswith('sdk') else 'Build SUCCESS:') in path.read_text(encoding='utf-8', errors='replace'))
        raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        for key, item in live['static_evidence'].items():
            e = load(item['path'])
            check('static hash ' + key, reads.sha(Path(item['path'])) == item['sha256'])
            check('static complete bytes ' + key, e['bytes_hex'] == raw[int(e['va'], 16) - 0x140000000:int(e['end_va'], 16) - 0x140000000].hex())
        history, cursor, calls_cursor, identity = [], 0, 0, None
        coverage = {'changed': set(), 'duplicate': set(), 'absent': set(), 'index0': set(), 'rejected': set(), 'explicit': set()}

        def official_calls(rows, time):
            expected = official_data(time)
            for item in rows:
                check('raw RPC success ' + str(item['request']['id']), item.get('http_status') == 200 and 'failure' not in item)
                frame = json.loads(item['response'])
                check('raw RPC id ' + str(item['request']['id']), frame['id'] == item['request']['id'] and 'error' not in frame)
                method = item['request']['params'].get('method')
                if item['request']['method'] == 'bridge.call' and method in expected:
                    values = frame['result']
                    check('raw official count ' + str(item['request']['id']), len(values) == len(expected[method]))
                    for i, (value, target) in enumerate(zip(values, expected[method])):
                        for k, v in target.items():
                            report['counts']['official_values'] += 1
                            check(f'raw official {item["request"]["id"]}/{i}/{k}', abs(value[k] - v) < 1e-8 if k == 'positionSeconds' else value[k] == v)

        def state(label, value, time):
            check(label + ' GUI', value['tid'] in live['gui'])
            check(label + ' data', value['data'] == wanted_data(time))
            report['counts']['C_reads'] += 2 + len(value['data']['tempo']) + len(value['data']['meter'])

        for i, row in enumerate(live['steps']):
            req, events = row['request'], row['events']
            label, action = f'step{i}:{req["label"]}', req['action']
            check(label + ' RPC sequence', calls_cursor <= row['calls_before'] <= len(live['calls']))
            official_calls(live['calls'][calls_cursor:row['calls_before']], current)
            calls_cursor = row['calls_before']
            state(label + ' before', row['before'], current)
            pair = [row['before'][k] for k in ('project', 'axis')]
            if identity is None:
                identity = pair
            check(label + ' stable owners', identity == pair == [row['after'][k] for k in ('project', 'axis')])
            check(label + ' worker/GUI', row['worker'] not in live['gui'] and row['dropped'] == 0 and all(e['tid'] in live['gui'] for e in events if not e['kind'].startswith('C.')))
            report['counts']['events'] += len(events)
            if action == 'set':
                kind = req['kind']
                domain, field = ('tempo', 'position') if kind.endswith('Tempo') else ('meter', 'index')
                error = -2 if req.get('receiver') == 'null' else -3 if req.get('receiver') == 'wrong' else None
                if error is None and (kind == 'addTempo' and (req.get('nonfinite') or req['bpm'] <= 0) or
                                      kind == 'addMeter' and (req['index'] < 0 or req['numerator'] <= 0 or req['denominator'] <= 0) or kind == 'removeMeter' and req['index'] < 0):
                    error = -3
                check(label + ' status', row['status'] == (error or 0))
                if error:
                    report['counts']['rejections'] += 1
                    coverage['rejected'].add(kind)
                    check(label + ' rejected without effects', row['before'] == row['after'] and all(e['kind'] == 'cast' for e in events))
                else:
                    position = int(req[field])
                    wanted = copy.deepcopy(current)
                    existing = next((m for m in current[domain] if m[field] == position), None)
                    adding = kind.startswith('add')
                    if adding and existing is None:
                        mark = {'position': position, 'bpm': req['bpm']} if domain == 'tempo' else {k: req[k] for k in ('index', 'numerator', 'denominator')}
                        wanted[domain].append(mark)
                        wanted[domain].sort(key=lambda m: m[field])
                    elif not adding and existing:
                        wanted[domain] = [m for m in current[domain] if m[field] != position]
                    changed = wanted != current
                    old = copy.deepcopy(current)
                    if changed:
                        report['counts']['writes'] += 1
                        coverage['changed'].add(kind)
                        history = history[:cursor] + [(old, wanted)]
                        cursor += 1
                        current = wanted
                    else:
                        report['counts']['noops'] += 1
                        coverage['duplicate' if adding else 'absent'].add(kind)
                        check(label + ' no history action', row['before']['history']['index'] == row['after']['history']['index'])
                    enter = [e for e in events if e['kind'] == kind + '.enter']
                    leave = [e for e in events if e['kind'] == kind + '.leave']
                    check(label + ' one official BODY', len(enter) == len(leave) == 1)
                    if enter:
                        values = [e['value'] for e in enter[0]['values']]
                        expected_args = [str(position), req['bpm']] if kind == 'addTempo' else [str(position)] if domain == 'tempo' else [position, req['numerator'], req['denominator']] if adding else [position]
                        tags = ['0x1415c39b0', '0x1415c1000'] if kind == 'addTempo' else ['0x1415c39b0'] if domain == 'tempo' else ['0x1415c0f80'] * len(expected_args)
                        check(label + ' typed args', enter[0]['argc'] == len(expected_args) and values == expected_args and [v['tag'] for v in enter[0]['values']] == tags)
                    if leave:
                        check(label + ' owned result', leave[0]['tag'] == ('0x1415c0cc0' if adding else '0x1415c3930') and (adding or leave[0]['value'] == int(bool(existing))))
                    check(label + ' undo boundary', sum(e['kind'] == 'newUndo.enter' for e in events) == 1)
                    explicit = row['before']['session']['active']
                    if explicit:
                        coverage['explicit'].add(kind)
                    check(label + ' session ownership', row['after']['session']['active'] == explicit and sum(e['kind'] == 'finish.enter' for e in events) == int(not explicit))
                    cores = [e for e in events if e['kind'] == domain + ('Insert.enter' if adding else 'Remove.enter') and e['receiver'] == identity[1]]
                    check(label + ' one core/receiver/undo', len(cores) == 1 and cores[0]['receiver'] == identity[1] and cores[0]['undo'] == 1)
                    if cores:
                        actual = cores[0]['value']
                        if adding:
                            descriptor = {'blick': str(position), 'bpm': req['bpm'], 'seconds': 0} if domain == 'tempo' else {
                                'measure': position, 'numerator': req['numerator'], 'denominator': req['denominator'], 'blick': '0'}
                            check(label + ' exact descriptor fields', actual == descriptor)
                        else:
                            scalar = int(actual, 16) if domain == 'tempo' else actual
                            if domain == 'tempo' and scalar >= 1 << 63:
                                scalar -= 1 << 64
                            check(label + ' exact removal key', scalar == position)
                    if adding:
                        returned = [e['value'] for e in events if e['kind'] == domain + 'Insert.leave' and e['receiver'] == identity[1]]
                        index = next(j for j, m in enumerate(wanted[domain]) if m[field] == position) if changed else -1
                        check(label + ' insert index/-1', returned == [index])
                        check(label + ' update iff index0', sum(e['kind'] == domain + 'Update.enter' and e['receiver'] == identity[1] for e in events) == int(index == 0))
                        if index == 0:
                            coverage['index0'].add(kind)
                    table = '0x14159d6a8' if domain == 'tempo' else '0x14159d6c0'
                    posts = [e for e in events if e['kind'] == 'post.enter' and e['table'] == table and e['receiver'] == identity[1]]
                    dispatch = [e for e in events if e['kind'] == 'notify.enter' and e['table'] == table]
                    check(label + ' native notification iff change', bool(posts) == bool(dispatch) == changed)
                    check(label + ' actual source', all(e['receiver'] == identity[1] for e in posts))
            elif action in ('undo', 'redo'):
                report['counts']['history'] += 1
                if action == 'undo':
                    check(label + ' undo exists', cursor > 0)
                    cursor -= 1
                    current = copy.deepcopy(history[cursor][0])
                else:
                    check(label + ' redo exists', cursor < len(history))
                    current = copy.deepcopy(history[cursor][1])
                    cursor += 1
                check(label + ' applied', row['status'] is True)
            elif action in ('begin', 'finish', 'end'):
                check(label + ' session result', row['status'] == 0)
            state(label + ' after', row['after'], current)
        # Remaining RPCs contain handle releases and the internal restore.
        for item in live['calls'][calls_cursor:]:
            check('final raw RPC ' + str(item['request']['id']), item.get('http_status') == 200 and 'error' not in json.loads(item['response']))
        check('four changed/rejected paths', coverage['changed'] == coverage['rejected'] == {'addTempo', 'removeTempo', 'addMeter', 'removeMeter'})
        check('both duplicate/absent paths', coverage['duplicate'] == {'addTempo', 'addMeter'} and coverage['absent'] == {'removeTempo', 'removeMeter'})
        check('negative tempo index0 covered', 'addTempo' in coverage['index0'])
        if live.get('extension'):
            check('meter index0 covered', 'addMeter' in coverage['index0'])
            labels = [row['request']['label'] for row in live['steps']]
            check('explicit two-operation history covered', all('two-op history' + str(i) in labels for i in range(6)))
            check('both origin reinsertion histories covered', all('origin-cycle:' + domain + ' history3' in labels for domain in ('tempo', 'meter')))
        check('explicit sessions covered', {'addTempo', 'removeMeter'} <= coverage['explicit'])
        report['coverage'] = {k: sorted(v) for k, v in coverage.items()}
        previous = (BATCH / 'before-v1/sdk/backend/live/sv_layout.h')
        if not previous.exists():
            previous = BATCH / 'before-v1/sv_layout.h'
        def macros(text):
            return {m[1]: m[2].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(text), re.M)}
        old, new = macros(previous.read_text(encoding='utf-8')), macros((ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        relevant = {k: v for k, v in old.items() if k.startswith(('SV_TA_', 'SV_TIMEAXIS_', 'SV_VA_TIMEAXIS_')) or k == 'SV_TD_TIMEAXIS'} if args.historical else old
        check('relevant old macro values preserved', all(new.get(k) == v for k, v in relevant.items()))
        if not args.historical:
            check('only three added layout macros', set(new) - set(old) == {'SV_VA_TIMEAXIS_ADD_METER', 'SV_VA_TIMEAXIS_REMOVE_METER', 'SV_TIMEAXIS_MUTATION_ACCESS_BYTES'})
        built = load(BATCH / 'built-sources-v1/manifest.json')
        for item in built['sources']:
            # Comments added after live do not change executable tokens.
            before, now = BATCH / 'built-sources-v1' / item['path'], ROOT / item['path']
            check('build source snapshot ' + item['path'], reads.sha(before) == item['sha256'])
            def noncomment_chars(text):
                # Retain complete string/character literals, including whitespace.
                return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S', without_comments(text))
            if not args.historical:
                check('build source noncomment characters/literals ' + item['path'], noncomment_chars(before.read_text(encoding='utf-8-sig')) == noncomment_chars(now.read_text(encoding='utf-8-sig')))
        if args.historical:
            from verify_track_removal_native import function_tokens
            old_root = BATCH / 'built-sources-v1'
            for path, names in {
                'sdk/backend/live/sv_live.c': ('sv_timeaxis_add_tempo_mark', 'sv_timeaxis_remove_tempo_mark', 'sv_timeaxis_add_meter_mark', 'sv_timeaxis_remove_meter_mark'),
                'sdk/backend/live/sv_access.c': ('timeaxis_read_main', 'timeaxis_read', 'sv_timeaxis_get_tempo_count', 'sv_timeaxis_get_meter_count', 'sv_timeaxis_get_tempo', 'sv_timeaxis_get_meter'),
            }.items():
                for name in names:
                    check('current consumer tokens ' + name, function_tokens(old_root / path, name) == function_tokens(ROOT / path, name))
            old_table = (old_root / 'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
            now_table = (ROOT / 'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
            for name, argc in (('addTempoMark', 2), ('removeTempoMark', 1), ('addMeasureMark', 3), ('removeMeasureMark', 1)):
                prefix = r'\{\s*"TimeAxis\.' + name + r'",\s*(0x[0-9a-f]+)ULL,\s*'
                before = re.search(prefix + r'(\d+),\s*NULL\s*\}', old_table, re.I)
                now = re.search(prefix + r'(\d+),\s*(\d+),\s*NULL\s*\}', now_table, re.I)
                check('equivalent catalogue ' + name, before and now and int(before[1], 16) == int(now[1], 16) and int(before[2]) == int(now[2]) == int(now[3]) == argc)
            report['applicability'] = {'scope': 'Unchanged TimeAxis wrappers/readers, relevant layout and equivalent catalogue; shared owner final-mark guard and present build require separate current live acceptance.',
                                       'current_sources': {p: reads.sha(ROOT / p) for p in ('sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_access.c', 'sdk/backend/live/sv_scalar_setters.cpp', 'sdk/backend/live/sv_layout.h')}}
        else:
            for item in built['outputs']:
                check('build output unchanged ' + item['path'], reads.sha(ROOT / item['path']) == item['sha256'])
        if args.content:
            content = load(args.content / 'report.json')
            check('restored content terminal', content['status'] == 'passed' and all(c['passed'] for c in content['checks']))
            frames_path = args.content / 'rpc.jsonl'
            report['artifacts'].append({'path': str(frames_path.resolve()), 'sha256': reads.sha(frames_path)})
            frames = [json.loads(line) for line in frames_path.read_text(encoding='utf-8').splitlines()]
            class Replay(reads.Audit):
                def __init__(self):
                    self.report = {'checks': []}
                    self.index = 0
                    self.require_adapter_match = True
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
                reads.FIXTURE = Path(content['fixture']['path'])
                reads.snapshot = lambda: content['before']
                replay = Replay()
                replay.run(True)
                report['checks'].extend({**c, 'path': 'content.' + c['path']} for c in replay.report['checks'])
                check('all raw content replayed', replay.index == len(frames) == content['calls'])
            finally:
                reads.FIXTURE, reads.snapshot = original_fixture, original_snapshot
        if args.checkpoint:
            checkpoint = load(args.checkpoint)
            check('saved IDA checkpoint', checkpoint['status'] == 'saved_and_readback_passed' and checkpoint['idb_sha256'] == reads.sha(Path(checkpoint['idb_path'])))
            check('18 saved comments/notes hash', checkpoint['readback_count'] == 18 and reads.sha(Path(checkpoint['notes_path'])) == checkpoint['notes_sha256'])
        report['status'] = 'passed' if all(c['passed'] for c in report['checks']) else 'failed'
    finally:
        save()
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
