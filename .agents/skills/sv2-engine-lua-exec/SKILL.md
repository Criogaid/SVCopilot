---
name: sv2-engine-lua-exec
description: Execute Lua scripts and snippets inside Synthesizer V Studio 2 Pro's native engine lua_State, construct transient IScriptEnvironment sessions, and avoid memory-corruption pitfalls. Use when running Lua automation or debugging engine-native script behavior.
---

# Engine-native Lua execution through the C SDK

Use the exported `sv_session_eval` API in the host process. It synchronously
dispatches the entire lifecycle/source call to GUI, borrows the caller's
NUL-terminated UTF-8 without truncation, and reports script errors through the
SDK observer. The wire endpoint `session.eval` remains disabled; do not assume
that an exported C function is also an enabled RPC operation.

Read `docs/PROGRESS.md`, `docs/SESSION_STATE.md`, `sdk/include/sv_sdk.h` and the
lifecycle skill before a live run. Use an exactly owned PID/creation FILETIME,
the deployed DLL hash, and a byte-identical sample-project copy loaded through
`ui.open_project`. RPC availability and process age alone do not establish model
or arrangement readiness. Never use input simulation or the historical Frida
probe as a fallback.

## Session ownership

- A cold eval creates an SDK environment and wires its document slot. Explicit
  `sv_session_begin` is idempotent. `sv_session_wire` requires an environment.
- Successful eval leaves the session active unless source called `SV:finish()`.
  A caller that owns the session finishes/ends it; nested callers preserve the
  enclosing caller's bracket. `finish` retains the environment; `end` disposes it.
- NULL, empty or invalid UTF-8 source returns `SV_ERR_INVALID_ARG` before native
  execution. Keep valid source alive throughout synchronous dispatch.
- Compile/runtime/invocation errors return `SV_ERR_INTERNAL`. After source
  returns, SDK discards the failed environment without a finish callback. The
  next eval reconstructs it. Errors do not roll back preceding model writes.
- C factory objects retained by SDK survive `finish` and are released at
  environment discard unless transferred into their host parent. Do not retain
  their raw pointers across `end`, error disposal or project replacement.

For an isolated **read-only** call, require an initially absent environment and
exclusive lifecycle ownership. Within that precondition, the in-process C flow is:

```c
sv_error_t result = sv_session_eval("return 7");
if (result == SV_OK && sv_session_is_active())
    result = sv_session_finish();
sv_error_t cleanup = sv_session_end();
if (result == SV_OK) result = cleanup;
```

This API returns a status, not Lua return values. Prefer assertions against
independent fixture expectations for diagnostics. If a caller needs structured
results, design an explicit result channel; no global output file is implied.
For model writes, first verify that domain's setter, validation, transaction and
notification path. A successful read-only source call proves none of those.

Host method closures can be callable `userdata`. Do not require
`type(object.method) == "function"` in an oracle: check member existence and
then exercise the intended call against an independent expected value. The
build131585 nested-bindings run demonstrated this with Mixer/RetakeList indices;
the original failed type assertion and corrected native result are retained in
`captures/revalidation-20261020/nested-bindings`.

## Verified native ABI and rejected assumptions

Build131585 evidence is in `captures/revalidation-20261018/session-foundation-v1`
and `captures/revalidation-20261019/session-current`:

- Lua environment allocation is 0xB8; constructor B85860 returns self. Base
  constructor BD11E0 initializes observer `+0x78` to NULL. The old claim of an
  uninitialized observer was disproved; SDK installs its borrowed five-slot
  observer after construction.
- Source vtable slot9 is `void(env*, const char* const*)`, **two inputs**. Its
  native helper overwrites R8 with private result-count storage; there is no
  caller `statusOut`. Use `SvHostLuaSourceFn` in `sv_layout.h`, not the old
  three-argument example or its unsupported intermittent-crash explanation.
- Observer slots1/3/2/4 are finish/compile/runtime/invocation. Message, error and
  location arguments remain borrowed/opaque. Callback return values are unused.
- Finish slot15 targets B852E0, sets environment `+0x90`, then calls observer
  slot1. SDK's observer increments bookkeeping and deactivates; this is not proof
  of universal repaint, model changes or undo. B82010 has identical bytes but is
  not this vtable slot's target.
- Source-execution runtime errors can leave a dead coroutine. Resetting Lua stack top does not
  repair its status/call frame. Dispose after source returns, as the official
  runner does; do not reuse the failed Lua state.

Private direct method closures use `sv_thunk_invoke`, which establishes two
real Lua C callback frames and enters the host's protected call. This is needed
because the host's `InvocationError` formatter reads the preceding non-base Lua
frame before it throws. A raw protected callback alone supplies no such frame.
The protected path restores the failed call and drops its error object; a caught
rejection returns `SV_ERR_INTERNAL` and preserves the enclosing SDK session.
Argument copies and any recognized partial result retain their existing owners.
Build131585 evidence is `thunk-errors-static/ida-api-v2` and
`thunk-errors/live-v1`: wrong self, invalid int/String indices, subsequent normal
Curve reads, actual C Note writes/deletion/history and full recovery. This does
not replace typed validation, roll back preceding writes, or protect arbitrary
stale pointers, SEH faults, allocation failure, async or yield.

Runtime definitions belong in `sv_layout.h`; the live implementation owner is
`sdk/backend/live/sv_cores.c`. Do not reconstruct an alternate environment with
raw field writes or invented native signatures.

## Verification and stopping point

The retained actual worker-C lifecycle/eval sequence covers cold construction,
document wiring, nested begin, source retention, compile/runtime/invocation
errors and recovery, long UTF-8 source, explicit Lua finish and invalid inputs.
`verify_session_abi_evidence.py --historical --artifact <retained-dll> --out <new-captures-dir>`
replays those raw records after comparing current consumers and used ABI. It
does not attach to the host. See `docs/C_ABI_REVALIDATION.md` for exact provenance.
The old `probe_session_lifecycle.py` uses Frida; retained records may be reviewed,
but do not run that probe under this workspace's current constraints.

Scope is serialized synchronous read/error/finish with an empty retained C
factory list. Async/yield/modal scripting, arbitrary stale/concurrent objects,
audible output and universal observer/undo behavior remain separate questions.
For new live uncertainty, extend the existing native WinAPI diagnostic transport,
record exact process/ABI identity and terminal completion, then independently
verify outputs and restoration. Do not repeat already verified script cases
solely to increase coverage.

## Fixed native event collectors

The live JSON bridge now provides `bridge.callback.create/poll`; normal opaque
handles carry its real native Lua function into arguments such as setTimeout.
Use the documented bounded collector, not arbitrary-source RPC or a borrowed
C callback target. `expanded-capabilities/bridge-live-v4` and `bridge-replay-v1`
verify timer/mixed args/overflow, C undo-boundary preservation, finish expiration
and GUI-scheduled pending timer followed by actual C end. This does not verify
modal UI, callback return logic, yield, cancellation or every async host method.
See `docs/BRIDGE_JSON.md` for the wire contract.

For private owned-value evaluation, env.slot10 B855A0 relatively pops its results.
B839D0's function branch already consumes top through registryRef E562D0. The
initial bridge underflowed the stack and the next timer produced `cannot resume
dead coroutine` (`callback-diagnostics-v2`). `host_eval_value_gui` now saves top
with the verified Lua API and restores the original absolute top only after
successful status0 evaluation. Failed coroutines still require disposal after
return. Do not replace this with raw state writes or treat top restoration as
error recovery. The earlier math-library hypothesis was disproved by the native
error/complete function chain and is not a library-availability conclusion.
