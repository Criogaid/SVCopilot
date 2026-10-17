# Session state — C++20 scalar transactions and pointer boundaries

## Objective and constraints

Complete Tasks25–32 without pausing at milestone commits. Preserve the public C ABI,
RPC contracts and MinGW toolchain. Private touched host modules use C++20; existing
C modules remain C. No Frida, debugger attach, recovery-file edits or blind baseline
replays. Do not report unexecuted checks or success-only voice tests as parity.
The user explicitly prohibits mouse/keyboard takeover: no SendInput, simulated
clicks/keystrokes, foreground-window manipulation or UI automation fallback.
Project loading must use a verified native method on the GUI thread.

## Verified checkpoint

- Previous milestones: string ownership `e06d34e`, validated non-attach startup
  VEH stack capture `1324108`, native UTF-8 name transactions `f97ba94`, reference
  offset transactions and mixed C/C++ ABI `ffaa645`.
- Tasks26/27 were committed as `63ac02c`. Mixer mute/solo/gain/pan, bounced, and note
  lyrics/phonemes to the same GUI-thread thunk transaction owner. Mixer is embedded
  at track+0x50; note strings are +0x48/+0x50. Old raw writes targeted other state.
- Official `Track.setBounced` notifies observers but creates no undo action. SDK
  preserves that behavior; it must not be described as undoable. Other scalar
  setters passed change/undo/redo/undo with official readback and session commits.
- Unverified legacy DSP offsets were removed. Live structured FX get/set explicitly
  return `SV_ERR_UNSUPPORTED`; the mock simulation is not evidence of host support.
- Pointer guards now use VirtualQuery for complete readable spans and require
  object vtables in the host image. No cache. This does not prove type, ownership
  or protection against concurrent deletion. Known thunk tags are classified by
  value without dereferencing their addresses.
- SDK/mock/native/guard tests and adapter build pass. PID6184 passed98 scalar,
  39 name,61 offset and36 bridge requests. Values restored, note fixtures removed,
  ten-second survival per suite; all VEH deltas empty. Evidence prefixes under
  `captures/`: `sdk-scalars-live-6184`, `sdk-names-live-6184`,
  `sdk-offsets-live-6184`, `bridge-live-6184`. Static: `scalar-setter-abi.json`.
- Post-review PID77336 repeated98 scalar and36 bridge calls with the same checks.
  Deployed/local SHA256:
  `d418c7181e1dd61a9da1a8d61621063bb7fe6e59ddc31f8d5c22aa012aaed4f4`.
  Subsequent source edits must be rebuilt/redeployed before claiming live coverage.

## Post-report addendum

- Post-report addendum 3 (official UI voice-switch trace, user-driven Frida
  capture `captures/voice-tx-final.json`, PID38852, tool `tools/voice_tx_probe.py`):
  the official UI per-track voice switch calls THE SAME host setter we bind -
  host_ref_set_database_desc 0x140C0F490 - proving sv_bind_singer parity at the
  host-function level. Observed pair pattern per user op: Project_newUndoRecord
  + set(new desc, mode!=0); Ctrl+Z replays set(old desc, mode=0). mode (r8) is NOT
  a plain bool in official calls (singleton-pointer-like values, e.g. 0x141895801
  truncated to 1099618049); SDK's mode=1 registers undo correctly. Descriptor slot
  strings decode directly as C strings; empty slots share static 0x1418ad780.
  UI also bulk-repushes every group's language/phoneset override on panel commit
  (name slot empty) - UI-layer persistence, SDK does not need to replicate it.
  After the user's ops + Ctrl+Z, all 11 tracks read back original .svp voices.
  JUCE strings here: slot value points at UTF-8 text; Frida readUtf8String throws
  on embedded NUL - scan bytes to the terminator (see probe readStr).
- Post-report addendum 6 (final voice-params closure, PID30688, DLL be7389ce):
  consonantStrength added end-to-end (sv_voice_info_t field, SV_VOICE_F_CONSONANT
  0x80 / ALL 0xFF, ref+0x10C read normalized NaN->0, masked write, RPC key
  + response field, verify_parity export list). Voices suite 53 calls pass
  (incl. consonant round-trip+undo), conformance 340 pass, NaN fidelity
  re-proven, source hash unchanged. tools/AGENTS.md indexes the two new
  probes; skills sv2-native-api-parity (voice bracket/partial-write/identity
  separation) and sv2-re-dynamic-probing (Frida traps) updated.
  REMAINING (explicitly deferred, needs a contract decision): vocalModeParams
  (per-mode {pitch,timbre,pronunciation} map) is NOT modeled in sv_voice_info_t;
  get hardcodes vocalMode="Default". Official layout known (.svp
  mainRef.voice.vocalModeParams); adding it is a struct/contract design choice,
  not a defect.
- Post-report addendum 5 (masked writes, PID60936): user challenged "did
  everything really match?" - honest gaps closed: (1) official setVoice applies
  only params PRESENT in the request; our first fix wrote all seven fields and
  turned NaN defaults into explicit 0.0/0.7/1 (proven by raw-bit probe
  tools/voice_bits_probe.py: loudness slot 0x7fc00000 -> 0x0 on a tension-only
  set). Added sv_group_ref_set_voice_fields/sv_track_set_voice_fields with a
  public SV_VOICE_F_* mask; RPC sv_set_voice builds the mask from provided
  keys (now incl. toneShift/singers/spacing) and rejects field-less requests;
  C ABI set_voice keeps full-write semantics. After the fix the probe shows
  loudness stays 0x7fc00000. (2) suite extended to 49 calls: redo parity,
  chained LIFO undos, singers/spacing round-trip, per-track independence,
  no-field/-32602 rejection - all pass; conformance 340 pass; hash unchanged.
- Post-report addendum 4 (sv_set_voice acoustic done properly, PID78696):
  true acoustic layout extracted from the official setVoice thunk 0x140bab510:
  loudness ref+0xF0, tension +0xF4, breathiness +0xF8, gender +0xFC, toneShift
  +0x100, consonantStrength +0x10C, singers int +0x170, spacing float +0x18C
  (NaN = host default; our old +0x104/+0x108 singers/spacing reads were wrong).
  Official UI voice-panel undo bracket identified and bound: prepare
  0x140C10350(track, 0) -> write -> commit 0x140C0F780(track, 0, -1, 1) on the
  track's inline mainRef (track+0x3F0); prepare snapshots a 536-byte undo entry
  onto ref+0x210. host_set_voice_params in the C++ slice (RAII session +
  newUndoRecord + bracket + markDirty) replaces the SV_ERR_UNSUPPORTED gate;
  RPC -32001 branch removed. Live proof: tension set/readback/undo/restore +
  invalid 2.5 rejection all pass (suite now 29 calls), conformance 340 pass,
  VEH zero, source hash unchanged.
- Crash lesson (2026-10-17, host PID38852 lost): a Frida HARDWARE watchpoint
  test armed on the tension slot had a swallow-all exception handler (returned
  true for ANY exception); an unrelated system exception during a UI voicebank
  change was swallowed and the process died. On crash the host wrote its
  in-memory state back to the source .svp (recovered byte-exact from git;
  crash copy archived as captures/svp-crash-autosave-74156-predecessor.svp).
  Rule recorded: exception handlers must only handle their own breakpoint+address
  and pass everything else through; the tool was deleted. Frida software hooks
  (Interceptor) remain the safe instrument; HW watchpoints need typed filters.
- Post-report addendum 2 (interface audit): the ref+0xC0 acoustic writes had NO
  undo action (verified live: tension survived sv_undo), so sv_set_voice now
  returns SV_ERR_UNSUPPORTED / RPC -32001 until the official setVoice
  parameter-object ABI is bound; identity binding stays sv_bind_singer.
  Also observed: the FIRST main-thread dispatch right after ui.open_project can
  fail while later ones succeed (same warm-up family as the fresh-host case);
  sv_get_voice now backfills vdbUri from the same-request descriptor read so the
  response stays consistent. Adapter-dispatch re-latch after project open is a
  known gap, recorded here, not silently buried.
  Full audit re-run on PID38852 (DLL 4f2b0860...): conformance 340 passed,
  voices 23 passed, gated set_voice verified, source hash unchanged.
- C++/C boundary sharpened and enforced by migration: host mutation transaction
  brackets now have a single owner. `host_bind_database` in sv_scalar_setters.cpp
  (RAII SessionFinish, strings built only after all fallible steps) replaced the
  hand-written C bracket in sv_live.c; sv_live.c keeps validation + dispatch.
  Rule recorded in sdk/AGENTS.md: RAII-worthy cleanup invariants -> C++ slice;
  contracts/FFI/reads -> C. Runtime-verified PID72096 (DLL b0447e2f...): voices
  suite passed (23 requests, cleanup verified, empty VEH delta, source hash
  unchanged): `captures/sdk-voices-live-72096-*.json`.

## Remaining work

- Task28: migration completed to `sdk/include`, `sdk/core`, `sdk/backend/live` and
  `sdk/backend/mock`; no compatibility copy in `sdk/src`. Build/native regressions
  and the tested public/core RE-free gate pass. PID45868 passes scalar and bridge
  integration (98+36 requests, cleanup, ten-second survival, empty VEH deltas).
  Deployed SHA256:
  `b8b7cdad82b8d945b5b9e05133581e8f18d06b3c435ac0cab71974d4de7b6f1e`.
  All86 required exports /140 total and13 system imports verified.
- Tasks29/30: shared bridge JSON and mock HTTP server implemented. SDK batch build,
  native text/reset regressions and six socket tests (including shared conformance)
  passed: `captures/mock-shared-sdk-final.log`. Adapter build passed.
- Current live PID34596, deployed/local SHA256
  `9d6a138bc4d95d378c92164a79261998c9a975fb76c924a66a0587a53dcba7a9`.
  Two early conformance attempts stopped before mutations: first incorrectly
  required equal handles for separately created host wrappers (test corrected to
  compare data); second found the empty project because command-line loading
  did not work.
- Final live conformance PASSED on PID34596 with the 11-track sample loaded:
  340 requests, invalid-input rejection, official readback, value restoration,
  handle free, ten-second survival, empty VEH delta; report
  `captures/conformance-live-34596-20261017T164113882047Z.json`.
  The suite asserts only its supported subset, never mock/live undo or FX
  equivalence. Source `.svp` hash re-verified unchanged.
- `ui.drop_file` returned ok without loading. A subsequent UI-input script loaded
  the 11-track sample, but the user has now explicitly prohibited that approach.
  Do not invoke `tools/ui_open_project.py` or any input simulation again.
  Source hash verified unchanged using `captures/sample-source-sha256.txt`.
- Native loader investigation: IDA `host_open_project_path` at 0x140A84EB0 takes
  the document (verified +0x2718 anchor object) plus a consumed native path
  String; `host_parse_and_install_project` 0x140A84CE0 -> parser 0x140C35950
  -> 0x140A848F0 -> `host_install_project` 0x140A856F0, which installs the new
  project into the SAME document object (env+8/doc anchor stays valid).
  Unsaved-changes prompt predicate documented as `host_views_clean` 0x140A8B9B0
  plus the doc+10096 track check (title-star semantics, 0x140DA96A0).
- Task7 RESOLVED: `sv_open_project` (sv_sdk.h) calls 0x140A84EB0(document,
  owned UTF-8 String built by 0x1408059A0) on the GUI thread, ending any
  implicit session first (sv_get_current_project leaves one open). RPC
  `ui.open_project` {path} loads, resets bridge handles and returns
  trackCount+fileName; bad paths fail -3 without touching the host. It
  intentionally skips the unsaved-changes prompt and must only target disposable
  host state. Mock returns SV_ERR_UNSUPPORTED (no disk I/O).
  Runtime-verified PID79436 (DLL ab425264...): fresh host -> ui.open_project ->
  11-track sample loaded, then the full shared conformance suite passed (340
  requests, cleanup verified, empty VEH delta, source .svp hash unchanged):
  `captures/conformance-live-79436-20261017T165210232515Z.json`.
- Task25 COMPLETE (commit 7b90eac): sv_group_ref/track_get/set_database via
  0x140C13070/0x140C0F490; PID45180 run matched all 11 track descriptors to the
  .svp fields, bind/undo/redo/restore + commits passed, VEH delta empty.
  Machine-wide installed enumeration stays open (see FINAL_REPORT).
- Task32 CLOSED (ledger 18.23): historical exit + verified fix stand; fatal unwind
  unobtainable under standing constraints; external closure actions recorded.
  No further blind replay.
- Task31 COMPLETE: docs/FINAL_REPORT.md is the single closing report; AGENTS
  structure section reconciled; disposable intermediates removed, retained
  evidence archived under captures/.
