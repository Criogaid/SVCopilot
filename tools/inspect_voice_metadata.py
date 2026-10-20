"""Read installed-directory voice metadata; never reads license/session files.

Build 131585 metadata reader/writer evidence is recorded in C_ABI_REVALIDATION.md.
This identifies physical installations, not activation or live registration.
Uses Git for Windows' existing OpenSSL library in this Python process only.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class BlowfishKey(ctypes.Structure):
    _fields_ = [('P', ctypes.c_uint32 * 18), ('S', ctypes.c_uint32 * 1024)]


def reverse_words(data):
    return b''.join(data[i:i + 4][::-1] for i in range(0, len(data), 4))


def read_metadata(path, crypto):
    """Decode the native path-keyed, little-endian Blowfish metadata format."""
    data = path.read_bytes()
    if not data or len(data) > 65536 or len(data) % 8:
        raise ValueError('Invalid metadata size')
    path_hash = 0
    for character in str(path):
        path_hash = (path_hash * 101 + ord(character)) & ((1 << 64) - 1)
    key = BlowfishKey()
    crypto.BF_set_key(ctypes.byref(key), 8, struct.pack('<Q', path_hash))
    plain = bytearray()
    for offset in range(0, len(data), 8):
        result = ctypes.create_string_buffer(8)
        crypto.BF_ecb_encrypt(reverse_words(data[offset:offset + 8]), result,
                              ctypes.byref(key), 0)
        plain.extend(reverse_words(result.raw))
    padding = plain[-1]
    if not 1 <= padding <= 8 or plain[-padding:] != bytes([padding]) * padding:
        raise ValueError('Metadata padding does not match native path key')
    fields = {}
    for line in bytes(plain[:-padding]).decode('utf8').splitlines():
        if not line:
            continue
        number, separator, value = line.partition('=')
        if not separator or not number.isdecimal() or number in fields:
            raise ValueError('Invalid metadata key/value record')
        fields[number] = value
    if not all(fields.get(number) for number in ('0', '1', '2')):
        raise ValueError('Missing name/version/vendor metadata')
    # Do not export other fields or arbitrary decrypted data.
    return {'name': fields['0'], 'version': fields['1'], 'vendor': fields['2']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--discovery-report', type=Path, required=True,
                        help='Retained probe_voice_json_memory report with observed data root')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Output must be a new captures JSON path')
    source = args.discovery_report.resolve()
    discovery = json.loads(source.read_bytes())
    parents = {Path(row['path']).parent for row in discovery['directories']}
    if len(parents) != 1:
        raise ValueError('Discovery must identify one physical databases directory')
    databases = parents.pop()
    if databases.parent != Path(discovery['data_root']):
        raise ValueError('Physical databases directory is outside the observed data root')
    if not databases.is_dir() or databases.is_symlink():
        raise ValueError('Observed databases directory is missing or redirected')
    git = shutil.which('git')
    if not git:
        raise RuntimeError('Git for Windows is required for its existing OpenSSL library')
    library = Path(git).resolve().parent.parent / 'mingw64/bin/libcrypto-3-x64.dll'
    crypto = ctypes.CDLL(str(library))
    crypto.BF_set_key.argtypes = [ctypes.POINTER(BlowfishKey), ctypes.c_int, ctypes.c_void_p]
    crypto.BF_set_key.restype = None
    crypto.BF_ecb_encrypt.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                     ctypes.POINTER(BlowfishKey), ctypes.c_int]
    crypto.BF_ecb_encrypt.restype = None
    report = {'status': 'incomplete', 'data_root': discovery['data_root'], 'voices': [],
              'limits': ['Physical metadata is not activation or live registration proof.'],
              'inputs': {str(source): sha(source), str(Path(__file__).resolve()): sha(__file__),
                         str(library): sha(library)}}
    for directory in discovery['directories']:
        if not re.fullmatch(r'[0-9a-fA-F-]{36}', directory['id']):
            raise ValueError('Invalid physical directory ID')
        parent = databases / directory['id']
        if parent.is_symlink() or str(parent) != directory['path']:
            raise ValueError('Physical directory identity differs')
        for version in sorted(parent.iterdir()):
            if not version.name.isdecimal() or not version.is_dir() or version.is_symlink():
                continue
            path = version / 'm'
            if path.is_symlink():
                raise ValueError('Redirected metadata file')
            before = sha(path)
            fields = read_metadata(path, crypto)
            if fields['version'] != version.name or sha(path) != before:
                raise ValueError('Metadata version or file changed')
            matches = [row for row in discovery['json']
                       if (row['name'], row['vendor']) == (fields['name'], fields['vendor'])]
            for row in matches:
                if sha(row['path']) != row['sha256']:
                    raise ValueError('Catalogue input changed')
            report['voices'].append(dict(fields, directory_id=directory['id'],
                                         metadata_path=str(path), sha256=before,
                                         catalogue_matches=matches))
    report['status'] = 'physical_metadata_decoded'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    for row in report['voices']:
        print(row['directory_id'], row['version'], row['name'], flush=True)


if __name__ == '__main__':
    main()
