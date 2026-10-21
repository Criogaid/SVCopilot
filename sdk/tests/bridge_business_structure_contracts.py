"""Business expectations for the 114 structural methods, independent of replies."""
from bridge_business_contract_common import (
    base_contracts, contract, metadata_contracts, parameter as p,
)

CONTRACTS = {}
FILE = 'Synthesizer V Studio 2 Pro - Sample Project.svp; typed native model snapshot'


def add(cls, name, params, result, business, expected, oracle=FILE, **kwargs):
    CONTRACTS[cls + '.' + name] = contract(params, result, business, expected, oracle, **kwargs)


for cls, parent, indexed in [('Project', None, False), ('Track', 'current Project', True),
        ('NoteGroup', 'current Project library', True), ('NoteGroupReference', 'selected Track', True),
        ('TimeAxis', 'current Project', False)]:
    CONTRACTS.update(metadata_contracts(cls))
    CONTRACTS.update(base_contracts(cls, parent=parent, indexed=indexed,
        index=2 if cls == 'NoteGroupReference' else (1 if indexed else None)))

for name, result, expected, meaning in [
    ('getFileName', 'string', {'fixture': 'owned report fixture.copy absolute native path'}, 'Return the actual loaded document path.'),
    ('getNumTracks', 'int64', {'formula': 'len(file.tracks)+1 root scratch Track'}, 'Return all current tracks, including the instrumental and explicitly installed scratch tracks.'),
    ('getNumNoteGroupsInLibrary', 'int64', {'formula': 'len(file.library)+1 root scratch Group'}, 'Return library groups, excluding inline main groups and including root scratch Group.'),
    ('getDuration', 'int64', {'formula': 'maximum actual track duration; include native instrumental duration'},
     'Return project timeline duration in blick.'),
    ('getTimeAxis', 'TimeAxis', {'modelIdentity': 'file.time meters/tempos'}, 'Return this Project time axis.'),
]:
    add('Project', name, [], result, meaning, expected)
add('Project', 'getTrack', [p('index', 'int64')], 'Track', 'Look up a Track by one-based Lua index.',
    {'modelIdentity': 'file.tracks[0]'}, args=[1])
add('Project', 'getNoteGroup', [p('indexOrUUID', 'int64|string')], 'NoteGroup|null',
    'Look up a library Group by one-based index or exact UUID; missing UUID returns null.',
    {'modelIdentity': 'file.library[0]'}, args=[1])
add('Project', 'addNoteGroup', [p('group', 'NoteGroup'), p('index', 'int64', True)], 'int64',
    'Transfer a detached Group into the library; optional index chooses the one-based insertion point.',
    {'formula': 'len(file.library)+root scratch Group+1'}, args=[{'fixture': 'new owned Group'}], effects={'libraryUUIDs': ['...originalUUIDs', 'rootScratchUUID', 'newUUID']},
    undo='official Project library transaction; tools/verify_remaining_catalogue.py')
add('Project', 'removeNoteGroup', [p('index', 'int64')], 'void',
    'Remove the selected library entry by one-based Lua index. UUID strings are not a lookup overload.',
    None, args=[{'fixture': 'fresh Group library index'}], effects={'libraryUUIDs': 'exact original order'},
    undo='official Project library transaction')
add('Project', 'addTrack', [p('track', 'Track')], 'int64', 'Append a detached Track and transfer model ownership.',
    {'formula': 'len(original file.tracks)+root scratch Track+1'}, args=[{'fixture': 'fresh owned Track'}],
    effects={'tracks': 'original ordered tracks plus fresh Track'}, undo='official Track collection transaction')
add('Project', 'removeTrack', [p('index', 'int64')], 'void', 'Remove a Track by one-based Lua index.',
    None, args=[{'fixture': 'fresh Track appended index'}], effects={'tracks': 'original ordered tracks'},
    undo='official Track collection transaction; release weak child readers before removal')
add('Project', 'newUndoRecord', [], 'void', 'Set the boundary for the next official undoable model mutation.',
    None, 'docs/C_ABI_REVALIDATION.md session foundation; native UndoManager state',
    effects={'nextMutation': 'new transaction', 'modelBeforeMutation': 'unchanged'},
    undo='boundary alone does not invent an undo action')

for name, kind, expected, meaning in [
    ('getName', 'string', {'fixture': 'selected file Track.name'}, 'Return the selected Track display name.'),
    ('getDisplayColor', 'string', {'fixture': 'selected Track.dispColor canonical lower-case ARGB hex'}, 'Return the canonical ARGB color string.'),
    ('getDisplayOrder', 'int64', {'formula': 'file Track.dispOrder+1 scratch default Track insertion shift+1 Lua base'}, 'Return raw display order plus environment index base, distinct from physical collection index.'),
    ('isBounced', 'boolean', {'fixture': 'selected Track.bounced'}, 'Return the actual bounce flag.'),
    ('getNumGroups', 'int64', {'formula': '1+len(selected Track.groups)'}, 'Count main reference plus extra references.'),
    ('getDuration', 'int64', {'formula': 'max effective reference end, including instrumental duration where present'}, 'Return effective Track timeline duration in blick.'),
    ('getMixer', 'TrackMixer', {'modelIdentity': 'selected Track mixer'}, 'Return this Track mixer, not a detached copy.'),
]:
    add('Track', name, [], kind, meaning, expected)
add('Track', 'getGroupReference', [p('index', 'int64')], 'NoteGroupReference',
    'Return reference1 for inline main Group, reference2 for the first file groups entry.',
    {'modelIdentity': 'selected file Track.groups[0]'}, args=[2])
add('Track', 'clone', [], 'Track', 'Deep-copy Track state and its owned references into a detached Track.',
    {'model': 'Track', 'content': 'full file projection of selected Track', 'parent': None},
    'tools/verify_track_clone.py', effects={'source': 'unchanged'}, undo='detached creation')
for name, field, kind, value, undo in [
    ('setName', 'getName', 'string', '业务测试\nTrack', 'official Track setter transaction'),
    ('setDisplayColor', 'getDisplayColor', 'string', 'ff123456', 'official Track setter transaction'),
    ('setBounced', 'isBounced', 'boolean', True, 'official non-undoable setter; explicit restoration required'),
]:
    add('Track', name, [p('value', kind)], 'void', 'Set the chosen Track field using the official host setter.',
        None, args=[value], effects={field: value}, undo=undo, arrange='owned detached Track clone')
add('Track', 'addGroupReference', [p('reference', 'NoteGroupReference')], 'int64',
    'Insert a non-main reference sorted by effective range; on the isolated main-only Track the unique result is Lua2.', 2,
    args=[{'fixture': 'fresh non-main Ref targeting a library Group'}],
    effects={'getNumGroups': 2, 'getGroupReference(2)': 'new Ref target UUID'},
    arrange='fresh Track containing only inline main reference', undo='official Ref collection transaction')
add('Track', 'removeGroupReference', [p('index', 'int64')], 'void', 'Remove the temporary extra reference by one-based ordinal.',
    None, args=[2], effects={'getNumGroups': 1, 'mainReference': 'unchanged'},
    arrange='fresh Track with one extra Ref', undo='official Ref collection transaction')

for name, kind, expected, meaning in [
    ('getName', 'string', {'fixture': 'selected Group.name'}, 'Return Group name.'),
    ('getUUID', 'string', {'fixture': 'selected Group.uuid'}, 'Return the exact saved Group UUID.'),
    ('getNumNotes', 'int64', {'formula': 'len(selected Group.notes)'}, 'Count complete saved Notes.'),
    ('getNumPitchControls', 'int64', {'formula': 'len(selected Group.pitchControls)'}, 'Count points and curves together.'),
    ('getScale', 'json', {'fixture': 'selected Group.scale, native default Major/C for omitted fields'}, 'Return normalized scale type/root names.'),
]:
    add('NoteGroup', name, [], kind, meaning, expected)
for name, kind, expected in [('getNote', 'Note', 'selected Group.notes[0]'),
                             ('getPitchControl', 'PitchControl', 'selected Group.pitchControls[0]')]:
    add('NoteGroup', name, [p('index', 'int64')], kind, 'Return the selected child by one-based Lua index.',
        {'modelIdentity': expected}, args=[1], arrange='choose actual fixture Group containing this child kind')
add('NoteGroup', 'getParameter', [p('type', 'string')], 'Automation', 'Resolve the keyed Group automation parameter.',
    {'modelIdentity': 'selected Group pitchDelta; file points and static parameter definition'}, args=['pitchDelta'])
add('NoteGroup', 'clone', [], 'NoteGroup', 'Deep-copy notes, parameters, controls and metadata into a detached Group.',
    {'model': 'NoteGroup', 'content': 'full selected Group projection', 'parent': None},
    'tools/verify_group_clone.py', effects={'source': 'unchanged'}, undo='detached creation')
add('NoteGroup', 'setName', [p('name', 'string')], 'void', 'Change the detached Group name.', None,
    args=['业务测试\nGroup'], effects={'getName': '业务测试\nGroup'}, undo='detached clone')
add('NoteGroup', 'setScale', [p('scale', 'json')], 'void', 'Apply the official sparse type/root scale dictionary.',
    None, 'docs/C_ABI_REVALIDATION.md group-scale-setters-v1', args=[{'type': 'Dorian', 'root': 'F#'}],
    effects={'getScale': {'type': 'Dorian', 'root': 'F#'}},
    undo='official setter is non-undoable; explicit scale restoration required')
for child, kind, count_getter, get_child in [('Note', 'Note', 'getNumNotes', 'getNote'),
                                          ('PitchControl', 'PitchControl', 'getNumPitchControls', 'getPitchControl')]:
    add('NoteGroup', 'add' + child, [p('child', kind)], 'int64', 'Insert the owned child into the isolated empty Group.',
        1, args=[{'fixture': 'fresh child'}], effects={count_getter: 1, get_child + '(1)': 'same child business fields'},
        arrange='fresh empty owned Group', undo='detached Group; attached official child transaction separately verified')
    add('NoteGroup', 'remove' + child, [p('index', 'int64')], 'void', 'Remove the temporary child by one-based index.',
        None, args=[1], effects={count_getter: 0}, arrange='fresh Group with one owned child', undo='detached Group')

for name, kind, expected, meaning in [
    ('getTarget', 'NoteGroup|null', {'modelIdentity': 'file Ref.groupID UUID'}, 'Return the referenced Group.'),
    ('getPitchOffset', 'int64', {'fixture': 'Ref.pitchOffset'}, 'Return integral transposition in semitones.'),
    ('getTimeOffset', 'int64', {'fixture': 'Ref.blickOffset'}, 'Return Group-to-timeline offset in blick.'),
    ('isMain', 'boolean', False, 'Return false for the selected saved extra Ref; main Ref is true.'),
    ('isMuted', 'boolean', {'fixture': 'Ref.muted'}, 'Return the Ref mute flag.'),
    ('isInstrumental', 'boolean', False, 'Return false for the selected vocal Ref; instrumental refs differ.'),
    ('getOnset', 'int64', {'formula': 'Ref.blickAbsoluteBegin (already absolute, do not add offset)'}, 'Return effective absolute clip onset in blick.'),
    ('getDuration', 'int64', {'formula': 'effective Group range length, respecting Ref ranges'}, 'Return effective reference duration in blick.'),
    ('getEnd', 'int64', {'formula': 'effective onset + duration'}, 'Return exclusive effective timeline end in blick.'),
    ('getVoice', 'json', {'oracle': 'file Ref.voice float32 projection plus verified host getter schema'},
     'Return acoustic overrides and vocal modes; this is distinct from database identity binding.'),
]:
    add('NoteGroupReference', name, [], kind, meaning, expected)
add('NoteGroupReference', 'clone', [], 'NoteGroupReference', 'Copy Ref fields into a detached Ref retaining the target model.',
    {'model': 'NoteGroupReference', 'content': 'selected file Ref projection', 'parent': None},
    'tools/verify_ref_clone.py', effects={'source': 'unchanged'}, undo='detached creation')
for setter, getter, kind, value in [('setPitchOffset', 'getPitchOffset', 'int64', 2),
                                  ('setTimeOffset', 'getTimeOffset', 'int64', 123),
                                  ('setMuted', 'isMuted', 'boolean', True)]:
    add('NoteGroupReference', setter, [p('value', kind)], 'void', 'Set the detached Ref field through its official setter.',
        None, args=[value], effects={getter: value}, arrange='owned detached Ref clone', undo='detached clone')
add('NoteGroupReference', 'setTarget', [p('group', 'NoteGroup')], 'void', 'Bind a fresh targetNULL Ref once; a second binding is rejected before reading its argument.',
    None, 'tools/verify_ref_target.py', args=[{'fixture': 'existing selected library Group'}],
    effects={'getTarget': 'exact existing Group UUID', 'originalGroup': 'unchanged'},
    arrange='SV.create NoteGroupReference with target NULL',
    undo='detached first binding has no prepare/commit or Project history; later attachment is the collection transaction')
add('NoteGroupReference', 'setTimeRange', [p('begin', 'int64'), p('duration', 'int64')], 'void',
    'Set effective reference timeline start and duration, using the official range conversion.',
    None, 'tools/verify_ref_time_range.py', args=[1, 705600000],
    effects={'getOnset': 1, 'getDuration': 705600000, 'getEnd': 705600001},
    arrange='owned detached Ref clone', undo='detached clone')
add('NoteGroupReference', 'setVoice', [p('voice', 'json')], 'void',
    'Apply sparse acoustic voice overrides; do not replace database identity or unspecified fields.',
    None, 'docs/BRIDGE_JSON.md acoustic masked writes', args=[{'paramBreathiness': .25}],
    effects={'getVoice.paramBreathiness': .25, 'allOtherFields': 'unchanged; local getter schema uses singers/spacing/vocalModeParams'},
    arrange='owned detached Ref clone', undo='detached clone; attached Ref-specific official transaction')

AXIS = 'independent file tempo integration and meter arithmetic; sdk/tests/test_bridge_nonui_live.py seconds_at'
add('TimeAxis', 'clone', [], 'TimeAxis', 'Deep-copy markers into a detached owned TimeAxis.',
    {'model': 'TimeAxis', 'markers': 'complete file time projection', 'parent': None}, AXIS,
    effects={'source': 'unchanged'}, undo='detached creation')
for name, kind, expected, meaning in [
    ('getAllTempoMarks', 'array:json', {'formula': 'file tempos plus independent positionSeconds integral'}, 'Return complete ordered tempo markers.'),
    ('getAllMeasureMarks', 'array:json', {'formula': 'file meters plus independent positionBlick measure integration'}, 'Return complete ordered measure markers.'),
]:
    add('TimeAxis', name, [], kind, meaning, expected, AXIS)
add('TimeAxis', 'getSecondsFromBlick', [p('blick', 'int64')], 'number', 'Integrate elapsed seconds along piecewise constant tempo.',
    .375, AXIS, args=[705600000], arrange='fixture initial160BPM segment')
add('TimeAxis', 'getBlickFromSeconds', [p('seconds', 'number')], 'int64', 'Invert the piecewise tempo integral to blick.',
    705600000, AXIS, args=[.375], arrange='fixture initial160BPM segment')
add('TimeAxis', 'getMeasureAt', [p('blick', 'int64')], 'int64', 'Return the zero-based containing measure, not a Lua array index.',
    1, AXIS, args=[2822400000], arrange='fixture initial4/4')
for name, param, query in [('getMeasureMarkAt', 'measure', 1), ('getMeasureMarkAtBlick', 'blick', 2822400000)]:
    add('TimeAxis', name, [p(param, 'int64')], 'json', 'Return the governing meter marker at this measure or blick.',
        {'position': 0, 'positionBlick': 0, 'numerator': 4, 'denominator': 4}, AXIS, args=[query])
add('TimeAxis', 'getTempoMarkAt', [p('blick', 'int64')], 'json', 'Return the governing tempo marker, including integrated seconds.',
    {'position': 0, 'positionSeconds': 0, 'bpm': 160}, AXIS, args=[705600000])
for category, params, args, get_all, expected in [
    ('Measure', [p('measure', 'int64'), p('numerator', 'int64'), p('denominator', 'int64')],
     [1000, 3, 4], 'getAllMeasureMarks', {'position': 1000, 'numerator': 3, 'denominator': 4}),
    ('Tempo', [p('blick', 'int64'), p('bpm', 'number')],
     [90316800000, 123], 'getAllTempoMarks', {'position': 90316800000, 'bpm': 123}),
]:
    add('TimeAxis', 'add' + category + 'Mark', params, 'void', 'Insert a marker into the isolated clone at an unused key.',
        None, AXIS, args=args, effects={get_all: {'originalMarkersPlus': expected}}, undo='detached clone')
    add('TimeAxis', 'remove' + category + 'Mark', [params[0]], 'boolean', 'Remove the inserted marker by its key, preserving the original marker list.',
        True, AXIS, args=args[:1], effects={get_all: 'complete original file markers'}, undo='detached clone')

# Parent/child selection is the same extras-only traversal as Sweep.fixture.
# The first selected NoteGroup is library ordinal0 in the preferred sample.
CONTRACTS['Project.getDuration']['evidence'].extend([
    'captures/revalidation-20261018/root-reads-v1/static-v1/durationCore.json: BF0690 max actual Ref end',
    'Synthesizer V Studio 2 Pro - Sample Project.svp: instrumental mainRef.audio.duration through file time.tempo',
])
CONTRACTS['Track.getDisplayOrder']['evidence'].append(
    'captures/revalidation-20261020/track-clone/static-v1/index.json: getDisplayOrder BA9FB0 envbase1')
CONTRACTS['NoteGroupReference.getEnd']['business'] += (
    ' Explicit positive blickAbsoluteEnd is retained; sentinel -1 derives target last Note end plus offset, or instrumental audio seconds through TimeAxis.')
