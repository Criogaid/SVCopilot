"""Replay real ready installed descriptors, no-donor bindings and computed F0.

Never calls the host. Descriptor expectations come from retained, locked native
version bytes and the independently checked producer ABI, not the exercise's
expected values, the public C selector, or its RPC wrapper.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import struct

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('name', 'language', 'phoneset', 'languageOverride',
          'phonesetOverride', 'backendType', 'version')
WIDTHS = (64, 32, 32, 32, 32, 32, 32)
SUFFIXES = ('query-c', 'query-rpc', 'bind', 'noop', 'f0-voiced',
            'f0-void', 'undo', 'redo', 'undo-final')
IMAGE_SHA = 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'


def encode_descriptor(database):
    if set(database) != set(FIELDS):
        raise ValueError('Incomplete seven-field database')
    chunks = []
    for key, width in zip(FIELDS, WIDTHS):
        if type(database[key]) is not str:
            raise ValueError('Non-string database field')
        value = database[key].encode('utf8')
        if b'\0' in value or len(value) >= width:
            raise ValueError('Unrepresentable database field ' + key)
        chunks.append(value.ljust(width, b'\0'))
    return b''.join(chunks)


def model(snapshot):
    result = copy.deepcopy(snapshot)
    # This separately verified diagnostic exists only in the initial capture.
    result.pop('voiceInventory', None)
    result.pop('sessionActive')
    result.pop('history')
    return result


def restored_content(snapshot):
    result = copy.deepcopy(snapshot)
    result.pop('voiceInventory', None)
    result.pop('sessionActive')
    return content(result)


def version_key(raw, offset):
    return (struct.unpack_from('<i', raw, offset)[0], raw[offset + 4],
            struct.unpack_from('<i', raw, offset + 8)[0])


def format_version(key):
    major, tag, minor = key
    if major <= 0 or not 0 < tag < 128 or minor < 0:
        raise ValueError('Unsupported native preferred version key')
    return str(major) if tag == ord('.') and minor == 0 else str(major) + chr(tag) + str(minor)


def native_text(row, key, raw, offset, check, label):
    value = row[key]
    encoded = bytes.fromhex(value['bytesHex'])
    check(label + ' complete UTF8 ' + key, bool(encoded) and encoded[-1:] == b'\0'
          and b'\0' not in encoded[:-1] and encoded[:-1].decode('utf8') == value['value']
          and type(value['pointer']) is int and value['pointer'] != 0
          and value['pointer'] == struct.unpack_from('<Q', raw, offset)[0])
    return value['value']


def inventory_oracle(snapshot, check, label):
    inventory = snapshot['voiceInventory']
    check(label + ' manager-only bounded observation', set(inventory) == {
        'importInitialize', 'importEnter', 'importLeave', 'expectedInitialize',
        'expectedEnter', 'expectedLeave', 'lockApiMatches', 'manager', 'vtable',
        'lockAcquired', 'arrayHeaderHex', 'count', 'headerOnly', 'entries',
        'lockReleased', 'versionsOnly'})
    check(label + ' acquired and released actual initialized manager lock',
          all(inventory[key] is True for key in ('lockApiMatches', 'lockAcquired', 'lockReleased', 'versionsOnly'))
          and inventory['vtable'] == 0x14158F3B0 and type(inventory['manager']) is int
          and inventory['manager'] != 0 and inventory['headerOnly'] is False
          and all(inventory['import' + key] == inventory['expected' + key] != 0
                  for key in ('Initialize', 'Enter', 'Leave')))
    header = bytes.fromhex(inventory['arrayHeaderHex'])
    check(label + ' complete native manager array header', len(header) == 16)
    pointer, capacity, count = struct.unpack('<Qii', header)
    check(label + ' complete manager entry sequence', pointer != 0
          and 0 < count <= 512 and capacity >= count
          and count == inventory['count'] == len(inventory['entries']))
    descriptors = {}
    names = {}
    seen_objects = set()
    for i, entry in enumerate(inventory['entries']):
        prefix = label + ' entry ' + str(i)
        raw = bytes.fromhex(entry['rawHex'])
        check(prefix + ' complete entry prefix and live shared owner', len(raw) == 0x148
              and type(entry['object']) is int and entry['object'] != 0
              and type(entry['control']) is int and entry['control'] != 0
              and entry['object'] not in seen_objects)
        seen_objects.add(entry['object'])
        preferred = version_key(raw, 0x44)
        check(prefix + ' preferred key decoded from raw bytes', preferred == (
            entry['preferredMajor'], entry['preferredTag'], entry['preferredMinor']))
        begin, end, limit = struct.unpack_from('<QQQ', raw, 0x130)
        check(prefix + ' complete bounded shared version vector', begin <= end <= limit
              and (end - begin) % 16 == 0 and (end - begin) // 16 == len(entry['versions']) <= 128
              and (begin != 0 or begin == end == limit))
        entry_name = native_text(entry, 'name', raw, 0x10, check, prefix)
        vendor = native_text(entry, 'vendor', raw, 0x18, check, prefix)
        selected = []
        for vi, version in enumerate(entry['versions']):
            part = prefix + ' version ' + str(vi)
            value = bytes.fromhex(version['rawHex'])
            check(part + ' complete version prefix and live shared owner', len(value) == 0x91
                  and type(version['object']) is int and version['object'] != 0
                  and type(version['control']) is int and version['control'] != 0)
            table = struct.unpack_from('<Q', value)[0]
            key = version_key(value, 0x28)
            check(part + ' raw tag key and readiness flags', table == version['vtable']
                  and table in (0x14158F210, 0x14158F420)
                  and key == (version['major'], version['tag'], version['minor'])
                  and version['initialized'] == value[0x34] in (0, 1)
                  and version['loadFailed'] == value[0x90] in (0, 1)
                  and version['ready'] is (value[0x34] == 1 and value[0x90] == 0))
            name = native_text(version, 'name', value, 0x18, check, part)
            language = native_text(version, 'language', value, 0x50, check, part)
            phoneset = native_text(version, 'phoneset', value, 0x58, check, part)
            if key == preferred:
                check(part + ' preferred version is initialized and supported',
                      value[0x34] == 1 and value[0x90] == 0)
                database = dict(name=name, language=language, phoneset=phoneset,
                                languageOverride='', phonesetOverride='',
                                backendType='SVR3', version=format_version(key))
                encode_descriptor(database)
                selected.append(database)
        if entry['versions']:
            check(prefix + ' one exact preferred initialized version', len(selected) == 1)
            database = selected[0]
            identity = (database['name'], database['version'])
            check(prefix + ' unique unambiguous installed identity', identity not in descriptors
                  and bool(entry_name) and bool(database['name']))
            descriptors[identity] = database
            names[identity] = vendor
    check(label + ' three actual preferred initialized local versions', len(descriptors) == 3)
    return descriptors, names


def verify_scan(scan, descriptors, vendors, check):
    check('actual worker installed count and invalid output preservation', scan['count'] == 3
          and [scan[key] for key in ('nullStatus', 'zeroStatus', 'negativeStatus')] == [-2, -3, -3]
          and scan['invalidBufferHex'] == 'a5' * 480 and scan['queries'] == scan['refs'] == [])
    check('fixed actual capacity observations', [row['capacity'] for row in scan['scans']] == [1, 8, 16, 64])
    full_items = None
    for row in scan['scans']:
        capacity = row['capacity']
        if capacity == 1:
            check('insufficient actual C scan leaves whole output unchanged', row['status'] == -7
                  and row['items'] == [] and row['bufferHex'] == 'a5' * 480)
            continue
        check('three actual C scan rows', row['status'] == len(row['items']) == 3)
        identities = []
        encoded = b''
        for item in row['items']:
            check('complete installed C scan row', set(item) == {
                'name', 'vendor', 'version', 'language', 'pitchRange', 'vdbUri'})
            key = (item['name'], item['version'])
            check('actual C identity matches independent native preferred version', key in descriptors
                  and item['vdbUri'] == item['name'] and item['vendor'] == vendors[key])
            identities.append(key)
            for name, width in zip(('name', 'vendor', 'version', 'language', 'pitchRange', 'vdbUri'),
                                   (64, 64, 32, 32, 32, 256)):
                value = item[name].encode('utf8')
                check('complete bounded C scan text ' + name, len(value) < width and b'\0' not in value)
                encoded += value.ljust(width, b'\0')
        check('exact independent installed keys and no duplicated scan row',
              len(set(identities)) == 3 and set(identities) == set(descriptors))
        check('all actual scan bytes and untouched unused capacity', bytes.fromhex(row['bufferHex'])
              == encoded + b'\xa5' * (480 * (capacity - 3)))
        if full_items is not None:
            check('all installed scan fields stable across capacities', row['items'] == full_items)
        full_items = row['items']


def resolved_database(saved, index):
    local = copy.deepcopy(([saved['mainRef']] + saved['groups'])[index]['database'])
    if index and not local['name']:
        result = copy.deepcopy(saved['mainRef']['database'])
        if local['languageOverride']:
            result.update(languageOverride=local['languageOverride'], phonesetOverride=local['phonesetOverride'])
        if local['version'] != '-2':
            result['version'] = local['version']
    else:
        result = local
    if result['version'] == '-2':
        result['version'] = '-1'
    return result


def fixture_queries(fixture):
    saved = fixture['tracks'][6]['groups'][0]
    group = next(row for row in fixture['library'] if row['uuid'] == saved['groupID'])
    note = next(row for row in group['notes'] if row['lyrics'] not in ('', 'br', 'sil')
                and row['duration'] > 0 and row['duration'] % 16 == 0)
    start = saved['blickOffset'] + note['onset'] + note['duration'] // 4
    stride = note['duration'] // 16
    tail = saved['blickOffset'] + max(row['onset'] + row['duration'] for row in group['notes']) + note['duration'] // 4
    return [dict(track=6, ref=1, begin=start, end=start + 16 * stride, step=stride, capacity=17),
            dict(track=6, ref=1, begin=tail, end=tail + 2 * stride, step=stride, capacity=3)]


def rpc_database(value):
    if set(value) != (set(FIELDS) - {'backendType'}) | {'backend'}:
        raise ValueError('Unexpected RPC descriptor schema')
    result = dict(value)
    result['backendType'] = result.pop('backend')
    return result


def verify_static(read, check, image):
    check('original concrete backend literal', image[0x158F4E8:0x158F4ED] == b'SVR3\0')
    check('both producer override replacement literals are empty',
          image[0x134A192] == image[0x134A187] == 0)
    directory = ROOT / 'captures/revalidation-20261020/installed-database-descriptor/static-v1'
    index = read(directory / 'index.json')
    check('descriptor original image identity', index['input_sha256'] == IMAGE_SHA)
    required = {}
    core = {'versionPopulateDescriptor', 'versionLanguage', 'versionPhoneset', 'versionBackend',
            'versionLanguages', 'versionFormatter', 'languageIndexOf', 'stringArrayCopy',
            'stringArrayClear', 'bufferFree'}
    for row in index['functions']:
        body = read(directory / (row['label'] + '.json'))
        start, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('whole original descriptor function ' + row['label'], start == int(row['va'], 16)
              and len(raw) == end - start and raw == image[start - 0x140000000:end - 0x140000000])
        required[start] = raw.hex()
    check('all independent producer core functions present', core <= {row['label'] for row in index['functions']})
    for table in index['tables']:
        address = int(table['va'], 16)
        raw = bytes.fromhex(table['bytes_hex'])
        check('original concrete version table ' + table['va'], raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
        # These actual virtual slots select language/phoneset/backend; both
        # concrete table prefixes in this build dispatch to the same getters.
        check('version language phoneset and backend slots',
              [struct.unpack_from('<Q', raw, offset)[0] for offset in (0x10, 0x18, 0x28)]
              == [0x1407182F0, 0x140718310, 0x140718350])
        required[address] = raw.hex()
    directory = ROOT / 'captures/revalidation-20261019/computed-pitch/static'
    index = read(directory / 'index.json')
    check('F0 original image identity', index['input_sha256'] == IMAGE_SHA)
    for row in index['functions']:
        body = read(directory / (row['label'] + '.json'))
        start, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('whole original computed F0 function ' + row['label'], start == int(row['va'], 16)
              and len(raw) == end - start and raw == image[start - 0x140000000:end - 0x140000000])
        required[start] = raw.hex()
    for table in index['tables']:
        address, raw = int(table['va'], 16), bytes.fromhex(table['bytes_hex'])
        check('whole original computed F0 table ' + table['va'],
              raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
        required[address] = raw.hex()
    directory = ROOT / 'captures/revalidation-20261018/voice-inventory-v1/manager-static-v1'
    for label in ('descriptorLookup', 'lookupByNameVersion', 'managerCtor'):
        body = read(directory / (label + '.json'))
        start, end = int(body['va'], 16), int(body['end_va'], 16)
        raw = bytes.fromhex(body['bytes_hex'])
        check('whole original initialized manager function ' + label, len(raw) == end - start
              and raw == image[start - 0x140000000:end - 0x140000000])
        required[start] = raw.hex()
    gate = read(ROOT / 'captures/revalidation-20261019/voice-current/ida-gate.json')
    selected = {'databaseSetter', 'descriptorEqual', 'descriptorAssign', 'descriptorCopy',
                'databaseActionUndo', 'databaseActionPerform', 'actionPerformBridge',
                'resolvedDescriptor', 'releaseDescriptor', 'utf8_ctor', 'string_release'}
    for row in gate['ranges']:
        if row['label'] in selected:
            address, raw = row['address'], bytes.fromhex(row['hex'])
            check('whole original shared database owner ' + row['label'],
                  raw == image[address - 0x140000000:address - 0x140000000 + len(raw)])
            required[address] = raw.hex()
    check('all shared binding and cleanup gates present', selected <= {row['label'] for row in gate['ranges']})
    return required


def verify_business(run, steps, queries, calls, fixture, check, read, live):
    labels = ['ready-inventory'] + ['ready-' + str(i) + '-' + suffix
                                   for i in range(3) for suffix in SUFFIXES] + ['ready-final']
    check('exact independent ordered twenty-nine native stages', list(steps) == labels)
    summary = run['installed_database_ready']
    check('explicit inventory final and successful exercise schema', summary['inventoryLabel'] == labels[0]
          and summary['finalLabel'] == labels[-1] and summary['exercise']['status'] == 'passed_installed_database_ready'
          and summary['exercise']['positive_completed'] is True
          and [summary['exercise'][key] for key in ('track', 'ref', 'transactionsPerBinding')] == [6, 1, 1])
    initial = steps['ready-inventory']
    check('native inventory and exported scan explicitly requested', queries['ready-inventory']['action'] == 'read'
          and queries['ready-inventory']['inventoryVersionsOnly'] is True
          and queries['ready-inventory']['installedSingers'] is True)
    first, vendors = inventory_oracle(initial['before'], check, 'before')
    second, after_vendors = inventory_oracle(initial['after'], check, 'after')
    check('point-in-time locked native version observations agree', first == second and vendors == after_vendors
          and initial['before']['voiceInventory'] == initial['after']['voiceInventory'])
    verify_scan(initial['workerInstalledSingers'], first, vendors, check)
    proposed = summary['expectedDescriptors']
    check('exact independent three-descriptor set', len(proposed) == 3
          and len({(row['name'], row['version']) for row in proposed}) == 3
          and {(row['name'], row['version']) for row in proposed} == set(first)
          and all(row == first[(row['name'], row['version'])] for row in proposed))
    # Only case ordering is supplied by the controller. Every field below is
    # recovered anew from the independently checked native records.
    descriptors = [first[(row['name'], row['version'])] for row in proposed]
    baseline = initial['after']
    check('inventory preserves all captured model and history', model(initial['before']) == model(baseline)
          and initial['before']['history'] == baseline['history'])
    file_projection(baseline, fixture, check)
    check('independent saved TimeAxis', baseline['timeaxis']['tempo'] == fixture['time']['tempo']
          and [{key: value for key, value in row.items() if key != 'positionBlick'}
               for row in baseline['timeaxis']['meter']] == fixture['time']['meter'])
    check('initial clean history', [baseline['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
    donors = {row['database']['name'] for track in fixture['tracks']
              for row in [track['mainRef'], *track['groups']] if row['database']['name']}
    check('all selected voices have no project donor', not donors.intersection(row['name'] for row in descriptors))
    check('saved populated F0 Ref inherits its Track database', fixture['tracks'][6]['groups'][0]['database']['name'] == '')
    intervals = fixture_queries(fixture)
    current_model, current_history = model(baseline), baseline['history']

    def unchanged(label):
        step = steps[label]
        check(label + ' full model TimeAxis current unchanged', model(step['before']) == model(step['after']) == current_model)
        check(label + ' complete history unchanged', step['before']['history'] == step['after']['history'] == current_history)

    def changed(label, wanted, cursor, redo_history=None):
        nonlocal current_model, current_history
        step = steps[label]
        check(label + ' exact preceding complete state', model(step['before']) == current_model
              and step['before']['history'] == current_history)
        history = step['after']['history']
        check(label + ' complete independent model after operation', model(step['after']) == wanted)
        check(label + ' one real native transaction and dirty state',
              [history[key] for key in ('count', 'cursor', 'stampMismatch')] == [1, cursor, bool(cursor)]
              and set(history) == set(baseline['history'])
              and all(history[key] == baseline['history'][key] for key in ('document', 'manager', 'savedStamp')))
        check(label + ' saved or changed stamp', history['currentStamp'] != history['savedStamp']
              if cursor else history['currentStamp'] == history['savedStamp'])
        check(label + ' title dirty marker', history['windowTitle'].endswith('*') is bool(cursor))
        if redo_history is not None:
            check(label + ' exact original changed history restored', history == redo_history)
        current_model, current_history = model(step['after']), copy.deepcopy(history)

    def c_query(label, database):
        step, request = steps[label], queries[label]
        value = step['installedDatabaseC']
        encoded = encode_descriptor(database).hex()
        check(label + ' exact exported worker arguments', request['action'] == 'rpc-dispatch'
              and request['installedDatabaseQuery'] == dict(name=database['name'], version=database['version'], setup=2)
              and step['installedDatabaseExported'] is True and value['status'] == 0
              and value['worker'] == step['worker'] != step['guiBefore']
              and value['name'] == database['name'] and value['version'] == database['version']
              and value['nameHex'] == database['name'].encode('utf8').hex() and value['nullOutput'] is False)
        check(label + ' all descriptor bytes and guards', value['bytes'] == 256
              and value['beforeHex'] == 'a5' * 256 and value['guardedBeforeHex'] == 'a5' * 272
              and value['database'] == database and value['afterHex'] == encoded
              and value['guardedAfterHex'] == 'a5' * 8 + encoded + 'a5' * 8 and value['guards'] is True)
        check(label + ' immediate cold query ownership', [value[key] for key in (
            'activeBefore', 'activeAfter', 'environmentBefore', 'environmentAfter', 'sameEnvironment')]
            == [False, False, False, False, True])

    def raw_rpc(label, database, binding):
        step, request = steps[label], queries[label]
        method = 'sv_bind_installed_singer' if binding else 'sv_get_installed_database'
        params = dict(name=database['name'], version=database['version'])
        if binding:
            params['trackIndex'] = 6
        identifier = label + ' 查询 🎵'
        expected = dict(jsonrpc='2.0', id=identifier, method=method, params=params)
        wire = json.dumps(expected, ensure_ascii=False, separators=(',', ':'))
        value = step['rawRpcC']
        check(label + ' actual raw exported C request', request['action'] == 'rpc-dispatch'
              and request['rawRpc'] == value['request'] == wire
              and request['rawRpcCapacity'] == value['capacity'] == 4096
              and request['rawRpcSetup'] == 2 and step['rpcExported'] is True
              and value['status'] == 0 and value['guards'] is True)
        reply = json.loads(value['response'])
        check(label + ' complete successful response envelope', set(reply) == {'jsonrpc', 'id', 'result'}
              and reply['jsonrpc'] == '2.0' and reply['id'] == identifier)
        result = reply['result']
        check(label + ' exact success result', set(result) == ({'status', 'trackIndex', 'database'}
              if binding else {'database'}) and rpc_database(result['database']) == database)
        if binding:
            check(label + ' actual successful target Track', result['status'] == 'ok' and result['trackIndex'] == 6)
        check(label + ' immediate inactive ownership', value['activeBefore'] is value['activeAfter'] is False
              and value['environmentBefore'] is False)
        if not binding:
            check(label + ' query does not create an environment', value['environmentAfter'] is False and value['sameEnvironment'] is True)
        else:
            check(label + ' binding finishes its newly created owner',
                  value['environmentAfter'] is True and value['sameEnvironment'] is False)

    def c_bind(label, database):
        request, step = queries[label], steps[label]
        check(label + ' exact actual C Track setter request', request['action'] == 'database'
              and request['databaseWrite'] == dict(target='track', track=6, ref=0, fields=[database[key] for key in FIELDS]))
        value = step['databaseWrite']
        check(label + ' C readback and copied input ownership', value['readStatus'] == 0
              and value['afterSdk'] == database and value['callerBeforeHex'] == encode_descriptor(database).hex()
              and value['callerAfterHex'] == 'dd' * 256 and value['activeAfterCall'] is False)

    # Decode the ordinary bridge receiver graph and bind official F0 reads to
    # each native sampler interval through the controller's RPC cursor.
    wrappers = {}
    computed = []
    open_calls = []
    by_cursor = {row['label']: row['rpc_cursor'] for row in run['steps']}
    cursors = [by_cursor[label] for label in labels]
    check('native observations have bounded monotone RPC cursors',
          all(type(value) is int and 0 <= value <= len(calls) for value in cursors)
          and cursors == sorted(cursors))
    for index, (query, reply) in enumerate(calls, 1):
        method, params = query['method'], query.get('params', {})
        check('only approved ordinary observation or cleanup routes', method in {
            'sv_get_project_info', 'session.begin', 'session.finish', 'session.status',
            'bridge.call', 'bridge.free', 'ui.open_project'})
        check('ordinary observations and cleanup succeed', 'error' not in reply)
        result = reply['result']
        if method == 'bridge.call':
            operation, args = params['method'], params['args']
            parent = wrappers.get(params.get('handle'))
            if operation == 'getProject':
                check('root F0 Project has no receiver or arguments', 'handle' not in params and args == [])
                identity = ('project',)
            elif operation == 'getTrack':
                check('official F0 Track receiver and index', parent == ('project',) and args == [7])
                identity = ('track', 6)
            elif operation == 'getGroupReference':
                check('official F0 extra Ref receiver and index', parent == ('track', 6) and args == [2])
                identity = ('ref', 6, 1)
            elif operation == 'getTarget':
                check('official F0 Group target receiver', parent == ('ref', 6, 1) and args == [])
                identity = ('group', 6, 1)
            elif operation == 'getUUID':
                check('official F0 saved Group UUID', parent == ('group', 6, 1) and args == []
                      and result == fixture['tracks'][6]['groups'][0]['groupID'])
                continue
            elif operation == 'getComputedPitchForGroup':
                check('actual computed pitch receives the Ref owner', 'handle' not in params and len(args) == 4
                      and set(args[0]) == {'__handle__'} and wrappers.get(args[0]['__handle__']) == ('ref', 6, 1)
                      and isinstance(result, list))
                computed.append((index, args[1:], result))
                continue
            else:
                raise AssertionError('Unapproved bridge operation ' + operation)
            token = result['__handle__']
            check('fresh actual F0 model owner token', type(token) is int and token > 0 and token not in wrappers)
            wrappers[token] = identity
        elif method == 'bridge.free':
            check('every actual F0 owner release accounted for', params['handle'] in wrappers and result == {'freed': True})
            wrappers.pop(params['handle'])
        elif method == 'ui.open_project':
            open_calls.append((index, params))
        elif method == 'session.finish':
            check('successful actual notification finish', result['ok'] is True)
        if index in [by_cursor['ready-' + str(i) + '-undo'] for i in range(3)]:
            check('all temporary model owners gone before native undo', not wrappers)
    check('all official model owners released and one final exact reopen', not wrappers
          and len(open_calls) == 1 and open_calls[0][1] == {'path': baseline['path']})
    check('reopen occurs after all business history', open_calls[0][0] > by_cursor['ready-2-undo-final']
          and open_calls[0][0] <= by_cursor['ready-final'])
    observed_polls = []
    cases = summary['exercise']['cases']
    check('three successful exercise cases, used only as claimed output', len(cases) == 3)
    for i, database in enumerate(descriptors):
        prefix = 'ready-' + str(i)
        c_query(prefix + '-query-c', database)
        unchanged(prefix + '-query-c')
        raw_rpc(prefix + '-query-rpc', database, False)
        unchanged(prefix + '-query-rpc')
        wanted = copy.deepcopy(model(baseline))
        saved = copy.deepcopy(fixture['tracks'][6])
        saved['mainRef']['database'] = copy.deepcopy(database)
        for ri, ref in enumerate(wanted['tracks'][6]['refs']):
            ref['database'] = resolved_database(saved, ri)
            if ri == 0:
                ref['localDatabase'] = copy.deepcopy(database)
        check(prefix + ' binding is an actual model change', wanted != current_model)
        (c_bind if i == 0 else lambda label, db: raw_rpc(label, db, True))(prefix + '-bind', database)
        changed(prefix + '-bind', wanted, 1)
        bound_history = copy.deepcopy(current_history)
        (c_bind if i else lambda label, db: raw_rpc(label, db, True))(prefix + '-noop', database)
        unchanged(prefix + '-noop')
        path = live / (prefix + '-f0-polls.json')
        polls = read(path)
        check(prefix + ' retained independent fixture intervals', polls['queries'] == intervals)
        rows = polls['polls']
        check(prefix + ' bounded finite progress observations', len(rows) >= 2
              and all(type(row['elapsed']) in (int, float) and math.isfinite(row['elapsed'])
                      and 0 <= row['elapsed'] < 125 for row in rows)
              and [row['elapsed'] for row in rows] == sorted(row['elapsed'] for row in rows)
              and all(set(row) == {'elapsed', 'values'} for row in rows[:-1])
              and set(rows[-1]) == {'elapsed', 'values', 'kind'} and rows[-1]['kind'] == 'void')
        for row in rows[:-1]:
            check(prefix + ' genuine incomplete or finite official array', isinstance(row['values'], list)
                  and len(row['values']) in (0, 17) and all(value is None or
                      type(value) in (int, float) and math.isfinite(value) for value in row['values']))
        voiced = rows[-2]['values']
        check(prefix + ' completed actual voiced interval', len(voiced) == 17
              and all(type(value) in (int, float) and math.isfinite(value) for value in voiced)
              and rows[-2]['elapsed'] < 121 and rows[-1]['values'] == [None] * 3)
        lower, upper = by_cursor[prefix + '-noop'], by_cursor[prefix + '-undo']
        actual = [row for row in computed if lower < row[0] <= upper]
        check(prefix + ' every retained poll is an actual ordinary bridge response',
              len(actual) == len(rows) and [row[2] for row in actual] == [row['values'] for row in rows]
              and all(row[1] == [intervals[0][key] for key in ('begin', 'step', 'capacity')] for row in actual[:-1])
              and actual[-1][1] == [intervals[1][key] for key in ('begin', 'step', 'capacity')])
        check(prefix + ' final polls precede corresponding native C sampler', actual[-2][0] <= by_cursor[prefix + '-f0-voiced']
              and by_cursor[prefix + '-f0-voiced'] < actual[-1][0] <= by_cursor[prefix + '-f0-void'])
        observed_polls.extend(actual)
        results = []
        for j, suffix in enumerate(('voiced', 'void')):
            label = prefix + '-f0-' + suffix
            query, step = queries[label], steps[label]
            check(label + ' exact actual worker C sample request', query['action'] == 'f0' and query['f0'] == intervals[j])
            values = voiced if not j else [None] * 3
            samples = [dict(blick=intervals[j]['begin'] + n * intervals[j]['step'],
                            pitch=0.0 if value is None else struct.unpack('<f', struct.pack('<f', value))[0],
                            hasVoice=value is not None) for n, value in enumerate(values)]
            check(label + ' actual successful semitone VOID count and coordinates', step['f0']['status'] == 0
                  and step['f0']['count'] == intervals[j]['capacity'] and step['f0']['samples'] == samples)
            unchanged(label)
            results.append(dict(query=intervals[j], samples=samples))
        for suffix, action, cursor in (('undo', 'undo', 0), ('redo', 'redo', 1), ('undo-final', 'undo', 0)):
            label = prefix + '-' + suffix
            check(label + ' actual official history action', queries[label]['action'] == action)
            changed(label, wanted if cursor else model(baseline), cursor, bound_history if cursor else None)
        case = cases[i]
        check(prefix + ' claimed exercise output independently reproduced', case['key'] == dict(name=database['name'], version=database['version'])
              and case['database'] == database and case['bindingEntry'] == ('C' if i == 0 else 'RPC')
              and Path(case['f0']['polls']).resolve() == path.resolve() and case['f0']['results'] == results)
    check('no hidden or extra official F0 observations', observed_polls == computed)
    final = steps['ready-final']
    file_projection(final['before'], fixture, lambda label, ok: check('final-before ' + label, ok))
    file_projection(final['after'], fixture, lambda label, ok: check('final-after ' + label, ok))
    check('final native read after exact reopen', queries['ready-final']['action'] == 'read'
          and restored_content(final['before']) == restored_content(final['after']) == restored_content(baseline)
          and [final['after']['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_installed_database_ready.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'verify_retake.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = dict(status='incomplete', checks=[], inputs={}, limits=[
        'Three actual preferred initialized versions in this registered session, not license validation or autonomous cold startup.',
        'Independent native version fields and static producer oracle; three no-donor Track bindings, opposite-entry equal writes and native history.',
        'Seventeen real voiced and three VOID samples per voice in one saved Ref; no audio quality, arbitrary concurrency or full-cache coverage.'])

    def read(path):
        path = Path(path)
        data = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return json.loads(data.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append(dict(label=label, passed=bool(condition)))
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build_report)
        check('complete successful frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0
                  and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained frozen ' + category, all(sha(args.build_report.parent / category / row['path'])
                  == row['sha256'] for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored ready-positive workflow', run['status'] == 'passed_installed_database_ready'
              and run['positive_completed'] is True and run['restored'] is True
              and run['pending_remote_completion'] is False)
        retained = []
        for row in run['inputs']:
            check('producer retained input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [value for value in retained if isinstance(value, dict)
                  and value.get('status') == 'deployed_and_open_readback_passed']
        helpers = [value for value in retained if isinstance(value, dict) and 'features' in value
                   and 'outputs' in value and 'sources' in value]
        check('one explicit deployment and native helper', len(owners) == len(helpers) == 1)
        owner, helper = owners[0], helpers[0]
        physical = [value for value in retained if isinstance(value, dict)
                    and value.get('status') == 'physical_metadata_decoded']
        check('one independent retained expected-name source', len(physical) == 1
              and len(physical[0]['voices']) == 3
              and len({row['name'] for row in physical[0]['voices']}) == 3)
        for voice in physical[0]['voices']:
            check('independent expected-name metadata retained ' + voice['name'],
                  sha(voice['metadata_path']) == voice['sha256'])
        check('ready case names match independent expected names',
              {row['name'] for row in run['installed_database_ready']['expectedDescriptors']}
              == {row['name'] for row in physical[0]['voices']})
        check('exact detached owner process incarnation', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('deployed DLL equals frozen product output',
              sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll') == owner['installed_after_sha256'])
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('explicit diagnostic-only layout projection', 'diagnostic_layout' in run)
        verify_diagnostic_layout(run['diagnostic_layout'], build, helper, run, check)
        check('recorded product inputs match complete frozen baseline', bool(product)
              and all(compiled.get(path) == digest for path, digest in product.items()
                      if path != 'sdk/backend/live/sv_layout.h'))
        for row in build['sources']:
            source = row['path']
            if source.startswith(('sdk/', 'adapter/')) and not source.startswith(('sdk/tests/', 'adapter/tests/')) and source != 'sdk/backend/live/sv_layout.h':
                check('unchanged maintained product source ' + source, sha(ROOT / source) == row['sha256'])
        check('four unchanged product outputs', {row['path'] for row in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
            and all(sha(ROOT / row['path']) == row['sha256'] for row in build['outputs']))
        sources = {'tools/probe_sdk_product.py': 'tool.py',
                   'tools/exercise_installed_database_ready.py': 'exercise_installed_database_ready.py',
                   'tools/installed_database_ready_oracle.py': 'installed_database_ready_oracle.py',
                   'tools/probe_track_retention.py': 'probe_track_retention.py',
                   'tools/probe_factory_arities.py': 'probe_factory_arities.py'}
        check('all executed producer source roles explicit', set(run['sources']) == set(product) | set(sources))
        for source, snapshot in sources.items():
            check('frozen executed producer ' + source, sha(args.live / snapshot) == run['sources'][source])
            report['inputs'][str((args.live / snapshot).resolve())] = sha(args.live / snapshot)
        check('successful retained strict helper', helper['status'] == 'passed'
              and {'timeaxis', 'names', 'rpc-dispatch', 'installed-singers', 'computed-pitch'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256'] for row in helper['sources'] + helper['outputs'])
              and all(row['exit'] == 0 for row in helper['commands']))
        check('original and test-copy bytes unchanged', all(sha(owner['fixture'][key])
              == owner['fixture']['sha256'] for key in ('source', 'copy')))
        fixture = read(owner['fixture']['source'])
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original host image', hashlib.sha256(image).hexdigest() == IMAGE_SHA)
        required = verify_static(read, check, image)
        check('unique native stages', len({row['label'] for row in run['steps']}) == len(run['steps']))
        queries = {}
        reference_ranges = None
        for row in run['steps']:
            label = row['label']
            check(label + ' request/output retained hashes', sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            query = queries[label] = read(row['request'])
            check(label + ' full standard model capture', query['extended'] is query['voiceState'] is query['localDatabase'] is True
                  and query['expectedPath'] == owner['fixture']['copy'] and query['explicit'] is False)
            ranges = {item['address']: item['hex'] for item in query['ranges']}
            check(label + ' bounded exact immutable gates', 0 < len(ranges) == len(query['ranges']) <= 64
                  and ranges == required)
            if reference_ranges is None:
                reference_ranges = ranges
            check(label + ' identical immutable gates in every stage', ranges == reference_ranges)
        steps = verify_native_steps(run, read, check, image)
        calls = []
        for index, row in enumerate(run['calls'], 1):
            query, reply = row['request'], json.loads(row['response'])
            check('actual sequential successful HTTP envelope ' + str(index), row['http_status'] == 200
                  and query['id'] == reply['id'] == index and reply['jsonrpc'] == '2.0'
                  and (('result' in reply) != ('error' in reply)))
            if 'wire_json' in row:
                check('retained escaped request meaning', json.loads(row['wire_json']) == query)
            calls.append((query, reply))
        statuses = [reply['result'] for query, reply in calls if query['method'] == 'session.status']
        check('final caller session inactive', statuses and statuses[-1]['active'] is False)
        verify_business(run, steps, queries, calls, fixture, check, read, args.live)
        report.update(status='passed_installed_database_ready_raw_evidence_replay', positive_completed=True)
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
