---
name: sv2-voice-management
description: Enumerate track voicebank bindings, read and switch a track's voice database through verified native descriptor functions with undo, in Synthesizer V Studio 2 Pro. Use when managing singers, reading which voice a track uses, or rebinding voices.
---

# Voice management via native descriptors

## What is verified (build 131585, runtime-verified on the sample project)

- A `NoteGroupReference` (including each track's embedded main reference at
  `track+0x3F0`) carries its voice database identity as **seven reference-counted
  Strings at `ref+0x80`**, in `.svp` `mainRef.database` field order:
  `name, language, phoneset, languageOverride, phonesetOverride, backendType, version`.
- Resolver `0x140C13070(ref, out[7])` returns `out` with fresh String owners
  (inherit sentinels resolved). `0x140709AF0` releases a complete seven-slot
  descriptor and dereferences every slot. The current reader releases each
  non-NULL owner with `0x140709960`, including partial/error results.
- Setter `0x140C0F490(ref, in[7], undoFlag)` — named `host_ref_set_database_desc` —
  binds the descriptor, creates the undo action when the flag is set, and
  **consumes all seven caller references on every path** (it copies with
  `0x140767DB0` first, then releases the inputs).
- The old claims are wrong and must not be reused:
  - `NoteGroupReference.getVoice/setVoice` thunks (`0x141599938/0x141599ac0`) govern
    the acoustic parameter block at `ref+0xC0` (tension, breathiness, gender,
    toneShift, singers count, spacing), **not** database identity.
  - `[Application(0x14191CD28)+0xa8]` is **not** a verified installed-singer table;
    observed contents looked like UUID/product strings. Installed-voicebank
    enumeration remains unresolved. `0x140D7CA30` was independently proved to
    copy selected/current **Ref pointers**, not database objects; do not use it
    as an inventory candidate (`voice-inventory-v1/picker-static-v1`).
  - The former four-entry installed table was removed. Current
    `sv_singers_get_project_count` / `sv_singers_scan_project` aggregate effective
    main/extra-reference bindings, deduplicate exact names and preserve output
    on errors or insufficient capacity. `sv_is_voice_valid` means exact project
    membership in the live backend; none of these queries proves installation.

## SDK surface (implemented and live-verified)

- `sv_group_ref_get_database(ref, out)` / `sv_track_get_database(track, out)` —
  typed `sv_database_desc_t` readback (GUI thread; rejects oversized values
  instead of truncating).
- `sv_group_ref_set_database(ref, in)` / `sv_track_set_database(track, in)` —
  undoable bind through `0x140C0F490` with an implicit session bracket
  (same ownership policy as the scalar setters: an already-active caller
  session stays open).
- RPC `sv_get_voice {trackIndex}` returns `vdbUri` (the database **name**) plus
  the full `database` object and acoustic parameters.
- RPC `sv_bind_singer {trackIndex, name}` copies a descriptor **already bound in
  the same project** onto the target track. This is deliberate: project-internal
  donors are known-good native descriptors; no catalog lookup, no disk patching.
  Unknown names fail with `-32602`.
- Acoustic full/field setters use official `NoteGroupReference.setVoice` through
  the typed GUI owner and the Track/Ref transaction. A nonempty `vdbUri` asserts
  the current effective database name; it does not rebind. Preserve unmasked
  floats, including NaNs. The public validation contract is in
  `sdk/include/sv_sdk.h` and `sdk/core/sv_voice_contract.h`.

## Verification (repeatable, no human interaction)

Read `docs/PROGRESS.md`, `docs/SESSION_STATE.md` and `sdk/AGENTS.md` first.
Revalidate the detached lifecycle ownership report, exact PID/creation FILETIME,
installed DLL and byte-identical fixture copy with
`tools/revalidate_live_readonly.py --owned-report ... --reference-report ...`.
Use the lifecycle skill for verified internal project open, never simulated input.

Reuse unchanged evidence after checking its actual consumers and ABI. Current
typed reads are replayed by `verify_voice_state.py --sdk-voice --historical`;
project bindings by `verify_project_singers.py --fixed --historical`. Their
required input paths and applicability are recorded in the current ledger. Do
not compare a historical run against a newer installed DLL or mutable SDK archive;
use its retained, hash-matched build artifacts.

For changed mutation owners, `probe_sdk_product.py --voice-bindings` accepts an
owned report, retained strict native helpers and a new captures output. Its ABI
gate must exist and match the authoritative IDA/original functions for this build;
if evidence is missing, reconstruct it through the RE workflow before calling.
The workflow exercises actual worker C Track full / extra-Ref sparse acoustic
writes and Track/Ref database donor binds, actual C refusals, official/C readback,
undo-redo-undo, caller descriptor overwrite and full captured restoration. Replay
raw results with `verify_voice_state.py --current-bindings`, then revalidate
transport/module cleanup using the completed run as the reference. Keep source
and copy hashes unchanged and history clean. An ambiguous remote completion
requires process/call observation, not retry or reopen.

Build131585 evidence: `voice-c-v1/current-read-reuse-complete-20261019`,
`project-singers-v1/current-reuse-v2-20261019` and
`revalidation-20261019/voice-current/{live,replay-final}` under captures. These
are local evidence, not distributed prerequisites or a promise of stale-object,
per-atomic, arbitrary pending state, audio or universal ownership correctness.
The older PID-only `test_sdk_voices_live.py` log is not a substitute for exact
ownership, compiled-source applicability and complete cleanup.

## Still open

- Installed-voicebank enumeration across the machine is not verified;
  binding is currently limited to donors inside the open project. The
  selected/current Ref collection at `0x140D7CA30` is already excluded.
- ProductRecord `+0x30` is `license_type` (trial1/permanent2/other0), not
  activation. Catalogue flags `+0x110/+0x111/+0x112` mean trialable, show
  download button, and nonempty upgrade target, respectively. Do not derive
  installation or activation from these fields or warning/note-limit selectors.
  See `revalidation-20261019/inventory-state/static` and
  `inventory-source/catalogue-static` for complete original parser evidence.
- The installed-inventory RPC remains unresolved; current manager registration
  count zero only describes that registry. It does not establish an installed
  count or activation failure. Consult the inventory RE ledger for the next
  source to investigate; do not repeat empty-registry probes as inventory proof.
- Catalogue loading has a separate request/publication path:
  AECA40 -> 7318B0 (paged request) -> 731C80/AF6900 -> 7317E0 writes
  registry+B8 and notifies listeners. It is network/mutation work, not local
  installed enumeration. The completion target is mandatory; passing an empty
  function object reaches an error path. The scoped inline target is now
  verified by `inventory-source/catalogue-live-v2`: one copy, two moves, four
  destroys, one GUI callback, refs0 and a later GUI barrier before DLL unload.
  `probe_voice_inventory.py --catalogue-fetch` requires a strict helper built
  with `build_track_removal_probe.py --catalogue`, exact ownership and empty
  catalogue/phase0/inactive state. Do not retry or unload over a pending call.
  This does not certify generic heap targets, cancellation/shutdown or HTTP
  success. The completed request published zero records; do not repeat it
  just to reproduce the empty result.
  AF3FA0 builds Authorization from `Bearer ` plus registry+30's String.
  `inventory-source/session-presence-live` observed only a false presence
  boolean, phase0/gate0; no credential value/address, cache or HTTP request.
  This does not establish invalid account/activation, anonymous server
  rejection, or the historical empty-registry cause. Normal request completion
  also does not supply a valid installed/activated reference. Do not bypass
  authentication, manufacture records or operate license/session caches.
