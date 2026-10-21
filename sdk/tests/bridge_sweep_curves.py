"""Native request sweep for Automation and pitch controls, using owned clones.

run(s, f) needs integer fixture handles group/curve/point. The shared runner
records calls, owns handles immediately, pages read_result, and implements the
six script-data requests in metadata. No attached source is modified here.
"""
import math
import struct


METHODS = {
    'Automation': ('add', 'clearScriptData', 'clone', 'get', 'getAllPoints',
                   'getDefinition', 'getIndexInParent', 'getInterpolationMethod',
                   'getLinear', 'getParent', 'getPoints', 'getScriptData',
                   'getScriptDataKeys', 'getType', 'hasScriptData', 'isMemoryManaged',
                   'remove', 'removeAll', 'removeScriptData', 'setScriptData', 'simplify'),
    'PitchControlCurve': ('clearScriptData', 'clone', 'getIndexInParent', 'getParent',
                          'getPitch', 'getPoints', 'getPosition', 'getScriptData',
                          'getScriptDataKeys', 'getValueAt', 'hasScriptData', 'isMemoryManaged',
                          'removeScriptData', 'setPitch', 'setPoints', 'setPosition', 'setScriptData'),
    'PitchControlPoint': ('clearScriptData', 'clone', 'getIndexInParent', 'getParent',
                          'getPitch', 'getPosition', 'getScriptData', 'getScriptDataKeys',
                          'hasScriptData', 'isMemoryManaged', 'isTemporary',
                          'removeScriptData', 'setPitch', 'setPosition', 'setScriptData'),
}


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def same(s, actual, expected, label):
    s.check(actual == expected, label + ': ' + repr(actual) + ' vs ' + repr(expected))


def bases(s, classname, handle):
    index = s.call(classname + '.getIndexInParent', receiver=handle)
    s.check(type(index) is int, classname + ' detached index is an integer')
    same(s, s.call(classname + '.getParent', receiver=handle), None,
         classname + ' clone has no attached parent')
    managed = s.call(classname + '.isMemoryManaged', receiver=handle)
    s.check(type(managed) is bool, classname + ' memory ownership getter returns BOOL')
    s.metadata(classname, handle)


def automation(s, group):
    source = s.own(s.call('NoteGroup.getParameter', ['pitchDelta'], receiver=group))
    clone = None
    try:
        original = s.read_result(source, 'Automation.getAllPoints')
        source_type = s.call('Automation.getType', receiver=source)
        same(s, source_type, 'pitchDelta', 'official parameter identity')
        clone = s.own(s.call('Automation.clone', receiver=source))
        same(s, s.read_result(clone, 'Automation.getAllPoints'), original, 'complete Automation clone copy')
        definition = s.call('Automation.getDefinition', receiver=clone)
        s.check(isinstance(definition, dict), 'Automation definition is a dictionary')
        s.check(definition['range'][0] <= 0 <= definition['range'][1], 'zero lies inside native parameter range')
        same(s, s.call('Automation.getType', receiver=clone), source_type, 'clone parameter type')
        interpolation = s.call('Automation.getInterpolationMethod', receiver=clone)
        s.check(isinstance(interpolation, str), 'Automation interpolation method is text')
        bases(s, 'Automation', clone)
        s.call('Automation.removeAll', receiver=clone)
        same(s, s.read_result(clone, 'Automation.getAllPoints'), [], 'detached Automation cleared')
        for position in [0, 10, 20, 30]:
            s.call('Automation.add', [position, 0.0], receiver=clone)
        expected = [[0, 0.0], [10, 0.0], [20, 0.0], [30, 0.0]]
        same(s, s.read_result(clone, 'Automation.getAllPoints'), expected, 'detached Automation add readback')
        same(s, s.call('Automation.get', [10], receiver=clone), 0.0, 'Automation get at stored key')
        same(s, s.call('Automation.getLinear', [15], receiver=clone), 0.0, 'constant Automation linear interpolation')
        same(s, s.call('Automation.getPoints', [0, 10], receiver=clone), expected[:2], 'Automation inclusive range read')
        s.call('Automation.remove', [10], receiver=clone)
        same(s, s.read_result(clone, 'Automation.getAllPoints'), [expected[i] for i in [0, 2, 3]],
             'Automation remove accepts position key')
        s.call('Automation.remove', [0, 20], receiver=clone)
        same(s, s.read_result(clone, 'Automation.getAllPoints'), expected[2:], 'Automation remove half-open interval')
        s.call('Automation.add', [0, 0.0], receiver=clone)
        s.call('Automation.add', [10, 0.0], receiver=clone)
        simplified = s.call('Automation.simplify', [0, 31, 0.01], receiver=clone)
        s.check(type(simplified) is bool, 'Automation simplify returns BOOL')
        reduced = s.read_result(clone, 'Automation.getAllPoints')
        s.check(isinstance(reduced, list) and len(reduced) <= len(expected) and
                all(pair in expected for pair in reduced), 'simplification retains only original constant points')
        same(s, s.call('Automation.get', [15], receiver=clone), 0.0, 'simplification preserves constant value')
        s.call('Automation.removeAll', receiver=clone)
        same(s, s.read_result(clone, 'Automation.getAllPoints'), [], 'detached Automation final clear')
        same(s, s.read_result(source, 'Automation.getAllPoints'), original, 'attached Automation source preserved')
        return {'source_type': source_type, 'source_points': len(original), 'simplified_points': len(reduced)}
    finally:
        if clone is not None:
            s.release(clone)
        s.release(source)


def control(s, source, classname):
    position = s.call(classname + '.getPosition', receiver=source)
    pitch = s.call(classname + '.getPitch', receiver=source)
    s.check(type(position) is int and type(pitch) in (int, float) and math.isfinite(pitch),
            classname + ' actual source coordinates')
    source_points = s.read_result(source, 'PitchControlCurve.getPoints') if classname == 'PitchControlCurve' else None
    clone = s.own(s.call(classname + '.clone', receiver=source))
    try:
        same(s, s.call(classname + '.getPosition', receiver=clone), position, classname + ' clone position')
        same(s, s.call(classname + '.getPitch', receiver=clone), pitch, classname + ' clone pitch')
        bases(s, classname, clone)
        if classname == 'PitchControlCurve':
            same(s, s.read_result(clone, 'PitchControlCurve.getPoints'), source_points, 'complete Curve clone points')
        else:
            s.check(type(s.call('PitchControlPoint.isTemporary', receiver=clone)) is bool,
                    'Point isTemporary returns BOOL')
        s.call(classname + '.setPosition', [position + 123], receiver=clone)
        s.call(classname + '.setPitch', [pitch + 0.5], receiver=clone)
        same(s, s.call(classname + '.getPosition', receiver=clone), position + 123, classname + ' independent position write')
        same(s, s.call(classname + '.getPitch', receiver=clone), f32(pitch + 0.5), classname + ' independent pitch write')
        if classname == 'PitchControlCurve':
            points = [[0, 0.0], [10, 0.25], [20, 0.5]]
            s.call('PitchControlCurve.setPoints', [points], receiver=clone)
            same(s, s.read_result(clone, 'PitchControlCurve.getPoints'), points, 'Curve owned nested points write')
            value = s.call('PitchControlCurve.getValueAt', [position + 133], receiver=clone)
            s.check(type(value) in (int, float) and math.isfinite(value),
                    'Curve getValueAt finite normal result; no independent interpolation formula claimed')
            same(s, s.read_result(source, 'PitchControlCurve.getPoints'), source_points, 'source Curve full points preserved')
        same(s, s.call(classname + '.getPosition', receiver=source), position, classname + ' source position preserved')
        same(s, s.call(classname + '.getPitch', receiver=source), pitch, classname + ' source pitch preserved')
        return {'source_position': position, 'source_pitch': pitch,
                'source_points': len(source_points) if source_points is not None else None}
    finally:
        s.release(clone)


def run(s, f):
    return {'Automation': automation(s, f['group']),
            'PitchControlCurve': control(s, f['curve'], 'PitchControlCurve'),
            'PitchControlPoint': control(s, f['point'], 'PitchControlPoint')}
