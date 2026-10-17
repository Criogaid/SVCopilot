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
- Resolver `0x140C13070(ref, out[7])` returns fresh +1 Strings (inherit sentinels
  resolved). Release all seven with `0x140709AF0`.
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
    enumeration (`0x140D7CA30` owner arrays) remains unverified.
  - The static four-entry table in `sv_singers_scan_installed` is a placeholder,
    not memory reality.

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

## Verification (repeatable, no human interaction)

Fresh host → `ui.open_project` the sample →
`python -X utf8 sdk/tests/test_sdk_voices_live.py --pid <exact-pid>`.

The suite compares every track's descriptor against the `.svp` file fields
(read-only parse), then binds a donor descriptor, checks official readback,
session commits, `sv_undo` restore, `sv_redo`, final `sv_undo` restore, and
rejects an unknown name. Evidence: `captures/sdk-voices-live-45180-*.json`.

## Still open

- Installed-voicebank enumeration across the machine (`0x140D7CA30` owner ABI)
  is not runtime-verified; binding is currently limited to donors inside the
  open project.
- `sv_singers_scan_installed`/`sv_is_voice_valid` remain placeholder tables;
  do not present their output as installed reality.
