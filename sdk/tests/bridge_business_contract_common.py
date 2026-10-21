"""Business-case specification helpers, not evidence of a completed live test.

The generated method inventory owns names/arities. These specifications own
chosen business scenarios and their independent sources of expected values.
An HTTP success or a schema match alone must never promote a case to verified.
"""
from copy import deepcopy


def parameter(name, kind, optional=False):
    result = {'name': name, 'type': kind}
    if optional:
        result['optional'] = True
    return result


def contract(parameters, returns, business, expected, oracle, *, args=None,
             arrange='byte-identical sample copy; serial, explicitly owned session',
             effects=None, undo='read-only', status='specified'):
    checks = ['return_value']
    if effects is not None:
        checks.extend(['state_effect', 'source_isolation', 'restoration'])
    return {
        'parameters': parameters, 'returns': returns, 'business': business,
        'cases': [{'id': 'normal-business', 'arrange': arrange,
                   'args': [] if args is None else args,
                   'expected': deepcopy(expected), 'effects': deepcopy(effects),
                   'oracle': oracle, 'verifies': checks}],
        'undo': undo, 'evidence': [oracle], 'status': status,
    }


def metadata_contracts(classname):
    """The same official script-data contract is qualified on each real class.

    Use an owned clone where possible, otherwise a newly attached scratch member.
    Exact expected values come from explicit input, never a previous getter.
    """
    key = 'sv2.business.' + classname
    value = {'enabled': True, 'number': 17, 'items': [1, None, '测试']}
    inputs = 'explicit key/value below; docs/BRIDGE_JSON.md recursive script data'
    setup = 'isolated receiver, clear original metadata only after snapshot for explicit restoration'
    state = {'key': key, 'value': value}
    specs = {
        'setScriptData': ([parameter('key', 'string'), parameter('value', 'json')], 'void',
                          [key, value], None, state,
                          'Store an owned recursive value under the exact UTF-8 key.'),
        'getScriptData': ([parameter('key', 'string')], 'json', [key], value, None,
                          'Return the complete recursive stored value; a missing key returns null.'),
        'hasScriptData': ([parameter('key', 'string')], 'boolean', [key], True, None,
                          'Report presence of the explicit key, including stored null values.'),
        'getScriptDataKeys': ([], 'array:string', [], [key], None,
                              'Return all keys; use one dedicated key so order is unambiguous.'),
        'removeScriptData': ([parameter('key', 'string')], 'void', [key], None,
                             {'hasKey': False, 'keys': []}, 'Remove the key and its value.'),
        'clearScriptData': ([], 'void', [], None, {'keys': []}, 'Remove every script-data key.'),
    }
    return {classname + '.' + name: contract(params, returns, business, expected,
            inputs, args=args, arrange=setup, effects=effects,
            undo='official script-data mutation; verify the specific receiver transaction rather than inventing undo')
            for name, (params, returns, args, expected, effects, business) in specs.items()}


def base_contracts(classname, *, parent, indexed=False, detached=False, index=None):
    source = 'captures/revalidation-20261020/nested-bindings/static-v1/registrations.json; fixture ownership graph'
    result = {
        classname + '.getParent': contract([], 'NestedObject|null',
            'Return an independently owned wrapper for the model parent, or null for a detached/root object.',
            {'modelIdentity': parent} if parent else None, source),
        classname + '.isMemoryManaged': contract([], 'boolean',
            'Report whether the script wrapper owns the detached native model; attached borrowed models are false.',
            detached, source),
    }
    if indexed:
        result[classname + '.getIndexInParent'] = contract([], 'int64',
            'Return the official Lua index (one-based for attached children, zero for the selected detached clone).',
            index if index is not None else {'formula': 'selected file child ordinal + 1'}, source)
    return result
