"""Name-owner source/archive/build provenance; no host actions."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import pefile
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/name-setters-v1'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes())
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--sources', type=Path)
p.add_argument('--checkpoint', type=Path)
a = p.parse_args(); out = a.out.resolve()
assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True); (out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'commands': [],
          'limits': ['Offline source/build boundaries and exact archive provenance; no live ABI or mutation proof.']}
def check(label, passed):
    report['checks'].append({'label': label, 'passed': bool(passed)}); assert passed, label
def retained(path):
    report['inputs'].append({'path': str(path), 'sha256': sha(path)}); return load(path)
def extract(path, label):
    target = out/label; target.mkdir(); command = ['ar', 'x', str(Path(path).resolve())]
    result = subprocess.run(command, cwd=target, capture_output=True)
    report['commands'].append({'argv': command, 'exit': result.returncode, 'cwd': str(target)})
    check('extract '+label, result.returncode == 0); return target
def pe_contract(path):
    with pefile.PE(str(path)) as pe:
        return (sorted((x.name or b'', x.ordinal, x.forwarder or b'') for x in pe.DIRECTORY_ENTRY_EXPORT.symbols),
                sorted((entry.dll, x.name or b'', x.ordinal) for entry in pe.DIRECTORY_ENTRY_IMPORT for x in entry.imports))
try:
    before, built = BATCH/'before-v1', BATCH/'implementation-inputs-v1'
    red = retained(BATCH/'boundaries-before-v1/report.json')
    check('retained legacy owner red', red['status'] == 'failed' and red['exit_code'] == 1 and
          '23 failures; 0 invocations' in (BATCH/'boundaries-before-v1/output.log').read_text(encoding='utf-8'))
    check('obsolete custom-core test preserved', (before/'sdk/tests/test_native_names.c').is_file() and not (ROOT/'sdk/tests/test_native_names.c').exists())
    for kind, marker in (('sdk', 'SDK Build SUCCESS:'), ('adapter', 'Build SUCCESS:')):
        folder = BATCH/(kind+'-build-v1'); row = retained(folder/'report.json'); log = (folder/'output.log').read_text(encoding='utf-8')
        check(kind+' terminal0', row['status'] == 'passed' and row['exit_code'] == 0 and marker in log)
        if kind == 'sdk':
            for marker in ('Track/Group name production GUI boundaries: 0 failures; 18 invocations',
                           'Mixer/bounced production GUI boundaries: 0 failures', 'Note collection production GUI boundaries: 0 failures',
                           'Dispatch completion/cancellation: 0 failures', 'Ran 6 tests in', 'OK'):
                check('required '+marker, marker in log)
        for item in row['sources']: check(kind+' built input '+item['path'], sha(built/item['path']) == item['sha256'])
    for row in retained(built/'manifest.json'):
        check('retained source '+row['path'], sha(built/row['path']) == row['sha256'])
        if row['path'].startswith(('sdk/backend/live/', 'sdk/core/', 'sdk/include/')) and row['path'].endswith(('.c', '.cpp', '.h')):
            check('current compiled tokens '+row['path'], tokens(built/row['path']) == tokens(ROOT/row['path']))
    extension = retained(BATCH/'boundary-extension-v1/report.json')
    extension_log = (BATCH/'boundary-extension-v1/output.log').read_text(encoding='utf-8')
    check('extended adjusted-span/setup boundaries terminal0', extension['status'] == 'passed' and extension['exit_code'] == 0 and
          'Track/Group name production GUI boundaries: 0 failures; 18 invocations' in extension_log and 'Ran 6 tests in' in extension_log)
    for row in extension['sources']:
        check('extension frozen input '+row['path'], sha(BATCH/'boundary-extension-inputs-v1'/row['path']) == row['sha256'])
    check('current name boundary test is extended tested source', sha(ROOT/'sdk/tests/test_note_numeric_setters.c') == sha(BATCH/'boundary-extension-inputs-v1/sdk/tests/test_note_numeric_setters.c'))
    for name in ('sdk/include/sv_sdk.h', 'adapter/dwmapi.def'):
        check('public contract unchanged '+name, tokens(before/name) == tokens(ROOT/name))
    def macros(path):
        return dict(re.findall(r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(Path(path).read_text(encoding='utf-8-sig')), re.M))
    check('layout values unchanged', macros(before/'sdk/backend/live/sv_layout.h') == macros(ROOT/'sdk/backend/live/sv_layout.h'))
    cores = without_comments((ROOT/'sdk/backend/live/sv_cores.c').read_text(encoding='utf-8'))
    owner = without_comments((ROOT/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8'))
    access = without_comments((ROOT/'sdk/backend/live/sv_access.c').read_text(encoding='utf-8'))
    check('legacy direct-core owner removed', 'host_set_name' not in cores and 'HostNameContext' not in cores and 'host_set_name_main' not in cores)
    check('shared owner admits both official closures', all(x in owner for x in ('host_set_name', '"Track.setName"', '"NoteGroup.setName"', 'return host_set_values(object, method, type, &value, 1)')))
    check('actual wrappers use RTTI', 'host_set_name(group, name, SV_TD_NOTE_GROUP)' in access and 'host_set_name(track, name, SV_TD_TRACK)' in access)
    old, actual = extract(before/'sdk/lib/libsv_live.a', 'before-live'), extract(ROOT/'sdk/lib/libsv_live.a', 'actual-live')
    check('same ten members', len(list(actual.glob('*.o'))) == 10 and sorted(x.name for x in old.iterdir()) == sorted(x.name for x in actual.iterdir()))
    changed = sorted(path.name for path in actual.glob('*.o') if sha(path) != sha(old/path.name))
    check('only three name-owner members changed', changed == ['sv_access.o', 'sv_cores.o', 'sv_ref_offsets.o'])
    for member, source, compiler, extra in (('sv_access.o', 'sv_access.c', 'gcc', []), ('sv_cores.o', 'sv_cores.c', 'gcc', []),
            ('sv_ref_offsets.o', 'sv_scalar_setters.cpp', 'g++', ['-std=c++20', '-fno-exceptions', '-fno-rtti'])):
        command = [compiler, '-c', *extra, '-O2', '-Wall', '-Wextra', '-I', 'include', '-I', 'backend/live', 'backend/live/'+source, '-o', str(out/member)]
        result = subprocess.run(command, cwd=built/'sdk', capture_output=True, text=True)
        report['commands'].append({'argv': command, 'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
        check('frozen compile '+source, result.returncode == 0)
        check('exact compiled archive '+member, (out/member).read_bytes() == (actual/member).read_bytes())
    for name in ('adapter/dwmapi.dll', 'sdk/lib/sv_mock.dll'):
        check('exports/imports unchanged '+name, pe_contract(before/name) == pe_contract(ROOT/name))
    adapter_proof = retained(BATCH/'adapter-provenance-v1/report.json')
    check('whole deployed DLL rebuilt from frozen source', adapter_proof['status'] == 'passed_whole_adapter_frozen_rebuild' and
          adapter_proof['difference_count'] == 0 and adapter_proof['captured_sha256'] == sha(ROOT/'adapter/dwmapi.dll'))
    for row in retained(BATCH/'adapter-provenance-inputs-v1/manifest.json'):
        if row['path'].startswith(('adapter/src/', 'sdk/backend/live/', 'sdk/core/', 'sdk/include/', 'sdk/third_party/')) and row['path'].endswith(('.c','.cpp','.h')):
            check('current whole-DLL source '+row['path'], tokens(ROOT/row['path']) == tokens(BATCH/'adapter-provenance-inputs-v1'/row['path']))
    if a.sources:
        for row in retained(a.sources/'manifest.json'): check('final frozen '+row['path'], sha(a.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
    if a.checkpoint:
        cp = retained(a.checkpoint); notes = retained(cp['notes_path'])
        check('saved IDA checkpoint', cp['status'] == 'saved_and_readback_passed' and cp['readback_count'] == len(notes['rows']) and
              sha(cp['notes_path']) == cp['notes_sha256'] and sha(cp['idb_path']) == cp['idb_sha256'])
    report['status'] = 'passed_name_source_build_and_archive_provenance'
finally: (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))
