"""Reuse Automation C reads and verify complete native Var ownership boundaries."""
import argparse
import json
from pathlib import Path
import re
import shutil
import struct

from annotate_lock_imports_ida import identity
from revalidate_binding_string_current import sha, tokens
from verify_track_removal_native import function_tokens

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'captures/revalidation-20261018'
BATCH = ROOT / 'captures/revalidation-20261019/automation-read-current'
DOMAINS = {
    'curve-sdk-v2/static': ('getType_body', 'getAllPoints_body', 'getType_trampoline', 'getAllPoints_trampoline'),
    'curve-storage-static-v1': ('copy_all_points_core',),
    'automation-setters-v1/static-v1': ('getDefinitionBody', 'getDefinitionClosure'),
    'automation-setters-v1/static-v2': ('definitionCtor', 'definitionDtor'),
    'curve-sdk-v1/var-lifetime-static': ('cleanup_ref', 'cleanup_noop', 'copy_ref', 'copy_string', 'copy_scalar'),
    'curve-sdk-v1/ownership-v1/destructors': ('array_delete', 'wrapper_delete'),
    'curve-sdk-v1/ownership-v1/destructor-bodies': ('array_elements_destroy', 'binding_entries_destroy', 'binding_parent_release'),
    'note-text-setters-v1/string-static-v1': ('string_release',),
}
METHODS = ('Automation.getType', 'Automation.getAllPoints', 'Automation.getDefinition')
OWNERSHIP_ABI = (
    'SvThunkVar', 'SvThunkEntry', 'SvThunkRawWrapper', 'SvThunkBorrowedArray',
    'SvHostVarCleanupFn', 'SvHostVarCopyFn', 'SV_VAR_CLEANUP_OFFSET', 'SV_VAR_COPY_OFFSET',
    'SV_THUNK_TAG_NUMBER', 'SV_THUNK_TAG_BOOL', 'SV_THUNK_TAG_INT64', 'SV_THUNK_TAG_DOUBLE',
    'SV_THUNK_TAG_OBJECT', 'SV_THUNK_TAG_VOID', 'SV_THUNK_TAG_STRING', 'SV_THUNK_TAG_ARRAY',
    'SV_ARRAY_FIELD_ELEMENTS', 'SV_ARRAY_FIELD_COUNT', 'SV_ARRAY_ACCESS_BYTES',
    'SV_WRAPPER_FIELD_ENTRIES', 'SV_WRAPPER_FIELD_COUNT', 'SV_WRAPPER_ACCESS_BYTES',
    'SV_THUNK_ENTRY_FIELD_TAG', 'SV_THUNK_ENTRY_FIELD_VALUE', 'SV_THUNK_ENTRY_VALUE_INDEX',
    'SV_THUNK_VAR_FIELD_VALUE', 'SV_THUNK_VAR_BYTES',
)


def capture(db, output):
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'image_sha256': sha(image), 'idb': str(idb),
              'tool_sha256': sha(__file__), 'inputs': {}, 'functions': [], 'tables': []}
    catalogue = json.loads((ROOT / 'captures/thunk-tables.json').read_bytes())
    wanted = {int(catalogue[name], 16) for name in METHODS}
    try:
        for domain, labels in DOMAINS.items():
            for label in labels:
                path = OLD / domain / (label + '.json')
                body = json.loads(path.read_bytes())
                begin, end = int(body['va'], 16), int(body['end_va'], 16)
                function = db.functions.get_at(begin)
                assert function and (function.start_ea, function.end_ea) == (begin, end)
                code = db.bytes.get_bytes_at(begin, end - begin)
                assert code == raw[begin - 0x140000000:end - 0x140000000] and code.hex() == body['bytes_hex']
                report['inputs'][str(path)] = sha(path)
                report['functions'].append({'label': label, 'va': hex(begin), 'end_va': hex(end),
                    'disassembly': db.functions.get_disassembly(function), 'pseudocode': db.functions.get_pseudocode(function).to_text()})
            manifest = OLD / domain / 'index.json'
            report['inputs'][str(manifest)] = sha(manifest)
            for table in json.loads(manifest.read_bytes()).get('tables', []):
                va, code = int(table['va'], 16), bytes.fromhex(table['bytes_hex'])
                if domain != 'curve-sdk-v1/var-lifetime-static' and va not in wanted:
                    continue
                assert db.bytes.get_bytes_at(va, len(code)) == raw[va - 0x140000000:va - 0x140000000 + len(code)] == code
                report['tables'].append(table)
        assert wanted <= {int(row['va'], 16) for row in report['tables']}
        report['status'] = 'passed_complete_automation_read_and_var_functions_current_ida'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return {'status': report['status'], 'functions': len(report['functions'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'sources': {}, 'limits': [
        'No new host calls; normal sample/boundary C reads and definition/ownership evidence retain their old scope.',
        'Var tag identities and cleanup/copy slots only; no blanket scalar conversion or arbitrary borrowed/native lifetime contract.',
        'Current protected invocation and unrelated model mutations were verified separately; no new cold/pending/observer/audio claim.']}

    def retain(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return path

    def load(path):
        return json.loads(retain(path).read_bytes())

    try:
        static = load(BATCH / 'ida-final-v2/report.json')
        assert static['status'] == 'passed_complete_automation_read_and_var_functions_current_ida'
        assert static['tool_sha256'] == sha(__file__)
        assert static['image_sha256'] == sha(retain(ROOT / 'captures/synthv-unpacked-fixed.exe'))
        for path, digest in static['inputs'].items():
            assert sha(retain(path)) == digest
        layout = (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf8')
        def constant(name):
            value = re.search(r'^#define\s+' + re.escape(name) + r'\s+(0x[0-9A-Fa-f]+|\d+)', layout, re.M)
            assert value, name
            return int(value[1], 0)
        tables = {int(row['va'], 16): bytes.fromhex(row['bytes_hex']) for row in static['tables']}
        bodies = {row['label']: int(row['va'], 16) for row in static['functions']}
        for suffix in ('NUMBER','BOOL','INT64','DOUBLE','OBJECT','VOID','STRING','ARRAY'):
            reference = suffix in ('OBJECT', 'ARRAY')
            cleanup = 'string_release' if suffix == 'STRING' else 'cleanup_ref' if reference else 'cleanup_noop'
            copy = 'copy_string' if suffix == 'STRING' else 'copy_ref' if reference else 'copy_scalar'
            table = tables[constant('SV_THUNK_TAG_' + suffix)]
            assert struct.unpack_from('<Q', table, constant('SV_VAR_CLEANUP_OFFSET'))[0] == bodies[cleanup]
            assert struct.unpack_from('<Q', table, constant('SV_VAR_COPY_OFFSET'))[0] == bodies[copy]
        catalogue = load(ROOT / 'captures/thunk-tables.json')
        arities = load(ROOT / 'captures/thunk-arities.json')
        for method, label in zip(METHODS, ('getType_trampoline', 'getAllPoints_trampoline', 'getDefinitionClosure')):
            assert arities[method] == 0
            table = tables[int(catalogue[method], 16)]
            assert struct.unpack_from('<Q', table, constant('SV_THUNK_METHOD_INVOKE_OFFSET'))[0] == bodies[label]
        # Existing raw oracles are reused only with their exact verifier and
        # complete immutable inputs. No old process/installed DLL is queried.
        for directory, verifier, key in (
            ('automation-ranges-v1/replay-v1', 'verify_automation_ranges_live.py', 'inputs'),
            ('automation-setters-v1/static-replay-v3', 'verify_automation_setters_static.py', 'evidence'),
        ):
            data = load(OLD / directory / 'report.json')
            assert data['status'].startswith('passed') and all(row['passed'] for row in data['checks'])
            assert sha(retain(OLD / directory / 'tool.py')) == sha(retain(ROOT / 'tools' / verifier))
            for row in data[key]:
                assert sha(retain(row['path'])) == row['sha256']
        sample = load(OLD / 'curve-sdk-v2/current-read-replay-v3-20261019.json')
        assert sample['status'] == 'passed' and sample['historical']
        assert sample['tool_sha256'] == sha(retain(ROOT / 'tools/verify_sdk_curve_evidence.py'))
        assert all(row['passed'] for row in sample['checks'])
        for path, digest in sample['inputs'].items():
            assert sha(retain(path)) == digest

        producer = load(OLD / 'automation-ranges-v1/product-source-v1/report.json')
        frozen = OLD / 'automation-ranges-v1/product-source-v1/current'
        for row in producer['sources']:
            assert sha(retain(row['current'])) == row['sha256']
        path = 'sdk/backend/live/sv_automation.c'
        before = tokens(retain(frozen / path).read_text(encoding='utf8'))
        local = ['static', 'bool'] + function_tokens(frozen / path, 'automation_array')
        position = before.index('automation_array') - 2
        assert before[position:position + len(local)] == local
        before = before[:position] + before[position + len(local):]
        before = ['sv_thunk_array_view' if word == 'automation_array' else word for word in before]
        assert before == tokens(retain(ROOT / path).read_text(encoding='utf8'))
        old_view = function_tokens(frozen / path, 'automation_array')
        old_view[0] = 'sv_thunk_array_view'
        assert old_view == function_tokens(ROOT / 'sdk/backend/live/sv_internal.h', 'sv_thunk_array_view')
        for name in ('sv_thunk_result_kind', 'sv_thunk_host_code_ptr', 'sv_thunk_native_operation',
                     'sv_thunk_native_copy', 'sv_thunk_native_release', 'sv_thunk_wrap_object', 'sv_thunk_wrap_at'):
            assert function_tokens(frozen / 'sdk/backend/live/sv_thunk.c', name) == function_tokens(ROOT / 'sdk/backend/live/sv_thunk.c', name)
        build_root = ROOT / 'captures/revalidation-20261019/diag-chain/build-v1'
        build = load(build_root / 'report.json')
        assert build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
        for row in build['sources']:
            path = row['path']
            if path.startswith('sdk/backend/live/'):
                assert sha(retain(build_root / 'sources' / path)) == row['sha256']
                assert tokens(retain(ROOT / path).read_text(encoding='utf8')) == tokens((build_root / 'sources' / path).read_text(encoding='utf8'))
                report['sources'][path] = sha(ROOT / path)
        assert sha(retain(ROOT / 'adapter/dwmapi.dll')) == next(row['sha256'] for row in build['outputs'] if row['path'] == 'adapter/dwmapi.dll')
        report.update(status='passed_current_automation_read_consumers_and_var_ownership',
                      reader_change='exact array-view relocation only', host_calls=False)
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
