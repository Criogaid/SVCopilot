"""Find local catalogue IDs/names in an exact-owned host's readable memory.

Read-only discovery: catalogue records, physical directories and memory hits
are separate observations, not installed/activated inventory conclusions.
No injection, host calls, credentials, raw memory dumps or model writes.
"""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
import re
import time

from probe_track_removal_native import Process, filetime
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]


class MemoryRegion(ctypes.Structure):
    _fields_ = [('base', ctypes.c_uint64), ('allocation', ctypes.c_uint64),
                ('allocation_protect', wintypes.DWORD), ('partition', wintypes.WORD),
                ('size', ctypes.c_uint64), ('state', wintypes.DWORD),
                ('protect', wintypes.DWORD), ('kind', wintypes.DWORD)]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--owned-report', type=Path, required=True)
    p.add_argument('--reference-report', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-mib', type=int, default=2048)
    p.add_argument('--seconds', type=int, default=120)
    p.add_argument('--follow-report', type=Path,
                   help='Search raw IDs plus references to stable string/object hits from this prior scan')
    p.add_argument('--metadata-report', type=Path,
                   help='Focus on physical names/IDs decoded by inspect_voice_metadata')
    p.add_argument('--include-images', action='store_true',
                   help='Also search image regions for references to prior stable hits')
    a = p.parse_args()
    if a.include_images and not a.follow_report:
        p.error('Image scanning requires a prior reference report')
    out = a.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    assert a.max_mib > 0 and a.seconds > 0
    owner = json.loads(a.owned_report.read_bytes())
    ref = json.loads(a.reference_report.read_bytes())
    assert owner['status'] == 'deployed_and_open_readback_passed'
    assert owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
    assert ref['restored'] and not ref['pending_remote_completion']
    assert snapshot() == owner['after'] == ref['identity']
    process = Process(owner['new_pid'])
    assert filetime(process) == ref['creation_filetime'] and process.state() == (True, None)
    assert process.path.resolve() == Path(owner['after']['path']).resolve()
    assert sha(process.path.with_name('dwmapi.dll')) == owner['installed_after_sha256']
    old = ROOT / 'captures/revalidation-20261018/voice-inventory-live-v1'
    native = json.loads((old / 'live-v3/000-native.json').read_bytes().rstrip(b'\0'))
    literal_file = old / 'root-literals-v1.json'
    literals = json.loads(literal_file.read_bytes())['rows']
    image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    base = int(re.search(r'^#define\s+SV_HOST_IMAGE_BASE\s+(0x[0-9a-fA-F]+)',
                        (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf8'), re.M)[1], 16)
    for row in literals:
        raw = bytes.fromhex(row['hex']); start = int(row['va'], 16) - base
        assert image[start:start + len(raw)] == raw == row['value'].encode() + b'\0'
    data_root = Path(native['before']['voiceInventory']['roamingAppData']).joinpath(
        *(row['value'] for row in literals[:2]))
    databases = data_root / literals[2]['value']
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'pid': owner['new_pid'],
              'creation_filetime': ref['creation_filetime'], 'identity': owner['after'],
              'data_root': str(data_root), 'databases_path': str(databases),
              'json': [], 'directories': [], 'terms': [],
              'regions': [], 'failed_reads': [], 'bytes_read': 0,
              'limits': ['Catalogue JSON is not installation/activation proof.',
                         ('Private/mapped/image readable regions.' if a.include_images else
                          'Private/mapped readable regions only; images excluded.'),
                         '32 hits per pattern; changing/unreadable memory can be missed.',
                         'Hits alone do not prove a live owner or registered database.'],
              'inputs': {str(a.owned_report.resolve()): sha(a.owned_report),
                         str(a.reference_report.resolve()): sha(a.reference_report),
                         str(literal_file): sha(literal_file),
                         str(old / 'live-v3/000-native.json'): sha(old / 'live-v3/000-native.json'),
                         str(ROOT / 'captures/synthv-unpacked-fixed.exe'): hashlib.sha256(image).hexdigest(),
                         str(ROOT / 'sdk/backend/live/sv_layout.h'): sha(ROOT / 'sdk/backend/live/sv_layout.h'),
                         str(Path(__file__).resolve()): sha(__file__)}}
    patterns = {}

    def term(value, source, kind):
        if not isinstance(value, str) or len(value) < 3:
            return
        for encoding in ('utf8', 'utf-16-le'):
            # UUIDs can occur inside a path or serialized JSON, so requiring
            # a trailing NUL would incorrectly miss those occurrences.
            terminated = not kind.endswith('-id') and not a.metadata_report
            raw = (value + ('\0' if terminated else '')).encode(encoding)
            if raw not in patterns:
                item = {'value': value, 'encoding': encoding, 'terminated': terminated,
                        'sources': [], 'hits': []}
                patterns[raw] = item
                report['terms'].append(item)
            patterns[raw]['sources'].append({'kind': kind, 'source': source})

    focus = None
    if a.metadata_report:
        metadata = json.loads(a.metadata_report.read_bytes())
        assert metadata['status'] == 'physical_metadata_decoded' and metadata['data_root'] == str(data_root)
        report['inputs'][str(a.metadata_report.resolve())] = sha(a.metadata_report)
        focus = {row['id'] for voice in metadata['voices'] for row in voice['catalogue_matches']}
        for voice in metadata['voices']:
            assert sha(voice['metadata_path']) == voice['sha256']
            term(voice['name'], voice['metadata_path'], 'physical-metadata-name')
    for path in sorted((databases / 'meta').glob('*.json')):
        if focus is not None and path.stem not in focus:
            continue
        assert not path.is_symlink() and path.stat().st_size < 1024 * 1024
        value = json.loads(path.read_bytes())
        row = {'path': str(path), 'sha256': sha(path), 'id': path.stem,
               'name': value.get('name'), 'vendor': value.get('vendor')}
        report['json'].append(row)
        term(path.stem, str(path), 'catalogue-id')
        if not a.follow_report:
            term(value.get('name'), str(path), 'catalogue-name')
        name = value.get('name', '')
        alias = re.sub(r'(?: AI)?(?: 2| II)$', '', name)
        if alias != name and not a.follow_report:
            term(alias, str(path), 'derived-name-without-generation')
    for path in sorted(databases.iterdir()):
        if path.is_dir() and not path.is_symlink() and re.fullmatch(r'[0-9a-fA-F-]{36}', path.name):
            report['directories'].append({'id': path.name, 'path': str(path),
                                          'versions': [x.name for x in path.iterdir() if x.is_dir()]})
            term(path.name, str(path), 'physical-directory-id')
    layout = (ROOT / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf8')
    for name in ('SV_TAG_VOICE_DB_MANAGER', 'SV_TAG_PRODUCT_REGISTRY',
                 'SV_TAG_DB_VERSION_NATIVE', 'SV_TAG_DB_VERSION_LEGACY'):
        value = int(re.search(r'^#define\s+' + name + r'\s+(0x[0-9a-fA-F]+)', layout, re.M)[1], 16)
        patterns[value.to_bytes(8, 'little')] = {'value': name, 'encoding': 'pointer64',
                                                'sources': [], 'hits': []}
        report['terms'].append(patterns[value.to_bytes(8, 'little')])
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                     ctypes.POINTER(MemoryRegion), ctypes.c_size_t]
    kernel.VirtualQueryEx.restype = ctypes.c_size_t
    kernel.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    kernel.ReadProcessMemory.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x410, False, owner['new_pid'])  # QUERY_INFORMATION | VM_READ
    assert handle and ctypes.sizeof(MemoryRegion) == 48
    if a.follow_report:
        prior = json.loads(a.follow_report.read_bytes())
        assert prior['identity'] == owner['after'] and prior['creation_filetime'] == ref['creation_filetime']
        report['inputs'][str(a.follow_report.resolve())] = sha(a.follow_report)
        for item in prior['terms']:
            if item['encoding'] not in ('utf8', 'pointer64') or len(item['value']) < 4:
                continue
            for hit in item['hits'][:4]:
                address = hit['address']
                if item['encoding'] == 'utf8':
                    suffix = '\0' if item.get('terminated', True) else ''
                    needle = (item['value'] + suffix).encode('utf8')
                else:
                    tag = re.search(r'^#define\s+' + item['value'] +
                                    r'\s+(0x[0-9a-fA-F]+)', layout, re.M)
                    needle = int(tag[1], 16).to_bytes(8, 'little')
                buffer = ctypes.create_string_buffer(len(needle)); got = ctypes.c_size_t()
                if not kernel.ReadProcessMemory(handle, address, buffer, len(needle), ctypes.byref(got)) or buffer.raw != needle:
                    continue
                raw = address.to_bytes(8, 'little')
                if raw not in patterns:
                    found = {'value': hex(address), 'encoding': 'reference64',
                             'sources': [{'kind': 'prior-stable-hit', 'value': item['value']}], 'hits': []}
                    patterns[raw] = found
                    report['terms'].append(found)
    deadline = time.monotonic() + a.seconds
    overlap = max(map(len, patterns)) - 1
    address = 0
    try:
        while True:
            if time.monotonic() >= deadline or report['bytes_read'] >= a.max_mib * 1024 * 1024:
                report['status'] = 'bounded_scan_incomplete'
                break
            region = MemoryRegion()
            if not kernel.VirtualQueryEx(handle, address, ctypes.byref(region), ctypes.sizeof(region)):
                report['query_terminal_error'] = ctypes.get_last_error()
                report['status'] = 'scan_finished' if report['query_terminal_error'] == 87 else 'query_failed'
                break
            end = region.base + region.size
            assert end > address
            address = end
            kinds = (0x20000, 0x40000, 0x1000000) if a.include_images else (0x20000, 0x40000)
            if region.state != 0x1000 or region.kind not in kinds or region.protect & 0x101:
                continue
            row = {'base': region.base, 'size': region.size, 'allocation': region.allocation,
                   'protect': region.protect, 'kind': region.kind}
            report['regions'].append(row)
            offset = 0
            while offset < region.size:
                if time.monotonic() >= deadline or report['bytes_read'] >= a.max_mib * 1024 * 1024:
                    break
                count = min(2 * 1024 * 1024, region.size - offset)
                buffer = ctypes.create_string_buffer(count)
                got = ctypes.c_size_t()
                ok = kernel.ReadProcessMemory(handle, region.base + offset, buffer, count, ctypes.byref(got))
                data = buffer.raw[:got.value]
                report['bytes_read'] += got.value
                if not ok:
                    report['failed_reads'].append({'address': region.base + offset,
                                                   'size': count, 'read': got.value})
                for raw, item in patterns.items():
                    start = 0
                    while len(item['hits']) < 32:
                        hit = data.find(raw, start)
                        if hit < 0:
                            break
                        location = region.base + offset + hit
                        if not item['hits'] or item['hits'][-1]['address'] != location:
                            item['hits'].append({'address': location, 'allocation': region.allocation,
                                                 'region': region.base, 'kind': region.kind})
                        start = hit + 1
                offset += count if count == region.size - offset else count - overlap
            if len(report['regions']) % 100 == 0:
                print('read MiB', report['bytes_read'] // (1024 * 1024), flush=True)
        report['same_process_survives'] = process.state() == (True, None) and filetime(process) == ref['creation_filetime']
        assert report['same_process_survives'] and snapshot() == owner['after']
        for row in report['json']:
            assert sha(row['path']) == row['sha256']
        report['matched_terms'] = sum(bool(row['hits']) for row in report['terms'])
    finally:
        kernel.CloseHandle(handle)
        process.close()
        (out / 'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(report['status'], 'MiB', report['bytes_read'] // (1024 * 1024),
          'matched terms', report.get('matched_terms'), flush=True)


if __name__ == '__main__':
    main()
