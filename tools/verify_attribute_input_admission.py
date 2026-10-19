"""Replay raw admission requests/native headers and fixed expected values offline."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'
VT = 0x1415C6048
OBJECT = 0x1415C38B0
DOUBLE = 0x1415C1000
BOOL = 0x1415C3930
STRING = 0x1415C3A50
ARRAY = 0x1415C0E50


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out / 'tool.py')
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
