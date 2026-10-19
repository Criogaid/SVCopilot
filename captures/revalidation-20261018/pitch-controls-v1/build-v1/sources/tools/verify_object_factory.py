"""Replay official factory/attachment observations against independent SVP data.

No host mutation or instrumentation. Validate native byte provenance, raw C
snapshots, factory ownership/disposal and index/holder transfer separately.
"""
import argparse
import json
from pathlib import Path
import re

from audit_c_abi_ida import without_comments
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--content', type=Path)
    parser.add_argument('--sources', type=Path, help='Final snapshot directory; verify archived and current files')
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):
        raise SystemExit('Use NEW output below creation batch')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'artifacts': [], 'counts': {'steps': 0, 'C_track_snapshots': 0, 'C_ref_snapshots': 0, 'events': 0}}

    def check(label, value):
        report['checks'].append({'path': label, 'passed': bool(value)})

    def load(path):
        path = Path(path).resolve()
        report['artifacts'].append({'path': str(path), 'sha256': reads.sha(path)})
        return json.loads(path.read_bytes().rstrip(b'\0'))

    def save():
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    try:
        live = load(args.live / 'report.json')
        source = load(ROOT / 'Synthesizer V Studio 2 Pro - Sample Project.svp')
        check('strict-before-all sample insertion scope', bool(source['tracks'][0]['groups']) and
              all(r['blickAbsoluteBegin'] > 0 for r in source['tracks'][0]['groups']))
        ref_index = 1  # main is embedded0; new range begin0 precedes all extras.
        owned = load(live['ownership'])
        check('terminal probe passed', live['status'] == 'passed' and all(c['passed'] for c in live['checks']) and live['messages'] == [])
        check('current owner', owned['after'] == live['before'] == live['after'] == snapshot() and owned['new_pid'] == live['before']['pid'] and owned['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('ownership hash', reads.sha(Path(live['ownership'])) == live['ownership_sha256'])
        check('source/copy exact', reads.sha(reads.FIXTURE) == owned['fixture']['sha256'] == reads.sha(Path(owned['fixture']['copy'])))
        check('adapter hashes', reads.sha(ROOT / 'adapter/dwmapi.dll') == owned['installed_after_sha256'] == reads.sha(Path(owned['after']['path']).with_name('dwmapi.dll')))
        raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('fixed input', reads.sha(ROOT / 'captures/synthv-unpacked-fixed.exe') == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for key, item in live['static_evidence'].items():
            e = load(item['path'])
            check('static hash ' + key, reads.sha(Path(item['path'])) == item['sha256'])
            check('static complete bytes ' + key, e['bytes_hex'] == raw[int(e['va'], 16) - 0x140000000:int(e['end_va'], 16) - 0x140000000].hex())

        def state(label, value, mode):
            check(label + ' GUI', value['tid'] in live['gui'])
            count = len(source['tracks']) + int(mode == 'track-added')
            check(label + ' count', len(value['tracks']) == count)
            for i, (actual, target) in enumerate(zip(value['tracks'], source['tracks'])):
                prefix = label + f'/track{i}'
                report['counts']['C_track_snapshots'] += 1
                check(prefix + ' index/name/parent', actual['index'] == i and actual['name'] == target.get('name', '') and actual['parent'] == value['project'])
                check(prefix + ' main ownership/file UUID', actual['mainParent'] == actual['raw'] and actual['mainUUID'] == target['mainGroup']['uuid'] and actual['mainNotes'] == len(target['mainGroup']['notes']))
                expected = [{'uuid': target['mainGroup']['uuid'], 'time': str(target['mainRef'].get('blickOffset', 0)), 'pitch': target['mainRef'].get('pitchOffset', 0)}]
                expected += [{'uuid': r['groupID'], 'time': str(r.get('blickOffset', 0)), 'pitch': r.get('pitchOffset', 0)} for r in target['groups']]
                if mode == 'ref-added' and i == 0:
                    expected.insert(ref_index, {'uuid': source['library'][0]['uuid'], 'time': '0', 'pitch': 0})
                check(prefix + ' ref count', actual['groups'] == len(expected))
                if 'refs' in actual:
                    check(prefix + ' C ref projection count', len(actual['refs']) == len(expected))
                    for j, (ref, wanted) in enumerate(zip(actual['refs'], expected)):
                        report['counts']['C_ref_snapshots'] += 1
                        check(prefix + f'/ref{j}', {k: ref[k] for k in ('uuid', 'time', 'pitch')} == wanted)
                    check(prefix + ' unique ref addresses', len({r['raw'] for r in actual['refs']}) == len(actual['refs']))
            if mode == 'track-added' and len(value['tracks']) == count:
                added = value['tracks'][-1]
                check(label + ' requested new track', [added['name'], added['index'], added['groups'], added['mainNotes']] == ['ABI factory reference 🎵', len(source['tracks']), 1, 0])
                check(label + ' new ownership', added['parent'] == value['project'] and added['mainParent'] == added['raw'])
                check(label + ' generated UUID scope', bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', added['mainUUID'])) and added['mainUUID'] not in {t['mainGroup']['uuid'] for t in source['tracks']})

        current = 'baseline'
        for i, row in enumerate(live['steps']):
            req, events = row['request'], row['events']
            label = f'step{i}:{req["label"]}'
            report['counts']['steps'] += 1
            report['counts']['events'] += len(events)
            check(label + ' worker/native GUI', row['worker'] not in live['gui'] and row['dropped'] == 0 and all(e['tid'] in live['gui'] for e in events))
            state(label + ' before', row['before'], current)
            if live.get('attachment', False):
                if req['action'] == 'eval':
                    current = 'ref-added' if req['label'].startswith('ref ') else 'track-added'
                elif req['action'] == 'undo':
                    current = 'baseline'
                elif req['action'] == 'redo':
                    current = 'ref-added' if req['label'].startswith('ref ') else 'track-added'
                check(label + ' state marker', row['expected_state'] == current if 'expected_state' in row else current == 'baseline')
                # Frida bool NativeFunction results serialize as JSON integer1
                # on this runtime; retain raw value and compare its C meaning.
                check(label + ' C result', row['status'] == 1 if req['action'] in ('undo', 'redo') else row['status'] == 0)
            else:
                check(label + ' C result', row['status'] == (-99 if req['label'] == 'reject-main-target' else 0))
                check(label + ' no successful attachment', not any(e['kind'] in ('addRefCore.enter', 'addTrackCore.enter') for e in events))
            state(label + ' after', row['after'], current)

        if not live.get('attachment', False):
            check('five factory scenarios', [c['label'] for c in live['cases']] == ['track-one', 'track-two', 'ref-default', 'ref-library', 'reject-main-target'])
            for case in live['cases']:
                matching = [s for s in live['steps'] if s['request']['label'] in (case['label'], case['label'] + ' end')]
                events = [e for s in matching for e in s['events']]
                made = [e for e in events if e['kind'] in ('track.constructed', 'refCtor.constructed', 'defaultRefCtor.constructed')]
                check(case['label'] + ' one construction', len(made) == 1 and made[0]['raw'] == made[0]['returned'] == case['raw'])
                creations = [e for e in events if e['kind'] == 'create.enter']
                check(case['label'] + ' argc', [e['argc'] for e in creations] == [1 if case['label'] in ('track-one', 'ref-default') else 2])
                output = [e for e in events if e['kind'] == 'create.leave']
                factory = [e for e in events if e['kind'] == 'factory.leave']
                check(case['label'] + ' owning wrapper', len(output) == len(factory) == 1 and output[0]['tag'] == '0x1415c38b0' and output[0]['wrapper'] == factory[0]['wrapper'] != '0x0')
                handles = [e for e in events if e['kind'] == 'handle.constructed']
                check(case['label'] + ' native handle ctor', len(handles) == 1 and handles[0]['rawInCell'] == case['raw'] and handles[0]['handle'] == handles[0]['returned'] and [handles[0]['strong'], handles[0]['weakOwnerStrong']] == [2, 1])
                relevant = [e['kind'] for e in events if e.get('raw') == case['raw'] and e['kind'] in ('handle.release.enter', 'model.delete.enter', 'model.delete.leave', 'handle.release.leave')]
                check(case['label'] + ' disposal order', relevant == ['handle.release.enter', 'model.delete.enter', 'model.delete.leave', 'handle.release.leave'])
                deletes = [e for e in events if e['kind'] == 'model.delete.enter' and e['raw'] == case['raw']]
                check(case['label'] + ' deleting dtor flags', len(deletes) == 1 and deletes[0]['flags'] == 1)
                if case['type'] == 'Track':
                    check(case['label'] + ' detached defaults', [made[0]['name'], made[0]['groups'], made[0]['index'], made[0]['parent']] == ['', 1, -1, '0x0'])
                elif case['label'] == 'ref-default':
                    check('default ref no target', made[0]['target'] == made[0]['parent'] == '0x0')
                else:
                    check(case['label'] + ' bound target', made[0]['target'] == made[0]['argumentTarget'] != '0x0' and made[0]['parent'] == '0x0')
        else:
            check('both successful domains', [c['label'] for c in live['cases']] == ['ref-attachment', 'track-attachment'])
            for case in live['cases']:
                domain = case['label'].split('-')[0]
                steps = [s for s in live['steps'] if s['request']['label'].startswith(domain + ' ')]
                check(domain + ' six actions', [s['request']['action'] for s in steps] == ['boundary', 'eval', 'end', 'undo', 'redo', 'undo'])
                row, end = steps[1], steps[2]
                key = 'addRefCore' if domain == 'ref' else 'addTrackCore'
                receiver = row['before']['tracks'][0]['raw'] if domain == 'ref' else row['before']['project']
                enters = [e for e in row['events'] if e['kind'] == key + '.enter' and e['receiver'] == receiver]
                leaves = [e for e in row['events'] if e['kind'] == key + '.leave' and e['receiver'] == receiver]
                index = ref_index if domain == 'ref' else len(source['tracks'])
                check(domain + ' consumed holder/core index', len(enters) == len(leaves) == 1 and enters[0]['object'] == case['raw'] and enters[0]['insertion'] == (0 if domain == 'ref' else -1) and enters[0]['undo'] == 1 and leaves[0]['holder'] == '0x0' and leaves[0]['value'] == index)
                bodies = [e for e in row['events'] if e['kind'] == ('addRefBody.leave' if domain == 'ref' else 'addTrackBody.leave')]
                check(domain + ' Lua base1 result', len(bodies) == 1 and bodies[0]['tag'] == '0x1415c0f80' and bodies[0]['value'] == index + 1 == case['official_index'])
                check(domain + ' retained by model after env', not any(e['kind'] == 'model.delete.enter' and e['raw'] == case['raw'] for e in end['events']))
                first_undo = steps[3]
                check(domain + ' original destroyed on undo', sum(e['kind'] == 'model.delete.enter' and e['raw'] == case['raw'] for e in first_undo['events']) == 1)

        manifest = load(BATCH / 'before-v1/manifest.json')
        added_macros = {
            'SV_VA_REF_SORTED_INSERT': '0x1407742F0ULL',
            'SV_VA_REF_INSERTION_SEARCH': '0x140C08320ULL',
            'SV_VA_REF_TIME_COMPARE': '0x140767770ULL',
            'SV_VA_REF_RANGE_BEGIN': '0x140C0C770ULL',
            'SV_VA_REF_RANGE_DURATION': '0x140C0C710ULL',
            'SV_VA_REF_EFFECTIVE_END': '0x140C0A8A0ULL',
        }
        for item in manifest:
            if Path(item['path']).suffix not in ('.c', '.cpp', '.h'):
                continue
            before, now = BATCH / 'before-v1' / item['path'], ROOT / item['path']
            def chars(text):
                return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S', without_comments(text))
            before_text, now_text = before.read_text(encoding='utf-8-sig'), now.read_text(encoding='utf-8-sig')
            if now.name == 'sv_layout.h':
                def macros(text):
                    return {m[1]: m[2].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(text), re.M)}
                old, new = macros(before_text), macros(now_text)
                check('original layout macro values preserved', all(new.get(k) == v for k, v in old.items()))
                check('six static-evidence macro additions', {k: v for k, v in new.items() if k not in old} == added_macros)
                now_text = '\n'.join(line for line in now_text.splitlines() if not any(re.match(r'^#define[ \t]+' + k + r'\b', line) for k in added_macros))
            check('unchanged noncomment code ' + item['path'], reads.sha(before) == item['sha256'] and chars(before_text) == chars(now_text))
        if args.content:
            content = load(args.content / 'report.json')
            check('full restored sample', content['status'] == 'passed' and all(c['passed'] for c in content['checks']) and content['before'] == content['after'] == live['after'])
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
            cp = load(args.checkpoint)
            check('IDA saved/readback checkpoint', cp['status'] == 'saved_and_readback_passed' and reads.sha(Path(cp['idb_path'])) == cp['idb_sha256'] and reads.sha(Path(cp['notes_path'])) == cp['notes_sha256'])
        if args.sources:
            manifest = load(args.sources / 'manifest.json')
            for item in manifest:
                check('final archived source ' + item['path'], reads.sha(args.sources / item['path']) == item['sha256'])
                check('final current source ' + item['path'], reads.sha(ROOT / item['path']) == item['sha256'])
            check('attachment executed tool snapshot', reads.sha(args.live / 'tool.py') == reads.sha(ROOT / 'tools/probe_object_factory.py'))
            report['final_source_count'] = len(manifest)
        report['status'] = 'passed' if all(c['passed'] for c in report['checks']) else 'failed'
    finally:
        save()
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
