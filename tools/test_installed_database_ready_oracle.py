"""Offline admission tests for the installed-database producer oracle.

Synthetic records never query a host or establish installed-voice acceptance.
Run directly with python -X utf8 tools/test_installed_database_ready_oracle.py.
"""
import copy
from pathlib import Path
import re
import struct
import unittest

from installed_database_ready_oracle import expected_descriptors


ROOT = Path(__file__).resolve().parents[1]


def native_contract():
    header = (ROOT / 'sdk/include/sv_sdk.h').read_text(encoding='utf-8')
    errors = {name: int(value) for name, value in
              re.findall(r'(SV_ERR_\w+)\s*=\s*(-\d+)', header)}
    body = re.search(r'typedef struct \{([^{}]+)\} sv_singer_info_t;', header, re.S)
    if body is None:
        raise AssertionError('Cannot identify the actual singer summary contract')
    fields = [(name, int(width)) for name, width in
              re.findall(r'char\s+(\w+)\[(\d+)\]', body.group(1))]
    return errors, fields


def fixture():
    errors, fields = native_contract()
    size = sum(width for _, width in fields)
    names = ['Synthetic Voice A', 'Synthetic Voice B', 'Synthetic Voice C']
    entries, items = [], []
    keys = [(201, ord('.'), 0), (200, ord('.'), 7), (199, ord('b'), 2)]
    for index, (name, key) in enumerate(zip(names, keys)):
        entry_raw, version_raw = bytearray(0x148), bytearray(0x91)
        pointer = 0x100000 + index * 0x1000
        struct.pack_into('<iB3xi', entry_raw, 0x44, *key)
        struct.pack_into('<QQQ', entry_raw, 0x130, pointer, pointer + 16, pointer + 16)
        table = 0x14158F420 if index == 1 else 0x14158F210
        struct.pack_into('<Q', version_raw, 0, table)
        struct.pack_into('<iB3xi', version_raw, 0x28, *key)
        version_raw[0x34] = 1

        def owner(data, offset, text, address):
            struct.pack_into('<Q', data, offset, address)
            return dict(pointer=address, value=text, bytesHex=(text.encode('utf-8') + b'\0').hex())

        vendor = owner(entry_raw, 0x18, 'Synthetic Vendor', pointer + 200)
        version = dict(object=pointer + 100, control=pointer + 120, vtable=table,
                       major=key[0], tag=key[1], minor=key[2],
                       initialized=1, loadFailed=0, ready=True)
        for field, offset, text in [('name', 0x18, name),
                                    ('language', 0x50, 'version-language'),
                                    ('phoneset', 0x58, 'version-phones')]:
            version[field] = owner(version_raw, offset, text, pointer + offset + 500)
        version['rawHex'] = version_raw.hex()
        entries.append(dict(rawHex=entry_raw.hex(), preferredMajor=key[0],
                            preferredTag=key[1], preferredMinor=key[2],
                            vendor=vendor, versions=[version]))
        # Explicit independent expected spellings test both formatter branches.
        opaque = ('201', '200.7', '199b2')[index]
        items.append(dict(name=name, vendor='Synthetic Vendor', version=opaque,
                          language='descriptive-entry-language', pitchRange='B3 - B4', vdbUri=name))
    inventory = dict(versionsOnly=True, headerOnly=False, lockApiMatches=True,
                     lockAcquired=True, lockReleased=True,
                     arrayHeaderHex=struct.pack('<Qii', 0x1000, 3, 3).hex(), count=3, entries=entries)
    worker = dict(count=3, nullStatus=errors['SV_ERR_NULL_PTR'],
                  zeroStatus=errors['SV_ERR_INVALID_ARG'], negativeStatus=errors['SV_ERR_INVALID_ARG'],
                  invalidBufferHex='a5' * size, scans=[])
    for capacity in (1, 8, 16, 64):
        buffer = bytearray(b'\xa5' * (capacity * size))
        rows = []
        if capacity >= len(items):
            rows = copy.deepcopy(items)
            for index, item in enumerate(rows):
                offset = index * size
                for field, width in fields:
                    encoded = item[field].encode('utf-8') + b'\0'
                    if len(encoded) > width:
                        raise AssertionError('Synthetic value exceeds actual public field')
                    buffer[offset:offset + width] = encoded.ljust(width, b'\0')
                    offset += width
        worker['scans'].append(dict(capacity=capacity,
                                    status=len(items) if rows else errors['SV_ERR_OUT_OF_RANGE'],
                                    items=rows, bufferHex=buffer.hex()))
    return dict(before={'voiceInventory': inventory},
                after={'voiceInventory': copy.deepcopy(inventory)}, workerInstalledSingers=worker), names


def check(label, condition):
    if not condition:
        raise AssertionError(label)


class InstalledDatabaseReadyOracleTests(unittest.TestCase):
    def reject(self, value, names):
        with self.assertRaises((AssertionError, ValueError)):
            expected_descriptors(value, names, check)

    def test_public_contract_and_positive_descriptor(self):
        errors, fields = native_contract()
        self.assertEqual(errors['SV_ERR_OUT_OF_RANGE'], -7)
        self.assertEqual(errors['SV_ERR_OUT_OF_PROJECT'], -4)
        self.assertEqual(sum(width for _, width in fields), 480)
        value, names = fixture()
        result = expected_descriptors(value, names, check)
        self.assertEqual([item['name'] for item in result], names)
        self.assertEqual([item['version'] for item in result], ['201', '200.7', '199b2'])
        for item in result:
            self.assertEqual(item['language'], 'version-language')
            self.assertEqual(item['phoneset'], 'version-phones')
            self.assertEqual(item['backendType'], 'SVR3')
            self.assertEqual((item['languageOverride'], item['phonesetOverride']), ('', ''))
        self.assertNotEqual(result[0]['language'], value['workerInstalledSingers']['scans'][1]['items'][0]['language'])

    def test_not_ready_empty_and_unstable(self):
        value, names = fixture()
        for label in ('not-ready', 'empty', 'unstable'):
            with self.subTest(label=label):
                bad = copy.deepcopy(value)
                if label == 'not-ready':
                    for side in ('before', 'after'):
                        version = bad[side]['voiceInventory']['entries'][0]['versions'][0]
                        raw = bytearray.fromhex(version['rawHex'])
                        raw[0x34] = 0
                        version.update(initialized=0, ready=False, rawHex=raw.hex())
                elif label == 'empty':
                    for side in ('before', 'after'):
                        bad[side]['voiceInventory'].update(entries=[], count=0,
                            arrayHeaderHex=struct.pack('<Qii', 0, 0, 0).hex())
                else:
                    bad['after']['voiceInventory']['count'] = 2
                self.reject(bad, names)

    def test_wrong_short_capacity_error(self):
        value, names = fixture()
        errors, _ = native_contract()
        value['workerInstalledSingers']['scans'][0]['status'] = errors['SV_ERR_OUT_OF_PROJECT']
        self.reject(value, names)

    def test_nonzero_padding_in_each_public_field(self):
        value, names = fixture()
        _, fields = native_contract()
        offset = 0
        for field, width in fields:
            with self.subTest(field=field):
                bad = copy.deepcopy(value)
                row = bad['workerInstalledSingers']['scans'][1]
                buffer = bytearray.fromhex(row['bufferHex'])
                buffer[offset + width - 1] = 1
                row['bufferHex'] = buffer.hex()
                self.reject(bad, names)
            offset += width


if __name__ == '__main__':
    unittest.main()
