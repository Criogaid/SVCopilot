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

Task 23 is **not accepted** yet: real quotes/backslashes, Chinese, surrogate-pair
emoji and control characters round-tripped, but a later run on PID 81964 lost
the connection at `getLyrics` after a successful emoji setter. The VEH delta
reported heap corruption (`C0000374`), and the PID subsequently disappeared.
See artifact ledger §18.15. The initial report's immediate alive=true check
preceded termination; the runner now retains the process handle for a bounded
post-failure observation, verified with mocked WinAPI in
`test_bridge_live_harness.py`. No subsequent live rerun is claimed.

Live verification also exposed a previously unrecognized native boolean tag.
The shared thunk decoder now reads its low byte, and bridge/diagnostic results
serialize it as JSON true/false rather than null or an encoding error.
