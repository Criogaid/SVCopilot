"""Check Note collection build provenance/public contracts without host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import pefile
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/note-collection-setters-v1'
def load(path): return json.loads(Path(path).read_bytes())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--sources', type=Path)
    p.add_argument('--checkpoint', type=Path)
    p.add_argument('--with-live', action='store_true')
    p.add_argument('--with-cold', action='store_true')
    p.add_argument('--live-replay', default='live-replay-v1')
    a = p.parse_args()
    if a.with_cold and not a.with_live: p.error('--with-cold requires --with-live')
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': [],
              'limits': ['Offline boundary/build/public-contract evidence only; real Note C live mutation/history/ownership not proved here.']}
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value: raise AssertionError(label)
    def read(relative):
        path = BATCH/relative
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return load(path)
    try:
        for folder in ('implementation-regressions-v2', 'sdk-build-v1', 'adapter-build-v1'):
            result = read(folder+'/report.json')
            check(folder+' observed terminal', result['status'] == 'passed' and result['exit_code'] == 0)
            report['inputs'].append({'path': str(BATCH/folder/'output.log'), 'sha256': sha(BATCH/folder/'output.log')})
        log = (BATCH/'implementation-regressions-v2/output.log').read_text(encoding='utf-8-sig')
        check('factory ownership scenarios', 'Track/Note C ownership: 0 failures; 15 models/15 deletions' in log)
        check('actual C collection GUI owner cases', 'Note collection production GUI boundaries: 0 failures; 7 object calls/3 ownership transfers' in log)
        check('offline final server scenarios', 'Ran 6 tests in' in log and log.rstrip().endswith('OK'))
        archive = read('build-equivalence-v1/report.json')
        check('all ten live archive objects', archive['status'] == 'passed' and len(archive['objects']) == 10)
        for row in archive['objects']:
            check('archive '+row['source'], row['equal'] and row['exit'] == 0 and row['built_sha256'] == row['archive_member_sha256'] and
                  row['archive_sha256'] == sha(ROOT/'sdk/lib/libsv_live.a'))
            check('frozen source '+row['source'], row['source_sha256'] == sha(BATCH/'build-inputs-v1/sdk'/row['source']))
            check('current matches compiled '+row['source'], tokens(ROOT/'sdk'/row['source']) == tokens(BATCH/'build-inputs-v1/sdk'/row['source']))
        before = BATCH/'implementation-before-v1'
        for relative in ('sdk/include/sv_sdk.h', 'adapter/dwmapi.def'):
            check('public declarations/exports unchanged '+relative, tokens(ROOT/relative) == tokens(before/relative))
        def macros(path):
            return {k: v.strip() for k, v in re.findall(r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',
                    without_comments(Path(path).read_text(encoding='utf-8-sig')), re.M)}
        old, current = macros(before/'sdk/backend/live/sv_layout.h'), macros(ROOT/'sdk/backend/live/sv_layout.h')
        check('375 existing ABI macro expressions retained', len(old) == len(current) == 375 and old == current)
        def identity(path):
            with pefile.PE(str(path)) as pe:
                return (sorted((s.name or b'', s.ordinal, s.forwarder or b'') for s in pe.DIRECTORY_ENTRY_EXPORT.symbols),
                        sorted((entry.dll, symbol.name or b'', symbol.ordinal) for entry in pe.DIRECTORY_ENTRY_IMPORT for symbol in entry.imports))
        for relative in ('adapter/dwmapi.dll', 'sdk/lib/sv_mock.dll'):
            check('actual PE exports and imported symbols '+relative, identity(before/relative) == identity(ROOT/relative))
        helper = read('native-build-v2/report.json')
        check('frozen native Notes helper', helper['status'] == 'passed' and helper['features'] == ['notes'])
        for row in helper['sources']+helper['outputs']:
            check('native helper provenance '+row['path'], sha(row.get('snapshot', row['path'])) == row['sha256'])
        transport = read('synthetic-transport-v1/report.json')
        check('exact-identity synthetic transport', transport['status'] == 'passed' and transport['synthetic_alive_before_cleanup'] and
              [r['exit'] for r in transport['cases']] == [4, 9] and 'run terminal 20' in transport['cases'][1]['stdout'] and
              transport['cases'][1]['stdout'].endswith('unload terminal 1\n'))
        source = without_comments((ROOT/'sdk/backend/live/sv_access.c').read_text(encoding='utf-8-sig'))
        check('raw Note create/core consumers removed', all(name not in source for name in ('SV_VA_NOTE_CTOR', 'SV_VA_NG_ADD_NOTE_NATIVE', 'SV_VA_NG_REMOVE_NOTE_NATIVE')))
        for path in (ROOT/'tools/probe_note_collection_setters.py', ROOT/'tools/verify_note_collection_implementation.py'):
            compile(path.read_bytes(), str(path), 'exec')
            check('tool syntax '+path.name, True)
        if a.checkpoint:
            checkpoint = load(a.checkpoint)
            check('saved/readback implementation notes', checkpoint['status'] == 'saved_and_readback_passed' and
                  sha(checkpoint['notes_path']) == checkpoint['notes_sha256'] and sha(checkpoint['idb_path']) == checkpoint['idb_sha256'])
        if a.sources:
            for row in load(a.sources/'manifest.json'):
                check('final source '+row['path'], sha(a.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
        if a.with_live:
            live = read('live-v2/report.json')
            check('complete live matrix terminal', live['status'] == 'passed' and live['mode'] == 'matrix' and
                  not live['pending_remote_completion'] and live['counts'] == {'changes': 6, 'history': 16, 'refusals': 8})
            replay = read(a.live_replay+'/report.json')
            check('independent Note/file/official/history replay', replay['status'] == 'passed_sample_note_collection_C_and_history' and
                  replay['counts'] == live['counts'] and all(row['passed'] for row in replay['checks']))
            check('current independent verifier captured', sha(BATCH/a.live_replay/'tool.py') == sha(ROOT/'tools/verify_note_collection_live.py'))
            cleanup = read('cleanup-live-v1/report.json')
            failed = read('live-v1/report.json')
            check('failed matrix retained and separately cleaned', failed['status'] == 'cleanup_failed' and
                  not failed['pending_remote_completion'] and cleanup['status'] == 'passed' and
                  cleanup['mode'] == 'cleanup_only' and cleanup['counts'] == {'changes': 0, 'history': 0, 'refusals': 0})
            for folder in ('restored-content-v1', 'restored-curves-v1'):
                restored = read(folder+'/report.json')
                check(folder+' complete reader terminal', restored['status'] == 'passed' and
                      restored['before'] == restored['after'] == live['identity'] and
                      restored['fixture']['sha256'] == restored['fixture_after_sha256'] == live['fixture']['sha256'] and
                      all(row['passed'] for row in restored['checks']))
                raw_path = BATCH/folder/'rpc.jsonl'
                report['inputs'].append({'path': str(raw_path), 'sha256': sha(raw_path)})
                rows = [json.loads(line) for line in raw_path.read_text(encoding='utf-8').splitlines()]
                check(folder+' complete raw envelopes', len(rows) == restored['calls'] and all(
                    row['http_status'] == 200 and json.loads(row['response']).get('id') == row['request']['id'] and
                    'result' in json.loads(row['response']) and 'error' not in json.loads(row['response']) for row in rows))
            voices = read('restored-voices-v1/report.json')
            final = load(voices['steps'][-1]['output'])
            check('full voice reader terminal and cleanup', voices['status'] == 'passed' and voices['identity'] == live['identity'] and
                  voices['fixture'] == live['fixture'] and not voices['sdk_voice'] and
                  voices['host_after_cleanup'] == {'alive': True, 'exit_code': None} and
                  not final['after']['sessionActive'] and all(row['passed'] for row in voices['checks']) and
                  not any('probe_track_removal_native' in path.lower() for path in voices['module_paths']))
            report['status'] = 'passed_sample_note_collection_implementation_and_live'
            report['limits'] = ['Note matrix independently replayed; restoration readers inspected and retained. No universal ABI, mock parity, cold factory, real pending/stale/foreign, atomic lifetime or audible proof.']
            if a.with_cold:
                cold = read('cold-live-v1/report.json')
                check('cold lifecycle independently replayed', cold['status'] == 'passed' and cold['mode'] == 'cold_factory_only' and
                      not cold['pending_remote_completion'] and cold['identity'] == live['identity'] and
                      replay.get('cold_factory') == 'passed_NULL_env_create_wire_implicit_finish_discard')
                check('cold probe provenance', sha(cold['helper_build']['path']) == cold['helper_build']['sha256'])
                modules = read('cold-module-audit-v1.json')
                check('cold exact process has no probe module', modules['pid'] == live['pid'] and
                      modules['path'] == live['identity']['path'] and modules['started'] == live['identity']['started'] and
                      not any('probe_track_removal_native' in path.lower() for path in modules['module_paths']))
                report['limits'] = ['Note matrix and cold factory lifecycle independently replayed; restoration readers inspected and retained. No universal ABI, mock parity, real pending/stale/foreign, atomic lifetime or audible proof.']
        else:
            report['status'] = 'passed_offline_implementation_live_pending'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__': main()
