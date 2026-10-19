---
name: sv2-native-api-parity
description: Implement and verify native C API functions in dwmapi.dll ensuring 100% behavioral parity with Synthesizer V Studio's Lua engine (data validation, observer UI refresh, and Ctrl+Z undo tracking). Use when adding or modifying SDK setters or verifying undo semantics.
---

# Native C API Parity & Undo Architecture

Use this workflow to implement or test any mutating function in `sdk/backend/live/sv_live.c` so that calling the C API produces identical behavior to executing official Lua scripts in the host GUI.

## Hard Invariant: No Raw Memory Writes

**NEVER perform raw memory writes without host notifications**:
Writing `*(int32_t*)((uintptr_t)note + 0x64) = pitch;` directly bypasses the host's internal transaction engine, fails to record undo points, skips acoustic model re-evaluation, and leaves the piano roll UI unpainted.

## 1. Verified Host Setter Pipeline

Every note mutation in Synthesizer V must execute a 4-function host pipeline on the host UI thread:

Use `host_set_value` for verified scalar thunks, or the existing
`host_note_mutate_in_group` implementation for numeric note fields. Do not
reconstruct a parent group from `note + 0x28`: that is an index-provider
interface. Resolve the parent through the note's virtual parent query and RTTI,
then reject unfinished group edits before invoking host mutation logic.

### Critical VAs
- `0x140c109b0`: `NoteGroup::prepareUndo(noteIndex)` — snapshot previous state.
- `0x140beab20`: `Note::notifyDirty()` — marks note modified, dispatches to AI inference queue.
- `0x140c104f0`: `NoteGroup::commitUndo(noteIndex, -1, 1)` — pushes action into `UndoManager`.
- `0x140d9a9f0`: `Project::newUndoRecord(project)` — sets `UndoManager::newTransaction` (`+0x88`); the next recorded action opens a new transaction.
- `0x140f48f30`: `juce::UndoManager::perform(action)` — reached via `Project::perform` (project vtable slot 7). Manager layout: `+0x50` transactions, `+0x5c` count, `+0x84` nextIndex, `+0x88` newTransaction, `+0x89` isInsideUndoRedoCall.
- `0x140f4a640` / `0x140f4a4b0`: `UndoManager::undo()` / `redo()` — take the manager pointer (`*(project + 0x38)`) directly in `rcx`, return `bool` in `al`. Call on the GUI thread (`sv_run_on_main_thread`). `0x140f48970` and `0x140f488a0` are unrelated action-set helpers: they return without effect on this object and their `al` is not a result.

## 2. Input Validation Rules

The C API must reject illegal parameters identically to the host's C++ invokers (`0x140bcb9e0`):

| Parameter | Valid Range | Return Code on Error |
|---|---|---|
| Pitch | `0.0 <= pitch <= 127.0 && !isnan(pitch)` | `SV_ERR_INVALID_ARG` (-3) |
| Onset | `onset_blick >= 0` | `SV_ERR_INVALID_ARG` (-3) |
| Duration | `duration_blick > 0` | `SV_ERR_INVALID_ARG` (-3) |
| Pan | `-1.0 <= pan <= 1.0 && !isnan(pan)` | `SV_ERR_INVALID_ARG` (-3) |
| String pointers | Non-NULL, valid UTF-8 | `SV_ERR_NULL_PTR` / `SV_ERR_INVALID_ARG` |
| Track index | `0 <= track_index < numTracks` | `SV_ERR_OUT_OF_PROJECT` (-4) |
| Note index | `0 <= note_index < numNotes` | `SV_ERR_INVALID_ARG` (-3) |

## 3. UI Refresh & Session Commit

At the end of a mutation sequence (or within `sv_session_finish`), call:
1. `env->vtable[15](env)` (slot target `0x140b852e0`): Sets `env + 0x90 = 1` and calls `observer->vtable[1](observer, env)`.
2. `Project::newUndoRecord(project)` (`0x140d9a9f0`): Anchors the undo group.
3. SDK's observer counts/deactivates the session. Neither that counter nor the undo boundary proves repaint: verify the domain's actual setter notifications and final model/history separately. See `session-foundation-v1` and the engine Lua skill; the byte-identical `0x140b82010` is not this vtable slot's target.

## 4. Verification Gate

Run commands from the repository root on a disposable, freshly deployed host.
`python -X utf8 sdk/tests/verify_parity.py` is a legacy aggregate covering exports,
note setup, validation, commits, undo/redo, voice management and UTF-8 names.
Its voice gate still sends a singer URI to `sv_set_voice`; the current API
rejects identity changes there. Use `sv_bind_singer` and the dedicated voice
suite for binding. Record the aggregate failure; do not weaken the API to pass it.
The aggregate leaves note edits behind, so restore by reloading the byte-exact
test copy through `ui.open_project` and verify readback and source hash.

Run `test_sdk_scalars_live.py` and `test_bridge_live.py` on the empty single-track
fixture; the sample's first main group is empty despite notes in extra references.
Use `test_conformance.py`, `test_sdk_voices_live.py`, `test_sdk_names_live.py` and
`test_sdk_offsets_live.py` with their documented sample prerequisites. These
runners take `--pid <exact-host-pid>`, check the DLL hash and preserve evidence.

Pitfalls when running the suites:
- A fresh host crashes if a group reference is added before its arrangement UI finishes building (fault at `0x140b59cd6`, null lane item). The legacy suite waits `HOST_WARMUP_S`; do not bypass readiness to make a test run.
- The source slot takes two inputs `(env, const char* const*)`; there is no caller `statusOut`. Errors arrive through the five-slot observer. Use `sv_session_eval` and `SvHostLuaSourceFn`; the former three-argument explanation was disproved by complete original bytes and actual C evidence.

## Layout-only refactors

Handwritten host VAs, offsets, slot indices, ABI sizes and synthetic layouts
belong in [sv_layout.h](../../../sdk/backend/live/sv_layout.h). Derive offsets
from existing structs with `offsetof`/`sizeof`; distinguish readable spans
from allocation sizes and imported pointer slots from callable VAs.
Generated `sv_thunk_tables.c` stays under its JSON/IDA generator; do not hand-edit
it. Diagnostic JSON keys and evidence comments are historical snapshots.

Preserve values and contracts, including unverified legacy behavior. The local
`.agent-tools/compare_layout_assembly.py` helper compares optimized assembly
against a Git baseline; otherwise compile both revisions with identical flags
and compare output. Follow with native regressions, build/deploy and applicable
live suites above. Assembly equality does not validate unknown host ABIs.
Record evidence in [SESSION_STATE.md](../../../docs/SESSION_STATE.md).

## Voice params (acoustic) & database binding

Official voice-panel semantics, verified static+runtime (2026-10-17):
- Acoustic layout in a group ref (official setVoice thunk `0x140bab510`):
  loudness `+0xF0`, tension `+0xF4`, breathiness `+0xF8`, gender `+0xFC`,
  toneShift `+0x100`, consonantStrength `+0x10C`, singers int `+0x170`,
  spacing `+0x18C`. NaN bit pattern `0x7FC00000` means host default.
- Undo bracket the UI voice panel uses: `0x140C10350(track, idx)` prepare
  (snapshots a 536-byte undo entry onto ref+0x210; idx 0 = inline mainRef
  at track+0x3F0) -> field writes -> `0x140C0F780(track, idx, -1, 1)` commit,
  after `Project::newUndoRecord`. Implemented as `host_set_voice_params`
  (RAII session) in sv_scalar_setters.cpp.
- PARTIAL WRITES: official setVoice applies only params present in the
  request. Use the masked `sv_*_set_voice_fields` with `SV_VOICE_F_*`; a full
  write turns NaN defaults into explicit 0.0 (bit-level observable in saved
  .svp). RPC `sv_set_voice` builds the mask from provided JSON keys.
- Identity (database) binding is NOT setVoice: it is
  `host_ref_set_database_desc 0x140C0F490(ref, desc[7], mode)` - the same
  function the official UI calls (proven by Frida capture, pair pattern
  new value with mode!=0, Ctrl+Z replays old value with mode=0).

## Reference-offset setters

For time/pitch offsets, use the shared C-callable implementation in
[sv_scalar_setters.cpp](../../../sdk/backend/live/sv_scalar_setters.cpp), not the note-specific
mutation pipeline above. The C++ module invokes the official thunks on the GUI
thread, brackets an undo record, and finishes only its own implicit session.
The scoped cleanup preserves the first error. An explicit caller session stays open.

Use [sv_layout.h](../../../sdk/backend/live/sv_layout.h) for the verified reference layout;
old writes at ref+0x20/+0x28 target unrelated state. Pitch offsets are signed int32
semitones (fractional values truncate toward zero), not doubles in host storage.
Reference index 0 is the embedded main reference, even when the extra-ref array exists.

Verification: run `python -X utf8 sdk/tests/run_native_regressions.py` from the
repository root, deploy and warm up the host, then run
`python -X utf8 sdk/tests/test_sdk_offsets_live.py --pid <exact-host-pid>`.
The live runner checks official readback, undo/redo/undo, implicit session commits,
invalid-input rejection and bounded survival. Stop on the first failure; do not
retry or modify recovery files. See artifact ledger section 18.20.
