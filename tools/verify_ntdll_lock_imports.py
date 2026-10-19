"""Check two runtime IAT targets and own-process native lock calls.

This builds/runs an isolated executable, then reads an exact owned host.
It never calls host code, sends RPCs, injects, or writes host memory.
The authoritative unpacked image uses file offset == RVA.
"""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
IMAGE_SHA256 = 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--gcc', type=Path, default=Path('C:/ProgramData/mingw64/mingw64/bin/gcc.exe'))
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--creation-filetime', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'captures'):
        parser.error('Output must be NEW below captures')
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'commands': [], 'imports': [],
              'limits': ['Runtime IAT identity and normal own-process recursive locking only.',
                         'No host pool, collection lifetime, contention or exceptional-path proof.',
                         'No host deployment or product behavior is exercised.']}

    def check(label, passed):
        report['checks'].append({'label': label, 'passed': bool(passed)})
        if not passed:
            raise AssertionError(label)

    def retain(path):
        report['inputs'].append({'path': str(path), 'sha256': sha(path)})
        return path

    def run(argv):
        proc = subprocess.run([str(x) for x in argv], capture_output=True, text=True,
                              encoding='utf-8', timeout=60)
        report['commands'].append({'argv': [str(x) for x in argv], 'exit': proc.returncode,
                                   'stdout': proc.stdout, 'stderr': proc.stderr})
        check('terminal command ' + str(argv[0]), proc.returncode == 0)
        return proc.stdout

    try:
        retain(Path(__file__).resolve())
        image = retain(ROOT / 'captures/synthv-unpacked-fixed.exe')
        check('original image SHA256', sha(image) == IMAGE_SHA256)
        raw = image.read_bytes()
        pe = struct.unpack_from('<I', raw, 0x3c)[0]
        check('PE signature', raw[pe:pe + 4] == b'PE\0\0')
        optional = pe + 24
        check('PE32+ x64', struct.unpack_from('<H', raw, optional)[0] == 0x20b and
              struct.unpack_from('<H', raw, pe + 4)[0] == 0x8664)
        base = struct.unpack_from('<Q', raw, optional + 24)[0]
        check('fixed image base', base == 0x140000000)
        directory, directory_size = struct.unpack_from('<II', raw, optional + 120)
        check('bounded import directory', directory > 0 and directory_size >= 20 and directory + directory_size <= len(raw))

        def cstring(offset):
            end = raw.index(b'\0', offset, min(offset + 1024, len(raw)))
            return raw[offset:end].decode('ascii')

        wanted = {0x1411FB4B0: 'RtlEnterCriticalSection', 0x1411FB4F8: 'RtlLeaveCriticalSection'}
        report['rebuilt_import_directory'] = []
        for descriptor in range(directory, directory + directory_size, 20):
            original, stamp, forwarder, name, iat = struct.unpack_from('<IIIII', raw, descriptor)
            if not any((original, stamp, forwarder, name, iat)):
                break
            report['rebuilt_import_directory'].append({'module': cstring(name), 'lookup_rva': hex(original),
                                                        'first_thunk_rva': hex(iat)})
        report['static_import_limit'] = 'Rebuilt PE directory does not establish original IAT slot names; use runtime export identity below.'
        source = retain(ROOT / 'sdk/tests/test_ntdll_critical_section.c')
        compiler = retain(args.gcc.resolve())
        report['compiler_version'] = run([compiler, '--version'])
        native = out / 'test_ntdll_critical_section.exe'
        run([compiler, '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-cast-function-type', source, '-o', native])
        report['executable_sha256'] = sha(native)
        observed = json.loads(run([native]))
        report['native'] = observed
        check('native LONG NTAPI pointer calls passed', observed['passed'] and observed['pointer_bytes'] == 8 and
              observed['long_bytes'] == 4 and observed['status'] == [0, 0, 0, 0] and
              observed['recursion'] == [1, 2, 1, 0] and observed['owned'] and observed['released'])
        system = Path(os.environ['SystemRoot']) / 'System32/ntdll.dll'
        retain(system)
        observe_owned_slots(args, report, retain, check, wanted, system)
        report['status'] = 'passed_runtime_import_and_owned_process_lock_abi'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


def observe_owned_slots(args, report, retain, check, wanted, system):
    owner_path = args.owned_report.resolve()
    check('ownership below captures', owner_path.is_relative_to(ROOT / 'captures'))
    owner = json.loads(retain(owner_path).read_bytes())
    check('exact detached test owner', owner['status'] == 'deployed_and_open_readback_passed' and
          owner['new_pid'] == args.pid and owner['after']['pid'] == args.pid and
          owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    kernel.ReadProcessMemory.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel.GetModuleHandleW.restype = wintypes.HMODULE
    kernel.GetProcAddress.argtypes = [wintypes.HMODULE, wintypes.LPCSTR]
    kernel.GetProcAddress.restype = ctypes.c_void_p
    psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
    psapi.EnumProcessModulesEx.restype = wintypes.BOOL
    psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    psapi.GetModuleFileNameExW.restype = wintypes.DWORD
    access = 0x100000 | 0x0400 | 0x0010  # synchronize, query, read; no write/create-thread/terminate
    handle = kernel.OpenProcess(access, False, args.pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        values = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *map(ctypes.byref, values)):
            raise ctypes.WinError(ctypes.get_last_error())
        creation = values[0].dwHighDateTime << 32 | values[0].dwLowDateTime
        check('pinned creation FILETIME', creation == args.creation_filetime)
        name = ctypes.create_unicode_buffer(32768)
        length = wintypes.DWORD(len(name))
        if not kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(length)):
            raise ctypes.WinError(ctypes.get_last_error())
        check('owned executable path', Path(name.value).resolve() == Path(owner['after']['path']).resolve())
        report['host'] = {'pid': args.pid, 'creation_filetime': creation, 'path': name.value, 'access_mask': hex(access)}
        files = [Path(owner['fixture'][kind]) for kind in ('source', 'copy')]
        files.append(Path(name.value).with_name('dwmapi.dll'))
        hashes = [sha(retain(path)) for path in files]
        check('owned fixture and installed adapter hashes', hashes[:2] == [owner['fixture']['sha256']] * 2 and
              hashes[2] == owner['installed_after_sha256'])
        modules = (wintypes.HMODULE * 1024)()
        needed = wintypes.DWORD()
        if not psapi.EnumProcessModulesEx(handle, modules, ctypes.sizeof(modules), ctypes.byref(needed), 3):
            raise ctypes.WinError(ctypes.get_last_error())
        check('module array complete', needed.value <= ctypes.sizeof(modules))
        bases = []
        for module in modules[:needed.value // ctypes.sizeof(wintypes.HMODULE)]:
            path = ctypes.create_unicode_buffer(32768)
            count = psapi.GetModuleFileNameExW(handle, module, path, len(path))
            if count == 0 or count >= len(path):
                raise ctypes.WinError(ctypes.get_last_error())
            if Path(path.value).resolve() == system.resolve():
                bases.append(module)
        check('one system ntdll mapping', len(bases) == 1)
        local = kernel.GetModuleHandleW('ntdll.dll')
        check('local ntdll loaded', bool(local))
        for slot, export in wanted.items():
            pointer = ctypes.c_uint64()
            read = ctypes.c_size_t()
            if not kernel.ReadProcessMemory(handle, slot, ctypes.byref(pointer), 8, ctypes.byref(read)):
                raise ctypes.WinError(ctypes.get_last_error())
            check(hex(slot) + ' complete8-byte read', read.value == 8)
            resolved = kernel.GetProcAddress(local, export.encode('ascii'))
            check(export + ' local export present', bool(resolved))
            expected = bases[0] + resolved - local
            check(hex(slot) + ' exact remote ntdll export', pointer.value == expected)
            report['imports'].append({'slot_va': hex(slot), 'target': hex(pointer.value),
                                      'module_base': hex(bases[0]), 'name': export,
                                      'export_rva': hex(resolved - local), 'system_file': str(system)})
        check('owned host survives10 seconds', kernel.WaitForSingleObject(handle, 10000) == 0x102)
        check('fixture and adapter unchanged', [sha(path) for path in files] == hashes)
    finally:
        if not kernel.CloseHandle(handle):
            raise ctypes.WinError(ctypes.get_last_error())


if __name__ == '__main__':
    main()
