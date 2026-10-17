---
name: sv2-re-fault-localization
description: Diagnose Synthesizer V host termination or native exceptions using WinAPI VEH observations, process exit evidence, and validated unwinding. Use when a native call fails or the host disappears; do not infer a crash from a connection error alone.
---

# Native host fault localization

Use native C/C++ and WinAPI only. Frida is prohibited in this workspace.
A request to review code does not authorize restarting the host, deploying a DLL,
modifying recovery data, or deliberately causing an exception in the host.

## Establish the failure

- Record the exact PID, executable path, adapter build identity, timestamp, and
  the first failing request with its arguments and response/transport exception.
- Confirm process exit using that PID's process handle and exit code. A TCP
  timeout, first-chance VEH entry, or a process-name query is not proof of death.
- Use `session.status` for readiness. `sv_ping` is not a valid operation.
  A readiness probe does not establish document/arrangement readiness.
- Preserve the first failure before any retries. Do not blame recovery files,
  autosave, engine maturity, or polling without a controlled comparison.
- Traverse project/track/group in bounded steps. Query `getNumNotes()` before
  calling `getNote(index)`; use the API's documented index convention.

## VEH observations

The owner is [adapter/src/main.c](../../../adapter/src/main.c), `SvCrashVeh`.
It records selected exception codes to
`%LOCALAPPDATA%\SVCopilot\runtime\crash.log` and always returns
`EXCEPTION_CONTINUE_SEARCH`.

- Each invocation has its own bounded stack buffer. A shared static buffer is
  unsafe even when each exception code has its own latch.
- Each code is claimed atomically. Successful writes suppress subsequent
  observations of that code; failed/short writes emit a debugger fallback and
  rearm the latch. This is not an exhaustive exception history.
- The local log is opened for append with read/write sharing. Each record uses
  one synchronous `WriteFile`, with byte-count and close-result checks.
  Do not split a record across independently interleavable append operations.
- The path and record lengths are bounded. No explicit heap/CRT allocation,
  sleep/retry loop, or application mutex is used in the handler. WinAPI I/O can
  still block; this is not a hard wall-clock or disk-durability guarantee.
- `VirtualQuery` excludes guard/no-access pages; `ReadProcessMemory` avoids a
  second direct-dereference exception if protection changes during inspection.
- Record PID, TID, RIP and `utc_filetime` (hex Windows FILETIME). `stack_candidate`
  lines are address matches from a bounded stack scan, **not unwound frames**.
- `handler_frame` comes from Windows CaptureStackBackTrace on the actual VEH call
  stack, including exception-dispatch frames. Original RSP/RCX/RDX are separate.
  Validate host return sites against call instructions before naming functions.
  Startup C++ unwinds were verified in both77260 and69536; neither establishes
  a fatal stack. See artifact ledger18.18.

Useful exception classes include `0xC0000005` (access violation) and
`0xE06D7363` (MSVC C++ throw). The latter can be benign first-chance activity.
VEH may not observe every fail-fast path; absence of a record proves nothing.

## Capture routes verified in this workspace

- Do not attach a debugger to the host as a routine replay step. In the controlled
  PID 68184 attempt, DebugActiveProcess was followed by exit 0xDEADC0DE before the
  attach breakpoint and before any business RPC. Isolated debugger tests passed;
  that does not establish compatibility with this host.
- User-authorized `gsudo --direct pwsh.exe` can configure app-local WER when the
  agent's normal process lacks HKLM access. The local `wer_scope.ps1` helper
  refuses existing settings, creates only a named application's LocalDumps key,
  checks readback, and removes only its own matching settings after the experiment.
- WER captured a full dump for the disposable exception target after removing
  SEM_NOGPFAULTERRORBOX. It did not capture the real PID 31304 failure. Do not
  infer the host uses that flag; its missing dump remains unexplained.
- Keep synthetic/native-host evidence separate. The isolated string-ownership
  regression plus a same-sequence live before/after comparison proves the fixed
  argument-boundary behavior, not a validated exception unwind or all past causes.
- Evidence and tool invocations: artifact ledger §§18.16–18.17 and the local
  `.agent-tools/AGENTS.md` index. Never modify recovery files to simplify a replay.

## Validate a call chain before naming a cause

Acquire a native dump or use an exception CONTEXT with the platform unwind
metadata. Validate frames before translating them to function names. A raw
address that happens to fall inside the executable is only a candidate.

Open the authoritative IDA database when using IDA; "no open database" is a
blocker, not permission to name functions from memory. For bounded disassembly,
use [tools/disas_function.py](../../../tools/disas_function.py) against
`captures/synthv-unpacked-fixed.exe`; never use the packed on-disk executable.

For a null-base fault, inspect the faulting instruction and caller's argument
setup. Test thread affinity and bounds before introducing timing delays.
Historical startup timing observations are not a general readiness guarantee.

## Offline regression before deployment

Run from the repository root:

```sh
python -X utf8 sdk/tests/run_native_regressions.py
```

[adapter/tests/test_crash_log.c](../../../adapter/tests/test_crash_log.c) compiles
the actual handler in isolation. Synthetic contexts and WinAPI events force a
C++ observation and an AV observation to overlap; filesystem writes stay in a
disposable directory. Additional checks cover open/write/short-write failures,
retry rearming, null/guarded stack addresses, complete records and unchanged
`EXCEPTION_CONTINUE_SEARCH` results. This test does not raise host exceptions.

Normal use: correlate a real failure with native process/exception evidence.
Edge case: logging fails; preserve debugger output and retry eligibility rather
than treating a consumed latch as proof that a record was persisted.
For JSON-only defects, use [the bridge boundary tests](../../../docs/BRIDGE_JSON.md)
instead of launching a crash investigation.

Stop when the requested defect is reproduced and the correction verified, or
when a specific missing dump/unwind/authorization blocks further attribution.
Record verified conclusions and limits in
[the artifact ledger](../../../docs/ARTIFACT_VERIFICATION.md), not speculation.
