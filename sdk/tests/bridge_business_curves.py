"""Independent file/input business oracles for all 53 curve/control methods.

The serial caller owns transport, strict comparisons, ledger and final recovery.
Only detached copies are mutated; no host I/O occurs on import.
"""
from pathlib import Path
import sys

# Use the existing arithmetic oracle rather than introducing another spline.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from automation_interpolation_oracle import evaluate, f32


FILE = 'Synthesizer V Studio 2 Pro - Sample Project.svp; saved control pos/pitch/points projected to float32'
AUTO = 'tools/automation_interpolation_oracle.py; docs/AUTOMATION_INTERPOLATION_REVALIDATION.md'
DEFINITION = 'captures/revalidation-20261018/automation-setters-v1/definitions-live-v1/report.json; keyed pitchDelta definition'
OWNERSHIP = 'captures/revalidation-20261020/nested-bindings/static-v1; detached clone parent/index/ownership contract'
CRUD = 'tools/verify_automation_clone_crud_static.py; tools/verify_automation_clone_crud_live.py; explicit point inputs'
SIMPLIFY = 'captures/revalidation-20261020/expanded-capabilities/write-static-v1/simplifyCore.json; tools/verify_write_scenarios.py; collinear constant input endpoints'


def fixture_sources(data):
    """Match the shared fixture's deterministic extras-only traversal, file-only."""
    library = {group['uuid']: group for group in data['library']}
    groups = [library[ref['groupID']] for track in data['tracks'] for ref in track['groups']]
    selected = next(group for group in groups if group['notes'])
    controls = {kind: next(control for group in groups
                           for control in group.get('pitchControls', [])
                           if control['type'] == kind) for kind in ('point', 'curve')}
    return selected, controls


def pairs(flat):
    if len(flat) % 2:
        raise ValueError('Malformed saved flat point list')
    return [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]


def expect(s, method, actual, expected, label, oracle, *, effect=False):
    if effect:
        return s.expect(method, actual, expected, label, oracle, dimension='effect')
    return s.expect(method, actual, expected, label, oracle)


def bases(s, cls, handle):
    for method, value in [('getIndexInParent', 0), ('getParent', None), ('isMemoryManaged', True)]:
        expect(s, cls + '.' + method, s.call(cls + '.' + method, receiver=handle),
               value, cls + ' detached ' + method, OWNERSHIP)
    s.metadata_business(cls, handle)


def automation(s, f, saved_group):
    parameter = saved_group.get('parameters', {}).get('pitchDelta', {})
    original = pairs(parameter.get('points', []))
    mode = parameter.get('mode', 'cubic')
    source = s.own(s.call('NoteGroup.getParameter', ['pitchDelta'], receiver=f['group']))
    clone = None
    try:
        expect(s, 'Automation.getAllPoints', s.read_result(source, 'Automation.getAllPoints'),
               original, 'complete source pitchDelta file points', FILE)
        result = s.call('Automation.clone', receiver=source)
        clone = s.own(result)
        clone_points = s.read_result(clone, 'Automation.getAllPoints')
        expect(s, 'Automation.clone', {'model': result.get('__type__'), 'points': clone_points},
               {'model': 'Automation', 'points': original}, 'owned Automation clone file identity', FILE)
        bases(s, 'Automation', clone)
        expect(s, 'Automation.getType', s.call('Automation.getType', receiver=clone),
               'pitchDelta', 'independently selected parameter key', DEFINITION)
        expect(s, 'Automation.getDefinition', s.call('Automation.getDefinition', receiver=clone),
               {'displayName': 'Pitch Deviation', 'typeName': 'pitchDelta',
                'range': [-1200.0, 1200.0], 'defaultValue': 0.0},
               'complete keyed English pitchDelta definition', DEFINITION)
        expect(s, 'Automation.getInterpolationMethod',
               s.call('Automation.getInterpolationMethod', receiver=clone), mode,
               'fixture interpolation mode preserved by clone', FILE)

        expect(s, 'Automation.removeAll', s.call('Automation.removeAll', receiver=clone),
               None, 'removeAll VOID', CRUD)
        expect(s, 'Automation.removeAll', s.read_result(clone, 'Automation.getAllPoints'), [],
               'removeAll empties complete owned point tree', CRUD, effect=True)
        expect(s, 'Automation.removeAll', s.call('Automation.get', [15], receiver=clone),
               0.0, 'empty pitchDelta uses independent definition default', DEFINITION, effect=True)
        explicit = [[0, 0.0], [10, 0.0], [20, 0.0], [30, 0.0]]
        for i, (key, value) in enumerate(explicit):
            expect(s, 'Automation.add', s.call('Automation.add', [key, value], receiver=clone),
                   True, 'new key insertion BOOL true ' + str(key), CRUD)
            expect(s, 'Automation.add', s.read_result(clone, 'Automation.getAllPoints'),
                   explicit[:i + 1], 'complete add point state ' + str(key), CRUD, effect=True)
        expect(s, 'Automation.getAllPoints', s.read_result(clone, 'Automation.getAllPoints'),
               explicit, 'all four explicit points in key order', CRUD)
        for method, interpolation in [('get', mode), ('getLinear', 'linear')]:
            expect(s, 'Automation.' + method, s.call('Automation.' + method, [15], receiver=clone),
                   evaluate(explicit, 15, interpolation, 0.0),
                   'constant interior evaluation ' + method, AUTO)
        expect(s, 'Automation.getPoints', s.read_result(clone, 'Automation.getPoints', [0, 10]),
               explicit[:2], 'getPoints includes both interval endpoints', CRUD)
        expect(s, 'Automation.remove', s.call('Automation.remove', [10], receiver=clone),
               True, 'remove existing single key BOOL', CRUD)
        expect(s, 'Automation.remove', s.read_result(clone, 'Automation.getAllPoints'),
               [explicit[i] for i in (0, 2, 3)], 'single key removal complete state', CRUD, effect=True)
        expect(s, 'Automation.remove', s.call('Automation.remove', [0, 20], receiver=clone),
               True, 'remove half-open key interval BOOL', CRUD)
        expect(s, 'Automation.remove', s.read_result(clone, 'Automation.getAllPoints'),
               explicit[2:], 'end key20 survives half-open interval', CRUD, effect=True)
        for key in (0, 10):
            s.call('Automation.add', [key, 0.0], receiver=clone)
        expect(s, 'Automation.simplify', s.call('Automation.simplify', [0, 31, .01], receiver=clone),
               True, 'constant curve simplification BOOL', SIMPLIFY)
        expect(s, 'Automation.simplify', s.read_result(clone, 'Automation.getAllPoints'),
               [explicit[0], explicit[-1]], 'collinear interiors removed; endpoints retained', SIMPLIFY, effect=True)
        expect(s, 'Automation.simplify', s.call('Automation.get', [15], receiver=clone),
               0.0, 'simplified constant evaluation unchanged', AUTO, effect=True)

        # Exercise the already reconstructed arithmetic on a nonconstant curve,
        # rather than claiming an interpolation formula from a constant alone.
        s.call('Automation.removeAll', receiver=clone)
        signal = [[0, .25], [10, .5], [20, -.25], [30, 1.0]]
        for key, value in signal:
            s.call('Automation.add', [key, value], receiver=clone)
        for method, interpolation in [('get', mode), ('getLinear', 'linear')]:
            expect(s, 'Automation.' + method, s.call('Automation.' + method, [15], receiver=clone),
                   evaluate(signal, 15, interpolation, 0.0),
                   'independent nonconstant arithmetic ' + method, AUTO)
            for positions in ([], [0, 15, 30, 15]):
                expect(s, 'Automation.' + method,
                       s.call('Automation.' + method, [positions], receiver=clone),
                       [evaluate(signal, pos, interpolation, 0.0) for pos in positions],
                       'ordered vector overload including duplicate/empty input ' + method,
                       'tools/verify_automation_vectors_live.py; ' + AUTO)
        expect(s, 'Automation.clone', s.read_result(source, 'Automation.getAllPoints'), original,
               'clone CRUD/simplify does not alter attached source', FILE, effect=True)
        return {'sourceGroupUUID': saved_group['uuid'], 'filePoints': len(original),
                'interpolation': mode, 'simplifiedPoints': 2}
    finally:
        if sys.exc_info()[0] is None:
            if clone is not None:
                s.release(clone)
            s.release(source)


def control(s, source, cls, saved):
    position, pitch = saved['pos'], f32(saved['pitch'])
    original_points = pairs(saved['points']) if cls == 'PitchControlCurve' else None
    for method, value in [('getPosition', position), ('getPitch', pitch)]:
        expect(s, cls + '.' + method, s.call(cls + '.' + method, receiver=source), value,
               cls + ' source file ' + method, FILE)
    if original_points is not None:
        expect(s, cls + '.getPoints', s.read_result(source, cls + '.getPoints'), original_points,
               'all208 source Curve points from saved file/f32', FILE)
    result = s.call(cls + '.clone', receiver=source)
    clone = s.own(result)
    try:
        actual = {'model': result.get('__type__'),
                  'position': s.call(cls + '.getPosition', receiver=clone),
                  'pitch': s.call(cls + '.getPitch', receiver=clone)}
        expected = {'model': cls, 'position': position, 'pitch': pitch}
        if original_points is not None:
            actual['points'] = s.read_result(clone, cls + '.getPoints')
            expected['points'] = original_points
        expect(s, cls + '.clone', actual, expected, 'clone copies complete saved control', FILE)
        bases(s, cls, clone)
        if cls == 'PitchControlPoint':
            expect(s, cls + '.isTemporary', s.call(cls + '.isTemporary', receiver=clone),
                   False, 'persisted Point clone is not temporary',
                   'docs/C_ABI_REVALIDATION.md; expanded-capabilities/bridge-live-v4')
        for setter, getter, value in [('setPosition', 'getPosition', 123), ('setPitch', 'getPitch', 60.5)]:
            expect(s, cls + '.' + setter, s.call(cls + '.' + setter, [value], receiver=clone),
                   None, setter + ' official VOID', 'explicit input; ' + FILE)
            expect(s, cls + '.' + setter, s.call(cls + '.' + getter, receiver=clone), value,
                   setter + ' actual isolated effect', 'explicit input; ' + FILE, effect=True)
        if original_points is not None:
            changed = [[0, 0.0], [10, .25], [20, .5]]
            expect(s, cls + '.setPoints', s.call(cls + '.setPoints', [changed], receiver=clone),
                   None, 'setPoints official VOID', 'docs/BRIDGE_JSON.md; owned explicit pairs')
            expect(s, cls + '.setPoints', s.read_result(clone, cls + '.getPoints'), changed,
                   'complete three-point replacement', 'explicit relative point input; float32', effect=True)
            expect(s, cls + '.getValueAt', s.call(cls + '.getValueAt', [133], receiver=clone),
                   60.75, 'at exact relative key10: anchor60.5 plus0.25',
                   'stored-key control contract; absolute133 minus anchor123 gives10')
            expect(s, cls + '.clone', s.read_result(source, cls + '.getPoints'), original_points,
                   'clone replacement preserves all208 source points', FILE, effect=True)
        for method, value in [('getPosition', position), ('getPitch', pitch)]:
            expect(s, cls + '.clone', s.call(cls + '.' + method, receiver=source), value,
                   'clone setters preserve source ' + method, FILE, effect=True)
        return {'filePosition': position, 'filePitch': pitch,
                'filePoints': len(original_points) if original_points is not None else None}
    finally:
        if sys.exc_info()[0] is None:
            s.release(clone)


def run(s, f):
    saved_group, controls = fixture_sources(s.fixture_data)
    return {'Automation': automation(s, f, saved_group),
            'PitchControlCurve': control(s, f['curve'], 'PitchControlCurve', controls['curve']),
            'PitchControlPoint': control(s, f['point'], 'PitchControlPoint', controls['point'])}
