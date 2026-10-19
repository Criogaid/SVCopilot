"""Offline production provenance and scoped boundary replay; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import pefile
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes())
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))

p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--sources', type=Path)
p.add_argument('--checkpoint', type=Path)
a = p.parse_args()
out = a.out.resolve()
assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True)
(out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'commands': [],
          'limits': ['Offline boundary/provenance, not independent live mutation/undo/observer or lifetime proof.']}
def check(label, condition):
    report['checks'].append({'label': label, 'passed': bool(condition)})
    assert condition, label
def retained(path):
    path = Path(path)
    report['inputs'].append({'path': str(path), 'sha256': sha(path)})
    return load(path)
def extract(path, label):
    directory = out/label
    directory.mkdir()
    command = ['ar', 'x', str(Path(path).resolve())]
    result = subprocess.run(command, cwd=directory, capture_output=True)
    report['commands'].append({'argv': command, 'cwd': str(directory), 'exit': result.returncode})
    check('archive extracted '+label, result.returncode == 0)
    return directory
def identity(path):
    with pefile.PE(str(path)) as pe:
        return (sorted((x.name or b'', x.ordinal, x.forwarder or b'') for x in pe.DIRECTORY_ENTRY_EXPORT.symbols),
                sorted((entry.dll, x.name or b'', x.ordinal) for entry in pe.DIRECTORY_ENTRY_IMPORT for x in entry.imports))
try:
    before, built = BATCH/'implementation-before-v1', BATCH/'implementation-inputs-v2'
    red = retained(BATCH/'boundaries-before-v1/report.json')
    red_log = (BATCH/'boundaries-before-v1/output.log').read_text(encoding='utf-8')
    check('old implementation red retained', red['status'] == 'failed' and red['exit_code'] == 1 and '34 failures; 44 invocations' in red_log)
    failed = retained(BATCH/'sdk-build-v1/report.json')
    check('isolated reader missing private stub failure retained', failed['exit_code'] == 1 and
          'undefined reference to `host_set_track_mixer_value' in (BATCH/'sdk-build-v1/output.log').read_text(encoding='utf-8'))
    for kind, folder, marker in (('SDK', 'sdk-build-v2', 'SDK Build SUCCESS:'), ('adapter', 'adapter-build-v1', 'Build SUCCESS:')):
        row = retained(BATCH/folder/'report.json'); log = (BATCH/folder/'output.log').read_text(encoding='utf-8')
        check(kind+' terminal0', row['status'] == 'passed' and row['exit_code'] == 0 and marker in log)
        if kind == 'SDK':
            for marker in ('Mixer/bounced production GUI boundaries: 0 failures; 39 invocations',
                           'Note collection production GUI boundaries: 0 failures',
                           'Dispatch completion/cancellation: 0 failures', 'Ran 6 tests in', 'OK'):
                check('required '+marker, marker in log)
        for item in row['sources']:
            check('build input '+item['path'], sha(built/item['path']) == item['sha256'])
    for row in retained(built/'manifest.json'):
        check('retained '+row['path'], sha(built/row['path']) == row['sha256'])
        # The optional native helper was extended after the product build;
        # it has its own frozen compiler/input/output report, not this archive.
        if row['path'].startswith('sdk/') and row['path'].endswith(('.c', '.cpp', '.h')):
            check('current compiled tokens '+row['path'], tokens(built/row['path']) == tokens(ROOT/row['path']))
    for name in ('sdk/include/sv_sdk.h', 'adapter/dwmapi.def'):
        check('public declarations unchanged '+name, tokens(before/name) == tokens(ROOT/name))
    def macros(path):
        return {name: value.strip() for name, value in re.findall(r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', without_comments(Path(path).read_text(encoding='utf-8-sig')), re.M)}
    check('376 macros retained', len(macros(before/'sdk/backend/live/sv_layout.h')) == 376 and
          macros(before/'sdk/backend/live/sv_layout.h') == macros(ROOT/'sdk/backend/live/sv_layout.h'))
    old, actual = extract(before/'sdk/lib/libsv_live.a', 'before-live'), extract(ROOT/'sdk/lib/libsv_live.a', 'actual-live')
    check('ten archive members', len(list(actual.glob('*.o'))) == 10 and sorted(p.name for p in old.iterdir()) == sorted(p.name for p in actual.iterdir()))
    changed = []
    for path in actual.glob('*.o'):
        if sha(path) != sha(old/path.name): changed.append(path.name)
    check('exactly three production objects changed', sorted(changed) == ['sv_access.o', 'sv_live.o', 'sv_ref_offsets.o'])
    for name, source, compiler, extra in (('sv_access.o','sv_access.c','gcc',[]), ('sv_live.o','sv_live.c','gcc',[]),
                                         ('sv_ref_offsets.o','sv_scalar_setters.cpp','g++',['-std=c++20','-fno-exceptions','-fno-rtti'])):
        command = [compiler, '-c', *extra, '-O2', '-Wall', '-Wextra', '-I', 'include', '-I', 'backend/live',
                   'backend/live/'+source, '-o', str(out/name)]
        result = subprocess.run(command, cwd=built/'sdk', capture_output=True, text=True)
        report['commands'].append({'argv': command, 'cwd': str(built/'sdk'), 'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
        check('frozen recompiles '+source, result.returncode == 0)
        check('actual archive from frozen '+source, (out/name).read_bytes() == (actual/name).read_bytes())
    check('adapter exports/imports unchanged', identity(before/'adapter/dwmapi.dll') == identity(ROOT/'adapter/dwmapi.dll'))
    check('mock exports/imports unchanged', identity(before/'sdk/lib/sv_mock.dll') == identity(ROOT/'sdk/lib/sv_mock.dll'))
    fresh = retained(BATCH/'static-v6/index.json')
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    check('fresh authoritative input', hashlib.sha256(image).hexdigest() == fresh['input_sha256'] == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    check('fresh authority IDB', Path(fresh['idb_path']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
    for item in fresh['functions']:
        row = retained(BATCH/'static-v6'/(item['label']+'.json'))
        check('fresh full bytes '+item['label'], row['bytes_hex'] == image[int(row['va'],16)-0x140000000:int(row['end_va'],16)-0x140000000].hex())
    if a.checkpoint:
        cp = retained(a.checkpoint)
        note_count = len(retained(Path(cp['notes_path']))['rows'])
        check('IDA saved/readback', cp['status'] == 'saved_and_readback_passed' and cp['readback_count'] == note_count and note_count in (2, 5) and
              sha(cp['notes_path']) == cp['notes_sha256'] and sha(cp['idb_path']) == cp['idb_sha256'])
    if a.sources:
        for row in retained(a.sources/'manifest.json'):
            check('final source '+row['path'], sha(a.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
    report['status'] = 'passed_offline_production_boundaries_and_provenance'
finally:
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))
