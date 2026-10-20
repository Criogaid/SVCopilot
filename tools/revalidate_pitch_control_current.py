"""Reuse verified Control CRUD/setter/pending evidence against current consumers."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'captures/revalidation-20261018'
BATCH = ROOT / 'captures/revalidation-20261019/pitch-control-current'
DOMAINS = ('pitch-control-mutations-v1', 'pitch-control-setters-v1', 'pending-edit-v1', 'control-transient-v1')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(text):
    return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]', without_comments(text))


def capture(db, output):
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'image': str(image), 'image_sha256': sha(image), 'tool_sha256': sha(__file__),
              'idb': str(idb), 'inputs': {}, 'functions': {}, 'tables': {}, 'capacity_chain': []}
    try:
        for domain in DOMAINS:
            directory = OLD / domain / 'static-v1/functions'
            manifest = json.loads((directory / 'index.json').read_bytes())
            report['inputs'][str(directory / 'index.json')] = sha(directory / 'index.json')
            for row in manifest['functions']:
                path = directory / (row['label'] + '.json')
                body = json.loads(path.read_bytes())
                begin, end = int(body['va'], 16), int(body['end_va'], 16)
                f = db.functions.get_at(begin)
                assert f and (f.start_ea, f.end_ea) == (begin, end), (domain, row['label'])
                code = db.bytes.get_bytes_at(begin, end - begin)
                assert code.hex() == body['bytes_hex'] and code == raw[begin - 0x140000000:end - 0x140000000]
                report['inputs'][str(path)] = sha(path)
                report['functions'][hex(begin)] = {'end': hex(end), 'sha256': hashlib.sha256(code).hexdigest()}
            for row in manifest['tables']:
                va, code = int(row['va'], 16), bytes.fromhex(row['bytes_hex'])
                assert db.bytes.get_bytes_at(va, len(code)) == code == raw[va - 0x140000000:va - 0x140000000 + len(code)]
                report['tables'][hex(va)] = {'bytes': len(code), 'sha256': hashlib.sha256(code).hexdigest()}
        for label, va in (('indexedAppend', 0x1407747B0), ('sortedInsert', 0x140775690),
                          ('pointerInsert', 0x140769650), ('pointerResize', 0x14073FEA0)):
            f = db.functions.get_at(va)
            assert f and f.start_ea == va and f.end_ea - va < 16384
            code = db.bytes.get_bytes_at(va, f.end_ea - va)
            assert code == raw[va - 0x140000000:f.end_ea - 0x140000000]
            report['capacity_chain'].append({'label': label, 'va': hex(va), 'end': hex(f.end_ea), 'bytes_hex': code.hex(),
                'disassembly': db.functions.get_disassembly(f), 'pseudocode': db.functions.get_pseudocode(f).to_text()})
        report['capacity_conclusion'] = 'C124E0 passes Group+180h to 7747B0 -> 775690 -> 769650: data+30h, int32 capacity+38h/count+3Ch. 73FEA0 resizes 8-byte entries and stores int32 capacity. Thus Group data1B0/capacity1B8/count1BC; no standalone helper-call or allocation-failure claim.'
        report['status'] = 'passed_complete_control_functions_current_ida'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return {'status': report['status']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out / 'tool.py')
    report = {'status': 'incomplete', 'inputs': {}, 'commands': [], 'sources': {}, 'limits': [
        'Reuses original scoped actual native operations; no new model calls or universal lifetime/observer/audio proof.',
        'Shared host protected call is separately signed off in thunk-errors/replay-v2; no malformed setPoints atomicity or arbitrary transforms inferred.']}

    def load(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))

    def replace_once(sequence, old, new):
        at = [i for i in range(len(sequence)) if sequence[i:i + len(old)] == old]
        assert len(at) == 1, old[:12]
        i = at[0]
        return sequence[:i] + new + sequence[i + len(old):]

    try:
        ida = load(BATCH / 'ida-complete/report.json')
        assert ida['status'] == 'passed_complete_control_functions_current_ida'
        assert Path(ida['idb']).resolve() == ROOT / 'captures/synthv-unpacked-fixed.exe.i64'
        assert sha(ida['image']) == ida['image_sha256']
        for path, digest in ida['inputs'].items():
            assert sha(path) == digest
        shared = load(ROOT / 'captures/revalidation-20261019/thunk-errors/replay-v2/report.json')
        assert shared['status'] == 'passed_shared_thunk_replacement_and_raw_terminals'
        assert sha(ROOT / 'sdk/backend/live/sv_thunk.c') == shared['sources']['sdk/backend/live/sv_thunk.c']
        build_path = OLD / 'control-transient-v1/helper-v1/report.json'
        build = load(build_path)
        assert build['status'] == 'passed' and all(x['exit'] == 0 for x in build['commands'])
        frozen = {}
        for row in build['sources']:
            assert sha(row['snapshot']) == row['sha256']
            frozen[row['path']] = Path(row['snapshot'])
        for row in build['outputs']:
            assert sha(row['path']) == row['sha256']
        headers = [p for p in frozen if p.startswith('adapter/tests/probe_pitch_control_')]
        assert len(headers) == 4
        used = set()
        for path in headers:
            old, now = frozen[path].read_text(encoding='utf8'), (ROOT / path).read_text(encoding='utf8')
            assert tokens(old) == tokens(now), path
            used.update(tokens(old))
        old = without_comments(frozen['sdk/backend/live/sv_thunk.c'].read_text(encoding='utf8'))
        before_protection = subprocess.check_output(['git', 'show', '9c3267e:sdk/backend/live/sv_thunk.c'], cwd=ROOT, text=True, encoding='utf8')
        assert old.count('static uintptr_t sv_thunk_intern_id(') == 1
        assert tokens(old.replace('static uintptr_t sv_thunk_intern_id(', 'uintptr_t sv_thunk_intern_id(')) == tokens(before_protection)
        used.update(tokens(old))
        layout = 'sdk/backend/live/sv_layout.h'
        old, now = (without_comments(p.read_text(encoding='utf8')) for p in (frozen[layout], ROOT / layout))
        macros = lambda text: dict(re.findall(r'^#define[ \t]+(\w+)[ \t]+([^\r\n]+)', text, re.M))
        previous, current = macros(old), macros(now)
        for name in sorted(used & previous.keys()):
            assert tokens(previous[name]) == tokens(current[name]), name
        fn = lambda text: {m[1]: m[0] for m in re.finditer(r'typedef[^;]*\(\s*\*\s*(Sv\w+)\s*\)[^;]*;', text)}
        previous, current = fn(old), fn(now)
        for name in sorted(used & previous.keys()):
            assert tokens(previous[name]) == tokens(current[name]), name
        for name in ('SvThunkVar', 'SvThunkBorrowedArray', 'SvThunkEntry', 'SvThunkRawWrapper', 'SvThunkHandle', 'SvThunkContext', 'SvThunkClosure'):
            def declaration(text):
                end = re.search(r'\}\s*' + name + r'\s*;', text).end()
                return tokens(text[text.rfind('typedef ', 0, end):end])
            assert declaration(old) == declaration(now), name
        for name in ('sv_thunk_arity_known_accepts', 'sv_thunk_arity_accepts'):
            assert function_tokens(frozen['sdk/backend/live/sv_thunk_tables.h'], name) == function_tokens(ROOT / 'sdk/backend/live/sv_thunk_tables.h', name)
        assert tokens(frozen['sdk/backend/live/sv_thunk_tables.h'].read_text()) == tokens((ROOT / 'sdk/backend/live/sv_thunk_tables.h').read_text())
        internal = 'sdk/backend/live/sv_internal.h'
        for name in ('SvThunkKind',):
            def kind(path):
                text = without_comments(path.read_text(encoding='utf8'))
                end = re.search(r'\}\s*' + name + r'\s*;', text).end()
                return tokens(text[text.rfind('typedef ', 0, end):end])
            assert kind(frozen[internal]) == kind(ROOT / internal)
        # Used public C signatures remain identical; new optional diagnostic
        # exports in the root helper do not change any Control operation.
        public = 'sdk/include/sv_sdk.h'
        old_public, now_public = (without_comments(p.read_text(encoding='utf8')) for p in (frozen[public], ROOT / public))
        for name in sorted(x[4:] for x in used if x.startswith('api_sv_')):
            pattern = r'^[^;{}\n]*\b' + name + r'\s*\([^;{}]*\)\s*;'
            assert tokens(re.search(pattern, old_public, re.M).group()) == tokens(re.search(pattern, now_public, re.M).group()), name
        root = 'adapter/tests/probe_track_removal_native.c'
        for name in ('read_host', 'history_read', 'text', 'begin_main', 'finish_main', 'argument_main'):
            assert function_tokens(frozen[root], name) == function_tokens(ROOT / root, name), name
        # Catalogue entries are generated and must preserve the exact selected
        # table, accepted arity and return family of the compiled producer.
        table = (ROOT / 'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf8')
        names = set(re.findall(r'"((?:PitchControl(?:Point|Curve)|NoteGroup)\.[^"]+)"', '\n'.join(frozen[x].read_text(encoding='utf8') for x in headers)))
        names.update(('SV.create', 'NoteGroup.addPitchControl', 'NoteGroup.removePitchControl'))
        from extract_pitch_control_mutations_ida import METHODS
        names.update(METHODS)
        old_table = frozen['sdk/backend/live/sv_thunk_tables.c'].read_text(encoding='utf8')
        for name in names:
            pattern = r'\{\s*"' + re.escape(name) + r'"[^\n]+\}'
            assert tokens(re.search(pattern, old_table).group()) == tokens(re.search(pattern, table).group()), name
        from verify_structured_boundary_evidence import exports
        owner = load(ROOT / 'captures/revalidation-20261019/thunk-errors/deployment/report.json')
        assert sha(ROOT / 'adapter/dwmapi.dll') == owner['installed_after_sha256']
        available = set(exports(ROOT / 'adapter/dwmapi.dll'))
        report['source_evolution'] = []
        # Preprocessing the original feature flags excludes later optional
        # branches. Compare every original Control helper and its GUI snapshot.
        for domain, stage in zip(DOMAINS, ('native-build-v2', 'native-build-v1', 'native-build-v1', 'helper-v1')):
            producer = load(OLD / domain / stage / 'report.json')
            assert producer['status'] == 'passed' and all(x['exit'] == 0 for x in producer['commands'])
            original = {}
            for row in producer['sources']:
                assert sha(row['snapshot']) == row['sha256']
                original[row['path']] = Path(row['snapshot'])
            for row in producer['outputs']:
                assert sha(row['path']) == row['sha256']
            flags = [x for x in producer['commands'][0]['argv'] if x.startswith('-D')]
            paths = []
            for label, base, source in (('old', original[public].parents[2], original[root]), ('current', ROOT, ROOT / root)):
                target = out / (domain + '-' + label + '.i')
                command = ['gcc', '-E', '-P'] + flags + ['-I', str(base / 'sdk/include'), '-I', str(base / 'sdk/backend/live'),
                           '-I', str(base / 'sdk/third_party/yyjson'), str(source)]
                run = subprocess.run(command, capture_output=True, text=True, encoding='utf8', timeout=60)
                assert run.returncode == 0, run.stderr
                target.write_text(run.stdout, encoding='utf8')
                paths.append(target)
            original_functions = []
            for path, snapshot in original.items():
                if path.startswith('adapter/tests/probe_pitch_control_'):
                    original_functions += re.findall(r'^static\s+[^;{}\n]+?\b(\w+)\([^;{}]*\)\s*\{', without_comments(snapshot.read_text()), re.M)
            changes = []
            for name in original_functions + ['snapshot_main']:
                try:
                    expected = function_tokens(paths[0], name)
                except ValueError:  # Not compiled under these original flags.
                    continue
                actual = function_tokens(paths[1], name)
                if name == 'pc_invoke' and domain == 'pitch-control-mutations-v1':
                    expected = replace_once(expected, tokens('return e ?'), tokens('return sv_thunk_arity_known_accepts(e,argc) ?'))
                    changes.append('Known-arity admission accepts original getter0/setter1/factory2 calls.')
                if name == 'pc_pending_run' and domain == 'pending-edit-v1':
                    expected = replace_once(expected, tokens('_Bool child=!strcmp(mode,"pending-child"),reject=!strcmp(mode,"pending-reject");'),
                        tokens('_Bool transform=!strcmp(mode,"pending-transform"); _Bool child=!strcmp(mode,"pending-child")||transform,reject=!strcmp(mode,"pending-reject");'))
                    anchor = 'int status=pc_pending_phase(c,group,index,"beforePrepare");_Bool prepared=0,committed=0;'
                    expected = replace_once(expected, tokens(anchor), tokens(anchor + 'if(status==SV_OK&&transform){status=api_sv_project_new_undo_record(c->cap->project);yyjson_mut_obj_add_int(c->cap->doc,c->out,"boundaryStatus",status);}'))
                    anchor = 'if(status==SV_OK&&reject){status=pc_pending_lua(c);g_sessionEnv=api_sv_session_env();if(status==SV_OK)status=pc_pending_phase(c,group,index,"afterRejection");}'
                    expected = replace_once(expected, tokens(anchor), tokens(anchor + 'for(int step=1;status==SV_OK&&transform&&step<=2;step++){status=pc_pending_transform(c,group,index,step);if(status==SV_OK)status=pc_pending_phase(c,group,index,step==1?"transformed1":"transformed2");}'))
                    changes.append('Added transform flag/branches are false for original child/note/reject modes; transform path has separate retained acceptance.')
                assert expected == actual, (domain, name)
            before, after = (function_tokens(path, 'load_api') for path in paths)
            required = {x[4:] for x in after if x.startswith('api_sv_')}
            previous = {x[4:] for x in before if x.startswith('api_sv_')}
            assert required <= available and previous <= required
            for name in required - previous:
                block = f'api_{name}=(__typeof__(&{name}))(uintptr_t)GetProcAddress(adapter,"{name}");if(!api_{name})return 0;'
                after = replace_once(after, tokens(block), [])
            assert after == before, (domain, 'load_api')
            report['source_evolution'].append({'domain': domain, 'flags': flags, 'changes': changes,
                'additional_resolved_exports': sorted(required - previous), 'preprocessed': {str(path): sha(path) for path in paths}})
        report['sources'] = {path: sha(ROOT / path) for path in headers + [layout, root, 'sdk/backend/live/sv_thunk.c', 'sdk/backend/live/sv_thunk_tables.c', 'sdk/backend/live/sv_thunk_tables.h', public]}
        # Re-run the existing independent raw-record/file/history oracles;
        # their original scope and failures remain in their own directories.
        jobs = [
            ('pitch-control-mutations-v1', 'verify_pitch_control_mutations_static.py', None),
            ('pitch-control-setters-v1', 'verify_pitch_control_setters_static.py', None),
            ('pending-edit-v1', 'verify_control_pending_static.py', None),
            ('control-transient-v1', 'verify_control_transient_static.py', None),
            ('pitch-control-mutations-v1', 'verify_pitch_control_collections.py', 'reads-live-v2'),
            ('pitch-control-mutations-v1', 'verify_pitch_control_collections.py', 'live-v1'),
            ('pitch-control-setters-v1', 'verify_pitch_control_setters_live.py', 'reads-live-v1'),
            ('pitch-control-setters-v1', 'verify_pitch_control_setters_live.py', 'live-v1'),
            ('pending-edit-v1', 'verify_control_pending_live.py', 'reads-live-v1'),
            ('pending-edit-v1', 'verify_control_pending_live.py', 'live-v1'),
            ('control-transient-v1', 'verify_control_transient_live.py', 'live-v1'),
        ]
        for domain, tool, live in jobs:
            target = OLD / domain / ('current-20261019-' + (live or 'static'))
            command = [sys.executable, '-X', 'utf8', str(ROOT / 'tools' / tool), '--out', str(target)]
            if live:
                command += ['--live', str(OLD / domain / live / 'report.json')]
            if target.exists():
                assert sha(target / 'tool.py') == sha(ROOT / 'tools' / tool)
                proof = load(target / 'report.json')
                for row in proof['inputs']:
                    assert sha(row['path']) == row['sha256']
                report['commands'].append({'argv': command, 'exit': 0, 'reused_unchanged_oracle': True})
            else:
                result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf8', timeout=90)
                report['commands'].append({'argv': command, 'exit': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
                result.check_returncode()
            proof = load(target / 'report.json')
            assert proof['status'].startswith('passed_') and all(x['passed'] for x in proof['checks'])
        report['status'] = 'passed_current_control_consumers_and_retained_crud'
    except Exception as exc:
        report['failure'] = repr(exc)
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
