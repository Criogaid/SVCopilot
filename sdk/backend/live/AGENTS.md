# LIVE HOST BACKEND

## OVERVIEW
Owns build-specific host memory access and C++ calls inside Synthesizer V. This directory is the boundary allowed to contain reverse-engineered ABI facts; public headers and shared core remain host-independent.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Layout constants and pointer guards | `sv_layout.h` | VAs, byte offsets, access spans, tags and `VirtualQuery` guards |
| Internal C/C++ contracts | `sv_internal.h` | Session globals, thunk-kind contract and cross-layer function declarations |
| Model access | `sv_access.c` | Note/group/track navigation and field callbacks |
| Host cores and sessions | `sv_cores.c` | Project/history, environment lifetime and note mutation pipeline |
| Scoped transaction orchestration | `sv_scalar_setters.cpp` | Scalar, reference-offset, database and acoustic writes |
| Native factory owners | `sv_track.c` | Note/Track factory results, GUI ownership transfer and discard; Track mutations |
| Native thunk boundary | `sv_thunk.c` | Host argument representation, wrapper construction and string ownership |
| Invocation catalogue | `sv_thunk_tables.c`, `sv_thunk_tables.h` | Generated method-closure tables, arities and return classes |
| Public SDK orchestration | `sv_live.c` | Validation and non-model APIs |
| Voice/database reads | `sv_voice.c` | Typed GUI snapshots, local NaN/preset and effective descriptor; owned String cleanup |
| SDK curve reads | `sv_automation.c` | GUI-dispatched official getType/getAllPoints; owned result cleanup and caller text lifetime |
| Wire entry points | `bridge.c`, `sv_rpc_legacy.c` | Bridge handles and remaining legacy/diagnostic RPCs |

## LAYOUT OWNERSHIP
- Put handwritten runtime VAs, object offsets, vtable slots and host allocation sizes in `sv_layout.h`, grouped by owning object with field type, units and evidence. Reuse an existing definition instead of adding a local alias.
- Audit decimal offsets, byte-pointer arithmetic, virtual slots, address ranges and adapter diagnostics, not just `0x...` expressions. Use `sizeof`/`offsetof` for defined ABI structs; Win32 layouts belong to SDK types, not copied host constants.
- Preserve distinct meanings: allocation size is not a minimum readable span; an imported function-pointer slot is not a direct function VA; method-closure table addresses are not thunk entry addresses.
- `sv_thunk_tables.c` is generated from `../../../captures/thunk-tables.json`, `../../../captures/thunk-arities.json` and `../../../captures/thunk-returns.json`. Do not hand-edit it: regenerate and verify catalogue coverage when changing its representation; do not maintain a parallel handwritten map.
- The maintained bounded registration extractor is `../../../tools/extract_structured_bindings_ida.py` (run through IDA MCP). Feed its evidence to `../../../tools/generate_thunk_catalogue.py --registrations <json> --include Class.method --out <new-captures-dir>`. The generator first requires the existing JSON inputs to reproduce the current C table exactly, then emits reviewed additions below captures. Compare and copy all four generated files together. This preserves inherited entries; it does not newly verify them or claim exhaustive extraction.
- Explicit corrections use `--replace` / `--replace-table`. `--remove` accepts only the reviewed complete negative proofs for absent NestedObject index aliases or the incorrect `SV.pitch2freq` spelling; retain those conclusions separately in the acceptance table. A shared closure or base method does not prove registration on every concrete class. Indirect virtual calls inside an inline invoker are not direct BODY addresses. See `extract_nested_bindings_ida.py`, `revalidate_remaining_catalogue.py` and their offline verifiers; static catalogue acceptance is separate from high-level live behavior.
- Diagnostic JSON keys and evidence comments retain their historical numeric snapshots. Moving a value into a named constant does not validate the ABI. Label inherited guesses and diagnostic-only fields, and consult `../../../docs/ARTIFACT_VERIFICATION.md` before changing values.
- `sv_memory_readable` is a point-in-time protection check, not lifetime, type or thread-safety proof. A readable pointer is not authority to call an unverified ABI.

## HOST SEMANTICS
- Main reference index zero is embedded in the track; extra references use the separate array. The mixer is also embedded. Follow `sv_track_get_group_ref` and `sv_track_get_mixer`, not guessed pointer chains.
- TimeAxis is embedded at project+0x48 and owns sorted pointer arrays (tempo keyed by blick, meter keyed by measure; layout constants in `sv_layout.h`). Tempo and meter add/remove all go through the official thunks; the meter key is the 0-based measure index. Consult the current revalidation ledger for tested bounds and history behavior; historical tracing claims are not fresh ABI proof.
- Playback transport: raw status is 0=playing, 3=looping, else stopped; pause must use the pause core (`SV_VA_PLAYBACK_PAUSE_NATIVE`), never the play core with a flag. Seek goes through the official `PlaybackControl.seek` thunk (one double; the internal op descriptor is host-built), dispatching on the GUI thread; SDK-level PAUSED is unreachable, matching the official status vocabulary.
- Note has no detached or pitch-mode scalar fields: `sv_note_is_detached` reads the +0x28 index provider, the pitch-mode getter is constant AUTO and the setter is intentionally unsupported in build 131585.
- Note numeric writes use official closures through `host_set_note_value` / the shared GUI scalar-setter owner; `_in_group` asserts the actual typed parent. The old raw callback brackets were removed. The note's index-provider pointer is not the owning group. Reference offsets use their own official thunks.
- Note lyrics/phonemes use that same typed-parent owner. Bare NULL text means empty; `_in_group` requires non-NULL group/text and verifies the actual parent. Callers keep borrowed UTF-8 alive through synchronous dispatch; native String construction/release use the layout-owned function types. Function-entry/exit global refcount differences include background owners; an individual release is proved at its atomic operation.
- Keep native strings owned across a host call. `sv_thunk_invoke` copies borrowed UTF-8 into host Strings and releases its references; database binding transfers the descriptor Strings to the host setter.
- Finish only an implicitly owned session; an explicit caller session stays open. Do not call the environment's source-execution slot as a session-begin operation.
- `sv_*_set_voice_fields` must preserve unmasked fields, including NaN host defaults. Database identity changes go through `sv_*_set_database` / RPC `sv_bind_singer`, not acoustic setters.
- `sv_singers_*_project` enumerates effective main/extra-reference project bindings; `sv_is_voice_valid` tests exact project-name membership. The separate `sv_singers_get_installed_count` / `sv_singers_scan_installed` snapshot existing manager state on GUI under its lock, selecting initialized local version objects matching the preferred key. `sv_list_installed_singers` uses these C queries. Catalogue-only records are excluded; absent/unpopulated state returns NOT_READY, not an installed count of zero. Do not initialize/refresh account state or infer activation from license_type. See `docs/C_ABI_REVALIDATION.md` installed-singers.

## VERIFICATION
Use `../../tests/run_native_regressions.py` through the repository-root command in `../../AGENTS.md`, then rebuild/deploy before relevant live checks. Offline host-call stubs validate boundary behavior, not real-host ABI. For a layout-only refactor, preserve values, public contracts and diagnostic keys, and check all consumers plus generated tables.
