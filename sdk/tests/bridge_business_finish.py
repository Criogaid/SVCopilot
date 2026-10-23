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
    # Earlier phases can explicitly finish the outer scope's native bracket.
    # Re-establish this fixture immediately before the raw finish observation.
    status = s.rpc('session.status', {})
    session = {'initial_status': status, 'rebegin_response': None}
    s.report['focused_finish_session'] = session
    s.save()
    s.check(type(status) is dict and type(status.get('active')) is bool,
            'focused finish initial session status has a boolean active flag')
    if not status['active']:
        begun = s.rpc('session.begin', {})
        session['rebegin_response'] = begun
        s.save()
        # sv_rpc_legacy.c returns {ok: bool, active: bool} for session.begin.
        s.check(type(begun) is dict and begun.get('ok') is True and begun.get('active') is True,
                'explicit focused finish native bracket begins successfully')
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
