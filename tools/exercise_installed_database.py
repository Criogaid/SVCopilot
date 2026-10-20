"""Read-only installed-descriptor query/refusal evidence on the actual C ABI."""
import json


def exercise(bridge, obj, native, rpc, same, check, handles, baseline):
    def unchanged(label, step):
        # Post-call model getters can recreate an environment after setup2.
        # Ownership is measured immediately at the C return, above that read.
        same(label + ' whole model/history unchanged',
             {key: value for key, value in step['after'].items() if key != 'sessionActive'},
             {key: value for key, value in step['before'].items() if key != 'sessionActive'})

    def query(label, name='__sv2_query_missing__', version='opaque-version', setup=2,
              expected=-5, active=False, **flags):
        request = dict(name=name, version=version, setup=setup, **flags)
        step = native(label, 'rpc-dispatch', structured={'installedDatabaseQuery': request},
                      preserve_session=active)
        value = step['installedDatabaseC']
        same(label + ' public export', step['installedDatabaseExported'], True)
        same(label + ' actual public status', value['status'], expected)
        same(label + ' complete descriptor size', value['bytes'], 256)
        same(label + ' complete sentinel output retained',
             [value['beforeHex'], value['afterHex']], ['a5' * 256] * 2)
        same(label + ' complete guarded storage retained',
             [value['guardedBeforeHex'], value['guardedAfterHex']], ['a5' * 272] * 2)
        same(label + ' guards', value['guards'], True)
        same(label + ' actual worker invocation', value['worker'], step['worker'])
        same(label + ' immediate session ownership',
             [value['activeBefore'], value['activeAfter']], [active, active])
        same(label + ' immediate environment retained',
             [value['environmentBefore'], value['environmentAfter'], value['sameEnvironment']],
             [setup != 2, setup != 2, True])
        unchanged(label, step)

    def raw(label, method, params, setup=2, active=False, invalid=False, duplicate=None):
        wire = json.dumps(dict(jsonrpc='2.0', id='查询 "\n🎵', method=method, params=params),
                          ensure_ascii=False, separators=(',', ':'))
        if duplicate:
            key, spelling = duplicate
            encoded = json.dumps(params[key], ensure_ascii=False, separators=(',', ':'))
            source = json.dumps(key) + ':' + encoded
            same(label + ' single duplicate source', wire.count(source), 1)
            wire = wire.replace(source, source + ',' + spelling + ':' + encoded, 1)
        step = native(label, 'rpc-dispatch', structured={
            'rawRpc': wire, 'rawRpcCapacity': 4096, 'rawRpcSetup': setup}, preserve_session=active)
        value = step['rawRpcC']
        same(label + ' exported dispatcher', step['rpcExported'], True)
        same(label + ' actual wire', value['request'], wire)
        same(label + ' C terminal and guarded capacity',
             [value['status'], value['guards'], value['capacity']], [0, True, 4096])
        response = json.loads(value['response'])
        same(label + ' response identity', [response['jsonrpc'], response['id']], ['2.0', '查询 "\n🎵'])
        same(label + ' no success result', 'result' in response, False)
        same(label + ' first error and no attempted setter',
             [response['error'][key] for key in ('code', 'sdkCode', 'cleanupCode', 'attempted')],
             [-32602 if invalid else -32000, -3 if invalid else -5, 0, False])
        same(label + ' immediate caller ownership',
             [value['activeBefore'], value['activeAfter']], [active, active])
        same(label + ' no environment created before refusal',
             [value['environmentBefore'], value['environmentAfter'], value['sameEnvironment']],
             [setup != 2, setup != 2, True])
        unchanged(label, step)

    query('installed-db-query-cold')
    for label, name, version, flags, expected in (
        ('null-output', 'x', 'v', {'nullOutput': True}, -2),
        ('empty-name', '', 'v', {}, -3),
    ):
        query('installed-db-' + label, name, version, expected=expected, **flags)
    keys = {'name': '__sv2_query_missing__', 'version': 'opaque-version'}
    raw('installed-db-rpc-cold', 'sv_get_installed_database', keys)
    # Out-of-model but wire-valid index proves NOT_READY precedes navigation.
    raw('installed-db-bind-cold', 'sv_bind_installed_singer', dict(keys, trackIndex=2147483647))
    raw('installed-db-duplicate', 'sv_get_installed_database', keys, invalid=True,
        duplicate=('name', '"\\u006eame"'))
    raw('installed-db-nul', 'sv_get_installed_database', dict(keys, name='x\0y'), invalid=True)
    same('installed database caller begins', rpc('session.begin')['active'], True)
    try:
        query('installed-db-query-caller', setup=0, active=True)
        raw('installed-db-bind-caller', 'sv_bind_installed_singer', dict(keys, trackIndex=2147483647),
            setup=0, active=True)
    finally:
        same('installed database caller finish', rpc('session.finish')['ok'], True)
    same('installed database final caller inactive', rpc('session.status')['active'], False)
    return {'status': 'observed_installed_database_registry_not_ready', 'positive_completed': False,
            'remaining': ['Ready-registry exact C/RPC descriptor equality and native binding readback/undo remain unexercised.']}
