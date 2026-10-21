"""Exact-owner pure-RPM stdout sink classification; never calls host code.

No RPC, remote threads, writes, reads from the output sink, descriptor changes,
file-position changes or console attachment. DuplicateHandle is SAME_ACCESS;
only handle/object/console queries inspect the local duplicate. Console screen
text is read only after GetConsoleScreenBufferInfo succeeds. No AttachConsole,
AllocConsole, input API, seek or console/descriptor setter is used.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_live import Process
from test_bridge_nonui_live import creation_filetime

STATIC = ROOT / 'captures/revalidation-20261021/native-business-contracts/print-sink-static-v2/index.json'
STATIC_SHA = 'ab51c6b5dab0f8e9c1fddb48632017ca231b6f9ecb2a662da41f5edc720193b2'
BASE = 0x140000000


class UnicodeString(C.Structure):
    _fields_ = [('Length', W.USHORT), ('MaximumLength', W.USHORT), ('Buffer', C.c_void_p)]


class Coord(C.Structure):
    _fields_ = [('X', W.SHORT), ('Y', W.SHORT)]


class SmallRect(C.Structure):
    _fields_ = [('Left', W.SHORT), ('Top', W.SHORT), ('Right', W.SHORT), ('Bottom', W.SHORT)]


class ConsoleInfo(C.Structure):
    _fields_ = [('size', Coord), ('cursor', Coord), ('attributes', W.WORD),
                ('window', SmallRect), ('maximumWindow', Coord)]


def character_details(kernel, handle):
    """Standard local handle queries only; access failures remain raw evidence."""
    result = {}
    ntdll = C.WinDLL('ntdll', use_last_error=True)
    ntdll.NtQueryObject.argtypes = [W.HANDLE, W.ULONG, C.c_void_p, W.ULONG, C.POINTER(W.ULONG)]
    ntdll.NtQueryObject.restype = W.LONG
    # ObjectNameInformation has a counted UNICODE_STRING followed by its data.
    # One bounded query, no unbounded retry/allocation or arbitrary pointer read.
    storage, required = C.create_string_buffer(65536), W.ULONG()
    status = ntdll.NtQueryObject(handle, 1, storage, len(storage), C.byref(required))
    named = {'ntstatus': status & 0xFFFFFFFF, 'requiredBytes': required.value}
    if status >= 0:
        name = UnicodeString.from_buffer(storage)
        start, end = C.addressof(storage), C.addressof(storage) + len(storage)
        pointer = name.Buffer or 0
        if (name.Length % 2 or name.MaximumLength < name.Length or
                (name.Length and not (start <= pointer <= end - name.Length))):
            raise ValueError('Object name points outside the bounded local query buffer')
        named['name'] = C.string_at(pointer, name.Length).decode('utf-16-le', errors='strict') if name.Length else ''
    result['objectName'] = named
    kernel.GetConsoleMode.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
    kernel.GetConsoleMode.restype = W.BOOL
    mode = W.DWORD()
    C.set_last_error(0)
    ok = kernel.GetConsoleMode(handle, C.byref(mode))
    result['consoleMode'] = {'success': bool(ok), 'value': mode.value if ok else None,
                             'winerror': 0 if ok else C.get_last_error()}
    kernel.GetConsoleScreenBufferInfo.argtypes = [W.HANDLE, C.POINTER(ConsoleInfo)]
    kernel.GetConsoleScreenBufferInfo.restype = W.BOOL
    kernel.ReadConsoleOutputCharacterW.argtypes = [W.HANDLE, W.LPWSTR, W.DWORD, Coord, C.POINTER(W.DWORD)]
    kernel.ReadConsoleOutputCharacterW.restype = W.BOOL
    info = ConsoleInfo()
    C.set_last_error(0)
    ok = kernel.GetConsoleScreenBufferInfo(handle, C.byref(info))
    screen = {'success': bool(ok), 'winerror': 0 if ok else C.get_last_error()}
    result['consoleScreen'] = screen
    object_name = named.get('name', '').casefold()
    if object_name == '\\device\\null':
        result['classification'] = 'NUL'
    elif '\\condrv\\' in object_name:
        result['classification'] = 'ConDrv'
    else:
        result['classification'] = 'character_device_unclassified'
    if not ok:
        return result  # No read attempt for NUL, console input, or inaccessible output.
    width, height, cursor_x, cursor_y = info.size.X, info.size.Y, info.cursor.X, info.cursor.Y
    if not (0 < width <= 32767 and 0 < height <= 32767 and 0 <= cursor_x < width and 0 <= cursor_y < height):
        raise ValueError('Invalid console screen bounds')
    screen.update(width=width, height=height, cursor=[cursor_x, cursor_y],
                  window=[info.window.Left, info.window.Top, info.window.Right, info.window.Bottom],
                  rawHex=bytes(info).hex())
    result['classification'] = 'readable_console_screen'
    # Last 32 rows through the cursor, at most 1024 UTF16 code units per row.
    # Wide buffers are explicitly clipped, rather than read across row bounds.
    first, columns = max(0, cursor_y - 31), min(width, 1024)
    rows = []
    for y in range(first, cursor_y + 1):
        buf, count = C.create_unicode_buffer(columns + 1), W.DWORD()
        C.set_last_error(0)
        read_ok = kernel.ReadConsoleOutputCharacterW(handle, buf, columns, Coord(0, y), C.byref(count))
        if count.value > columns:
            raise ValueError('Console read exceeded supplied buffer')
        rows.append({'y': y, 'success': bool(read_ok), 'count': count.value,
                     'winerror': 0 if read_ok else C.get_last_error(),
                     'text': buf[:count.value] if read_ok else None})
    screen.update(tailRows=rows, columnsRead=columns, clippedWidth=columns != width)
    after = ConsoleInfo()
    C.set_last_error(0)
    after_ok = kernel.GetConsoleScreenBufferInfo(handle, C.byref(after))
    screen['after'] = {'success': bool(after_ok), 'winerror': 0 if after_ok else C.get_last_error(),
                       'rawHex': bytes(after).hex() if after_ok else None,
                       'headerStable': bool(after_ok and bytes(info) == bytes(after))}
    return result


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evidence():
    if sha(STATIC) != STATIC_SHA:
        raise ValueError('Frozen static index changed')
    index = json.loads(STATIC.read_bytes())
    pe = (ROOT / index['input_path']).read_bytes()
    if hashlib.sha256(pe).hexdigest() != index['input_sha256']:
        raise ValueError('Original flat PE changed')
    ranges = []
    for item in index['functions']:
        path = ROOT / item['path']
        if sha(path) != item['sha256']:
            raise ValueError('Frozen full-function capture changed')
        row = json.loads(path.read_bytes())
        va, end = int(row['va'], 0), int(row['end_va'], 0)
        raw = bytes.fromhex(row['bytes_hex'])
        if row['bytes_equal_flat_rva'] is not True or end - va != len(raw) or raw != pe[va - BASE:end - BASE]:
            raise ValueError('Full original function bytes differ')
        ranges.append((item['label'], va, raw))
    for row in index['tables']:
        va, raw = int(row['va'], 0), bytes.fromhex(row['bytes_hex'])
        if row['bytes_equal_flat_rva'] is not True or raw != pe[va - BASE:va - BASE + len(raw)]:
            raise ValueError('Original table bytes differ')
        ranges.append((row['label'], va, raw))
    return index, ranges


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid', type=int, required=True)
    p.add_argument('--owned-report', type=Path, required=True)
    p.add_argument('--creation-filetime', type=int, required=True)
    p.add_argument('--out', type=Path, required=True, help='NEW output directory below captures')
    a = p.parse_args()
    out = a.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new captures output directory')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'pid': a.pid, 'creation_filetime': a.creation_filetime,
              'ownership': {'path': str(a.owned_report.resolve()), 'sha256': sha(a.owned_report)},
              'static_index': {'path': str(STATIC), 'sha256': STATIC_SHA},
              'limits': ['Point-in-time reads; no target-wide lock.',
                         'Console text only if standard screen read succeeds; this tool issues no print request.',
                         'Console tails are bounded to 32 rows and 1024 UTF16 units per row; no input, attach or setters.',
                         'A pipe classification does not establish possession of its read endpoint.']}
    process = None
    remote = None
    kernel = None
    try:
        index, ranges = evidence()
        report['original_pe_sha256'] = index['input_sha256']
        owner = json.loads(a.owned_report.read_bytes())
        if (owner['status'] != 'deployed_and_open_readback_passed' or owner['new_pid'] != a.pid or
                owner['creation_flags'] != 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' or
                C.sizeof(C.c_void_p) != 8):
            raise ValueError('Exact completed owned host required')
        report['fixture_files'] = []
        for key in ('source', 'copy'):
            path = Path(owner['fixture'][key])
            if sha(path) != owner['fixture']['sha256']:
                raise ValueError('Owned fixture changed')
            report['fixture_files'].append({'path': str(path), 'sha256': sha(path)})
        process = Process(a.pid)
        if creation_filetime(process) != a.creation_filetime or process.path.resolve() != Path(owner['after']['path']).resolve():
            raise ValueError('Process path or exact FILETIME differs')
        report['path'] = str(process.path)
        adapter = process.path.with_name('dwmapi.dll')
        if sha(adapter) != owner['installed_after_sha256']:
            raise ValueError('Owned installed adapter differs')
        report['adapter_sha256'] = sha(adapter)
        kernel = process.kernel
        kernel.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
        kernel.ReadProcessMemory.restype = W.BOOL
        kernel.DuplicateHandle.argtypes = [W.HANDLE, W.HANDLE, W.HANDLE, C.POINTER(W.HANDLE), W.DWORD, W.BOOL, W.DWORD]
        kernel.DuplicateHandle.restype = W.BOOL
        kernel.GetCurrentProcess.restype = W.HANDLE
        kernel.GetFileType.argtypes = [W.HANDLE]
        kernel.GetFileType.restype = W.DWORD
        kernel.GetFinalPathNameByHandleW.argtypes = [W.HANDLE, W.LPWSTR, W.DWORD, W.DWORD]
        kernel.GetFinalPathNameByHandleW.restype = W.DWORD
        # QUERY_LIMITED_INFORMATION | VM_READ | DUP_HANDLE; no VM_WRITE/OPERATION.
        remote = kernel.OpenProcess(0x1050, False, a.pid)
        if not remote:
            raise C.WinError(C.get_last_error())
        original_handle = process.handle
        try:
            process.handle = remote
            if creation_filetime(process) != a.creation_filetime:
                raise ValueError('Additional read/duplicate handle identity differs')
        finally:
            process.handle = original_handle

        def read(address, size):
            if not 0 < address < (1 << 63) or not 0 < size <= 65536:
                raise ValueError('Bounded readable address/span required')
            buf, count = C.create_string_buffer(size), C.c_size_t()
            if not kernel.ReadProcessMemory(remote, address, buf, size, C.byref(count)) or count.value != size:
                raise C.WinError(C.get_last_error())
            return buf.raw

        report['loaded_checks'] = []
        for label, va, raw in ranges:
            actual = read(va, len(raw))
            report['loaded_checks'].append({'label': label, 'address': va, 'actualHex': actual.hex(), 'match': actual == raw})
            if actual != raw:
                raise ValueError('Loaded full function/table bytes differ: ' + label)
        layout = index['layout']

        def capture():
            raw_reads = []

            def take(label, address, size):
                raw = read(address, size)
                raw_reads.append({'label': label, 'address': address, 'hex': raw.hex()})
                return raw

            qword = lambda raw, offset=0: struct.unpack_from('<Q', raw, offset)[0]
            stream = layout['ostream']
            vbptr = qword(take('ostream.vbptr', stream, 8))
            if vbptr != layout['vbtable']:
                raise ValueError('Unexpected ostream virtual-base displacement table')
            displacement = struct.unpack('<i', take('ostream.vbase', vbptr + layout['vbtable_displacement'], 4))[0]
            if not 0 <= displacement <= 512:
                raise ValueError('Virtual-base displacement exceeds diagnostic policy')
            ios = stream + displacement
            state = struct.unpack('<I', take('ios.state', ios + layout['ios_state'], 4))[0]
            mask = struct.unpack('<I', take('ios.exceptionMask', ios + layout['ios_exception_mask'], 4))[0]
            rdbuf = qword(take('ios.rdbuf', ios + layout['ios_rdbuf'], 8))
            result = {'stream': stream, 'ios': ios, 'state': state, 'exceptionMask': mask,
                      'stickyBad': bool(state & 4), 'writeSuppressed': state != 0, 'rdbuf': rdbuf,
                      'reads': raw_reads}
            if not rdbuf:
                result['classification'] = 'no_streambuf'
                return result
            vtable = qword(take('rdbuf.vtable', rdbuf, 8))
            result['rdbufVtable'] = vtable
            if vtable != layout['filebuf_vtable']:
                result['classification'] = 'unrecognized_streambuf_no_further_dereference'
                return result
            file = qword(take('filebuf.FILE', rdbuf + layout['filebuf_file'], 8))
            result['FILE'] = file
            if not file:
                result['classification'] = 'no_FILE'
                return result
            fd = struct.unpack('<i', take('FILE.fd', file + layout['file_descriptor'], 4))[0]
            limit = struct.unpack('<i', take('CRT.nhandle', layout['fd_limit'], 4))[0]
            result.update(fd=fd, fdLimit=limit)
            if fd < 0 or fd >= limit:
                result['classification'] = 'invalid_CRT_descriptor'
                return result
            if not 0 < limit <= 65536:
                raise ValueError('CRT descriptor bound exceeds diagnostic policy')
            block = qword(take('CRT.block', layout['fd_blocks'] + (fd >> layout['fd_block_shift']) * 8, 8))
            if not block:
                raise ValueError('Open descriptor table has NULL block')
            record = block + (fd & layout['fd_block_mask']) * layout['fd_record_bytes']
            raw = take('CRT.record', record, layout['fd_record_bytes'])
            handle = qword(raw, layout['fd_record_handle'])
            flags = raw[layout['fd_record_flags']]
            result.update(record=record, handle=handle, flags=flags, textMode=raw[layout['fd_record_textmode']])
            result['classification'] = ('closed_CRT_descriptor' if not flags & layout['fd_open_mask'] else
                                        'invalid_OS_handle' if handle in (0, (1 << 64) - 1, (1 << 64) - 2) else
                                        'valid_handle_unclassified')
            return result

        report['before'] = capture()
        if report['before']['classification'] == 'valid_handle_unclassified':
            duplicate = W.HANDLE()
            if kernel.DuplicateHandle(remote, report['before']['handle'], kernel.GetCurrentProcess(), C.byref(duplicate), 0, False, 2):
                try:
                    C.set_last_error(0)
                    kind = kernel.GetFileType(duplicate)
                    query = {'type': kind, 'winerror': C.get_last_error(), 'name': {0: 'unknown', 1: 'disk', 2: 'char', 3: 'pipe'}.get(kind, 'other')}
                    if kind == 1:
                        buf = C.create_unicode_buffer(32768)
                        size = kernel.GetFinalPathNameByHandleW(duplicate, buf, len(buf), 0)
                        query.update(path=buf.value if 0 < size < len(buf) else None, pathQuerySize=size,
                                     pathQueryError=C.get_last_error() if not size else 0)
                    if kind == 2:
                        query['character'] = character_details(kernel, duplicate)
                    report['handle_query'] = query
                finally:
                    kernel.CloseHandle(duplicate)
            else:
                report['handle_query'] = {'duplicateError': C.get_last_error()}
        report['after'] = capture()
        report['stable'] = report['before'] == report['after']
        if not report['stable']:
            raise ValueError('Stream/CRT headers changed during bounded observation')
        report['classification'] = report.get('handle_query', {}).get('name', report['after']['classification'])
        character = report.get('handle_query', {}).get('character')
        if character:
            report['classification'] = character['classification']
        report['status'] = 'passed_stdout_sink_observation'
    except BaseException as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        if remote and kernel:
            kernel.CloseHandle(remote)
        if process:
            try:
                report['alive_after'], report['exit_code_after'] = process.state()
                report['filetime_after'] = creation_filetime(process)
                if report['filetime_after'] != a.creation_filetime or not report['alive_after']:
                    report['status'] = 'failed'
            except BaseException as error:
                report['identity_final_failure'] = repr(error)
                report['status'] = 'failed'
            finally:
                process.close()
        try:
            for row in report.get('fixture_files', []):
                row['sha256_after'] = sha(row['path'])
                if row['sha256_after'] != row['sha256']:
                    raise ValueError('Fixture changed during read-only observation')
        except BaseException as error:
            report['files_final_failure'] = repr(error)
            report['status'] = 'failed'
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'classification': report.get('classification')}))
    if report['status'] != 'passed_stdout_sink_observation':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
