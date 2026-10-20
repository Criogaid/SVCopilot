"""Check current binding/String consumers against full native and retained C evidence.

Run capture(db, output) through IDA first, then this read-only CLI. Does not
call the host, attach instrumentation, or certify arbitrary object lifetimes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261019/binding-string-current'
OLD = ROOT / 'captures/revalidation-20261018'
CURRENT = ROOT / 'captures/revalidation-20261019/thunk-errors'
DOMAINS = {
    'inline-signatures-v1/static-v1': ('bindingUnwrap', 'poolGet', 'poolEntry', 'poolIntern'),
    'note-text-setters-v1/string-static-v1': ('utf8_ctor', 'string_release', 'string_to_string'),
}
NAMES = (
    'SV_VA_BINDING_UNWRAP', 'SvHostBindingUnwrapFn',
    'SV_VA_JUCE_STRING_FROM_UTF8', 'SvHostUtf8StringCtorFn',
    'SV_VA_JUCE_STRING_RELEASE', 'SvHostStringReleaseFn',
    'SV_VA_POOL_GET', 'SvHostPoolGetFn', 'SV_VA_POOL_ENTER', 'SvHostPoolEntryFn',
    'SV_VA_POOL_INTERN', 'SvHostIdentifierInternFn', 'SV_POOL_FIELD_LOCK',
    'SV_IAT_POOL_LOCK', 'SV_IAT_POOL_UNLOCK', 'SvNativeCriticalSectionFn',
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(code):
    return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]', without_comments(code))


def capture(db, output):
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'image': str(image), 'image_sha256': sha(image),
              'idb': str(idb), 'tool_sha256': sha(__file__), 'functions': [], 'inputs': {}}
    try:
        for domain, labels in DOMAINS.items():
            for label in labels:
                path = OLD / domain / (label + '.json')
                original = json.loads(path.read_bytes())
                begin, end = int(original['va'], 16), int(original['end_va'], 16)
                function = db.functions.get_at(begin)
                assert function and (function.start_ea, function.end_ea) == (begin, end)
                body = db.bytes.get_bytes_at(begin, end - begin)
                assert body == raw[begin - 0x140000000:end - 0x140000000]
                assert body.hex() == original['bytes_hex']
                report['inputs'][str(path)] = sha(path)
                report['functions'].append({'label': label, 'va': hex(begin), 'end_va': hex(end),
                    'bytes_hex': body.hex(), 'disassembly': db.functions.get_disassembly(function),
                    'pseudocode': db.functions.get_pseudocode(function).to_text()})
        report['status'] = 'passed_complete_binding_string_functions_current_ida'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return {'status': report['status'], 'functions': len(report['functions'])}


def main():
    import pefile  # CLI dependency; IDA's embedded Python does not need it.

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ida', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'sources': {}, 'reviewed_names': NAMES,
              'limits': ['No new host/model call; retained actual C evidence keeps its original scope.',
                         'No arbitrary stale target, OOM, forced TLS initialization/pruning, contention or universal leak proof.',
                         'Native ignored returns do not acquire a meaningful success/status contract.']}

    def retain(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return path

    def load(path):
        return json.loads(retain(path).read_bytes())

    def immutable_inputs(data):
        for path, digest in data['inputs'].items():
            assert sha(retain(path)) == digest, path

    try:
        ida = load(args.ida)
        assert ida['status'] == 'passed_complete_binding_string_functions_current_ida'
        assert ida['tool_sha256'] == sha(__file__)
        assert sha(retain(ida['image'])) == ida['image_sha256'] == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
        immutable_inputs(ida)
        raw = Path(ida['image']).read_bytes()
        assert len(ida['functions']) == 7
        for row in ida['functions']:
            begin, end = int(row['va'], 16), int(row['end_va'], 16)
            assert bytes.fromhex(row['bytes_hex']) == raw[begin - 0x140000000:end - 0x140000000]

        # Historical slot observation, not a claim about a newly read process.
        # Recompute export identity and the independently owned lock trial;
        # the installed adapter input was replaced by later owned deployments.
        lock_dir = OLD / 'inline-signatures-v1/import-abi-v3'
        lock = load(lock_dir / 'report.json')
        assert lock['status'] == 'passed_runtime_import_and_owned_process_lock_abi'
        owner = load(OLD / 'playback-v1/control-deployment-v1/report.json')
        assert owner['new_pid'] == lock['host']['pid']
        started = datetime.fromisoformat(owner['after']['started'])
        elapsed = started - datetime(1601, 1, 1, tzinfo=timezone.utc)
        ticks = (elapsed.days * 86400 + elapsed.seconds) * 10000000 + elapsed.microseconds * 10
        assert 0 <= lock['host']['creation_filetime'] - ticks < 10  # ISO record has microsecond precision
        for row in lock['inputs']:
            path = Path(row['path'])
            if path == Path(lock['host']['path']).with_name('dwmapi.dll'):
                assert row['sha256'] == owner['installed_after_sha256']
            else:
                assert sha(retain(path)) == row['sha256']
        assert sha(retain(lock_dir / 'test_ntdll_critical_section.exe')) == lock['executable_sha256']
        assert all(row['exit'] == 0 for row in lock['commands'])
        assert json.loads(lock['commands'][-1]['stdout']) == lock['native']
        assert lock['native'] == {'passed': True, 'pointer_bytes': 8, 'long_bytes': 4,
            'section_bytes': 40, 'owned': True, 'released': True,
            'status': [0, 0, 0, 0], 'recursion': [1, 2, 1, 0]}
        assert [row['name'] for row in lock['imports']] == ['RtlEnterCriticalSection', 'RtlLeaveCriticalSection']
        assert [int(row['slot_va'], 16) for row in lock['imports']] == [0x1411FB4B0, 0x1411FB4F8]
        for row in lock['imports']:
            with pefile.PE(str(row['system_file'])) as library:
                rva = next(symbol.address for symbol in library.DIRECTORY_ENTRY_EXPORT.symbols
                           if symbol.name == row['name'].encode('ascii'))
            assert rva == int(row['export_rva'], 16)
            assert int(row['target'], 16) == int(row['module_base'], 16) + rva

        # This independent raw oracle checks file/model/history, exact owner,
        # loaded bytes, exported C terminals, and the protected-call delta.
        # Reuse only if the complete verifier and EVERY recorded input match.
        replay_dir = CURRENT / 'replay-v2'
        replay = load(replay_dir / 'report.json')
        assert replay['status'] == 'passed_shared_thunk_replacement_and_raw_terminals'
        assert sha(retain(replay_dir / 'tool.py')) == sha(retain(ROOT / 'tools/verify_thunk_error_boundary.py'))
        immutable_inputs(replay)
        assert replay['compiled_source_tokens_preserved'] and replay['model_and_history_restored']
        live = load(CURRENT / 'live-v1/report.json')
        assert live['restored'] and live['pending_remote_completion'] is False
        assert live['status'] == 'passed_deployed_thunk_errors_and_note_rpc'

        build = load(CURRENT / 'build-v1/report.json')
        assert build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
        # Complete source comparison also covers private field/type definitions
        # and every String call site; comments alone may have changed since build.
        for row in build['sources']:
            path = row['path']
            if not path.startswith('sdk/backend/live/') or Path(path).suffix not in ('.h', '.c', '.cpp'):
                continue
            frozen = retain(CURRENT / 'build-v1/sources' / path)
            current = retain(ROOT / path)
            assert sha(frozen) == row['sha256']
            assert tokens(frozen.read_text(encoding='utf8')) == tokens(current.read_text(encoding='utf8')), path
            report['sources'][path] = sha(current)
        for row in build['outputs']:
            assert sha(retain(CURRENT / 'build-v1/outputs' / row['path'])) == row['sha256']
            assert sha(retain(ROOT / row['path'])) == row['sha256']
        report['status'] = 'passed_current_binding_string_consumers_and_retained_c'
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
