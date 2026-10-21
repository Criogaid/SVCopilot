"""Request coverage for five structural classes; invoked by the serial live runner.

No transport, process control, fixture files or host calls occur on import.
Mutable clones isolate ordinary setters. Temporary Project members are explicitly
removed; the outer runner still restores the same-host fixture/history on failure.
This is request coverage with representative readbacks, not universal semantics.
"""
import sys


def run(s, f):
    """Exercise all 114 Project/Track/Group/Ref/TimeAxis catalogue methods."""
    project, track, group, reference, axis = (f[k] for k in
                                             ('project', 'track', 'group', 'ref', 'axis'))
    local = []

    def call(cls, method, handle, *args):
        return s.call(cls + '.' + method, args=list(args), receiver=handle)

    def owner(value):
        token = s.own(value)
        local.append(token)
        return token

    def release(token):
        s.release(token)
        local.remove(token)

    def create(cls):
        return owner(s.call('SV.create', args=[cls]))

    def object_call(cls, method, handle, *args):
        return owner(call(cls, method, handle, *args))

    def equal(actual, expected, label):
        s.check(actual == expected, label)

    def fields(cls, handle, names):
        return {name: call(cls, name, handle) for name in names}

    def identity(cls, handle, *, indexed=False):
        # Use attached originals for parent/index so no detached-index contract
        # or invalid-parent request is silently treated as success.
        parent = call(cls, 'getParent', handle)
        if parent is not None:
            release(owner(parent))
        s.check(type(call(cls, 'isMemoryManaged', handle)) is bool,
                cls + ' managed result BOOL')
        if indexed:
            s.check(type(call(cls, 'getIndexInParent', handle)) is int,
                    cls + ' attached index integer')
        s.metadata(cls, handle)

    try:
        identity('Project', project)
        identity('Track', track, indexed=True)
        identity('NoteGroup', group, indexed=True)
        identity('NoteGroupReference', reference, indexed=True)
        identity('TimeAxis', axis)

        # Project reads and real collection writes; only freshly added members
        # are removed, with all temporary readers released before removal.
        fields('Project', project, ('getDuration', 'getFileName'))
        ntracks = call('Project', 'getNumTracks', project)
        ngroups = call('Project', 'getNumNoteGroupsInLibrary', project)
        for method, args in (('getTrack', (1,)), ('getNoteGroup', (1,)),
                             ('getTimeAxis', ())):
            release(object_call('Project', method, project, *args))
        call('Project', 'newUndoRecord', project)
        temp_group = create('NoteGroup')
        temp_uuid = call('NoteGroup', 'getUUID', temp_group)
        call('Project', 'addNoteGroup', project, {'__handle__': temp_group})
        equal(call('Project', 'getNumNoteGroupsInLibrary', project), ngroups + 1,
              'Project added temporary library Group')
        lookup = object_call('Project', 'getNoteGroup', project, ngroups + 1)
        equal(call('NoteGroup', 'getUUID', lookup), temp_uuid, 'appended Group identity')
        release(lookup)
        release(temp_group)
        call('Project', 'removeNoteGroup', project, ngroups + 1)
        equal(call('Project', 'getNumNoteGroupsInLibrary', project), ngroups,
              'Project removed only temporary Group')

        temp_track = create('Track')
        call('Project', 'addTrack', project, {'__handle__': temp_track})
        equal(call('Project', 'getNumTracks', project), ntracks + 1,
              'Project added temporary Track')
        # Bound target is an original registered library Group. Never delete
        # that Group; remove the new reference before removing its Track.
        temp_ref = create('NoteGroupReference')
        call('NoteGroupReference', 'setTarget', temp_ref, {'__handle__': group})
        target = object_call('NoteGroupReference', 'getTarget', temp_ref)
        equal(call('NoteGroup', 'getUUID', target), call('NoteGroup', 'getUUID', group),
              'fresh Ref target library identity')
        release(target)
        before_refs = call('Track', 'getNumGroups', temp_track)
        inserted = call('Track', 'addGroupReference', temp_track, {'__handle__': temp_ref})
        s.check(type(inserted) is int and 1 <= inserted <= before_refs + 1,
                'temporary Ref returned Lua index')
        ref_reader = object_call('Track', 'getGroupReference', temp_track, inserted)
        release(ref_reader)
        release(temp_ref)
        call('Track', 'removeGroupReference', temp_track, inserted)
        equal(call('Track', 'getNumGroups', temp_track), before_refs, 'temporary Ref removed')
        release(temp_track)
        call('Project', 'removeTrack', project, ntracks + 1)
        equal(call('Project', 'getNumTracks', project), ntracks, 'temporary Track removed')

        # Track setters affect a detached deep copy, not the current Track or
        # editor selection. setBounced is officially non-undoable.
        fields('Track', track, ('getName', 'getDuration', 'getDisplayColor',
                                'getDisplayOrder', 'isBounced', 'getNumGroups'))
        release(object_call('Track', 'getMixer', track))
        release(object_call('Track', 'getGroupReference', track, 1))
        tc = object_call('Track', 'clone', track)
        old_name = call('Track', 'getName', tc)
        call('Track', 'setName', tc, 'native sweep detached Track')
        equal(call('Track', 'getName', tc), 'native sweep detached Track', 'Track name readback')
        call('Track', 'setName', tc, old_name)
        color = call('Track', 'getDisplayColor', tc)
        # Reuse the official encoded color value; no guessed color wire ABI.
        call('Track', 'setDisplayColor', tc, color)
        equal(call('Track', 'getDisplayColor', tc), color, 'Track color roundtrip')
        bounced = call('Track', 'isBounced', tc)
        call('Track', 'setBounced', tc, not bounced)
        equal(call('Track', 'isBounced', tc), not bounced, 'Track bounced readback')
        call('Track', 'setBounced', tc, bounced)
        release(tc)

        # Existing nonempty Group supplies normal reads; use a fresh empty
        # Group for deterministic collection indices independent of note sort.
        fields('NoteGroup', group, ('getName', 'getUUID', 'getNumNotes',
                                    'getNumPitchControls', 'getScale'))
        release(object_call('NoteGroup', 'getNote', group, 1))
        release(object_call('NoteGroup', 'getParameter', group, 'pitchDelta'))
        gc = object_call('NoteGroup', 'clone', group)
        name = call('NoteGroup', 'getName', gc)
        call('NoteGroup', 'setName', gc, 'native sweep detached Group')
        equal(call('NoteGroup', 'getName', gc), 'native sweep detached Group', 'Group name readback')
        call('NoteGroup', 'setName', gc, name)
        scale = call('NoteGroup', 'getScale', gc)
        call('NoteGroup', 'setScale', gc, {'type': 'Dorian', 'root': 'F#'})
        equal(call('NoteGroup', 'getScale', gc), {'type': 'Dorian', 'root': 'F#'},
              'detached Group scale readback')
        call('NoteGroup', 'setScale', gc, scale)
        release(gc)

        empty = create('NoteGroup')
        note = object_call('Note', 'clone', f['note'])
        call('NoteGroup', 'addNote', empty, {'__handle__': note})
        equal(call('NoteGroup', 'getNumNotes', empty), 1, 'detached Group added Note')
        release(object_call('NoteGroup', 'getNote', empty, 1))
        release(note)
        call('NoteGroup', 'removeNote', empty, 1)
        equal(call('NoteGroup', 'getNumNotes', empty), 0, 'detached Group removed Note')
        point = create('PitchControlPoint')
        call('NoteGroup', 'addPitchControl', empty, {'__handle__': point})
        equal(call('NoteGroup', 'getNumPitchControls', empty), 1, 'detached Group added Point')
        release(object_call('NoteGroup', 'getPitchControl', empty, 1))
        release(point)
        call('NoteGroup', 'removePitchControl', empty, 1)
        equal(call('NoteGroup', 'getNumPitchControls', empty), 0, 'detached Group removed Point')
        release(empty)

        fields('NoteGroupReference', reference, ('getDuration', 'getEnd', 'getOnset',
                'getPitchOffset', 'getTimeOffset', 'getVoice', 'isInstrumental', 'isMain', 'isMuted'))
        release(object_call('NoteGroupReference', 'getTarget', reference))
        rc = object_call('NoteGroupReference', 'clone', reference)
        pitch = call('NoteGroupReference', 'getPitchOffset', rc)
        offset = call('NoteGroupReference', 'getTimeOffset', rc)
        muted = call('NoteGroupReference', 'isMuted', rc)
        for setter, getter, changed, original in (
                ('setPitchOffset', 'getPitchOffset', pitch + 1, pitch),
                ('setTimeOffset', 'getTimeOffset', offset + 1, offset),
                ('setMuted', 'isMuted', not muted, muted)):
            call('NoteGroupReference', setter, rc, changed)
            equal(call('NoteGroupReference', getter, rc), changed, setter + ' readback')
            call('NoteGroupReference', setter, rc, original)
        call('NoteGroupReference', 'setTimeRange', rc, 1, 705600000)
        equal(call('NoteGroupReference', 'getOnset', rc), 1, 'detached Ref range begin')
        equal(call('NoteGroupReference', 'getDuration', rc), 705600000, 'detached Ref range duration')
        # Empty dictionary is the official sparse voice setter input. Getter
        # shape is not reused as setter input or claimed as independent oracle.
        call('NoteGroupReference', 'setVoice', rc, {})
        s.check(isinstance(call('NoteGroupReference', 'getVoice', rc), dict), 'Ref voice result dictionary')
        release(rc)

        # TimeAxis clone provides existing meter/tempo markers and owns every
        # mutation here. Never remove the last marker or change real playback.
        ac = object_call('TimeAxis', 'clone', axis)
        meters = s.read_result(ac, 'TimeAxis.getAllMeasureMarks')
        tempos = s.read_result(ac, 'TimeAxis.getAllTempoMarks')
        s.check(isinstance(meters, list) and bool(meters) and isinstance(tempos, list) and bool(tempos),
                'TimeAxis clone has initial marks')
        fields('TimeAxis', ac, ('isMemoryManaged',))
        for method, value in (('getBlickFromSeconds', 0.0), ('getSecondsFromBlick', 0),
                              ('getMeasureAt', 0), ('getMeasureMarkAt', 0),
                              ('getMeasureMarkAtBlick', 0), ('getTempoMarkAt', 0)):
            call('TimeAxis', method, ac, value)
        measure = max(mark['position'] for mark in meters) + 1000
        position = max(mark['position'] for mark in tempos) + 705600000 * 128
        call('TimeAxis', 'addMeasureMark', ac, measure, 3, 4)
        equal(len(s.read_result(ac, 'TimeAxis.getAllMeasureMarks')), len(meters) + 1,
              'detached TimeAxis added meter')
        call('TimeAxis', 'removeMeasureMark', ac, measure)
        equal(s.read_result(ac, 'TimeAxis.getAllMeasureMarks'), meters, 'detached meter restored')
        call('TimeAxis', 'addTempoMark', ac, position, 123.0)
        equal(len(s.read_result(ac, 'TimeAxis.getAllTempoMarks')), len(tempos) + 1,
              'detached TimeAxis added tempo')
        call('TimeAxis', 'removeTempoMark', ac, position)
        equal(s.read_result(ac, 'TimeAxis.getAllTempoMarks'), tempos, 'detached tempo restored')
        release(ac)
    finally:
        # The shared runner owns every token globally. On failure leave its
        # single outer cleanup in charge, preserving the original exception
        # and issuing no extra traffic after unknown/pending completion.
        if sys.exc_info()[0] is None:
            for token in local[::-1]:
                s.release(token)
