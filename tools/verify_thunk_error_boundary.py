"""Replay shared thunk replacement, compiled sources and terminal live evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261019/thunk-errors'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(text):
    return re.findall(r'\w+|[^\w\s]', without_comments(text))


def replace_once(sequence, old, new):
    positions = [i for i in range(len(sequence)) if sequence[i:i + len(old)] == old]
    assert len(positions) == 1, (old[:12], positions)
    i = positions[0]
    return sequence[:i] + new + sequence[i + len(old):]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'limits': [
        'Shared protected call plus scoped Curve/Note live acceptance; no universal domain, stale pointer, SEH, OOM, async or yield proof.']}

    def load(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return json.loads(path.read_text(encoding='utf8'))

    try:
        previous = out / 'previous-thunk.c'
        previous.write_bytes(subprocess.check_output(['git', 'show', '9c3267e:sdk/backend/live/sv_thunk.c'], cwd=ROOT))
        old = function_tokens(previous, 'sv_thunk_invoke')
        new = function_tokens(ROOT / 'sdk/backend/live/sv_thunk.c', 'sv_thunk_invoke')
        expected = replace_once(old, tokens('fn(&closure, out_result, &ctx);'), tokens(
            'SvProtectedThunkCall call = {fn, &closure, out_result, &ctx, false}; sv_error_t status = sv_thunk_call_protected(&call);'))
        expected = replace_once(expected, tokens('return sv_thunk_result_kind(out_result) != SV_THUNK_UNKNOWN ? SV_OK : SV_ERR_INTERNAL;'), tokens(
            'return status != SV_OK ? status : sv_thunk_result_kind(out_result) != SV_THUNK_UNKNOWN ? SV_OK : SV_ERR_INTERNAL;'))
        assert expected == new
        text = without_comments((ROOT / 'sdk/backend/live/sv_thunk.c').read_text(encoding='utf8'))
        begin = text.index('typedef struct {\n    SvHostClosureInvokeFn invoke;')
        end = text.index('sv_error_t sv_thunk_invoke(', begin)
        unchanged = replace_once(tokens(text), tokens(text[begin:end]), [])
        assert replace_once(unchanged, new, old) == tokens(previous.read_text(encoding='utf8'))
        build = load(BATCH / 'build-v1/report.json')
        assert build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
        for row in build['sources']:
            relative = Path(row['path'])
            if relative.parts[0] in ('sdk', 'adapter'):
                frozen = BATCH / 'build-v1/sources' / relative
                assert sha(frozen) == row['sha256']
                assert tokens((ROOT / relative).read_text(encoding='utf-8-sig')) == tokens(frozen.read_text(encoding='utf-8-sig')), str(relative)
        owner = load(BATCH / 'deployment/report.json')
        assert owner['status'] == 'deployed_and_open_readback_passed'
        assert next(x['sha256'] for x in build['outputs'] if x['path'] == 'adapter/dwmapi.dll') == owner['built_sha256'] == owner['installed_after_sha256']
        live = load(BATCH / 'live-v1/report.json')
        assert live['status'] == 'passed_deployed_thunk_errors_and_note_rpc' and live['restored'] and not live['pending_remote_completion']
        assert live['pid'] == owner['new_pid'] and all(x['passed'] for x in live['checks'])
        for path, digest in live['sources'].items():
            if path.startswith(('sdk/', 'adapter/')):
                assert sha(BATCH / 'build-v1/sources' / path) == digest, path
        states = {}
        for step in live['steps']:
            assert step['driver_exit'] == 0 and step['driver_stdout'].endswith('unload terminal 1\n') and 'run terminal 0\n' in step['driver_stdout']
            assert sha(step['request']) == step['request_sha256'] and sha(step['output']) == step['output_sha256']
            request, value = load(step['request']), load(step['output'])
            assert [value[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0]
            assert value['guiBefore'] == value['guiAfter'] != value['worker'] and value['pid'] == live['pid'] and value['snapshotValid']
            assert [x['actualHex'] for x in value['loadedByteChecks']] == [x['hex'] for x in request['ranges']]
            assert all(x['match'] for x in value['loadedByteChecks'])
            states[step['label']] = value['after']
        assert states['note-rpc-baseline'] == states['thunk-errors-clean'] == states['note-rpc-final']
        errors = []
        for call in live['calls']:
            response = json.loads(call['response'])
            assert response['id'] == call['request']['id'] and call['http_status'] == 200
            if call['request']['method'] == 'bridge.call' and 'error' in response:
                assert response['error'] == {'code': -32005, 'message': 'invoke rc=-99 tag=0'}
                errors.append(call['request']['params'])
        assert [x['method'] for x in errors] == ['PitchControlPoint.getPitch', 'NoteGroup.getPitchControl', 'NoteGroup.getPitchControl']
        assert [x['args'] for x in errors] == [[], [0], ['错误 🎵']]
        report.update(status='passed_shared_thunk_replacement_and_raw_terminals', errors=errors,
                      sources={p: sha(ROOT / p) for p in ('sdk/backend/live/sv_thunk.c', 'sdk/backend/live/sv_layout.h', 'tools/probe_sdk_product.py')},
                      compiled_source_tokens_preserved=True, model_and_history_restored=True)
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
