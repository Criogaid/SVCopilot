"""Producer oracle for a stable, locked installed-version native observation.

Descriptor language/phoneset come from the selected version, not entry metadata.
Scan descriptive language/pitchRange are checked structurally and across scans;
this module makes no independent metadata or activation assertion for them.
"""
import struct


def expected_descriptors(snapshot, expected_names, check):
    """Accept a whole native step; return three seven-field descriptor dicts.

    Requires before/after.voiceInventory from inventoryVersionsOnly, and the
    root workerInstalledSingers from installedSingers. Does not query the host.
    """
    def need(label, condition):
        check('ready descriptor oracle ' + label, bool(condition))
        if not condition:
            raise ValueError('ready descriptor oracle ' + label)

    def raw(value, size, label):
        need(label + ' hex string', isinstance(value, str))
        data = bytes.fromhex(value)
        need(label + ' exact bytes', len(data) == size)
        return data

    def key(data, offset):
        return struct.unpack_from('<i', data, offset)[0], data[offset + 4], struct.unpack_from('<i', data, offset + 8)[0]

    def copied_string(owner, data, offset, label):
        pointer = struct.unpack_from('<Q', data, offset)[0]
        need(label + ' pointer', type(owner.get('pointer')) is int and owner['pointer'] == pointer and pointer != 0)
        encoded = bytes.fromhex(owner['bytesHex'])
        need(label + ' terminated copy', encoded.endswith(b'\0') and b'\0' not in encoded[:-1])
        text = encoded[:-1].decode('utf-8', errors='strict')
        need(label + ' decoded copy', owner['value'] == text)
        return text

    need('three distinct expected names', isinstance(expected_names, list) and len(expected_names) == 3
         and all(isinstance(name, str) and name for name in expected_names) and len(set(expected_names)) == 3)
    inventory = snapshot['before']['voiceInventory']
    need('stable complete inventory', inventory == snapshot['after']['voiceInventory'])
    need('versions-only mode', inventory.get('versionsOnly') is True and inventory.get('headerOnly') is False)
    need('actual manager lock', all(inventory.get(field) is True for field in ('lockApiMatches', 'lockAcquired', 'lockReleased')))
    header = raw(inventory['arrayHeaderHex'], 16, 'manager header')
    data, capacity, count = struct.unpack('<Qii', header)
    entries = inventory['entries']
    need('nonempty complete manager array', data != 0 and 0 < count <= capacity and count == inventory['count'] == len(entries))
    descriptors, vendors = [], {}
    for entry in entries:
        body = raw(entry['rawHex'], 0x148, 'entry')
        preferred = key(body, 0x44)
        need('preferred raw key', preferred == (entry['preferredMajor'], entry['preferredTag'], entry['preferredMinor']))
        begin, end, limit = struct.unpack_from('<QQQ', body, 0x130)
        versions = entry['versions']
        need('complete version vector', begin <= end <= limit and (end - begin) % 16 == 0 and (end - begin) // 16 == len(versions))
        if not versions:
            continue
        need('local vector and positive preferred key', begin != 0 and preferred[0] > 0)
        selected = []
        for version in versions:
            need('live shared version pair', type(version.get('object')) is int and version['object'] > 0
                 and type(version.get('control')) is int and version['control'] > 0)
            value = raw(version['rawHex'], 0x91, 'version')
            table = struct.unpack_from('<Q', value)[0]
            need('admitted version class', table == version['vtable'] and table in (0x14158F210, 0x14158F420))
            version_key = key(value, 0x28)
            need('version raw key', version_key == (version['major'], version['tag'], version['minor']))
            if version_key == preferred:
                selected.append((version, value))
        need('unique selected preferred version', len(selected) == 1)
        version, value = selected[0]
        need('initialized selected version', value[0x34] == version['initialized'] == 1
             and value[0x90] == version['loadFailed'] == 0 and version['ready'] is True)
        major, tag, minor = preferred
        need('valid opaque version key', tag != 0 and minor >= 0)
        formatted = str(major) if tag == ord('.') and minor == 0 else str(major) + chr(tag) + str(minor)
        name = copied_string(version['name'], value, 0x18, 'version name')
        language = copied_string(version['language'], value, 0x50, 'version language')
        phoneset = copied_string(version['phoneset'], value, 0x58, 'version phoneset')
        vendor = copied_string(entry['vendor'], body, 0x18, 'entry vendor')
        need('unique nonempty selected name', name and name not in vendors)
        need('descriptor fits native caller fields', all(len(text.encode('utf-8')) < width
             for text, width in ((name, 64), (language, 32), (phoneset, 32), (formatted, 32))))
        vendors[name] = vendor
        descriptors.append(dict(name=name, language=language, phoneset=phoneset,
                                languageOverride='', phonesetOverride='', backendType='SVR3', version=formatted))
    need('exact three expected local names', len(descriptors) == 3 and set(vendors) == set(expected_names))
    worker = snapshot['workerInstalledSingers']
    need('actual exported count', worker['count'] == 3)
    need('invalid scan contracts', [worker[field] for field in ('nullStatus', 'zeroStatus', 'negativeStatus')] == [-2, -3, -3])
    need('invalid scan preserves caller', raw(worker['invalidBufferHex'], 480, 'invalid scan') == b'\xa5' * 480)
    need('scan capacities', [row['capacity'] for row in worker['scans']] == [1, 8, 16, 64])
    full_items = None
    widths = (64, 64, 32, 32, 32, 256)
    fields = ('name', 'vendor', 'version', 'language', 'pitchRange', 'vdbUri')
    for row in worker['scans']:
        capacity = row['capacity']
        buffer = raw(row['bufferHex'], capacity * 480, 'scan buffer')
        if capacity < 3:
            need('short scan atomic refusal', row['status'] == -7 and row['items'] == [] and buffer == b'\xa5' * len(buffer))
            continue
        need('complete successful scan', row['status'] == 3 and len(row['items']) == 3)
        need('unused scan output untouched', buffer[3 * 480:] == b'\xa5' * (len(buffer) - 3 * 480))
        for index, item in enumerate(row['items']):
            need('all six scan fields', set(item) == set(fields))
            offset = index * 480
            for field, width in zip(fields, widths):
                cell = buffer[offset:offset + width]
                need('scan field terminator ' + field, b'\0' in cell)
                text, padding = cell.split(b'\0', 1)
                need('scan raw field copy ' + field, text.decode('utf-8', errors='strict') == item[field])
                need('scan complete zero padding ' + field, padding == b'\0' * len(padding))
                offset += width
            expected = descriptors[index]
            need('scan independently selected identity', (item['name'], item['version'], item['vdbUri'], item['vendor'])
                 == (expected['name'], expected['version'], expected['name'], vendors[expected['name']]))
        if full_items is None:
            full_items = row['items']
        else:
            need('all six fields stable across capacities', row['items'] == full_items)
    return descriptors
