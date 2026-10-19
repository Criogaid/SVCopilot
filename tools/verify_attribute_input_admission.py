"""Replay raw admission requests/native headers and fixed expected values offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import re
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens
from verify_model_scalars import compare_scalar_abi

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'
VT = 0x1415C6048
OBJECT = 0x1415C38B0
DOUBLE = 0x1415C1000
BOOL = 0x1415C3930
STRING = 0x1415C3A50
ARRAY = 0x1415C0E50


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fixed_input_tokens(path):
    """Map only fixed0/1 guard spelling to the prior entry/arity expression."""
    code=without_comments(Path(path).read_text(encoding='utf-8'))
    code=re.sub(r'!sv_thunk_arity_is_exact\((\w+),\s*([01])\)',r'!\1||\1->arity!=\2',code)
    return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',code)


def current_input_consumers(build, out):
    """Verify dictionary/thunk consumers without replaying host operations."""
    report={'status':'incomplete','checks':[],'inputs':[],
            'limits':['Scoped native diagnostic dictionary paths, not a public typed C attribute/scale API or nested JSON input contract.',
                      'Snapshot/control additions are not asserted identical; old raw model/history evidence is replayed separately.']}
    def check(label,value):
        report['checks'].append(dict(label=label,passed=bool(value)))
        if not value:raise AssertionError(label)
    try:
        proof=json.loads((build/'report.json').read_bytes())
        check('retained strict build',proof['status']=='passed' and all(c['exit']==0 for c in proof['commands']))
        report['inputs'].append(dict(path=str(build/'report.json'),sha256=sha(build/'report.json')))
        for row in proof['sources']+proof['outputs']:
            check('retained actual source/artifact '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        frozen={r['path']:Path(r['snapshot']) for r in proof['sources']};used=set()
        for relative,previous in frozen.items():
            if relative.startswith('adapter/tests/') and previous.suffix=='.h':
                current=fixed_input_tokens(ROOT/relative);old=fixed_input_tokens(previous)
                check('dictionary consumer '+relative,current==old);used.update(old)
        # Only storage visibility changed; the entire thunk implementation,
        # including borrowed wrapper vtables and release paths, stays equal.
        relative='sdk/backend/live/sv_thunk.c';old=without_comments(frozen[relative].read_text(encoding='utf-8'))
        current=without_comments((ROOT/relative).read_text(encoding='utf-8'))
        check('intern visibility only',old.count('static uintptr_t sv_thunk_intern_id(')==1 and current.count('uintptr_t sv_thunk_intern_id(')==1)
        old=old.replace('static uintptr_t sv_thunk_intern_id(','uintptr_t sv_thunk_intern_id(')
        check('complete thunk source unchanged',re.findall(r'\S',old)==re.findall(r'\S',current))
        used.update(re.findall(r'\b\w+\b',old))
        root=build/'src'
        compare_scalar_abi(root,used,lambda label,a,b:check(label,a==b))
        for name in ('sv_memory_readable','sv_is_valid_ptr','sv_is_host_object'):
            if name in used or name=='sv_is_valid_ptr':
                check('used pointer guard '+name,function_tokens(ROOT/'sdk/backend/live/sv_layout.h',name)==function_tokens(frozen['sdk/backend/live/sv_layout.h'],name))
        alias=r'^#define[ \t]+is_valid_ptr[ \t]+([^\r\n]+)'
        check('pointer guard alias',re.search(alias,(ROOT/'sdk/backend/live/sv_internal.h').read_text(encoding='utf-8'),re.M)[1].split()==re.search(alias,frozen['sdk/backend/live/sv_internal.h'].read_text(encoding='utf-8'),re.M)[1].split())
        # All original plain structs/enums in the thunk boundary keep their
        # complete declarations; unrelated new helpers do not hide ABI drift.
        for relative in ('sdk/backend/live/sv_internal.h','sdk/backend/live/sv_layout.h'):
            old=without_comments(frozen[relative].read_text(encoding='utf-8'))
            current=without_comments((ROOT/relative).read_text(encoding='utf-8'))
            for match in re.finditer(r'typedef\s+(?:struct|enum|union)\s*\{[^{}]*\}\s*(\w+)\s*;',old):
                if match[1] not in used:continue
                pattern=r'typedef\s+(?:struct|enum|union)\s*\{[^{}]*\}\s*'+match[1]+r'\s*;'
                check('used complete aggregate '+match[1],re.search(pattern,current).group().split()==match.group().split())
        expected='sv_thunk_arity_is_exact(const SvThunkTableEntry* e, int count) { return e && count >= 0 && e->arity_min == count && e->arity_max == count; }'
        check('exact guard semantics',function_tokens(ROOT/'sdk/backend/live/sv_thunk_tables.h','sv_thunk_arity_is_exact')==re.findall(r'\w+|[^\w\s]',expected))
        tables=json.loads((ROOT/'captures/thunk-tables.json').read_bytes());generated=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
        for name,count in (('Note.getAttributes',0),('Note.setAttributes',1),('NoteGroup.getScale',0)):
            check('fixed catalogue range '+name,re.search(r'\{ "'+name+r'", '+re.escape(tables[name])+r'ULL, '+str(count)+', '+str(count)+r', NULL \}',generated) is not None)
            original=re.search(r'\{ "'+name+r'", (0x[0-9a-fA-F]+)ULL, '+str(count)+r', NULL \}',frozen['sdk/backend/live/sv_thunk_tables.c'].read_text(encoding='utf-8'))
            check('same compiled closure table '+name,original is not None and int(original[1],16)==int(tables[name],16))
        report['status']='passed_current_native_dictionary_consumers'
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'])))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--live', type=Path); mode.add_argument('--current-build',type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(ROOT/'captures' if a.current_build else BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
    if a.current_build:return current_input_consumers(a.current_build.resolve(),out)
    r = {'status': 'incomplete', 'checks': [], 'inputs': [], 'counts': {'nodes': 0, 'doubles': 0, 'bools': 0, 'strings': 0, 'arrays': 0},
         'limits': ['Scoped raw fixed-input admission only; not setter, undo/dirty, native input-copy lifetime or per-atomic release proof.']}
    def check(label, ok):
        r['checks'].append({'label': label, 'passed': bool(ok)}); assert ok, label
    def read(path, wanted=None):
        path = Path(path).resolve(); digest = sha(path)
        if wanted: check('digest ' + str(path), digest == wanted)
        r['inputs'].append({'path': str(path), 'sha256': digest}); return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        live = read(a.live);numeric_matrix=live.get('matrix','basic')=='bounds';r['matrix']='bounds' if numeric_matrix else 'basic'
        check('closed admission report', live['status'] == ('passed_numeric_attribute_input_admission' if numeric_matrix else 'passed_fixed_attribute_input_admission') and live['restored'] and live['pending_remote_completion'] is False)
        check('controller checks', all(row['passed'] for row in live['checks']))
        for row in live['inputs']: read(row['path'], row['sha256'])
        build = next(read(row['path'], row['sha256']) for row in live['inputs'] if Path(row['path']).parent.name==('bounds-native-build-v1' if numeric_matrix else 'input-native-build-v1'))
        check('dedicated feature', build['features'] == (['attribute-input-admission','attribute-write'] if numeric_matrix else ['attribute-input-admission']) and build['status'] == 'passed')
        for row in build['sources'] + build['outputs']: check('frozen source/output ' + row['path'], sha(row.get('snapshot', row['path'])) == row['sha256'])
        check('standalone failure cleanup passed', len(build['commands']) == 4 and all(row['exit'] == 0 for row in build['commands']) and
              ('94 acquisition failures; failures=0' if numeric_matrix else '48 acquisition failures; failures=0') in build['commands'][1]['stdout'])
        static = next(read(row['path'], row['sha256']) for row in live['inputs'] if row['path'].endswith('input-static-replay-v1\\report.json'))
        check('static evidence checks', static['status'] == 'passed_static_attribute_input_abi' and all(row['passed'] for row in static['checks']))
        for row in static['inputs']: check('static retained source ' + row['path'], sha(row['path']) == row['sha256'])
        builder_row = next(row for row in static['inputs'] if Path(row['path']).name == 'attributeBuilder.json')
        builder = read(builder_row['path'], builder_row['sha256'])
        code = bytes.fromhex(builder['bytes_hex']); offset = 0x140BCCD2F - int(builder['va'], 16)
        check('official builder DynamicObject lea opcode', code[offset:offset + 3] == b'\x48\x8d\x05')
        dictionary_vt = 0x140BCCD2F + 7 + struct.unpack_from('<i', code, offset + 3)[0]
        check('official builder DynamicObject vtable target', dictionary_vt == 0x1415C55F0)
        check('native step order', [row['label'] for row in live['steps']] == (['baseline','finite-bounds','quiet-nan','final'] if numeric_matrix else ['baseline', 'full', 'unicode', 'sparse', 'empty-array', 'empty-object', 'final']))
        baseline = None
        numeric = dict(zip(('rTone', 'rIntonation', 'dF0VbrMod', 'expValueX', 'expValueY', 'cTimeDispersion', 'cPhraseTailDispersion', 'cPitchDispersion'), (.125, -.25, .375, -.5, .625, -.75, .875, 1.25)))
        pv = [dict(zip(('leftOffset', 'position', 'activity', 'strength'), values)) for values in ((-.125, .25, .5, -.75), (.375, .625, .875, 1.))]
        for step in live['steps']:
            label = step['label']; q = read(step['request'], step['request_sha256']); v = read(step['output'], step['output_sha256'])
            check(label + ' action', q['action'] == ('read' if label in ('baseline', 'final') else 'attributes') and not q.get('explicit', False))
            check(label + ' driver terminal', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label + ' status/GUI', v['snapshotValid'] and all(v[k] == 0 for k in ('setupStatus', 'status', 'cleanupStatus')) and
                  v['guiBefore'] == v['guiAfter'] != v['worker'] and v['pid'] == live['pid'])
            check(label + ' static loaded ranges', q['ranges'] == static['ranges'] and len(v['loadedByteChecks']) == len(q['ranges']))
            for actual, expected in zip(v['loadedByteChecks'], q['ranges']): check(label + ' exact bytes ' + expected['label'], actual['match'] and actual['actualHex'] == expected['hex'])
            if baseline is None: baseline = {key: v['before'][key] for key in ('tracks', 'history', 'current')}
            for side in ('before', 'after'):
                for key in baseline: check(label + ' ' + side + ' unchanged ' + key, v[side][key] == baseline[key])
            if label in ('baseline', 'final'): continue
            info = v['attributeAdmission']; check(label + ' input GUI/status', info['gui'] == v['guiBefore'] and info['status'] == 0)
            full = label in ('full', 'unicode','finite-bounds','quiet-nan')
            if numeric_matrix:check(label+' GUI invalid exception masked',bool(info['mxcsr']&128))
            numbers=numeric;phones=pv
            if label=='finite-bounds':
                numbers=dict(zip(numeric,(-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5)))
                phones=[dict(zip(pv[0],row)) for row in ((-2.5,-2.,2.,-2.),(2.5,2.,-2.,2.))]
            if label=='quiet-nan':
                numbers={k:float('nan') for k in numeric};phones=[{k:float('nan') for k in p} for p in pv]
            check(label + ' owned key/String cleanup', (info['keysCreated'], info['keysReleased'], info['stringsCreated'], info['stringsReleased']) ==
                  ((21, 21, 2, 2) if full else (0, 0, 0, 0) if label == 'empty-object' else (1, 1, 0, 0)))
            check(label + ' borrow lifetime', info['borrowedInputUnchanged'] and info['borrowedInputPoisoned'])
            check(label + ' node count', len(info['nodes']) == (3 if full else 1))
            for node in info['nodes']:
                r['counts']['nodes'] += 1
                vt, refs, entries, capacity, count = struct.unpack('<QQQii', bytes.fromhex(node['headerHex']))
                check(label + ' DynamicObject header', vt == dictionary_vt and refs == 0 and entries != 0 and capacity == 13 and count == len(node['entries']) and node['typed'] == node['address'])
                expected = dict(numbers, muted=True, evenSyllableDuration=False,
                                languageOverride='测试-🎵' if label == 'unicode' else 'mandarin', phonesetOverride='xsampa', phonemes=None) if full and node['index'] == 0 else phones[node['index'] - 1] if full else \
                           {'rTone': .125} if label == 'sparse' else {'phonemes': None} if label == 'empty-array' else {}
                check(label + ' keys unique and exact', len(node['entries']) == len(expected) and {e['key'] for e in node['entries']} == set(expected))
                for e in node['entries']:
                    wanted = expected[e['key']]
                    if isinstance(wanted, bool):
                        r['counts']['bools'] += 1; check(label + ' native bool ' + e['key'], e['tag'] == BOOL and e['value'] == int(wanted) and e['nativeBool'] == int(wanted))
                    elif isinstance(wanted, float):
                        r['counts']['doubles'] += 1
                        if math.isnan(wanted):check(label+' native qNaN bits '+e['key'],e['tag']==DOUBLE and e['value']==e['nativeNumberBits']==0x7ff8000000000000 and e['nativeClass']=='quiet-nan' and 'nativeNumber' not in e)
                        else:check(label + ' native double ' + e['key'], e['tag'] == DOUBLE and struct.unpack('<d', struct.pack('<Q', e['value']))[0] == wanted and e['nativeNumber'] == wanted)
                        if numeric_matrix:check(label+' exact native return bits '+e['key'],e['nativeNumberBits']==e['value'])
                    elif isinstance(wanted, str):
                        r['counts']['strings'] += 1; check(label + ' native String ' + e['key'], e['tag'] == STRING and e['returnIsOutput'] and e['sameTextPointer'] and e['nativeString'] == wanted and e['copyReleased'])
                    else:
                        r['counts']['arrays'] += 1
                        vt, refs, pad, elements, capacity, count = struct.unpack('<QIIQii', bytes.fromhex(e['arrayHex']))
                        check(label + ' native array header', e['tag'] == ARRAY and vt == VT and refs == pad == 0 and elements != 0 and capacity == 2 and
                              count == (2 if full else 0) and e['count'] == count and e['capacity'] == capacity and e['nativeArrayHeader'] == e['expectedHeader'] == e['arrayAddress'] + 16)
                        check(label + ' array elements', len(e['elements']) == count)
                        for n, child in enumerate(e['elements']): check(label + ' child identity ' + str(n), child['tag'] == OBJECT and child['value'] == info['nodes'][n + 1]['address'])
        check('expected counts', r['counts'] == ({'nodes':6,'doubles':32,'bools':4,'strings':4,'arrays':2} if numeric_matrix else {'nodes': 9, 'doubles': 33, 'bools': 4, 'strings': 4, 'arrays': 3}))
        r['status'] = 'passed_raw_numeric_attribute_input_admission' if numeric_matrix else 'passed_raw_fixed_attribute_input_admission'
    finally: (out / 'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': r['status'], 'checks': len(r['checks']), 'counts': r['counts']}))


if __name__ == '__main__': main()
