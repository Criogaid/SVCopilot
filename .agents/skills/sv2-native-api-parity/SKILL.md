---
name: sv2-native-api-parity
description: Implement and verify native C API functions in dwmapi.dll ensuring 100% behavioral parity with Synthesizer V Studio's Lua engine (data validation, observer UI refresh, and Ctrl+Z undo tracking). Use when adding or modifying SDK setters or verifying undo semantics.
---

# Native C API Parity & Undo Architecture

Use this workflow to implement or test any mutating function in `sdk/src/sv_live.c` so that calling the C API produces identical behavior to executing official Lua scripts in the host GUI.

## Hard Invariant: No Raw Memory Writes

**NEVER perform raw memory writes without host notifications**:
Writing `*(int32_t*)((uintptr_t)note + 0x64) = pitch;` directly bypasses the host's internal transaction engine, fails to record undo points, skips acoustic model re-evaluation, and leaves the piano roll UI unpainted.

## 1. Verified Host Setter Pipeline

Every note mutation in Synthesizer V must execute a 4-function host pipeline on the host UI thread:

```c
static void host_note_mutate_with_undo(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg) {
    if (!note || !is_valid_ptr(note)) return;
    void* parentGroup = *(void**)((uintptr_t)note + 0x28);
    if (parentGroup && is_valid_ptr(parentGroup)) {
        int count = *(int32_t*)((uintptr_t)parentGroup + 0x94);
        uintptr_t* arr = *(uintptr_t**)((uintptr_t)parentGroup + 0x88);
        if (arr && count > 0 && count < 100000 && is_valid_ptr(arr)) {
            int idx = -1;
            for (int i = 0; i < count; i++) {
                if (arr[i] == (uintptr_t)note) { idx = i; break; }
            }
            if (idx >= 0) {
                // 1. Prepare Undo Transaction
                ((void(*)(void*, int))0x140c109b0ULL)(parentGroup, idx);
                
                // 2. Perform Memory Field Mutation
                mutate_fn(note, arg);
                
                // 3. Mark Note Dirty & Notify Model Observers
                ((void(*)(void*))0x140beab20ULL)(note);
                
                // 4. Commit Undo Entry to Project UndoManager
                ((void(*)(void*, int, int, uint8_t))0x140c104f0ULL)(parentGroup, idx, -1, 1);
                return;
            }
        }
    }
    mutate_fn(note, arg);
    ((void(*)(void*))0x140beab20ULL)(note);
}
```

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
| String pointers | NULL safe (auto-coerced to `""`) | Coerced to empty string |
| Track index | `0 <= track_index < numTracks` | `SV_ERR_OUT_OF_PROJECT` (-4) |
| Note index | `0 <= note_index < numNotes` | `SV_ERR_INVALID_ARG` (-3) |

## 3. UI Refresh & Session Commit

At the end of a mutation sequence (or within `sv_session_finish`), call:
1. `env->vtable[15](env)` (`0x140b82010`): Sets `env + 0x90 = 1` and calls `observer->vtable[1]()`.
2. `Project::newUndoRecord(project)` (`0x140d9a9f0`): Anchors the undo group.
3. This triggers JUCE window repainting and real-time piano roll updates.

## 4. Verification Gate

Run the automated regression test suite on the live host:
```bash
python -X utf8 sdk/tests/verify_parity.py
```

All 6 test gates must pass:
1. `[TEST 1]` C ABI Symbol Export Verification (138 exports in `dwmapi.dll`)
2. `[TEST 2]` Host Note Population Setup
3. `[TEST 3]` Data Validation Verification (rejection of -5, 130, and out-of-bounds index)
4. `[TEST 4]` UI Refresh & Session Commit Verification (`commits` incremented)
5. `[TEST 5]` Undo History Tracking Verification (`UndoManager` active)
6. `[TEST 6]` Native Voice Database & Singer Management

Pitfalls when running the suite:
- A fresh host crashes if a group reference is added before its arrangement UI finishes building (fault at `0x140b59cd6`, null lane item). The suite waits `HOST_WARMUP_S` after process start; observed failing under 10 s and passing from 15 s.
- The engine env's `run` slot takes three arguments `(env, srcPtr, statusOut)`. Omitting `statusOut` leaves `r8` undefined.

## Reference-offset setters

For time/pitch offsets, use the shared C-callable implementation in
[sv_ref_offsets.cpp](../../../sdk/src/sv_ref_offsets.cpp), not the note-specific
mutation pipeline above. The C++ module invokes the official thunks on the GUI
thread, brackets an undo record, and finishes only its own implicit session.
The scoped cleanup preserves the first error. An explicit caller session stays open.

Use [sv_layout.h](../../../sdk/src/sv_layout.h) for the verified reference layout;
old writes at ref+0x20/+0x28 target unrelated state. Pitch offsets are signed int32
semitones (fractional values truncate toward zero), not doubles in host storage.
Reference index 0 is the embedded main reference, even when the extra-ref array exists.

Verification: run `python -X utf8 sdk/tests/run_native_regressions.py` from the
repository root, deploy and warm up the host, then run
`python -X utf8 sdk/tests/test_sdk_offsets_live.py --pid <exact-host-pid>`.
The live runner checks official readback, undo/redo/undo, implicit session commits,
invalid-input rejection and bounded survival. Stop on the first failure; do not
retry or modify recovery files. See artifact ledger section 18.20.
