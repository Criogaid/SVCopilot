# Bridge JSON boundary

The native `bridge.*` adapter uses strict RFC 8259 parsing and JSON serialization
from [yyjson](../sdk/third_party/yyjson/README.md). Host invocation stays in
`bridge_call_main_cb`; JSON syntax, string decoding and member lookup never call
the host. The separate legacy `sv_*` RPC parameter helpers are not migrated here.

## Contract and limits

The authoritative constants are in [bridge.c](../sdk/src/bridge.c):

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

`test_bridge_json.c` includes the production bridge and thunk value helpers,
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

Task 23 acceptance remains tied to Task 32: no validated host exception unwind
was captured, and the correction is not a claim that every historical exit is
explained. Debugger attachment is unsuitable for this host; app-local WER was
tested and cleaned up but did not produce a host dump. Recovery files were not
edited. The latest successful fixture was removed; older failed-run fixtures
were not retroactively cleared from recovery.

Live verification also exposed a previously unrecognized native boolean tag.
The shared thunk decoder now reads its low byte, and bridge/diagnostic results
serialize it as JSON true/false rather than null or an encoding error.
