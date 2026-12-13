# Synthesizer V Studio 2 Lua Reference for `sv_eval`

Use this reference when executing Lua inside Synthesizer V Studio 2 Pro through the `sv_eval` MCP tool at `http://127.0.0.1:28765/mcp`.

## Execution Contract

- `sv_eval` runs Lua synchronously on the SynthV UI thread with the official `SV` global available.
- Return JSON-encodable Lua values only: `nil`, `boolean`, finite `number`, valid UTF-8 `string`, sequential array tables, or string-keyed object tables (max nesting depth 32; `NaN` / `±inf` become `null`).
- The script environment is torn down as soon as `sv_eval` returns. Do not use `SV:setTimeout` or `*Async` callbacks.
- Before modifying the project, call `SV:getProject():newUndoRecord()` once so the entire edit is one undo step.
- Do not call `addNote` on a track's embedded `main` group (`ref:isMain() == true`); create a `NoteGroup`, add notes to it, register it via `project:addNoteGroup(group)`, and attach a `NoteGroupReference` to the track.
- Keep heavy computation outside Lua: read data in one `sv_eval` call, compute externally, then verify expected state and write back in one `sv_eval` call.

## `SVMCP` Helpers (native, inside `sv_eval`)

- `SVMCP.setVocalModeInherited(ref, inherited)` sets a group's `vocalModeInherited` flag from the script itself. `ref` is a `NoteGroupReference`; `inherited` is a boolean. Group-level `vocalModeParams` only take effect when it is `false`.
- Requests are recorded during the script and applied natively right after it returns successfully. They join the undo record the script opened with `newUndoRecord()`, so a split, its voices and their inheritance flags undo as one step. If the script fails, none are applied.
- The reference is located by its target group's UUID and its offset and range when the script ends, so later re-sorting does not matter. Two references to the same group with identical offset and range are rejected; give them distinct ranges first.
- A failed request turns the result into an error. The script's own edits stay, and no flag is written unless every request resolves.

### Data exchange with outside tools (pure Lua)

The host's Lua has no JSON library. Use these instead of generating Lua source from Python or hand-writing JSON:

- `SVMCP.writeJson(path, value)` encodes `value` with the same rules as the script's return value (NaN and infinities become `null`) and overwrites `path`. It returns the byte count. Use it for results too large to return, such as computed-pitch dumps.
- `SVMCP.readJson(path)` parses a JSON file written by an outside tool, such as notes, pitch points or a split plan. A leading UTF-8 BOM and trailing NUL bytes are ignored, so a host-saved `.svp` reads too.
- `SVMCP.encodeJson(value)` and `SVMCP.decodeJson(text)` do the same on strings.
- JSON `null` decodes to the sentinel `SVMCP.null`, not `nil`, so arrays keep their length. Test it with `v == SVMCP.null`. Writing `SVMCP.null` gives `null` again. Both `{}` and `[]` decode to an empty table, which encodes as `[]`.
- Paths go through the host's `io.open`, which uses the system ANSI code page. Keep paths to characters that code page can represent.

### Finding tracks and groups (pure Lua)

- `SVMCP.track(name)` returns the track with that exact name and its index. It fails when no track or more than one track has that name; the message lists the tracks. Use it instead of `getTrack(i)` plus a name assertion.
- `SVMCP.group(track, name)` returns the one reference on `track` (a Track or a track name) whose target group has that name, and its index. It fails on none or several.
- `SVMCP.refs(track)` returns all of the track's references as a plain array. Collect them before an edit loop; the array does not shift when the host reorders references.
- `SVMCP.indexOf(ref)` returns `trackIndex, groupIndex` of the reference as it is now, for index-based calls such as `removeGroupReference` after earlier edits. It uses the same matching as `setVocalModeInherited`.

### Time conversion (pure Lua)

- `SVMCP.beats(b)` converts quarter-note beats to integer blicks (`b * SV.QUARTER`, rounded). `SVMCP.toBeats(blicks)` converts back.
- `SVMCP.toSeconds(blicks)` and `SVMCP.fromSeconds(seconds)` convert through the project's tempo map.

```lua
local P = SV:getProject()
local plan = SVMCP.readJson([[E:\work\plan.json]])   -- written by an outside tool
P:newUndoRecord()
local lead = SVMCP.track("Lead")
for _, ref in ipairs(SVMCP.refs(lead)) do
  -- ...
end
return {wrote = SVMCP.writeJson([[E:\work\pitch.json]], SV:getComputedPitchForGroup(
  SVMCP.group(lead, "Verse 1"), 0, SVMCP.beats(1/32), 256))}
```

## Verified Pitfalls

- A `NoteGroupReference` created with `SV:create` starts at beat 0. After `addGroupReference`, call `ref:setTimeRange(firstNoteOnset, lastNoteEnd - firstNoteOnset)` (project blicks), or every new block spans from the song start and the blocks overlap in the arrangement view.
- Host objects are fresh userdata wrappers on every getter call, so `a == b` is `false` even for the same group. Match by `getUUID()`, or by name plus note count, never by `==`.
- Do not trust `getGroupReference(i)` indices across edits. In one large project, a loop that called `setTimeRange` on each group in index order skipped some groups and left the references in a different order. A small live-check fixture saw no reordering from `setTimeRange` or `setTimeOffset`, while removing a reference shifted the ones after it. Collect the references first, or re-read and verify the ranges after the loop.
- `setVoice{vocalModeParams = {}}` does not clear existing modes. Set the unwanted mode to `{pitch = 0, timbre = 0, pronunciation = 0}` instead.
- A returned table that mixes array entries with string keys fails JSON encoding ("non-string key outside a plain sequence"). Build plain arrays of objects.
- `SV:getComputedPitchForGroup(ref, start, step, n)` takes **project** blicks and, on 2.3.1 with computed pitch, returns a plain array of exactly `n` MIDI values. Frames with no pitch come back as `0`, not `nil`: rests between notes, the stretch before the first note, and anything outside the reference's range (including negative positions). Treat `0` as missing before fitting or measuring, and never interpolate across it. `pitchDelta`'s `getDefinition().range` is `{-1200, 1200}` (cents). Not reproduced here: community scripts report an empty table while the host has not computed the group yet, and that a parameter write starts a recompute, so read every group before writing any.
- `Note:setAttributes({phonemes=...})` drops empty slot tables. On a Japanese `m o cl` note with no existing phoneme edits, `{{}, {}, {leftOffset=x}}` reads back as one slot, so the offset lands on the first phoneme. `{{strength=0}, {strength=0}, {strength=0, leftOffset=x}}` preserves all three slots. Preserve existing attributes when present. Check the computed phonemes, read back the slot count and offset, and verify the vowel ending and next onset in the rendered stem.
- Splitting a group: `ref:setTarget(group)` fails on a reference that already has a target, including a fresh `ref:clone()` (`InvocationError in setTarget: 无法重置 NoteGroupReference 目标。`). Create a new reference with `SV:create("NoteGroupReference")`, `setTarget` it once, copy the voice with `setVoice(old:getVoice())`, and call `SVMCP.setVocalModeInherited(newRef, false)` when the old group had its own modes. A new empty `NoteGroup`'s `pitchDelta` defaults to cubic interpolation, while a cloned group keeps the original's method. Clone the group (`group:clone()`) and trim the copy, or call `setInterpolationMethod`, so that copied points keep their curve shape.
- Splitting a group changes what the AI engine synthesizes, even when every note, curve and voice setting stays the same. In one measured case (a 154-note lead group cut into 6 groups) the host's computed pitch moved by up to about 270 cents for one or two frames. 80 of the 87 frames that moved by more than 50 cents were within 150 ms of a new group's start or end. A few short notes further away also moved. This happened at cuts in short gaps and at cuts in rests of about 4 beats alike. Make as few cuts as the task needs, and compare the result with a baseline rendered in the same host session.
- A cubic-interpolated curve (`pitchDelta` by default) can bend away from 0 between two adjacent 0-valued points, pulled by the points on either side. In one case, extra 0 points just outside a local `pitchDelta` window left 21 nonzero samples outside it, up to 3.28 cents. For a local curve, put a single 0 at each end of the window, and after writing check the curve's values outside the window with `getValue`.
- The host queues an edit's synthesis jobs about 90 ms after the edit and synthesizes them in the background. Before this was handled, opening another project during that time left the edited groups with their old audio in the new project's exports. The failure was silent: waiting or reopening did not fix it, and `getVoice()` and the file both showed the new values. `sv_open_project` now waits until the synthesizer's job count has stayed 0 for 0.5 s, so an edit, `sv_save_project` and an immediate open is safe. `sv_render` `status` reports the count as `synthesisJobs`. When only group parameters changed, still check per group that the export actually changed.
- Large edits (thousands of notes or points): have the outside tool write the data as JSON and read it with `SVMCP.readJson(path)`, instead of generating Lua source. Large results go out with `SVMCP.writeJson(path, value)`.

## Coordinates & Units

- **1-based indexing**: Lua methods (`getTrack`, `getGroupReference`, `getNote`, `getPitchControl`, `getNoteGroup`) are 1-based.
- **Time unit**: `SV.QUARTER` = `705600000` blicks (1 quarter note). Convert with `SV:quarter2Blick(q)`, `SV:blick2Quarter(b)`, or `project:getTimeAxis():getSecondsFromBlick(b)` / `getBlickFromSeconds(s)`.
- **Group-local vs. project coordinates**:
  - `Note:getOnset()`, `PitchControlPoint:getPosition()`, `PitchControlCurve:getPosition()`, and `Automation` timestamps are **group-local** blicks.
  - Project time = `localBlick + reference:getTimeOffset()`.
  - Project pitch (MIDI semitones) = `note:getPitch() + reference:getPitchOffset()` (+ `note:getDetune() / 100`).
- **PitchControlCurve points**: `getPoints()` / `setPoints(points)` use `{{timeFromAnchorBlick, pitchFromAnchorSemitone}, ...}` relative to the curve's own `getPosition()` (blicks) and `getPitch()` (semitones).

## Creatable Types (`SV:create(typeName)`)

`Note`, `Automation`, `PitchControlPoint`, `PitchControlCurve`, `NoteGroup`, `NoteGroupReference`, `TrackMixer`, `Track`, `TimeAxis`, `Project`, `WidgetValue`.

## Core Official API

- **`SV`**:
  - Accessors: `getProject()`, `getMainEditor()`, `getArrangement()`, `getPlayback()`, `getHostInfo()`, `getHostClipboard()`, `setHostClipboard(text)`
  - Analysis: `getComputedPitchForGroup(groupRef, blickStart, blickInterval, numFrames)`, `getComputedAttributesForGroup(groupRef, ...)`, `getPhonemesForGroup(groupRef)`
  - Math: `QUARTER`, `quarter2Blick(q)`, `blick2Quarter(b)`, `seconds2Blick(s, bpm)`, `blick2Seconds(b, bpm)`, `blickRoundTo(b, interval)`, `pitch2freq(p)`, `freq2Pitch(f)`
  - Factory: `create(typeName)`
- **`Project`**: `getFileName()`, `getDuration()`, `getTimeAxis()`, `newUndoRecord()`, `getNumTracks()`, `getTrack(i)`, `addTrack(track)`, `removeTrack(i)`, `getNumNoteGroupsInLibrary()`, `getNoteGroup(i)`, `addNoteGroup(group)`, `removeNoteGroup(i)`
- **`TrackMixer`** (`Track:getMixer()`): `getGainDecibel()`, `setGainDecibel(db)`, `getPan()`, `setPan(x)`, `isMuted()`, `setMuted(b)`, `isSolo()`, `setSolo(b)` (there is no `setMute`/`mute`). Mute or solo tracks this way for stem renders with `sv_render`, and restore them afterwards; the mixer state is saved with the project.
- **`Track`**: `getName()`, `setName(s)`, `getDisplayColor()`, `setDisplayColor(hex)`, `getMixer()`, `getNumGroups()`, `getGroupReference(i)`, `addGroupReference(ref)`, `removeGroupReference(i)`, `isBounced()`, `setBounced(b)`, `clone()`
  - Lua cannot open another project file; use the MCP tool `sv_open_project` (it refuses while the open project has unsaved changes unless `discardChanges=true`; its `noteCleanup` answers the host's question about many short silences or overlapping notes: `keep` by default, `clean`, or `ask`).
  - Opening a Synthesizer V Studio 1 file (`version` below 180) converts it. The main group's notes end up in new groups named `<track> 1`, `<track> 2`, ... that lack the track's voice settings. Write each `lostTrackVoices[].voice` from the tool result back with `setVoice` on those groups, and call `SVMCP.setVocalModeInherited(ref, false)` where the entry has `vocalModeInherited = false`.
  - Lua cannot export audio; use the MCP tool `sv_render` (`start`, then `wait` or `status`; it uses the render settings saved in the project; `start` can set the destination folder and file name with `destination` and `filename`, which stay in the project, and it refuses to replace existing files unless `overwrite=true`).
  - Lua cannot create audio tracks; import a file with the MCP tool `sv_add_audio_track` (it appends the track). An audio track's main reference (`getGroupReference(1)`) reports `isInstrumental() == true` and `getDuration()` = the audio length in blicks; it starts at offset 0, and `setTimeOffset` moves the audio.
- **`NoteGroupReference`**: `getTarget()`, `setTarget(group)`, `isMain()`, `isInstrumental()`, `isMuted()`, `setMuted(b)`, `getOnset()`, `getDuration()`, `getEnd()`, `getTimeOffset()`, `setTimeOffset(b)`, `setTimeRange(onset, dur)`, `getPitchOffset()`, `setPitchOffset(semi)`, `getVoice()`, `setVoice(tbl)`, `clone()`
  - `setVoice` accepts `paramLoudness` (dB), `paramTension`, `paramBreathiness`, `paramGender`, `paramToneShift` (cents), `singers` (choir stems, saved as `choirNumStems`), `spacing` (saved as `choirSeatingSeparation`) and `vocalModeParams = {Name = {pitch=, timbre=, pronunciation=}}`. `getVoice()` returns only the keys that are set. Neither call reads or clears the file's `vocalModeInherited` flag, and a group whose flag is `true` ignores its own `vocalModeParams` (a group created by Lua starts with `true`). After writing group-level modes, call the MCP tool `sv_vocal_mode_inheritance` with `inherited = false` for that group (`groupIndex` uses the same 1-based order as `Track:getGroupReference`). The host re-sorts a track's references by time after edits such as `setTimeRange` or an inheritance change, so a newly added reference does not keep its index: list the track again before each write instead of reusing indices from an earlier listing.
  - Vocal-mode names differ per voicebank. Lua cannot list them and does not validate them: `NoteGroup:getParameter("vocalMode_<Name>")` returns a definition even for a made-up name. Take the names from the MCP tool `sv_list_singers` (`installed[].vocalModes`, the list the Voice panel shows).
- **`NoteGroup`**: `getUUID()`, `getName()`, `setName(s)`, `getNumNotes()`, `getNote(i)`, `addNote(note)`, `removeNote(i)`, `getNumPitchControls()`, `getPitchControl(i)`, `addPitchControl(ctrl)`, `removePitchControl(i)`, `getParameter(typeName)`, `clone()`
- **`Note`**: `getOnset()`, `setOnset(b)`, `getDuration()`, `setDuration(b)`, `getEnd()`, `setTimeRange(onset, dur)`, `getPitch()`, `setPitch(midi)`, `getDetune()`, `setDetune(cents)`, `getLyrics()`, `setLyrics(s)`, `getPhonemes()`, `setPhonemes(s)`, `getLanguageOverride()`, `setLanguageOverride(s)`, `getMusicalType()`, `setMusicalType(s)`, `getPitchAutoMode()`, `setPitchAutoMode(mode)`, `getAttributes()`, `setAttributes(tbl)`, `getRetakes()`, `clone()`
- **`PitchControlPoint`**: `getPosition()`, `setPosition(b)`, `getPitch()`, `setPitch(semi)`
- **`PitchControlCurve`**: `getPosition()`, `setPosition(b)`, `getPitch()`, `setPitch(semi)`, `getPoints()`, `setPoints(pts)`, `getValueAt(b)`
- **`Automation`**: `getType()`, `getDefinition()`, `getInterpolationMethod()`, `get(b)`, `getLinear(b)`, `getPoints(begin, end)`, `getAllPoints()`, `add(b, v)`, `remove(b)`, `remove(begin, end)`, `removeAll()`, `simplify(begin, end, threshold)`
- **`MainEditorView`**: `getCurrentTrack()`, `getCurrentGroup()`, `getSelection()`, `getNavigation()`
- **`TrackInnerSelectionState`**: `getSelectedNotes()`, `getSelectedGroups()`, `getSelectedPitchControls()`, `getSelectedPoints()`, `hasSelectedNotes()`, `selectNote(n)`, `unselectNote(n)`, `clearNotes()`, `clearAll()`
- **`PlaybackControl`**: `play()`, `pause()`, `stop()`, `loop(begin, end)`, `seek(seconds)`, `getPlayhead()`, `getStatus()`
- **`TimeAxis`**: `getSecondsFromBlick(b)`, `getBlickFromSeconds(s)`, `getMeasureAt(b)`, `getAllTempoMarks()`, `getTempoMarkAt(b)`, `addTempoMark(b, bpm)`, `removeTempoMark(b)`, `getAllMeasureMarks()`, `getMeasureMarkAt(m)`, `addMeasureMark(m, num, den)`, `removeMeasureMark(m)`
- **Common on `ScriptableNestedObject`**: `getParent()`, `getIndexInParent()`, `getScriptData(k)`, `setScriptData(k, v)`, `hasScriptData(k)`, `removeScriptData(k)`, `getScriptDataKeys()`, `clearScriptData()`

## Standard `Automation` Parameter Names (`group:getParameter(typeName)`)

| `typeName` | Range | Units / Meaning | Default |
|---|---|---|---|
| `pitchDelta` | `-1200 .. 1200` | cents | `0` |
| `vibratoEnv` | `0 .. 2` | multiplier | `1` |
| `loudness` | `-48 .. 12` | dB | `0` |
| `tension` | `-1.0 .. 1.0` | Tense <-> Relaxed | `0` |
| `breathiness` | `-1.0 .. 1.0` | Breathy <-> Clean | `0` |
| `voicing` | `0.0 .. 1.0` | Voiced <-> Unvoiced | `1` |
| `gender` | `-1.0 .. 1.0` | Masculine <-> Feminine | `0` |
| `vocalMode_<Name>` | `0 .. 150` | Vocal mode strength | `0` |

## Minimal Example: Inspect & Edit Selected Notes

```lua
local editor = SV:getMainEditor()
local ref = editor:getCurrentGroup()
if not ref or ref:isInstrumental() then error("select a vocal group", 0) end
local notes = editor:getSelection():getSelectedNotes()
local out = {}
for i, n in ipairs(notes) do
  out[i] = {
    index = n:getIndexInParent(),
    onsetBeat = (n:getOnset() + ref:getTimeOffset()) / SV.QUARTER,
    durationBeat = n:getDuration() / SV.QUARTER,
    pitch = n:getPitch() + ref:getPitchOffset(),
    lyrics = n:getLyrics(),
  }
end
return out
```
