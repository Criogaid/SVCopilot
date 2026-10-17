# Bridge JSON boundary

The native and mock `bridge.*` adapters share strict RFC 8259 envelope parsing
and JSON serialization from [yyjson](../sdk/third_party/yyjson/README.md).
Live host invocation stays in `bridge_call_main_cb`; the shared core never
accesses host objects. Separate legacy `sv_*` RPC helpers are not migrated here.

## Contract and limits

The authoritative wire constants are in [sv_bridge_json.h](../sdk/core/sv_bridge_json.h):

- `BRIDGE_METHOD_BYTES`: 96 bytes including NUL (95 UTF-8 bytes of method text).
- `BRIDGE_ARG_STRING_BYTES`: 256 bytes including NUL (255 UTF-8 bytes of argument text).
- `BRIDGE_RESULT_MAX_BYTES`: 2048 bytes of encoded result, excluding NUL and the
  JSON-RPC envelope. This restores Task 23's explicit limit; the unverified
  `f16993d` implementation had enlarged the buffer without fixing truncation.
- `BRIDGE_RESULT_MAX_ELEMENTS`: 512 elements in a flat host array.
- `BRIDGE_MAX_ARGS`: 8; the native invoker can impose a smaller per-call limit.
- `BRIDGE_MAX_HANDLES`: 512 slots, with 1-based positive integer IDs.

Strings are decoded before length checks. Quotes, backslashes, controls, BMP
characters and valid surrogate pairs round-trip. NUL inside a method or argument
is rejected because the host boundary accepts NUL-terminated C strings. Invalid
UTF-8, malformed JSON and unpaired surrogates are rejected, not repaired.

Arguments accept strings, finite numbers, booleans and objects containing a live
`__handle__`. Handle metadata such as `__type__` and `__epoch__` is permitted;
member lookup stays within that object. An object without a handle is rejected,
not skipped. JSON array arguments and null arguments remain unsupported.

At the internal invocation boundary, STRING arguments borrow validated UTF-8
text. `sv_thunk_invoke` constructs and releases native reference-counted Strings
on the GUI thread; borrowed buffers must never be passed directly to a native
method. Native results retain their existing representation/ownership policy.

Errors:

- `-32700`: malformed JSON.
- `-32602`: invalid method or argument representation.
- `-32004`: invalid receiver/free handle.
- `-32006`, `resultTooLarge`: result byte or element limit exceeded. No partial
  array or substituted empty array is returned.
- `-32603`: result encoding failure (including unsupported nested host arrays).

Both results and error messages use the library writer. Request IDs are read
from the parsed envelope and safely serialized, rather than copied from the
legacy dispatcher's string scanner.

## Verification

```sh
python -X utf8 sdk/tests/run_native_regressions.py
```

`test_bridge_json.c` includes the production live bridge and thunk value helpers,
replaces only host invocation/session access, and uses synthetic array storage.
It tests the wire boundary and that rejected input never reaches invocation;
it does **not** prove host ABI, UI refresh, undo or session stability.

Before the fixes, the initial suite reported 36 failed assertions against
`f16993d`. After the fixes, the suite passes, including exact-capacity Unicode,
large integral values, escaped IDs, and encoded-size boundaries.

`verify_parity.py` exercises the separate `sv_*` C API RPCs, not `bridge.*`.
The dedicated live runner is:

```sh
python -X utf8 sdk/tests/test_bridge_live.py --pid <exact-host-pid>
```

It verifies the installed DLL hash, never retries business calls, and records
requests/responses with timestamps under `captures/bridge-live-<pid>-<time>.json`.
It checks note counts before indexing and edits a detached clone. An empty
single-main-group project gets a temporary note through existing SDK RPCs; the
bridge sets and verifies its lyrics. Successful runs remove it and verify the
count. Undo history remains. Failures stop further mutations and explicitly
report whether fixture creation/cleanup was requested/verified. A fixture may
remain after failure; do not silently delete or replace recovery files.

The complete suite now passes on corrected PID 12772 (36 calls, verified fixture
cleanup and a 10-second alive observation). The unchanged-DLL baseline PID 31304
reproduced request-27 getLyrics failure and confirmed exit code C0000374.
The shared invoker now owns native String argument copies; the former borrowed
buffer representation violated the host's reference-count ABI. See artifact
ledger §§18.16–18.17 and `test_thunk_strings.c` (16 failures before, zero after).

Task23's JSON acceptance is complete. Task32 separately retains the historical
fatal-unwind gap; the correction is not a claim that every historical exit is
explained. Debugger attachment is unsuitable for this host; app-local WER was
tested and cleaned up but did not produce a host dump. Recovery files were not
edited. The latest successful fixture was removed; older failed-run fixtures
were not retroactively cleared from recovery.

Live verification also exposed a previously unrecognized native boolean tag.
The shared thunk decoder now reads its low byte, and bridge/diagnostic results
serialize it as JSON true/false rather than null or an encoding error.

## SDK track-name RPCs

The dispatcher also exposes these strict-JSON endpoints independently of `bridge.*`:

- `sv_get_track_name`, params: `{"trackIndex": 0}`.
- `sv_set_track_name`, params: `{"trackIndex": 0, "name": "Lead 🎵"}`.
- Both return `{"status": "ok", "name": "..."}` under the JSON-RPC `result`.
- `trackIndex` must be a nonnegative int32 naming an existing track. Set requires
  a string without NUL. Quotes, controls and Unicode round-trip; empty names work.
- `RPC_NAME_BYTES` in [sv_rpc_legacy.c](../sdk/backend/live/sv_rpc_legacy.c) is256
  including NUL: names accept at most255 UTF-8 bytes, never silently truncate.
- Invalid input returns -32602; absent tracks -32004; oversized existing names
  -32006; main-thread dispatch failure -32000. IDs are safely serialized.
- Successful changes are undoable through the host's normal undo/redo history.

Run `python -X utf8 sdk/tests/test_sdk_names_live.py --pid <exact-host-pid>`.
This restores the original name with undo, leaves undo history, and stops on
the first failure. The same checks are gate7 of `verify_parity.py`.

## SDK reference-offset RPCs

- `sv_set_group_ref_time_offset`, params: `{"trackIndex": 0, "refIndex": 0, "value": 705600000}`.
- `sv_set_group_ref_pitch_offset`, params: `{"trackIndex": 0, "refIndex": 0, "value": -12}`.
- Indices are nonnegative int32 and zero-based; reference 0 is the embedded main reference.
- Time accepts signed int64 blick, including negative offsets. Pitch accepts finite
  int32-range semitones and truncates fractional input toward zero, matching the host.
- Success returns `{"value": <SDK readback>}` under `result`. Invalid shapes/ranges
  return -32602; unresolved track/reference or dispatch failure return -32000 with
  the SDK error in `sdkCode`. Malformed JSON returns -32700.
- Live setters dispatch official thunks, create undo records, and finish only an
  implicitly opened session. Explicit caller sessions remain open. Mock setters
  match numeric semantics; mock reference-offset undo is not implemented here.

The [JSON adapter](../sdk/core/sv_rpc_scalar.c) owns wire validation/serialization;
the [C++ host module](../sdk/backend/live/sv_scalar_setters.cpp) owns native orchestration.
The public C signatures remain unchanged. Run the offline regression runner and
`python -X utf8 sdk/tests/test_sdk_offsets_live.py --pid <exact-host-pid>` for
official readback, undo/redo/undo and final value restoration. Undo history remains.

## SDK scalar RPCs

The same strict JSON adapter also accepts:

| Method | Required params besides `value` | Value |
|---|---|---|
| `sv_set_track_muted`, `sv_set_track_solo`, `sv_set_track_bounced` | `trackIndex` | JSON boolean |
| `sv_set_mixer_gain` | `trackIndex` | finite decibels in [-24,24] |
| `sv_set_mixer_pan` | `trackIndex` | finite number in [-1,1] |
| `sv_set_note_lyrics`, `sv_set_note_phonemes` | `trackIndex`, `refIndex`, `noteIndex` | UTF-8 string without NUL |

Indices and result/error envelopes follow the reference-offset contract above.
Text readback is copied while still on the GUI thread. The bounced flag follows
the official non-undoable setter; other listed scalars passed host undo/redo.
Run `python -X utf8 sdk/tests/test_sdk_scalars_live.py --pid <exact-host-pid>`.
It requires an empty single-track fixture, restores values, removes its note,
and checks session commits, official readback and ten-second survival.

Legacy `sv_set_mixer_params` no longer writes FX defaults for gain/pan-only calls.
Explicit `reverbMix` requests fail with -32001 until the live structured FX ABI
is bound; unknown DSP offsets are not accessed.

## Offline server and shared conformance

Run `python -X utf8 sdk/backend/mock/server.py --port 28766` after `sdk/build_sdk.bat`.
The Python standard-library HTTP adapter binds loopback only, uses a single
request thread, and loads `sdk/lib/sv_mock.dll` independently of the current
directory. Port 0 selects an available port, printed as JSON at startup.
It creates one track/main reference/note for offline tests, not a disk project.
Request bounds and timeouts are defined in [server.py](../sdk/backend/mock/server.py).

The mock supports `bridge.root`, `bridge.call`, `bridge.free`, `bridge.ping` and
`bridge.index` (`QUARTER`), plus the shared scalar RPCs and `session.status`.
[sv_mock_bridge.c](../sdk/backend/mock/sv_mock_bridge.c)'s method table is the
authoritative subset: project/track/group/note navigation, scalar readback,
note creation/setters, track names, editor selection readback and playhead.
Arrangement is null. Unknown methods, Lua execution, host UI and synthesis are
explicitly unsupported (-32601); this is not a replacement for Synthesizer V.
Free releases a handle, not its mock allocation. Reset invalidates existing
handles; the mock allocation registry owns objects until project reset.
Note lyrics/phonemes and track/group names accept at most `SV_MOCK_TEXT_BYTES - 1`
UTF-8 bytes (currently 255; [sv_mock.h](../sdk/include/sv_mock.h)); their setters
reject invalid UTF-8/overflow without mutation. Other mock fields retain their
existing limits. This bounded storage is not a general live SDK string limit.

`sdk/build_sdk.bat` runs the native reset/text regression and socket tests,
including [test_conformance.py](../sdk/tests/test_conformance.py) on the mock.
Run the same checks on the deployed live adapter with:

```sh
python -X utf8 sdk/tests/test_conformance.py --pid <exact-host-pid>
```

The shared suite inventories actual track/reference/note counts, selects an
existing note, exercises all nine scalar RPCs, compares official readback,
rejects invalid input, restores values and frees handles. Prefer the repository
Sample Project fixture; it is never patched or saved. Failure stops immediately
with the request evidence retained, so cleanup is claimed only on success.
Live reports include PID, installed/local DLL hash equality and ten-second
survival. Undo, FX, synthesis and UI repaint equivalence are **not** inferred
from this shared subset. Live-only undo tests remain separate.
