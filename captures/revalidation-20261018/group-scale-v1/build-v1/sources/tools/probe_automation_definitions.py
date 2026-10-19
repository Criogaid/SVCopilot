"""Exact-owned read-only Automation definition/table and sample point audit.

ReadProcessMemory only observes byte-checked code and the definition table
proven by definitionCtor. RPC allowlist contains getters/free/status only.
No injected helper, hook, native trial, lifecycle, model write or Lua eval.
"""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path
import struct

import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/automation-setters-v1'
# Diagnostic addresses/format from this batch's byte-checked definitionCtor;
# these are evidence snapshots, not runtime SDK constants or a new host ABI.
TABLE = 0x14191D7F0
TABLE_END = 0x14191DA58
STRIDE = 56
GETTERS = frozenset(('getProject', 'getNumTracks', 'getNumNoteGroupsInLibrary',
    'getTrack', 'getGroupReference', 'getTarget', 'getNoteGroup', 'getUUID',
    'getParameter', 'getType', 'getDefinition', 'getAllPoints'))


def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    assert not out.exists() and out.is_relative_to(BATCH)
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'checks': [], 'calls': [], 'memory': [], 'curves': [],
              'limits': ['Definition getter compared to independently read live table, not file-defined ranges.',
                         'Sample points independently compared to unchanged project file.',
                         'Saved attached state only; no setter, overlay, ownership atomic, history or audible proof.']}
    process = None
    memory_handle = None
    kernel = None
    live_handles = []

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            save()
            raise AssertionError(label)

    def same(label, actual, expected):
        if actual != expected:
            report['difference'] = {'label': label, 'actual': actual.hex() if isinstance(actual, bytes) else actual,
                                    'expected': expected.hex() if isinstance(expected, bytes) else expected}
        check(label, actual == expected)

    def rpc(method, params=None):
        assert method in ('bridge.call', 'bridge.free', 'session.status', 'sv_get_project_info')
        if method == 'bridge.call': assert params['method'] in GETTERS
        same('exact process before ' + method, process.state(), (True, None))
        request = {'jsonrpc': '2.0', 'id': len(report['calls']) + 1, 'method': method, 'params': params or {}}
        row = {'request': request}
        report['calls'].append(row)
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=10)
        try:
            connection.request('POST', '/', json.dumps(request).encode('utf-8'), {'Content-Type': 'application/json'})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            frame = json.loads(raw)
            check('RPC envelope ' + method, response.status == 200 and len(raw) <= 65536 and
                  frame.get('id') == request['id'] and 'error' not in frame and 'result' in frame)
            return frame['result']
        except Exception as error:
            row['failure'] = repr(error)
            raise
        finally:
            connection.close()
            # Persist each raw request/response, including failures.
            with (out / 'rpc.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(row, ensure_ascii=False) + '\n')

    def call(method, handle=None, values=None):
        params = {'method': method, 'args': values or []}
        if handle is not None: params['handle'] = handle
        return rpc('bridge.call', params)

    def obj(method, handle=None, values=None):
        value = call(method, handle, values)
        check('typed handle ' + method, isinstance(value, dict) and type(value.get('__handle__')) is int)
        handle = value['__handle__']
        live_handles.append(handle)
        return handle

    def free(handle):
        rpc('bridge.free', {'handle': handle})
        live_handles.remove(handle)

    def memory(address, size, label):
        check('bounded memory ' + label, 0 < size <= 65536)
        buffer = ctypes.create_string_buffer(size)
        done = ctypes.c_size_t()
        if not kernel.ReadProcessMemory(memory_handle, address, buffer, size, ctypes.byref(done)):
            raise ctypes.WinError(ctypes.get_last_error())
        check('complete memory ' + label, done.value == size)
        result = bytes(buffer)
        report['memory'].append({'label': label, 'address': hex(address), 'hex': result.hex()})
        return result

    def string(address, label):
        # Exact byte reads avoid crossing an unrelated region after the NUL.
        value = bytearray()
        for i in range(4096):
            char = memory(address + i, 1, label + f'[{i}]')
            if char == b'\0': return value.decode('utf-8', errors='strict')
            value.extend(char)
        raise ValueError('Definition String exceeds diagnostic bound')

    def group(handle, expected, label):
        same(label + ' UUID', call('getUUID', handle), expected['uuid'])
        for kind, curve in expected['parameters'].items():
            ah = obj('getParameter', handle, [kind])
            try:
                same(label + '/' + kind + ' type', call('getType', ah), kind)
                definition = call('getDefinition', ah)
                candidates = [row for row in definitions if row['typeName'] == kind]
                if kind.startswith('vocalMode_'):
                    candidates = [dict(row, displayName=kind[len('vocalMode_'):], typeName=kind)
                                  for row in definitions if row['id'] == 9]
                check(label + '/' + kind + ' unique table definition', len(candidates) == 1)
                wanted = {key: candidates[0][key] for key in ('displayName', 'typeName', 'range', 'defaultValue')}
                same(label + '/' + kind + ' definition', definition, wanted)
                points = call('getAllPoints', ah)
                wanted_points = [[curve['points'][i], struct.unpack('<f', struct.pack('<f', curve['points'][i+1]))[0]]
                                 for i in range(0, len(curve['points']), 2)]
                same(label + '/' + kind + ' file point list', points, wanted_points)
                report['curves'].append({'label': label, 'uuid': expected['uuid'], 'type': kind,
                                         'definition': definition, 'points': points, 'table_id': candidates[0]['id']})
            finally:
                free(ah)
        save()

    try:
        owner_path = args.owned_report.resolve()
        owner = load(owner_path)
        check('owned detached deployment', owner_path.is_relative_to(ROOT / 'captures') and
              owner['status'] == 'deployed_and_open_readback_passed' and
              owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('current listener identity', snapshot(), owner['after'])
        process = transport.Process(owner['new_pid'])
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owner_path), 'sha256': sha(owner_path)})
        fixture_path = Path(owner['fixture']['copy']).resolve()
        fixture = load(fixture_path)
        report['fixture'] = {'path': str(fixture_path), 'sha256': sha(fixture_path)}
        for path in (fixture_path, Path(owner['fixture']['source'])):
            same('source/copy ' + str(path), sha(path), owner['fixture']['sha256'])
        for path in (ROOT / 'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')):
            same('DLL ' + str(path), sha(path), owner['installed_after_sha256'])
        same('loaded fixture', Path(rpc('sv_get_project_info')['fileName']).resolve().as_posix(), fixture_path.as_posix())
        report['session_before'] = rpc('session.status')
        check('initial inactive', report['session_before']['active'] is False)

        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.ReadProcessMemory.argtypes = (wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                             ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t))
        kernel.ReadProcessMemory.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL
        memory_handle = kernel.OpenProcess(0x101010, False, report['pid'])
        if not memory_handle: raise ctypes.WinError(ctypes.get_last_error())
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        report['static_evidence'] = []
        for path in sorted(BATCH.glob('static-v[123]/*.json')):
            e = load(path)
            if 'bytes_hex' not in e or 'end_va' not in e: continue
            start, end = int(e['va'], 16), int(e['end_va'], 16)
            same('input bytes ' + path.stem, bytes.fromhex(e['bytes_hex']), image[start-0x140000000:end-0x140000000])
            same('loaded bytes ' + path.stem, memory(start, end-start, path.stem), bytes.fromhex(e['bytes_hex']))
            report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        table = memory(TABLE, TABLE_END-TABLE, 'definition table before')
        definitions = []
        for i in range((TABLE_END-TABLE)//STRIDE):
            entry = table[i*STRIDE:(i+1)*STRIDE]
            ident = struct.unpack_from('<I', entry)[0]
            display, typename = struct.unpack_from('<QQ', entry, 8)
            lower, upper = struct.unpack_from('<ff', entry, 24)
            default = struct.unpack_from('<f', entry, 52)[0]
            definitions.append({'id': ident, 'displayName': string(display, f'display{i}'),
                                'typeName': string(typename, f'type{i}'), 'range': [lower, upper],
                                'defaultValue': default})
        report['definitions'] = definitions
        check('unique definition IDs', len({row['id'] for row in definitions}) == len(definitions))
        project = obj('getProject')
        same('file Track count', call('getNumTracks', project), len(fixture['tracks']))
        same('file library count', call('getNumNoteGroupsInLibrary', project), len(fixture['library']))
        library = {group['uuid']: group for group in fixture['library']}
        seen = set()
        for i in range(len(library)):
            gh = obj('getNoteGroup', project, [i+1])
            try:
                uuid = call('getUUID', gh)
                check('known unique library UUID', uuid in library and uuid not in seen)
                seen.add(uuid)
                group(gh, library[uuid], f'library{i}')
            finally: free(gh)
        for i, track in enumerate(fixture['tracks']):
            th = obj('getTrack', project, [i+1])
            rh = obj('getGroupReference', th, [1])
            gh = obj('getTarget', rh)
            try: group(gh, track['mainGroup'], f'track{i}/main')
            finally:
                for handle in (gh, rh, th): free(handle)
        free(project)
        same('definition table stable', memory(TABLE, len(table), 'definition table after'), table)
        report['session_after'] = rpc('session.status')
        same('session bookkeeping unchanged', report['session_after'], report['session_before'])
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        try:
            if process and process.state() == (True, None):
                same('cleanup listener', snapshot(), owner['after'])
                for handle in list(reversed(live_handles)): free(handle)
                report['host_after_cleanup'] = dict(zip(('alive', 'exit_code'), process.state(10000)))
                check('10s survival', report['host_after_cleanup'] == {'alive': True, 'exit_code': None})
                for path in (fixture_path, Path(owner['fixture']['source'])):
                    same('retained fixture ' + str(path), sha(path), owner['fixture']['sha256'])
            if live_handles: report['status'] = 'cleanup_incomplete'
            if report['status'] == 'checks_passed_cleanup_pending': report['status'] = 'passed_sample_definition_reads'
        except Exception as error:
            report.update(status='cleanup_failed', cleanup_failure=repr(error))
        finally:
            if memory_handle: kernel.CloseHandle(memory_handle)
            if process: process.close()
            save()
    print(json.dumps({'status': report['status'], 'calls': len(report['calls']),
                      'checks': len(report['checks']), 'curves': len(report['curves'])}))
    if report['status'] != 'passed_sample_definition_reads': raise SystemExit(1)


if __name__ == '__main__': main()
