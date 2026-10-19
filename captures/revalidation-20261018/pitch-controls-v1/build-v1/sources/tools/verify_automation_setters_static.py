"""Replay byte evidence, scoped static claims and raw definition getter reads.

No host calls. Does not accept controller booleans as getter correctness proof.
This stage explicitly leaves the legacy public setters unfixed/unverified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/automation-setters-v1'
BASE = 0x140000000


def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--live', type=Path)
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--sources', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'evidence': [],
              'limits': ['Static contracts and sample definition/point reads only.',
                         'Legacy public Automation setters remain unfixed and not executed.',
                         'No new live add/remove/no-op, invalid-domain, overlay or history proof.']}

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition: raise AssertionError(label)

    def evidence(path):
        report['evidence'].append({'path': str(Path(path).resolve()), 'sha256': sha(path)})
        return load(path)

    def f32(value): return struct.unpack('<f', struct.pack('<f', value))[0]

    try:
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative input hash', hashlib.sha256(image).hexdigest() ==
              'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        functions = {}
        calls = {}
        for directory in ('static-v1', 'static-v2', 'static-v3'):
            index = evidence(BATCH / directory / 'index.json')
            check(directory + ' authoritative identity', index['input_sha256'] == hashlib.sha256(image).hexdigest())
            for row in index['functions']:
                e = evidence(BATCH / directory / (row['label'] + '.json'))
                start, end = int(e['va'], 16), int(e['end_va'], 16)
                body = bytes.fromhex(e['bytes_hex'])
                check(e['label'] + ' complete image bytes', body == image[start-BASE:end-BASE])
                functions[e['label']] = e
                direct = []
                for instruction in e['instructions']:
                    offset = int(instruction['ea'], 16)-start
                    check(e['label'] + ' addressed instruction within body', 0 <= offset < len(body))
                    if instruction['text'].split(';')[0].strip().startswith('call ') and body[offset] == 0xE8:
                        direct.append(start+offset+5+struct.unpack_from('<i', body, offset+1)[0])
                calls[e['label']] = direct
            for table in index['tables']:
                va = int(table['va'], 16)
                raw = bytes.fromhex(table['bytes_hex'])
                check(directory + '/' + hex(va) + ' table bytes', raw == image[va-BASE:va-BASE+len(raw)])
                check(directory + '/' + hex(va) + ' table slot decoding',
                      table['slots'] == [hex(x[0]) for x in struct.iter_unpack('<Q', raw)])
        check('twenty complete functions', len(functions) == 20)

        def insn(label, ea, expected):
            rows = {int(x['ea'], 16): re.sub(r'\s+', ' ', x['text'].split(';')[0].strip())
                    for x in functions[label]['instructions']}
            check(label + '/' + hex(ea) + ' ' + expected, rows.get(ea) == expected)

        def has_call(label, target):
            check(label + ' direct rel32 call ' + hex(target), target in calls[label])

        for name, body, closure in (('add', 0x140BB7730, 0x140B8B830), ('remove', 0x140BB7470, 0x140B8B8E0),
                                   ('removeAll', 0x140BB7240, 0x140B8B990), ('getDefinition', 0x140BB8F90, 0x140B8B360)):
            has_call(name+'Closure', body)
            check(name + ' exact closure identity', int(functions[name+'Closure']['va'], 16) == closure)
        insn('addBody', 0x140BB7866, 'cvtsd2ss xmm2, xmm0')
        insn('addBody', 0x140BB786A, 'mov r9b, 1')
        has_call('addBody', 0x140BE40C0)
        insn('addOneCore', 0x140BE40CF, 'movzx edi, r9b')
        insn('addOneCore', 0x140BE40D3, 'movaps xmm6, xmm2')
        insn('addOneCore', 0x140BE4132, 'setnz bl')
        insn('addOneCore', 0x140BE4140, 'movzx eax, bl')
        has_call('addOneCore', 0x140BE1900)
        has_call('removeBody', 0x140BE2F30)
        has_call('removeBody', 0x140BE3D80)
        insn('removeBody', 0x140BB760B, 'cmovl rbx, rax')
        has_call('removeOneCore', 0x140BE1540)
        insn('removeOneCore', 0x140BE2F71, 'mov r8b, 1')
        insn('removeOneCore', 0x140BE2F83, 'setnz bl')
        insn('removeOneCore', 0x140BE2F91, 'movzx eax, bl')
        insn('addPointsCore', 0x140BE19DE, 'comiss xmm7, xmm6')
        insn('addPointsCore', 0x140BE19E8, 'minss xmm7, xmm6')
        insn('addPointsCore', 0x140BE1A04, 'jge short loc_140BE1A0C')
        insn('addPointsCore', 0x140BE1A25, 'jl short loc_140BE1A8C')
        insn('addPointsCore', 0x140BE1A31, 'ucomiss xmm6, xmm7')
        insn('addPointsCore', 0x140BE1A34, 'jp short loc_140BE1A3C')
        insn('addPointsCore', 0x140BE1A82, 'movss dword ptr [rbx+28h], xmm7')
        insn('addPointsCore', 0x140BE1B63, 'inc r13d')
        insn('addPointsCore', 0x140BE1D85, 'mov eax, r13d')
        for label in ('addPointsCore', 'removeKeysCore'):
            has_call(label, 0x140D9B120)
            has_call(label, 0x140C17830)
        insn('removeRangeCore', 0x140BE3DF4, 'jge short loc_140BE3DFC')
        insn('removeRangeCore', 0x140BE3E14, 'jge short loc_140BE3E1C')
        insn('removeRangeCore', 0x140BE3E31, 'cmp r15, r12')
        has_call('clearCore', 0x140C17830)
        has_call('clearCore', 0x140D9B120)
        has_call('removeAllBody', 0x140BE3B60)
        has_call('getDefinitionBody', 0x140706CD0)
        has_call('getDefinitionBody', 0x1407070E0)
        insn('definitionCtor', 0x140706DDA, 'imul rdx, rax, 38h')
        insn('definitionCtor', 0x140706F17, 'movss dword ptr [r14+18h], xmm7')
        insn('definitionCtor', 0x140706F1D, 'movss dword ptr [r14+1Ch], xmm8')
        insn('definitionCtor', 0x140706F4B, 'movss dword ptr [r14+34h], xmm6')
        insn('pointsActionCtor', 0x140C17878, 'mov byte ptr [rbx+40h], 1')
        insn('pointsActionCtor', 0x140C17886, 'lea rsi, [rbx+48h]')
        insn('pointsActionCtor', 0x140C178B1, 'lea r15, [rbx+58h]')
        for label, first, second in (('pointsActionRedo', 0x140C137E7, 0x140C138A1),
                                     ('pointsActionUndo', 0x140C13A67, 0x140C13B21)):
            insn(label, first, 'mov rbx, [rsi+58h]' if 'Redo' in label else 'mov rbx, [rsi+48h]')
            insn(label, second, 'mov rbx, [rsi+48h]' if 'Redo' in label else 'mov rbx, [rsi+58h]')
            has_call(label, 0x140BE1540)
            has_call(label, 0x140BE1900)

        before = BATCH / 'before-v1'
        manifest = evidence(before / 'manifest.json')
        for row in manifest:
            check('retained before ' + row['path'], sha(before / row['path']) == row['sha256'])
        relative = 'sdk/backend/live/sv_layout.h'
        def macros(path):
            return {key: value.strip() for key, value in re.findall(
                r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',
                without_comments(path.read_text(encoding='utf-8-sig')), re.M)}
        old_macros, new_macros = macros(before/relative), macros(ROOT/relative)
        check('374 macro values retained', old_macros == new_macros and len(new_macros) == 374)
        header = (ROOT/relative).read_text(encoding='utf-8-sig')
        typedef = 'typedef uint8_t (*SvHostAutomationAddFn)(void* automation,int64_t blick,float value,uint8_t record_undo);'
        check('effective signature layout-owned', typedef in header)
        new_without_type = header.replace(typedef, '')
        check('layout only comments and effective typedef',
              re.findall(r'\w+|[^\w\s]', without_comments(new_without_type)) == tokens(before/relative))
        for relative in ('sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_scalar_setters.cpp', 'sdk/include/sv_sdk.h'):
            check('no behavior/public token change ' + relative, tokens(ROOT/relative) == tokens(before/relative))

        if args.live:
            live_path = args.live.resolve()
            live = evidence(live_path/'report.json')
            check('live terminal success', live['status'] == 'passed_sample_definition_reads')
            memory = live['memory']
            tables = [bytes.fromhex(row['hex']) for row in memory if row['label'].startswith('definition table ')]
            check('stable complete live definition table', len(tables) == 2 and tables[0] == tables[1] and len(tables[0]) == 616)
            octets = {int(row['address'], 16): bytes.fromhex(row['hex']) for row in memory if len(row['hex']) == 2}
            def text_at(address):
                value = bytearray()
                for i in range(4096):
                    byte = octets[address+i]
                    if byte == b'\0': return value.decode('utf-8')
                    value.extend(byte)
                raise AssertionError('No terminal NUL')
            definitions = []
            for i in range(11):
                raw = tables[0][i*56:(i+1)*56]
                display, typename = struct.unpack_from('<QQ', raw, 8)
                definitions.append({'id': struct.unpack_from('<I', raw)[0], 'displayName': text_at(display),
                    'typeName': text_at(typename), 'range': list(struct.unpack_from('<ff', raw, 24)),
                    'defaultValue': struct.unpack_from('<f', raw, 52)[0]})
            check('raw table decoding', definitions == live['definitions'])
            for label, e in functions.items():
                matches = [row for row in memory if row['label'] == label]
                check('whole loaded bytes ' + label, len(matches) == 1 and matches[0]['hex'] == e['bytes_hex'] and matches[0]['address'] == e['va'])
            fixture = evidence(Path(live['fixture']['path']))
            check('file copy retained', sha(live['fixture']['path']) == live['fixture']['sha256'])
            library = {row['uuid']: row for row in fixture['library']}
            main_groups = {row['mainGroup']['uuid']: row['mainGroup'] for row in fixture['tracks']}
            groups = {**library, **main_groups}
            handles = {}
            definition_reads = point_reads = point_count = 0
            rows = [json.loads(line) for line in (live_path/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            check('raw RPC list retained', rows == live['calls'])
            for row in rows:
                request = row['request']; frame = json.loads(row['response']); value = frame['result']
                check('raw RPC envelope ' + str(request['id']), row['http_status'] == 200 and frame['id'] == request['id'] and 'error' not in frame)
                method, params = request['method'], request['params']
                if method == 'bridge.free':
                    check('free issued handle', params['handle'] in handles)
                    del handles[params['handle']]
                elif method == 'bridge.call':
                    name, args_ = params['method'], params['args']
                    receiver = handles.get(params.get('handle'))
                    binding = None
                    if name == 'getProject': binding = ('Project',)
                    elif name == 'getNumTracks': check('independent Track count', value == len(fixture['tracks']))
                    elif name == 'getNumNoteGroupsInLibrary': check('independent library count', value == len(library))
                    elif name == 'getTrack': binding = ('Track', args_[0]-1)
                    elif name == 'getGroupReference': binding = ('Ref', receiver[1], args_[0]-1)
                    elif name == 'getTarget':
                        check('only sample main refs', receiver[0] == 'Ref' and receiver[2] == 0)
                        binding = ('Group', fixture['tracks'][receiver[1]]['mainGroup']['uuid'])
                    elif name == 'getNoteGroup': binding = ('Library',)
                    elif name == 'getUUID':
                        if receiver[0] == 'Library':
                            check('independent library membership', value in library)
                            handles[params['handle']] = ('Group', value)
                        else: check('independent main UUID', value == receiver[1])
                    elif name == 'getParameter':
                        check('file contains parameter', args_[0] in groups[receiver[1]]['parameters'])
                        binding = ('Automation', receiver[1], args_[0])
                    elif name in ('getType', 'getDefinition', 'getAllPoints'):
                        check('curve receiver routing', receiver[0] == 'Automation')
                        kind = receiver[2]
                        if name == 'getType': check('file curve type', value == kind)
                        elif name == 'getDefinition':
                            candidates = [e for e in definitions if e['typeName'] == kind]
                            if kind.startswith('vocalMode_'):
                                candidates = [dict(e, displayName=kind[10:], typeName=kind) for e in definitions if e['id'] == 9]
                            check('unique definition source', len(candidates) == 1)
                            check('independent raw definition getter', value == {k:candidates[0][k] for k in ('displayName', 'typeName', 'range', 'defaultValue')})
                            definition_reads += 1
                        else:
                            flat = groups[receiver[1]]['parameters'][kind]['points']
                            expected = [[flat[i], f32(flat[i+1])] for i in range(0, len(flat), 2)]
                            check('independent file full point list', value == expected)
                            point_reads += 1; point_count += len(expected)
                    else: raise AssertionError('Unexpected method ' + name)
                    if binding:
                        handle = value['__handle__']
                        check('new unique live handle', type(handle) is int and handle not in handles)
                        handles[handle] = binding
                else: check('read-only outer method', method in ('session.status', 'sv_get_project_info'))
            check('all handles released', not handles)
            check('complete sample curve coverage', definition_reads == point_reads == 351 and point_count == 84)
            check('session bookkeeping unchanged', live['session_before'] == live['session_after'] and not live['session_after']['active'])
            check('exact owned survival', live['host_after_cleanup'] == {'alive': True, 'exit_code': None})
            report['live_counts'] = {'definition_reads': definition_reads, 'point_lists': point_reads,
                                     'points': point_count, 'raw_rpc': len(rows), 'loaded_functions': len(functions)}
        if args.checkpoint:
            checkpoint = evidence(args.checkpoint)
            check('saved readback checkpoint', checkpoint['status'] == 'saved_and_readback_passed')
            notes = evidence(checkpoint['notes_path'])
            check('saved notes hash', sha(checkpoint['notes_path']) == checkpoint['notes_sha256'])
            check('saved note count', len(notes['rows']) == checkpoint['readback_count'])
            for row in notes['rows']:
                check('annotation byte evidence ' + row['va'], sha(row['evidence']) == row['evidence_sha256'])
        if args.sources:
            sources = evidence(args.sources/'manifest.json')
            for row in sources:
                check('frozen source ' + row['path'], sha(args.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
        report['status'] = 'passed_static_and_sample_reads_with_unfixed_setters' if args.live else 'passed_static_with_unfixed_setters'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'live_counts': report.get('live_counts')}))


if __name__ == '__main__': main()
