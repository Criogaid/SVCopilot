---
name: sv2-re-transaction-pipeline
description: Reverse-engineer and implement host mutation pipelines with full undo transactions, dirty marking, and UI refresh parity in Synthesizer V. Use when upgrading raw memory mutations to legitimate host C++ function calls that support Ctrl+Z.
---

# Host Mutation Pipeline & Undo Transaction Methodology

Recover the selected method's validation, ownership, transaction and notification
chain from the authoritative IDA database and original PE. Then implement through
its existing SDK owner. A familiar prepare/commit name or readable parent pointer
does not establish the correct domain or calling convention.

Use the native WinAPI diagnostic transport on an exactly owned disposable test
host. Read the lifecycle skill before a live run. Historical Frida, raw socket,
input simulation and raw model-write recipes are not runnable workflows here.

## Select the transaction owner

For Note scalars, use the public C setter and the shared GUI implementation in
[sv_scalar_setters.cpp](../../../sdk/backend/live/sv_scalar_setters.cpp). It resolves
the typed parent, validates pending state, begins/wires only when needed, and opens
the history boundary before invoking the official setter closure. The official
Note closure performs its prepare/notify/commit. Do not add a second bracket or
write the model field yourself. Note+28h holds a borrowed ParentObject/index-provider
interface. The virtual parent query returns that interface; use RTTI to obtain
the raw owning Group. See the build131585 library-parent evidence in `sv_layout.h`.

The Note bracket has two inputs for prepare `(Group*, int32 note_index)`.
Commit takes `(Group*, int32 note_index, int32 target_index, uint8 record)` and
returns the resulting sorted `int32` index. Existing pending diagnostics use
target `-1`, record `1` and ignore that return; it is not a success or history
status. Prepare has no result contract. Direct diagnostic brackets require their
verified valid index and cleanup path; do not add them around public C setters.

For PitchControlPoint/Curve, the verified build131585 transaction is distinct:

- `SV_VA_CONTROL_UNDO_PREPARE`: `(Group*, int32 index, uint8 flush_deferred)`.
  Creates an owned complete Control clone at `+58h` and increments Group child
  snapshots `+2C4h`. It is not the Note prepare at C109B0.
- `SV_VA_CONTROL_UNDO_COMMIT`: `(Group*, int32 index, int32 target, uint8 record)`
  returns the resulting index, releases the snapshot, reorders, notifies and
  records the action. It is not the Note commit at C104F0.
- Ordinary Control setters reject Group Note-pending `+2C0h`, then use the
  Control bracket. `+2C9h` is set during commit; it is not a has-pending flag.
- Control pitch stores float32 and accepts the verified finite negative/high
  values; do not apply Note's pitch rules. Position changes may reorder the
  collection, so re-resolve by returned index or verified identity.

The runtime constants, signatures and evidence limits belong in
[sv_layout.h](../../../sdk/backend/live/sv_layout.h). The factory/add/remove,
setter, pending and finite translation workflows are in the existing
`probe_pitch_control_*.py` / `probe_control_*.py` tools. Read the selected tool's
request schema and maintained native helper before execution. Source evolution
and retained actual C/history evidence are checked by
[revalidate_pitch_control_current.py](../../../tools/revalidate_pitch_control_current.py).

Reference offsets, voice/database bindings, FX, Automation and Playback have
separate owners. Follow their verified closure and session rules; do not choose
Note or Control brackets merely because the target lives in a group. Officially
non-undoable operations must not acquire invented history behavior.

## Ownership and refusal

Factory results own wrappers; a detached managed model can die when its last
native owner is released. Collection attachment transfers model ownership through
the host core. Release the wrapper through the verified native Var cleanup,
never by deleting the raw model. Do not read removed or undone child pointers;
re-resolve the current collection after history operations.

Keep String/array argument owners alive through synchronous GUI execution.
Curve.setPoints clears before per-element validation, so a caught malformed-input
error does not imply atomic rejection or rollback. The native setter-input owner
builds verified pairs and releases them after the call; do not pass arbitrary
borrowed array shells to a copying input path.

Direct closure calls go through `sv_thunk_invoke`. Its two real Lua C frames and
host pcall support InvocationError formatting and recovery. This does not make
invalid/stale pointers, SEH, allocation failure, async or yield safe. Use the
engine Lua skill for source evaluation and its different failed-coroutine cleanup.

## Complete and verify

Finish only an implicitly owned SDK session; retain an explicit caller's session.
The SDK finish observer counts/deactivates. It does not by itself prove paint,
audio, model notifications or undo. Do not call newUndoRecord after finish as a
universal notification or history anchor: the current shared mutation owner opens
its boundary before the official setter, and the next action consumes it.

Use a byte-exact sample-project copy loaded through the verified internal method.
Verify a representative write/readback, the static analysis's key refusal branch,
official undo/redo where supported, wrapper/argument cleanup and complete final
model/history restoration. Keep old failures and scope limits. Reuse unchanged
compiled paths after checking their source, ABI and producer identity; do not
repeat the same host matrix to increase coverage numbers. Native undo/redo uses
the GUI-dispatched public C APIs, never synthesized Ctrl+Z.

The Control evidence covers default Point/Curve factories and collection history,
five setters, Note/Control pending distinctions and two finite translations from
a common snapshot. It does not certify arbitrary affine matrices, deferred
nonempty collections, nested edits, per-destructor traces, all observer callbacks
or audible rendering. See [C ABI revalidation](../../../docs/C_ABI_REVALIDATION.md)
and [current progress](../../../docs/PROGRESS.md) before extending that scope.
