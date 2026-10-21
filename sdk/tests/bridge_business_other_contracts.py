"""Explicit business scenarios for controls, globals, playback and mixer.

These are test specifications. Only a separately recorded value/effect oracle
can establish completion; the old 275-request sweep is not such a gate.
"""
from bridge_business_contract_common import (
    base_contracts, contract, metadata_contracts, parameter as p,
)

CONTRACTS = {}


def add(cls, name, params, result, meaning, expected, oracle, **kw):
    CONTRACTS[cls + '.' + name] = contract(params, result, meaning, expected, oracle, **kw)


def inherited(cls, parent, *, detached=False, indexed=True, index=None):
    CONTRACTS.update(metadata_contracts(cls))
    CONTRACTS.update(base_contracts(cls, parent=parent, indexed=indexed,
                                   detached=detached, index=index))


AUTO = 'tools/automation_interpolation_oracle.py; docs/AUTOMATION_INTERPOLATION_REVALIDATION.md'
AUTO_DEFINITION = 'captures/revalidation-20261018/automation-setters-v1/definitions-live-v1/report.json; keyed pitchDelta definition'
POINTS = [[0, 0], [10, 0], [20, 0], [30, 0]]
inherited('Automation', None, detached=True, index=0)
add('Automation', 'clone', [], 'Automation', 'Deep-copy the selected parameter into a detached owned curve.',
    {'model': 'Automation', 'points': {'fixture': 'selected group pitchDelta.points'}, 'detached': True},
    'tools/verify_automation_clone_live.py', effects={'source': 'unchanged'}, undo='detached clone, no attached history')
for name, result, expected, meaning in [
    ('getType', 'string', 'pitchDelta', 'Return the parameter key, independently selected as pitchDelta.'),
    ('getDefinition', 'json', {'displayName': 'Pitch Deviation', 'typeName': 'pitchDelta',
                             'range': [-1200, 1200], 'defaultValue': 0},
     'Return the keyed static parameter definition, not a range inferred from current points.'),
    ('getInterpolationMethod', 'string', 'cubic', 'Return the selected fixture parameter interpolation mode.'),
    ('getAllPoints', 'array:json', POINTS, 'Return every stored [group-local blick,float32 value] pair in key order.'),
]:
    add('Automation', name, [], result, meaning, expected,
        AUTO_DEFINITION if name == 'getDefinition' else AUTO,
        arrange='isolated pitchDelta clone; removeAll then add explicit constant points at 0,10,20,30')
for name in ('get', 'getLinear'):
    add('Automation', name, [p('position', 'int64|array:int64')], 'number|array:number',
        'Evaluate a group-local blick or ordered blick vector; get uses the stored interpolation mode, getLinear forces linear.',
        0, AUTO, args=[15], arrange='explicit constant points [[0,0],[10,0],[20,0],[30,0]]')
add('Automation', 'getPoints', [p('begin', 'int64'), p('end', 'int64')], 'array:json',
    'Return stored points within the inclusive [begin,end] interval.', POINTS[:2],
    'tools/verify_automation_clone_crud_live.py', args=[0, 10], arrange='explicit constant points')
add('Automation', 'add', [p('position', 'int64'), p('value', 'number')], 'boolean',
    'Insert or replace a point by blick key, projecting its value to float32.', True,
    'tools/verify_automation_clone_crud_live.py', args=[0, 0.0],
    effects={'points': [[0, 0.0]]}, arrange='empty detached pitchDelta clone', undo='detached clone')
add('Automation', 'remove', [p('begin', 'int64'), p('end', 'int64', True)], 'boolean',
    'One argument removes that key; two arguments remove keys in the half-open [begin,end) interval.',
    True, 'tools/verify_automation_clone_crud_live.py', args=[0, 20],
    effects={'points': POINTS[2:]}, arrange='four explicit constant points', undo='detached clone')
add('Automation', 'removeAll', [], 'void', 'Remove every stored point, leaving the parameter default.',
    None, AUTO, effects={'points': [], 'get(15)': 0}, undo='detached clone')
add('Automation', 'simplify', [p('begin', 'int64'), p('end', 'int64'), p('threshold', 'number', True)],
    'boolean', 'Reduce redundant points using the official simplifier and retain the signal within tolerance.',
    True, 'captures/revalidation-20261020/expanded-capabilities/write-static-v1/simplifyCore.json; tools/verify_write_scenarios.py',
    args=[0, 31, .01], effects={'points': [[0, 0], [30, 0]], 'get(15)': 0},
    arrange='four explicit constant points', undo='detached clone')

CONTROL = 'Synthesizer V Studio 2 Pro - Sample Project.svp pitchControls; tools/verify_curve_clone.py; tools/verify_point_clone.py'
for cls in ('PitchControlCurve', 'PitchControlPoint'):
    inherited(cls, None, detached=True, index=0)
    add(cls, 'clone', [], cls, 'Deep-copy the selected file control into a detached owned model.',
        {'model': cls, 'coordinates': {'fixture': 'selected control'}, 'points': 'complete for Curve'},
        CONTROL, effects={'source': 'unchanged'}, undo='detached clone')
    add(cls, 'getPosition', [], 'int64', 'Return the control anchor in group-local blick.',
        {'fixture': 'selected control.pos'}, CONTROL)
    add(cls, 'getPitch', [], 'number', 'Return the anchor pitch in semitones, promoted from float32.',
        {'formula': 'float32(selected control.pitch)'}, CONTROL)
    add(cls, 'setPosition', [p('position', 'int64')], 'void', 'Change the control anchor position.',
        None, CONTROL, args=[123], effects={'position': 123}, undo='detached clone')
    add(cls, 'setPitch', [p('pitch', 'number')], 'void', 'Change anchor pitch using the official float32 projection.',
        None, CONTROL, args=[60.5], effects={'pitch': 60.5}, undo='detached clone')
add('PitchControlPoint', 'isTemporary', [], 'boolean', 'Report the selected persisted/owned point temporary flag.',
    False, 'docs/C_ABI_REVALIDATION.md expanded-capabilities/bridge-live-v4')
add('PitchControlCurve', 'getPoints', [], 'array:json',
    'Return all [relative blick,pitch deviation] points, with values promoted from float32.',
    {'formula': 'complete file point list with float32 value projection'}, CONTROL)
add('PitchControlCurve', 'setPoints', [p('points', 'array:json')], 'void',
    'Replace the owned relative point data, sorted by key; no raw model write is involved.',
    None, 'docs/BRIDGE_JSON.md retake-core/fixed-curve-live-v1',
    args=[[[0, 0], [10, .25], [20, .5]]],
    effects={'points': [[0, 0], [10, .25], [20, .5]]}, undo='detached clone; attached official child-snapshot transaction verified separately')
add('PitchControlCurve', 'getValueAt', [p('position', 'int64')], 'number',
    'Evaluate absolute group position; a stored key returns anchor pitch plus that relative point value.',
    60.75, CONTROL, args=[133], arrange='detached Curve anchor position123,pitch60.5; points [[0,0],[10,.25],[20,.5]]')

MATH = 'SDK musical units (705600000 blick/quarter, A4=440Hz); captures/revalidation-20261021/native-bridge-coverage/static-v1/index.json'
for name, params, result, args, expected, meaning in [
    ('blackKey', [p('pitch', 'int64')], 'boolean', [61], True, 'Identify the chromatic black-key pitch classes.'),
    ('blick2Quarter', [p('blick', 'int64')], 'number', [705600000], 1, 'Convert blick to quarter notes.'),
    ('quarter2Blick', [p('quarters', 'number')], 'int64', [1.25], 882000000, 'Convert quarter notes to integral blick.'),
    ('blick2Seconds', [p('blick', 'int64'), p('bpm', 'number')], 'number', [705600000, 120], .5, 'Convert blick to seconds at constant BPM.'),
    ('seconds2Blick', [p('seconds', 'number'), p('bpm', 'number')], 'int64', [.5, 120], 705600000, 'Convert seconds to integral blick at constant BPM.'),
    ('blickRoundDiv', [p('blick', 'int64'), p('divisor', 'int64')], 'int64', [705600001, 705600000], 1, 'Return the rounded integral quotient.'),
    ('blickRoundTo', [p('blick', 'int64'), p('interval', 'int64')], 'int64', [9007199254740993, 1], 9007199254740993, 'Round to an integral blick interval without transport precision loss.'),
    ('freq2Pitch', [p('frequency', 'number')], 'number', [440], 69, 'Convert positive Hz to MIDI semitone pitch.'),
    ('pitch2Freq', [p('pitch', 'number')], 'number', [69], 440, 'Convert MIDI semitone pitch to Hz.'),
]:
    add('SV', name, params, result, meaning, expected, MATH, args=args)
add('SV', 'getProject', [], 'Project', 'Return the current document Project model.',
    {'modelIdentity': 'loaded byte-identical fixture path and complete file track graph'}, 'tools/capture_bridge_native_state.py')
add('SV', 'getPlayback', [], 'PlaybackControl', 'Return the current document playback controller.',
    {'modelIdentity': 'controller of current Project'}, 'docs/BRIDGE_JSON.md playback control')
add('SV', 'create', [p('type', 'string'), p('constructorArgument', 'json|NativeHandle', True)], 'NativeHandle',
    'Create a detached model using its class-specific optional argument; Ref accepts a Group handle, controls accept the verified boolean argument.',
    {'model': 'Note', 'managed': True, 'parent': None}, 'tools/verify_factory_arities.py', args=['Note'],
    effects={'project': 'unchanged'}, undo='creation alone has no attached model transaction')
add('SV', 'getHostInfo', [], 'json', 'Return host/build/OS/UI-language metadata.',
    {'hostName': 'Synthesizer V Studio 2 Pro', 'hostVersion': '2.2.1', 'hostVersionNumber': 131585,
     'osType': 'Windows', 'osName': {'oracle': 'RtlGetVersion and the verified host version-name branch'},
     'languageCode': {'oracle': 'raw General.interfaceLanguage property or runtime descriptor default'}},
    'fixed target build131585; independent OS/host configuration', status='needs_evidence')
for name, prefix in [('scaleTypes', 'T'), ('scaleNotes', 'N')]:
    add('SV', name, [], 'array:string', 'Return the complete ordered official scale-name catalogue.',
        {'officialLuaLines': prefix + '\t'}, 'adapter/tests/probe_catalogue_reads.h; captures/revalidation-20261020/remaining-catalogue')
for name, result in [('getComputedPitchForGroup', 'array:(number|null)'), ('getComputedAttributesForGroup', 'array:json'),
                     ('getPhonemesForGroup', 'array:string')]:
    params = [p('reference', 'NoteGroupReference')]
    if name == 'getComputedPitchForGroup':
        params += [p('start', 'int64'), p('interval', 'int64'), p('count', 'int64')]
    add('SV', name, params, result,
        'Return the current computed data for the actual reference; an empty array is a legitimate unready result.',
        {'oracle': 'native cache/independent official sampler, including nonempty data and per-field semantics'},
        'sdk/backend/live/sv_cores.c; captures/revalidation-20261021/native-bridge-coverage/static-v1/index.json',
        status='needs_evidence')
add('SV', 'print', [p('values', 'json', True)], 'void', 'Write space-separated values and a newline through the official host ostream, then flush.',
    None, 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/SV_print_body.json; actual MSVC ostream text/newline/flush observation required', args=['SV2 native business print oracle'],
    effects={'log': 'contains the exact explicit text'}, undo='not a model edit', status='needs_evidence')
CONTRACTS['SV.print']['parameters'][0]['variadic'] = True
add('SV', 'setTimeout', [p('milliseconds', 'number'), p('callback', 'ScriptCallback')], 'void',
    'Schedule the fixed collector on the host event loop; collector returns nil.', None,
    'docs/BRIDGE_JSON.md native event callbacks', args=[1, {'fixture': 'fresh collector'}],
    effects={'events': [{'argc': 0}], 'dropped': 0, 'secondPoll': []}, undo='not a model edit')
add('SV', 'finish', [], 'void', 'Call the current native environment finish slot and notify its observer; SDK session flags are separate.', None,
    'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/SV_finish_body.json; sdk/backend/live/sv_cores.c session_finish_gui',
    effects={'nativeEnvironment.finished': True}, undo='finish is not a model undo', status='needs_evidence')

CONTRACTS.update(base_contracts('PlaybackControl', parent='current document root (Project is its child)', indexed=False))
for name, result, expected in [('getStatus', 'string', 'stopped'), ('getPlayhead', 'number', .25)]:
    add('PlaybackControl', name, [], result, 'Return current playback status / playhead in seconds.',
        expected, 'explicit stop then seek(.25) setup', arrange='stop();seek(.25)')
for name, params, args, effects in [
    ('seek', [p('seconds', 'number')], [.25], {'playheadSeconds': .25}),
    ('play', [], [], {'status': 'playing'}), ('pause', [], [], {'status': 'stopped', 'playhead': 'pauseBehavior0 rewinds to explicit startHead .25; behavior1 retains current paused head'}),
    ('stop', [], [], {'status': 'stopped', 'playheadSeconds': 0, 'setup': 'explicit seek0 then play; stop rewinds to startHead0'}),
    ('loop', [p('beginSeconds', 'number'), p('endSeconds', 'number')], [0, .25],
     {'status': 'looping', 'loopBeginSeconds': 0, 'loopEndSeconds': .25}),
]:
    add('PlaybackControl', name, params, 'void', 'Control playback through the actual current host controller.',
        None, 'docs/BRIDGE_JSON.md playback; native controller state', args=args,
        effects=effects, undo='playback state is not document undo', status='needs_evidence')

inherited('TrackMixer', 'scratch Track', index=1)
for getter, setter, kind, value, unit in [
    ('getGainDecibel', 'setGainDecibel', 'number', 1.5, 'dB'),
    ('getPan', 'setPan', 'number', .25, 'normalized [-1,1]'),
    ('isMuted', 'setMuted', 'boolean', True, 'boolean mute flag'),
    ('isSolo', 'setSolo', 'boolean', True, 'boolean solo flag'),
]:
    oracle = 'explicit input; sdk/tests/test_sdk_scalars_live.py; docs/BRIDGE_JSON.md mixer'
    add('TrackMixer', getter, [], kind, 'Return the actual mixer ' + unit + '.', value, oracle,
        arrange=setter + '(' + repr(value) + ') on scratch mixer')
    add('TrackMixer', setter, [p('value', kind)], 'void', 'Set the mixer ' + unit + ' through its official setter.',
        None, oracle, args=[value], effects={getter: value}, undo='official mixer transaction; verify actual history')
add('TrackMixer', 'getFxParams', [], 'json', 'Return the complete normalized host FX snapshot, not the setter schema.',
    {'oracle': 'complete saved source Track FX parameters, float32 projected; clone keeps same normalized FX'}, 'tools/verify_structured_writes.py; owned file Track clone')
add('TrackMixer', 'setFxParams', [p('parameters', 'json')], 'void',
    'Apply the official sparse FX input schema; omitted fields stay unchanged and getters normalize field names.',
    None, 'docs/BRIDGE_JSON.md structured-writes; tools/verify_structured_writes.py',
    args=[{'reverb': {'enabled': True, 'type': 1, 'dryWet': .25}}],
    effects={'reverb.enabled': True, 'reverb.type': 'hall', 'reverb.dryWetRatio': .25,
             'allOtherFields': 'unchanged'}, undo='official FX transaction')
