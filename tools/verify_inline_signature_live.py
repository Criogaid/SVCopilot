"""Independently replay actual C cold Note factory/discard on the new build.

Reads raw fixture/requests/native output. Does not import the live controller,
contact the host, or count its green checks as evidence.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/inline-signatures-v1'


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'restored': False,
              'limits': ['Actual exported C Note factory is indirect unwrap/pool evidence; no entry register tracing.',
                         'No Track factory, forced pruning, arbitrary stale model, allocation failure or exact destructor-count proof.',
                         'Captured mix/FX/voice/database state is preserved; full file FX oracle is in the separate read replay.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        assert passed, label

    def same(label, actual, expected):
        if actual != expected:
            report['difference'] = {'label': label, 'actual': actual, 'expected': expected}
        check(label, actual == expected)

    def retained(path):
        path = Path(path).resolve()
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def read(path): return json.loads(retained(path).read_bytes().rstrip(b'\0'))

    try:
        retained(Path(__file__).resolve())
        live = read(args.live / 'report.json')
        check('closed cold controller', live['status'] == 'passed' and live['mode'] == 'cold_factory_only' and
              live['pending_remote_completion'] is False and len(live['steps']) == 3)
        owner = read(live['ownership']['path'])
        same('ownership hash', sha(live['ownership']['path']), live['ownership']['sha256'])
        same('live identity from detached owner', live['identity'], owner['after'])
        check('new dedicated deployment', owner['status'] == 'deployed_and_open_readback_passed' and
              owner['new_pid'] == live['pid'] and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        report.update(pid=live['pid'], identity=live['identity'], creation_filetime=live['creation_filetime'], pending_remote_completion=False)
        fixture = read(owner['fixture']['copy'])
        same('byte exact source/copy', sha(retained(owner['fixture']['source'])), sha(owner['fixture']['copy']))
        same('fixture sha', sha(owner['fixture']['copy']), owner['fixture']['sha256'])
        build = read(BATCH / 'build-v2/report.json')
        built = {row['path']: row['sha256'] for row in build['outputs']}
        same('deployed new adapter source', owner['installed_after_sha256'], built['adapter/dwmapi.dll'])
        same('current installed adapter', sha(retained(Path(live['identity']['path']).with_name('dwmapi.dll'))), owner['installed_after_sha256'])
        helper = read(live['helper_build']['path'])
        same('helper report hash', sha(live['helper_build']['path']), live['helper_build']['sha256'])
        check('real export-only Notes helper', helper['status'] == 'passed' and helper['features'] == ['notes'])
        for row in helper['sources'] + helper['outputs']:
            same('helper provenance ' + row['path'], sha(retained(row.get('snapshot', row['path']))), row['sha256'])
        contracts = {}
        image = retained(ROOT / 'captures/synthv-unpacked-fixed.exe')
        raw = image.read_bytes()
        same('authoritative image', sha(image), 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for item in live['static_evidence']:
            body = read(item['path'])
            same('static hash ' + body['label'], sha(item['path']), item['sha256'])
            start, end = int(body['va'], 16), int(body['end_va'], 16)
            same('static original bytes ' + body['label'], body['bytes_hex'], raw[start - 0x140000000:end - 0x140000000].hex())
            contracts[start] = body['bytes_hex']
        same('whole selected ABI functions', len(contracts), 32)
        library = {group['uuid']: group for group in fixture['library']}
        baseline = None
        factory_calls = 0
        counts = {'refs': 0, 'note_occurrences': 0}
        for index, step in enumerate(live['steps']):
            query, native = read(step['request']), read(step['output'])
            same('request hash', sha(step['request']), step['request_sha256'])
            same('output hash', sha(step['output']), step['output_sha256'])
            check('terminal driver load/run/unload', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and
                  step['driver_stdout'].endswith('unload terminal 1\n'))
            check('GUI completion', native['pid'] == live['pid'] and native['guiBefore'] == native['guiAfter'] != native['worker'] and native['snapshotValid'])
            same('native lifecycle statuses', [native[key] for key in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0])
            same('whole loaded function count', len(native['loadedByteChecks']), 32)
            for request, observation in zip(query['ranges'], native['loadedByteChecks']):
                check('whole loaded ' + request['label'], observation['match'] and
                      observation['actualHex'] == request['hex'] == contracts[request['address']])
            if baseline is None:
                baseline = copy.deepcopy(native['before']['tracks'])
            for phase in ('before', 'after'):
                tracks = native[phase]['tracks']
                same('full captured project preserved ' + str(index) + phase, tracks, baseline)
                same('file track count', len(tracks), len(fixture['tracks']))
                for t, (track, saved) in enumerate(zip(tracks, fixture['tracks'])):
                    same('file Track name/index', [track['name'], track['index']], [saved.get('name', ''), t])
                    references = [saved['mainRef']] + saved['groups']
                    same('file reference count', len(track['refs']), len(references))
                    for r, (ref, stored) in enumerate(zip(track['refs'], references)):
                        counts['refs'] += 1
                        group = saved['mainGroup'] if r == 0 else library[stored['groupID']]
                        same('file reference offsets/name', [ref['offset'], ref['pitchOffset'], ref['name']],
                             [stored.get('blickOffset', 0), stored.get('pitchOffset', 0), group.get('name', '')])
                        if r:
                            same('library UUID', ref['uuid'], group['uuid'])
                        else:
                            check('runtime main UUID shape', bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', ref['uuid'])))
                        expected = [{'pitch': n['pitch'], 'onset': n['onset'], 'duration': n['duration'],
                                     'lyrics': n.get('lyrics', ''), 'phonemes': n.get('phonemes', ''),
                                     'detune': n.get('detune', 0), 'language': n.get('attributes', {}).get('languageOverride', '')}
                                    for n in group['notes']]
                        same('file all Note fields', ref['notes'], expected)
                        counts['note_occurrences'] += len(expected)
            same('history preserved through request', native['after']['history'], native['before']['history'])
            if query['action'] == 'note':
                factory_calls += 1
                same('cold discard-only request', query['noteWrite'], {'track': 0, 'ref': 0, 'operation': 'discard', 'coldFactory': True})
                same('implicit factory', query['explicit'], False)
                result = native['noteWrite']
                same('C factory and cleanup status', [result[key] for key in ('coldResetStatus', 'configurationStatus', 'callStatus', 'ownerCleanupStatus')], [0] * 4)
                defaults = {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True}
                same('actual C-created defaults', result['created'], defaults)
                same('unmodified detached defaults', result['configured'], defaults)
                for key in ('coldBeforeFactory', 'coldAfterDiscard'):
                    same('NULL environment ' + key, result[key], {'gui': native['guiBefore'], 'env': 0, 'document': 0, 'active': False})
                created = result['coldAfterFactory']
                check('real factory wires/implicitly finishes', created['gui'] == native['guiBefore'] and created['env'] != 0 and
                      created['document'] == native['before']['history']['document'] and created['active'] is False and result['activeAfterCall'] is False)
            else:
                same('remaining actions are reads', query['action'], 'read')
        same('exactly one C factory exercised', factory_calls, 1)
        report.update(status='passed_actual_c_factory_unwrap_and_restoration', restored=True, counts=counts)
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'restored': report['restored']}))


if __name__ == '__main__': main()
