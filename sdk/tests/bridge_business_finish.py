"""Real native finish/observer and scope-cleanup regression; no import I/O."""


def run(s, f):
    # These names are ordinary successful business data, not error-envelope
    # completion flags. The real client and recording proxy must preserve them.
    note = s.own(s.call('SV.create', ['Note']))
    value = {'pendingRemoteCompletion': True, 'nested': {'pending_remote_completion': True}}
    oracle = 'explicit ordinary recursive metadata input; only error-envelope flags describe RPC completion'
    s.expect('Note.setScriptData', s.call('Note.setScriptData', ['completion-word-data', value], note),
             None, 'ordinary completion-word metadata setter VOID', oracle)
    actual = s.call('Note.getScriptData', ['completion-word-data'], note)
    s.expect('Note.setScriptData', actual, value, 'successful business data stores flags without latching transport',
             oracle, dimension='effect')
    s.expect('Note.getScriptData', actual, value, 'successful metadata flags remain complete business data', oracle)
    s.release(note)
    before = s.native_snapshot('focused-finish-before')['businessState']
    s.check(before['sdkActive'] is True and before['environment'] > 0,
            'scope owns an active native environment before explicit finish')
    result = s.call('SV.finish')
    s.finish_observation()
    after = s.report['finish_observation']
    oracle = 'immediate GUI raw env.finished before getters; native observer active/commit count; explicit one finish'
    s.expect('SV.finish', result, None, 'native finish returns official VOID', oracle)
    s.expect('SV.finish', {key: after[key] for key in ('environment', 'finished', 'sdkActive', 'commitCount')},
             {'environment': before['environment'], 'finished': True, 'sdkActive': False,
              'commitCount': before['commitCount'] + 1},
             'native finish immediately notifies observer once without replacing environment', oracle, dimension='effect')
    return {'closes': ['SV.finish'], 'scope': 'outer real Python client skips redundant finish on inactive native session'}
