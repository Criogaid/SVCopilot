"""Check two static PE imports and own-process native lock calls.

This builds/runs an isolated executable and never contacts the DAW.
The authoritative unpacked image uses file offset == RVA.
"""
import argparse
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
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'captures'):
        parser.error('Output must be NEW below captures')
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'commands': [], 'imports': [],
              'limits': ['Static import identity and normal own-process recursive locking only.',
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
        for descriptor in range(directory, directory + directory_size, 20):
            original, stamp, forwarder, name, iat = struct.unpack_from('<IIIII', raw, descriptor)
            if not any((original, stamp, forwarder, name, iat)):
                break
            if cstring(name).lower() != 'ntdll.dll':
                continue
            check('ntdll has name lookup table', original != 0)
            for slot, expected in wanted.items():
                index = (slot - base - iat) // 8
                if index < 0 or slot - base - iat != index * 8:
                    continue
                lookup = original + index * 8
                if lookup + 8 > len(raw):
                    continue
                target = struct.unpack_from('<Q', raw, lookup)[0]
                if not target or target & (1 << 63) or target + 2 >= len(raw):
                    continue
                actual = cstring(target + 2)
                check(hex(slot) + ' expected import', actual == expected)
                report['imports'].append({'slot_va': hex(slot), 'dll': 'ntdll.dll', 'name': actual,
                                          'descriptor_rva': hex(descriptor), 'lookup_rva': hex(lookup),
                                          'name_rva': hex(target + 2)})
        check('both distinct slots resolved', {int(row['slot_va'], 16) for row in report['imports']} == set(wanted))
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
        report['status'] = 'passed_static_import_and_owned_process_lock_abi'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'status': report['status'], 'checks': len(report['checks'])}))


if __name__ == '__main__':
    main()
