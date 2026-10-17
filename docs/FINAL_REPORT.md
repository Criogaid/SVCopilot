# Final report — Tasks 25–32

State at closure: all planned tasks completed or closed with recorded evidence.
Host binary: Synthesizer V Studio 2 Pro 2.2.1 build 131585. Constraints held
throughout: no mouse/keyboard takeover, no debugger attach, no Frida, no blind
baseline replay, no recovery-file edits, no disk patching of the fixture; public
C ABI/RPC contracts and the MinGW toolchain unchanged.

## Completed and verified

| Milestone | Commit | Evidence |
|---|---|---|
| 26/27 scalar transactions + pointer hardening | `63ac02c` | ledger §18.21, `sdk-*-live-6184/77336` |
| 28 SDK layer split + RE-free gate | `080ef06` | ledger §18.22, PID45868 runs |
| Workflow: input simulation banned, durable RE notes | `4176e06` | AGENTS.md |
| 29/30 mock bridge + offline server + shared conformance | `ca0ea76` | `mock-shared-sdk-final.log`, `conformance-live-34596-*` |
| 7 native project open (`ui.open_project`) | `1ed2948` | `conformance-live-79436-*` |
| 25 real voice descriptors (readback + undoable bind) | `7b90eac` | `sdk-voices-live-45180-*` |
| 32 C0000374 evidence closure | `83ad440` | ledger §18.23 |

Key verified facts (also saved as durable IDA annotations in
`captures/synthv-unpacked-fixed.exe.i64`):

- Project open: `0x140A84EB0(document, owned path String)` loads synchronously
  on the GUI thread; the document object persists across project replacement
  (`0x140A856F0` installs into the same object, so the +0x2718 anchor stays
  valid). The adapter ends implicit sessions and warms the dispatch first.
- Voice identity: seven Strings at `ref+0x80` in `.svp` `mainRef.database`
  order; resolver `0x140C13070`, undoable setter `0x140C0F490` (consumes all
  seven caller refs). getVoice/setVoice thunks are acoustic parameters only.
- The title asterisk / open-confirm predicate is `0x140A8B9B0` plus the
  doc+10096 track check (`0x140DA96A0`).
- Live verification cadence: every live run pins the exact PID, requires the
  deployed DLL hash to equal the tested build, restores values, and observes
  ten-second survival with empty VEH deltas; the sample `.svp` hash is checked
  unchanged around every suite.

## Closed with evidenced blockers

- **Task32 fatal unwind**: the historical C0000374 exit and its verified fix
  stand; a validated fatal stack is unobtainable under the standing constraints.
  External actions that would close it on recurrence are recorded in
  ledger §18.23 (permanent LocalDumps registration or explicit attach
  authorization). No further blind replay.
- **Machine-wide installed-voicebank enumeration** (`0x140D7CA30` owner ABI):
  static facts recorded; runtime ABI unverified, so binding is deliberately
  limited to donors already present in the open project. `sv_singers_scan_installed`
  remains a documented placeholder, never presented as installed reality.

## Where things run

- Build: `sdk/build_sdk.bat` then `adapter/build.bat`; deploy + restart per
  `.agents/skills/sv2-adapter-lifecycle`.
- Offline: `python -X utf8 sdk/tests/run_native_regressions.py`;
  offline server: `python -X utf8 sdk/backend/mock/server.py --port 0`.
- Live (fresh host): `tools/host_ctl.py start` → `waitrpc` → RPC
  `ui.open_project` → `test_conformance.py --pid <pid>` →
  `test_sdk_voices_live.py --pid <pid>` (plus the earlier
  `test_sdk_scalars/names/offsets_live.py` suites).

Session-by-session state lives in `docs/SESSION_STATE.md`; per-artifact trust
levels in `docs/ARTIFACT_VERIFICATION.md`.
