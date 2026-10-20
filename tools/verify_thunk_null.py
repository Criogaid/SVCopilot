"""Capture and replay the build131585 null-result boundary; never calls a host.

In authoritative IDA call capture(db, new_directory), then save the database.
CLI replays the captured whole functions and optional retained live oracle.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x140000000
FUNCTIONS = {
    'getNoteGroupClosure': 0x140B8FB90,
    'getNoteGroupBody': 0x140BA0280,
    'uuidLookup': 0x140BF0760,
    'varToLua': 0x140B835D0,
    'luaMethodCall': 0x140B82BB0,
    'scalarCleanup': 0x1407067D0,
    'scalarCopy': 0x1407FD4C0,
}


def capture(db, output):
    import ida_funcs
    import ida_bytes
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True)
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    report = dict(status='incomplete', image=str(image), image_sha256=sha(image),
                  idb=str(idb), functions=[], ranges=[], annotations=[])
    for label, address in FUNCTIONS.items():
        f = db.functions.get_at(address)
        assert f and f.start_ea == address and 0 < f.end_ea-address < 32768
        code = db.bytes.get_bytes_at(address, f.end_ea-address)
        assert code == raw[address-BASE:f.end_ea-BASE], label
        body = dict(va=hex(address), end_va=hex(f.end_ea), bytes_hex=code.hex(),
                    disassembly=db.functions.get_disassembly(f),
                    pseudocode=db.functions.get_pseudocode(f).to_text())
        path = out/(label+'.json')
        path.write_text(json.dumps(body, indent=2)+'\n', encoding='utf8')
        report['functions'].append(dict(label=label, path=str(path), sha256=sha(path)))
        report['ranges'].append(dict(label=label, address=address, hex=code.hex()))
    for label, address in [('nullTagPrefix', 0x1415C0ED0), ('voidTagPrefix', 0x1415C0CC0)]:
        code = db.bytes.get_bytes_at(address, 104)  # through copy+60, not full table
        assert code == raw[address-BASE:address-BASE+104]
        report['ranges'].append(dict(label=label, address=address, hex=code.hex()))
    notes = {
        0x140BA0280: 'RV build131585 null-result/static: complete BODY checked against flat-RVA PE. Numeric argument uses env index base and bounds; UUID String calls BF0760. Missing UUID returns tag1415C0ED0, value slot need not be initialized. This is a normal null result, not an InvocationError. Official Lua conversion B835D0 flags0/1 produces nil.',
        0x140B835D0: 'RV build131585 null-result/static: effective Win64 void(lua_State*, const Var*), no status return consumed. Complete bytes checked. Tag flags0 or1 branch writes Lua nil type byte0 at stack+8, advances top by16; does not inspect Var.value. Both VOID1415C0CC0 and NULL1415C0ED0 map to nil. B82BB0 invokes this after method result then cleans the owned Var.',
    }
    for address, note in notes.items():
        prior = ida_funcs.get_func_cmt(ida_funcs.get_func(address), True) or ''
        expected = prior if note in prior else prior+'\n'+note
        assert ida_funcs.set_func_cmt(ida_funcs.get_func(address), expected, True)
        assert ida_funcs.get_func_cmt(ida_funcs.get_func(address), True) == expected
        report['annotations'].append(dict(va=hex(address), text=note))
    # The two tag tables independently establish distinct null/void flags and
    # the same verified scalar cleanup/copy, without relying on old IDA names.
    null = bytes.fromhex(report['ranges'][-2]['hex'])
    void = bytes.fromhex(report['ranges'][-1]['hex'])
    assert null[:16] == bytes.fromhex('00010000000000000000000000000000')
    assert void[0] == 1 and void[1] == 0
    assert struct.unpack_from('<QQ', null, 88) == (FUNCTIONS['scalarCleanup'], FUNCTIONS['scalarCopy'])
    report['status'] = 'passed_static_null_result'
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    return dict(status=report['status'], functions=len(report['functions']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--static', type=Path, required=True)
    parser.add_argument('--live', type=Path)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert bool(args.live) == bool(args.build)
    out = args.out.resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True)
    (out/'verifier.py').write_bytes(Path(__file__).read_bytes())
    inputs = []

    def read(path):
        path = Path(path).resolve()
        inputs.append(dict(path=str(path), sha256=sha(path)))
        return json.loads(path.read_bytes().rstrip(b'\0'))

    static = read(args.static)
    assert static['status'] == 'passed_static_null_result'
    raw = Path(static['image']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == static['image_sha256']
    assert {row['label'] for row in static['functions']} == set(FUNCTIONS)
    for row in static['functions']:
        body = read(row['path'])
        assert inputs[-1]['sha256'] == row['sha256']
        a, b = int(body['va'], 16), int(body['end_va'], 16)
        assert a == FUNCTIONS[row['label']] and body['bytes_hex'] == raw[a-BASE:b-BASE].hex()
    for row in static['ranges']:
        a = row['address']-BASE
        assert raw[a:a+len(row['hex'])//2].hex() == row['hex']
    if args.live:
        live, build = read(args.live), read(args.build)
        assert live['status'] == 'passed_deployed_null_result' and live['restored']
        assert live['pending_remote_completion'] is False
        assert sha(args.live.parent/'tool.py') == live['sources']['tools/probe_sdk_product.py']
        for row in live['inputs']:
            assert sha(Path(row['path'])) == row['sha256']
        assert build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
        for row in build['sources']:
            # Review tools and tests can evolve after compilation. Compare
            # the actual product inputs, keeping the build's frozen records.
            parts = Path(row['path']).parts
            if parts[0] not in ('sdk', 'adapter') or 'tests' in parts:
                continue
            if Path(row['path']).suffix not in ('.c', '.cpp', '.h', '.S', '.bat', '.def'):
                continue
            path = args.build.parent/'sources'/row['path']
            assert sha(path) == row['sha256'] == sha(ROOT/row['path'])
        owner = read(live['inputs'][0]['path'])
        dll = next(row for row in build['outputs'] if row['path'] == 'adapter/dwmapi.dll')
        assert sha(args.build.parent/'outputs'/dll['path']) == dll['sha256']
        assert dll['sha256'] == owner['installed_after_sha256']
        fixture = read(owner['fixture']['copy'])
        for path in (owner['fixture']['copy'], owner['fixture']['source']):
            assert sha(Path(path)) == owner['fixture']['sha256']
        assert live['identity'] == owner['after'] and live['pid'] == owner['new_pid']
        states = []
        from probe_factory_arities import file_projection
        def check(label, value):
            assert value, label
        for step in live['steps']:
            assert step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout']
            assert step['driver_stdout'].endswith('unload terminal 1\n')
            output = read(step['output']); request = read(step['request'])
            assert sha(Path(step['output'])) == step['output_sha256']
            assert sha(Path(step['request'])) == step['request_sha256']
            assert request['action'] == 'read' and request['ranges'] == static['ranges']
            assert [output[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0]
            assert output['before'] == output['after']
            assert output['pid'] == live['pid'] and output['guiBefore'] == output['guiAfter'] != output['worker']
            file_projection(output['after'], fixture, check)
            assert [r['actualHex'] for r in output['loadedByteChecks']] == [r['hex'] for r in static['ranges']]
            states.append(output['after'])
        assert len(states) == 2 and states[0] == states[1]
        calls = [(row['request'], json.loads(row['response'])) for row in live['calls']]
        group_calls = [(q, r) for q, r in calls if q['method'] == 'bridge.call' and q['params']['method'] == 'getNoteGroup']
        assert len(group_calls) == 2
        missing = group_calls[0][0]['params']['args'][0]
        assert all(g['uuid'] != missing for g in fixture['library'])
        assert group_calls[0][1].get('result', 'absent') is None and 'error' not in group_calls[0][1]
        assert group_calls[1][0]['params']['args'] == [fixture['library'][0]['uuid']]
        assert group_calls[1][1]['result']['__handle__'] > 0
        assert any(q['params'].get('method') == 'getUUID' and r.get('result') == fixture['library'][0]['uuid'] for q, r in calls)
        assert all(row['passed'] for row in live['checks'])
    (out/'report.json').write_text(json.dumps(dict(status='passed_null_result_replay', inputs=inputs, verifier_sha256=sha(Path(__file__)),
        live=bool(args.live), limits=['Static nil mapping and retained read-only product result; no new mutation or arbitrary null producer proof.']), indent=2)+'\n', encoding='utf8')
    print('passed_null_result_replay')


if __name__ == '__main__':
    main()
