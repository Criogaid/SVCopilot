# Synthesizer V Studio 2 Lua Reference for `sv_eval`

Use this reference when executing Lua inside Synthesizer V Studio 2 Pro through the `sv_eval` MCP tool at `http://127.0.0.1:28765/mcp`.

## Execution Contract

- `sv_eval` runs Lua synchronously on the SynthV UI thread with a filtered `SV` global. Scripts can edit notes, lyrics, phonemes, pitch controls, parameter curves, group voice settings, tracks, groups, tempo, selection and track balance. They can read calculated pitch and phonemes. Other host methods are absent from objects (`obj.method == nil`), and `debug`, `package` and `require` are not available.
- Pass the script as `source`, or as `file`: the absolute path of a UTF-8 `.lua` file, so a saved script runs without pasting it. Combine either with `args`.
- Return JSON-encodable Lua values only: `nil`, `boolean`, finite `number`, valid UTF-8 `string`, sequential array tables, or string-keyed object tables (max nesting depth 32; `NaN` / `±inf` become `null`).
- The script environment is torn down as soon as `sv_eval` returns. Do not use `SV:setTimeout` or `*Async` callbacks.
- Before modifying the project, call `SV:getProject():newUndoRecord()` once so the entire edit is one undo step.
- `SVMCP.undoState` is a script-start snapshot, not a live getter: `position` is the host's undo cursor, `mark` is the current transaction time as an opaque decimal string. It is `nil` when history cannot be verified. Read it in another call to observe a completed edit, including deferred inheritance. It is not a project ID, revision guarantee or undo command: timestamps can repeat and the host can evict history.
- `notes.lua`, `expression.lua`, `perform.lua` and `bake.lua` require this snapshot on apply. Pass the **entire** fresh preview back as `expected`. Even an unrelated edit may invalidate it. If unavailable, check the loaded DLL and document before retrying. Still verify the actual reference and values: for example, `perform.lua` also binds the resolved group-local curve points, not just the input seconds. The scripts do not roll back failures after writing starts.
- Do not call `addNote` on a track's embedded `main` group (`ref:isMain() == true`); create a `NoteGroup`, add notes to it, register it via `project:addNoteGroup(group)`, and attach a `NoteGroupReference` to the track.
- See [写回前后如何核对](#写回前后如何核对). Keep heavy computation outside Lua: read data in one `sv_eval` call, compute externally, then verify expected state and write back in one `sv_eval` call.

## `SVMCP` Helpers (native, inside `sv_eval`)

- `SVMCP.setVocalModeInherited(ref, inherited)` sets a group's `vocalModeInherited` flag from the script itself. `ref` is a `NoteGroupReference`; `inherited` is a boolean. Group-level `vocalModeParams` only take effect when it is `false`.
- Requests are recorded during the script and applied natively right after it returns successfully. They join the undo record the script opened with `newUndoRecord()`, so a split, its voices and their inheritance flags undo as one step. If the script fails, none are applied.
- The reference is located by its target group's UUID and its offset and range when the script ends, so later re-sorting does not matter. Two references to the same group with identical offset and range are rejected; give them distinct ranges first.
- A failed request turns the result into an error. The script's own edits stay, and no flag is written unless every request resolves.
- `SVMCP.getVocalModeInherited(ref)` reads the flag. The server reads every group's flag just before the script runs. For a reference this script already passed to `setVocalModeInherited`, it returns the requested value, which is written only after the script ends. It fails for a reference this script created or moved; read that one in a later `sv_eval`. Use it to check inheritance in bulk, together with group names and UUIDs, in one read-only script.

### Script arguments

`sv_eval` takes an optional `args` object next to `source`. The script reads it as `SVMCP.args`, decoded by the same rules as `readJson` (`null` becomes `SVMCP.null`); without `args` it is `nil`. Keep a script in a file and pass what changes per call, such as project paths, track names or output files, in `args`. This avoids writing a job file first and hard-coding its path in the script. Large data, such as point tables or plans with thousands of entries, still goes through `readJson`, since `args` travels inside the request (limit 16 MiB).

```lua
-- args = {track = "Lead", out = "E:/work/r32/read.json"}
local t = SVMCP.track(SVMCP.args.track)
local rows = {}
for _, ref in ipairs(SVMCP.refs(t)) do rows[#rows + 1] = {group = ref:getTarget():getName(), onset = ref:getOnset()} end
return SVMCP.writeJson(SVMCP.args.out, rows)
```

### Data exchange with outside tools (pure Lua)

The host's Lua has no JSON library. Use these instead of generating Lua source from Python or hand-writing JSON:

- `SVMCP.writeJson(path, value)` encodes `value` with the same rules as the script's return value (NaN and infinities become `null`) and overwrites `path`. It returns the byte count. Use it for results too large to return, such as computed-pitch dumps.
- `SVMCP.readJson(path)` parses a JSON file written by an outside tool, such as notes, pitch points or a split plan. A leading UTF-8 BOM and trailing NUL bytes are ignored, so a host-saved `.svp` reads too.
- `SVMCP.encodeJson(value)` and `SVMCP.decodeJson(text)` do the same on strings.
- JSON `null` decodes to the sentinel `SVMCP.null`, not `nil`, so arrays keep their length. Test it with `v == SVMCP.null`. Writing `SVMCP.null` gives `null` again. Both `{}` and `[]` decode to an empty table, which encodes as `[]`.
- Paths are UTF-8 and may contain any characters, such as Chinese or Japanese folder names. `io.open` in `sv_eval` scripts accepts the same paths. `io.lines`, `os.rename` and `os.remove` do not: the host reads their paths in the system ANSI code page.

### Finding tracks and groups (pure Lua)

- `SVMCP.track(name)` returns the track with that exact name and its index. It fails when no track or more than one track has that name; the message lists the tracks. Use it instead of `getTrack(i)` plus a name assertion.
- `SVMCP.group(track, name)` returns the one reference on `track` (a Track or a track name) whose target group has that name, and its index. It fails on none or several.
- `SVMCP.refs(track)` returns all of the track's references as a plain array. Collect them before an edit loop; the array does not shift when the host reorders references.
- `SVMCP.indexOf(ref)` returns `trackIndex, groupIndex` of the reference as it is now, for index-based calls such as `removeGroupReference` after earlier edits. It uses the same matching as `setVocalModeInherited`.

### Time conversion (pure Lua)

- `SVMCP.beats(b)` converts quarter-note beats to integer blicks (`b * SV.QUARTER`, rounded). `SVMCP.toBeats(blicks)` converts back.
- `SVMCP.toSeconds(blicks)` and `SVMCP.fromSeconds(seconds)` convert through the project's tempo map. The host truncates when converting to blicks, so a round trip can come back 1 blick low (240 of 4414 curve points in one project). Compare `toSeconds(b)` and `toSeconds(b + 1)` with the original seconds when the exact position matters, such as at a group's first blick.

### Computed pitch on a shared grid (pure Lua)

- `SVMCP.pitchFrames(ref, step, params)` reads the host's computed pitch over the reference's range, on a grid whose origin is project time 0 and whose spacing is `step` blicks (rounded to an integer). It returns `{frame, step, count, f0}`: value `i` of `f0` is at project blick `(frame + i - 1) * step`, in MIDI, with `0` for frames that have no pitch. Because every group and every version uses the same grid, the same frame number is the same moment, and frames from two versions or two groups pair up directly, as long as both calls used the same `step`. The first frame is rounded down and the last one up, so two adjacent references can both return the frame that straddles their boundary. When you merge groups, keep only the frames inside each reference's own range (`ref:getOnset()` to `ref:getEnd()`).
- `params` is an optional list of parameter names, such as `{"pitchDelta", "loudness"}`. Each one adds an array of that curve's values on the same frames; the group offset is subtracted for you. Pitch is `0` outside the group's notes, but curve values are read wherever the frame falls, including the edge frames outside the reference's range, so do not assume they are zero there. A table with named keys, such as `{pitchDelta = true}`, is refused.
- Keep `vocalMode_*` out of a direct `SVMCP.pitchFrames` call on a live reference when inspecting a project. On 2.3.1.0, the first lookup of a missing mode can modify the document. `tuning/tools/lua/capture.lua` separates these names and reads their metadata and samples from a detached group copy. Computed pitch still comes from the original reference. The snapshot format is unchanged.
- It fails, naming the group, when the host returns fewer frames than asked for. That has been seen right after a project was opened, before the host had computed the group; read again a moment later.
- In outside tools, build frame times with 64-bit integers (`numpy.arange(count, dtype=numpy.int64)`). Positions late in a song exceed 2^31 blicks, and NumPy on Windows defaults to 32-bit integers, which overflow silently.

```lua
local step = SVMCP.fromSeconds(0.005)          -- 5 ms
local out = {}
for _, ref in ipairs(SVMCP.refs("Lead")) do
  if not ref:isMain() and ref:getTarget():getNumNotes() > 0 then
    local p = SVMCP.pitchFrames(ref, step, {"pitchDelta"})
    p.id, p.name, p.offset = ref:getTarget():getUUID(), ref:getTarget():getName(), ref:getTimeOffset()
    out[#out + 1] = p
  end
end
return {bytes = SVMCP.writeJson(SVMCP.args.dump, out)}
```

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

- Keep unverified writes out of a working session. Use `python -X utf8 -m tools.probe FILE.lua` from the repository root. Even an unattached mixer can crash the process. See [the host checks](../README.md#宿主试验与窗口核对).

- A `NoteGroupReference` created with `SV:create` starts at beat 0. After `addGroupReference`, call `ref:setTimeRange(firstNoteOnset, stop - firstNoteOnset)` (project blicks) with `stop` 0.25 s after the last note's end, or every new block spans from the song start and the blocks overlap in the arrangement view. A reference that ends exactly at its last note can lose the end of that note's fade (see the cut-off endings below).
- Host objects are fresh userdata wrappers on every getter call, so `a == b` is `false` even for the same group. Match by `getUUID()` (plus the reference's offset when one group is placed several times), never by `==`. Name plus note count is not unique: one project has three harmony groups with the same name and 11 notes each.
- Do not trust `getGroupReference(i)` indices across edits. In one large project, a loop that called `setTimeRange` on each group in index order skipped some groups and left the references in a different order. A small live-check fixture saw no reordering from `setTimeRange` or `setTimeOffset`, while removing a reference shifted the ones after it. Collect the references first, or re-read and verify the ranges after the loop.
- A **nonempty** `vocalModeParams` table replaces the whole mode map. With `Powerful` at 50, passing only `Soft` at 20 removed `Powerful` and kept the separate `paramLoudness` setting. To adjust one mode, copy the full existing map and replace the chosen entry before calling `setVoice`.
- `setVoice{vocalModeParams = {}}` does not clear existing modes. Set the unwanted mode to `{pitch = 0, timbre = 0, pronunciation = 0}` instead. The zeroed mode stays in the file as a key with three zeros, also after reopening, so compare modes by their values, not by which keys exist.
- A returned table that mixes array entries with string keys fails JSON encoding ("non-string key outside a plain sequence"). Build plain arrays of objects.
- `SV:getComputedPitchForGroup(ref, start, step, n)` takes **project** blicks and, on 2.3.1 with computed pitch, returns a plain array of exactly `n` MIDI values. Frames with no pitch come back as `0`, not `nil`: rests between notes, the stretch before the first note, and anything outside the reference's range (including negative positions). Treat `0` as missing before fitting or measuring, and never interpolate across it. `pitchDelta`'s `getDefinition().range` is `{-1200, 1200}` (cents). Right after a project was opened, one read returned an empty table and a later read was normal, so check the length (`SVMCP.pitchFrames` does). Community scripts also report that a parameter write starts a recompute, so read every group before writing any.
- On 2.3.1.0, calling `note:setAttributes({phonesetOverride="xsampa"})` succeeded but left `getAttributes().phoneset` unchanged. Using `{phoneset="xsampa"}` set it. Check the language and computed symbols after synthesis. In a Mandarin test the symbols included the `xsampa:` prefix. The explicit `setPhonemes` string used plain space-separated symbols.
- `Note:setLanguageOverride(s)` accepts any string without checking it, and `getLanguageOverride()` returns it unchanged. On 2.3.1.0 with Kasane Teto AI 2 (a Japanese voice), `setLanguageOverride("english")` plus `setPhonemes("t ah")` was synthesized as `t`, `ah` (checked with `sv_phoneme_timing`); `hh eh`, `l ax`, `m ih` and `g ow` worked the same way. Japanese symbols such as `ts a` need no override. Verify the computed symbols after any override, since a misspelled language is accepted silently.
- Two notes in the same `NoteGroup` that overlap by even 1 blick are **both** dropped, whether or not one is a `br`: `sv_phoneme_timing` returns no phonemes for either, and the export is silent there, with no error. Tested on 2.3.1.0 with AVER AI 2 in Japanese at 1 blick, 5 ms and 100 ms. Notes that touch exactly are fine, and so are overlapping notes in different groups on one track. Notes built from rounded seconds overlap easily, so compute the end from the next onset in blicks. `python -X utf8 -m tools.phrasing PROJECT.svp` (run in `tuning/`) lists such pairs in a saved project ([docs](../tuning/docs/score-analysis.md#phrasing断句与换气)).
- A `br` note can end exactly on the next onset: the host shortens it to make room for that word's consonant, and the vowel still lands on the onset. A long consonant gives up some time: in the same test the `s` of さ went from 160 ms to 130 ms after a 0.4 s `br`, and to 80 ms after a 0.2 s `br` that stopped 0.1 s early. A default `br` peaked 14-31 dB below the loudest point of the following phrase (10 ms windows), and `loudness` +12 dB on the breath raised it by 10-13 dB. In three separated human vocals the median breath was 10-15 dB below what follows, but those recordings are compressed. Judge the level in the mix.
- A `br` needs about 0.2 s to form. On AVER AI 2 with `loudness` at +12 dB, breaths of 0.10-0.14 s still peaked only near -59 to -77 dBFS and 0.16-0.18 s near -49 to -55, while 0.20-0.36 s reached -35 to -45 (5 ms windows). For a shorter gap, put the breath in its own `NoteGroup` on the same track, copy the voice with `setVoice(source:getVoice())`, and end a 0.23 s `br` where the next word's first phoneme starts (`sv_phoneme_timing`). Its quiet start then lies under the end of the previous vowel. In a 46-breath test the existing groups kept their phoneme times, and their audio away from the breaths differed by at most -73 dBFS. A curve holds its first point's value before that point and its last point's value after it, so give every breath in the group its own `loudness` points.
- A Japanese /ts/ test with `leftOffset=-0.025` changed the rendered samples while `sv_phoneme_timing` kept the same boundaries. Two untouched renders agreed. Check the saved slot and the audio separately. The synthesis result's note start and end are frame times and can differ from `TimeAxis:getSecondsFromBlick`. Compare [score times with score times](../tuning/docs/phrase-review.md) when pairing snapshots.
- Do not assume that a positive `leftOffset` on a later slot delays its current model edge. In one Mandarin `r e/ -n` test (2.3.1.0), the model placed slot 3 at 225 ms after the note frame. Values of 0.065 and 0.120 shifted a spectral transition **earlier**, near 70 and 130 ms after that frame. A value of 0.225 reproduced the unedited re-opened stem. This does not establish a universal origin, resolve score vs. frame time, or measure nasal closure. [Compare the possible origins](../tuning/docs/phrase-review.md#在改音素前核对时间原点) before writing; check the actual stem afterwards.
- `Note:setAttributes({phonemes=...})` drops empty slot tables. On a Japanese `m o cl` note with no existing phoneme edits, `{{}, {}, {leftOffset=x}}` reads back as one slot, so the offset lands on the first phoneme. `{{strength=0}, {strength=0}, {strength=0, leftOffset=x}}` preserves all three slots. Preserve existing attributes when present. Check the computed phonemes, read back the slot count and offset, and verify the vowel ending and next onset in the rendered stem.
- Splitting a group: `ref:setTarget(group)` fails on a reference that already has a target, including a fresh `ref:clone()` (`InvocationError in setTarget: 无法重置 NoteGroupReference 目标。`). Create a new reference with `SV:create("NoteGroupReference")`, `setTarget` it once, copy the voice with `setVoice(old:getVoice())`, and call `SVMCP.setVocalModeInherited(newRef, false)` when the old group had its own modes. A new empty `NoteGroup`'s `pitchDelta` defaults to cubic interpolation, while a cloned group keeps the original's method. Clone the group (`group:clone()`) and trim the copy, or call `setInterpolationMethod`, so that copied points keep their curve shape.
- Group names repeat in real projects (one harmony track had 11 repeated names, some three times). `SVMCP.group` fails on them, which is right for a targeted edit. For bulk statistics, do not key by track and group name: that silently merged groups and lost 177 of 1546 notes in one check. Key by the group's UUID, and add the reference's offset and range when one group is referenced more than once.
- `Note:getAttributes()` returns only the attributes that are set. On AVER AI 2 notes with automatic pitch it returned no `tF0Left`, `dF0Left` or other transition fields at all. A missing field does not mean zero; read the actual pitch with `getComputedPitchForGroup`.
- `SV:getComputedAttributesForGroup(ref)` returns one entry per note, in the same order as `SV:getPhonemesForGroup(ref)`. Each entry is a table such as `{accent = "0", phonemes = {...}, rapIntonation = -0.013, rapTone = 0.034}`, so read a phoneme as `attrs[i].phonemes[j].symbol`; `attrs[i][1]` is `nil`. Each phoneme has `symbol` and `language`; some, such as `k` and `j`, also have `position` and `activity` (for example `position = 0.454`, `activity = 0.984`). What `position` measures is not documented. It is not a phoneme boundary or a time, and it is unrelated to the `leftOffset` that `setAttributes` writes. No Lua call returns where phonemes start and end; the MCP tool `sv_phoneme_timing` (trackIndex, groupIndex) does. It reads the host's synthesized timing (the piano roll's phoneme timing view) and returns each note's `onset`/`duration` in group-local blicks, its `start`/`end` in project seconds, and `phonemes` `[{symbol, start, end}]` in project seconds. A leading consonant starts before the note; the last phoneme lasts until the next note's first phoneme, or to the note's end when a rest follows. `phonemes` is `null` for a note not yet computed (count in `pending`) and empty while the group has no singer. Read it again after every edit.
- Saving through the host changes fields that have nothing to do with the music: the empty main group's `uuid`, the main reference's `uuid` and `groupID`, and references' `timestampLMR` and `timestampLRSR`. A strict file comparison must allow for these. Do not ignore UUIDs in general, since the other groups' UUIDs stay stable and are useful for matching.
- Splitting a group changes what the AI engine synthesizes, even when every note, curve and voice setting stays the same. In one measured case (a 154-note lead group cut into 6 groups) the host's computed pitch moved by up to about 270 cents for one or two frames. 80 of the 87 frames that moved by more than 50 cents were within 150 ms of a new group's start or end. A few short notes further away also moved. This happened at cuts in short gaps and at cuts in rests of about 4 beats alike. Make as few cuts as the task needs, and compare the result with a baseline rendered in the same host session.
- A cubic-interpolated curve (`pitchDelta` by default) can bend away from 0 between two adjacent 0-valued points, pulled by the points on either side. In one case, extra 0 points just outside a local `pitchDelta` window left 21 nonzero samples outside it, up to 3.28 cents. For a local curve, put a single 0 at each end of the window, and after writing check the curve's values outside the window with `Automation:get(b)`. Cubic interpolation also overshoots between points: with two equal nonzero points at -5 dB on a `loudness` curve, the curve dipped to -5.61 dB between them (-2.5 dB gave -2.81). A control point's value is not the curve's extreme; when a limit matters, sample the curve with `get`. Two groups whose curves use different methods respond differently to the same points.
- Inserting a point on a straight segment of a linear curve changed the values the host read back by up to about 3e-5 cents in one measurement (an observation, not a precision the host guarantees), even when the new segments lie on the old line. Compare curves with a small tolerance, not bit for bit, and keep such differences apart from real changes such as a cubic bend.
- The host keeps synthesized phonemes, pitch and audio on disk, in `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\cache\<project uuid>` by default, and reuses them after a reopen or a restart. `sv_save_project` to a new path keeps the project's uuid, so all versions saved from one project share this cache. What it holds can depend on the edits made along the way: the same file produced up to three different performances of some phrases (difference peaks of -12 to -25 dB, average level within 0.1 dB, same phoneme timing), and which one was heard depended on what had been opened before. Synthesized with an empty cache, the file gave the same result every time. While one host has the project open, a second host cannot use that cache and starts an empty one; `tools.audio.deliver` exports this way. Do not delete or edit the user's cache for this.
- The host queues an edit's synthesis jobs about 90 ms after the edit and synthesizes them in the background. Before this was handled, opening another project during that time left the edited groups with their old audio in the new project's exports. The failure was silent: waiting or reopening did not fix it, and `getVoice()` and the file both showed the new values. `sv_open_project` now waits until the synthesizer's job count has stayed 0 for 0.5 s, so an edit, `sv_save_project` and an immediate open is safe. `sv_render` `status` reports the count as `synthesisJobs`. When only group parameters changed, still check per group that the export actually changed. A single `synthesisJobs` of 0 is not proof that synthesis is done. On a host that had just started, the first `status` read 0.9 s after opening the project returned 0, and `SVMCP.pitchFrames` then got no frames. In other runs, dozens of jobs were queued within 0.02 s of opening. Before reading computed pitch or exporting, wait until the count has stayed 0 for about 2 s, and retry `pitchFrames` a limited number of times when it reports that the host has not computed the group yet.
- The host cuts off a group's last note when the group reference ends too close to it. Audio is made in blocks of 0.5 s of project time, and the last block is the one that contains the reference's end plus about 0.05 s; whatever still fades after that block is lost, so the sound stops dead on a whole multiple of 0.5 s. Measured on 2.3.1.0 with AVER AI 2 by placing one phrase at 20 ms steps: with the reference ending exactly at the last note, nothing is lost when the next multiple of 0.5 s is up to 0.04 s after the note, the cut peaks at -35 to -57 dBFS when it is 0.06-0.16 s after, and it is below -70 dBFS from 0.18 s. How much is lost depends on how the note fades: in three songs, losses above -70 dBFS came with the multiple of 0.5 s 0.075-0.2 s after the note. Ending the reference 0.25 s after the last note removed every such cut. Applied to 211 groups in those songs, this changed only the endings, including where the reference then overlapped the next group. Phrase starts are not affected: consonants before the reference's start are kept. `tools.phrasing` lists the endings that will be cut (`cutTails`), `tools/lua/group_tails.lua` extends the references, and `tools.audio.voice_events` (`gaps`) finds cuts in an export. Reverb or an echo on the track can hide the silence from `gaps`, but the fade is still lost.
- Large edits (thousands of notes or points): have the outside tool write the data as JSON and read it with `SVMCP.readJson(path)`, instead of generating Lua source. Large results go out with `SVMCP.writeJson(path, value)`.

## Coordinates & Units

- **1-based indexing**: Lua methods (`getTrack`, `getGroupReference`, `getNote`, `getPitchControl`, `getNoteGroup`) are 1-based.
- **Time unit**: `SV.QUARTER` = `705600000` blicks (1 quarter note). Convert with `SV:quarter2Blick(q)`, `SV:blick2Quarter(b)`, or `project:getTimeAxis():getSecondsFromBlick(b)` / `getBlickFromSeconds(s)`.
- **Group-local vs. project coordinates**:
  - `Note:getOnset()`, `PitchControlPoint:getPosition()`, `PitchControlCurve:getPosition()`, and `Automation` timestamps are **group-local** blicks.
  - Project time = `localBlick + reference:getTimeOffset()`.
  - Project pitch (MIDI semitones) = `note:getPitch() + reference:getPitchOffset()` (+ `note:getDetune() / 100`).
- **PitchControlCurve points**: `getPoints()` / `setPoints(points)` use `{{timeFromAnchorBlick, pitchFromAnchorSemitone}, ...}` relative to the curve's own `getPosition()` (blicks) and `getPitch()` (semitones). Verified on a saved 2.3.1.0 fixture. Both point and curve records carry `pos`, `pitch`, `id` and `type` (`point` or `curve`). A saved curve flattens the offset pairs into `points`. Include the anchor itself when checking the edited interval.

## Creatable Types (`SV:create(typeName)`)

`Note`, `Automation`, `PitchControlPoint`, `PitchControlCurve`, `NoteGroup`, `NoteGroupReference`, `Track`, `TimeAxis`.

## Core Official API

- **`SV`**:
  - Accessors: `getProject()`, `getMainEditor()`, `getPlayback()` (only `getStatus()` and `getPlayhead()`), `getHostInfo()`
  - Analysis: `getComputedPitchForGroup(groupRef, blickStart, blickInterval, numFrames)`, `getComputedAttributesForGroup(groupRef, ...)`, `getPhonemesForGroup(groupRef)`
  - Math: `QUARTER`, `quarter2Blick(q)`, `blick2Quarter(b)`, `seconds2Blick(s, bpm)`, `blick2Seconds(b, bpm)`, `blickRoundTo(b, interval)`, `pitch2Freq(p)`, `freq2Pitch(f)`
  - Factory: `create(typeName)`
- **`Project`**: `getFileName()`, `getDuration()`, `getTimeAxis()`, `newUndoRecord()`, `getNumTracks()`, `getTrack(i)`, `addTrack(track)`, `removeTrack(i)`, `getNumNoteGroupsInLibrary()`, `getNoteGroup(i)`, `addNoteGroup(group)`, `removeNoteGroup(i)`
  - With 2.3.1.0, saving directly after detaching two group references kept their library groups. Reopening that SVP and saving another copy retained only the four referenced groups. This was observed on an isolated test, not a guarantee about every file. Check `python -X utf8 -m tools.project_diff Original.svp` (run in `tuning/`) before reopening and compare the saved files afterwards. Keep the original even when active stems match.
- **`TrackMixer`** via `Track:getMixer()` on an attached vocal, audio or mixed track. Read or write gain with `getGainDecibel()` and `setGainDecibel(db)` (2.3.1.0 clamps to −24…24 dB), pan with `getPan()` and `setPan(x)` (0 centre, negative left, positive right), mute with `isMuted()` and `setMuted(bool)`, and solo with `isSolo()` and `setSolo(bool)`. Check the whole set of solo tracks. `NoteGroupReference` mute remains read-only.
  - Spatial effects (room and reverb), EQ and compression are permanently excluded. `getFxParams` and `setFxParams` are absent even for `tools.probe`. Existing project processing is left in place. Never use an effect or preset to change a balance.
  - Stop playback, check the track by name and confirm its current state. Use one `newUndoRecord()` for the batch, read it back, save a new version and reopen. Export stems and a stereo mix to measure gain and pan. `sv_synth_changes` reads pre-mixer audio. A muted track still renders a silent stem.
- **`Track`**: `getName()`, `setName(s)`, `getDisplayOrder()`, `getMixer()`, `getDuration()`, `getNumGroups()`, `getGroupReference(i)`, `addGroupReference(ref)`, `removeGroupReference(i)`, `clone()`
  - `project:addTrack(track)` appends to the project index list. A new vocal track appears **above** the existing vocal tracks. Create them in reverse visual order to place the lead first. Read `track:getDisplayOrder()` (1-based) or `sv_project_overview` to verify. Keep using the project index for MCP calls. The host has no `setDisplayOrder` binding or insertion-index argument to `addTrack`.
  - Lua cannot open another project file; use the MCP tool `sv_open_project` (it refuses while the open project has unsaved changes unless `discardChanges=true`; its `noteCleanup` answers the host's question about many short silences or overlapping notes: `keep` by default, `clean`, or `ask`). A project the user opens in the host is loaded as with `keep`, and an MP3 they import is not converted to WAV; the host no longer asks either question.
  - Opening a Synthesizer V Studio 1 file (`version` below 180) converts it. The main group's notes end up in new groups named `<track> 1`, `<track> 2`, ... that lack the track's voice settings. Write each `lostTrackVoices[].voice` from the tool result back with `setVoice` on those groups, and call `SVMCP.setVocalModeInherited(ref, false)` where the entry has `vocalModeInherited = false`.
  - After edits, use `sv_render` with `{"action":"waitSynthesis"}` before capturing computed pitch and phoneme timing. This waits for 500 ms of zero queued jobs. Check the returned data for missing frames or uncomputed notes as well.
  - Lua cannot export audio; use the MCP tool `sv_render` (`start` with `wait=true`, or `start` and then `wait`; both wait up to `timeoutSeconds` (1-300, default 300) and return the state reached, so call `wait` again instead of polling `status`; it uses the render settings saved in the project; `start` can set the destination folder and file name with `destination` and `filename`, which stay in the project, and it refuses to replace existing files unless `overwrite=true`). For stems, pass `tracks` (track names) and optionally `mixdown` to `start`: each named track gets its own `<filename>_<track>.wav`, written from the same synthesis as the mix. The mix, tracks, `channels` (1 or 2 per stream), `sampleRate` (44100, 48000 or 96000 Hz) and `bitDepth` (16, 24 or 32) can be set for just this export. `destination` and `filename` stay in the project. Wait for `idle` before saving or changing settings. A temporary channel count remains active until the export ends. `sv_save_project` refuses a save during that interval, but a manual save in the host can capture the temporary value. This replaces muting tracks with Lua, exporting and reopening the project. The track files follow the mixer: a muted track's file is silent. Spaces in a track name become underscores in its file name, so take the paths from the `files` that `start` returns. For a quick A/B of one passage, pass `range: [startSeconds, endSeconds]` (project timeline seconds, as `TimeAxis:getSecondsFromBlick`). Export both baselines and the candidate with the same range and mixer settings. Include a lead-in for effects with memory. A range export can differ from the corresponding part of a full export, especially at the start. The file runs up to one block (24–70 ms measured) past `end`, the range is cut at the end of the content, and `start` returns the span it used in `range`. It still waits until all pending synthesis is done. To score such a file with `output/tuning-kit/score_render.py`, pass `--range START END` (the same seconds); it trims the extra block and scores only that span. For stem changes and phoneme offsets, see [phrase review](../tuning/docs/phrase-review.md).
  - Lua cannot run Voice-to-MIDI; use the MCP tool `sv_extract_notes` on an audio track (a clean vocal stem) to get the host's own note transcription as a new track. On 《无限灰》 it put 64% of notes within half a semitone of the sung pitch (8% an octave off) and its onsets follow the singing, not the grid: use it as a reference to compare against, not as finished notes.
  - Lua cannot create audio tracks; import a file with the MCP tool `sv_add_audio_track` (it appends the track). An audio track's main reference (`getGroupReference(1)`) reports `isInstrumental() == true` and `getDuration()` = the audio length in blicks; it starts at offset 0, and `setTimeOffset` moves the audio.
- **`NoteGroupReference`**: `getTarget()`, `setTarget(group)`, `isMain()`, `isInstrumental()`, `isMuted()`, `getOnset()`, `getDuration()`, `getEnd()`, `getTimeOffset()`, `setTimeOffset(b)`, `setTimeRange(onset, dur)`, `getPitchOffset()`, `setPitchOffset(semi)`, `getVoice()`, `setVoice(tbl)`, `clone()`
  - `setVoice` accepts `paramLoudness` (dB), `paramTension`, `paramBreathiness`, `paramGender`, `paramToneShift` (cents), `singers` (choir stems, saved as `choirNumStems`), `spacing` (saved as `choirSeatingSeparation`) and `vocalModeParams = {Name = {pitch=, timbre=, pronunciation=}}`. `getVoice()` returns only the keys that are set. Neither call reads or clears the file's `vocalModeInherited` flag, and a group whose flag is `true` ignores its own `vocalModeParams` (a group created by Lua starts with `true`). After writing group-level modes, call `SVMCP.setVocalModeInherited(ref, false)` in the same script, so the flag joins the script's undo step; read it with `SVMCP.getVocalModeInherited(ref)`. A group whose flag is already `false` only needs its `vocalModeParams` written. The MCP tool `sv_vocal_mode_inheritance` does the same for one group by index outside a script. The host re-sorts references after edits such as `setTimeRange` or an inheritance change, so list the track again before each such call instead of reusing indices.
  - Vocal-mode names differ per voicebank. Lua cannot list them and does not validate them: `NoteGroup:getParameter("vocalMode_<Name>")` returns a definition even for a made-up name. Take the names from the MCP tool `sv_list_singers` (`installed[].vocalModes`, the list the Voice panel shows).
  - Reading a missing mode on the **live group** can create a persisted empty lane in `library[].vocalModes`. The same applies to a rejected preview. Read mode lanes from `group:clone()`, keep the copy alive while sampling, then reacquire the original lane **after** validating the complete edit and calling `newUndoRecord()`. A [reference clone](https://resource.dreamtonics.com/scripting/NoteGroupReference.html#clone) still shares its target. The [group clone](https://resource.dreamtonics.com/scripting/NoteGroup.html#clone) has independent automation. The local `expression.lua`, `perform.lua` and `write_curve.lua` follow this rule. Verify with `sv_host_info.project.modified`, the undo cursor and the saved mode dictionaries. A comparison that ignores empty lanes can miss this change.
- **`NoteGroup`**: `getUUID()`, `getName()`, `setName(s)`, `getNumNotes()`, `getNote(i)`, `addNote(note)`, `removeNote(i)`, `getNumPitchControls()`, `getPitchControl(i)`, `addPitchControl(ctrl)`, `removePitchControl(i)`, `getParameter(typeName)`, `clone()`
- **`Note`**: `getOnset()`, `setOnset(b)`, `getDuration()`, `setDuration(b)`, `getEnd()`, `setTimeRange(onset, dur)`, `getPitch()`, `setPitch(midi)`, `getDetune()`, `setDetune(cents)`, `getLyrics()`, `setLyrics(s)`, `getPhonemes()`, `setPhonemes(s)`, `getLanguageOverride()`, `setLanguageOverride(s)`, `getMusicalType()`, `setMusicalType(s)`, `getPitchAutoMode()`, `getAttributes()`, `setAttributes(tbl)`, `getRetakes()`, `clone()`
  - `note:getRetakes()` exposes `getNumTakes()`, `generateTake(newDuration, newPitch, newTimbre)`, `setActiveTake(id)` and `deleteTake(id)`. The three inputs to `generateTake` are booleans. Save the returned ID, since a count does not identify the active take. ID 0 is the original. The inspected Lua binding exposes `getPitchAutoMode()` but no `setPitchAutoMode`.
- **`PitchControlPoint`**: `getPosition()`, `setPosition(b)`, `getPitch()`, `setPitch(semi)`
- **`PitchControlCurve`**: `getPosition()`, `setPosition(b)`, `getPitch()`, `setPitch(semi)`, `getPoints()`, `setPoints(pts)`, `getValueAt(b)`
- **`Automation`**: `getType()`, `getDefinition()`, `getInterpolationMethod()`, `get(b)`, `getLinear(b)`, `getPoints(begin, end)`, `getAllPoints()`, `add(b, v)`, `remove(b)`, `remove(begin, end)`, `removeAll()`, `simplify(begin, end, threshold)`
- **`MainEditorView`**: `getCurrentTrack()`, `getCurrentGroup()`, `getSelection()`
- **`TrackInnerSelectionState`**: `getSelectedNotes()`, `getSelectedGroups()`, `getSelectedPitchControls()`, `getSelectedPoints()`, `hasSelectedNotes()`, `selectNote(n)`, `unselectNote(n)`, `clearNotes()`, `clearAll()`
- **`TimeAxis`**: `getSecondsFromBlick(b)`, `getBlickFromSeconds(s)`, `getMeasureAt(b)`, `getAllTempoMarks()`, `getTempoMarkAt(b)`, `addTempoMark(b, bpm)`, `removeTempoMark(b)`, `getAllMeasureMarks()`, `getMeasureMarkAt(m)`, `addMeasureMark(m, num, den)`, `removeMeasureMark(m)`
  - Adding at an occupied position leaves the existing mark in place. Replace it by removing it first, even for the sole mark at zero. For example, on a fresh project:

    ```lua
    local p = SV:getProject()
    local axis = p:getTimeAxis()
    p:newUndoRecord()
    assert(axis:removeTempoMark(0))
    axis:addTempoMark(0, 121)
    return { bpm = axis:getTempoMarkAt(0).bpm, seconds = axis:getSecondsFromBlick(121 * SV.QUARTER) }
    ```

    With no later tempo changes this yields 121 BPM and 60 seconds. The same remove/add order works for `removeMeasureMark(0)` and `addMeasureMark(0, 3, 4)`. Keep both operations in one undo record.
- **Common on `ScriptableNestedObject`**: `getParent()`, `getIndexInParent()`, `getScriptData(k)`, `setScriptData(k, v)`, `hasScriptData(k)`, `removeScriptData(k)`, `getScriptDataKeys()`, `clearScriptData()`

## Standard `Automation` Parameter Names (`group:getParameter(typeName)`)

| `typeName` | Range | Units / Meaning | Default |
|---|---|---|---|
| `pitchDelta` | `-1200 .. 1200` | cents | `0` |
| `vibratoEnv` | `0 .. 2` | multiplier | `1` |
| `loudness` | `-48 .. 24` | dB | `0` |
| `tension` | `-2.0 .. 2.0` | Tense <-> Relaxed | `0` |
| `breathiness` | `-2.0 .. 2.0` | Breathy <-> Clean | `0` |
| `voicing` | `0.0 .. 1.0` | Voiced <-> Unvoiced | `1` |
| `gender` | `-2.0 .. 2.0` | Masculine <-> Feminine | `0` |
| `toneShift` | `-800 .. 800` | cents | `0` |
| `mouthOpening` | `-1.0 .. 1.0` | Mouth Opening | `0` |
| `rapIntonation` | `0.0 .. 1.0` | Rap Intonation | `0` |
| `vocalMode_<Name>` | `-150 .. 150` | Automation range reported by `getDefinition()` on 2.3.1.0. Whole-group `vocalModeParams` axes in the edit scripts still use `0 .. 150`. | `0` |

`mouthOpening`, `voicing` and `rapIntonation` exist only as curves: `ref:setVoice` accepts `paramMouthOpening`, `paramVoicing` and `paramRapIntonation` without an error and ignores them. For a constant value over a whole group, add one point at blick 0.

Read `curve:getDefinition().range` from the running host before choosing values. In 2.3.1.0 `setInterpolationMethod("Linear")` read back as `"linear"`. A second `add` at the same blick replaced the point. The [expression script](../tuning/tools/lua/expression.lua) preserves boundary values and checks every point after writing.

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

## 写回前后如何核对

1. **读。** 保存工程标识、轨名、目标组 UUID、引用偏移和计划依赖的旧值。改音符时带上组内起点、时值、歌词与音高，改曲线时带上参数名、插值方式和影响目标区间的相邻点。检查同一组还有哪些引用，改组内容会影响这些引用。
2. **算。** 在宿主外列出每项预期旧值和目标值。只保留有变化的字段，保留定位与核对依据。
3. **核对再写。** 在同一次写回的 `sv_eval` 里先收集引用并核对整批目标。任一目标不唯一、被移动、依赖值已变或会波及保护轨，就在首笔写入前停下，报告冲突并重新读取。不能边核对边改。确有改动才调用一次 `newUndoRecord()`，再写入。
4. **回读。** 客户端超时或脚本中途报错时，先确认原请求已结束，再核对同一工程的实际状态。全部达到目标就不重放；全为旧值时查明失败原因，重新核对后才重试；部分写入或出现第三种值时停止，列明差异，避免覆盖其他编辑。无法确认时保留未知状态。一步撤销不保证报错时自动回滚。

例如计划同时修改两句的张力，第二句已被手动调整，即使第一句仍符合预期也先不动。若重连后两句都已达到目标，继续核验分轨即可。
