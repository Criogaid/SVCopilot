---
name: sv2-voice-management
description: Enumerate registered local voicebanks or project bindings, and read or switch a track's database through verified native descriptors with undo, in Synthesizer V Studio 2 Pro. Use when listing installed singers, reading track voices, or rebinding databases.
---

# Voice management via native descriptors

User constraint: voicebank availability is closed. Reuse the completed inventory,
binding and F0 evidence. Do not schedule another availability, registration,
license or offline cold-start check, poll readiness, restart for this purpose,
or repeat the three-bank binding/F0 matrix. Historical scope limits below are
evidence descriptions, not a work queue. New rendering work verifies its own
output and task lifetime using the already verified voices.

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
    this is the ProductRegistry array, not local version objects. The separate
    VoiceDbManager source is verified below. `0x140D7CA30` was independently proved to
    copy selected/current **Ref pointers**, not database objects; do not use it
    as an inventory candidate (`voice-inventory-v1/picker-static-v1`).
  - The former four-entry installed table was removed. Current
    `sv_singers_get_project_count` / `sv_singers_scan_project` aggregate effective
    main/extra-reference bindings, deduplicate exact names and preserve output
    on errors or insufficient capacity. `sv_is_voice_valid` means exact project
    membership in the live backend; none of these queries proves installation.

## SDK surface (implemented and live-verified)

- `sv_singers_get_installed_count()` / `sv_singers_scan_installed(out, capacity)`
  and RPC `sv_list_installed_singers` read existing manager state on GUI under
  its initialized critical section. They select the actual preferred local
  version object, require initialized1/loadFailed0 and copy SDK-owned text
  before unlocking. Catalogue-only records are excluded. Unpopulated state or
  an unavailable preferred version yields NOT_READY, not zero installed.
  `name/vendor/version/vdbUri` are supplied; `vdbUri` is the exact database name,
  version is the host identifier (such as201). Descriptive language and
  pitchRange now have separate actual worker C/RPC acceptance against frozen
  independent descriptions: japanese for all three; Mai2 B3 - B4, Teto/AVER
  empty range. This verifies the current registered session after user login,
  not autonomous offline cold-start restoration or hard synthesis bounds.
  No lazy initialization, refresh, account/cache operations or physical/catalogue
  fallback. This is a query of registered local versions, not fresh license validation.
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

### Installed descriptor selector: registered-session acceptance verified

`sv_singers_get_installed_database(name, version, out)` selects one currently
preferred initialized local version by exact UTF-8 name and opaque version.
It shares the existing manager snapshot/lock/filter owner, constructs seven
empty String owners, runs the statically verified producer, copies and releases
all Strings before unlocking. No borrowed version escapes the lock. It does not
create a project session, initialize/refresh a database, or validate a license.
No match/ambiguity is INVALID_ARG; unavailable state is NOT_READY; failure
preserves the entire caller output. The mock is explicit offline simulation.

Shared RPC `sv_get_installed_database {name,version}` returns the seven-field
database object. `sv_bind_installed_singer {trackIndex,name,version}` queries
before project navigation, releases the manager lock, then uses the existing
Track database setter/readback with the caller session preserved. Existing
donor-binding RPCs keep their meaning. See `docs/BRIDGE_JSON.md` for parameters,
capacity preflight, attempted/cleanup errors and late-failure behavior.

`installed-database-descriptor/{build-v1,live-v1,replay-v1}` verifies static and
isolated ownership plus actual exported C/raw-RPC NOT_READY refusals on the
then-current owner. Its `positive_completed=false` remains a historical refusal,
separate from the later ready acceptance. `probe_sdk_product.py --installed-database` with strict
`build_track_removal_probe.py --names --timeaxis --rpc-dispatch` helpers is this
specific NOT_READY refusal workflow; do not run it as a ready-registry positive
suite. Replay with `verify_installed_database.py --live <dir> --build-report
<matching build/report.json> --out <new dir>`, then perform the usual exact-owner
postflight. Do not loop empty queries or refresh/restart for a positive result.

The separate ready workflow is `probe_sdk_product.py --installed-database-ready`
with `--owned-report`, `--helpers`, `--product-build-report`, `--expected-voices`
and a new `--out`. Build helpers using `build_track_removal_probe.py --names
--timeaxis --rpc-dispatch --installed-singers --computed-pitch`. Reuse matching
unchanged helpers; comment-only layout updates require full product-header
projection and enabled C/C++ preprocessing equivalence with the compiled header.
If the controller rejects a changed header hash, rebuild only the diagnostic
helper; this does not require replacing the product DLL or restarting the host.
The independent names file is only a test oracle, never an inventory fallback.
This controller requires one stable locked preferred-version observation and
actual exported C scans before writing; an empty/unready observation fails.

Build131585 `installed-database-ready/{live-v1,replay-v1}` passed on the same
already-running client after the user logged in and registered the voices:
Teto201, AVER200 and Mai201. Seven-field expectations were reconstructed from
raw selected version keys and copied name/language/phoneset, with the static
backend/override producer contract; descriptive entry languages are separate.
Actual C and raw RPC queries match complete descriptor bytes/guards. Each voice
bound Track6 without a project donor, preserved inherited Ref local overrides,
accepted an equal write through the other entry without new history, and passed
native undo/redo/undo after releasing model owners. Each returned 17 real voiced
and 3 VOID C F0 samples matching official Ref-based computation. The sample,
clean history, session and all owners were restored through native project open.
This is current registered-session F0 acceptance, not PCM/render quality,
fresh license validation or autonomous offline cold startup.

Replay completed raw results with `verify_installed_database_ready.py --live
<completed directory> --build-report <matching product build/report.json>
--out <new directory>`, then perform exact-owner lifecycle postflight. Do not
rerun host business merely to repair a verifier error; preserve original failures
and resolve evidence interpretation offline when the raw result suffices.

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

## Registered inventory verification and limits

- Descriptive metadata uses the admitted manager entry's `+0x118` String array
  and `+0x70` pitchRange String. Complete serializers/parsers and catalogue merge
  match the original image (`expanded-capabilities/voice-properties-static-v1/v2`).
  Language names are joined in host order with commas; oversized/ambiguous
  values fail without changing caller output. These descriptions can originate
  in catalogue records; they prove neither installation nor effective phonemes
  or hard synthesis bounds. Always retain the independent initialized-local-
  version filter. Historical `voice-live-v2` returned NOT_READY and
  `voice-header-v1/v2` observed count0.
  `voice-properties-acceptance/signed-in-live-v1` and `signed-in-replay-v1`
  subsequently verified actual C/RPC language
  and range after the user logged into the same running client. Capacity1
  refused without writing; capacities8/16/64 returned exactly three records
  and preserved unused bytes. Model/history and source/copy stayed unchanged.
  For a nonempty manager, freeze the independent descriptive test oracle with
  `snapshot_voice_properties.py`, run installed acceptance with
  `--voice-properties`, and replay with the matching explicit `--build-report`.
- Build131585 `revalidation-20261020/installed-singers/{live-v1,replay-final}`
  verifies actual exported worker C and RPC against three independently decoded
  physical metadata records; source/copy bytes, captured model and clean history
  remain unchanged. The raw registered snapshot contains100 manager entries but
  only three initialized local versions. User confirmed all three are purchased
  and usable. Legacy binding RPC still requires a same-project donor; the typed
  descriptor setters accept caller-provided known-good descriptors independently.
- For a changed inventory implementation, build strict helpers with
  `build_automation_probe.py --installed-singers --out <new captures directory>`.
  Use `probe_sdk_product.py --installed-singers --owned-report <deployment report>
  --helpers <helper directory> --inventory-live <completed native inventory>
  --expected-voices <independently decoded metadata JSON> --out <new directory>`.
  The controller verifies retained complete byte gates and tests actual C/RPC,
  output preservation and restoration. Replay with
  `verify_installed_voice_acceptance.py --live <completed run>
  --deployed-artifact <hash-matched DLL> --out <new directory>`, then perform the
  lifecycle read-only postflight. Metadata is only a test oracle, never the SDK
  inventory source. Existing unchanged evidence should be reused after checking
  source/build applicability; do not repeat the full matrix for every singer.
- ProductRecord `+0x30` is `license_type` (trial1/permanent2/other0), not
  activation. Catalogue flags `+0x110/+0x111/+0x112` mean trialable, show
  download button, and nonempty upgrade target, respectively. Do not derive
  installation or activation from these fields or warning/note-limit selectors.
  See `revalidation-20261019/inventory-state/static` and
  `inventory-source/catalogue-static` for complete original parser evidence.
- Historical zero-manager snapshots only describe their capture times; later
  nonempty state does not establish why publication changed. Do not infer a
  purchase/activation failure or repeat empty-registry probes as inventory proof.
- `voice-properties-acceptance` now reproduces actual C/RPC SDK NOT_READY after
  a full build and30 seconds of natural cold startup before the first SDK/RPC.
  `probe_voice_inventory.py --catalogue-fetch --observe-response` observes only
  response length, JSON validity and API status, forwards the original response,
  then restores its scoped native response slot before unloading. Both old/new
  owners returned103B JSON/API401; the new owner had no session credential.
  This is not an observed HTTP status, invalid-purchase conclusion, or a positive
  language/range acceptance. `failure-replay-v1.json` independently checks raw
  C refusal/output preservation and RPM confirms the original response slot.
  The user subsequently logged into the same client; registered versions became
  available and the separate signed-in acceptance passed. Keep the original
  failures and do not generalize the current session to offline cold startup.
  Reuse an already usable owned client when production code is unchanged;
  repeating empty queries, network requests or restarts is not a resolution.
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
