"""Replay diagnostic GUI snapshots, compiled source delta and actual C restoration."""
import argparse
import copy
import json
from pathlib import Path
import shutil

from revalidate_binding_string_current import sha, tokens

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261019/diag-chain'
NOTE_ABI = (
    'SV_NOTE_ACCESS_BYTES', 'SV_GROUP_ACCESS_BYTES', 'SV_GROUP_FIELD_UNFINISHED_EDITS',
    'SV_GROUP_FIELD_NOTE_ARRAY', 'SV_GROUP_FIELD_NOTE_COUNT', 'SV_NOTE_FIELD_PITCH',
    'SV_NOTE_FIELD_ONSET', 'SV_NOTE_FIELD_DURATION', 'SV_NOTE_FIELD_TIME_INTERFACE',
    'SV_VA_NOTE_TIME_VTABLE', 'SV_NOTE_TIME_SLOT_ONSET', 'SV_NOTE_TIME_SLOT_DURATION',
    'SV_NOTE_FIELD_PITCH_SNAPSHOT', 'SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE',
    'SV_NOTE_FIELD_SNAPSHOT_ONSET', 'SV_NOTE_FIELD_SNAPSHOT_DURATION', 'SV_NOTE_FIELD_UNDO_STATE',
    'SV_VA_NOTE_TIME_ONSET', 'SV_VA_NOTE_TIME_DURATION', 'SV_VA_NOTE_PITCH_NATIVE',
    'SvHostNoteTimeFn', 'SvHostNotePitchFn',
)


def main():
    from probe_factory_arities import file_projection

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'sources': {}, 'limits': [
        'Seven live diagnostic snapshots; active clone/type refusal is offline plus retained original native evidence.',
        'No arbitrary stale pointer, RTTI/SEH, forced pending state, inventory/F0 or audio claim.',
        'Note/Group ACCESS_BYTES are SDK admission spans, not host allocation sizes.']}

    def retain(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return path

    def load(path):
        return json.loads(retain(path).read_bytes().rstrip(b'\0'))

    def same(label, actual, expected):
        assert actual == expected, label

    try:
        static = load(BATCH / 'static-complete.json')
        assert static['status'] == 'passed_complete_note_time_and_collection_current_ida'
        assert len(static['functions']) == 17
        image = retain(ROOT / 'captures/synthv-unpacked-fixed.exe')
        assert sha(image) == static['image_sha256'] == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
        raw = image.read_bytes()
        table = load(ROOT / 'captures/revalidation-20261018/note-time-v1/static-v1/note-time-vtable.json')
        address = int(table['va'], 16)
        assert static['time_table_hex'] == table['bytes_hex'] == raw[address - 0x140000000:address - 0x140000000 + 24].hex()
        for row in static['functions']:
            original = load(row['input'])
            assert sha(row['input']) == row['input_sha256']
            begin, end = int(row['va'], 16), int(row['end_va'], 16)
            assert original['bytes_hex'] == raw[begin - 0x140000000:end - 0x140000000].hex()
        for domain in ('note-time-replay', 'note-pitch-replay'):
            replay = load(BATCH / domain / 'report.json')
            assert replay['status'] == 'passed' and all(x['passed'] for x in replay['checks'])
        build = load(BATCH / 'build-v1/report.json')
        assert build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
        for row in build['sources']:
            path = row['path']
            if path.startswith(('sdk/', 'adapter/')):
                frozen = retain(BATCH / 'build-v1/sources' / path)
                assert sha(frozen) == row['sha256']
                assert tokens(frozen.read_text(encoding='utf8')) == tokens(retain(ROOT / path).read_text(encoding='utf8')), path
                report['sources'][path] = sha(ROOT / path)
        previous = ROOT / 'captures/revalidation-20261019/thunk-errors/build-v1/sources'
        for file in (previous / 'sdk/backend/live').glob('*'):
            if file.suffix not in ('.c', '.cpp', '.h') or file.name == 'sv_rpc_legacy.c':
                continue
            current = retain(ROOT / 'sdk/backend/live' / file.name)
            assert tokens(retain(file).read_text(encoding='utf8')) == tokens(current.read_text(encoding='utf8'))
        old = retain(previous / 'sdk/backend/live/sv_rpc_legacy.c').read_text(encoding='utf8')
        new = (ROOT / 'sdk/backend/live/sv_rpc_legacy.c').read_text(encoding='utf8')
        begin = new.index('/* Diagnostic model snapshot:')
        end = new.index('/* Lightweight JSON string helper', begin)
        new = new[:begin] + new[end:]
        def remove_route(source):
            begin = source.index('    if (strcmp(method, "diag.chain") == 0) {')
            end = source.index('    /* ---- bridge.*:', begin)
            return source[:begin] + source[end:]
        assert tokens(remove_route(old)) == tokens(remove_route(new))
        report['only_product_delta'] = 'diagnostic helper and diag.chain route; all other private product tokens preserved'

        live = load(args.live / 'report.json')
        assert live['status'] == 'passed_deployed_diag_chain_and_batch_notes'
        assert live['restored'] and live['pending_remote_completion'] is False
        owner = load(BATCH / 'deployment/report.json')
        assert live['pid'] == owner['new_pid'] and live['identity'] == owner['after']
        assert owner['status'] == 'deployed_and_open_readback_passed'
        for row in build['outputs']:
            assert sha(retain(BATCH / 'build-v1/outputs' / row['path'])) == row['sha256']
        dll = next(x for x in build['outputs'] if x['path'] == 'adapter/dwmapi.dll')
        assert dll['sha256'] == owner['installed_after_sha256'] == owner['built_sha256']
        assert sha(retain(ROOT / 'adapter/dwmapi.dll')) == dll['sha256']
        for path, digest in live['sources'].items():
            recorded = BATCH / 'build-v1/sources' / path if path.startswith(('sdk/', 'adapter/')) else ROOT / path
            assert sha(retain(recorded)) == digest
        for row in live['inputs']:
            assert sha(retain(row['path'])) == row['sha256']
        for path in (owner['fixture']['source'], owner['fixture']['copy']):
            assert sha(retain(path)) == owner['fixture']['sha256']
        states = {}
        for step in live['steps']:
            assert step['driver_exit'] == 0 and step['driver_stdout'].endswith('unload terminal 1\n')
            assert 'run terminal 0\n' in step['driver_stdout']
            assert sha(retain(step['request'])) == step['request_sha256']
            assert sha(retain(step['output'])) == step['output_sha256']
            request, value = load(step['request']), load(step['output'])
            assert [value[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0]
            assert value['guiBefore'] == value['guiAfter'] != value['worker'] and value['pid'] == live['pid']
            assert value['snapshotValid'] and all(x['match'] for x in value['loadedByteChecks'])
            assert [x['actualHex'] for x in value['loadedByteChecks']] == [x['hex'] for x in request['ranges']]
            states[step['label']] = value['after']
        baseline = states['batch-baseline']
        file_projection(baseline, load(owner['fixture']['copy']), lambda label, passed: same(label, passed, True))
        assert states['batch-final'] == states['batch-refused'] == baseline
        inserted = None
        diagnostics = []
        for i, call in enumerate(live['calls']):
            frame = json.loads(call['response'])
            assert frame['id'] == call['request']['id'] and call['http_status'] == 200
            method = call['request']['method']
            if method == 'sv_add_notes' and 'result' in frame:
                inserted = call['request']['params']['notes']
            if method == 'diag.chain':
                assert 'result' in frame
                before, after = live['calls'][i - 1], live['calls'][i + 1]
                assert before['request']['method'] == after['request']['method'] == 'session.status'
                active = json.loads(before['response'])['result']['active']
                assert active == json.loads(after['response'])['result']['active']
                diagnostics.append((frame['result'], active))
        assert inserted and len(inserted) == 3
        changed = copy.deepcopy(baseline['tracks'])
        changed[0]['refs'][0]['notes'] = [dict(pitch=int(n['pitch']), onset=n['onset'], duration=n['duration'],
            lyrics=n.get('lyrics', 'la'), phonemes=n.get('phonemes', ''), detune=0, language='') for n in inserted]
        assert states['batch-changed']['tracks'] == changed
        for label, dirty in (('batch-history-0', False), ('batch-history-1', True), ('batch-history-2', False)):
            assert states[label]['tracks'] == (changed if dirty else baseline['tracks'])
            assert [states[label]['history'][k] for k in ('count', 'cursor', 'stampMismatch')] == [1, int(dirty), dirty]
        assert states['batch-alias-undo']['tracks'] == baseline['tracks']
        alias = copy.deepcopy(baseline['tracks'])
        alias[0]['refs'][0]['notes'] = [dict(pitch=60, onset=50, duration=3, lyrics='la', phonemes='', detune=0, language='')]
        assert states['batch-alias']['tracks'] == alias
        assert len(diagnostics) == 7
        for (value, active), (count, pitch, explicit) in zip(diagnostics,
                [(0, None, False), (3, 60, False), (0, None, False), (3, 60, False),
                 (0, None, False), (1, 60, True), (0, None, False)]):
            assert active == explicit and value['inlNotes94'] == count
            assert value['rawCnt614'] == len(baseline['tracks'][0]['refs']) - 1
            assert value['inlTgt'] == value['grp']
            assert (int(value['arr0'], 16) != 0) == bool(count)
            assert value['pitchRaw'] == format(pitch if count else 0xdead, 'x')
            assert [value['undoState'], value['stPitch']] == ['0', 'beef']
        report.update(status='passed_diag_chain_current_source_raw_c_and_restoration', restored=True,
                      pid=live['pid'], creation_filetime=live['creation_filetime'])
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
