"""Ready installed descriptors, no-donor binding, computed F0 and restoration.

Inventory selection and seven-field expectations are supplied by the controller
from a separate locked native version snapshot and actual exported C scan.
"""
import copy
import json
import math
from pathlib import Path
import struct
import time

from probe_track_retention import resolved_database


FIELDS = ('name', 'language', 'phoneset', 'languageOverride', 'phonesetOverride', 'backendType', 'version')


def descriptor_bytes(database):
    chunks = []
    for key, size in zip(FIELDS, (64, 32, 32, 32, 32, 32, 32)):
        value = database[key].encode('utf-8')
        if b'\0' in value or len(value) >= size:
            raise ValueError('Descriptor field exceeds the public representation: ' + key)
        chunks.append(value + b'\0' * (size - len(value)))
    return b''.join(chunks)


def rpc_database(value):
    """The shared RPC names backend differently from native snapshot JSON."""
    if set(value) != (set(FIELDS) - {'backendType'}) | {'backend'}:
        raise ValueError('Unexpected shared RPC database schema')
    result = dict(value)
    result['backendType'] = result.pop('backend')
    return result


def model(snapshot):
    value = copy.deepcopy(snapshot)
    value.pop('sessionActive')
    value.pop('history')  # Required and checked separately at every capture.
    # Only the initial oracle capture requests inventory; the controller
    # validates that separate locked read, not these ordinary model captures.
    value.pop('voiceInventory', None)
    return value


def f0_queries(fixture, track, ref):
    saved = fixture['tracks'][track]['groups'][ref - 1]
    group = next(g for g in fixture['library'] if g['uuid'] == saved['groupID'])
    note = next(n for n in group['notes'] if n['lyrics'] not in ('', 'br', 'sil')
                and n['duration'] > 0 and n['duration'] % 16 == 0)
    duration, offset = note['duration'], saved['blickOffset']
    begin = offset + note['onset'] + duration // 4
    step = duration // 16
    tail = offset + max(n['onset'] + n['duration'] for n in group['notes']) + duration // 4
    return [dict(track=track, ref=ref, begin=begin, end=begin + 16 * step, step=step, capacity=17),
            dict(track=track, ref=ref, begin=tail, end=tail + 2 * step, step=step, capacity=3)]


def bounded_f0(bridge, obj, native, rpc, same, check, handles, fixture, expected,
               prefix, out, pending, verify_capture, track=6, ref=1):
    """Wait only for computation, retaining every ordinary bridge response.

    No registry polling, synthesis call, cleanup after an unknown remote call,
    or fallback to score pitch. The controller owns failure restoration.
    """
    queries = f0_queries(fixture, track, ref)
    owned = []
    def acquire(method, token=None, args=None):
        check(prefix + ' no pending call before acquiring model', not pending())
        value = obj(method, token, args)
        owned.append(value)
        return value
    project = acquire('getProject')
    target_track = acquire('getTrack', project, [track + 1])
    target_ref = acquire('getGroupReference', target_track, [ref + 1])
    target = acquire('getTarget', target_ref)
    same(prefix + ' actual F0 Group UUID', bridge('getUUID', target),
         fixture['tracks'][track]['groups'][ref - 1]['groupID'])
    polls, results = [], []
    path = Path(out) / (prefix + '-f0-polls.json')
    start = time.monotonic()
    deadline = start + 120.0
    def save():
        path.write_text(json.dumps({'queries': queries, 'polls': polls}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    query = queries[0]
    while True:
        check(prefix + ' computation deadline not expired', time.monotonic() < deadline)
        check(prefix + ' no outstanding computation request', not pending())
        values = bridge('getComputedPitchForGroup', None,
                        [{'__handle__': target_ref}, query['begin'], query['step'], query['capacity']])
        polls.append({'elapsed': time.monotonic() - start, 'values': values})
        save()
        check(prefix + ' ordinary computed result is an array', isinstance(values, list))
        if len(values) == 17 and all(type(v) in (float, int) and math.isfinite(v) for v in values):
            break
        check(prefix + ' incomplete result uses only number or VOID elements',
              len(values) in (0, 17) and all(v is None or type(v) in (float, int) and math.isfinite(v) for v in values))
        check(prefix + ' no pending request before bounded wait', not pending())
        remaining = deadline - time.monotonic()
        check(prefix + ' computation ready within 120 seconds', remaining > 0)
        time.sleep(min(0.5, remaining))
    for index, suffix in enumerate(('voiced', 'void')):
        query = queries[index]
        if index:
            check(prefix + ' no pending request before VOID read', not pending())
            values = bridge('getComputedPitchForGroup', None,
                            [{'__handle__': target_ref}, query['begin'], query['step'], query['capacity']])
            polls.append({'elapsed': time.monotonic() - start, 'kind': 'void', 'values': values})
            save()
        same(prefix + ' official ' + suffix + ' sample count', len(values), query['capacity'])
        if index:
            same(prefix + ' official VOID samples', values, [None] * 3)
        expected_samples = [dict(blick=query['begin'] + i * query['step'],
                                 pitch=0.0 if v is None else struct.unpack('<f', struct.pack('<f', v))[0],
                                 hasVoice=v is not None) for i, v in enumerate(values)]
        check(prefix + ' no pending request before worker sampler', not pending())
        step = native(prefix + '-f0-' + suffix, 'f0', f0=query)
        verify_capture(prefix + '-f0-' + suffix, step, expected, expected['history'])
        same(prefix + ' actual worker C F0 status', step['f0']['status'], 0)
        same(prefix + ' actual C F0 count', step['f0']['count'], query['capacity'])
        same(prefix + ' actual semitone VOID and project coordinates', step['f0']['samples'], expected_samples)
        results.append({'query': query, 'samples': expected_samples})
    # All temporary ordinary wrappers are gone before the first native undo.
    for token in reversed(owned):
        check(prefix + ' safe completed-call owner release', not pending())
        same(prefix + ' release F0 model owner', rpc('bridge.free', {'handle': token}), {'freed': True})
        while token in handles:
            handles.remove(token)
    return {'polls': str(path), 'results': results}


def exercise(bridge, obj, native, rpc, same, check, handles, baseline, fixture,
             expected_descriptors, out, pending):
    check('ready workflow requires explicit pending-state getter', callable(pending))
    check('ready workflow begins without ordinary bridge owners', not handles)
    same('three independent installed descriptors', len(expected_descriptors), 3)
    check('three unique actual installed keys', len({(d['name'], d['version']) for d in expected_descriptors}) == 3)
    donors = {ref['database']['name'] for track in fixture['tracks']
              for ref in [track['mainRef'], *track['groups']] if ref['database']['name']}
    for database in expected_descriptors:
        same('exact native descriptor schema', set(database), set(FIELDS))
        check('all seven oracle fields are strings', all(type(v) is str for v in database.values()))
        check('installed target has no project donor', database['name'] and database['name'] not in donors)
        same('complete public descriptor size', len(descriptor_bytes(database)), 256)
    same('ready initial history is clean', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    track, ref = 6, 1
    check('fixture existing nonempty inheriting F0 Ref', fixture['tracks'][track]['groups'][ref - 1]['database']['name'] == '')
    f0_queries(fixture, track, ref)  # Derive both intervals before any mutation.
    current = copy.deepcopy(baseline)
    cases = []

    def verify_capture(label, step, expected, history):
        for phase in ('before', 'after'):
            value = step[phase]
            check(label + phase + ' complete history was captured', set(value['history']) == set(baseline['history']))
            same(label + phase + ' all captured model TimeAxis current fields', model(value), model(expected))
            same(label + phase + ' complete history unchanged', value['history'], history)

    def verify_changed(label, step, expected_model, cursor):
        verify_capture(label + '-before', {'before': step['before'], 'after': step['before']}, current, current['history'])
        value = step['after']
        same(label + ' complete captured changed model', model(value), model(expected_model))
        same(label + ' one transaction cursor and saved state',
             [value['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, cursor, bool(cursor)])
        same(label + ' saved history stamp retained', value['history']['savedStamp'], baseline['history']['savedStamp'])
        for key in ('document', 'manager'):
            same(label + ' history owner ' + key, value['history'][key], baseline['history'][key])
        if not cursor:
            same(label + ' current saved stamp restored', value['history']['currentStamp'], baseline['history']['savedStamp'])
        return copy.deepcopy(value)

    def raw(label, method, database, binding=False):
        check(label + ' no pending native request', not pending())
        params = {'name': database['name'], 'version': database['version']}
        if binding: params['trackIndex'] = track
        identifier = label + ' 查询 🎵'
        wire = json.dumps(dict(jsonrpc='2.0', id=identifier, method=method, params=params), ensure_ascii=False, separators=(',', ':'))
        step = native(label, 'rpc-dispatch', structured={'rawRpc': wire, 'rawRpcCapacity': 4096, 'rawRpcSetup': 2})
        value = step['rawRpcC']
        same(label + ' actual exported dispatcher', step['rpcExported'], True)
        same(label + ' worker C exact request capacity status guards',
             [value['request'], value['capacity'], value['status'], value['guards']], [wire, 4096, 0, True])
        reply = json.loads(value['response'])
        same(label + ' complete successful envelope', set(reply), {'jsonrpc', 'id', 'result'})
        same(label + ' response identity', [reply['jsonrpc'], reply['id']], ['2.0', identifier])
        result = reply['result']
        same(label + ' exact success schema', set(result), {'status', 'trackIndex', 'database'} if binding else {'database'})
        if binding: same(label + ' actual bound track', [result['status'], result['trackIndex']], ['ok', track])
        same(label + ' exact canonical seven-field RPC result', rpc_database(result['database']), database)
        same(label + ' immediate inactive owner retained', [value['activeBefore'], value['activeAfter']], [False, False])
        if not binding:
            same(label + ' query creates no environment',
                 [value['environmentBefore'], value['environmentAfter'], value['sameEnvironment']], [False, False, True])
        return step

    def c_bind(label, database):
        check(label + ' no pending native request', not pending())
        step = native(label, 'database', database_write={'target': 'track', 'track': track, 'ref': 0,
                                                        'fields': [database[k] for k in FIELDS]})
        value = step['databaseWrite']
        same(label + ' actual C getter status and seven fields', [value['readStatus'], value['afterSdk']], [0, database])
        same(label + ' caller descriptor copied before write', value['callerBeforeHex'], descriptor_bytes(database).hex())
        same(label + ' caller may overwrite complete descriptor after return', value['callerAfterHex'], 'dd' * 256)
        same(label + ' implicit setter notifications completed', value['activeAfterCall'], False)
        return step

    for i, database in enumerate(expected_descriptors):
        prefix = 'ready-' + str(i)
        check(prefix + ' no unknown pending remote operation', not pending())
        step = native(prefix + '-query-c', 'rpc-dispatch', structured={'installedDatabaseQuery': {
            'name': database['name'], 'version': database['version'], 'setup': 2}})
        value = step['installedDatabaseC']; encoded = descriptor_bytes(database).hex()
        same(prefix + ' actual public worker selector', [step['installedDatabaseExported'], value['status'], value['worker']], [True, 0, step['worker']])
        same(prefix + ' complete initial guarded canary', [value['bytes'], value['beforeHex'], value['guardedBeforeHex']], [256, 'a5' * 256, 'a5' * 272])
        same(prefix + ' complete populated zero-filled descriptor', [value['database'], value['afterHex'], value['guardedAfterHex'], value['guards']],
             [database, encoded, 'a5' * 8 + encoded + 'a5' * 8, True])
        same(prefix + ' immediate no query environment or session',
             [value[k] for k in ('activeBefore', 'activeAfter', 'environmentBefore', 'environmentAfter', 'sameEnvironment')], [False, False, False, False, True])
        verify_capture(prefix + '-query-c', step, current, current['history'])
        step = raw(prefix + '-query-rpc', 'sv_get_installed_database', database)
        verify_capture(prefix + '-query-rpc', step, current, current['history'])
        changed = copy.deepcopy(baseline)
        saved_track = copy.deepcopy(fixture['tracks'][track])
        saved_track['mainRef']['database'] = copy.deepcopy(database)
        for ri, value in enumerate(changed['tracks'][track]['refs']):
            value['database'] = resolved_database(saved_track, ri)
            if not ri: value['localDatabase'] = copy.deepcopy(database)
        if i == 0:
            step = c_bind(prefix + '-bind', database)
        else:
            step = raw(prefix + '-bind', 'sv_bind_installed_singer', database, binding=True)
        current = verify_changed(prefix + '-bind', step, changed, 1)
        step = (raw(prefix + '-noop', 'sv_bind_installed_singer', database, binding=True) if i == 0
                else c_bind(prefix + '-noop', database))
        verify_capture(prefix + '-noop', step, current, current['history'])
        f0 = bounded_f0(bridge, obj, native, rpc, same, check, handles, fixture, current,
                        prefix, out, pending, verify_capture, track, ref)
        for suffix, action, wanted, cursor in (('undo', 'undo', baseline, 0), ('redo', 'redo', changed, 1),
                                               ('undo-final', 'undo', baseline, 0)):
            check(prefix + suffix + ' owners released before history', not handles and not pending())
            step = native(prefix + '-' + suffix, action)
            current = verify_changed(prefix + '-' + suffix, step, wanted, cursor)
        cases.append({'key': {'name': database['name'], 'version': database['version']},
                      'database': copy.deepcopy(database), 'bindingEntry': 'C' if i == 0 else 'RPC', 'f0': f0})
    return {'status': 'passed_installed_database_ready', 'positive_completed': True, 'track': track,
            'ref': ref, 'cases': cases, 'transactionsPerBinding': 1}
