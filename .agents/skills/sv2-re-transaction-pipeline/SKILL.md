---
name: sv2-re-transaction-pipeline
description: Reverse-engineer and implement host mutation pipelines with full undo transactions, dirty marking, and UI refresh parity in Synthesizer V. Use when upgrading raw memory mutations to legitimate host C++ function calls that support Ctrl+Z.
---

# Host Mutation Pipeline & Undo Transaction Methodology

Use this methodology when replacing raw memory field writes with legitimate, host-native function calls to ensure data validation, acoustic inference re-evaluation, UI view repainting, and `Ctrl+Z` undoability.

## 1. The 6-Phase Host Mutation Protocol

Any state change in Synthesizer V Studio 2 Pro (pitch, onset, duration, lyrics, voice assignments, mixer parameters) must participate in the host's 6-phase transaction protocol:

```text
1. Pre-Check & Validation  ──> Reject invalid bounds before modifying state
2. Undo Preparation        ──> 0x140c109b0: Snapshots old values
3. Memory Field Mutation   ──> Updates field (scalar, string, or descriptor)
4. Observer Notification   ──> 0x140beab20: Dispatches change to AI model queue
5. Undo Commit             ──> 0x140c104f0: Pushes undo entry to UndoManager
6. History Checkpoint      ──> 0x140d9a9f0: Project::newUndoRecord anchors step
```

## 2. Reconstructing Function Call Parameters

When analyzing a setter thunk (e.g. from `captures/invoker-marshalling-full.json`):
1. **Locate `prepareUndo`**:
   Search for calls to `0x140c109b0`. It takes `(container_object, item_index)`.
2. **Locate `notifyDirty`**:
   Search for calls to `0x140beab20`. It takes `(modified_item)` and dispatches via `0x140d9b120` to registered listeners.
3. **Locate `commitUndo`**:
   Search for calls to `0x140c104f0`. It takes `(container_object, item_index, -1, 1)`.
4. **Locate `newUndoRecord`**:
   Search for virtual call `[project + 0x00] -> vtable[8]` (`+0x40`) or static `0x140d9a9f0`.

## 3. Safe Container Index Search Pattern

To avoid brittle virtual `indexOf` calls that risk unwrapping crashes on raw objects, search the container's verified array in pure C:

```c
int idx = -1;
int count = *(int32_t*)((uintptr_t)parentGroup + SV_GROUP_FIELD_NOTE_COUNT); // +0x94
uintptr_t* arr = *(uintptr_t**)((uintptr_t)parentGroup + SV_GROUP_FIELD_NOTE_ARRAY); // +0x88

if (arr && count > 0 && count < 100000 && is_valid_ptr(arr)) {
    for (int i = 0; i < count; i++) {
        if (arr[i] == (uintptr_t)item) {
            idx = i;
            break;
        }
    }
}
```

## 4. UI Repaint & Session Commit Synchronization

After the transaction is committed:
- Invoke the session finish routine (`0x140b82010` / `env->vtable[15]`):
  * Sets `env + 0x90 = 1` (session dirty flag).
  * Calls `observer->vtable[1](observer, env)` which schedules the asynchronous JUCE window invalidate.
- Call `0x140d9a9f0(project)` to guarantee the undo history entry is anchored.

## 5. Verification Matrix
- **Data Validation Test**: Pass negative and out-of-bounds parameters; verify the API returns `-32602` (`SV_ERR_INVALID_ARG`) and the host state remains untouched.
- **Forward Mutation Test**: Pass a valid parameter; verify the field updates and read-back confirms the new value.
- **UI Refresh Test**: Verify `commits` counter in `session.status` increments and observer callback fires.
- **Ctrl+Z Rollback Test**: Trigger host undo via `Ctrl+Z` input or command invocation; re-read memory and verify the value reverts to the pre-mutation baseline.
