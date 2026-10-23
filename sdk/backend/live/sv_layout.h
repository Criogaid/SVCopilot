#ifndef SV_LAYOUT_H
#define SV_LAYOUT_H
/* ============================================================================
 * Layer 0 - Host ABI definitions for Studio 2 Pro 2.2.1, build 131585.
 * Fixed base 0x140000000 (no ASLR). Evidence: docs/ARTIFACT_VERIFICATION.md.
 * Consolidation preserves existing values; it does not newly verify legacy
 * fields or diagnostic heuristics. Generated method catalogues remain in
 * sv_thunk_tables.c, sourced from captures/thunk-{tables,arities,returns}.json.
 * Revalidation 2026-10-18 (RV, same build only):
 * L2 = captures/revalidation-20261018/sample-read-content-v2/{report.json,rpc.jsonl}
 * G1 = captures/revalidation-20261018/sample-getter-{static,bodies}-v1/<method>.json
 * C2 = captures/revalidation-20261018/c-abi-callers-v2/<function>.json
 * N1 = captures/revalidation-20261018/note-time-secondary-v1/<function>.json
 * A1 = captures/revalidation-20261018/{curve-getters-static,curve-storage-static,sample-curves}-v1
 * L3 = captures/revalidation-20261018/read-fixes-v1/deployed-curves-v1
 * V1 = captures/revalidation-20261018/curve-sdk-v1/var-lifetime-static
 * V2 = captures/revalidation-20261018/curve-sdk-v1/ownership-v1/lifetime-live-v2
 * See docs/C_ABI_REVALIDATION.md for scope and disk/loaded-build distinction.
 * LIVE-READ is fixture readback, not setter/undo/lifetime or arbitrary ABI proof.
 * BODY below means (&env, result, context): closure slot2 trampolines add 8
 * to closure before calling these bodies. Never call them as scalar getters.
 * CURRENT 2026-10-20 layout-remainder/static-v1 + replay-final reconciles
 * the remaining private aliases/declarations with complete original semantic
 * owners and current IDA boundaries. No value/type changes. Static entry/data
 * identity does not authorize a direct call: retain the per-domain input,
 * ownership and runtime limits below; mutable globals/IAT are not code gates.
 * ============================================================================ */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <windows.h>
/* ============================================================================
 * Virtual Address Constants (Fixed Base 0x140000000, Non-ASLR)
 * ============================================================================ */
#define SV_HOST_IMAGE_BASE              0x140000000ULL /* RV sdk-admission/static: authoritative PE/IDA fixed build binding; current initialization reused, no rebasing contract. */
/* RV20261020 sdk-admission/replay: SDK half-open plausibility policies used
 * by thunk tag/slot2 admission, not PE section boundaries or executable-page
 * validation. Current consumers match binding-wrapper/build-v1 producer. */
#define SV_HOST_CODE_BEGIN             0x140001000ULL
#define SV_HOST_CODE_LIMIT             0x141F00000ULL
#define SV_HOST_TABLE_BEGIN            0x141400000ULL
#define SV_HOST_TABLE_LIMIT            0x141920000ULL
/* Same review: VEH reads candidate words with VirtualQuery/ReadProcessMemory
 * and emits stack_candidate only. These are diagnostic filters, not validated
 * return addresses or unwind ranges; handler continues exception search.
 * Actual handler synthetic regressions reuse the unchanged full build. */
#define SV_HOST_STACK_LOW_BEGIN        SV_HOST_IMAGE_BASE
#define SV_HOST_STACK_LOW_LIMIT        0x140100000ULL
#define SV_HOST_STACK_HIGH_BEGIN       0x140700000ULL
#define SV_HOST_STACK_HIGH_LIMIT       0x141000000ULL
/* Historical diagnostic plausibility bounds; never substitute for VirtualQuery. */
#define SV_DIAG_PTR_FLOOR              0x10000
#define SV_DIAG_PTR_CEILING            0x7FFFFFFFFFFF
#define SV_VA_NOTE_GET_PITCH            0x140bbee50ULL /* RV PARTIAL: BODY, int32 MIDI result; G1 Note_getPitch, L2 451 notes. */
/* RV 2026-10-19 build131585 CURRENT Note scalar/read acceptance:
 * note-collection-setters-v1/scalar-live-v2-20261019 + scalar-replay-v2-20261019:
 * actual exported C bare fractional pitch and in-group Unicode lyrics,
 * official/C readback, implicit/explicit session, undo/redo/undo, invalid
 * pitch refusal and complete captured sample/history0/0 restoration pass.
 * Numeric/text old raw matrices independently replayed with unchanged
 * wrappers/read callbacks/used ABI and fixed1 closure slot2 catalogue.
 * Shared owner/intern changed: current representative covers that path;
 * old pending/notification/atomic observations retain their original scope.
 * Note seven-field reads match the complete sample; no arbitrary stale,
 * detached/reorder/extreme, rendering or universal lifetime claim. */
/* RV STATIC build131585 note-numeric-setters-v1/static-v1/set_pitch.json:
 * BODY(&env,result,CallContext*) -> result*, one int32-convertible Var.
 * Unsigned pitch<=127; parent vt[3]/RTTI, group+2C0 guard, actual provider
 * index, official prepare/dirty/commit; detached branch has no group undo.
 * Generated closure table is distinct from this BODY. Repaired public C
 * entrypoints: RV LIVE live-v2/verification-live-v1, actual C bare/group/
 * direct alias, two indices, fractional/0/127 pitch and history roundtrips.
 * Real pending Note selection rejected by C before this BODY/session/undo.
 * Detached, colliding/reordered and stale Notes remain runtime-unverified. */
#define SV_VA_NOTE_SET_PITCH            0x140bbc310ULL
/* RV STATIC build131585 note-pitch-conversion/static: DOUBLE tag+10 calls
 * 7FD7F0 CVTTSD2SI EAX, THEN BODY checks unsigned integer<=127. Thus finite
 * -1<pitch<128 is admitted after truncation; -0.5=>0 and127.5=>127 are not
 * clamping. C live/mock share the pure sv_note_contract.h normalization.
 * Prior raw-double [0,127] C refusal was stricter than this native path.
 * NUMBER/INT64 tag+10 loads low32; their wrapping/coercion is not the public
 * double C contract. NaN/infinity/out-of-range conversion cannot pass the
 * native unsigned bound. No arbitrary type/coercion or FP-status proof. */
/* RV LIVE note-pitch-conversion/live-v1 + replay-v1: actual C bare -0.5=>0
 * and group127.5=>127; implicit/explicit session ownership, official closure,
 * single-transaction undo/redo/undo,128 refusal and full model/history/file
 * restore pass on build-v1. before-live retains old stricter C refusal.
 * Adjacent doubles and mock time conversion only have offline coverage. */
/* RV STATIC+LIVE build131585 note-time-v1/{static-v1,all-notes-v1}:
 * getOnset BODY(&env,result,CallContext*), zero args; signed int64 Var in
 * group-local blick, dispatches Note+38h slot1. Not int64(Note*). File/native/
 * actual C getters match451 Notes; actual time-setter snapshot covered below. */
#define SV_VA_NOTE_GET_ONSET            0x140bbe9f0ULL
/* RV STATIC build131585 note-onset-signed/static: complete BODY consumes one
 * signed INT64 group-local blick with NO sign guard. INT64 tag+18 reaches
 * 701470 (mov rax,[rcx];ret), preserving negative/wide bits. Typed parent,
 * pending check, real index prepare/notify/commit remain the official path.
 * The old C onset>=0 refusal was SDK-only and has been removed from both
 * bare/group setters and mock; old negative-refusal evidence is historical.
 * Earlier note-numeric-setters-v1 positive +16/history and shared owner proof
 * remain useful. SCOPED LIVE note-onset-signed/live-v1,replay-v1: bare/group
 * C -16 under a positive-offset Ref matches official closure/readback, one
 * transaction, undo/redo/undo and complete model/history/source-copy restore.
 * Duration0 still rejects without history changes. No arbitrary overflow,
 * stale, reorder/collision or extreme live coordinate certification. */
#define SV_VA_NOTE_SET_ONSET            0x140bbce80ULL
/* Same BODY contract/scope, secondary slot2 returns signed int64 duration. */
#define SV_VA_NOTE_GET_DURATION         0x140bbe590ULL
/* RV STATIC+LIVE same numeric batch: BODY(&env,result,CallContext*) -> result*,
 * one positive int64 Var; same parent/index/pending/official transaction.
 * Actual C bare/group -16 on two indices, implicit/explicit session and
 * undo/redo/undo pass; zero/type/parent/pending C rejects covered.
 * No live detached/collision/resize-controller/extreme-duration proof.
 * Current wrapper/ABI reuse: numeric current-reuse-final-v2-20261019; above. */
#define SV_VA_NOTE_SET_DURATION         0x140bbcad0ULL
#define SV_VA_NOTE_GET_LYRICS           0x140bbfbd0ULL /* RV PARTIAL: BODY, host String result; G1 Note_getLyrics, L2 451; ownership not live-tested. */
/* RV STATIC build131585 note-text-setters-v1/{static-v1,static-v2}:
 * BODY(&env,result,CallContext*) -> result*, one string-convertible Var;
 * generated closure14159A688 slot2=B8A9C0 adds8 to closure. Resolves typed
 * Note/parent, rejects group+2C0, actual provider index prepare/commit(-1,1).
 * Var vt+28h returns an owned String: swaps into Note+48h, releases old text,
 * posts descriptor14159CC60 synchronously. Detached branch has no group undo.
 * RV LIVE live-v4/verification-live-v2: actual C bare/group at two indices,
 * Unicode/long/empty and bare NULL-as-empty; 19 combined text writes and51
 * history steps, whole12-Note C/official/file delta and listener returns.
 * Wrong group/type/UTF8/NULL and real pending rejection before native entry;
 * native String remains correct after caller buffer is cleared. Attached
 * sample only, no detached/reentrant/rendering or universal lifetime proof.
 * Current in-group C + bounded old matrix reuse: text
 * current-reuse-final-v2-20261019 and scalar-live-v2-20261019; above. */
#define SV_VA_NOTE_SET_LYRICS           0x140bbdff0ULL
#define SV_VA_NOTE_GET_PHONEMES         0x140bbf990ULL /* RV PARTIAL: BODY, host String; G1 Note_getPhonemes, L2 450 empty/1 nonempty; ownership untested. */
/* RV STATIC same batch: BODY(&env,result,CallContext*) -> result*, one
 * string-convertible Var; closure141598E10 slot2=B8AC80. Same parent/pending/
 * index/String transfer/notification path; writes Note+50h. No validation of
 * phoneme vocabulary observed in BODY; C verifies UTF-8. RV LIVE same text
 * batch/coverage: actual C bare/group writes, seeded empty/NULL clearing,
 * long phoneme text and undo/redo; not phoneme validity or synthesis proof.
 * Current unchanged wrapper/UTF8 owner reuse: text current-reuse-final-v2-20261019;
 * current shared-owner representative is lyrics, not a new phoneme matrix. */
#define SV_VA_NOTE_SET_PHONEMES         0x140bbd1b0ULL
/* RV STATIC build131585, curve-load-v1/properties-static-v1:
 * zero-arg BODY (&env,result,CallContext*); closure14159B770 slot2=B8A910
 * adds8 to closure. Valid Note path builds native OBJECT from Note+0x80
 * via BCCCE0, stores tag OBJECT and retains result at+8. It is a structured
 * value, not a public C attrs struct or model-wrapper proof. Complete defaults,
 * overrides and ownership/temporary-state paths remain unverified.
 * RV LIVE structured-reads-v1/native-v1:451 normal-state attributes decoded
 * while owned on GUI thread67572. All compared leaf values match file;
 * 107 phoneme dictionaries omit file-only alt:0 (getter builder has no alt
 * field). Full file/schema equality FAILS in that retained native-v1 run.
 * RV LIVE structured-reads-v1/bridge-live-v1:451 attribute dictionaries now
 * serialize through bridge.call, match the owned native result and file
 * projection (107 saved alt:0 omissions explicitly recorded). Each outer
 * owned result cleanup observed on GUI thread; normal sample state only.
 * RV STATIC structured-boundary-v1/static-v1/0x140bccce0.json: eight
 * float override fields are emitted when not NaN; defaults and edit overlays
 * are distinct from explicit saved values. RV LIVE structured-boundary-v1/
 * {matrix-v1,matrix-sdk-v2}:12 notes exercise all8 numeric overrides, both
 * boolean flags, nonempty English/arpabet and four phoneme fields;451 total
 * attribute reads per run match file projection/native/bridge. No edit overlay
 * or general validation-boundary/undo proof.
 * No public structured SDK getter or complete leak/default/overlay proof. */
/* SCOPED LIVE build131585 note-attributes-v1/bounds-live-v1/replay-v1:
 * Native getAttributes after finite/qNaN setters returns top NaN overrides
 * omitted and phoneme first3 NaN fields omitted, but ALWAYS includes strength
 * as DOUBLE (positive quiet NaN bits7ff8000000000000 for tested input).
 * Own result decoded/cleaned after caller input release/poison. Existing
 * bridge JSON rejects this NaN with -32603/result encoding failed (2 observed
 * replies across setter/redo). This is a wire limit, not setter failure. */
/* RV SCOPED LIVE build131585 note-attributes-v1/pending-reads-replay-v1
 * (245),pending-replay-v1(276): seven owned getter results before/during/
 * after real C109B0/C104F0(index0,-1,1) brackets match file-backed canonical
 *72B attrs, including while Group+2C0=1,Note time flag1/clone nonNULL.
 * Clone attrs equal canonical here; differing values during temporary edits
 * remain unverified. Native getter owns/cleans each result on GUI86872. */
#define SV_VA_NOTE_GET_ATTRIBUTES       0x140bbe350ULL
/* RV STATIC build131585 note-attributes-v1/{static-v2,
 * registrations-v1,static-replay-v2}: BODY(env-cell,Var*out,CallContext*)
 * ->out; arity1/VOID, closure14159A2F0 slot2 B8B0A0 adds8 to closure.
 * Requires Note and DynamicObject input. Resolves actual parent Group,
 * rejects pending group+2C0 before writes; attached path prepares C109B0,
 * then BEA700 posts a host-built op viaD9B120, commits C104F0(index,-1,1).
 * Detached path skips group undo (static only for detached path).
 * Eight scalar overrides rTone..cPitchDispersion use tag.slot+20 ->float32,
 * stored Note+80..9C with no intervening BODY bounds; missing keys skip.
 * Guard metadata+0A==0 is not strict Number/String identity. Boolean flags
 * use slot+30 at+B1/+B0; language/phoneset Strings use slot+28 and owned
 * pointer swap at+B8/+C0. Detailed accepted-type behavior not live-proven.
 * phonemes uses array metadata+8 and slot+40, clears count then rebuilds20B
 * entries from DynamicObject elements; finite position/activity clamp0..1,
 * strength-1..1, leftOffset directly converts. Missing phonemes preserves.
 * SCOPED LIVE write-live-v2/write-replay-v1:5 arity1/VOID calls on selected
 * attached Note (full/sparse/empty-object/already-empty-array/explicit sparse),
 *9 actual C undo/redo steps and15 official getAttributes checks. Raw fields
 * match fixed inputs/file baseline, own input refs released/poisoned before
 * readback; session finish/retention and dirty stamp follow history. Empty
 * no-change input creates no undo action; sparse/full restore via undo.
 * Source/copy unchanged, final native reopen restores model/clean history.
 * SCOPED LIVE clear-live-v1/clear-replay-v1 (525 checks):3 setters/4 history/
 *8 official reads prove missing phonemes preserves2 records without undo;
 * explicit empty array clears2->0, undo restores2, redo clears0, undo/seed
 * undo restore baseline. Other attrs/model preserved; final clean reopen.
 * No public C attrs writer, per-observer callback/paint/audio proof;
 * SCOPED LIVE bounds-live-v1/bounds-replay-v1 (507 checks):2 setters/4 C
 * history/7 bridge getters plus2 native getter-bit records. Fixed finite
 * top8 values within -5.75..5.5 store unchanged; leftOffset +/-2.5 unchanged,
 * position/activity -2/+2 ->0/1, strength -2/+2 ->-1/1. Canonical positive
 * qNaN resets8 overrides and4 floats in each of2 records to7fc00000;
 * GUI invalid exception was masked (MXCSR observed), no host FP-mode change.
 * Undo/redo and clean reopen pass. Own-process captured SSE bytes also test
 * +/-infinity and negative zero; those are NOT live mutation coverage.
 * detached/real pending, aliases, signalingNaN/payloads/infinity/rounding/
 * subnormals/invalid tags,
 * failure/OOM/temporary-state behavior remain open. */
/* RV STATIC+SCOPED LIVE build131585 note-attributes-v1/rejections-static-v1,
 * rejections-static-replay-v2 (30), extended original throw RTTI chain in
 * rejections-static-v3/rejections-static-replay-v4 (39),
 * rejections-live-v2/rejections-replay-v1
 * (281): arity0/2 and nil/false/true/number/String root inputs reject inside
 * official Lua pcall with InvocationError(methodName=setAttributes). Exact
 * Chinese messages retained. All-before/all-after selected raw attributes,
 * captured model/current/history remain identical; Lua continues, SDK source
 * returns OK and explicit finish completes. Root validation precedes prepare.
 * This is not a callable MinGW exception boundary: Lua env slot7 constructs
 * the error table and ultimately uses MSVC C++ lua_longjmp* throw. Never call
 * this invalid-input path directly through the diagnostic thunk ABI.
 * No malformed native tag/pointee, invalid self, pending, field coercion or
 * per-rejection model snapshot proof. First controller failed on English-only
 * text expectation; original seven Chinese errors and native state retained. */
/* SCOPED LIVE build131585 coercions-live-v1/coercions-replay-v1 (958):
 *5 official setters,10 C history steps,16 official reads on same selected
 * attached Note. Fixed NUMBER/BOOL/STRING/VOID fields convert as admitted:
 * top8[-7,1,-.625,0,9,0,2.75,.5], muted(String yes)=1, even(NUMBER0)=0,
 * language(NUMBER42)="42", phoneset(VOID)=""; owned String persists after
 * input refs release/poison and through undo/redo. Two converted phonemes
 * apply existing bounds. Nonarray BOOL phonemes preserves2 and full history;
 * mixed NUMBER+object input produces1 defaulted record (NaN,NaN,NaN,1;word4=0);
 * NUMBER+VOID array clears2->0. Each change undo/redo/undo passes, seed undo
 * and native reopen restore file baseline/clean history. No arbitrary text
 * grammar, malformed native tag/pointee, pending/temporary or callback trace. */
/* SCOPED LIVE build131585 detached-reads-live-v2/reads-replay-v3(228),
 * detached-live-v1/detached-replay-v2(679): three SDK factory defaults match
 * ctor/getter; two valid detached full attribute calls return VOID, preserve
 * captured project/history/dirty and their own input refs release/poison.
 * Group prepare/commit are skipped without parent; notify still executes,
 * statically missing-root path disposes the op descriptor. One configured
 * Note transfers to the sample's empty main group via actual C add; attached
 * and redo-resolved Note retain all8 floats,2bools,2Strings,2phoneme records.
 * C undo/redo/undo and native reopen restore clean sample. SDK end reports
 * envNULL; subsequent snapshot's cold root read rebuilds a session, then
 * controller finishes it. No post-discard pointer read, atomic/free trace,
 * real pending/temporary-state or per-observer/audio proof. */
/* RV SCOPED LIVE build131585 note-attributes-v1/pending-live-v2/replay-v1
 * (276): real Group pending1 rejects valid Lua sparse numeric and phoneme
 * array objects via official pcall (InvocationError/setAttributes, localized
 * unfinished-edit message). Lua empty table instead fails root input type;
 * historical diagnostic label empty-object does NOT mean DynamicObject.
 * C pitch guard returns NOT_READY before newUndoRecord. Four native getters
 * and full before/after model/history remain unchanged; commit clears real
 * clone/flag/counter, then finish. pending-live-v1 retains controller's false
 * same-message assumption; no model/ABI failure. Nested/OOM/differing
 * canonical-versus-snapshot attrs/per-callback/audio still unverified. */
/* RV CURRENT APPLICABILITY build131585 attributes-current/consumers-complete:
 * dictionary producer/read/write headers match compiled pending-native-build-v1,
 * except equivalent exact0/1 arity guards. Complete thunk code stays equal
 * except intern visibility; used layouts/signatures/closure pointers preserved.
 * Original read/full-sparse/clear/coercion/bounds/history records replayed in
 * note-attributes-v1/current-*-replay-20261019; full functions/bounds match IDA.
 * Not a public typed C attributes API or generic nested JSON-input contract.
 * Detached/pending records retain original C-owner/build scope; current scalar
 * and factory paths have their own acceptance. No new host calls or hooks. */
#define SV_VA_NOTE_SET_ATTRIBUTES       0x140bba3b0ULL

#define SV_VA_GROUP_GET_NAME            0x140bb26b0ULL /* RV PARTIAL: BODY, host String; G1 NoteGroup_getName, L2 28 library + 11 main groups. */
/* RV STATIC build131585 name-setters-v1/static-v1..v4 + registrations-v1:
 * BODY(env-cell,Var*out,CallContext*) -> out, arity1/VOID. Unwrap/cast Group,
 * Var string conversion slot+28h produces owned String consumed by C0E440.
 * Core assigns Group+38h, posts name event, history1 builds separate action.
 * INDIRECT LIVE live-v1/live-replay-v1 + shared-live-v1/shared-replay-v1:
 * public C now uses typed GUI HostSetter/official closure, implicit/explicit/
 * cold sessions; empty-note main(name main), nonempty/shared library groups,
 * UTF8/empty/NULL-as-empty/equal/1536B, caller freed, undo/redo/undo pass.
 * Equal adds history; all3 shared aliases restore. No arbitrary lifetime or
 * real pending/per-atomic ownership proof; setup/span failures isolated.
 * CURRENT 2026-10-19: name-setters-v1/current-{shared-}reuse-final-20261019
 * replays both actual C matrices. Wrappers/readers/FLS/session are unchanged;
 * reachable shared-owner tokens match after excluding Playback/TimeAxis-only
 * branches; fixed1 catalogue/slot2 preserved. No duplicate live mutation. */
#define SV_VA_GROUP_SET_NAME            0x140bb1230ULL
/* CURRENT layout-remainder: all four aliases below are registered script
 * BODY(env-cell,Var*out,CallContext*), not raw NoteGroup* functions. Complete
 * original registration/slot2 chains match remaining-catalogue/static-v1. */
#define SV_VA_GROUP_GET_NUM_NOTES       0x140bb1f80ULL /* RV PARTIAL: BODY, int32 count; G1 NoteGroup_getNumNotes, L2 empty/nonempty. */
#define SV_VA_GROUP_GET_NOTE            0x140bb21b0ULL /* RV PARTIAL: BODY, wrapped Note; G1 NoteGroup_getNote, L2 451 valid 1-based indices only. */
#define SV_VA_GROUP_ADD_NOTE            0x140bb0ce0ULL
#define SV_VA_GROUP_REMOVE_NOTE         0x140bb0a40ULL
/* RV STATIC build131585 group-scale-v1/{static-v1,dependencies-v1/v2,
 * registrations-v1,static-replay-v3}: BODY(env-cell,Var*out,CallContext*)
 * -> out, arity1/VOID; closure141599628 slot2 B8CB70 adds8 to closure.
 * Requires BOTH type/root keys; each tag metadata byte+0A must be zero.
 * This is NOT String identity (STRING/NUMBER/OBJECT/VOID all have zero).
 * Values pass through String conversion slot+28 before the two parsers;
 * detailed accepted-type behavior remains unverified (tag-flags-v2 and
 * static-replay-v3). Missing keys skip. Malformed/nonobject input is not
 * admitted: code can dereference an unchecked DynamicObject cast.
 * Consumes independent String references through the two parsers, writes
 * paired int32 values at Group+298/+29C, emits24B14159DC40 viaD9B120(...,0).
 * No undo preparation/action construction in this BODY; notification-side
 * effects, pending edits and actual undo/validation behavior remain unverified.
 * Not a raw(Track/Group*,C struct*) setter or an admitted public C writer. */
/* RV SCOPED LIVE build131585 group-scale-setters-v1/{static-replay-v1(68),
 * reads-replay-v1(340),replay-v1(3180)}:379 arity1/VOID diagnostic closure
 * calls;360 canonical pairs cover all15 types x12 roots on one library and
 * one inline main Group. Fixed two-key owned String input released/poisoned
 * before394 official native getter results. Missing either key skips all;
 * unknown type/root independently fall back0,empty Strings giveMajor/C.
 * No action/stamp change for tested scale calls; a separate C Note pitch
 * action undo/redo/undo leaves Dorian/F# unchanged. Do not invent scale undo.
 * Real Note pending1 allows HarmonicMinor/A; commit clears Note clone/flag/
 * counter,scale persists until official restore. Final sample native reopen
 * and source/copy hashes pass. Not arbitrary field coercions,malformed root,
 * callback/render/audio/OOM/lifetime proof; no public C writer promoted. */
#define SV_VA_GROUP_SET_SCALE           0x140bb1460ULL
/* RV SCOPED LIVE build131585 scale-coercions-v1/static72,read643,write1938:
 *8 valid field tags STRING/NUMBER/INT64/DOUBLE/BOOL/VOID/OBJECT/ARRAY pass
 * metadata0A and convert viaString slot28. 72 read-only +128 pre-write
 * conversions,130 setters/134 getters on library/main-reference targets.
 * Each of64 typed/alias tests follows distinct Dorian/F# seed. Fixed
 * nonString values convert to unknown/empty text then enums0,not rejection.
 * Type mixed case normalizes; tested space/CJK type names and lower-case/
 * flat/Unicode-sharp/spaced roots fall back0. All own refs released, inputs
 * unchanged then poisoned; captured transactions/model restored. Not all
 * grammar,payloads/nonfinite/pointers/refcount/OOM or Lua root conversion. */
/* Diagnostic-only closure TABLE, not a callable entry or catalogue addition.
 * RV STATIC build131585 group-scale-setters-v1/static-v1:24 original bytes,
 * slot2=B8CB70 adjusts closure+8 before BB1460(env-cell,out,context).
 * Fixed typed DynamicObject/String admission required before live setter;
 * malformed nonobjects are not safe error probes. Generated SDK catalogue
 * deliberately does not expose this setter yet. */
/* RV CURRENT APPLICABILITY scale-current/consumers-complete (2026-10-19):
 * scale dictionary/owned-result consumers match scale-coercions-v1 compiled
 * helper except equivalent fixed arity checks; current thunk/ABI preserved.
 * Original pair/valid-field-coercion/history records independently replayed;
 * official setter adds no undo and does not rewind with Note undo/redo.
 * No public typed C writer or new generated catalogue entry is implied. */
#define SV_VA_GROUP_SET_SCALE_TABLE     0x141599628ULL
/* Same live batch: direct sv_thunk_invoke uses this TABLE only after separate
 * fixed RTTI/String admission. Actual VOID/cleanup and getter/history states
 * verified; table is still absent from the maintained public bridge catalogue. */
/* RV STATIC+LIVE-READ build131585 group-scale-v1/{static-replay-v3,
 * read-live-v2,read-replay-v1}: BODY(env-cell,Var*out,CallContext*)
 * -> out, arity0; closure14159BC40 slot2 B8CAC0 adds8 to closure.
 * Resolves typed Group, passes embedded pair+298 to BCBC00, returns owned
 * OBJECT dictionary {type:String,root:String}, retaining it at object+8.
 * Not an array of pitches or a scalar C getter. Type names cover enum0..14;
 * root uses a separate host name vector.140 official closure getter reads
 * (28 library+42 reference groups per fixture) match file values across all15
 * type enums at root C.5 GUI native snapshots verify typed fields and captured
 * model/history preservation; byte-exact sample reloaded, handles freed.
 * ROOT EXTENSION group-roots-v1/{static-replay-v1,read-live-v1,
 * read-replay-v1}: another140 reads/5 GUI snapshots cover12 canonical root
 * enums0..11 across15 mixed types, including11 nonzero-root main groups.
 * File/native pair/official dictionary agree; sample restored. This is not
 * all180 pairs or alias/invalid-root/temporary-edit/allocation-failure proof.
 * No new public typed C scale getter; setter remains separately unverified. */
/* RV SCOPED LIVE same scale-setters batch:4 admission +394 write/history
 * owned results, enum/file/input parity incl all180 canonical pairs on two
 * Group ownership paths,unknown-name fallbacks and real pending1 readback.
 * Each result is decoded and released on GUI86872. No arbitrary invalid
 * stored enum, arbitrary String conversion or general stale-object proof. */
#define SV_VA_GROUP_GET_SCALE           0x140bb1a60ULL

#define SV_VA_TRACK_GET_NAME            0x140baa490ULL /* RV PARTIAL: BODY, host String; G1 Track_getName, L2 11 tracks. */
/* RV STATIC same batch: BODY/env/result/context, arity1/VOID, typed Track.
 * Official string conversion -> owned String consumed by C0D960(history1).
 * Not void(Track*,char*) or scalar BODY. INDIRECT LIVE same name batch:
 * actual worker C Track6 through typed GUI owner, borrowed text copied before
 * return; Unicode/control/empty/NULL/equal/1536B, cold/explicit, full model,
 * all11 colors and history restore. Typed/UTF8 refusals pass. Adjusted/span/
 * setup failure cleanup is isolated-test evidence; real lifetime unproved.
 * CURRENT applicability: name-setters-v1/current-reuse-final-20261019;
 * same bounded source/ABI equivalence as Group.setName above. */
#define SV_VA_TRACK_SET_NAME            0x140ba96f0ULL
#define SV_VA_TRACK_GET_NUM_GROUPS      0x140ba9b50ULL /* RV STATIC build131585 navigation-v1/static-v2: official argc0 BODY(&env,Var*out,CallContext*), returns int32 extra count+1, not int(Track*). navigation-v1/current-reuse-final-20261019 replays unchanged C count/index owners and file/official/GUI-worker/refusals; BODY not directly called by C navigation. */
#define SV_VA_TRACK_IS_BOUNCED          0x140ba9d80ULL /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}: BODY (&env,result,context), zero arguments; after Track RTTI copies byte+48h to BOOL result.11 official/C values agree; not bool(Track*). Current true/false and nonundoable setter proof below; no serialized file oracle. */
/* RV STATIC build131585 mixer-setters-v1/static-v1/bouncedBody:
 * BODY(env-cell,Var*out,CallContext*) -> out; arity1, boolean conversion,
 * typed Track. Only changed byte+48h emits24B14159D980 throughD9B120.
 * No Mixer prepare/commit or host undo action. VOID result. Registration
 * BAA920 literal/table141599740 verified separately. INDIRECT LIVE live-v1 /
 * live-replay-v1: actual C changed/equal do not advance history; undo/redo
 * of a prior gain action leaves bounced flipped; C restores it, cold wiring
 * and explicit equal-session retention pass. GUI owner skips newUndoRecord.
 * No per-observer/repaint trace, arbitrary lifetime or audible proof.
 * CURRENT mixer-setters-v1/current-reuse-final-20261019 replays changed/equal
 * nonundo behavior; same reachable owner/defaults and fixed1 closure ABI. */
#define SV_VA_TRACK_SET_BOUNCED         0x140ba9210ULL

/* RV STATIC build131585 automation-ranges-v1/static-v1: BODY(env-cell,
 * Var*out,CallContext*)->out, arity2; closure table14159B258/entryB8B620
 * adds8 to env. Two tag+18 conversions produce signed int64 begin/end;
 * end=max(begin,end), begin unchanged. BE48C0 collects inclusive bounds
 * from tree50/count58, flag1 permits selected-tree merge only after base
 * count nonzero. Returns owned ARRAY of owned [INT64,DOUBLE] pairs with
 * float32 node values promoted. Existing catalogue retained, no new mapping.
 * SCOPED LIVE automation-ranges-v1/live-v1/replay-v1(1732):8 curves,
 * all7 distinct nonempty sample curves/84 saved points plus empty main;
 *13 endpoint cases each,208 native INT64 calls and104 bridge calls.
 * Inclusive exact endpoints,empty gaps/outside/negative/zero and reversed
 * end normalization match file; actual exported C full reads stay exact.
 * ARRAY owner cleanup passes,model/history/source-copy unchanged. No
 * selected overlay,arbitrary numeric tags/huge limits,per-free/observer proof.
 * getAllPoints BODY BB7C80 remains distinct; this adds no public range API. */
#define SV_VA_AUTO_GET_POINTS           0x140bb8110ULL
/* RV STATIC build131585 automation-setters-v1/static-v1..v3: BODYs, not
 * scalar C setters. add arity2 converts INT64 and DOUBLE->float(XMM2),
 * calls BE40C0 with R9B=1, returns BOOL. False also covers changed existing
 * values: BE1900 returns the number of NEW keys, not all changed points.
 * remove accepts1..2 args: one INT64 blick -> BE2F30, NOT a point object or
 * index; two signed bounds -> [begin,max(begin,end)) BE3D80. Both return
 * BOOL. Public C remove(index) therefore needs GUI-local list resolution.
 * LIVE live-v1/sdk-replay-v1: actual public C add/new/update/no-op and
 * first/middle/last index removal,10 changes/14 no-ops/30 history/9 rejects.
 * Legacy caller-thread core was FAILED; repaired source uses closures via
 * shared GUI ownership. Attached two-bound removal is now covered by
 * automation-remove/product-live; removeAll by automation-clear/live. */
#define SV_VA_AUTO_ADD                  0x140bb7730ULL
/* RV build131585 automation-remove (2026-10-19): authoritative IDB and flat
 * image bytes agree for BODY BB7470..BB770F, closure B8B8E0 and table141599058.
 * BB7494 loads signed argc; >=1 at BB749B, <=2 at BB7516. Catalogue is now
 * inclusive1..2. Shared scalar C guard must accept known ranges; C still
 * resolves one point index to an INT64 blick within the GUI callback.
 * SCOPED LIVE automation-clone-crud-v1/{first-live-v2,representative-live-v1}
 * with independent {first-replay-v1,representative-replay-v1}: empty and
 * nonempty source, two held detached generations; add/update/single/range/
 * removeAll, source+sibling isolation, owned releases and full model/history
 * preservation pass. Detached writes have no project undo. Old failed
 * first-live-v1 is retained. Product deployment and automation-remove/
 * product-live now pass: actual exported C index removal/undo/redo/undo;
 * bridge and legacy two-bound half-open removal,0/3-arg pre-native refusals,
 * notifications, owned receiver release and complete sample/history restore. */
#define SV_VA_AUTO_REMOVE               0x140bb7470ULL
/* RV STATIC build131585 automation-interpolation-v1/static-v4:
 * BODY(env-cell,Var*out,CallContext*)->out,arity1. Scalar INT64 input or
 * ARRAY input follows tag metadata; scalar result DOUBLE holds promoted
 * float32. BE4CD0 effective float(Automation*,int64 blick,int32 mode inR8D)
 * despite inherited decompiler type omitting mode. get loads mode38;
 * getLinear passes0. Core prefers working80/count88 when nonempty, else
 * base50/count58; empty returns definition default. Endpoint extension,
 * linear,cosine(mode1) and mixed float32/float64 cubic(mode2,count>2).
 * SCOPED LIVE live-v2/replay-v1(10656):501 file-defined positions across
 *7 nonempty curves/84source points and empty pitchDelta,1002 native get
 * plus1002 native getLinear/1002 bridge scalar values match source-only
 * captured-precision oracle bit-exactly.216 positions differ cubic/linear;
 * endpoints/singleton/empty default0 pass. Working count0 throughout.
 * Working state was outside that batch; see automation-transient-v1 below.
 * Huge limits remain unproved;
 * original live-v1 was blocked by wrongly gating mutable definitionString
 * pointers before any GUI/business call. getLinear/method VAs are BODYs. */
/* RV STATIC+SCOPED LIVE build131585 automation-vectors-v1:
 * static-v1/static-replay-v2 prove ARRAY tag40 header access,733020 element
 * copy via tag60 and temporary cleanup via tag58. Integer copy is a qword
 * move, integer cleanup is ret. live-v1/replay-v1 cover8 saved curves,
 * empty/singleton/all/reverse/duplicates/513-element INT64 arrays:
 *192 native vector results/20648 values and192 real Lua table results/
 *20648 values match independent file oracle and previous scalar results.
 * Native result ARRAY owners/storage are distinct, released once; borrowed
 * input header/children stay byte-identical.32 bridge ARRAY args rejected
 * with -32602 are wire parse_args limits, not host ABI failures. No mixed
 * child ownership, escape, concurrent lifetime or individual-free proof. */
#define SV_VA_AUTO_GET                  0x140bb89a0ULL
/* RV SCOPED LIVE build131585 automation-transient-v1/live-v1/replay-v1
 *(4098): partial2/all4 existing keys, stage/two nonzero shifts/commit and
 * undo/redo/undo.16 GUI phases,1792 native get/getLinear scalar values
 * match file-derived full working map and captured precision. Working80
 * wins while count88>0, even all-selected/base58==0. By contrast actual C
 * getAllPoints and official getPoints expose empty lists in three all-
 * selected phases because their base-count early guards fire. Preserve
 * this official distinction; do not synthesize hidden list entries.
 * Full sample/current/history restored by native reload; no full GUI
 * drag-controller, parent pending, collisions/clamps, working vectors,
 * individual-free, general observer or audio proof. */
#define SV_VA_AUTO_GET_LINEAR           0x140BB85F0ULL
/* RV STATIC+SCOPED LIVE build131585 automation-modes-v1:
 * static-v1/static-replay-v1(30): mode1 cosine branch uses float32 ratio,
 * promoted double times captured pi3.1415926535 (not full math.pi), native
 * cosine, double(1-cos)*0.5 then float32 weight and float32 lerp. File mode
 * parser returns0 linear/1 cosine/2 cubic and loader stores int32 at38.
 * live-v1/replay-v2: two reduced fixtures retain43 original Notes and all
 * voice/ref/point data, mode0/1 each cover4/25/1/0-point curves.362 scalar
 * positions,1448 native/724 bridge results exact to file/precision oracle,
 * including zero sign;57 mode1 positions differ from forced linear.
 * Actual mode enum/String0/1 and16 owned mode String cleanup pass. Native
 * project-open restores byte-exact sample copy, full model/history clean.
 * Read fixture proof only: no runtime mode setter, mode1 vectors, working
 * tree, arbitrary huge values, individual free, observer/audio proof. */
/* Same BODY(env-cell,Var*out,CallContext*)->out, but arity0. Returns owned
 * String mapping mode38 to linear/cosine/cubic. Scoped16 native releases
 * and8 bridge reads cover actual enum2/cubic. automation-modes-v1 adds
 *16 native owned String reads/releases and8 bridge reads for enum0/1. */
#define SV_VA_AUTO_GET_INTERPOLATION    0x140BB8D50ULL
/* RV STATIC build131585 automation-clone-v1/static-v2/static-replay-v2(77):
 * BODY(env-cell,Var*out,CallContext*)->out,arity0,owned Automation OBJECT.
 * Fresh registration BB9B90 table141598D88/closureB8B200 adds8 to BODY.
 * Allocates144B then BE39D0 copy: detached provider0/four empty trees;
 * BE2EA0 copies mode38/type40,retains suffix48,copies BASE50 via76A290/
 * recursive7698B0 plus metadata30. No overlay/working assignment here.
 * Native wrapper via env slot1(BCE860), retained OBJECT result; value-slot
 * cleanup70A520 decrements ref, deletes wrapper via slot0 when last.
 * Reuse existing catalogue; not raw Automation*(Automation*) or public C
 * clone API. SCOPED LIVE automation-clone-v1/reads-replay-v2(2530):8source
 * curves/84points,32clones/two generations,336actual C clone points and704
 * source/clone scalar values match file; detached typed raw objects and
 * independent sentinels/roots, owned wrapper releases0 and cleared slots.
 * transient-base-replay-v1(4099)/transient-replay-v2(19250): partial2/all4
 * selected keys,16phases/40clones/8960source+clone scalar values. Clones
 * copy BASE only, not visible selected merge or logical working map;
 *6empty clones with source working4,1206clone scalar differences.2commit/
 *4undo/2redo and native clean reopen restore source/model/history. No clone
 * mutation, bridge-clone, invalid input, per-free or full lifetime proof. */
#define SV_VA_AUTO_CLONE                0x140bb9940ULL
#define SV_VA_AUTO_GET_TYPE             0x140bb9700ULL /* RV PARTIAL A1: BODY converts ID at+0x40/+0x48 to String; 351 curve types match via bridge. Not a scalar C getter. */

#define SV_VA_PROJECT_GET_FILE_NAME     0x140ba0a80ULL /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,retention-live-v2}: BODY(env-cell,result,ctx), closure+8 trampoline; retained String from Project+178h, ASCII/Unicode exact path. Not const char*(Project*). */
#define SV_VA_PROJECT_GET_DURATION      0x140ba0850ULL /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}: BODY(env-cell,result,ctx), RTTI then BF0690; all42 clip/note/audio ends vs file, audio tolerance1blick. Not int64(Project*). */
#define SV_VA_PROJECT_GET_TIME_AXIS     0x140ba0cd0ULL /* RV STATIC+LIVE build131585 scalar-boundary-v1: zero-arg BODY(&env,result,CallContext*) wraps embedded project+48h. Four cases compare official path and actual exported C pointer on typed GUI receiver; no pointer-lifetime proof. */
#define SV_VA_PROJECT_GET_TRACK         0x140ba0590ULL /* RV STATIC build131585 navigation-v1/static-v2: official argc1 BODY(&env,Var*out,CallContext*), checked index/base then wraps Project+C0 slot, not Track*(Project*,int). parent-navigation-v1/current-reuse-complete-20261019 replays unchanged C borrowed navigation/worker/typed child/refusals; no new direct BODY call. */
/* RV STATIC+LIVE build131585 object-creation-v1/{entry-static-v1,
 * c-live-v4,c-replay-v1}: BODY(env-cell,Var*out,CallContext*), one Track
 * object. Requires detached Track; extra Ref target UUIDs must be in library.
 * Returns NUMBER nativeIndex+LuaBase1, NOT VOID. Actual C empty/populated
 * attachment, ownership transfer, end survival and undo/redo/undo covered;
 * redo C175D0 reconstructs Track/main group with fresh UUID (redo-uuid-static-v3).
 * No arbitrary clone/project/lifetime/notification-render coverage. */
#define SV_VA_PROJECT_ADD_TRACK         0x140b9f300ULL
/* RV CURRENT LIMITED C object-creation-v1/current-product-live-20261019:
 * production sv_add_track calls public C create/add inside its GUI bracket;
 * Unicode Track, C/official main-ref readback, undo/redo/undo and complete
 * reopen/model/history0/0 restoration pass (current-product-replay-final-20261019).
 * This is not a direct worker factory or individual ownership/register trace. */
/* RV STATIC build131585 track-removal-v1/static-v1: BODY(env-cell,Var*out,
 * CallContext*), exactly one index; typed Project, subtract env indexBase,
 * require0<=index<Project+CC count, core BEF3E0(project,index,history1), VOID.
 * Closure141599358 slot2 B8FE50 adjusts closure+8. Not raw(Project*,index).
 * Old public C consumer FAILED GUI/type/upper-bound/session requirements and
 * was not live-called. Replacement sv_track.c uses checked GUI/official
 * closure path. LIVE live-v1/verification-live-v1:3 actual C removals at0/6/10,
 *5 rejects before BODY/core, official first-Track reference,12 history steps;
 *VOID result and native indices/history match, all attached Note fields and
 *full pre-reload library match file. Not dirty-indicator/FX/database/last
 *remaining Track/pending edits/foreign Project or generic stale safety.
 * Subsequent last-track-live-v1 FAILED official single-track remove before
 * any actual C last-track call. VEH A853D4/RDX0/read441, PID later absent.
 * STATIC last-track-fault-static-v1: removal of current Track with no vocal
 * survivor can send NULL to activateTrack. SDK preflight returns NOT_READY;
 * that guard differs from fatal Lua behavior. Subsequent native LIVE
 * boundary-native-live-v2/replay-v1: single/mixed no-vocal-survivor C removal
 * rejected implicit/explicit,9 total rejects;4 valid C removals and12 history
 * steps pass.34 steps/68 snapshots/23332 Note fields vs file; all loaded BODY/
 * core/listener/activate/getter bytes match. No hooks/dirty/FX/render proof.
 * RV 2026-10-19 track-final-contract/static, whole bytes match original:
 * C7C100 track-header context menu C7C423..478: instrumental target enables
 * Delete Track, otherwise count Track+441h==0 and require count>1; additional
 * mode byte/header-state gates may disable/omit the command. C7C507 passes
 * availability in R8B to 10BAFC0, stored in144B menu item+84h and preserved
 * by10B9F90; action table1415A13D8 slot2 C7A040 calls BEF3E0 with history1.
 * This path supplies no replacement Track and disables the last vocal case.
 * Existing SDK NOT_READY guard is containment of the host's fatal Lua
 * boundary, not support for zero-vocal transitions. Reused native boundary
 * evidence and unchanged removal consumers: boundary-reuse-20261019-v4. */
#define SV_VA_PROJECT_REMOVE_TRACK      0x140b9f060ULL
#define SV_VA_PROJECT_NEW_UNDO_RECORD   0x140ba1370ULL /* CURRENT layout-remainder: script BODY, not raw Project core D9A9F0. */
/* RV STATIC build131585 selection-controller-v1/navigation-static-v2:
 * (document, track, uint8 flag, optional ref), not
 * (project, track). C2 editor_track_invoker @140B9683C..84C supplies env+8,
 * R8=R9=0; track_activate_core consumes +0x2720/R8B/R9. Official setter
 * sends a native view-selection notification; no direct SDK call remains.
 * Old two-argument Project* consumer was disproved. LIVE live-v2 observes
 * all4 inputs onGUI50972 across11 C track requests. Instrumental track
 * activation is ignored while a vocal current track exists; official VOID
 * success is not proof the target became current. SDK adds no undo boundary;
 * pre-existing edit finalization is not covered by this normal-state test.
 * RV last-track-fault-static-v1: NOT NULL-safe when current slot+2720h is
 * nonNULL: A853D4 reads byte[newTrack+441h]. Document listener A80D13 may
 * pass NULL after deleting current with no noninstrumental survivor. Matches
 * last-track-live-v1 VEH read441/RDX0; final exit code/unwind unavailable.
 * Subsequent boundary-native-live-v2/replay-v1 verifies C rejects that state
 * in single/mixed fixtures; no repeated official fatal call or new hook trace. */
#define SV_VA_PROJECT_SET_CURRENT_TRACK 0x140a853b0ULL

/* RV STATIC same batch: BODY(&env,result,CallContext*), one wrapped Track/Ref
 * and typed MainEditor self, NOT native scalars. B972F0 registers generated
 * closures14159BB60/14159A650. Group verifies project/activates parent track,
 * then AA30D0 focus. LIVE live-v2:59 C calls/11 tracks/42refs, two cold setups,
 * sixNULL/wrong-type rejections, distinct GUI self/argument wrapper/cells;
 * C/file/official UUID+offset agree. Instrumental activation/focus limits stay.
 * RV CURRENT 2026-10-19 editor-current: whole bytes/IDA bounds/notes agree;
 * unchanged selection, fixed arity1 and extracted OBJECT/VOID owner admit
 * old C/readback/restore. Foreign/stale only isolated; no pending-edit proof. */
#define SV_VA_EDITOR_SET_CURRENT_TRACK  0x140b964f0ULL
#define SV_VA_EDITOR_SET_CURRENT_GROUP  0x140b96010ULL
#define SV_VA_EDITOR_GET_CURRENT_TRACK  0x140b96e70ULL
#define SV_VA_EDITOR_GET_CURRENT_GROUP  0x140b96c20ULL
#define SV_VA_EDITOR_FOCUS_GROUP        0x140aa30d0ULL /* RV STATIC+LIVE selection-controller-v1/{focus-static-v1,live-v2}: editor,int32 reference index,uint8 flag0;42 C group requests observe inputs onGUI, main0/extras1..N file UUID+offset. Instrumental target can focus current vocal main; not directly SDK-called. */

#define SV_VA_MIXER_GET_GAIN_DB         0x140ba7bb0ULL /* RV STATIC+LIVE build131585 scalar-boundary-v1: zero-arg BODY returns double Var dB. C getter/official/file agree incl -24,+24 and fractional values; model load/read, not effective DSP/setter proof. */
/* CURRENT 2026-10-19 build131585 Mixer scalar applicability:
 * mixer-setters-v1/current-reuse-final-20261019 + current-boolean-reuse-final-20261019
 * replay actual C gain/pan/mute/solo/history/refusals and all26FX preservation.
 * Wrappers/session/defaults and reachable owner match; added Playback,
 * TimeAxis and Group-only span guards cannot execute for these fixed callers.
 * Inclusive catalogue still admits exactly1 at the same table/slot2.
 * No new live pending/atomic ownership/observer painting/audio proof. */
/* RV STATIC build131585 mixer-setters-v1/static-v1/gainBody,static-v2:
 * BODY(env-cell,Var*out,CallContext*) -> out, arity1/VOID, typed Mixer.
 * Prepares owned208B snapshot at+C8 throughC11CF0; converts Var to double,
 * finite inputs clamp[-24,+24] into+38h; C11B30(mixer,byte1) records history
 * and publishes changes, then clears snapshot. SDK rejects invalid values
 * instead of native clamping. GUI owner now validates adjusted span/pending.
 * INDIRECT LIVE live-v1/live-replay-v1: actual C -24/+24/-3.25 and FX-varied
 * +4.125; equal calls advance cursor, undo/redo/undo restores captured content
 * and all26FX values. Cold wiring/implicit finish/explicit retention and
 * NULL/type/domain refusals pass. Real pending/atomic/lifetime/audio unproved. */
#define SV_VA_MIXER_SET_GAIN_DB         0x140ba7080ULL
#define SV_VA_MIXER_GET_PAN             0x140ba7980ULL /* RV STATIC+LIVE same batch: BODY returns double Var; C/file/official agree incl -1,+1 and signed fractions. Not double(Mixer*) or a setter contract. */
/* RV STATIC same batch panBody: same effective BODY/arity1/VOID and Mixer
 * snapshot pipeline, double finite clamp[-1,+1] stored+40h. NaN handling
 * is not inferred from decompiler comparisons; C rejects nonfinite inputs.
 * Generated closure table14159AF40 is not this BODY entry. INDIRECT LIVE
 * same batch live-v1/live-replay-v1: actual C -1/+1/.375 and FX-varied -.625,
 * equal cursor advance, undo/redo/undo, explicit/implicit and preserved FX.
 * Invalid bounds/NaN/Inf rejected by C before native; same limits as gain.
 * Current applicability and raw replay: current Mixer scalar note above. */
#define SV_VA_MIXER_SET_PAN             0x140ba6e10ULL
/* RV STATIC build131585, curve-load-v1/properties-static-v1:
 * zero-arg BODY (&env,result,CallContext*), TrackMixer cast then builder
 * C56AA0(result,mixer+0x58). Closure141599090 slot2=B8E850 adds8 to closure;
 * BA7DD0 constructs this closure under name getFxParams. At static-stage the
 * catalogue omitted it; public live getter remains UNSUPPORTED. General result
 * schema, live registration in every environment and undo remain unverified.
 * RV LIVE structured-reads-v1/fx-native-v1: official closure invoked in an
 * observed mixer getter GUI context (same env/self), owned result decoded
 * then cleaned via verified value-slot ABI. All11 complete FX objects match
 * file,400 comparisons; does NOT establish public SDK/bridge FX support,
 * normal registration into every environment, setters or undo.
 * RV LIVE structured-reads-v1/bridge-live-v1: generated catalogue addition
 * (registration-v1/catalogue-v1) makes official zero-arg getFxParams reachable
 * via bridge.call. All11 full JSON dictionaries match owned native values
 * and saved file; outer result cleanup observed on GUI thread. This proves
 * the bridge path, not public sv_fx_params_t schema parity or setters. */
/* RV STATIC build131585 structured-boundary-v1/static-v1/enum-evidence.json:
 * C56AA0 getter maps native reverb enum0/1/2 to clean/hall/room respectively.
 * Output mapping does not establish deserializer/setter validation bounds. */
/* RV LIVE structured-boundary-v1/{matrix-v1,matrix-sdk-v2}:11 distinct saved
 * FX configurations, enable masks covering each effect and all-on, signed EQ
 * gains, varied nonzero parameters, clean/hall/room all match full getter JSON.
 * Source voices/references unchanged; internal open then restore/survival pass.
 * This is load/read behavior, not setter/undo/audio or exhaustive bounds. */
/* RV STATIC build131585 fx-sdk-v1/{static-v1,static-v2}: fresh complete
 * body/trampoline/builder/filter bytes match flat RVA. C56AA0 emits 3 filter
 * objects (loop source+36..72 step12); C4FD10 emits freq/gain/q doubles.
 * Complete public snapshot is sv_fx_params_v2_t; legacy struct is incompatible.
 * RV LIVE fx-sdk-v1/sdk-live-v4: actual C worker exports, sample/FX variations;
 * all26 fields/filter order/types match file/official/raw200B C; validation,
 * getter/outer cleanup onGUI14388; cold begin/wire, NULL/wrong Track, guards
 * and retention pass. v1..v3 probe failures retained; v3 lost its allocation
 * owner, fixed without product changes. RV CURRENT fx-getter-current:
 * complete IDA/PE bytes/bounds/table, used ABI and exact0 admission retained;
 * current compiled public layout/raw C replay and FX/thunk objects equal
 * accepted fx-public C read/write objects. No stale/deleted/overlay/DSP proof. */
#define SV_VA_MIXER_GET_FX_PARAMS       0x140ba7750ULL
/* RV PARTIAL STATIC build131585 fx-setters-v1/{static-v1,static-v2,
 * registrations-v1,static-replay-v2}:55 independent raw-byte/numeric checks.
 * Official setFxParams registered at BA7DD0 via closure14159B5D8 slot2
 * B8ED20; closure+8 -> BODY BA42A0(env-cell,Var*out,CallContext*) -> out.
 * Long prologue checks nargs==1 atBA42EF/F3, outside old extractor's20-insn
 * window (its retained arity:null is not absence of an arity check).
 * Resolves typed Mixer TD1418B6660 and input DynamicObject, then prepare
 * C11CF0(Mixer*) before sparse nested dictionary writes, commit
 * C11B30(Mixer*,DL1), VOID result1415C0CC0. Not (Mixer*,sv_fx_params_t*).
 * Native writes through+C0h and owns snapshot+C8h; future callers must
 * establish pending guard/session and dictionary/ownership admission.
 * Legacy C setter remains UNSUPPORTED, generated catalogue lacks method.
 * static-replay-v3:69 checks additionally compare authority getter builder:
 * setter key eq vs getter postRoomEq; setter dryWet vs getter dryWetRatio;
 * setter reverb.type uses Var integer-conversion slot+10h while getter emits
 * clean/hall/room strings. Do not feed getter JSON back without translation.
 * Native room.size finite clamp5..30 also contradicts legacy C0..1 label;
 * no inferred units, legacy remapping or C API change follows from this.
 * OFFLINE numeric-fragments-v2:343 cases/15 raw arithmetic slices,745 checks
 * in a disposable child with synthetic frame/constants and appended RET;
 * no DAW/whole-BODY/argument-conversion execution. Actual float stores clamp
 * finite/Inf inputs at recorded bounds; quiet NaN remains NaN under recorded
 * MXCSR1F80. PositionX/Y conversion slices have no clamp. Other floating
 * modes, signaling NaN and full setter ownership/validation remain unproved.
 * PARTIAL STATIC input-static-v1/v2,input-tag-static-v1,input-replay-v3:
 *418 replay checks incl owned-child arithmetic. F3D2F0(Var*) uses getObject
 * tag+38h then DynamicObject RTTI; ARRAY tag returnsNULL, and RTTI(NULL)
 * returnsNULL. The filters branch stores that result inRBX, then reads+10h
 * without NULL admission after native prepare. Wrong array/table inputs are
 * therefore statically unsafe, not live rejection/crash tests. Supply a
 * DynamicObject keyed by canonical strings1/2/3, not the getter ARRAY.
 * A287D0 consumes narrow textRCX, supplies decimal10/signed1 to CRT parser,
 * returns int32EAX; inherited four-input prototype is not effective ABI.
 * No live setter, complete schema/bounds/NaN/temporary-state/undo or audio
 * proof; existing fx-sdk-v1 evidence proves reads only.
 * SCOPED LIVE input admission build131585 tree-admission-live-v1 and
 * tree-admission-replay-v1:7 native load/run/unload steps,97345 independent
 * checks. Full26-leaf/10-node/35-key tree, room/filter/reverb sparse trees
 * and empty root pass actual DynamicObject RTTI; raw32B headers, canonical
 * filter1/2/3 child pointers and scalar Var bits match requests. Own keys
 * released and own tree poisoned; captured11-track model/history retained.
 * NO setter call in that admission batch. Not global refcount/escape proof.
 * SCOPED LIVE invocation tree-setter-live-v2/tree-setter-replay-v1:
 *27 native steps/339 RPCs,378752 independent raw checks. Actual official
 * closure calls onGUI23376: full26-field change, all lower/upper endpoints,
 * equal-full, explicit sparse(size/filter2gain/reverbtype), empty root.
 * Exported C v2 and official getter match exact float32 values;6 VOID calls
 * preserve caller tree, release35/8/0 owned keys, leave pending+C8h zero.
 *18 actual exported C undo/redo/undo calls restore all captured tracks and
 * history/dirty stamps; equal and empty calls still make undo actions.
 * Internal reopen restores full captured model and empty history. SDK
 * commit counter includes newUndo bookkeeping: implicit2/explicit1, not
 * finish-only1/0. v1 failed that tool assertion; original+recovery retained.
 * Public legacy setter remains UNSUPPORTED; fixed diagnostic input only.
 * No invalid ARRAY, arbitrary copy/escape, pending/stale, signalingNaN,
 * per-callback notification, painting or audible DSP parity proof.
 * RV 2026-10-19 fx-public/static: fresh complete BODY, slot2 and table bytes
 * match the original image. Generated catalogue now includes arity1 method.
 * sv_mixer_set_fx_params_v2 translates the complete getter-shaped snapshot
 * into the same verified fixed input graph (sv_fx_input.h); shared C++
 * setter owner supplies GUI type/span/pending admission, undo boundary and
 * implicit notification finish. Exact stored float32 endpoints are valid
 * C inputs; other invalid bounds/nonfinite values are rejected before entry.
 * SCOPED LIVE fx-public/live/report.json: deployed exported C worker writes
 * full26 fields, stored-endpoint input and equal getter roundtrip; official
 * and C readbacks, undo/redo/undo and explicit/implicit session ownership
 * pass. Range/adjacent-outside-endpoint/NaN/NULL/wrong-type refusals preserve
 * model/history. Native sample reopen restores full captured model and clean
 * history; owned fixture files stay unchanged. Legacy schema remains
 * incompatible; flat RPC routes reject this method before native entry.
 * Earlier diagnostic-only scope remains historical. */
#define SV_VA_MIXER_SET_FX_PARAMS       0x140ba42a0ULL
/* Diagnostic-only closure identity, STATIC fx-setters-v1/static-v2 and
 * registrations-v1; prefix3, slot2 B8ED20 -> BODY above. Not an addition to
 * generated sv_thunk_tables.c and not standalone invocation admission.
 * Used only by the exact-owned fixed-tree probe after loaded-byte checks.
 * tree-admission-live-v1/replay-v1 checks actual loaded table/body bytes,
 * but deliberately never invokes this closure. Subsequent tree-setter-live-v2
 * /tree-setter-replay-v1 verifies6 normal arity1/VOID closure invocations;
 * generated catalogue/public legacy support unchanged. */
#define SV_DIAG_FX_SETTER_CLOSURE_TABLE 0x14159B5D8ULL

/* CURRENT 2026-10-19 build131585 playback-v1/current-control-reuse-final-v2-20261019:
 * exact current C read/control/dependency/session consumers and ABI match the
 * compiled control capture. Shared seek owner differs only by unreachable
 * TimeAxis deletion guard and equivalent fixed1 catalogue admission.
 * current-read-replay-v3-20261019/current-seek-replay-v2-20261019 replay
 * actual stopped C reads and seek/history/refusals/restoration against the
 * archived deployed DLL. Earlier getter guard moved into this header;
 * paused prefix is equivalent; added concrete-sample span is active-only.
 * current-head-replay-20261019 reuses active sample-counter brackets, and
 * current-observer-replay-20261019 reuses actual document/display consumption.
 * No new transport calls; loop0/pauseBehavior0, no waveform/pixels/every
 * callback, arbitrary audio lifetime or other mode coverage is asserted. */
#define SV_VA_PLAYBACK_PLAY             0x140b94d60ULL
/* RV 2026-10-19 initialization/static/playBody.json: whole B94D60..B94F73
 * matches authoritative IDA/original PE. Startup fingerprint only, no call or
 * universal ABI/voice/project readiness proof; FNV is not authentication. */
#define SV_HOST_INIT_CODE_BYTES        531u
#define SV_HOST_INIT_CODE_FNV1A64       UINT64_C(0x7ce86f833329a87e)
#define SV_VA_PLAYBACK_PAUSE            0x140b94b30ULL
/* RV SCOPED LIVE build131585 playback-v1/{seek-live-v2,seek-live-replay-v1}:
 * actual exported C seek uses official arity1/VOID BODY(env-cell,Var*out,
 * CallContext*) -> out; typed Playback on GUI. 16 seeks:6 changes/2 equal/
 * 8 refusals, exact double caches and four int64 sample positions agree.
 * Explicit/cold sessions and nextTransaction=0/history/dirty retained;
 * one Note seed undo/redo/undo and native reopen restore captured state.
 * 32 loaded ranges match authoritative bytes; raw replay270781 checks.
 * Paused fixture only; actual callback entry/exit and painting unobserved,
 * no playing/loop/audio/pending/stale/foreign-handle or extreme-range proof.
 * STATIC notification-static-v3/event-type: 40B event table14158F898 has
 * COL1415F7A78 -> TD1418AEA90. +18h seconds, word+20h=0100h; this is not
 * proof of opcode256. A7AE30 tests byte+21h separately as a flag.
 * D9B120(Playback*,owned event*,uint8 async=0), return ignored, builds an
 * owned path; invalid path drops event, otherwise D99CE0 synchronously
 * visits three listener lists then destroys event. Actual callbacks unobserved.
 * CCDDA0(component*,borrowed event*) ignored-return, RTTI seek branch tail
 * calls CCDA90; old merged CCDC30 boundary repaired from independent unwind
 * roots. Evidence notification-boundaries-v1,notification-static-v3 and
 * notification-event-fields-v1; UI update methods are MUTATING, not getters.
 * RV SCOPED LIVE notification-seek-live-v1/notification-seek-replay-v1:
 * five additional exported C seeks show doc last-seek blick and time-display
 * clock consuming4.25/8.5 seconds, equal/rejected retention and full restore.
 * Explicit-session snapshot already sees new consumer state before finish.
 * Indirect consumer effects only, not per-listener entry/exit or pixels. */
#define SV_VA_PLAYBACK_SEEK             0x140b94f90ULL
#define SV_VA_PLAYBACK_GET_STATUS       0x140b95260ULL
#define SV_VA_PLAYBACK_GET_PLAYHEAD     0x140b954d0ULL

#define SV_VA_PITCH_TO_FREQ             0x140b892d0ULL /* math/static: CallContext BODY, NOT double(double). Float32 input/output, CRT pow(double,double) internally. Shared C math stays host-free. */

/* Native C++ cores (unwrapped from Lua thunks 2026-10-16; trailing arg = undo flag,
 * host passes 1 -> Ctrl+Z parity. See docs/ARTIFACT_VERIFICATION.md section 12) */
/* RV STATIC build131585 note-collection-setters-v1/static-v1/removeCore:
 * effective ignored-return(NoteGroup*,int32 zero-based index,uint8 history),
 * RCX/EDX/R8B. Official BB0A40 bounds-checks first, passes1 and returns VOID.
 * Core records392B action773750 BEFORE removal, posts40B removal event and
 * (if nonempty)48B affected-range event throughD9B120, then calls removed
 * Note deleting-dtor(flags1). A raw Note pointer does not survive removal.
 * Action undo reinserts a NEW Note copied from snapshot, not the old pointer.
 * SDK now uses official closure through shared GUI setter; no direct-core
 * consumer remains. RV INDIRECT LIVE live-v2/live-replay-v1: existing first/
 * middle/last and newly populated sole-child C removal/history pass; loaded
 * whole core bytes match. Core signature remains static instruction evidence,
 * not register tracing. Real pending/arbitrary lifetime remain unproved. */
#define SV_VA_NG_REMOVE_NOTE_NATIVE    0x140c12660ULL
/* RV CURRENT INDIRECT C build131585 note-collection-setters-v1/
 * current-live-20261019 + current-replay-complete-20261019: index0 remove,
 * count-end refusal, implicit finish and undo/redo/undo pass. Reacquired
 * Notes after history; original core bytes remain equal. A separate owned
 * native reopen restores full model/history0/0 (current-cleanup-20261019).
 * This does not establish direct-core register or arbitrary lifetime safety. */
typedef void (*SvHostNoteGroupRemoveFn)(void* group, int32_t index, uint8_t history);
/* RV STATIC build131585 track-removal-v1/static-v1: effective inputs
 * (Project*,int32 zero-based index,uint8 history); return ignored by BODY.
 * history1 records1648B action via76DF60/Project.perform; then removes slot,
 * posts14159D010 throughD9B120, callsBECBB0, deletes removed Track flags1.
 * Invalid slot path dereferences NULL+44h: bounds are a required precondition.
 * C17520 actionRemove replays same core/history0. Old SDK worker core call was
 * removed. LIVE same batch live-v1/verification-live-v1 observes history1 on
 *initial removal,0 on redo, old Track flags1 deletion after synchronous post;
 *undo reinsert consumes holder and regenerates main UUID. 14159D010 is shared
 *with insertion notifications (oldTrack NULL); tag alone does not mean remove.
 *Do not infer void/bool from this core's logging return.
 * RV last-track-fault-static-v1 + last-track-live-v1 FAILED: valid indices
 * alone are insufficient. Current-Track deletion with no vocal survivor can
 * fault synchronously inside notification, before deleting-dtor/return.
 * empty-static-v1/BECBB0 skips both loops at count0; do not blame that update
 * for the observed A853D4 NULL read. Subsequent boundary-native-live-v2 C
 * normal/mixed success, four fatal-state preflight rejects,12 history steps
 * pass; full loaded core bytes match. No intentional fault replay performed. */
#define SV_VA_PROJ_REMOVE_TRACK_NATIVE 0x140bef3e0ULL
/* RV STATIC build131585 automation-setters-v1/static-v1/addOneCore:
 * effective uint8(Automation*,int64 blick,float value,uint8 recordUndo),
 * RCX/RDX/XMM2/R9B -> canonical AL. Owns/frees temporary16B point array.
 * BE1900 edits BASE tree only, definition-clamps floats (NaN not rejected),
 * no-op skips event/action; changed emits64B event then104B point action via
 * virtual+38 when requested. Existing-value updates return false despite
 * recording. SDK must reject invalid domain before host clamp and dispatch
 * GUI/session/history correctly. Consumer's void/unsigned/caller-thread ABI
 * was FAILED and has been removed. Current SDK uses the official closure;
 * this effective direct-core typedef is not a new direct-call authorization.
 * LIVE live-v1/sdk-replay-v1 proves the official-closure SDK path only:
 * negative/new/upsert,>2^53 blick,endpoints/no-ops/rejects/history. No direct
 * SDK core call, native atomic-refcount trace or arbitrary edit-state proof. */
#define SV_VA_AUTO_ADD_NATIVE          0x140be40c0ULL /* Current closure caller admission: automation-add (2026-10-19), not a direct core call. */
/* CURRENT layout-remainder: RCX/RDX/XMM2/R9B inputs, AL bool; complete
 * native core/caller unchanged. Expanded cores-live-v1 directly called it on
 * an owned cleared Automation clone with record0: one exact point, then release;
 * cores-replay-v1 independently replays raw output. Attached model untouched. */
typedef uint8_t (*SvHostAutomationAddFn)(void* automation,int64_t blick,float value,uint8_t record_undo);
/* RV STATIC build131585 timeaxis-crud-v1/{static-v1,cores-static-v1}:
 * These are script BODY functions (env wrapper, result*, CallContext*),
 * not direct TimeAxis* cores; generated table slot2 invokers add8 to closure.
 * ADD_TEMPO arity2 converts int64 blick/double BPM to a24B descriptor.
 * C07610 INSERT returns index/-1; BODY calls C074A0 UPDATE only at index0,
 * not on duplicate(-1). Prior generic upsert claim is disproved statically.
 * REMOVE_TEMPO arity1 returns a BOOL Var from C07380(axis,int64,undo=1).
 * Full BODY/core bytes match flat-RVA input. LIVE live-v2 and extension-v1,
 * independently replayed: real C/official/file oracle, positive/negative
 * insertion, duplicate no-op, existing/absent/origin removal with other
 * marks, session ownership and public undo/redo. No last-mark/lifetime or
 * arbitrary int64/NaN-to-host proof. IDA18 comments saved/read back. */
#define SV_VA_TIMEAXIS_ADD_TEMPO        0x140ba22d0ULL
#define SV_VA_TIMEAXIS_REMOVE_TEMPO     0x140ba2080ULL
/* RV STATIC same evidence: arity3 int32 measure/num/den ->24B descriptor;
 * C07070 INSERT returns index/-1; C06EF0 UPDATE only on index0. No argument
 * range checks in BODY. REMOVE arity1 int32 measure ->BOOL Var via C06DD0.
 * No origin-removal guard in either removal core. LIVE same two runs:
 * mixed3/4,5/8,7/8,17/3; duplicate no-op; origin delete/reinsert3/4 then
 * downstream blick recomputation and undo/redo; absent BOOL false mapped
 * to C success. Explicit two-setter session retains per-call undo bounds.
 * Last-mark removal/nonintegral beat/extreme values remain untested. */
#define SV_VA_TIMEAXIS_ADD_METER        0x140ba1dc0ULL
#define SV_VA_TIMEAXIS_REMOVE_METER     0x140ba1b70ULL
/* 1418AD770 is the empty JUCE String header (text at EMPTY_STRING_SINGLETON),
 * not a database manager: complete stringRelease/stringCtorUtf8 and [0,1,0]
 * header bytes, inventory-source/empty-string-header-static-20261020. The old
 * unused SV_VA_DATABASE_MANAGER alias was false and has been removed. */

/* Verified Host Field Offsets & Real C++ Function VAs */
/* RV STATIC+LIVE build131585 parent-navigation-v1/{baseline-v2,sdk-live-v1}:
 * Track->Ref extras pointer array, int32 count below, C index1 maps slot0.
 *31 extras/11 embedded refs vs official typed receivers/file and actual C;
 * fixed worker Track/Ref casts onGUI32696. Selected8B slot guard, arithmetic
 * overflow and4096th extra tested in isolation; not a lifetime/locking proof. */
#define SV_TRACK_FIELD_REF_ARRAY        0x608
/* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
 * int32 extras, excludes main;11 Tracks/file/official/both C aliases and
 * worker GUI/RTTI. No4096 cap; INT_MAX total tested only in isolation.
 * Pointer array bounds, child lifetime and mutations remain separate. */
#define SV_TRACK_FIELD_REF_COUNT        0x614
/* RV STATIC+LIVE same build/batch: embedded Ref, C index0/Lua1;11 actual C
 * pointers equal official Ref receiver and Track+3F0h; main-group path checks
 * Track/Ref/Group in one GUI callback. Internal main-ref alias not exported. */
#define SV_TRACK_FIELD_MAIN_REF         0x3F0
/* Current applicability 2026-10-19: parent-navigation-v1/current-reuse-complete-20261019
 * replays actual C/official/file main/extra navigation, child RTTI, worker GUI,
 * index/NULL/wrong receiver refusal and owner release. Fixed model wrappers,
 * helpers, callback struct and ABI match the tested source; the sole appended
 * Editor callback arm is unreachable for these operations (negative controls
 * retain adjacent model changes). Shared Project/Ref arrays, target and Mixer
 * are borrowed: no retain, deletion/concurrent mutation or stale safety.
 * Complete BODY bytes match both original image and authoritative IDA. */
/* Official per-ref undo bracket (verified static+runtime 2026-10-17):
 * prepare 0x140C10350(track, idx) snapshots the ref onto its ref+0x210 undo
 * chain (idx 0 = inline mainRef at track+0x3F0); commit 0x140C0F780(track, idx,
 * -1, 1) finalizes. This is the bracket the official UI voice panel uses.
 * RV build131585 ref-offsets/static (2026-10-19): BAD450/BAD150 also use
 * this distinct Track/Ref bracket, actual index from C118F0; pending +618h
 * rejects before prepare, dirty C0D1D0 precedes commit. Extra refs may sort.
 * ref-offsets/live + replay-v2: production RPC -> public C, nonempty extra
 * Ref wide time/fractional pitch, official/C readback, undo-redo-undo and
 * full captured model/history0/0 restore. Not new direct-core, detached,
 * worker-setter, equal-value or reordering coverage. */
#define SV_VA_TRACK_PREPARE_REF_UNDO    0x140C10350ULL
#define SV_VA_TRACK_COMMIT_REF_UNDO     0x140C0F780ULL
/* RV STATIC build131585 voice-setters-v1/static-v1,v2/static-replay-v1:
 * official setVoice closure141599AC0 slot2=B8DB40 addsRCX8 -> BAB510 BODY
 * (env-cell,Var*out,CallContext*), not void(Ref*,voice*). BODY resolves typed
 * Track parent, rejects Track+618h pending edits, calls C118F0(Ref) for real
 * main/extra index, prepares C10350, conditionally applies dictionary fields,
 * calls C0CD60(Ref,byte1) BEFORE C0F780(track,index,-1,1). Notify return ignored.
 * Archived before-v1 host_set_voice_params used Ref-3F0h/index0/raw fields/
 * wrong Note dirty after commit: FAILED. Repaired owner invokes the generated
 * official closure with scalar-only borrowed input, owning Identifier keys
 * through invocation; see input-static-v1..v3 and isolated tests. Ordered
 * values outside spacing0.5..2/consonant0..2 (including infinities) are rejected;
 * first-five native floats have no inherited UI-slider clamp. LIVE live-v2,
 * sdk-replay-v2:14 actual C writes via all four Track/Ref full/masked APIs,
 * 13 refusals,42 history steps,14 official reads; complete restored42 voices
 * and mode dictionaries match file. No generic dictionary, arbitrary pending/
 * stale/foreign, per-atomic ownership trace, all NaN payload/Inf live claim.
 * RV current product 2026-10-19 voice-current/live + replay-final: worker C
 * Track full and nonempty extra-Ref sparse writes, official/C readback,
 * mask-selected refusal and undo-redo-undo, complete captured restoration.
 * Full/fields public aliases and validation contract remain unchanged; the
 * shared owner changed, so this is new representative acceptance, not an
 * automatic upgrade of the complete old matrix to the current build. */
/* Acoustic block offsets in a group ref, from the official setVoice thunk
 * (0x140bab510): paramLoudness/Tension/Breathiness/Gender/ToneShift floats,
 * consonantStrength float, singers int, spacing float. NaN = host default. */
/* RV STATIC build131585 track-retention-v1/voice-static-v1..v4:
 * getVoice closure141599938 -> B8D7D0 -> BADC30: argc0, Ref RTTI,
 * BCBF20(Ref+C0) returns owned dictionary. Builder emits non-NaN floats
 * at +30/34/38/3C/40/4C, vocalModeParams tree+78, singers int+B0,
 * spacing float+CC (relative to acoustic block). It does NOT expose
 * vocalModePreset/vocalModeInherited; C41CD0/C55350 acoustic reader/writer
 * handle those separately (+68 String/+60 byte). C18D60 copies both;
 * C092B0 passes Ref+C0. Do not confuse C1F240/C29670's other layout.
 * Sample has two Customized presets: getter projection cannot establish
 * their retention. Historical C scalar getter lacked typed GUI/default
 * parity; corrected consumer evidence is recorded below, not inventory. */
#define SV_REF_VOICE_LOUDNESS           0xF0
#define SV_REF_VOICE_TENSION            0xF4
#define SV_REF_VOICE_BREATHINESS        0xF8
#define SV_REF_VOICE_GENDER             0xFC
#define SV_REF_VOICE_TONE_SHIFT         0x100
#define SV_REF_VOICE_CONSONANT          0x10C
#define SV_REF_VOICE_SINGERS            0x170
#define SV_REF_VOICE_SPACING            0x18C
/* RV STATIC build131585 voice-reads-v1/static-v1,v2: Ref constructor
 * C11930 calls C18EE0 at Ref+C0. Acoustic defaults: six getter floats
 * 7FC00000 (unset), inherited byte+60=1, preset String+68=empty,
 * singers+B0=1, spacing+CC=3F333333. Ref file reader C3A2A0 passes+C0
 * to C41CD0; writer C500B0 passes+C0 to C55350. These are canonical
 * local stored values, not resolved audible parameters or voice inventory.
 * LIVE baseline-live-v2 / retention-live-v1, independent retention-replay-v1:
 * all42 local Ref values match fixture/official projection; actual C Track0/8
 * (both Customized preset) delete/undo/redo/final undo preserve preset,
 * inherited and scalar bits. Normal sample state only; no new effective
 * acoustic-resolution or legacy C voice getter correctness proof. */
#define SV_REF_VOICE_INHERITED         0x120
#define SV_REF_VOICE_PRESET            0x128
/* RV LIVE build131585 voice-c-v1/sdk-live-v1, sdk-replay-v1:
 * sv_voice.c uses GUI RTTI for Track/mainRef/Ref, preserves canonical float
 * bits and local preset, and copies effective DB name. All106 sample public
 * voice/database reads match independent file projection;12 typed refusals
 * preserve complete output canaries. Public fixed string capacities and
 * adjusted receiver/failure cleanup are additionally isolated-test covered.
 * Not arbitrary stale/foreign/pending or effective audible voice coverage.
 * 2026-10-19 voice-c-v1/current-read-reuse-complete-20261019: current whole
 * typed reader, callback/public layouts, declarations and used ABI match the
 * compiled source; original file/C/official/worker/output-canary evidence is
 * independently replayed. Project-singers current reuse signs aggregation
 * and exact project-name membership, never installed/activated inventory. */
/* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1: borrowed
 * NoteGroup* or NULL;42 target raw pointers,UUID/name/count vs official/file/C.
 * Fixed Ref/Group worker RTTI onGUI32696. Removal/project replacement can
 * invalidate the graph; readability alone does not retain or validate it. */
#define SV_REF_FIELD_GROUP              0x200
/* RV STATIC build131585 object-creation-v1/factory-static-v1/ref_ctor and
 * entry-static-v1/project_add_track_body: owned native String text pointer,
 * target group UUID. addTrack validates UUID library membership, even when
 * a detached/cloned ref has no resolved raw target. C consumer is GUI-only.
 * RV LIVE c-live-v4/c-replay-v1: missing main UUID returns OUT_OF_PROJECT
 * before addTrack BODY; populated library Ref attaches successfully. Detached
 * unresolved/cloned UUID binding is still static-only, not live-proven. */
/* RV STATIC library-parent-current/static: C11930 copies owned Group UUID
 * String at+40 into Ref+48. This is stored identity, separate from +200 raw
 * target. Current track_validate_library matches this String against owned
 * Project.getNoteGroup results before each result release. Historical C
 * populated Track attachment/missing-library rejection reused after exact
 * consumer/used-constant checks; not installed inventory or stale safety. */
#define SV_REF_FIELD_TARGET_UUID        0x48
/* Reference offset ABI: host thunks 140BAD450 / 140BAD150 and their getters. */
/* Later note-resize-reference-v1 static-v1/static-replay-v1(15) freshly
 * captures official getTimeOffset BODY BAE990/closure B8D3B0/table159C378.
 * admission-replay-v1(794) + replay-v1(17650): actual file offsets22546009892
 * and26107200000, plus shared alias0, match official INT64 and C reads.
 * Resize fifth Ref is real;36time results differ from forced-zero offset.
 * Absolute-origin clamp yields negative group-local onset, then public C /
 * official getter exposes it after commit. No Ref setter or synthetic data. */
/* CURRENT model-scalars-v1/current-reuse-final-20261019: seven actual C
 * getter/file/official and GUI/worker/refusal paths independently replayed.
 * Exact reader callbacks/enum/union/struct, used fields/spans/RTTI/signatures
 * and public declarations unchanged. Covers Ref time/pitch and Mixer/Track
 * fields below; bounced has official/C agreement, no file oracle. No new
 * mutation/concurrent deletion/transient edit/DSP or lifetime claim. */
#define SV_REF_FIELD_TIME_OFFSET        0x58 /* RV STATIC+LIVE build131585 scalar-boundary-v1: signed int64 blick offset;42 refs main/extra, actual C int64(Ref*) and official getter match file. model-scalars-v1/{static-v1,sdk-live-v1}:42 normal C/official/file values and worker GUI/Ref RTTI, NULL/wrong type pass. ref-offsets/static+live+replay-v2: official setter BAD450 writes64 bits via Track Ref transaction; public C time4294967297/history/cleanup pass. Keep model alive; extremes only isolated. */
#define SV_REF_FIELD_PITCH_OFFSET       0x60 /* RV STATIC+LIVE build131585 scalar-boundary-v1/matrix-v2: signed int32 semitones, C double return;42 refs incl main/extra and -24,-12,-7,-1,0,1,7,12,24 match file/official. model-scalars-v1/sdk-live-v1 adds42 normal values and worker GUI/Ref RTTI, NULL/wrong type. ref-offsets/static+live+replay-v2: BAD150 writes32 bits; C finite/int32 bounds then truncates toward zero, 2.75->2/history/cleanup pass. Overflow refusal live at wire, direct C invalid cases isolated. Not stale safety. */
/* RV STATIC build131585 selection-parent-counters-v1/static-v5:
 * int32 Track reference-edit count, C10350 increments/C0F780 decrements;
 * separate from NoteGroup+2C0 and selected-child+2C4. live-v4 Note-only
 * cases observe zero, not a Track reference transaction live proof.
 * CURRENT sdk-admission/static rechecks complete C10350/C0F780 bytes;
 * ref-offsets/replay-v2 and track-removal-v1/admission-current-reuse-20261020
 * retain actual C Ref transactions/deletion, history and complete restoration.
 * This is a DWORD counter, not a NoteGroup transaction alias.
 * Same static/current C removal review: generated isInstrumental B8D300 ->
 * BAEBC0 reads typed Ref byte51h and writes BOOL low byte only; current
 * sv_thunk_invoke zeros the full result value first. No raw flag consumer. */
#define SV_TRACK_FIELD_UNFINISHED_EDITS 0x618
/* RV STATIC build131585 rtti-current/static-v2: original bytes and Win64
 * register/stack arguments independently verified at official call sites.
 * PE unwind bounds end at A0B655; old IDA analysis incorrectly merged the
 * adjacent A0B658..A0B706 runtime function. IDB split/prototype saved.
 * Selected descriptor bytes/names and current C consumers are recorded in
 * rtti-current/replay.json. No arbitrary-pointer or RTTI lifetime guarantee. */
#define SV_VA_DYNAMIC_CAST              0x140A0B4F0ULL
/* RV STATIC C2 and curve-sdk-v2/type-guard, build131585: effective MS x64
 * dynamic_cast(object, vf_delta:int32, sourceTD*, targetTD*, is_reference:int32).
 * is_reference=0 returns NULL for a valid object's type mismatch; it does not
 * make invalid/missing RTTI or a dead object safe. Flag1 can throw.
 * LIVE SDK Automation guard uses these five arguments on the GUI thread. */
typedef void* (*SvHostDynamicCastFn)(void* object, int vf_delta,
                                   const void* source_type, const void* target_type,
                                   int is_reference);
/* RV STATIC/current consumers build131585 rtti-current: original encoded
 * descriptors below through NOTE_GROUP are independently matched to official
 * getter/addNote R8/R9 operands. Existing scoped C model evidence is reused;
 * pointer adjustment returns no ownership and requires a live input object. */
#define SV_TD_NESTED_OBJECT             0x1418AE200ULL
/* RV STATIC+LIVE build131585 parent-navigation-v1: official getTimeOffset
 * casts raw NestedObject to Ref in baseline-v2; fixed C ref/target/mainGroup
 * worker chains use this exact TD onGUI32696. Wrong receiver rejected. */
#define SV_TD_GROUP_REF                 0x1418AE180ULL
/* Historical name: getIndexInParent casts its own receiver to this key and
 * reads that receiver's index provider; the key is not a parent pointer. */
#define SV_TD_PARENT_OBJECT             0x1418AE1D8ULL
#define SV_TD_TRACK                     0x1418AF0D8ULL
/* RV STATIC+LIVE build131585 scalar-boundary-v1: Project.getTimeAxis BODY
 * BA0DC9 RTTI-casts NestedObject to this descriptor before wrapping project+48h.
 * Four loaded cases compare actual exported C axis pointer with that receiver.
 * Not an ownership/generation guarantee or arbitrary-pointer validity test. */
#define SV_TD_PROJECT                   0x1418C6A80ULL
/* RV STATIC+LIVE build131585 note-read-boundary-v1: raw NestedObject->Note
 * cast in six scalar read callbacks on GUI56636. all-notes-v1:451 Notes;
 * worker-v1: six actual C calls from non-GUI55884 observe matching raw Note
 * and this target TD on GUI. Wrong-type/NULL/dispatch rejection is isolated
 * test_layout_semantics.c coverage, not arbitrary stale-pointer safety. */
#define SV_TD_NOTE                      0x1418B0878ULL
#define SV_TD_NOTE_GROUP                0x1418AFDF0ULL
/* RV STATIC+SCOPED LIVE build131585 pitch-controls-v1/static-v2(57 checks),
 * legacy-replay-v2(1335)/fixed-replay-v1(1329): getter RTTI targets,
 * distinct siblings from NestedObject.28 library+42 reference groups,
 *38 returned controls; actual Curve must not be labelled Point. New bridge
 * uses these casts on the owned wrapper's borrowed model before handle copy.
 * No setter/pending/interpolation/stale-lifetime/other-subclass proof. */
/* RV CURRENT build131585 pitch-controls-current: complete retained read
 * BODYs/closures/descriptors match current IDA and the original PE. Whole
 * encoder, handle ownership, argument parsing and thunk leaf code are preserved;
 * shared protected entry is verified in thunk-errors/replay-v2. Replayed original
 * RPC/native/file evidence retains the normal-read scope and wire limits. */
#define SV_TD_PITCH_CONTROL_POINT       0x1418ADFD8ULL
#define SV_TD_PITCH_CONTROL_CURVE       0x1418AE000ULL
/* RV STATIC same batch: getPitchControl calls70EB40(Group+180h,index),
 * which loads pointer-vector+30h/count+3Ch while holding its native lock.
 * Count getter reads Group+1BCh. Diagnostic reads stay on GUI, no ownership.
 * Child pointer is complete object; host wraps NestedObject at child+8.
 * Point/Curve getters load int64 local blick+40h and float32 semitones+48h;
 * Curve.getPoints iterates tree+60h, node int64+20h/float32+28h into owned
 * nested [blick,value] arrays. Scoped GUI native read in both runs observes
 * vector capacity/count and curve uint64 count+68h consistent with all208
 * file points and4 owned native getter/cleanup calls per run. All saved
 * float decimals are rounded to float32 for exact comparisons. These direct
 * reads are diagnostics; concurrent/pending container lifetime is unproved.
 * Not a public C getter/setter, no temporary-state/CRUD proof. */
/* RV CURRENT same replay: DATA/COUNT, complete->Nested+8, POSITION/PITCH
 * used by normal-read diagnostics preserve their verified widths/values.
 * Capacity and other mutation/transient fields use the separate evidence below;
 * no borrowed container lifetime or new canonical/pending claim is added. */
#define SV_GROUP_FIELD_PITCH_CONTROL_DATA     0x1B0
/* RV CURRENT build131585 pitch-control-current/ida-complete: C124E0 passes
 * Group+180h through7747B0/775690 to769650; data+30h, int32 cap+38h/count+3Ch.
 * 73FEA0 resizes8-byte entries and stores int32 cap. Complete original bytes
 * and current IDA matched; ordinary sample/CRUD observations reused below.
 * This does not certify standalone container-helper calls or allocation failure. */
#define SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY 0x1B8
#define SV_GROUP_FIELD_PITCH_CONTROL_COUNT    0x1BC
#define SV_PITCH_CONTROL_NESTED_OFFSET        0x08
/* RV SCOPED LIVE build131585 control-transient-v1/live-v1/replay-v1(331):
 * canonical int64 local blick/float32 pitch and official scalar getters agree
 * at saved+16/+1 and saved+32/+2 while clone58 stays at source values.
 * Curve owned getPoints retains exact208 relative source points. This
 * closes equal-value-only pending coverage for two finite translations;
 * arbitrary matrices/multiple selected Controls/concurrency still unproved. */
#define SV_PITCH_CONTROL_FIELD_POSITION       0x40
#define SV_PITCH_CONTROL_FIELD_PITCH          0x48
#define SV_PITCH_CURVE_FIELD_TREE             0x60
#define SV_PITCH_CURVE_FIELD_COUNT            0x68
/* RV STATIC build131585 pitch-control-mutations-v1/static-v1:
 * SV.create BODY accepts argc1..2. The private catalogue now retains inclusive
 * bounds; factory-arity-v1 records generic dispatch repair and live coverage.
 * SCOPED LIVE factory-arity-v1/live-v2/replay-v1(161), build131585:
 * global Point/Curve argc1/2(false optional) defaults/owned handle release,
 * bridge/legacy0/3 refusals and actual C Note argc2/defaults/discard pass.
 * Legacy successful dispatch is offline only. Native full model/history and
 * source/copy preserved; no universal optional conversion/per-free proof.
 * Point factory allocates60h with inline ctor; Curve allocates70h/BEC860.
 * Both: pos/pitch0, flag4C=0, monotonic uint64 id50, clone58=NULL, provider0.
 * Owned wrapper's handle dtor75F4D0 conditionally deletes a still-managed
 * model when native strong/weak counts permit; do not delete models directly.
 * addPitchControl consumes a detached complete-object pointer through
 * C124E0(Group,object**,index=-1,uint8 record1), returns index+env base.
 * removePitchControl calls C0E240 with record1, returns VOID; old raw child
 * must not be read after removal/undo. SCOPED LIVE reads-live-v2 /
 * reads-replay-v3(266) confirms2 detached defaults/owned getters/releases,
 * empty Curve array and env end. live-v1/replay-v1(402) confirms2add/2remove,
 * same object/id provider0->nonzero, input wrapper release then parent reads,
 *4undo/4redo and clean reopen; four native transactions observed, not a
 * claim about every internal action/free/callback or arbitrary lifetime.
 * Both runs PID64904/FILETIME134368799652264756, no product redeployment.
 * Setter BODY signatures remain(env-cell,Var*out,CallContext*)->out/VOID:
 * Point.setPosition BB63E0 / setPitch BB60A0; Curve BB4F00 / BB4BC0 and
 * setPoints BB4180. Typed parent Group, counter2C0 guard; prepareC0E180
 * and commitC0DE30 use CHILD_SNAPSHOTS2C4, not the Note undo bracket.
 * SCOPED LIVE pitch-control-setters-v1/{reads-live-v1/reads-replay-v1(271),
 * live-v1/replay-v1(731)}: five setters/six calls,12undo/6redo. Position
 * reorders Point0->4 and Curve1->0; pitch stores float32 including finite
 * -3.125/137.123456789 (not Note0..127 semantics). Native-owned selected
 * point pairs:4 unsorted/duplicate ->3 sorted unique; empty clears208.
 * Every write undo/redo/undo, official/raw fields, same setter target/id,
 * model/history restoration and native clean reopen pass. Completed
 *2C0/2C4/2C9 zero is not an active pending-window observation.
 * setPoints clears tree before per-element checks; malformed input is not
 * necessarily atomic. Invoke through the shared protected owner; a caught
 * error does not roll back preceding changes.
 * RV CURRENT build131585 pitch-control-current/reuse-v4: all four maintained
 * Control diagnostic headers match the compiled transient producer. Earlier
 * feature-flag preprocessing preserves original Control functions; only known
 * arity admission and inactive transform branches were added. Original native
 * source/binary identities, complete host bytes and raw file/history/cleanup
 * evidence rechecked. Current thunk leaf code differs only by intern linkage
 * and separately verified host protection. Reuses factory/CRUD, five setters,
 * pending refusals and two finite snapshot translations; no new host calls,
 * malformed-input atomicity, arbitrary matrix, nested/deferred-nonempty,
 * per-destructor, stale or observer/audio proof. */
#define SV_PITCH_CONTROL_FIELD_TRANSIENT      0x4C
#define SV_PITCH_CONTROL_FIELD_ID             0x50
#define SV_PITCH_CONTROL_FIELD_UNDO_CLONE     0x58
/* RV pending-edit-v1/static-v2/read359: historical name. uint8 set INSIDE
 * commit, cleared when last2C4 snapshot closes. Positive2C4=1 with a real
 * Control clone still samples this byte0; do not use it as has-pending. */
#define SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE  0x2C9
/* RV STATIC build131585 pending-edit-v1/static-v2: Win64 prepare(group*,
 * int32 index,uint8 flush_deferred); third byte1 calls C09650 first. Creates
 * owned complete Control clone+58 via vtable58 and increments Group+2C4.
 * Return ignored. commit(group*,int32 index,int32 target,uint8 record)->
 * int32 resulting index inEAX; clears clone, reorders, posts/action, then
 * decrements2C4 and clears2C9 when zero. Valid attached indices only;
 * SCOPED LIVE pending-edit-v1/reads-live-v1/reads-replay-v1(359): Point0 /
 * Curve1 brackets observe2C4=0/1/0, independent typed complete clone with
 * fresh id/provider0, same saved getters incl208 points. Commit returns
 * same index and this no-change case leaves history neutral; not a general
 * no-op guarantee. Canonical/clone equal values, nesting/reorder/allocation
 * failure and deferred nonempty collection remain unverified.
 * RV control-transient-v1/live-v1/replay-v1(331): two nonempty edits,
 * four host transforms in two brackets, then4undo/2redo. Canonical and
 * official scalar getters show old+16/+1 thenold+32/+2; same owned clone
 * retains source values. Commit records one actual undo action; all208
 * relative Curve points unchanged. No reorder in these small translations. */
#define SV_VA_CONTROL_UNDO_PREPARE 0x140C0E180ULL
#define SV_VA_CONTROL_UNDO_COMMIT  0x140C0DE30ULL
typedef void (*SvHostControlUndoPrepareFn)(void* group,int32_t index,uint8_t flush_deferred);
typedef int32_t (*SvHostControlUndoCommitFn)(void* group,int32_t index,int32_t target,uint8_t record);
/* RV STATIC build131585 control-transient-v1/static-v1/static-replay-v2:
 * complete Point/Curve vtable slot12 (byte60) receives (complete*,const
 * float[6]); ignored return, no third arg. Reads owned clone58; computes
 * position=truncate(m0*oldPos+m1*oldPitch+m2), float32 pitch=
 * m3*oldPos+m4*oldPitch+m5; Curve rebuilds relative tree from clone's
 * absolute points minus transformed origin. Calls host D9B120 notification.
 * Real UI caller D25290 dispatches complete slot60 after snapshot prepare.
 * Diagnostic admits finite identity+translation only inside verified child
 * prepare/commit on GUI thread. SCOPED LIVE live-v1/replay-v1(331): Point
 * and208-point Curve matrices[1,0,16,0,1,1] then[1,0,32,0,1,2] produce
 * saved+16/+1 then saved+32/+2, not accumulated48/+3. Actual official
 * getters read canonical while clone stays original; second call rebuilds
 * from same snapshot. One commit/action each;4undo/2redo and complete
 * model/history/source-copy recovery pass. This is not a standalone public
 * setter or broad selection controller, arbitrary matrix/observer/audio proof. */
#define SV_VA_PITCH_POINT_TRANSFORM 0x140BEC420ULL
#define SV_VA_PITCH_CURVE_TRANSFORM 0x140BEBB80ULL
#define SV_PITCH_CONTROL_TRANSFORM_SLOT_OFFSET 0x60
typedef void (*SvHostPitchControlTransformFn)(void* complete,const float coefficients[6]);
/* STATIC same capture controlBegin/C09650 consumes this deferred Control
 * pointer collection, clears count/cap/data. Diagnostic requires count0
 * before prepare(flag1); it never directly invokes the flushing helper. */
#define SV_GROUP_FIELD_DEFERRED_CONTROL_DATA     0x2B0
#define SV_GROUP_FIELD_DEFERRED_CONTROL_CAPACITY 0x2B8
#define SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT    0x2BC
/* RV STATIC same batch: closure slot2 B8C1D0 adjusts+8 to BB4790;
 * BODY(env-cell,Var*out,CallContext*)->out,arity0/owned ARRAY of [int64,
 * double-from-float32]. Clean only native result after synchronous decode.
 * SCOPED LIVE same reports decode all208 saved points; unchanged model/history.
 * Bridge getPoints still returns -32006 for this curve due shared512 element/
 *2048 byte limits; not a failed native getter or new public C curve API. */
#define SV_VA_PITCH_CURVE_GET_POINTS_TABLE 0x14159A018ULL
/* RV STATIC+LIVE build131585 parent-navigation-v1: typed official gain /
 * all-tempo leaf receivers plus fixed C worker Track->Mixer/Project->Axis
 * onGUI32696. These TDs do not certify scalar/FX setters or stale objects. */
/* RV STATIC build131585 rtti-current: TrackMixer.getGainDecibel and
 * TimeAxis.getAllTempoMarks target these original descriptors; same checked
 * C consumer/ABI, no new host execution or lifetime inference. */
#define SV_TD_MIXER                     0x1418B6660ULL
#define SV_TD_TIMEAXIS                  0x1418B6280ULL
/* RV STATIC+LIVE build131585 root-reads-v1/static-v1/type-operands.json:
 * official currentTrack/currentGroup cast NestedObject -> MainEditorView.
 * sdk-live-v1 worker SDK parent/root RTTI onGUI34760; wrong-type rejection.
 * Warm saved state only, not cold session or deleted-model lifetime proof. */
#define SV_TD_MAIN_EDITOR               0x1418C8DA8ULL
/* RV STATIC build131585: official getType BB97D7/BB97DE and getAllPoints
 * cast raw NestedObject (SV_TD_NESTED_OBJECT) to this Automation descriptor.
 * Evidence captures/revalidation-20261018/curve-sdk-v2/static; bytes match.
 * RV LIVE curve-sdk-v2/sdk-live-v1: exported SDK getters cover351 curves,
 * 84 points; boundary-v2 adds600 mouthOpening points. Guard/reads/cleanup
 * on GUI thread67572. Caller must keep the raw model alive; no lifetime
 * or temporary-edit proof follows from readable storage or this type key.
 * RV automation-setters-v1/definitions-live-v1: same typed official
 * getDefinition covers351 curves/9 saved types, compared with independently
 * RPM-decoded native11-row definition table. 84 points also match file;
 * all20 investigated functions' loaded bytes match image. No new setter,
 * vocalMode/rapIntonation definition getter or arbitrary lifetime proof. */
/* RV STATIC/current consumers build131585 rtti-current: getType/getStatus
 * independently confirm Automation/Playback targets and the Nested source;
 * original descriptor bytes and current C wiring match the retained proof. */
#define SV_TD_AUTOMATION                0x1418B5630ULL
#define SV_TD_PLAYBACK                   0x1418AE9E0ULL /* mpMrtjD49ThVl: PlaybackControl model (getStatus reads +0x90 on it) */
/* Host allocation sizes are independent of minimum readable spans. */
/* RV STATIC build131585 note-collection-setters-v1/static-v4/actionInsert:
 * allocation ECX=138h before BEACD0/BE9440. This is allocation size, not
 * ownership proof. Constructor defaults onset/duration0, pitch60. INDIRECT
 * LIVE live-v2/live-replay-v1: C factory defaults/attachment/discard agree;
 * no allocation-size or atomic deletion trace. Public creation uses owned
 * official factory results in sv_track.c, not raw SDK allocation/ctor. */
#define SV_NOTE_SIZE                    0x138
#define SV_PROJECT_SLOT_NEW_UNDO_RECORD 8
/* RV STATIC build131585 note-numeric-setters-v1/static-v1/set_{pitch,onset,
 * duration}.json: vt+18h, RCX typed Note*, RAX borrowed ParentObject*;
 * caller casts ParentObject to NoteGroup (not index-provider+28h).
 * GroupReference uses the same slot before ParentObject->Track RTTI;
 * its prior live offset coverage is separate from new Note setter proof. */
/* RV LIVE note-numeric-setters-v1/live-v2: actual numeric C Note callers,
 * two attached indices; wrong parent/type and real pending edit rejected.
 * Borrowed parent, not lifetime/generic subclass or detached live proof. */
/* RV LIVE note-text-setters-v1/live-v4: four text C entrypoints, two indices;
 * explicit wrong group/type and real Note-pending rejection also verified. */
#define SV_NESTED_SLOT_GET_PARENT       3
/* RV STATIC build131585 library-parent-current/static: Note primaryCCD0,
 * Automation CA50 and Ref CB38 constructors install vtables whose slot3 is
 * 709A80: RAX=[RCX+28h]. Effective Win64 borrowed ParentObject*(rawModel*),
 * no secondary-this adjustment. Current scalar owner casts this returned
 * interface using ParentObject TD to Group or Track; never treat it as a
 * raw Group. Full scalar owner matches the actual C Note/history producer;
 * no new Ref/Automation live, lifetime or universal subclass claim. */
typedef void* (*SvHostParentQueryFn)(void* nested_object);
/* RV STATIC build131585 navigation-v1/static-v2/trackIndex and
 * provider-static-v1: effective MS x64 int32(provider*, indexed_object*).
 * Official BODY preserves typed object in RDX, calls provider vt[4], uses
 * EAX; Project provider BF0530 consumes both RCX/RDX and scans C0/CC Tracks.
 * baseline-v1 records this exact provider entry on all11 Tracks; sdk-live-v1
 * verifies actual C indices0..10 and worker RCX/RDX/EAX onGUI67368.
 * navigation-v1/current-reuse-final-20261019: current count/index callback, enums,
 * wrappers, public declarations and used ABI match original tested source;
 * original file/C/official GUI-worker reads and refusals independently replay.
 * NULL provider=-1 and a distinct adjusted Parent receiver are isolated
 * tests only, not live detached objects/deletion or other provider classes. */
#define SV_INDEX_PROVIDER_SLOT_INDEX    4
typedef int32_t (*SvHostIndexProviderFn)(void* provider, void* indexed_object);
/* Minimum readable spans used by the SDK; not allocation-size assertions. */
/* RV CURRENT build131585 diag-chain/static-complete.json: Note time vptr+38h,
 * flag+118h/saved times+120h/+128h, owned pitch clone+130h and canonical
 * pitch+64h/time+70h/+78h agree with complete getter/ctor/prepare/commit bytes.
 * Note span138h covers clone pointer; Group span2C4h covers pending int32+2C0h.
 * These are SDK range-admission spans, not native allocation sizes or lifetime
 * guarantees. Note normal/pending C evidence remains in note-time-v1 and
 * note-read-boundary-v1; diagnostic reads now use one GUI snapshot owner.
 * CURRENT LIVE diag-chain/live-v1 + replay-final: empty/three-note/undo-redo/
 * explicit-session/clean-reopen snapshots agree with actual C. Original JSON
 * canonical vs snapshot distinction remains; active clone/type refusal is
 * offline plus retained native evidence, not new live pending coverage. */
#define SV_NOTE_ACCESS_BYTES            0x138
/* RV sdk-admission/replay: required readable prefixes, never native allocation
 * sizes. Ref218h is distinct in meaning from the verified NGR allocation218h;
 * Track61Ch covers pending DWORD+618h and embedded main Ref3F0h+218h.
 * Project180h ends after filename pointer+178h; MixerD0h after undo owner+C8h.
 * Current full C/file/history reader and original scoped setters/transactions
 * are retained; no arbitrary-pointer, stale or concurrent lifetime guarantee. */
#define SV_REF_ACCESS_BYTES             0x218
#define SV_TRACK_ACCESS_BYTES           0x61C
#define SV_GROUP_ACCESS_BYTES           0x2C4
#define SV_PROJECT_ACCESS_BYTES         0x180
#define SV_MIXER_ACCESS_BYTES           0xD0 /* RV mixer-setters-v1/sdk-build-v2: GUI setter checks adjusted span before+C8; guard-page/alias are isolated boundary evidence, not stale-pointer lifetime proof. */
/* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1: embedded,
 *11 pointers exactly match official Mixer RTTI/Track+50h and C. Worker
 * Track/Mixer checks onGUI32696; borrowed lifetime follows Track. */
/* RV STATIC build131585 track-retention-v1/copy-static-v1/v2: C08820
 * copies Mixer via C0BE50 (gain/pan/flags/preset and full FX payload), main
 * Group via C09E90 and main Ref via C092B0; extras clone via C0D4B0.
 * Action76DF60 snapshots at action+50h; C175D0 constructs a new1568B Track
 * and copies before reinsert. LIVE live-v3/replay-v3: sample/FX-only variant
 * C delete6/undo/redo/final undo preserve C mixer/effective database/Notes,
 * official attributes/complete curves/FX/visible voice dictionary. Hidden
 * preset/inherited metadata not live-read; no direct SDK copy call or general
 * allocation/clone-lifetime proof. */
#define SV_TRACK_FIELD_MIXER            0x50 /* RV mixer-setters-v1: mute/solo resolve typed Track->embedded Mixer in one GUI owner; actual worker C/history plus SDK isolated adjusted/typed-child/span tests pass. */
#define SV_TRACK_FIELD_BOUNCED          0x48 /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}: canonical byte boolean after Track RTTI;11 official/C values and worker GUI/NULL/wrong type pass. Sample has no serialized bounced oracle. RV mixer-setters-v1/live-v1 + live-replay-v1 adds actual C false->true/equal/true->false and nonundoable history preservation. */
/* RV STATIC+LIVE build131585 scalar-boundary-v1/{static-v1,matrix-v2}:
 * byte booleans; official mixer getters and exported track-is-muted/solo
 * agree with all11 mixers, including each mute/solo combination in a derived
 * fixture. Model state, not effective audibility, DSP or setter/undo proof. */
#define SV_MIXER_FIELD_MUTED            0x48 /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}: canonical byte boolean after Mixer RTTI;11 C/official/file values and worker Track->Mixer GUI checks, NULL/wrong type pass. Historical scalar-boundary-v1 covers all mute/solo pairs, not effective audio. */
#define SV_MIXER_FIELD_SOLO             0x49 /* RV STATIC+LIVE same batch mixerSolo: independent byte boolean;11 C/official/file values and worker Track->Mixer GUI checks, same limits as muted. */
#define SV_MIXER_FIELD_GAIN             0x38 /* RV STATIC+LIVE scalar-boundary-v1: double dB incl -24,+24 and fractions;11 mixers vs file/official/actual C. model-scalars-v1/{static-v1,sdk-live-v1} adds11 normal values and worker Mixer RTTI/read onGUI70168, NULL/wrong type pass. No audio/lifetime proof. */
#define SV_MIXER_FIELD_PAN              0x40 /* RV STATIC+LIVE scalar-boundary-v1: double pan incl endpoints +/-1 and fractions. model-scalars-v1/{static-v1,sdk-live-v1} adds11 normal C/official/file values and worker GUI/Mixer RTTI, NULL/wrong type. No audio/edit-overlay proof. */
/* RV STATIC build131585 mixer-setters-v1/static-v1..v4: C11CF0 replaces this
 * owned208B Mixer* snapshot, deleting a previous snapshot if present.
 * C11B30 assumes it non-NULL, compares gain/pan/FX, mute/solo, metadata;
 * history1 unconditionally constructs488B action14159DE38 (new+48h, old+118h),
 * calls Mixer virtual slot7, then clears/deletes snapshot. Undo C14760 restores old,
 * redo C14670 new throughC0BE50 and commit(history0). INDIRECT LIVE live-v1 /
 * live-replay-v1 proves changed/equal history and FX-preserving roundtrips.
 * Shared GUI setter rejects non-NULL snapshot before session/history/native;
 * adjusted full-span and pending rejection are production isolated tests,
 * not manufactured live edit-state or per-atomic ownership proof.
 * INDIRECT LIVE fx-setters-v1/tree-setter-live-v2/tree-setter-replay-v1:
 *6 official FX closure calls and18 C history calls, full/equal/sparse/empty
 * inputs retain pending0 before/after and restore exact captured26FX plus
 * history dirty stamps. Not a standalone direct prepare/commit invocation,
 * transient pending-state observation or individual observer trace. */
#define SV_MIXER_FIELD_UNDO_STATE       0xC8
/* RV STATIC same batch muteBody/soloBody: arity1 boolean conversion, write
 * bytes+48h/+49h between the same prepare/commit(history1), return VOID.
 * No direct bool(Mixer*,bool) core ABI inferred from these method BODYs.
 * INDIRECT LIVE live-v1/live-replay-v1: actual Track C mute/solo on sample
 * and FX-varied Track, equal history advance and undo/redo/undo preserve full
 * captured content. boolean-live-v1/boolean-replay-v1 adds direct both
 * boolean directions in explicit sessions:4 C writes/12 history steps,
 * independent16491 checks and full restoration. SDK isolated tests cover
 * mapping/span/pending/session failures; real pending/lifetime unproved. */
/* RV STATIC build131585 note-read-boundary-v1/static-v2: official lyrics /
 * phonemes BODY reads the canonical text pointer and retains a native STRING
 * result (empty singleton exempt), independently of the pitch clone. Existing
 * native text must not outlive its owner. RV note-text-v1/baseline-v1 proves
 * the old C alias/no worker casts (not a UAF); sdk-live-v2 verifies new GUI/
 * Note RTTI copy,451 file/official values and3 worker reads onGUI15520.
 * Consumer returns SDK-owned caller-thread/fiber text, separate per getter;
 * isolated test proves source poisoning, long UTF-8/failure/exit cleanup.
 * Keep the Note alive during copy; arbitrary stale-pointer safety not proved. */
#define SV_NOTE_FIELD_LYRICS            0x48 /* RV STATIC+LIVE-READ: host String text pointer; G1 Note_getLyrics; L2 451 incl CJK. */
#define SV_NOTE_FIELD_PHONEMES          0x50 /* RV STATIC+LIVE-READ: host String text pointer; G1 Note_getPhonemes; L2 450 empty/1 nonempty. */
/* RV STATIC+LIVE build131585 note-time-v1: int32 unfinished count. Official
 * prepareUndo increments it and commitUndo eventually decrements it; the two
 * official time-setter probes observe1 during preparation and0 after commit.
 * This is distinct from Note's snapshot-active byte, not a universal lock. */
/* RV LIVE selection-parent-counters-v1/live-v4/verification-live-v1:
 * real official Note selections1/2, native prepare/move/commit:0/N/N/0.
 * C109B0/C104F0 entry/leave counts each +/-1 observed onGUI50972;
 * public and official getters expose originals while canonical values move,
 * then new values after commit. +16blick/+1semitone, no overlap cases only. */
#define SV_GROUP_FIELD_UNFINISHED_EDITS  0x2C0
/* RV SCOPED LIVE pending-edit-v1/live-v1/replay-v1(270): Note index0 in
 * two Control-owning Groups causes0/1/0 here, Control2C4 stays0. Native
 * Control getters match file while1; five official Lua Control setters are
 * caught by pcall as InvocationError/unfinished-group, no field/history
 * change, then commit/finish. This is not a blanket2C4 edit lock. */
/* RV SCOPED LIVE build131585 note-attributes-v1/pending-{reads-,}live:
 * two direct verified host brackets observe0/1/0 on GUI86872; +2C4 stays0.
 * Reads/file projection match, valid attrs setters reject while1. The Group
 * creates/disposes the clone; no probe writes to this counter or Note fields. */
/* RV STATIC build131585 selection-parent-counters-v1/static-v1:
 * BF7380 instead increments group+2C4 for another selected-child snapshot
 * path; C09650 decrements it when releasing child+58h snapshots. This is
 * NOT the Note unfinished counter above or proof of a global edit lock.
 * Child kind/controller and positive live behavior remain unverified;
 * live-v4 Note-only snapshots observe zero throughout. */
#define SV_GROUP_FIELD_CHILD_SNAPSHOTS   0x2C4
/* RV STATIC pitch-control-mutations-v1 identifies C0E180/C0DE30 owner.
 * SCOPED LIVE pending-edit-v1 read359 now observes positive2C4 with actual
 * Point/Curve clones and unchanged saved getters. Separate Note2C0 brackets
 * reject the five Control setters (replay270).2C9 is commit-internal, not
 * equivalent to this counter. Divergent temporary values remain untested. */
/* RV STATIC+LIVE build131585 navigation-pointers-v1/{helper-static-v1,
 * note-baseline-v2}: MSx64 borrowed Note*(collection*,int32 index), RCX/RDX,
 * RAX. Official BB21B0 passes group+58h; native helper owns collection lock
 * and rechecks unsigned count before indexing. sdk-live-v1:451 Notes,
 * both actual C aliases match file/official;902 worker C queries record
 * Group RTTI/helper args/lock/unlock/Note RTTI onGUI85468, return matches.
 *86 rejection cases/11 empty mains pass; isolated62B helper tests check
 * unsigned bounds, changed count under lock and adjusted Group receiver.
 * Keep group and child alive; this ABI does not retain returned Note. */
#define SV_VA_NOTE_COLLECTION_GET       0x14070EB40ULL
/* RV CURRENT C note-collection-setters-v1/current-replay-complete-20261019:
 * file-derived Note count/order/fields read across the complete sample and
 * representative CRUD/history. Original count/getNote BODY/invoker/helper
 * bytes rechecked; no new atomic lock or stale-pointer claim. */
#define SV_GROUP_FIELD_NOTE_COLLECTION 0x58
typedef void* (*SvHostNoteCollectionAtFn)(void* collection, int32_t index);
/* RV PARTIAL build131585 navigation-pointers-v1/{helper-static-v1,
 * note-baseline-v2}: official BB21B0 calls70EB40(collection=group+58h,
 * index int32); effective Note*(collection*,int32), RAX is borrowed.
 * Helper locks collection, reads array+30h/count+3Ch, unlocks, returns NULL
 * on unsigned out-of-range. Runtime resolves shared IAT to RtlEnter/Leave
 * CriticalSection;451 official returns match typed Note/file and both C
 * getters in baseline. sdk-live-v1 verifies both fixed C aliases use this
 * helper on GUI; no direct SDK array access. No concurrent deletion/invalid-array
 * lifetime safety certified. Raw array field is not a lock-free contract. */
/* CURRENT diag-chain/static-complete.json: official getNote supplies
 * group+58h to70EB40; its locked array+30h/count+3Ch => Group88h/94h.
 * SDK and diag.chain navigate through this owner, not the raw array field. */
#define SV_GROUP_FIELD_NOTE_ARRAY       0x88
/* RV LIVE build131585, curve-load-v1/{matrix-v5,normalization-v1}:
 * count is the CURRENT model, not necessarily the serialized mainGroup count.
 * Reader normalizes main content into library groups before getters run;
 * note-free temporary groups are removed. No editing/undo proof here. */
/* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
 * int32, no100000 cap;28 library/11 main counts vs file/official/both C
 * aliases; worker GUI/RTTI verified.100000/INT_MAX only isolated tests;
 * live edit-overlay/child lifetime not certified by this scalar batch. */
#define SV_GROUP_FIELD_NOTE_COUNT       0x94
/* RV REUSE 20261019 root-reuse/reads-v5: root/editor/project read consumers,
 * relevant constants/call types and caller FLS match retained sources; full
 * host bytes and original C/file evidence replayed. Later root wiring matches
 * session-foundation-v1 compiled source and two GUI env reconstructions.
 * This covers warm-process replacement, not host startup, stale model/view
 * lifetime, all error/discard paths or mutation/selection setter semantics. */
#define SV_DOC_FIELD_PROJECT            0x2718 /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1,retention-live-v2}: env document Project* slot; typed GUI read across sample reload. Later warm-process env reconstruction is separately verified above. Earlier install evidence in read-fixes-v1/project-install-chain. */
#define SV_DOC_FIELD_PLAYBACK           0xE8 /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}: embedded Playback, not pointer slot; official/C borrowed pointer+stopped-status agree; worker GUI RTTI. */
#define SV_WIN_FIELD_MAIN_EDITOR        0x168 /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}: borrowed MainEditorView* slot; helper/read/RTTI onGUI34760; multiwindow lifetime unverified. */
/* RV sdk-admission/static+live+replay: generated SV.getArrangement table
 *14159A500/slot2 B86B10 uses this active-window getter, wraps window+160h
 * as ArrangementView via env slot1 and retains the result wrapper. Typed
 * getSelection yields ArrangementSelectionState; both owners freed onGUI.
 * No new handwritten offset consumer; catalogue return type takes precedence
 * over bridge's legacy fallback name. No multiwindow/lifetime claim. */
#define SV_VA_GET_ACTIVE_WINDOW         0x140ac65c0ULL
/* RV20261020 build131585 selection-grid-current/ida-final,reuse-final:
 * full getSelection/selection closures/BODY, ctor and primary COL/table agree
 * with current authoritative IDA and original PE. getSelection wraps the
 * embedded editor+C8 object, not a pointer slot. TD1418AF768 and primary
 * vptr14159D2A8 identify it; the native result owns a wrapper, not the editor.
 * Current complete native reader/used ABI match its compiled producer.
 * Original selection-reads-v1/replay-v2 independently checks file/official/
 * actual C values, mixed Note/point selections, duplicates/removal/clear,
 * unchanged model, no-shift stage/commit history and complete restoration.
 * Other shared wrapper/Var/native-call ownership has separate current proof.
 * No new host call, multiwindow, expired/stale or concurrent lifetime proof. */
#define SV_EDITOR_FIELD_SELECTION       0xC8
#define SV_TD_TRACK_SELECTION           0x1418AF768ULL
/* Primary slots9/10/11 = BF93A0/BF9410/BF5460. Official has-content and
 * unfinished return BOOL; clearAll/clearNotes/unselectNote BOOL means that
 * edits were committed, NOT that selection changed or became empty. Native
 * clear can commit pending edits. Retained no-pending clear/removal returns
 * false while arrays change; pending-clear/full UI behavior is static only.
 * No direct virtual invocation admitted by the maintained native reader. */
#define SV_VT_TRACK_SELECTION           0x14159D2A8ULL
/* Effective AL bool(selection*), slot10. Checks selected Note time snapshots,
 * other selection snapshots, then BF9310 curve selected-count68 through the
 * current Ref. Original actual official queries cover Note and curve pending
 * transitions; direct-call ABI is static, not a new direct diagnostic run. */
#define SV_VA_SELECTION_HAS_UNFINISHED  0x140BF9410ULL
/* Selection+180 owns a refcounted WEAK handle pointer. Native70AEE0 resolves
 * token+28, int32 alive+8, then cell+10 and typed Ref before equality; replacing
 * a binding retains its new handle and releases the old one. This is not a
 * strong model owner. Current native phases resolve the exact C-selected Ref
 * on GUI and restore previous navigation while true wrapper owners live.
 * Missing/dead handles return false in native curve unfinished queries;
 * expired/replaced/concurrent models are not certified by readable storage. */
#define SV_SELECTION_FIELD_REF_HANDLE   0x180
/* Owned pointer array atE8: int32 capacityF0/countF4. Each pointed set is32B:
 * uint32 ParamID0, owned String suffix8, int64-blick array header10 (data,
 * int32 capacity18/count1C). Complete ctor/763550/getSelectedPoints establish
 * layout. Lookup/getter can ALLOCATE a missing set: not a pure field getter.
 * Current raw/official arrays agree for mouthOpening ParamID8/empty suffix
 * and actual existing keys. No fixed count/pointer lifetime or point indices;
 * commit notification may clear lists and later getter/reselection rebuilds.
 * Native setter input copies borrowed INT64 ARRAY children before consuming
 * its own host key buffer; this does not certify generic nested wire input. */
#define SV_SELECTION_FIELD_POINT_SETS   0xE8
#define SV_SELECTION_FIELD_SET_COUNT    0xF4
/* RV STATIC selection-parent-counters-v1/static-v1: embedded Note-selection
 * receiver at selection+38h. Its borrowed Note* array is +8h/count+14h;
 * prepare also builds a separate contiguous312B original-copy array+38h.
 * LIVE live-v4 official selectNote/getSelectedNotes supply real1/2 Note
 * selections; GUI traversal agrees with actual C group-note objects and
 * independent file values. Owners held, no concurrent invalidation proof. */
/* Same fresh batch: Note-selection38, data+8/count+14 match owned official
 * ARRAY children OBJECT wrappers while outer owner lives. Actual C Note
 * pitch/onset/duration/lyrics match independent sample12Note group (indices
 * 0/2); duplicate selection stays unique, unselect/clear reflected in reads.
 * Pure selection records no model action; no pending Note edits exercised. */
#define SV_SELECTION_FIELD_NOTES        0x38
#define SV_NOTE_SELECTION_FIELD_DATA    0x08
#define SV_NOTE_SELECTION_FIELD_COUNT   0x14
/* RV20261020 build131585 note-selection-current/ida-complete and
 * reuse-complete: full original bodies match current IDA/PE; actual callers,
 * used constants and these four effective Win64 signatures remain compatible
 * with the retained compiled native helpers. These direct GUI diagnostic
 * cores ignore return values; void here does not establish a native result or
 * status contract. Not public C setter APIs or whole UI event controllers.
 *
 * prepare snapshots selected Notes through C109B0 before rebuilding the
 * separate by-value originals. Flag0 preserves canonical durations; flag1
 * clears them BEFORE copying originals. Getter clones/time snapshots still
 * retain the pre-clear values. commit calls C104F0(group,index,-1,1) for
 * selected and optional adjacent Notes, then clears adjacent pointers.
 *
 * Retained independent file/official/actual C/history evidence:
 * note-selection-transient-v1/live-v1 and current-replay-20261020 cover
 * single/pair flag0 prepare, two original-relative moves, commit and restore.
 * note-prepare-clear-v1/replay-v1 covers flag1 zero/nonzero-Ref core resize;
 * it does not prove complete UI note creation. Both flags use these inputs.
 * Shared thunk protection/NULL handling has separate current product proof.
 * No new host execution, arbitrary selection, OOM/exception or stale safety. */
#define SV_VA_NOTE_SELECTION_PREPARE     0x140BFAE90ULL
#define SV_VA_NOTE_SELECTION_COMMIT      0x140BFAD20ULL
typedef void (*SvHostNoteSelectionPrepareFn)(void* selection,uint8_t flag);
typedef void (*SvHostNoteSelectionCommitFn)(void* selection);
/* Owned Array<Note> originals: data+38, signed int32 count+44, complete
 * by-value Note stride138 (312B), separate from borrowed selected Note*
 * data+8/count+14 and each Note's undo clone130/saved times. Originals can
 * survive commit, history and reload: their count is NOT pending state.
 * Adjacent48/50 borrow independently prepared Notes; commit closes them.
 * Resize and move raw oracles cover both adjacent branches and release of
 * active snapshots. Flag1 originals store duration0 after canonical clear,
 * while undo/getter snapshots preserve the original positive file duration. */
#define SV_NOTE_SELECTION_FIELD_ORIGINALS      0x38
#define SV_NOTE_SELECTION_FIELD_ORIGINAL_COUNT 0x44
#define SV_NOTE_SELECTION_ORIGINAL_BYTES       0x138
#define SV_NOTE_SELECTION_FIELD_ADJACENT_LEFT  0x48
#define SV_NOTE_SELECTION_FIELD_ADJACENT_RIGHT 0x50
/* Move: RCX=selection, RDX=signed64 delta, R8D=signed32 pitch delta.
 * R9 is homed but overwritten before semantic read; retain its placeholder
 * so actual optional GroupRef* occupies fifth stack input (offset at Ref58).
 * Writes canonical onset70/pitch64 from separate originals, posts D9B120
 * descriptors, clamps time to global origin, and may snapshot/trim adjacent
 * Notes under overlaplessPlacement. NO pitch clamp in the native core.
 * note-move-boundaries-v1/replay-v1 independently covers signed time/origin,
 * nonzero Ref, legal resulting pitch0/127 and both neighbour trim floors.
 * Diagnostic preflight rejects resulting MIDI outside0..127; not native
 * rejection/clamp proof. The second move is original-relative, not cumulative.
 * C/official getters keep saved values until commit; commit/undo/redo/undo,
 * alias reads and full sample model/history recovery are retained evidence. */
#define SV_VA_NOTE_SELECTION_MOVE        0x140BFA7F0ULL
typedef void (*SvHostNoteSelectionMoveFn)(void* selection,int64_t delta,
                                        int32_t pitch_delta,uintptr_t reserved,
                                        void* reference);
/* Resize: DL=uint8 left, R8D=signed32 pixels, R9=borrowed actual TimeGrid*,
 * fifth=actual optional GroupRef*. Converts pixels/grid double48 to truncated
 * signed64 time; minimum quarter/division5C/2 and native snapC8D830. Ref58
 * supplies global coordinates for snapping/origin clamp, then converts local.
 * note-selection-resize-v1/write[-left/right-limit]-replay-v1 and
 * note-resize-reference-v1/replay-v1 cover fixed division8/snap1, overlapless,
 * single/pair, left/right, selected minimum/origin, adjacent gap/trim/bounds,
 * zero/nonzero Ref, negative local onset and shared aliases. Second resize is
 * original-relative; snapshot-hidden C/official values become canonical after
 * commit, and selected/adjacent restore together through official history.
 * Current full helper equals note-move-boundaries-v1/helper-v2. Earlier
 * resize-only helpers lack later move mode; original resize requests cannot
 * enter it. Native prepare/resize/commit and normal cleanup inputs preserved.
 * Flag1 evidence above is a separate core path. No complete UI, other grid/
 * preference modes, per-destructor/audio or arbitrary input certification. */
#define SV_VA_NOTE_SELECTION_RESIZE     0x140BFA2C0ULL
/* Native adjacent trim floor, separate from current-grid selected minimum.
 * Both move directions reach this numeric floor in the retained boundary
 * oracle; resize fixed-grid cases only reach a larger snap quantum. A floor
 * can retain overlap; never apply UI clamping to public C scalar setters. */
#define SV_NOTE_SELECTION_ADJACENT_MIN_BLICK 44100000
typedef void (*SvHostNoteSelectionResizeFn)(void* selection,uint8_t left,
                                          int32_t pixels,void* grid,void* reference);
/* RV20261020 same current batch: full editor owner/derived ctor, original
 * RTTI and grid cores/descriptors agree with IDA/PE. Editor+B8 is a borrowed
 * derived grid pointer1415A23C0; normal UI local grid uses base14158DD58.
 * Derived RTTI has the base at nonvirtual offset0; do not require base vptr
 * on the editor object. Earlier read-live-v1/v2 type-gate failures retained.
 * Current full helper/used constants/signatures equal its compiled producer.
 * note-selection-resize-v1/read-replay-v1 independently covers actual fixed
 * division8/snap1, signed snap results, initialized preferences and unchanged
 * model/current/history. Never fabricate a grid or write grid fields. */
#define SV_EDITOR_FIELD_TIME_GRID      0xB8
#define SV_TIME_GRID_FIELD_SCALE       0x48
#define SV_TIME_GRID_FIELD_DIVISION    0x5C
#define SV_TIME_GRID_FIELD_SNAP_ENABLED 0x61
#define SV_VT_TIME_GRID_BASE           0x14158DD58ULL
#define SV_VT_TIME_GRID_EDITOR         0x1415A23C0ULL
#define SV_TIME_GRID_DIVISION_AUTOMATIC 0xFF01
#define SV_TIME_GRID_RESIZE_FALLBACK_DIVISION 32
/* Effective signed int32 EAX division consumed by native snap/resize. Double
 * scale48, raw mode5C; 5px threshold,10px for automaticFF01. Mode0 starts
 * division1, DISTINCT from resize minimum's fallback32. Wide division inside
 * the core is not a separate public 64-bit result contract. Retained live is
 * fixed mode8 only; arbitrary zoom/modes and invalid grid are not certified. */
#define SV_VA_TIME_GRID_AUTOMATIC       0x140C8CE90ULL
typedef int32_t (*SvHostTimeGridAutomaticFn)(void* grid);
/* Signed64(grid*,value,minimum,base,uint8 left), returnRAX. Division0 or
 * snap61==0 returns input; otherwise native signed nearest-grid rounding and
 * edge minimum adjustment. Resize supplies global Ref coordinates before
 * converting local. Original signed quotient oracle includes negative inputs
 * and both edge adjustments; fixed8/snap1 only. Disabled/FF01/other modes
 * remain complete STATIC evidence, not new live or full UI certification. */
#define SV_VA_TIME_GRID_SNAP            0x140C8D830ULL
typedef int64_t (*SvHostTimeGridSnapFn)(void* grid,int64_t value,int64_t minimum,
                                     int64_t base,uint8_t left);
/* No-input singleton getter returns pointer but CAN initialize/allocate if
 * slotNULL. Current diagnostics first require initialized nonNULL slot, then
 * compare identity. Bool query takes a real24B descriptor {narrow group*,
 * narrow key*,default byte16}, returns AL, owns/releases its String/Var temps.
 * Scope is only these two original Editor descriptors, both default1 and
 * observed1. Retained resize/move oracles corroborate enabled neighbour trim;
 * this is not a global configuration/activation query or persistence proof.
 * Disabled settings, lazy initialization and preference writes untested. */
#define SV_VA_PREFERENCES_INSTANCE_SLOT 0x14191CBF8ULL
#define SV_VA_PREFERENCES_GET           0x140703A40ULL
#define SV_VA_PREFERENCES_BOOL          0x140707410ULL
#define SV_VA_PREF_OVERLAPLESS_PLACEMENT 0x141365FF8ULL
#define SV_VA_PREF_OVERLAPLESS_RESIZING  0x141366010ULL
typedef void* (*SvHostPreferencesGetFn)(void);
typedef uint8_t (*SvHostPreferencesBoolFn)(void* preferences,const void* descriptor);
/* selection-reads-v1 no-hook native replay: type uint32/suffix owned String,
 * key header data/capacity/count at10. Positive mouthOpening ParamID8/empty
 * suffix and actual0/2/4/3 keys vs file positions; other sampled sets empty.
 * Reading these borrowed fields does not retain any native owner. */
#define SV_POINT_SET_FIELD_TYPE         0x00
#define SV_POINT_SET_FIELD_SUFFIX       0x08
#define SV_POINT_SET_FIELD_KEYS         0x10
#define SV_POINT_SET_FIELD_KEY_COUNT    0x1C
/* RV STATIC automation-overlay-v1/selection-static-v1 and
 * selection-controller-v1/static-v1/{curve_stage_caller,curve_commit_caller}:
 * effective inputs prepare(TrackInnerSelectionState*) / commit(same*),
 * return ignored. BF89A0 consumes selected key lists into curve staging;
 * BF8410 commits staged curves and rebuilds lists from moved keys.
 * Curve-only CDE680/CDE130 route; not Note drag/parent-counter proof.
 * LIVE live-v3/verification-live-v4: each controller entry and target core
 * stage/commit observed onGUI50972; four trees and selected keys agree
 * with sample/+16 oracle; two public C undo/redo/undo sequences pass.
 * Native selection input uses BFE400 below; bridge list input unsupported.
 * Return remains ignored; no void-return or full event-controller claim. */
#define SV_VA_SELECTION_STAGE_POINTS    0x140BF89A0ULL
#define SV_VA_SELECTION_COMMIT_POINTS   0x140BF8410ULL
/* RV STATIC selected-points-controller-v1/selection-static-v3:
 * official selectPoints BODY B9AE60 calls BFE400(self,ParamID*,array*).
 * ParamID suffix ref and array int64 buffer are CONSUMED; header borrowed.
 * Existing blick keys only; not indices. Native return ignored, not typed.
 * argument-static-v1:703490(array*,int32 capacity) resizes using host realloc,
 * leaves count unchanged; A16150 frees that buffer. Diagnostic temp arguments
 * only, never allocate a native-owned buffer through Frida Memory.alloc.
 * LIVE live-v3: host capacity allocation + existing-key input onGUI50972;
 * header count resets0, exact transferred buffer freed once during select.
 * Model points unchanged by selection, official selected-key getter agrees.
 * Official selectPoints BODY was NOT invoked (bridge list input -32602);
 * only native positive keys, empty suffix and bounded allocations covered. */
/* RV fresh STATIC+indirect no-hook LIVE selection-reads-v1: B9AE60 arity2
 * official selectPoints copies borrowed real-layout ARRAY INT64 children
 * through733020/tag60, converts tag18, cleans temp tag58, builds native-owned
 * consumed buffer before calling this core.4 official select/unselect calls
 * retain input bytes/admit via tag40 and return VOID. Core not directly
 * diagnostic-called in this batch; no generic ARRAY copy/escape promise. */
#define SV_VA_SELECTION_SELECT_POINTS   0x140BFE400ULL
#define SV_VA_BLICK_ARRAY_SET_CAPACITY   0x140703490ULL
#define SV_VA_HOST_FREE                 0x140A16150ULL
/* RV STATIC+LIVE build131585 root-reads-v1/static-v1/activeWindow:
 * sdk-live-v1 helper reached onGUI34760 from worker SDK root getter;
 * no effective inputs,
 * borrowed window in RAX; temporary shared-owner bump released before return.
 * baseline-v2 observes old worker call. GUI lifetime required, no retain. */
typedef void* (*SvHostActiveWindowFn)(void);
/* RV STATIC build131585 playback-v1/{static-v1,static-v2,registrations-v1,
 * static-replay-v2}: effective ignored-return(typed Playback*,uint8 mode),
 * RCX/DL; official arity0/VOID BODY B94D60 supplies DL=0. Entry R9B spill
 * is never read: not evidence of a fourth effective argument. Uses stream
 * +98h, document/project and audio interfaces; not a pure status setter.
 * C consumer now uses the typed GUI transport owner, centralized function
 * type and branch admission; control-boundaries-after-v8:479 isolated checks.
 * SCOPED LIVE control-live-v1/control-live-replay-v1: actual exported C
 * play creates a wrapper, advances head, reuses wrapper in explicit session;
 * model/seeded undo action retained. head-bracket-live-v1/replay adds one
 * play/pause pair and8 bracketed active reads. DL0/loop0 only; no audible
 * waveform, every callback, disposal-count or general audio-lifetime proof.
 * Original before-v2 and after-v7 failures retained.
 * CURRENT bounded source/ABI + raw control reuse: above Playback note. */
#define SV_VA_PLAYBACK_PLAY_NATIVE      0x140ab6d20ULL
/* RV STATIC build131585 playback-v1/static-v1/playBody supplies DL0;
 * AB6D20 consumes RCX/DL, caller ignores result. Not an inferred XMM return. */
typedef void (*SvHostPlaybackPlayFn)(void* playback, uint8_t mode);
/* RV STATIC same batch: double(typed Playback*) in XMM0. If byte+78h set,
 * returns double+70h; else NULL stream+98h ->0. Non-NULL stream's int32+14h
 * rate is eagerly read BEFORE state+90h==4 returns double+68h; otherwise
 * interface+A0 slot5 int64 samples / rate. AB7944 precedes branch AB794D;
 * old pseudocode hid that read, corrected after real-byte child fault v2.
 * Status-only94h span is insufficient (needs at least A8h before following
 * interfaces); type/lifetime/dependent interface bounds still matter.
 * Legacy C only dispatched. Typed GUI/adjusted A8h and branch dependency
 * checks now pass read-boundaries-after-v3 incl11 original native-byte
 * cases in an isolated child. RV LIVE build131585 playback-v1/read-live-v2
 * + read-live-replay-v1: three worker/GUI read rounds agree with raw state4
 * cached+68h bits0 and official getter, stream rate48000 readable.
 * SCOPED LIVE head-bracket-live-v1/head-bracket-replay-v1:579 independent
 * checks,8 active GUI reads bracket actual C getter by int64 sample reads;
 * samplesBefore/48000 <= C head <= samplesAfter/48000. Samples move between
 * reads: snapshots are not atomic. No live override/NULL-stream/zero-rate,
 * loop or arbitrary lifetime proof.
 * CURRENT unchanged reader/guard + raw read/active brackets: above note. */
#define SV_VA_PLAYBACK_HEAD_NATIVE      0x140ab7910ULL
typedef double (*SvHostPlaybackHeadFn)(void* playback);
/* RV STATIC same batch: effective ignored-return(typed Playback*), RCX;
 * official arity0/VOID BODY B94B30. byte+95h==0 tail-jumps AB7260 stop path;
 * otherwise snapshots head+68h and sets state4/notification when needed.
 * Distinct from play(mode1). C consumer now uses typed GUI/branch admission;
 * control-boundaries-after-v8 includes original-byte state4 no-ops.
 * SCOPED LIVE control-live-v1/control-live-replay-v1:7 C pause calls cover
 *2 refusals,3 paused no-ops and2 active stop-to-start pauses, with session
 * and history preserved; head-bracket-live-v1 adds another active pause.
 * byte95h=0, start0 only; flag1, loop, per-callback completion, audible stop
 * and concurrent object lifetime remain unproved.
 * CURRENT unchanged control dependencies + raw C replay: above note. */
#define SV_VA_PLAYBACK_PAUSE_NATIVE     0x140ab7370ULL
/* RV STATIC same batch pauseBody: RCX only, ignored result; byte+95h==0
 * tail-calls AB7260. No invented play(mode1) equivalence. */
typedef void (*SvHostPlaybackPauseFn)(void* playback);
/* RV STATIC build131585 notification-chain-v1/static-v1/nestedDirty:
 * effective void(nested_object*), allocates24B descriptor14159CC90 then
 * D9B120(object,descriptor,async=0). That constructs a path and D99CE0
 * synchronously invokes three listener lists, consuming the descriptor.
 * notification-chain-v1/{mutation-v1,history-worker-v2}: official onset edit
 * and history observe all4 listeners enter/return on the GUI thread before
 * finish, matching current Project/root path. Onset BODY inlines this pattern;
 * helper entry itself remains static-only. No AI/paint completion proof. */
#define SV_VA_NOTE_MARK_DIRTY           0x140beab20ULL
/* RV STATIC+LIVE build131585 note-time-v1/{static-v1,sdk-snapshots-v1}:
 * effective prepare(group*, int32 note_index), return unused. It copies
 * canonical onset/duration to Note+120h/+128h and sets Note+118h=1. */
#define SV_VA_NOTE_UNDO_PREPARE         0x140c109b0ULL
/* Effective int32 commit(group*, int32 note_index, int32 target_index, uint8 record),
 * returning the resulting sorted index. Current diagnostics ignore this return;
 * official time setters use target_index=-1, record=1. Clears
 * the Note snapshot flag before later notifications/history operations.
 * Two valid time setters + undo/redo/undo observed; other flags, reordering,
 * invalid arguments and universal observer/repaint parity remain unverified. */
#define SV_VA_NOTE_UNDO_COMMIT          0x140c104f0ULL
/* RV STATIC build131585 note-attributes-v1/pending-static-replay-v1 (50):
 * effective Win64 inputs, return deliberately ignored. prepare creates the
 * real time flag/saved times/owned Note clone and increments Group+2C0;
 * commit(index,-1,1) clears flag/clone, submits an action and decrements2C0.
 * A no-change commit may be suppressed downstream; static code alone does
 * not prove history neutrality. Only valid attached index0 is admitted by
 * the diagnostic. Nested/invalid/reorder/allocation failure unverified. */
typedef void (*SvHostNoteUndoPrepareFn)(void* group,int32_t index);
/* RV STATIC build131585 current-bracket-static-20261020: C10985 moves
 * resulting index R12D to EAX on the common return path. This is not a
 * success bool or history status. Prior ignored-return calls have the same
 * input ABI; prepare has no result contract. No new invalid/nested calls. */
typedef int32_t (*SvHostNoteUndoCommitFn)(void* group,int32_t index,int32_t target,uint8_t record);
/* RV SCOPED LIVE note-attributes-v1/pending-reads-replay-v1(245),
 * pending-replay-v1(276),build131585: two direct GUI brackets use these exact
 * inputs on valid attached sample Note index0. No-change commit leaves actual
 * undo count/cursor/dirty/next-boundary unchanged, clears clone/active/count;
 * finish follows bracket closure. No general no-op/action filtering claim. */
/* RV STATIC build131585 notification-chain-v1/static-v1/projectNewUndo:
 * effective void(project*), reads manager* at+38h, sets manager+88h=1,
 * resets manager+70h transaction label. No model notification or UI flush;
 * next recorded action opens a transaction. history-worker-v2 verifies actual
 * C worker -> Project cast/new boundary on GUI40392, pending=1; NULL/wrong
 * receiver reject without native call. Missing slot/dispatch isolated only. */
/* RV CURRENT 2026-10-19 history-current/reuse-v2: complete current history,
 * GUI dispatch/finish consumers and used ABI match retained compiled sources.
 * ida-bytes.json rechecks complete original new-boundary/undo/redo bodies and
 * IDA bounds. Reuses scoped worker C results above, not a new host execution
 * or an extension of original listener observations to all current setters. */
#define SV_VA_PROJECT_NEW_UNDO_NATIVE   0x140d9a9f0ULL
/* RV STATIC+LIVE build131585 notification-chain-v1/history-worker-v2:
 * bool(manager*) in AL; three actual exported C worker undo/redo/undo steps
 * on GUI40392 change cursor -1/+1/-1 and restore onset from saved file.
 * Rooted synchronous notifications reach all4 registered listeners; active
 * SDK session finishes once after success, inactive/empty history does not.
 * Empty native false and NULL/wrong-type rejections pass. Not all action
 * types/async UI/dirty/synthesis or stale Project lifetime proof. */
#define SV_VA_UNDO_MANAGER_UNDO         0x140f4a640ULL
#define SV_VA_UNDO_MANAGER_REDO         0x140f4a4b0ULL
#define SV_PROJECT_FIELD_UNDO_MANAGER   0x38 /* RV STATIC+LIVE same batch: borrowed manager*, actual native boundary/step receivers match; do not treat as embedded storage. */
/* RV STATIC build131585 note-time-v1/static-v1/{0x140f4a640,0x140f4a4b0}:
 * both consume manager* in RCX and return bool in AL. Direct fields end at
 * manager+89h (saved/restored insideUndoRedo byte). Minimum readable span,
 * not allocation size or proof of arbitrary manager lifetime. Worker fix in
 * history-worker-v2 verifies all native calls/RTTI on GUI40392; protected-tail
 * rejection and adjusted Project receivers remain isolated test coverage. */
#define SV_UNDO_MANAGER_ACCESS_BYTES    0x8A
/* RV STATIC build131585 track-retention-v1/dirty-static-v1:
 * A865D0/DA96A0 read these through document+58h. F48F30 allocates32B
 * transaction records and writes +18h = seconds*1000+fraction from A28A28,
 * NOT a Track pointer/UUID. Document+DC is undo cursor (+58+84), +A8 is
 * transaction array (+58+50), +B4 count (+58+5C). Saved stamp comparison
 * supplies title '*' / save confirmation only when A8B9B0 permits the check.
 * LIVE live-v3/replay-v3: GUI read-only fields and WinAPI title observations
 * across2 delete/4 undo/2 redo: mismatch/star on delete/redo, saved token/no
 * star on undo. No writes or direct calls to new dirty predicates/updater.
 * Pending/multiwindow behavior and timestamp uniqueness not established. */
#define SV_DOC_FIELD_UNDO_STORAGE             0x58
#define SV_UNDO_FIELD_TRANSACTIONS            0x50
#define SV_UNDO_FIELD_TRANSACTION_COUNT       0x5C
#define SV_UNDO_FIELD_CURSOR                  0x84
/* RV STATIC build131585 notification-chain-v1/static-v1/projectNewUndo:
 * D9AA00 writes byte[manager+88h]=1; F48F30 consumes transaction state.
 * SCOPED LIVE playback-v1/seek-live-v2: Note seed makes this byte0; successful,
 * equal and rejected C seeks preserve0 and the same one undoable action.
 * Raw replay270781 checks includes undo/redo/undo and reopen restoration.
 * Diagnostic read only; no general transaction/observer/lifetime proof. */
#define SV_UNDO_FIELD_NEXT_TRANSACTION        0x88
#define SV_UNDO_TRANSACTION_FIELD_STAMP       0x18
#define SV_DOC_FIELD_SAVED_TRANSACTION_STAMP  0x2770
typedef void (*SvHostProjectUndoBoundaryFn)(void* project);
typedef bool (*SvHostUndoManagerStepFn)(void* manager);
/* RV STATIC same batch: (editor, track, uint8 flag, group_ref), old SDK passed
 * ref/0 in reverse positions. C2 editor_select_core @140AA218C/19C and
 * editor_update_caller @140AC3E8C..EA4. SDK now uses official setter closures;
 * no direct call to this lower-level core. LIVE live-v2 observes correct
 * lower-core flag/ref positions onGUI50972 during official C navigation,
 * including cross-track groups. No full pending-edit/controller proof. */
#define SV_VA_MAIN_EDITOR_SET_TG        0x140aa2170ULL
/* RV STATIC read-fixes-v1/project-open-{static,dependencies} and project-install-chain:
 * (document, owned String* path), consumes path text ref at140A85312 onward.
 * Caller140A7C8DB clones the path ref before call; normalization helper overwrites
 * incoming R8 before use. Installation chain ends replacing document+0x2718.
 * Must run on GUI thread, with disposable current document content. Native open
 * LIVE: read-fixes-v1/deployment-v1 loads byte-exact copy, path/11 tracks match;
 * fixed dispatcher and installed/local SHA equality, owned test PID18228.
 * LIVE build131585 project-open-json-v1/escaped-retention-v1 adds escaped
 * Unicode/emoji sample-copy path/readback/restoration on owned PID52124;
 * rejections-live-v1:13 rejected requests never reach this native entry.
 * Current: project-open-current/replay-final.json checks full chain/consumers, active-session finish, Unicode/restoration and path rejection. SV_OK requires filename/content readback; legacy/corrupt-file UI unproved. */
#define SV_VA_HOST_OPEN_PROJECT_PATH    0x140A84EB0ULL
/* RV STATIC build131585 inline-signatures-v1/static-v1/projectOpen plus
 * read-fixes-v1/project-open-dependencies: RCX=document, RDX=owned String*
 * path, ignored return. Incoming R8 is not required: normalization
 * overwrites it before use. Final text-16 atomic release consumes the path
 * reference; do not release it again. Existing native-open live batches
 * observe path/content replacement, not a meaningful RAX success code.
 * SCOPED LIVE inline-signatures-deployment-v1/inline-signatures-reads-v1:
 * rebuilt adapter opens the unchanged sample copy; independent read replay
 * verifies3 rounds/42refs/518 Note occurrences. No entry RAX trace. */
typedef void (*SvHostProjectOpenFn)(void* document, uintptr_t* owned_path);
#define SV_VA_JUCE_STRING_CTOR          0x140805450ULL /* narrow-byte constructor, not UTF-8 */
#define SV_VA_JUCE_STRING_FROM_UTF8     0x1408059A0ULL /* RV STATIC+LIVE note-text-setters-v1: SvHostUtf8StringCtorFn below; text=header+16, int32 refs text-16, uint64 capacity text-8. */
#define SV_VA_JUCE_STRING_RELEASE       0x140709960ULL /* RV STATIC+LIVE same batch: SvHostStringReleaseFn below; -1 atomic ref, free on final -1 stored count, slot not cleared. */
/* RV STATIC+LIVE build131585 note-text-setters-v1/{string-static-v1,live-v4,
 * verification-live-v2}: effective MSx64 constructor returns its out slot in
 * RAX; consumers ignore that return. New native text differs from caller bytes,
 * clearing the caller buffer leaves Note/official/C/history text intact.
 * Release consumes one slot reference; empty singleton exempt. Nonempty SDK
 * argument release hits one LOCK XADD(-1), atomic old EAX captured at70997C.
 * Global entry/exit refcounts include concurrent owners (live-v2:6->4), so
 * their difference is not the SDK delta. Constructor and String-conversion
 * RAX=out slot observed; SDK release leaves its slot unchanged. Centralized
 * types rebuilt/deployed after nonidentical optimized assembly, not merely
 * inferred equivalent. No universal leak/lifetime proof. */
/* RV CURRENT build131585 binding-string-current/{ida-final,reuse-final-v2}:
 * complete ctor/release/String-copy bytes and current IDA bounds match the
 * original PE. All compiled private source tokens match thunk-errors build;
 * retained actual C Unicode/long text, protected rejection and history/clean
 * restoration remain applicable. No new host call or universal leak/OOM proof.
 * Native release return is ignored; void models SDK usage, not a host status.
 * Constructor copies bytes but is not the SDK's UTF-8 validation boundary. */
typedef uintptr_t* (*SvHostUtf8StringCtorFn)(uintptr_t* out_slot, const char* utf8);
typedef void (*SvHostStringReleaseFn)(uintptr_t* slot);
/* RV STATIC build131585 track-retention-v1/database-static-v1: effective
 * inputs(Ref*,out[7] owned Strings), RAX=out. Copy local+80h; empty name on
 * non-main Ref with typed Track parent inherits the whole main descriptor.
 * Nonempty local languageOverride replaces BOTH override strings. Version
 * -2 inherits; other local version replaces; final -2 normalizes to -1.
 * live-v1 (read-only failure) observed Natalie2/Hayden2 inheritance, not
 * identity loss; its file oracle incorrectly compared raw local descriptors.
 * Caller releases7 fresh references; no installed/activation inventory proof.
 * LIVE live-v3/replay-v3: all attached descriptors vs independent resolved
 * file oracle across sample/FX-only delete6/undo/redo/final undo; main/extra
 * identity retained. Not all possible override/version/inheritance cases. */
/* RV LIVE build131585 project-singers-v1/fixed-live-v2 + fixed-replay-v3:
 * public project count/scan/exact membership compose this resolver through
 * typed SDK navigation over all42 main/extra Refs in one GUI snapshot. File
 * oracle agrees with all seven fields of each256B descriptor; five unique names.
 * Worker C queries equal GUI queries; capacity1 returns-7 without writes,
 * NULL/zero/negative capacities return-2/-3/-3. No new host signature or
 * refcount-tracing claim; >16/distinct-extra-only cases are isolated tests,
 * not live sample coverage. Project binding is NOT installed/activated state. */
#define SV_VA_REF_RESOLVE_DB_DESC       0x140C13070ULL
/* RV STATIC build131585 database-setters-v1/static-v1/databaseSetter:
 * C0F4B2 addresses Ref+80h as seven local owned String slots. Local storage
 * differs from C13070's resolved/inherited descriptor; diagnostic reads only.
 * LIVE live-v1/sdk-replay-v1:all42 match file before binds and after final
 * undo, including empty local names and inherited version sentinels. */
#define SV_REF_FIELD_DATABASE          0x80
/* RV current product 2026-10-19 voice-current/live + replay-final: worker C
 * Track/mainRef and extra-Ref database binds, local/effective inheritance,
 * actual C invalid-UTF8 refusal, caller256B overwrite, C descriptor readback,
 * undo-redo-undo and complete captured model/history0/0 restoration pass.
 * Exact old public/private typed wrappers and validation remain; new common
 * owner is observed directly. No new equal/atomic/detached/pending proof. */
/* RV STATIC build131585 database-setters-v1/static-v1,v2/static-replay-v3:
 * RCX=Ref*, RDX=seven owned String slots, R8B=byte recordUndo; return ignored
 * (inherited double unproved). UI sites explicitly set r8b=1; old pointer-mode
 * comment is disproved. Equal seven fields skip action/assign/event but still
 * tail-consume all inputs709AF0. Changed path:184B action iff byte nonzero,
 * assign767DB0(Ref+80,input),136B event/D9B120, release old snapshot and input.
 * Action14159D7C0 slot1=D9A530 skips first perform then slot6=C144E0 NEW+80;
 * slot2=C145B0 OLD+48 is undo. static-v1 action filenames are inverted.
 * Core has no RTTI/pending checks. Common typed owner repairs archived gaps.
 * LIVE database-setters-v1/live-v1 + sdk-replay-v1:4 actual C Track/main/extra
 * binds,8 equal-descriptor no-ops without history,12 history steps,20 typed/
 * text refusals;42 local/effective descriptors and captured other fields
 * restored. No live atomic-refcount, arbitrary pending/stale/foreign/detached,
 * all UTF8 capacities, installed/activation or audible synthesis proof. */
#define SV_VA_REF_SET_DB_DESC           0x140C0F490ULL
/* Effective MS x64 input contract above; deliberately ignore the unproved
 * native return. Inputs must be seven independently owned host Strings.
 * database-setters-v1 repair uses the shared typed GUI setter owner;
 * LIVE evidence above; explicit/implicit ownership and caller overwrite
 * checked. All7 input lifetimes follow static ownership, not a live ref trace. */
typedef void (*SvHostDatabaseSetterFn)(void* ref,uintptr_t* owned_descriptor,uint8_t record_undo);
#define SV_VA_DESC_RELEASE_ALL          0x140709AF0ULL /* release all seven refs, no nulling */
#define SV_DB_FIELDS 7                   /* RV sdk-admission/static: full C13070 copies/inherits seven independently owned Strings; 709AF0 releases 6..0 without nulling. Not installed inventory. */
/* RV STATIC build131585 voice-c-v1/static-v1, effective MSx64 RCX=Ref, RDX=out[7],
 * RAX=out. Each String is a fresh owner, released even on decode failure.
 * 709AF0 assumes all7 non-NULL; partial diagnostic results must release each
 * non-NULL slot through the verified String release, never call it on NULLs.
 * LIVE sdk-live-v1/sdk-replay-v1: all53 attached sample objects (Track/main
 * and extra Refs) expose exact effective descriptor fields through public
 * getters. Aggregate709AF0 was statically checked, not called on partials;
 * production sv_voice.c releases slots in reverse with StringReleaseFn.
 * No installed/activated inventory or live allocation-failure proof. */
typedef uintptr_t* (*SvHostResolveDatabaseFn)(void* ref, uintptr_t* owned_strings);
/* RV STATIC name-setters-v1/static-v1..v4: effective ignored-return
 * (typed Track*,owned String* consumed,uint8 history), RCX/RDX/R8B.
 * Retains/exchanges String+38h, releases previous and input refs even equal.
 * Builds96B action14159DB58 via7740C0 old/new strings+48h/+50h, same current
 * color+40h into action+58h/+5Ch; posts24B14159D980; history1 calls slot7,
 * history0 deletes the temporary action. C14930 undo old, C14850 redo new
 * via color setter+C0D960(history0), first-skip slot1 D9A530.
 * INDIRECT LIVE name-setters-v1/{live-v1,live-replay-v1,shared-live-v1,
 * shared-replay-v1}: legacy direct-core owner removed, public C uses official
 * closure; equal names advance history, Track colors/model restore. Combined
 *96 native steps/16 changes/4 equal/60 history/12 refusals; no standalone
 * direct-core call, per-atomic trace or arbitrary stale/foreign guarantee. */
#define SV_VA_TRACK_SET_NAME_CORE       0x140C0D960ULL
/* RV STATIC same batch: ignored-return(Group*,owned String* consumed,uint8
 * history). Exchange+38h, post24B14159DD50; history1 builds88B14159D800,
 * old/new+48h/+50h and calls slot7. C154E0 undo old/C15410 redo new call
 * C0E440(history0), no Note prepare/commit. Atomic refs use lock inc and
 * lock xadd(-1), not a caller-owned borrowed String. INDIRECT LIVE same name
 * batch through official closure: Group main/library/shared alias name/history,
 * caller buffer poison/free and fresh C readback; all captured fields restore.
 * Direct-core owner removed. No standalone raw-core or atomic live trace. */
#define SV_VA_NG_SET_NAME_CORE          0x140C0E440ULL

/* Readability is a point-in-time check, not a lifetime/ownership guarantee. */
static inline bool sv_memory_readable(const void* ptr, size_t bytes) {
    uintptr_t current = (uintptr_t)ptr;
    if (!current || !bytes || bytes > UINTPTR_MAX - current) return false;
    uintptr_t end = current + bytes;
    while (current < end) {
        MEMORY_BASIC_INFORMATION region;
        if (VirtualQuery((const void*)current, &region, sizeof(region)) != sizeof(region) ||
            region.State != MEM_COMMIT || (region.Protect & (PAGE_GUARD | PAGE_NOACCESS))) return false;
        DWORD access = region.Protect & 0xff;
        if (access != PAGE_READONLY && access != PAGE_READWRITE && access != PAGE_WRITECOPY &&
            access != PAGE_EXECUTE_READ && access != PAGE_EXECUTE_READWRITE && access != PAGE_EXECUTE_WRITECOPY) return false;
        uintptr_t next = (uintptr_t)region.BaseAddress + region.RegionSize;
        if (next <= current) return false;
        current = next;
    }
    return true;
}

/* Protection admission only; executable memory is not signature/lifetime proof. */
static inline bool sv_memory_executable(const void* ptr) {
    MEMORY_BASIC_INFORMATION region;
    if (!sv_memory_readable(ptr, 1) || VirtualQuery(ptr, &region, sizeof(region)) != sizeof(region)) return false;
    DWORD access = region.Protect & 0xff;
    return access == PAGE_EXECUTE || access == PAGE_EXECUTE_READ ||
           access == PAGE_EXECUTE_READWRITE || access == PAGE_EXECUTE_WRITECOPY;
}

static inline bool sv_is_valid_ptr(const void* ptr) {
    return sv_memory_readable(ptr, sizeof(uintptr_t));
}

static inline bool sv_is_host_object(const void* ptr, size_t bytes) {
    if (!sv_memory_readable(ptr, bytes)) return false;
    uintptr_t table = *(const uintptr_t*)ptr;
    MEMORY_BASIC_INFORMATION region;
    return table >= SV_HOST_IMAGE_BASE && sv_is_valid_ptr((const void*)table) &&
        VirtualQuery((const void*)table, &region, sizeof(region)) == sizeof(region) &&
        region.Type == MEM_IMAGE && (uintptr_t)region.AllocationBase == SV_HOST_IMAGE_BASE;
}

/* ---- Generic thunk invoker (ledger SS18): host method-closure ABI ----
 * invoke = methodTable[2](&closure, &result, &ctx); both thunk forms (direct
 * or trampoline) read env from closure+8. SvThunkContext below defines the
 * separate self/argument-array pointers; var/result = { typeTag, 8-byte value }. */
#define SV_THUNK_TBL_SV_GET_PROJECT            0x141599D78ULL
#define SV_THUNK_TBL_PROJECT_GET_TRACK         0x141598CC8ULL
/* RV STATIC build131585 object-creation-v1/c-getters-static-v1/v2:
 * slot2 B8E430 -> BODY BA8F30, argc1/Lua index1 means embedded main Ref;
 * returns owned OBJECT via env factory, not raw Ref*. c-live-v4 consumes
 * its result then getTarget's owned Group for the copying SV.create path. */
#define SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE 0x14159B7E0ULL
#define SV_THUNK_TBL_SV_GET_COMPUTED_PITCH     0x14159BFC0ULL
/* RV STATIC build131585 computed-pitch/readiness-static complete bytes:
 * BC7670 uses env.document+28E0 as a nested pointer-array cache. B33570
 * indexes track by parent provider, Ref by main0/extra provider+1; returns
 * borrowed cache entry or NULL. Missing entry, or any phrase+AC !=1, makes
 * official getComputedPitchForGroup return[]. These are read-only diagnostic
 * fields, not a computation trigger or installed/activated voice proof.
 * LIVE readiness-live: all42 sample Ref caches exist;518 record states all0,
 * matching independent file note-instance cardinalities. Thus the observed
 * empty-array condition is the state!=1 guard, not missing cache entries.
 * State0 cause and usable DOUBLE/VOID results remain unverified. */
#define SV_DOC_FIELD_COMPUTED_PITCH_CACHE     0x28E0
#define SV_COMPUTED_ARRAY_FIELD_DATA          0x00
#define SV_COMPUTED_ARRAY_FIELD_COUNT         0x0C
#define SV_COMPUTED_REF_FIELD_PHRASES         0x20
#define SV_COMPUTED_REF_FIELD_PHRASE_COUNT    0x2C
#define SV_COMPUTED_PHRASE_FIELD_STATE        0xAC
/* RV STATIC computed-pitch/scheduler-context-static/schedulerRun: every
 * record in the selected range must have +A8==1 before the pitch job runs;
 * +A8==2 takes its terminal early-return branch. Distinct from +AC sampled
 * by the official computed-pitch BODY. B359F0 writes 2 on missing engine
 * with nonempty database name, and on other errors; not a unique cause.
 * RV LIMITED READ cause-live: all518 records A8=2/AC=0; locked manager
 * header count0 prevents current descriptor resolution. This does not prove
 * installed/activated inventory or every historical state transition. */
#define SV_COMPUTED_PHRASE_FIELD_PREREQUISITE 0xA8
/* RV PARTIAL STATIC build131585 fx-setters-v1/input-scalar-static-v1 and
 * input-replay-v4 (459 checks): NUMBER+10h=7FD550 int32(const value-slot*),
 * BOOL+30h=7FD950 uint8(const value-slot*), DOUBLE+20h=7FD810
 * double(const value-slot*); each is one load then RET, no retain/copy.
 * BODY's23 register-indirect calls use slots10h(1),20h(15),30h(4),38h(3),
 * separate from two env error callbacks. No input Var copy/cleanup slot
 * appears in this dispatch set. Complete tree lifetime/escape and actual
 * setter/session/undo remain outside this static conversion evidence. */
#define SV_THUNK_TAG_NUMBER   0x1415C0F80ULL   /* +0x10 identity toInt: int32 value */
#define SV_THUNK_TAG_BOOL     0x1415C3930ULL   /* low-byte boolean; ledger §18.15 */
#define SV_THUNK_TAG_INT64    0x1415C39B0ULL   /* int64 value (slot4 toDouble) */
/* RV STATIC+SCOPED LIVE build131585 scale-coercions-v1: String slot28
 * FD6C0 reads full qword; +/-4294967297 remain exact signed decimal in
 * native output. This extends String conversion only, not toDouble proof. */
#define SV_THUNK_TAG_DOUBLE   0x1415C1000ULL   /* double value stored inline */
#define SV_THUNK_TAG_OBJECT   0x1415C38B0ULL   /* +0x38 identity getObject: wrapper* */
#define SV_THUNK_TAG_VOID     0x1415C0CC0ULL
/* RV STATIC build131585 null-result/static: Project.getNoteGroup BODY
 * BA0280 returns this distinct null tag when UUID lookup BF0760 misses.
 * Flag byte1=1; official Var->Lua B835D0 maps flags0/1 to Lua nil.
 * +58 cleanup7067D0 is no-op; +60 copy7FD4C0 copies the value slot.
 * The producer need not initialize value: never decode it as a pointer. */
#define SV_THUNK_TAG_NULL     0x1415C0ED0ULL
#define SV_THUNK_TAG_STRING   0x1415C3A50ULL
#define SV_THUNK_TAG_ARRAY    0x1415C0E50ULL
/* RV STATIC V1, build131585: these eight tag tables have cleanup at +0x58
 * and owning copy at +0x60. Both operate on the VALUE slot, not &SvThunkVar.
 * Official cleanup caller: A1/Automation_getAllPoints_body, BB7F21..BB7F35.
 * Scalars/void: no-op cleanup and qword copy. STRING: text-16 refcount,
 * empty singleton exempt. ARRAY/OBJECT: object+8 refcount, deleting virtual
 * destructor when last reference is released. Native owned values only:
 * borrowed UTF-8 args and the SDK's static synthetic wrapper are excluded.
 * Slot10 is not the copy operation. RV LIVE V2: OBJECT copy 1->2, result
 * release2->1, free1->destructor; nested ARRAY cleanup and STRING cleanup
 * observed on the window GUI thread. STRING/scalar copy remain static only;
 * no general leak, generation/ABA, or borrowed-value ownership guarantee. */
/* CURRENT build131585 automation-read-current/{ida-final-v2,reuse-final-v2}:
 * eight104B tag-table prefixes through copy+60h and complete copy/cleanup/destructor functions
 * match original PE/current IDA. Selected three Automation closures require
 * argc0 and return owned String/ARRAY/DynamicObject. Var is16B, entries24B,
 * container headers32B; child Vars/keys borrow until outer cleanup. Native
 * object refs are int32+8 (a C wrapper's opaque f8 also contains padding).
 * Value-slot pointers are distinct from Var pointers. Reference cleanup
 * tests atomic OLD refs==1 before deleting virtual slot0(flags1); String
 * tests stored count==-1 at text-16. Neither native cleanup clears its slot;
 * the SDK owning wrapper clears its own Var after cleanup. Existing actual
 * C/file/owned-release evidence reused; copy/conversion/lifetime of arbitrary
 * borrowed/synthetic values is not certified by tag or readable storage. */
#define SV_VAR_CLEANUP_OFFSET 0x58 /* effective void(uintptr_t* value_slot) */
#define SV_VAR_COPY_OFFSET    0x60 /* effective void(uintptr_t* dst, const uintptr_t* src); dst must be unowned */
/* Effective return values are unused. Value-slot pointers, never &Var;
 * status/evidence/build and ownership limits are recorded immediately above. */
typedef void (*SvHostVarCleanupFn)(uintptr_t* value_slot);
typedef void (*SvHostVarCopyFn)(uintptr_t* destination_value, const uintptr_t* source_value);
/* RV STATIC notification-chain-v1/{static-v1/envWire,dispatch-static-v1/envGetGlobal}:
 * 140BD0CD0 is translation-cache initialization using getTranslations and the
 * language setting, NOT document/engine wiring. Historical extraction labels
 * envWire/envGetGlobal are superseded by those instructions/string literals. */
/* RV INDIRECT LIVE build131585 note-collection-setters-v1/cold-live-v1,
 * live-replay-v2: after session_end NULL env, actual C Note factory creates
 * an env whose document slot equals original project history document;
 * observed on GUI54176 before any post-factory model getter. Implicit finish
 * leaves env owned/inactive; discard returns env to NULL. No atomic trace. */
#define SV_ENV_FIELD_DOCUMENT   0x08           /* RV STATIC+LIVE build131585 session-foundation-v1: document*, baseCtor uses runner global/fallback; SDK ctor observed NULL. document() tree fallback is not proof this slot is wired. sdk-live-v5 verifies actual non-NULL slot before source. */
/* RV STATIC build131585 client-host-acceptance/heap-origin-static-v1/
 * independent-ownership: env+88 is NOT an owned namespace. B85860 stores the
 * factory's refs0 pointer there, retains a temporary Var, copies its properties
 * into a Lua table, then releases/deletes the temporary at B85A88. The field
 * remains dangling. Never read it as a live OBJECT or retain/release it.
 * BCF0B0 takes env in RCX and returns a fresh DynamicObject (refs0) in RAX;
 * property closures borrow env. It does not evaluate source or change env+90.
 * The SDK must retain its own factory result and release it before env.
 * Full factory/ctor/conversion/destructor bytes match the unpacked image;
 * Later live validation scope is recorded in docs/ARTIFACT_VERIFICATION.md. */
#define SV_VA_SV_NAMESPACE_CREATE 0x140BCF0B0ULL
typedef void* (*SvHostSvNamespaceCreateFn)(void* env);

/* ------------------------------------------------------------------------
 * Consolidated host field offsets & helper VAs (single source: moved here
 * from sv_cores.c / sv_thunk.c / sv_access.c / sv_live.c / sv_rpc_legacy.c
 * local defines and raw literals). Evidence per section in the original
 * consumer files and docs/ARTIFACT_VERIFICATION.md.
 * ------------------------------------------------------------------------ */

/* Note getters/constructor: ledger 18.24; +0x38 is a secondary vptr, not flags. */
#define SV_NOTE_FIELD_PITCH           0x64   /* RV canonical int32 MIDI; note-read-boundary-v1 baseline oldC60 vs snapshot59; transactions-v1 fixedC59/native59 at commit, then60 after commit. all-notes-v1:451 actual C pitch reads match file/official. */
/* RV STATIC+LIVE baseline build131585 note-read-boundary-v1/static-v2:
 * C109B0 prepares an owned Note clone at +130h; C104F0 takes/clears it for
 * commit/history. BBEE50 and pure BEA770 read clone+64h when nonnull, else
 * Note+64h. Effective MS x64 int32(Note*) for BEA770, no script environment.
 * baseline-v1: valid official setPitch59->60 observes clone59 at commit entry,
 * old SDK60, native/official59; commit clears clone, undo/redo/undo succeeds.
 * RV LIVE transactions-v1: fixedC/native both59 at commit entry, then60 after
 * clone removal; undo/redo/undo verified. all-notes-v1:2706 real C reads across
 * six scalar getters/451 Notes; worker-v1 invokes those six from55884 and
 * observes Note RTTI and native pitch onGUI56636. Keep the Note alive; this is
 * one valid transaction, not arbitrary edit/deletion/notification parity.
 * Never construct this state by raw model writes in the running host. */
/* RV SCOPED LIVE build131585 note-attributes-v1/pending-reads-replay-v1,
 * pending-replay-v1: Group prepare owns a distinct typed Note* here; clone
 * raw attrs equal current file baseline, commit clears it. Two direct GUI
 * brackets, no probe state writes or stale-clone read after commit. */
/* RV fresh no-hook LIVE note-selection-transient-v1/replay-v2:9active Note
 * clone records in two genuine selection brackets; RTTI, independent raw
 * baseline values and same clone across two moves.6divergent canonical
 * pitch reads still expose original via actual C/official. Commit clears
 * clone before public read changes; all4undo/2redo calls restore model.
 * No stale clone dereference or per-free trace; only selected1/2 Notes. */
#define SV_NOTE_FIELD_PITCH_SNAPSHOT  0x130
#define SV_VA_NOTE_PITCH_NATIVE       0x140BEA770ULL
typedef int32_t (*SvHostNotePitchFn)(void* note);
#define SV_NOTE_FIELD_ONSET           0x70   /* RV canonical int64 local blick, L2 451; effective getter may use snapshot+0x120. SDK now follows the secondary interface (note-time-v1). */
#define SV_NOTE_FIELD_DURATION        0x78   /* RV canonical int64 blick, L2 451; effective getter may use snapshot+0x128. SDK now follows the secondary interface (note-time-v1). */
/* RV STATIC build131585 note-time-v1/static-v1: official getter BODY calls
 * secondary this=Note+0x38, slot1 onset / slot2 duration, returns signed int64
 * group-local blick. Both22-byte methods test state byteNote+0x118; nonzero
 * selects saved +0x120/+0x128, otherwise canonical +0x70/+0x78. C109B0
 * prepareUndo saves canonical times and sets the flag; C104F0 clears it.
 * This is a transaction snapshot, not proof of arbitrary GUI edit semantics.
 * Calling signature is int64(void* secondary_this), not BODY's closure ABI. */
/* RV LIVE note-time-v1: baseline-v3 confirms old SDK returns NEW canonical
 * times while official native getters still return OLD snapshot before commit.
 * sdk-snapshots-v1 confirms fixed exported C getters match both branches during
 * actual official onset/duration setters; both undo/redo/undo sequences restore
 * the original Note. Raw Note held by official wrapper, reads on GUI thread;
 * all-notes-v1 adds451 Notes/902 C reads matching file/official/secondary.
 * worker-read-v2 calls real C exports from non-GUI37496 and observes native
 * receiver Note+38h on GUI63520, return site inside installed adapter.
 * No arbitrary dangling-pointer or arbitrary GUI edit-state guarantee. */
#define SV_NOTE_FIELD_TIME_INTERFACE  0x38
#define SV_VA_NOTE_TIME_VTABLE        0x14159CCA8ULL
#define SV_NOTE_TIME_SLOT_ONSET       1
#define SV_NOTE_TIME_SLOT_DURATION    2
/* STATIC edge-static-v1: slot3 effective int64(secondary_this), calls virtual
 * onset+duration (therefore saved times when snapshot active), not raw sum.
 * Used by resize for adjacent bounds. Same10case matrix agrees with saved
 * end while adjacent canonical duration/onset change. Indirect only;
 * direct standalone call not tested. */
#define SV_NOTE_TIME_SLOT_END         3
#define SV_VA_NOTE_TIME_END           0x140766650ULL
#define SV_VA_NOTE_TIME_ONSET         0x140BE9350ULL
#define SV_VA_NOTE_TIME_DURATION      0x140BE9330ULL
/* RV SCOPED LIVE same pending batch:0/1/0, saved local times copied from
 * sample onset3528000000/duration705600000. Bytes remain after flag clears;
 * their continued storage is not an active snapshot. Canonical time unchanged. */
/* Same fresh native batch: selected1/2 flag0->1->1->0, saved local times
 * remain SVP original while canonical onset is +16 then+32; C/official
 * onset expose saved values.9active snapshot records and16GUI phases,
 * 576official Note values/576actual C values. Duration unchanged here;
 * nonzero resize and adjacency branches remain outside this batch. */
/* RV LIVE note-selection-resize-v1 write-replay-v1 + left/right-limit replays:
 * flag0 single/pair and adjacent snapshots give44active records, all saved
 * times/typed clones match file.16onset/32duration canonical differences
 * remain hidden by official and actual C getters until commit.80phases,
 * 960Note records; group pending selectedN + at most1adjacent then0. */
/* Later note-resize-reference-v1 adds64phases/34active clone records at
 * nonzero Ref offsets. Negative group-local onset is a valid native resize
 * result when absolute onset stays>=0; actual C/official getters keep saved
 * original until commit. This does not change public setter validation. */
/* Later note-prepare-clear-v1:38active typed clone/saved-time records match
 * positive file duration despite10prepared canonical durations0 and70zero
 * duration originals. Actual C and official getter preserve those snapshots.
 * No public zero-duration setter acceptance or raw field write introduced. */
#define SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE 0x118
#define SV_NOTE_FIELD_SNAPSHOT_ONSET  0x120
#define SV_NOTE_FIELD_SNAPSHOT_DURATION 0x128
typedef int64_t (*SvHostNoteTimeFn)(void* secondary_this);
/* RV STATIC+LIVE build131585 structured-boundary-v1/static-v2 and matrix-sdk-v2:
 * official BBEC20 returns int32 at+0x68. Exported C getter called on451 typed
 * Notes on GUI thread85608 matches file/official, including12 varied values
 * -18..15 and original -25. Does not prove arbitrary stale/type safety. */
#define SV_NOTE_FIELD_DETUNE          0x68   /* RV STATIC+LIVE note-read-boundary-v1: canonical signed int32 cents, even when pitch selects clone; all-notes-v1 actual C/file/official451 incl -25, worker GUI. Clone-vs-canonical difference covered by isolated native layout test. */
/* RV STATIC build131585 note-collection-setters-v1/static-v3: Note primary
 * table14159CCD0 slot1 D9B110 tests qword+28==NULL; slot2 709A70 assigns
 * its provider argument; slot3 709A80 returns it as ParentObject*. Official
 * addNote uses slot1 before transfer, not an unrelated Note flag. This
 * field is an interface/provider, not a typed owning NoteGroup pointer;
 * resolve through parent query/RTTI. RV INDIRECT LIVE live-v2/live-replay-v1:
 * factory Notes report detached, attached add is refused; configured Note
 * survives transfer/history. No raw-pointer generation or atomic trace. */
/* SCOPED LIVE build131585 note-attributes-v1/detached-replay-v2: factory
 * Note provider0/C detached=true before and after detached attributes; C add
 * gives provider!=0/C detached=false; redo Note resolved anew from Group.
 * This is an index-provider interface, NOT a typed NoteGroup*; no dangling
 * reads or general NestedObject subtype/ownership equivalence follows. */
/* RV STATIC library-parent-current/static: 709A80 returns this borrowed
 * polymorphic ParentObject/index-provider; D9B110 tests it for NULL as the
 * detached predicate. Note/Automation/Ref primary-vtable constructor links
 * checked. Ownership/type requires RTTI; this is not a raw NoteGroup field. */
#define SV_NESTED_FIELD_INDEX_PROVIDER 0x28 /* Current Note convenience getter admission: note-capabilities (2026-10-19), including old detached->attached C evidence. */
/* RV same batch: BBF090 reads borrowed String text at+0xB8; exported C
 * const char*(Note*) matches451 file/official reads, including12 English
 * overrides and saved Mandarin/empty strings. Pointer consumed while Note
 * wrapper is held; no post-edit/long-term borrowed lifetime proof. */
/* RV STATIC note-read-boundary-v1/static-v2: official BODY retains canonical
 * String from+B8h. RV note-text-v1/sdk-live-v2 verifies GUI/RTTI copying to
 * independent caller-thread/fiber SDK storage on451 Notes against file and
 * official getter; worker positive control records3 GUI casts. This field
 * is not an owning char** output nor a pitch-snapshot member. No model-deletion
 * lifetime guarantee; keep the Note alive until the GUI copy completes. */
#define SV_NOTE_FIELD_LANGUAGE        0xB8   /* RV STATIC+LIVE-READ: String text pointer; G1 Note_getLanguageOverride; L2 451 vs attributes.languageOverride. */
/* RV STATIC build131585 note-attributes-v1/static-replay-v2: eight floats,
 *20B phoneme records and bool/String fields. Diagnostic normal-state read
 * shape only; preserve NaN bits, borrowed strings, and count/capacity. This
 * SCOPED LIVE same batch write-reads-replay-v1 (93 checks) matches selected
 * raw/official/file baseline; write-replay-v1 (866 checks) adds5 writes and
 *9 history steps. Strings consumed synchronously, NaN bits retained and
 *20B entries compared incl unnamed fifth word0. No pending/overlay or
 * arbitrary lifetime proof; this diagnostic type does not authorize writes. */
/* SCOPED LIVE same detached batch: explicit-note diagnostic keeps SDK-owned
 * factory/Group Note alive on GUI;72B raw block and owned official getter
 * match constructor defaults and full values across transfer/redo. Values
 * persist after input release/poison, not across destruction of the Note. */
/* RV SCOPED LIVE build131585 pending-{reads-,}live:72B canonical attrs and
 * cloned attrs read on GUI while Group pending1. Seven owned official results
 * across two brackets match file/raw/C scalar values. No attrs differ between
 * clone/canonical in these no-change brackets; arbitrary overlay still open. */
#define SV_NOTE_FIELD_ATTRIBUTES      0x80
typedef struct {
    float overrides[8];
    uintptr_t phonemes;
    int32_t capacity, count;
    uint8_t even_syllable_duration, muted;
    uint8_t pad[6];
    uintptr_t language, phoneset;
} SvHostNoteAttributes;
typedef struct { float left_offset, position, activity, strength; int32_t word4; } SvHostNotePhoneme;
#define SV_NOTE_FIELD_UNDO_STATE      0x130  /* Historical diagnostic alias of PITCH_SNAPSHOT, owned Note*; diag.chain now uses the canonical definition. */
/* RV STATIC build131585 note-collection-setters-v1/static-v4/noteCtor:
 * Note*(uninitialized138B this),RCX/RAX. Installs14159CCD0 and secondary
 * time table14159CCA8 at+38; clears index-provider+28. Constructor does
 * not supply SDK owner/session/GUI dispatch. Public create instead uses the
 * official factory owner in sv_track.c. RV INDIRECT LIVE live-v2/live-replay-v1:
 * defaults/discard and configured attachment/history pass; constructor
 * signature/138B allocation remain static. cold-live-v1/live-replay-v2 adds
 * actual C NULL-env create/wire/implicit finish/discard, not ctor tracing. */
/* RV STATIC+INDIRECT LIVE build131585 note-attributes-v1/detached-static-v1,
 * static-replay-v1(54),reads-replay-v3(228),detached-replay-v2(679): actual C
 * factory defaults in3 creations: pitch60,detune/onset/duration0,eight
 * canonical qNaN overrides,even1/muted0,empty native Strings and phonemes.
 * SDK factory owns Note until transfer/end; constructor is NOT called by the
 * diagnostic directly. Returned object is read/configured only while owned;
 * redo instance is resolved from Group rather than reusing old pointers.
 * No individual allocator/refcount/destructor trace or pending-state proof. */
#define SV_VA_NOTE_CTOR               0x140beacd0ULL
/* RV CURRENT INDIRECT C current-live-20261019: official factory default
 * Note, configured Unicode text, transfer on sorted add and detached discard
 * pass. Signature/allocation remain STATIC; no direct ctor/dtor tracing. */
typedef void* (*SvHostNoteCtorFn)(void* uninitialized_this);
/* RV STATIC build131585 note-collection-setters-v1/static-v1/{addCore,
 * addNoteBody},static-v2..v4: int32(NoteGroup*,Note** consumed,int32 index,
 * uint8 history),RCX/RDX/R8D/R9B,EAX. Calls Note slot2 with group, clears
 * input holder; negative index selects sorted insertion by signed int64
 * onset then duration through Note+38h slots1/2, not append. Official BODY
 * requires typed detached Note via slot1 and returns NUMBER(native index+
 * env index base), never VOID. Emits40B/48B events; history1 snapshots Note
 * into392B action773750/table14159DAF0. First perform skips; undo removes,
 * redo clones snapshot and inserts at saved index, both history0. Equal
 * sort keys use native search policy, not a proven stable upper bound.
 * Old SDK direct caller-thread path removed; official closure uses the
 * shared GUI/session owner and releases its factory owner on transfer.
 * RV INDIRECT LIVE live-v2/live-replay-v1: sorted C add in existing/empty
 * groups, typed refusals, implicit/explicit session and history pass. Whole
 * core loaded bytes match; no register/atomic, equal-key, real pending or
 * arbitrary stale/foreign proof. Matrix covers6 changes/16 history/8 refusals. */
#define SV_VA_NG_ADD_NOTE_NATIVE      0x140c12840ULL
/* RV CURRENT INDIRECT C current-live-20261019/current-replay-complete-20261019:
 * populated-group sorted add, explicit session retention, official/C readback,
 * history and attached-Note rejection pass through the current shared owner.
 * Empty/sole-child remain historical; equal-key/pending are not newly proved. */
typedef int32_t (*SvHostNoteGroupAddFn)(void* group, void** consumed_note,
                                     int32_t index, uint8_t history);

/* NoteGroup / Track canonical String fields (direct UTF-8 text pointers). */
/* RV STATIC build131585 model-text-v1/static-v1 and cast-operands-v1:
 * official getName (Track/NoteGroup) and NoteGroup.getUUID read canonical
 * direct UTF-8 String pointers and retain owned STRING results. Raw NestedObject
 * RTTI targets are TD_TRACK/TD_NOTE_GROUP respectively. baseline-v3 confirms
 * old exported name getters alias host strings and do not cast on worker;
 * group UUID public export was absent, so baseline did not call that C getter.
 * RV LIVE sdk-live-v1:11 Tracks +39 main/library groups,95 actual C calls,
 * independent file/official values, worker casts onGUI22852 and3 cross-type
 * rejections. New group UUID export tested; retention-v1 preserves caller text
 * through one official rename/history per type. SDK copies after GUI/RTTI,
 * independent caller-thread/fiber caches. Keep receivers alive during calls;
 * this does not prove navigation/deletion safety or all mutation semantics. */
#define SV_GROUP_FIELD_NAME           0x38 /* RV STATIC+LIVE-READ: canonical String; model-text-v1 plus name-setters-v1 main/library/shared C edits and history, caller poison/free then fresh C/official values. Keep receiver alive; SDK returns a caller copy. */
#define SV_GROUP_FIELD_UUID           0x40 /* RV STATIC+LIVE-READ: String text pointer; G1 NoteGroup_getUUID; L2 39 distinct UUIDs. */
/* RV STATIC+LIVE-READ build131585 group-scale-v1/{static-replay-v3,
 * read-live-v2,read-replay-v1}: two embedded
 * int32 fields, loader C3CC80 stores each; getter BB1A60 passes+298 to the
 * dictionary builder and setter BB1460 writes the paired8B value. Native
 * type-name jump table decoded for0..14;5 actual GUI native snapshots of42
 * typed reference targets match file type enums0..14/root0=C and official
 * dictionary reads. ROOT EXTENSION group-roots-v1:12 root enums0..11 map to
 * C,C#,D,D#,E,F,F#,G,G#,A,A#,B, decoded from initialization and verified by
 * file/official/5 native GUI snapshots, including inline main groups.
 * Not all180 pairs, aliases/invalid roots or temporary edits. Private
 * diagnostic reads only; neither field is a pointer or owned String slot. */
/* RV SCOPED LIVE group-scale-setters-v1/replay-v1(3180),build131585:
 * both int32 members compare against input/official getter for360 canonical
 * writes (all180 pairs per library/inline main Group), fixed fallback/no-op
 * paths and pending1. Six missing-key calls preserve both. Never raw-written
 * by diagnostics; Group-owned scalar pair is not Note's undo snapshot. */
#define SV_GROUP_FIELD_SCALE_TYPE     0x298
#define SV_GROUP_FIELD_SCALE_ROOT     0x29C
#define SV_TRACK_FIELD_NAME           0x38 /* RV STATIC+LIVE-READ: canonical String; model-text-v1 plus name-setters-v1 worker C UTF8/empty/NULL/equal/1536B edits/history and colors preserved. Caller buffer freed before fresh read; not stale-object proof. */
/* RV FAILED build131585 navigation-v1/baseline-v1: all11 C indices from
 * +10h are large non-index values; official returns1..11 via provider+28h.
 * Retain value for diagnostic/history only; do not read it as a Track index. */
#define SV_TRACK_FIELD_INDEX          0x10

/* Project object fields */
/* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1: embedded
 * TimeAxis, not a pointer slot. Official typed axis/file tempos/C agree;
 * worker Project/Axis RTTI onGUI32696. Borrowed with Project, no retain. */
#define SV_PROJECT_FIELD_TIMEAXIS     0x48
#define SV_VA_PROJECT_DURATION_NATIVE 0x140BF0690ULL /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}: int64(Project*) max42 Ref ends; sample249182796800 includes audio, not naive note max242726400000. GUI/RTTI verified; transient/overflow untested. */
/* RV STATIC+LIVE build131585 root-reads-v1/static-v1/durationCore:
 * int64(Project*) in RAX;
 * max of main/extra Ref secondary vt[3] ends incl audio conversions. See
 * reference-default-end-static-v1; sdk-live-v1/retention-live-v2 compare
 * every42 Ref ends with independent file math, audio tolerance1blick.
 * Vocal default uses last sorted Note end, not max of all overlapping Notes. */
typedef int64_t (*SvHostProjectDurationFn)(void* project);
/* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1: Track* array;
 *11 file-ordered official Track receivers equal actual C returns, worker
 * Project/Track RTTI onGUI32696. Count/index/selected8B read occur in same
 * GUI callback. Protected page, overflow,4097th Track isolated only.
 * RV track-removal-v1/live-v1:10/11-track deletion/reinsert snapshots verify
 *shifted indices and reconstructed main UUID/Ref/Note content; zero-track,
 *generic stale/reentrancy and concurrent mutation remain unverified. */
#define SV_PROJECT_FIELD_TRACK_ARRAY  0xC0
/* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
 * signed int32, no4096 cap; sample11 vs file/official/actual C with worker
 * GUI/Project RTTI.4097/INT_MAX only isolated tests; keep Project alive. */
#define SV_PROJECT_FIELD_TRACK_COUNT  0xCC
/* RV READONLY LIVE build131585 playback-v1/init-read-live-v1/replay-v1:
 * six GUI snapshots read raw0b000000=11, matching independent saved tracks.
 * AB6DA4 uses this same count when deriving output channels; removed the
 * misleading duplicate AUDIO_CHANNELS definition. No new stored field. */
#define SV_PROJECT_FIELD_FILE_NAME    0x178 /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,retention-live-v2}: UTF-8 String text pointer; official retains result, SDK GUI-copies to caller FLS. ASCII/Unicode replacement retention live; empty/long/allocation failures isolated only. */
/* CURRENT layout-remainder: this is text, not its16B header. Original
 * QWORDs at text-16/text-8 are0/1, text byte0; the prior three-QWORD dump
 * [0,1,0] includes text and must not be read as three32-bit header fields. */
#define SV_VA_EMPTY_STRING_SINGLETON  0x1418ad780ULL /* shared empty JUCE String text */

/* Application singleton; historical inventory candidate, not voice count.
 * RV STATIC build131585 voice-inventory-v1/records-static-v1:
 * 703B10 returns this singleton. AFBE10 reads owner+A8/B4 as contiguous
 * 280-byte PRODUCT records/count, filters kind String+20 == Voice Database,
 * then merges owner+B8/C4 catalogue records. B4 is NOT an installed/activated
 * voice count. Historical macro name retained; no current live consumer. */
#define SV_VA_APPLICATION             0x14191CD28ULL /* global ProductRegistry*; historical Application name */
#define SV_APP_FIELD_NUM_USED_VOICES  0xb4   /* historical name: raw product-record count, NOT voice inventory */

/* RV STATIC ONLY build131585 voice-inventory-v1/picker-static-v1:
 * D7CA30(this,out Array<Ref*>)->out copies pointers from this+8B8's
 * array+138/count+144; if empty, fallback this+8B0 -> +268 current Ref.
 * D746D0/C840 pass results to typed Ref descriptor resolver C13070;
 * D74860 uses Ref acoustic fields/Track transaction. This is selected/current
 * REFERENCE enumeration, not a list of database objects. Array owns pointer
 * storage only; callers free that allocation. No new direct live ABI call. */
#define SV_VA_VOICE_SELECTED_REFS       0x140D7CA30ULL
/* RV STATIC ONLY manager-static-v1/v2:7069B0 loads data pointer slotCC38,
 * lazily constructs136B manager viaAB1360; recursive initialization canNULL.
 * It is not a pure non-mutating getter when the singleton is absent.
 * AB0C50 locks manager+30, scans Array<shared pair> data+10/count+1C,
 * entries16B object/control; name at entry+10, version keys at+44/+4C,
 * version objects in entry+130..+138 (16B pairs). LIVE build131585
 * registered-live-20261020 matches three initialized local versions to
 * independent physical metadata; installed-singers/live-v1 actual C query
 * uses the existing slot plus lock, never this lazy accessor/refresh. */
#define SV_VA_VOICE_DB_MANAGER_GET      0x1407069B0ULL
#define SV_VA_VOICE_DB_MANAGER_SLOT     0x14191CC38ULL /* DATA global manager*, not callable */
#define SV_VA_VOICE_DB_LOOKUP_VERSION   0x140AB0C50ULL /* (manager,out shared pair,name String*,version String*) -> out; consumes name/version refs */
/* RCX manager,RDX out shared pair,R8 owned descriptor[7],R9b fallback;
 * returns out; consumes ALL7 descriptor String refs, even lookup failure.
 * A borrowed descriptor array is invalid here. No runtime call in this batch. */
#define SV_VA_VOICE_DB_LOOKUP_DESC      0x14070AFD0ULL
/* AA6FE0 refresh MUTATES manager: mergesAFBE10 records, checks physical
 * directories, path ctorAAF620 or fallback record ctorAAF210; publishes
 * owned array under manager+30 lock. Fallback flag entry+128 can be set
 * for missing selected version too. entryUsableAACCD0 accepts fallback
 * when name/vendor nonempty; total manager count does NOT prove installed
 * or activated. Do not invoke refresh as a read-only inventory probe.
 * RV STATIC inventory-source/installed-status-producer (build131585):
 * D8AF60's UI list copies this SAME manager array under its lock, then
 * D70370 builds192B display records; it is not an independent inventory.
 * AA6FE0 iterates AFBE10 product records before checking their directories;
 * physical files alone do not supply entries when that record set is empty. */
#define SV_VA_VOICE_DB_MANAGER_REFRESH  0x140AA6FE0ULL
/* RV STATIC ONLY build131585 voice-registry-source-v1/source-static-v1:
 * manager+8 uses secondary table14158F160, slot2 at14158F170 ->718420.
 * Effective callback void(void* manager_secondary): subtract RCX8, tail-jump
 * AA6FE0; do NOT pass complete manager* as this. No return-value contract or
 * live invocation. AB1360 registers this secondary pointer at registry+C8.
 * Download completion AE9020 and B033C0 call refresh on success, but also
 * display dialogs and consume owned callback arguments; not query APIs. */
#define SV_VA_VOICE_DB_REFRESH_NOTIFY   0x140718420ULL
#define SV_VA_VOICE_DB_MERGED_RECORDS   0x140AFBE10ULL /* out owned contiguous280B records, merged local/catalogue; cleanup ABI not live-verified */
/* RV STATIC build131585 voice-inventory-live-v1/version-static-v1..v3,
 * state-static-v1,v2 and prior inventory manager-static-v1,v2. These fields
 * serve bounded READ-ONLY diagnostics; public installed/activated inventory
 * is not yet implemented. Manager lock initialized byAB1360; imported slots
 * below must resolve to the corresponding WinAPI before trying that lock.
 * 718330 returns init+34!=0 && corruptionLatch+90==0. AA83F0 sets+90 after
 * physical load failure and emits Voice Loading Error; this is NOT activation.
 * entry+129/+12A serialize as isTrialable/isDownloadAvailable, NOT activation.
 * Product state+30 and trialExpired+40 feed picker/trial UI independently. */
/* RV LIVE root-only live-v3 / independent replay-v2 (same batch): GUI38396,
 * manager and product-registry vtables plus4 WinAPI imports match; initialized
 * manager lock acquired/released, all3 array headers are zero. Host-context
 * OS folder + byte-checked native literals lead to217 filesystem entries,
 * including6 DNNI files, while fixture has5 named bindings. Thus EMPTY here
 * is NOT zero installed/activated. Entry/version/product-item offsets below
 * remain STATIC on host; positive/malformed serialization is synthetic only.
 * No lazy getter, refresh, init, load-error or license method called. */
#define SV_TAG_VOICE_DB_MANAGER        0x14158F3B0ULL
/* CURRENT layout-remainder: DATA pointer slots. Prior exact-owned import
 * observations resolve Enter/Leave to ntdll RtlEnter/LeaveCriticalSection;
 * INIT was separately compared with the Win32 InitializeCriticalSection
 * export, not established as RtlInitializeCriticalSection. Reconstructed PE
 * names are not proof; no new lock call or immutable pointer-value gate. */
#define SV_VA_DB_LOCK_INIT_SLOT        0x1411FB508ULL /* DATA Win32 InitializeCriticalSection identity */
#define SV_VA_DB_LOCK_ENTER_SLOT       0x1411FB4B0ULL /* DATA RtlEnterCriticalSection observation */
#define SV_VA_DB_LOCK_LEAVE_SLOT       0x1411FB4F8ULL /* DATA RtlLeaveCriticalSection observation */
#define SV_VA_DB_ROAMING_FOLDER_SLOT   0x1411FC3B8ULL /* DATA SHGetSpecialFolderPathW; native A8E0A0 uses CSIDL_APPDATA, create=FALSE */
#define SV_TAG_PRODUCT_REGISTRY        0x141592E80ULL /* AFCA20 vtable; historical APPLICATION global is this registry */
/* RV STATIC/PARTIAL build131585 voice-registry-source-v1/source-static-v1:
 * AFCA20 passes registry+68, +30, +A8 in RCX/RDX/R8 to AF55F0. It restores
 * mutable session state; a non-NULL R8 enables parsing/appending280B product
 * records (AF5E80,717550). A8CCD0 derives a license/session path, possibly
 * creates path components; this is not a scan of physical database folders.
 * Return, complete ownership and cache validity remain runtime-unverified;
 * no cache contents read/decrypted, no native call made. */
#define SV_VA_PRODUCT_SESSION_RESTORE   0x140AF55F0ULL
/* RV STATIC ONLY source-static-v1/productSessionDatePredicate.json:
 * bool(registry*): false if String at+30 empty, otherwise now_ms >
 * int64(+40)-60000. Time-dependent SESSION predicate, not voice activation
 * or installed-state predicate. No live call/field observation in this batch. */
#define SV_VA_PRODUCT_SESSION_DATE      0x140AF2640ULL
/* RV STATIC/PARTIAL callbacks-static-v1 + state-static-v1: primary table
 * 141592E80 slot1 ->AE6C80(registry*). Allocates+100 if absent, callsAF55F0
 * with R8=NULL (does NOT restore products through its optional output),
 * advancesAE1570 orAE5E00. AE5E00 builds refresh_token/grant_type request.
 * Mutating timer callback; do not call to fill an empty inventory. Return AL
 * is not a supported inventory result; only bytes/control flow verified. */
#define SV_VA_PRODUCT_REGISTRY_TIMER    0x140AE6C80ULL
/* RV STATIC/PARTIAL build131585 voice-registry-publish-v1/publish-static-v1:
 * AEDBA0 accepts parsed response status200, replaces registry+A8 via732E80
 * (deep-copy280B records; destroys old records), then dispatches registry+C8
 * listeners via7269F0/736AC0 (listener vtable+10). AF7290 parses product,
 * license_type, valid_to, status response fields; this is product/entitlement
 * state, not a physical-database directory scan. Callback ownership remains
 * runtime-unverified; no network/cache/refresh methods invoked by diagnostics.
 * Raw phase at+60 is read/written byAE1570/AE1210; byte+90 gates timer work
 * inAE6C80. Do not map either to installed/activated or infer empty cause. */
/* RV LIVE READ ONLY live-v2: both GUI38396 snapshots phase=0/raw00000000,
 * timerGate=false/raw00; all3 registry headers remain zero. 24 loaded whole
 * code/string ranges match. Only these fields/roots observed; NONE of the
 * publication/parser/listener/reset callbacks was invoked by this probe.
 * AE1570 phase0 skips its phase request branches; AE1210 can also write0,
 * so current0 does not establish startup/reset history or account status. */
#define SV_APP_FIELD_REGISTRY_PHASE    0x60 /* int32 raw state-machine phase, no SDK enum mapping */
#define SV_APP_FIELD_TIMER_GATE        0x90 /* byte timer gate only; in-flight semantics NOT established; canonical0/1 */
/* RV STATIC build131585 inventory-source/catalogue-publication-static:
 * AF3FA0 builds Authorization from "Bearer " + the String at registry+30h.
 * Diagnostic presence reads only its first byte and emits a boolean, never
 * credential bytes/address. Nonempty is not account/license validity and
 * empty does not explain startup history, installation or activation.
 * RV LIVE READ session-presence-live: false, phase0/gate0 on GUI85336;
 * before/after match, inactive, terminal unload, no cache/network operations.
 * Catalogue callback/anonymous server acceptance remain runtime-unverified. */
#define SV_APP_FIELD_SESSION_CREDENTIAL 0x30
/* RV STATIC build131585 inventory-source/catalogue-callback-static:
 * AECA40(registry*, callable64*) consumes its source callable and clones/moves
 * the inline target into a112B catalogue job. The used target slots are copy,
 * move, invoke(self,job*), reserved type query, destroy(self,heap). This is a
 * scoped private diagnostic boundary, not a generic MSVC std::function ABI.
 * 7317E0 invokes completion on the response message path, then destroys it;
 * a later GUI barrier is required before releasing callback code/context.
 * RV LIVE catalogue-live-v2: actual GUI85336 request, copy1/move2/destroy4,
 * source consumed, invoke1 on GUI, refs0 then later barrier and DLL unload.
 * phase0/empty catalogue/inactive session only; published count0. This does
 * not prove HTTP success, installed/activated, heap targets, RTTI slot3,
 * arbitrary concurrent requests, cancellation or post/shutdown failure. */
#define SV_VA_PRODUCT_CATALOGUE_LOAD           0x140AECA40ULL
#define SV_CATALOGUE_JOB_FIELD_RECORD_COUNT    0x0C
/* STATIC build131585: response callable slot2 forwards RCX+8 and the borrowed
 * RDX JUCE String slot to731C80/F3C960 (JSON parse). Diagnostic observation
 * forwards the original result unchanged; not a public response contract. */
#define SV_VA_CATALOGUE_RESPONSE_INVOKE_SLOT    0x141592FB8ULL
#define SV_VA_CATALOGUE_RESPONSE_INVOKE         0x140735FD0ULL
typedef uintptr_t (*SvHostCatalogueResponseFn)(void* self,const uintptr_t* json_string);
#define SV_HOST_CATALOGUE_CALLABLE_STORAGE     0x38
typedef struct {
    void* (*copy)(void* self,void* storage);
    void* (*move)(void* self,void* storage);
    void (*invoke)(void* self,void* job);
    void* reserved_type_query; /* not called by this scoped workflow */
    void (*destroy)(void* self,bool heap);
} SvHostCatalogueCallableVtable;
typedef struct {
    unsigned char storage[SV_HOST_CATALOGUE_CALLABLE_STORAGE];
    void* target;
} SvHostCatalogueCallable;
typedef void (*SvHostProductCatalogueLoadFn)(void* registry,SvHostCatalogueCallable* completion);
#define SV_DB_MANAGER_FIELD_ENTRIES    0x10
#define SV_DB_MANAGER_FIELD_LOCK       0x30
#define SV_DB_ENTRY_FIELD_NAME         0x10
#define SV_DB_ENTRY_FIELD_VENDOR       0x18
#define SV_DB_ENTRY_FIELD_KEY          0x20
#define SV_DB_ENTRY_FIELD_PRODUCT_ID   0x28
#define SV_DB_ENTRY_FIELD_PATH         0x30
/* STATIC build131585 expanded-capabilities/voice-properties-static-v1/v2:
 * entry serializer AADE60 emits +70h as pitchRange String and +118h as
 * languages Array<String>; AACDB0 reloads the same fields from metadata and
 * AAEC00 merges record languages / formatted pitch limits into them. These
 * are descriptive entry metadata, not an engine's effective phoneme language
 * or hard synthesis limits. Read only after actual local-version admission.
 * LIVE voice-properties-acceptance/signed-in-live-v1 and signed-in-replay-v1:
 * actual worker C/RPC match three independent descriptions: japanese for all,
 * Mai2 "B3 - B4", Teto/AVER empty range; insufficient capacity preserves output.
 * Full model/history and files unchanged. Same process after user login, not
 * an offline cold-start or arbitrary language/capacity/lifetime guarantee. */
#define SV_DB_ENTRY_FIELD_PITCH_RANGE  0x70
#define SV_DB_ENTRY_FIELD_LANGUAGES    0x118
/* RV STATIC build131585 inventory-source/installed-status-{static,producer}:
 * A6B030's JSON versionLatestInstalled and D70370's UI version both use +44h
 * only if its signed major>0; otherwise they use the fallback key at +38h.
 * The JSON property alone is therefore not installation proof. D8A9E0
 * classifies entry+128h as NOT INSTALLED only after its display record passes
 * license_type!=0 and remaining trial days>=0. These static consumers and
 * complete original bytes agree. LIVE registered-live-20261020 independently
 * matches three initialized local versions to physical metadata (100 entries,
 * 97 catalogue-only). sv_voice.c selects only an actual local version matching
 * this key, under the manager lock; this field alone remains insufficient. */
#define SV_DB_ENTRY_FIELD_PREFERRED    0x44 /* version: int32 major, char tag, int32 minor */
#define SV_DB_ENTRY_FIELD_FALLBACK     0x128
#define SV_DB_ENTRY_FIELD_TRIALABLE    0x129
#define SV_DB_ENTRY_FIELD_DOWNLOAD     0x12A
#define SV_DB_ENTRY_FIELD_VERSIONS     0x130 /* begin,end,capacity of16B shared pairs */
#define SV_DB_ENTRY_ACCESS_BYTES       0x148 /* through vector capacity; not allocation size */
#define SV_TAG_DB_VERSION_NATIVE       0x14158F210ULL
#define SV_TAG_DB_VERSION_LEGACY       0x14158F420ULL
#define SV_DB_VERSION_FIELD_PATH       0x10
#define SV_DB_VERSION_FIELD_NAME       0x18
#define SV_DB_VERSION_FIELD_VERSION    0x28
/* STATIC version-format-static-20261020/706810 formats major alone for '.0',
 * otherwise major/tag/minor. Local constructors/factory initialize +34 and
 * report failure at +90; registered-live-20261020: three native versions with
 * initialized1/loadFailed0, preferred201/200. These are readiness fields, not
 * license_type or a fresh authorization check. COMMON_BYTES is a read prefix. */
#define SV_DB_VERSION_FIELD_INITIALIZED 0x34
#define SV_DB_VERSION_FIELD_LOAD_FAILED 0x90
#define SV_DB_VERSION_COMMON_BYTES     0x91
#define SV_DB_VERSION_FIELD_DNNI_A     0x98
#define SV_DB_VERSION_FIELD_DNNI_B     0xA0
/* STATIC build131585 installed-database-descriptor/{static-v1,
 * static-verification.json,ida-v1}: complete original/IDA bytes and official
 * callers prove RCX=borrowed initialized local version, RDX=seven already
 * initialized owned Strings, effective ignored return. Replaces name,
 * language, phoneset, backend and opaque version; validates override slots
 * against the version's language list, releasing replaced String owners.
 * Both admitted version vtables supply the reviewed getters. Empty slots
 * must be constructed through8059A0, never passed as NULL storage. The
 * manager lock keeps the borrowed version alive through population/copy/
 * cleanup; no new shared-reference ABI. Runtime acceptance remains pending. */
#define SV_VA_DB_VERSION_POPULATE_DESC  0x140AAB6F0ULL
typedef void (*SvHostVersionDatabaseFn)(void* version,uintptr_t* initialized_strings);
/* SV_PROBE_VERSION_DATABASE_LAYOUT_BEGIN */
#ifdef SV_PROBE_INSTALLED_SINGERS
/* RV LIVE build131585 installed-database-ready/{live-v1,replay-v1}:
 * supersedes the earlier STATIC checkpoint's runtime-pending note above.
 * Actual exported worker C and raw RPC selected Teto201/AVER200/Mai201;
 * all seven descriptor fields match locked version bytes/copied Strings,
 * with complete caller storage/guards. Native setter binding, equal no-op,
 * undo/redo/undo and official/C F0 (17 voiced + 3 VOID each) restored the
 * sample. Registered-session scope, not fresh license/cold-start or PCM.
 * Static producer/getters: installed-database-descriptor/static-v1/
 * versionPopulateDescriptor.json, versionLanguage.json, versionPhoneset.json.
 * Diagnostic only: owned String pointers, copied under the manager lock;
 * selected versions' defaults differ from descriptive entry metadata. */
#define SV_DB_VERSION_PROBE_FIELD_LANGUAGE 0x50
#define SV_DB_VERSION_PROBE_FIELD_PHONESET 0x58
#endif
/* SV_PROBE_VERSION_DATABASE_LAYOUT_END */
#define SV_APP_FIELD_PRODUCTS          0xA8 /* same16B Array header as historical B4 count */
#define SV_APP_FIELD_CATALOGUE         0xB8
#define SV_PRODUCT_RECORD_BYTES        0x118 /* contiguous280B records, not pointer entries */
/* RV STATIC build131585 inventory-state/static (2026-10-19), plus original
 * voice-registry-publish-v1/parse-static-v1/productsJsonParse: AF7290 maps
 * license_type trial->1, permanent->2, other->0 into record+30h. AB0AF0
 * consumes it with editor class AFD180 to select note limits, not activation.
 * AFD180 scans the editor product ID and maps type1->1, other present->2,
 * absent->0. Thus even its nonzero result is not a general activation test.
 * LIVE registered-live-20261020 observes four permanent product records (app
 * and three voices); type2 still does not establish a general activation test.
 * Macro/diagnostic JSON retain historical STATE/"state" names for this
 * signed int32 license_type, not a generic activation enum.
 * RV STATIC inventory-source/installed-status-producer: AFC730 borrows a
 * local280B record by entry key, else a catalogue record by productId, else
 * the static default. D70370 copies it via717550 and takes +30h as display
 * license_type; for trial1, +40h forces remainingDays=-1, otherwise days are
 * truncated from valid_to-now. D8A9E0 omits records failing this UI gate.
 * This is not a separate activation authority or a runtime validity check. */
#define SV_PRODUCT_FIELD_STATE         0x30
#define SV_PRODUCT_FIELD_TRIAL_EXPIRED 0x40
typedef struct { uintptr_t data; int32_t capacity, count; } SvVoiceArrayHeader;
typedef struct { uintptr_t object, control; } SvVoiceSharedPair;
typedef struct { uintptr_t begin, end, capacity; } SvVoiceVersionVector;
typedef struct { int32_t major; char tag; char padding[3]; int32_t minor; } SvVoiceVersionKey;

/* RV A1: inherited SDK direct reads below are NOT verified by bridge success.
 * Official getType uses an ID at+0x40/+0x48; copy_all_points_core traverses
 * trees at+0x50/+0x58 (and+0x60/+0x68), producing temporary 16B records with
 * int64 blick + float value. These legacy fields are retired from SDK reads;
 * sv_automation.c now calls official getType/getAllPoints thunks. */
/* RV STATIC+LIVE-READ build131585, curve-load-v1/static-v1 and matrix-v5:
 * ID = uint32 type + String suffix; type0=pitchDelta, type8=mouthOpening
 * in these fixtures. Tree heads are node/sentinel pointers, counts uint64;
 * they are NOT contiguous point vectors. GUI cast/load probes saw 0/4/600
 * base points and zero overlay points. Selected edit proof below is limited
 * to the later automation-overlay-v1 core-stage experiment. */
#define SV_AUTO_FIELD_TYPE_ID          0x40
#define SV_AUTO_FIELD_TYPE_SUFFIX      0x48
/* RV CURRENT build131585 automation-diagnostics/{ida-final,reuse-verified}
 * (2026-10-20): complete original ctor, scalar/vector/mode, clone and stage
 * functions match current IDA and PE. Maintained diagnostic function tokens,
 * used constants and five native declarations match compiled helper inputs.
 * Original mode0/1/2, ordered/duplicate vector and two original-relative shifts
 * replay against the saved file; owned results, history and restoration retain
 * their original scope. List getters guard empty BASE even when WORKING is
 * nonempty; scalar evaluation prefers WORKING. No new host calls or general
 * controller/collision/clamp/OOM/lifetime proof. Legacy TYPE_NAME/POINTS_* below
 * are disproved interpretations, not pending candidate vector fields. */
/* STATIC same interpolation capture: signed int32 interpolation enum at38:
 *0linear/1cosine/2cubic, method getter returns corresponding owned String.
 * Definition ctor scans11 records of56B, copies default float at34. Only
 * read the keyed record; strings in extracted data are historical pointers.
 * LIVE same batch rawenum2 and16 owned method-String results match file
 * cubic; getLinear forcesmode0 without altering model. Empty pitchDelta
 * type0 runtime default0 equals original first record's default0 and scalar
 * results.11-record scan is read-only; other type defaults/fieldmode0/1
 * are not newly verified. Heap String pointers are mutable and excluded
 * from immutable byte admission; record bytes are not a callable table. */
/* RV SCOPED LIVE automation-modes-v1/live-v1/replay-v2: actual int32
 *0/linear and1/cosine match native mode String and file on4/25/1/0-point
 * reduced fixtures, restored to original source afterward. No raw mode
 * write or runtime setter/undo claim; enum2 evidence above remains. */
#define SV_AUTO_FIELD_INTERPOLATION    0x38
#define SV_VA_AUTO_DEFINITION_TABLE    0x14191D7F0ULL /* DATA, not callable */
#define SV_AUTO_DEFINITION_BYTES       0x38
#define SV_AUTO_DEFINITION_COUNT       11
#define SV_AUTO_DEFINITION_DEFAULT     0x34
#define SV_AUTO_FIELD_BASE_TREE        0x50
/* automation-clone-v1: BE2EA0 copies this tree into a freshly detached
 * clone, independent sentinels/roots and all saved values verified. During
 * real partial/all staging it copies only remaining base2/0; clone get()
 * evaluates that base while source get() prefers full working4. */
#define SV_AUTO_FIELD_BASE_COUNT       0x58
/* RV STATIC+LIVE build131585 automation-overlay-v1/{tree-users-static-v1,
 * selection-static-v1,commit-static-v1}: second tree is staged/selected
 * points. BE1220 moves requested existing blick keys out of the first tree,
 * copies selected originals to70h and keeps an80h working full-map copy.
 * BE0E70 shifts original selected points by int64 time/float value deltas,
 * constructs the selected/working trees with native definition bounds.
 * BE09F0 commits via owned point-action/virtual perform and notifications,
 * then clears all three staging trees. No raw-field mutation is authorized.
 * Four48B sentinel trees are constructed by BE39D0. live-v3 GUI14388 on the
 * unchanged sample: partial2/all4 keys, +16blick/zero value delta; all four
 * trees match file-derived states before/staged/shifted/committed. Core-only
 * edit; no full GUI controller, collision or value-boundary live proof. */
#define SV_AUTO_FIELD_OVERLAY_TREE     0x60
#define SV_AUTO_FIELD_OVERLAY_COUNT    0x68
#define SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE  0x70
#define SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT 0x78
/* RV SCOPED LIVE automation-transient-v1/static-replay-v1/live-v1/
 * replay-v1: working tree is a complete map; base holds unselected keys,
 * selected holds shifted keys, original70 remains unchanged across two
 * shifts. Second shift is relative to original, not accumulated. All four
 * GUI-read trees match independent4-point source/+16,+0.125 then+32,+0.25.
 *16 states include commit and real undo/redo; only finite noncolliding,
 * nonclamping inputs. Tree header is {head*,uint64 count}; no locking or
 * pointer lifetime guarantee follows from a diagnostic snapshot. */
#define SV_AUTO_FIELD_WORKING_TREE            0x80
#define SV_AUTO_FIELD_WORKING_COUNT           0x88
/* RV STATIC automation-setters-v1/static-v4,v5 build131585: ctor BE39D0
 * initializes four tree/count pairs through+88h; minimum guard span, not
 * allocation size. Table14159CA50 slot3=709A80 queries parent+28h, slot7
 * D9B2B0 forwards actions to parent virtual+38h. Setter RTTI-checks the
 * returned parent as NoteGroup before reading its pending counter.
 * LIVE live-v1 normal sample/typed refusal through shared setter; real
 * staging/pending refusal is isolated-test covered, not live edit coverage.
 * CURRENT automation-private-current (2026-10-19): ctor/stage/shift/commit
 * whole bytes and IDA bounds agree; original partial/all staging/history
 * evidence replayed against unchanged sample. Current setter/read/thunk
 * consumers and used ABI agree with accepted Automation.add source.
 * Only production direct reads here are uint64 counts68h/78h/88h, within
 * this90h span, on GUI before session/history/native mutation. Nonzero
 * rejects with SDK NOT_READY; do not infer an official pending rejection
 * branch, new real pending-setter coverage or concurrent/stale safety. */
#define SV_AUTO_ACCESS_BYTES                  0x90
/* RV STATIC+LIVE same batch: observed input ABIs; caller ignores return.
 * stage(Automation*, borrowed JUCE array<int64>*) requires existing keys;
 * shift(Automation*, int64 blickDelta, float valueDelta); commit(Automation*).
 * Point action uses native undo forwarding; no SDK public setter added.
 * These low-level curve stages do not reproduce the full GUI drag controller
 * or its parent unfinished-edit counters. live-v3 observes each native
 * entry on GUI, synchronous shift/commit curve notifications, unchanged
 * borrowed key-array pointer and undo/redo/undo file-derived C readback.
 * Array is {int64* data,int32 capacity,int32 count},16B; only existing keys
 * and noncolliding +16blick/zero float delta tested. Return remains ignored. */
#define SV_VA_AUTO_STAGE_SELECTED        0x140BE1220ULL
#define SV_VA_AUTO_SHIFT_SELECTED        0x140BE0E70ULL
#define SV_VA_AUTO_COMMIT_SELECTED       0x140BE09F0ULL
/* RV STATIC build131585 automation-transient-v1/static-v1,
 * static-replay-v1(43): official callers supply RCX curve,RDX borrowed16B
 * {int64* data,int32 capacity,count}; stage reads data/count, caller retains
 * buffer until return. shift saves RDX int64 and XMM2 float, rebuilds from
 * original70 and base50; commit owns action/perform then clears staging.
 * Return values are ignored; typedef void denotes discarded return only.
 * SCOPED LIVE live-v1/replay-v1(4098), new native diagnostic without hooks:
 *2 stage/4 shift/2 commit, actual4 undo/2 redo;16 source-derived tree/read/
 * history states pass. Borrowed2/4-key storage/header byte-identical after
 * all operations. Commit produces count1/cursor1/dirty then undo restores
 * cursor0/clean, redo reapplies; native sample reload clears redo history.
 * No full selection-controller/parent bracket, bad keys, collision/clamp,
 * exceptional allocation or per-free proof. Old Frida notes are historical. */
typedef struct { const int64_t* data; int32_t capacity, count; } SvHostBlickKeyArray;
typedef struct { uintptr_t head; uint64_t count; } SvHostAutomationTree;
typedef void (*SvHostAutomationStageFn)(void* curve, const SvHostBlickKeyArray* keys);
typedef void (*SvHostAutomationShiftFn)(void* curve, int64_t blick_delta, float value_delta);
typedef void (*SvHostAutomationCommitFn)(void* curve);
/* RV STATIC+LIVE same tree constructors/iterators:48B MSVC tree node, three links,
 * color then nil byte, followed by {int64 blick,float value,pad}. The nil
 * sentinel owns no point. live-v3 GUI traversal of all four trees agrees
 * with the independent4-point file/+16blick oracle in both selections.
 * Diagnostic traversal only, not a lock/lifetime API. */
#define SV_AUTO_NODE_LEFT             0x00
#define SV_AUTO_NODE_PARENT           0x08
#define SV_AUTO_NODE_RIGHT            0x10
#define SV_AUTO_NODE_NIL              0x19
#define SV_AUTO_NODE_BLICK            0x20
#define SV_AUTO_NODE_VALUE            0x28
/* RV OBSERVED INPUT ABI, build131585, curve-load-v1/normalization-v1:
 * RCX=&project_slot_pointer (two dereferences yield Project*), RDX=Track*.
 * Called by reader140C35950 after deserialization: copies main group into
 * temporary library group, clears main notes/curves, splits at reference
 * boundaries, removes note-free temporary groups. Static body/bytes and
 * before/after GUI observations include original600-point failure.
 * Return contract NOT established. No direct SDK call or general callable
 * typedef is authorized by this observed input/behavior evidence. */
#define SV_VA_READER_NORMALIZE_TRACK    0x140C33C60ULL
/* RV OBSERVED INPUT ABI, build131585: RCX=Automation*, DL=record flag.
 * Body140BE3B60, official caller140C33F85 sets DL=1. Native trace saw
 * base count4/600 ->0 on same curve during reader normalization. Static
 * nonzero flag constructs a host operation before clearing the base tree.
 * Return/overlay/undo semantics NOT established; not directly SDK-called.
 * Evidence curve-load-v1/{static-v1,normalization-v1}.
 * RV STATIC automation-setters-v1/static-v1..v3 now confirms official
 * removeAll BODY ignores native return and emits VOID; nonempty BASE only
 * snapshots old points into C17830 action (record byte), clears BASE and
 * emits64B event. Overlay trees are not cleared here. Action14159DEE8 has
 * first-perform skip, redo C13750 new+48h/old+58h, undo C139D0 reversed.
 * RV SCOPED LIVE build131585 automation-clear/{live,replay-v2} (2026-10-19):
 * deployed bridge removeAll on attached sample mouthOpening clears four
 * BASE points; actual C readback, official VOID, undo/redo/undo pass. A second
 * clear on empty BASE leaves complete history unchanged. Owned receiver
 * handles released, native sample reload restores captured model/history0/0.
 * Whole original BODY/closure/core matched IDA; complete loaded gates checked.
 * No transient overlay, arbitrary pending/stale or audible/painting proof. */
#define SV_VA_AUTO_CLEAR_NATIVE         0x140BE3B60ULL
/* RV STATIC build131585 automation-overlay-v1: copy helper140BE55B0 saves
 * R8B, but only forwards it to the sort path. Sort76A400 forwards this byte
 * to recursive calls/partition76A9F0 and as a fifth argument to76AEF0;
 * partition/leaf/76B1C0 ignore that comparator placeholder. It is NOT an
 * overlay inclusion flag. Base-count0 returns an empty vector even when
 * selected count is nonzero; otherwise both trees are merged/sorted by blick.
 * Range helperBE48C0 instead has a meaningful fourth-byte include-selected
 * flag (official getPoints passes1), with the same base-count early guard.
 * Byte-checked evidence: static-v1,sort-static-v1,paths-static-v1,
 * mutation-static-v1,add-invoker-static-v1. No direct copy/sort probe calls.
 * Existing SDK invokes the official owned getAllPoints result. live-v3:
 * partial selection returns4 throughout; all4 selected returns4/0/0/4
 * before/staged/shifted/committed while selected tree keeps4 points.
 * Native owned results/releases observed on GUI. This is an official
 * getter limit, not proof of an empty model; full GUI drag remains untested. */
#define SV_AUTO_FIELD_TYPE_NAME       0x10   /* RV FAILED static justification: not the official getType ID path; retained, no live direct read. */
#define SV_AUTO_FIELD_POINTS_BEGIN    0x18   /* RV FAILED static vector interpretation: official A1 point storage uses trees. Value retained for audit. */
#define SV_AUTO_FIELD_POINTS_END      0x20   /* RV FAILED static vector interpretation; A1 copy_all_points_core. Not verified vector end. */
#define SV_AUTO_POINT_BYTES            16   /* RV PARTIAL: A1 temporary record stride16, value is float at+8; does not prove SDK double or direct storage. */

/* RV STATIC+LIVE build131585 scalar-boundary-v1/{static-v1,matrix-v2}:
 * TimeAxis owns pointer arrays with int32 counts, not inline public records.
 * All four SDK count/entry exports compare with file/official values on GUI
 * thread63520, including five tempos and five mixed-meter marks in two cases.
 * Negative/NULL input ->INVALID_ARG, one-past ->OUT_OF_RANGE, output untouched.
 * Normal loaded state with live typed receiver only; no concurrent edit proof. */
#define SV_TIMEAXIS_ACCESS_BYTES     0x58 /* RV STATIC+LIVE build131585: count/array span through count+54h, excludes origin+58h. timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}: full GUI/RTTI/count/entry snapshot on saved sample and time-only derivative; no concurrent edit/lifetime proof. */
/* RV STATIC build131585 timeaxis-crud-v1/recompute-static-v1: tempo C06910
 * reads double origin+58h after mutations; mutation guard must include it.
 *60h is an access span, not allocation/lifetime/array validity proof.
 * LIVE same batch live-v2/extension-v1: GUI casts/official calls and C/time
 * oracle agree;58h/guard-page rejection and dispatch-failure only isolated. */
#define SV_TIMEAXIS_MUTATION_ACCESS_BYTES 0x60
/* RV 2026-10-19 build131585 timeaxis-final/static: C07380/C06DD0
 * removals may erase the last entry. C072D0/C07A10 return NULL on empty;
 * BA3080/BA3550 pass it to BCDE00/BCE160 builders without a NULL guard.
 * UI C714B0/C6D980 disables deletion of the origin mark. The C shared GUI
 * owner refuses a sole EXISTING key with NOT_READY before session/history;
 * an absent key retains native success/no-op. No replacement mark is made.
 * Empty-tempo C07D00/C07E30 conversions have a120BPM fallback; this does not
 * make the official mark-at builders safe. Generic Lua bridge remains native. */
#define SV_TA_FIELD_TEMPO_ARRAY       0x48 /* RV STATIC scalar-boundary-v1/static-v1/allTempos:8B slots to24B SvHostTempoMark. LIVE timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}:1/5 file/official/C entries, worker GUI/RTTI and failure outputs; selected-slot/full-entry/overflow guards isolated. */
#define SV_TA_FIELD_TEMPO_COUNT       0x54 /* RV STATIC same evidence: signed int32; no100000 limit in official loop. LIVE same cases:1/5 matches file/official/C, worker GUI/RTTI. SDK cap removed; counts100000/100001/INT_MAX only isolated. */
#define SV_TA_FIELD_METER_ARRAY       0x38 /* RV STATIC same batch allMeters:8B slots to24B SvHostMeterMark. LIVE same timeaxis-reads-v1 cases:1/5 entries, nonzero mixed-meter blicks vs independent file integration and C/official; GUI/RTTI and error outputs pass. */
#define SV_TA_FIELD_METER_COUNT       0x44 /* RV STATIC+LIVE same scope as tempo count: signed int32; no100000 cap,1/5 file/official/C with worker GUI/RTTI; huge counts isolated only. */
/* RV STATIC+LIVE: secondsCore C07D00/C07E30 read the origin at+58h. Matrix-v2
 * compares0 and17.25 second file origins with cache and official conversions.
 * The SDK's58h span above protects only its own count/array accesses. */
#define SV_TA_FIELD_START_SECONDS     0x58
/* RV STATIC+LIVE build131585 scalar-boundary-v1/{conversion-v1,matrix-v3}:
 * Microsoft x64 effective signatures: (axis, int64 blick in RDX)->double XMM0;
 * (axis, double seconds in XMM1)->int64 RAX. Direct NativeFunction calls on
 * RTTI-confirmed GUI receiver compare with official BODY and independent
 * piecewise math, including negative queries, mark +/-1 boundaries, mixed
 * tempos and origin0/17.25. Inverse float rounding tolerance1 blick is explicit.
 * Finite bounded fixture inputs only; no arbitrary int64/NaN/empty-axis proof. */
#define SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE 0x140C07D00ULL
#define SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE 0x140C07E30ULL
typedef double (*SvHostSecondsFromBlickFn)(void* axis, int64_t blick);
/* RV playback-dependencies/static + dependencies-current-reuse: complete
 * native bytes/IDA Win64 signature and current playback_loop_seconds caller
 * rechecked. RCX axis/RDX signed blick -> XMM0; pure tempo-cache conversion.
 * Original actual C play admission and full restore reused, no new host call. */
/* CURRENT layout-remainder: complete C07E30 consumes RCX/XMM1, truncates
 * tempo integration to signed int64 in RAX. Expanded cores-live-v1 directly
 * returned2352000000 at1.25s on sample TimeAxis, equal official conversion;
 * no nonfinite/overflow/concurrent cache guarantee. */
typedef int64_t (*SvHostBlickFromSecondsFn)(void* axis, double seconds);
/* RV STATIC+LIVE: tempoBuilder BCDE00 reads {int64 blick,double bpm,double
 * positionSeconds};24B descriptor behind each8B pointer. Matrix-v2 compares
 * nonzero/fractional-position tempos with file and independent piecewise
 * tempo integration, including origin shift17.25. That read batch has no
 * insertion/undo proof.
 * RV timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}, same build: public C
 * projection guarded by full24B descriptor in typed GUI callback,1/5 entries
 * vs file/official; protected-page descriptor rejection only isolated.
 * RV timeaxis-crud-v1 STATIC+LIVE: actual24B insert/update descriptors,
 * C07610/C074A0 undo and official seconds match independent oracle for
 * negative first blick and origin delete/reinsert with remaining marks. */
typedef struct {
    int64_t blick;
    double bpm;
    double position_seconds;
} SvHostTempoMark;
/* RV STATIC+LIVE: meterBuilder BCE160 publishes measure as "position" (SVP
 * calls it "index"), then+10h blick,+4h numerator,+8h denominator. Matrix-v2
 * verifies5 marks including nonzero measures and absolute blicks independently
 * integrated from prior signatures. The fourth int32 is opaque: all loaded
 * fixtures show0; the inherited flags name is not semantic verification.
 * RV timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}, same build: public C
 * projection guarded by full24B descriptor in typed GUI callback,1/5 mixed
 * meter entries vs independently integrated file/official; same error scope
 * and isolated descriptor-guard coverage as tempo. No opaque-word semantics.
 * RV timeaxis-crud-v1: BODY constructs+0/+4/+8 and zero+10h; +Ch padding
 * is not initialized. Old flags=1 is disproved. Actual C mutation/history
 * and native computed blicks/official getter agree for mixed4/8/3 divisors. */
typedef struct {
    int32_t measure, numerator, denominator, flags;  /* opaque fourth word */
    int64_t position_blick;
} SvHostMeterMark;

/* MainEditorView fields */
#define SV_EDITOR_FIELD_CURRENT_TRACK 0x260 /* RV STATIC+LIVE build131585 root-reads-v1 and selection-controller-v1/live-v2: borrowed Track* after Editor RTTI;11 C navigation requests/official names and file agree, with instrumental no-op limit. No serialized view-selection default or stale-view proof. */
#define SV_EDITOR_FIELD_CURRENT_GROUP 0x268 /* RV STATIC+LIVE build131585 root-reads-v1 and selection-controller-v1/live-v2: borrowed Ref*;42 C group requests/official targetUUID+offset and file agree, including instrumental focus limit. Main0/extras and cross-track navigation; no stale-ref lifetime proof. */
#define SV_EDITOR_ACCESS_BYTES        0x270 /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}: span through canonical+268h pointer, not allocation size; wrong receiver/NULL rejected, no stale-pointer safety. */

/* Official getStatus: raw 0 -> playing, 3 -> looping, everything else -> stopped. */
/* RV STATIC playback-v1/static-v1/getStatusBody + static-replay-v2:
 * official typed arity0 BODY returns owned String: int32+90h==0 playing,
 * ==3 looping, all other values stopped. Old caller-thread consumer failed
 *50 isolated assertions. Typed GUI/adjusted-span repair now passes v3.
 * RV LIVE build131585 playback-v1/read-live-v2/read-live-replay-v1: three
 * worker/GUI rounds raw4 -> C STOPPED/official stopped, NULL/known wrong
 * Project -> STOPPED, explicit session and cold no-env preserved. Other raw
 * statuses/adjusted/guard pages isolated only.94h is status minimum. */
#define SV_PLAYBACK_FIELD_STATUS      0x90
#define SV_PLAYBACK_ACCESS_BYTES      0x94
#define SV_PLAYBACK_STATE_PLAYING     0
#define SV_PLAYBACK_STATE_LOOPING     3
/* RV STATIC playback-v1/static-v1/PLAYBACK_HEAD_NATIVE; runtime admission
 * only, not allocation sizes or a complete audio interface declaration.
 * Branch-specific dependency guards run in the typed GUI read owner. New
 * adjusted/guard-page/non-executable cases are isolated tests. RV LIVE same
 * read-live-v2/replay initially covered state4/rate48000/cached zero only.
 * SCOPED LIVE head-bracket-live-v1/head-bracket-replay-v1:8 active C head
 * reads inside independently observed sample-counter intervals at48000Hz.
 * Override/loop/lifetime branches remain outside that live evidence. */
#define SV_PLAYBACK_HEAD_ACCESS_BYTES             0xA8
#define SV_PLAYBACK_FIELD_HEAD_OVERRIDE            0x78
/* STATIC playback-v1/static-v1/seekBody stores the same double into+60h/+68h;
 * SCOPED LIVE seek-live-v2/replay-v1 compares exact bits after16 exported
 * seeks with official/C getters, restores original0. Diagnostic only;
 * paused sample, no actual callback/painting or audio-position proof. */
#define SV_PLAYBACK_FIELD_START_HEAD                0x60
#define SV_PLAYBACK_FIELD_OVERRIDE_HEAD             0x70 /* double; native MOVSD, read-only diagnostic oracle */
#define SV_PLAYBACK_FIELD_PAUSED_HEAD               0x68 /* double; rate load still occurs before this result */
#define SV_PLAYBACK_FIELD_STREAM                   0x98
#define SV_PLAYBACK_FIELD_SAMPLE_INTERFACE         0xA0
#define SV_PLAYBACK_STATE_NATIVE_PAUSED            4
#define SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE       0x14
#define SV_PLAYBACK_STREAM_ACCESS_BYTES            0x18
/* RV STATIC build131585 playback-v1/control-sample-static-v1: captured
 * 14158F778 prefix (six slots, not full class extent), slot5=AB7200:
 * effective int64(interface*), MOV RAX,[RCX+10h]; NOP; RET. Live read-live-v2
 * observed this table/method but state4 skips the sample getter, so not
 * live sample-count proof. Neighbor slot4=AB7210 is NOT a raw-field setter:
 * effective ignored-return(interface*,int64), invokes source*[this+8]
 * slot4 first, then XCHG this+10h with the RDX input. Source signature,
 * source signature is further established below. SCOPED LIVE seek-live-v2
 * observes official C seek changing all four counters to trunc(seconds*rate),
 * including equal/fraction/signed-zero. SCOPED LIVE head-bracket-live-v1/
 * head-bracket-replay-v1:8 active C head reads lie within raw int64+10h
 * before/after intervals divided by48000; actual slot5 bytes match AB7200.
 * Ownership/lifetime and individual notification callbacks remain unproved. */
#define SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION       5
#define SV_VA_PLAYBACK_SAMPLE_GET_POSITION         0x140AB7200ULL /* STATIC control-sample-static-v1: int64 sample+10h leaf,24B span; SCOPED LIVE head-bracket-live-v1/replay-v1 actual C head interval proof, no standalone slot5 call. */
/* RV STATIC build131585 playback-v1/control-source-static-v1: AB7240
 * constructor(interface*,source*) stores source at+8 and clears int64+10h.
 * AB7720 setup assigns its RDX input both to Playback+98h and the new24B
 * interface+8. Diagnostic snapshots only; setup is MUTATING, never a getter.
 * Source slot4 is called by AB7210 before its counter exchange, with RDX
 * still carrying incoming int64 position. control-source-live-v1 observed
 * source==stream and table141595D00/slot4 B52DD0; that batch was read-only.
 * SCOPED LIVE seek-live-v2/replay-v1: official closure invoked by C seek
 * updates wrapper+10h/stream+58h and both embedded positions consistently;
 * no standalone source setter/ctor/setup/dtor or ownership proof. */
#define SV_PLAYBACK_SAMPLE_FIELD_SOURCE           0x08
#define SV_PLAYBACK_SAMPLE_FIELD_POSITION         0x10
#define SV_PLAYBACK_SAMPLE_SLOT_SET_POSITION      4
#define SV_PLAYBACK_STREAM_SLOT_SET_POSITION      4
/* RV STATIC build131585 playback-v1/control-stream-static-v1/v2 and
 * control-embedded-static-v1/v2: actual B52DD0 stream setter forwards input
 * RDX (saved RBP) to embedded+74190h slot4 B3F120, then embedded+E8490h
 * slot4 B455B0. RDX is NOT cleared before the first call: pseudocode's
 * one-argument function pointer is incomplete. B3F120 consumes int64 RDX
 * into+18h and resets per-track audio sources; B455B0 XCHGs RDX into+8h,
 * clears+A0h. B52DD0 then compares stream+58h; changed path locks+78h,
 * divides position by signed int32+10h, drains queues via B51F90 and
 * clears+68h. These fields are diagnostic only, not permission for raw
 * writes, standalone setters or ownership/lifetime/notification proof. */
#define SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE       0x10
#define SV_PLAYBACK_STREAM_FIELD_POSITION         0x58
#define SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET     0x74190
#define SV_PLAYBACK_STREAM_FIELD_POSITION_RESET   0xE8490
/* STATIC control-embedded-static-v2: B3F120 consumes RDX into source+18h;
 * B455B0 consumes RDX into positionSource+8. SCOPED LIVE seek-live-v2/replay-v1:
 * both equal independently computed trunc(seconds*48000) after successful
 * exported C seeks; retained on8 refusals and restored. Diagnostic-only
 * int64 reads, no audio/per-track reset/queue cleanup callback observation. */
#define SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION    0x18
#define SV_PLAYBACK_POSITION_RESET_FIELD_POSITION  0x08
/* STATIC identities for conditional dependency admission, not new direct
 * calls. Effective ignored-return(interface*,int64 samplePosition), RCX/RDX;
 * official seek invokes the position interface's slot4. Evidence above and
 * control-stream-live-v1 (read-only identities); SCOPED LIVE seek-live-v2
 * invokes official seek and verifies resulting counter/cache transitions.
 * No direct wrapper/stream call, listener-entry or queue-cleanup observation. */
#define SV_VA_PLAYBACK_SAMPLE_SET_POSITION         0x140AB7210ULL
#define SV_VA_PLAYBACK_STREAM_SET_POSITION         0x140B52DD0ULL
/* Known B52DD0/B455B0 path through embedded E8490h+A0h int32; minimum
 * readable span, not an allocation size or general queue lifetime proof. */
#define SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES       0xE8534

/* RV STATIC build131585 playback-v1/transport-dependencies-static-v1/v3
 * plus original play/pause BODY/cores: diagnostic control dependencies.
 * Playback play reads through int32+B8h; these are field spans, not allocation
 * sizes. +94h controls looping; +95h selects pause vs stop-to-start behavior.
 * +B4h is converted to double for wrapper rate/init, +B0h passes inEDX.
 * Product consumers now use C++ GUI RTTI/adjusted spans, branch dependencies
 * and shared SessionFinish; no model undo boundary. SCOPED LIVE
 * control-live-v1/control-live-replay-v1:11 exported C calls,4 changes,
 *3 no-ops,4 refusals; native wrapper creation/reuse observed indirectly.
 * Seeded Note action survives controls and actual undo/redo/undo. Focused
 * head-bracket-live-v1 adds2 C changes; model/history restore in both runs.
 * RV READONLY LIVE transport-read-live-v1/replay-v1:3 terminal native rounds,
 * 29 loaded ranges,427 independent checks. Source rate48000 vs output44100,
 * block441, channels2, selector20000011h, wrapperNULL, loop/pauseBehavior0.
 * Later control-live-v1 observes those inputs and resulting native init
 * state after actual C play; loop1/pauseBehavior1 were not manufactured.
 * control-boundaries-before-v2 retains9 failures of the former production C
 * admission in own child (0 casts/5 bad receivers), retained as red evidence. */
#define SV_PLAYBACK_CONTROL_ACCESS_BYTES          0xBC
#define SV_PLAYBACK_FIELD_LOOP_ENABLED            0x94
#define SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR          0x95
#define SV_PLAYBACK_FIELD_LOOP_START              0x80
#define SV_PLAYBACK_FIELD_AUDIO_WRAPPER           0xA8
#define SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE       0xB0
#define SV_PLAYBACK_FIELD_OUTPUT_RATE             0xB4
#define SV_PLAYBACK_FIELD_OUTPUT_CHANNELS         0xB8
/* RV STATIC build131585 control-implementation-static-v1/playCore:
 * AB6DA4 reads Project TRACK_COUNT+CC before deriving output channels from
 * the selector. Reuse SV_PROJECT_FIELD_TRACK_COUNT; the former duplicate
 * AUDIO_CHANNELS name incorrectly described the stored field. The switch
 * can use trackCount,2*trackCount,4*trackCount or a fixed channel count.
 * This is distinct from Playback+B8's cached wrapper channel count. */
/* AB6DAA..AB6E17 switch values; unknown selectors take native default32.
 * Names express this switch's result, not an inferred device format. */
#define SV_AUDIO_LAYOUT_PROJECT_CHANNELS          0x10000012
#define SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_A     0x20000012
#define SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_B     0x10000022
#define SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X4       0x20000022
#define SV_AUDIO_LAYOUT_ONE_CHANNEL               0x10000011
#define SV_AUDIO_LAYOUT_TWO_CHANNELS_A            0x10000021
#define SV_AUDIO_LAYOUT_TWO_CHANNELS_B            0x20000011
#define SV_AUDIO_LAYOUT_FOUR_CHANNELS             0x20000021
/* RV STATIC same batch streamPrepare/Stop/Resume; known implementations'
 * access spans, not allocation sizes. playback-dependencies/static resolves
 * slot9 EDX: AB6D9E loads document+22F8 selector, channel switch only derives
 * EBX; AB6E21 forwards original selector, stored at stream+28/+741A0.
 * SDK only admits the official core; no independent slot9 invocation. */
#define SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL      0x140746770ULL
#define SV_VA_PLAYBACK_STREAM_STOP_CONTROL         0x140746700ULL
#define SV_VA_PLAYBACK_STREAM_RESUME_CONTROL       0x140B52D50ULL
#define SV_PLAYBACK_STREAM_PREPARE_ACCESS_BYTES    0x741A4
#define SV_PLAYBACK_STREAM_STOP_ACCESS_BYTES       0x2E
#define SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE      0x18
/* STATIC control-audio-init-static-v1: sample.slot1 AB71C0 tail-forwards
 * RDX/XMM2 to source+8 slot1 B52C20. Its two embedded slot1 calls, source
 * context+1D8 read and final stream.slot11 must be admitted before native
 * new-wrapper init. READONLY LIVE init-read-live-v1/replay-v1: six snapshots
 * confirm sample.source==stream, slot1 AB71C0/B52C20, embedded slot1
 * B3EEE0/B45500, context+1D8 and spans. Context source remains opaque;
 * these reads alone establish no init execution. SCOPED INDIRECT LIVE
 * control-live-v1/control-live-replay-v1:actual C play creates native wrapper
 * and embedded source init-rate equals binary64(48000/44100)*44100,
 * 48000.00000000001 (bits4676829883349860353). No standalone init calls,
 * per-function entry trace or general queue/audio-lifetime proof. */
#define SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT           0x140AB71C0ULL
#define SV_VA_PLAYBACK_STREAM_AUDIO_INIT           0x140B52C20ULL
#define SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT      0x08
#define SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE      0x1D8
/* STATIC AB6D20 obtains root through provider+28h/D9A920, then casts
 * ParentObject TD1418AE1D8 -> document root TD1418C78F0; reads +2718h
 * Project* and +22F8h int32 selector. D9A920 is a pure unbounded link walk;
 * readable/current root and cycles require admission before any invocation.
 * Same READONLY LIVE batch: current chain Playback -> SDK document exactly;
 * no standalone root call or foreign/cyclic/stale-root proof. Later actual
 * C play traverses the statically established native path (control-live-v1),
 * without direct root entry/exit instrumentation. */
#define SV_TD_DOCUMENT_ROOT                       0x1418C78F0ULL
#define SV_DOC_FIELD_AUDIO_LAYOUT                 0x22F8
#define SV_VA_NESTED_ROOT_LOOKUP                  0x140D9A920ULL
/* CURRENT layout-remainder: D9A920 returns the last provider+28h link in
 * RAX; no cycle/bad-pointer guard in this native walk. Expanded cores-live-v1
 * direct verified-group call returned typed Project pointer. Do not infer
 * lifetime/admission from a readable starting pointer. */
typedef void* (*SvHostNestedRootLookupFn)(void* object);
/* STATIC table141595D00 prefix12: slots9/10/11 =746770/746700/B52D50.
 * Slot9 writes flag+2Ch, stores EDX audio-layout selector into+28h/+741A0h;
 * playback-dependencies/static checks full caller bytes/register flow.
 * Slot10 sets+2Dh=1; slot11 locks+78h and resumes/drains viaB51F90. */
#define SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL   9
#define SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL      10
#define SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL    11
/* STATIC wrapper ctor E6BCA0(this,source*,uint8 mode,int32 channels)->this,
 * RCX/RDX/R8B/R9D, alloc488B in caller; table1415B7E70.
 * E6BC20(this,double ratio) consumes XMM1, writes max(ratio,0) to+18h
 * under+190h lock. Primary slot1 E5EE60 consumes EDX and XMM2; old pseudocode
 * omits the third input: saves XMM2 inXMM6 then multiplies it into downstream
 * source.slot1 XMM2. Mutating audio setup/ownership, never read probes.
 * SCOPED INDIRECT LIVE control-live-v1/control-live-replay-v1 observes
 * NULL->wrapper1415B7E70, source==sample, channels2, exact ratio48000/44100,
 * downstream init-rate oneULP above48000 and same pointer on second play.
 * C controls call native cores only; ctor/ratio/init signatures remain
 * instruction evidence, not standalone C calls or entry traces. Replacement,
 * destruction counts, audible output and complete lifetimes unproved. */
#define SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE        0x1415B7E70ULL
#define SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES 0x1E8
#define SV_VA_PLAYBACK_AUDIO_CTOR                  0x140E6BCA0ULL
#define SV_VA_PLAYBACK_AUDIO_RATIO                 0x140E6BC20ULL
#define SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE    0x08
/* STATIC transport-dependencies-static-v1 ctor/ratio setter: owned wrapper
 * double ratio+18h and int32 channels+1C8h. SCOPED INDIRECT LIVE
 * control-live-v1/replay-v1:ratio bits4607580696318084187 ==48000/44100,
 * channels2 after actual C play; explicit second play reuses same wrapper.
 * Read-only GUI diagnostics, no independent wrapper calls. */
#define SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO     0x18
#define SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS  0x1C8
/* STATIC init-dependencies-static-v1/sourceInit stores incoming XMM2 here.
 * Field belongs to embedded source-reset interface, not outer stream.
 * SCOPED INDIRECT LIVE control-live-v1/replay-v1:bits4676829883349860353
 * ==binary64(48000/44100)*44100; preserve native oneULP result, not48000. */
#define SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE  0x20
#define SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT       1
#define SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY    0
#define SV_PLAYBACK_AUDIO_INIT_PADDING_FRAMES     32
#define SV_PLAYBACK_AUDIO_INIT_ALIGNMENT_FRAMES   4
/* RV playback-dependencies/static + dependencies-current-reuse: all complete
 * play/pause/time/sample/stream/reset/init functions and used table prefixes
 * match PE/current IDA. Current GUI admission/SessionFinish and used ABI match
 * original compiled C play/pause producer; raw original model/history/full
 * restore replayed. SDK spans above are admission, not allocation sizes.
 * Wrapper/new/reuse and rate48000/44100 evidence remains indirect loop0,
 * pauseBehavior0/mode0 only; no standalone audio init, replacement/free-count,
 * waveform, every callback or arbitrary queue/lifetime claim. */
/* CURRENT layout-remainder: complete E6BCA0/E6BC20/E5EE60 and host callers
 * rechecked. Ctor returns self; ratio/init declarations deliberately discard
 * unproved returns (void is not an assertion about native return registers).
 * Existing indirect C play observations remain scoped, no standalone init. */
typedef void* (*SvHostPlaybackAudioCtorFn)(void* memory,void* source,uint8_t mode,int32_t channels);
typedef void (*SvHostPlaybackAudioRatioFn)(void* wrapper,double ratio);
typedef void (*SvHostPlaybackAudioInitFn)(void* wrapper,int32_t frames,double rate);
/* STATIC expanded-capabilities/audio-static-v1: slot0 is the MSVC deleting
 * destructor (self, low-byte flags); flag1 frees host-new storage. Slot2 calls
 * borrowed source.slot2 then releases buffers. Mode0 never destroys source.
 * These types also define the diagnostic SDK-owned source callbacks; its
 * storage is never passed to host delete. No physical audio device required. */
typedef void (*SvHostAudioDestroyFn)(void* object,uint8_t flags);
typedef void (*SvHostAudioReleaseFn)(void* object);
#define SV_PLAYBACK_AUDIO_WRAPPER_SLOT_RELEASE    2
/* CURRENT expanded-capabilities/audio-static-v2 + cores-live-v1/replay-v1:
 * standalone GUI ctor/ratio/init/release/deleting-dtor1 were actually called
 * with SDK-owned diagnostic source, mode0/channels2. Negative ratio became0;
 * ratio48000/44100, input441frames/44100Hz -> source480frames and
 * 48000.00000000001Hz. Observed init1/release1/sourceDestroy0; host wrapper
 * deleted and detached Automation owner released, full model/history clean.
 * This extends the historical indirect-only evidence above. No device,
 * audible output, other modes or universal lifetime support is claimed. */

/* Shared read-only GUI admission for native AB7910 in both getters and
 * transport. Caller has admitted the adjusted A8h Playback span. Preserve
 * override/NULL-stream/state4 ordering; code/readability is not lifetime proof.
 * STATIC control-sample-static-v1 getter leaf reads int64+10h, requiring24B
 * only when that concrete target is selected. Other implementations retain
 * their interface admission. No audio methods are executed by this guard. */
static inline bool sv_playback_sample_getter_readable(const void* sample) {
    if (!sv_memory_readable(sample, sizeof(uintptr_t))) return false;
    const uintptr_t* table = *(const uintptr_t* const*)sample;
    if (!sv_memory_readable(table, (SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION + 1) * sizeof(uintptr_t))) return false;
    const uintptr_t function = table[SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION];
    return sv_memory_executable((const void*)function) &&
        (function != SV_VA_PLAYBACK_SAMPLE_GET_POSITION ||
         sv_memory_readable(sample, SV_PLAYBACK_SAMPLE_FIELD_POSITION + sizeof(int64_t)));
}

static inline bool sv_playback_head_dependencies_readable(const void* playback) {
    const char* bytes = (const char*)playback;
    if (*(const uint8_t*)(bytes + SV_PLAYBACK_FIELD_HEAD_OVERRIDE)) return true;
    void* stream = *(void* const*)(bytes + SV_PLAYBACK_FIELD_STREAM);
    if (!stream) return true;
    if (!sv_memory_readable(stream, SV_PLAYBACK_STREAM_ACCESS_BYTES)) return false;
    if (*(const int32_t*)(bytes + SV_PLAYBACK_FIELD_STATUS) == SV_PLAYBACK_STATE_NATIVE_PAUSED) return true;
    return sv_playback_sample_getter_readable(*(void* const*)(bytes + SV_PLAYBACK_FIELD_SAMPLE_INTERFACE));
}

/* RV STATIC build131585 playback-v1/notification-observation-static-v1,
 * notification-static-v3/dispatchOperation: three vectors of listener pointers
 * (begin/end/capacity), callback slot1 receives owned path copy/borrowed event.
 * GUI diagnostic reads only; no registry edits, standalone callback admission,
 * allocation sizes or concurrent/stale lifetime guarantee.
 * RV SCOPED LIVE notification-read-live-v1 (3 rounds)/seek-live-v1 (7 rounds),
 * independent notification-read-replay-v1(391)/seek-replay-v1(746 checks):
 * actual GUI lists contain1/2/1 stable receivers;26 loaded ranges equal
 * authoritative bytes. Main/UI consumer fields observed, not callback tracing. */
#define SV_VA_NOTIFY_LIST_EARLY                   0x14191DB58ULL
#define SV_VA_NOTIFY_LIST_NORMAL                  0x14191DB40ULL
#define SV_VA_NOTIFY_LIST_LATE                    0x14191DB88ULL
#define SV_NOTIFY_LISTENER_SLOT_CALLBACK          1
/* STATIC table/COL original bytes: first receiver doc+40h, offset in locator;
 * late UI receiver has complete-object offset278h. Same SCOPED LIVE batch:
 * actual receiver/table/method/COL bytes match, first complete object equals
 * SDK document and embedded+E8h equals Playback. Identity is not delivery. */
#define SV_VA_NOTIFY_MAIN_LISTENER_TABLE          0x14158DC40ULL
#define SV_VA_NOTIFY_UI_LISTENER_TABLE            0x1415B6E78ULL
#define SV_VA_NOTIFY_MAIN_CALLBACK                0x140A80B10ULL
#define SV_VA_NOTIFY_UI_CALLBACK                  0x140DAB1F0ULL
/* STATIC A7AE30: conditional BYTE[event+21h] causes int64 blick store here,
 * on complete document/editor, not the script-facing Editor selection handle.
 * Derived from head/TimeAxis; diagnostic observation only, never raw writes.
 * SCOPED LIVE notification-seek-live-v1/replay-v1:0 ->7996800000 (4.25s)
 * ->same(equal) ->15993600000 (explicit8.5s) ->same(reject-1) ->0 restored,
 * independently from file160BPM. Not arbitrary tempo/rounding/pending proof. */
#define SV_DOC_FIELD_LAST_SEEK_BLICK              0x2778
/* STATIC DAB1F0 loads receiver+50h, seek-event RTTI success -> CCDA90.
 * CCDA90 reads this+138h Playback*, writes56B at+1FA0h (clock and two marks),
 * and requests repaint. Observation only; do not call update methods as reads.
 * SCOPED LIVE same batch: exactly one UI listener/panel, same Playback;
 * raw clock deltas4250/8500ms match requested seconds, displayed tempo/meter
 * records match file160BPM/4-4. Full56B cache restored; clock epoch/meter
 * padding semantics, direct callback entry/exit and painting remain unproved. */
#define SV_NOTIFY_UI_FIELD_TIME_DISPLAY           0x50
#define SV_TIME_DISPLAY_FIELD_PLAYBACK            0x138
#define SV_TIME_DISPLAY_FIELD_CACHE               0x1FA0
#define SV_TIME_DISPLAY_CACHE_BYTES               56
/* MSVC x64 relative COL shape checked against both original table[-1] blocks.
 * Offsets use this structure, not copied numeric field indices in consumers.
 * SCOPED LIVE same batch: both raw24B locators match original bytes;
 * signature1, constructor_displacement0 and offsets40h/278h. No virtual-base
 * construction-state or generic dynamic-cast/handle-unwrapping contract. */
/* CURRENT layout-remainder: six DWORDs/24B, independently decoded from
 *11 original concrete primary COLs; not six pointers or generic RTTI safety. */
typedef struct {
    uint32_t signature, offset, constructor_displacement;
    uint32_t type_descriptor_rva, hierarchy_rva, self_rva;
} SvHostRttiLocator;

/* Document tree: hdr=[global], node=[hdr+8] is the tree root, Document*=node+28.
 * binding-wrapper/static: native key traversal and document iteration verify
 * container/value roles; this is not an active-document/multi-window selector.
 * GUI single-document SDK consumer reused; live-v1/replay-v1 matches env's
 * document and typed C Project. Legacy probe's extra vtable dereference fixed.
 * Borrowed nodes/documents require their owner alive, not stable addresses. */
#define SV_VA_DOC_TREE_ROOT           0x14191CB80ULL
#define SV_DOC_NODE_VALUE_OFF         0x28
#define SV_DOC_TREE_FIELD_NODE         8    /* root header -> node pointer */

/* Transient Lua IScriptEnvironment (host script lifecycle parity) */
/* RV CURRENT APPLICABILITY build131585 session-current/reuse-complete (2026-10-19):
 * original worker-C lifecycle/read-only eval/error/finish records replayed;
 * complete source/release/finish/observer/runner functions again match IDA.
 * Current wrappers, dispatch/observer layouts, UTF-8 validation and used ABI
 * match their compiled source. Discard only adds C-factory owner cleanup;
 * for this fixed sequence the list is empty and cleanup has no calls/effects.
 * Retained nonempty factory disposal has separate domain evidence, not an
 * inference from this sequence. Historical DLL is hash-matched to its owner.
 * No new host calls or hooks; no async/yield/concurrency/modal scripting,
 * model-write rollback or universal repaint/undo proof. */
#define SV_VA_LUA_ENV_CTOR            0x140b85860ULL /* RV STATIC+LIVE build131585 session-foundation-v1/{static-v1,baseline-v1,sdk-live-v5}: effective env*(env*), base BD11E0 zeros observer+78h. GUI35004 observes cold/worker/post-error reconstructions, self return and Lua/non-NULL vtable. No startup/allocation-failure live proof. */
#define SV_VA_LUA_ENV_VTABLE          0x1415974a0ULL /* env vtable signature check */
#define SV_LUA_ENV_SIZE               0xB8
#define SV_ENV_FIELD_OBSERVER         0x78   /* RV STATIC+LIVE build131585 session-foundation-v1: borrowed observer*, base ctor initializes NULL; runner installs self, env dtors do not delete it. sdk-live-v5 observes finish1/compile3/runtime2/invocation4, GUI35004; no universal notifications/undo proof. */
/* RV LIVE build131585 session-foundation-v1/sdk-live-v4: runtime error leaves
 * Lua status2/non-base frame (relative height0 -> -1), not a stack relocation.
 * dependencies-static-v1/runner1 BD3341..BD335F discards failed env via slot0;
 * source slot does not reset a dead coroutine. sdk-live-v5 verifies SDK releases
 * failed env only after source returns, without finish; subsequent eval rebuilds.
 * 26 actual C operations/260 checks include three error classes, >17KB source,
 * saved-file project reads and SV:finish; no model mutation/async-script proof. */
/* RV STATIC+SCOPED LIVE build131585 note-attributes-v1/rejections-*:
 * slot7=140B84D30 builds InvocationError(name/methodName/message/etc), calls
 * E56A80 -> E4DC80 -> E4D820(status2); active Lua error boundary uses a
 * C++ lua_longjmp* throw. Seven actual errors caught within Lua pcall leave
 * source successful and reusable through continuation/finish. This does not
 * make direct invalid MinGW closure calls safe; callback7 has no ordinary
 * return guarantee. The observer table14159C420 is a distinct five-slot ABI. */
#define SV_ENV_SLOT_RUN_SOURCE        9      /* RV STATIC+LIVE build131585 session-foundation-v1/{static-v1,sdk-live-v5}: void(env*, const char* const*); R8 overwritten with private result-count storage. No caller statusOut. Exact UTF-8 borrowed synchronously, no truncation. */
/* STATIC expanded-capabilities/callback-static-v1: slot10 B855A0 accepts
 * (env, owned Var*out, const char* const*), evaluates source through B84F00,
 * converts the top returned Lua value using B839D0, then pops result count.
 * callback-stack-static-v1 proves function conversion E562D0 itself consumes
 * the top into a registry owner: the slot's extra pop underflows it. Private
 * host_eval_value_gui saves/restores absolute top with existing Lua APIs only
 * after successful status0 evaluation; errored coroutines are still disposed.
 * callback-diagnostics-v2 captured the former cannot-resume-dead error.
 * Slot15 sets finished+90h; timer env.slot4 skips callbacks while finished.
 * Value registry761D80 invalidates Lua-owned wrappers' state+10h on disposal. */
#define SV_ENV_SLOT_EVALUATE_VALUE    10
#define SV_VA_LUA_VALUE_WRAPPER_TABLE 0x141597490ULL
#define SV_LUA_VALUE_FIELD_STATE     0x10
#define SV_LUA_VALUE_FIELD_KIND      0x20
#define SV_LUA_VALUE_ACCESS_BYTES    0x28
/* RV STATIC+LIVE build131585 note-time-v1: slot15=140B852E0, effective
 * void(env*), return unused. Sets env+90h then callback(observer,env) slot1.
 * One active-session finish observed per time-probe run, followed by no finish
 * on inactive-session history calls. 140B82010 has identical bytes but is NOT
 * this slot's target (baseline-v1 wrong-hook failure retained). Counter/flag
 * observations do not prove official observer repaint/error-path parity. */
#define SV_ENV_SLOT_FINISH            15
#define SV_ENV_SLOT_RELEASE           0      /* RV STATIC+LIVE build131585 session-foundation-v1/{static-v1,sdk-live-v5}: scalar deleting dtor(env*,uint32 flags), flags1 invokes Lua/base dtors and frees; return unused. SDK error disposal after source return; observer stays borrowed. */
/* RV STATIC build131585 session-foundation-v1/static-v1: official table
 *14159C420 slots0..4 and sourceHelper/runtimeError call sites; borrowed observer.
 * SDK completes all five observed callbacks; no host modal error dialog used.
 * Void callback results are unused. sdk-live-v5 observes all three error call
 * sites on GUI35004 and returns INTERNAL without modal UI; native finish and
 * one SDK counter increment verified. Message/error/location remain borrowed,
 * opaque to SDK; callback success does not establish repaint or undo parity. */
#define SV_OBSERVER_VTABLE_SLOTS      5
#define SV_OBSERVER_STORAGE_WORDS     2      /* SDK storage only: vtable pointer + reserved; not a host allocation ABI. */
typedef void* (*SvHostAllocateFn)(size_t bytes);
typedef void* (*SvHostLuaEnvCtorFn)(void* env);
typedef void (*SvHostEnvFinishFn)(void* env);
typedef void* (*SvHostEnvReleaseFn)(void* env, uint32_t flags);
typedef void (*SvHostLuaSourceFn)(void* env, const char* const* source);
/* RV STATIC build131585 thunk-errors-static/ida-api-v2: complete original
 * API/core/CallInfo/traceback bytes and FH4 catch map matched authoritative
 * IDA. Zero-upvalue pushCClosure and light-userdata pushes allocate no GC
 * owner; checkStack reserves their two slots and returns0 on allocation
 * refusal. call/pcall use NULL continuation (no yield), int callback(L*),
 * nargs1/nresults0; pcall restores frame/hook/errorfunc and error stack.
 * Two real nested C frames are required: InvocationError's B84760 traceback
 * skips the current frame and E55F00 dereferences the preceding non-base ci.
 * A raw protected callback alone is insufficient. No arbitrary SEH/stale
 * object protection, model rollback, or async/yield guarantee follows.
 * SCOPED LIVE thunk-errors/live-v1: wrong Point-on-Curve self and invalid
 * int/String indices return INTERNAL; subsequent normal Curve calls succeed.
 * Actual worker C Note edit/remove, explicit sessions, undo/redo and complete
 * captured model/history/source-copy recovery pass through this same owner. */
#define SV_ENV_FIELD_LUA_STATE        0x80
#define SV_LUA_FIELD_STATUS           0x0A
#define SV_VA_LUA_CHECK_STACK         0x140E55A20ULL
#define SV_VA_LUA_GET_TOP             0x140E56BE0ULL
#define SV_VA_LUA_SET_TOP             0x140E56E80ULL
#define SV_VA_LUA_PUSH_C_CLOSURE      0x140E55BF0ULL
#define SV_VA_LUA_PUSH_LIGHT_USERDATA 0x140E551F0ULL
#define SV_VA_LUA_TO_USERDATA         0x140E56860ULL
#define SV_VA_LUA_CALL_K              0x140E54AD0ULL
#define SV_VA_LUA_PCALL_K             0x140E55D10ULL
typedef int (*SvHostLuaCFunction)(void* state);
typedef int (*SvHostLuaCheckStackFn)(void* state, int extra);
typedef int (*SvHostLuaGetTopFn)(void* state);
typedef void (*SvHostLuaSetTopFn)(void* state, int top);
typedef void (*SvHostLuaPushCClosureFn)(void* state, SvHostLuaCFunction function, int upvalues);
typedef void (*SvHostLuaPushLightUserdataFn)(void* state, void* value);
typedef void* (*SvHostLuaToUserdataFn)(void* state, int index);
typedef void (*SvHostLuaCallKFn)(void* state, int nargs, int nresults,
                               intptr_t context, void* continuation); /* NULL only */
typedef int (*SvHostLuaPCallKFn)(void* state, int nargs, int nresults, int error_function,
                               intptr_t context, void* continuation); /* NULL only */
typedef struct {
    void (*release)(void* observer, uint32_t flags);
    void (*finish)(void* observer, void* env);
    void (*runtime_error)(void* observer, void* env, const uintptr_t* message, const void* location);
    void (*compile_error)(void* observer, void* env, const uintptr_t* message);
    void (*invocation_error)(void* observer, void* env, const void* error, const void* location);
} SvHostScriptObserverVtable;

/* Host heap & NoteGroupReference construction/attachment */
#define SV_VA_HOST_OPERATOR_NEW       0x1409e5710ULL /* host operator new(size) */
/* RV STATIC build131585 object-creation-v1/{factory-static-v1,
 * factory-dispatch-static-v1}: effective pointer(this,NoteGroup*,uint8 isMain),
 * returns this; factory passes0, embedded Track+3F0 passes1. Copies target
 * UUID+40h into Ref+48h and stores target at+200h. Non-NULL target required.
 * This proves construction, not permission to attach a main-group reference;
 * official add rejects target parent different from Track's Project.
 * RV LIVE factory-live-v2: default/library/main-target detached disposal;
 * attachment-live-v2: library target ctor/attach/undo/redo/undo. Official
 * reference through C eval only. Later c-live-v4/c-replay-v1 verifies actual
 * C detached add-main-ref factory with real owned getter target, C index1,
 * tree disposal and subsequent Project OUT_OF_PROJECT rejection. Attached
 * Track main-ref sharing rejected; no general Ref factory C API added. */
#define SV_VA_NGR_CTOR                0x140C11930ULL
/* RV STATIC same batch: int32(track, Ref** consumed, int32 insertion,
 * uint8 undo). Sets parent; clears *holder; <=0 inserts by range begin then
 * duration (signed int64), NOT append or blickOffset order. >0 selects extras
 * slot insertion-1. Returns extras slot+1 (C index including embedded0), NOT
 * an index offset. See sorted-ref-static-v1..v5, full input-byte agreement.
 * Posts14159DE08 and records616B undo action. Official BODY BA88D0 returns
 * coreIndex + env indexBase(1 in Lua), not coreIndex + reference count.
 * Legacy sv_track_add_main_group_ref count+core result is disproved.
 * GUI/RTTI/detached/target-project validation is in BODY, not this core;
 * LIVE attachment-live-v2 + attachment-replay-v2: library target inserted
 * at C1/Lua2, consumed holder NULL; model survives env disposal, public C
 * undo/redo/undo restores file projection. factory-live-v2 main target is
 * rejected before core. Later c-live-v4/c-replay-v1 covers actual C detached
 * add_main_group_ref return1, holder consumption and disposal; an attached
 * main target is rejected before factory/BODY. No duplicate-key/stale proof. */
/* RV REUSE object-creation-v1/current-main-ref-reuse-20261019: old c-live-v4
 * main-ref C attachment/rejection is applicable to unchanged helpers and
 * fixed arguments under current inclusive catalogue. Attachment body differs
 * only by owner cleanup rename (skipped for main_ref); aggregate/body retain
 * semantics under explicit names. No new live direct-core call or arbitrary
 * topology/pending/lifetime proof; current Track creation is separate above. */
#define SV_VA_TRACK_ADD_REF           0x140C11F40ULL
/* RV STATIC build131585 object-creation-v1/sorted-ref-static-v1..v5:
 * 7742F0 inserts Ref* in extras array and returns its zero-based slot;
 * C08320 searches using Ref+38h secondary interface slots1/2 (begin,duration).
 * Search compares signed int64 lexicographically; exact equality at the
 * current low slot returns low+1. Do not substitute lower/upper_bound for
 * the host tie rule. No general duplicate-key LIVE coverage yet. */
#define SV_VA_REF_SORTED_INSERT       0x1407742F0ULL
#define SV_VA_REF_INSERTION_SEARCH    0x140C08320ULL
#define SV_VA_REF_TIME_COMPARE        0x140767770ULL
/* RV STATIC same evidence: int64(Ref+38h). Normal begin reads Ref+68h;
 * duration reads Ref+70h (negative -> C0A8A0(raw Ref)) minus Ref+68h.
 * Both forward to snapshot secondary interface when Ref+210h !=NULL and
 * Ref+1E8h !=0. These are range bounds, not getTimeOffset at Ref+58h.
 * Effective end has instrumental/time-axis and vocal target-last-note paths;
 * no live proof for those branches or transient snapshots in this batch. */
#define SV_VA_REF_RANGE_BEGIN         0x140C0C770ULL
#define SV_VA_REF_RANGE_DURATION      0x140C0C710ULL
#define SV_VA_REF_EFFECTIVE_END       0x140C0A8A0ULL
#define SV_NGR_SIZE                   0x218 /* RV STATIC same batch factory:536B allocation, fully built before native wrapper takes ownership. This size alone does not establish release/attachment safety. */

/* Thunk wrapper identity & binding pool (sv_thunk.c) */
/* RV STATIC+LIVE build131585, curve-load-v1/properties-static-v1 and
 * structured-reads-v1/{native-v1,fx-native-v1}: DynamicObject property
 * container shared by model wrappers AND ordinary attribute/FX dictionaries.
 * This table alone cannot distinguish a model handle from a plain dictionary.
 * Both use32B header and24B {Identifier text*, Var.tag, Var.value} entries;
 * plain dictionary keys/values recursively observed while result was owned.
 * Raw model wrappers use a __ptr__ property containing a native weak handle;
 * preserve that distinction in dictionary serialization. bridge-live-v1
 * verifies451 attributes and11 FX dictionaries/owned cleanup; offline bridge
 * tests cover nested weak-handle model retention and rollback. No general
 * model lifetime/generation or arbitrary DynamicObject contract is inferred. */
#define SV_VA_WRAPPER_VT              0x1415C55F0ULL
/* RV binding-wrapper/{static,live-v1,replay-v1}: diagnostic scans __ptr__ by
 * Identifier text, reads direct entry.value as weak handle, and checks spans/
 * known handle table before token/cell. A first property is not a Var pointer.
 * Actual native unwrap and C Project agree; no stale/ABA/lifetime guarantee. */
/* RV STATIC build131585 rtti-current: official model BODYs put JEFUHNTJ in
 * R8 (source) and MIDUYS in R9 (target); fifth arg0. The C probe already used
 * this correct order. Old comments reversed source/target. MIDUYS denotes
 * the shared DynamicObject container, not proof of a model/weak handle. */
#define SV_TD_JEFUHNTJ                0x1418C5708ULL /* binding base: cast1 source */
#define SV_TD_MIDUYS                  0x1418B4B80ULL /* DynamicObject: cast1 target */
/* RV STATIC build131585, properties-static-v1/0x140bc2fa0.json:
 * first effective input is DynamicObject*. Looks up interned __ptr__, gets
 * OBJECT value, casts to weak-handle TD, checks token+8 int32 nonzero, then
 * returns **(handle+0x10). Missing/failed cast ->NULL. Does not make stale
 * objects readable or establish general lifetime safety. */
/* RV CURRENT build131585 binding-string-current/{ida-final,reuse-final-v2}:
 * whole unwrap/pool-get/prune/intern functions match original bytes/current
 * IDA bounds; compiled consumers including synthetic weak-handle wiring are
 * unchanged. Actual C Note text/history and protected-error restoration reuse
 * thunk-errors. This proves the exercised current consumer, not arbitrary
 * weak-token races, forced lazy init/pruning, contention or allocation failure.
 * Unwrap's identifier owner and returned borrowed model are distinct. */
#define SV_VA_BINDING_UNWRAP          0x140BC2FA0ULL
/* RV STATIC build131585 inline-signatures-v1/static-v1/bindingUnwrap:
 * effective RCX=DynamicObject*, RAX=borrowed raw model or NULL. Incoming
 * RDX has no use before the first call and is overwritten before any later
 * use; legacy second-NULL arguments were redundant. Pool get/entry/intern
 * can initialize/prune auxiliary state, so this is not a pure read.
 * The owned temporary __ptr__ Identifier is released in this function;
 * the returned model is not retained. No arbitrary stale-target guarantee.
 * INDIRECT LIVE inline-signatures-v1/factory-replay-v1 (1111 checks): actual
 * exported C Note factory reaches the product unwrap with one argument,
 * reads detached defaults, then session_end discards it; captured project
 * and history are preserved. No entry-register or exact destructor trace. */
typedef void* (*SvHostBindingUnwrapFn)(void* dynamic_object);
#define SV_VA_POOL_GET                0x140F08AF0ULL /* RV STATIC: singleton getter(void), returns1419307C8 after TLS init; C2 pool_get. Consumer's two args are unused, not required wrapper/aux. */
/* RV STATIC same batch poolGet: no effective input; RAX opaque singleton
 * address1419307C8. TLS-guarded lazy initialization is a side effect.
 * INDIRECT LIVE rebuilt product's ordinary sample reads and cold C Note
 * factory/discard pass in inline-signatures-v1. No forced TLS first-init,
 * global exact reference count or entry-register observation. */
typedef uintptr_t (*SvHostPoolGetFn)(void);
#define SV_VA_POOL_ENTER              0x140F08C80ULL
/* RV STATIC same batch poolEntry: RCX=pool, ignored return. Count/time-gated
 * pruning may recursively enter pool+10h critical section, release Strings
 * and compact storage. Caller retains its outer lock around entry/intern.
 * Not a pure read, allocation API or permission to invoke it as a probe.
 * INDIRECT LIVE rebuilt product normal read/factory paths pass; count/time
 * pruning branch and contention are not forced or claimed live-covered. */
typedef void (*SvHostPoolEntryFn)(uintptr_t pool);
#define SV_VA_POOL_INTERN             0x140EEE270ULL
/* RV STATIC+LIVE build131585 navigation-pointers-v1/note-baseline-v2:
 * imported pointer slots, also shared by note collection helper70EB40.
 * Runtime ntdll export identity and451 ordered same-collection calls proved;
 * RCX=collection critical section, return unused. Pool owner semantics are
 * separate. Not code VAs, not proof all lock consumers are correct. */
#define SV_IAT_POOL_LOCK              0x1411FB4B0ULL /* ntdll!RtlEnterCriticalSection */
#define SV_IAT_POOL_UNLOCK            0x1411FB4F8ULL /* ntdll!RtlLeaveCriticalSection */
/* Imported ntdll functions use NTAPI, RCX=SDK CRITICAL_SECTION*, EAX=LONG
 * NTSTATUS. The pool consumer intentionally ignores status. OS layouts use
 * windows.h types; these constants are pointer slots, not callable VAs.
 * RV SCOPED LIVE build131585 inline-signatures-v1/import-abi-v3:
 * exact-owned runtime slot reads equal mapped ntdll export RVAs. Separate
 * own-process test observes status0/0/0/0 and recursion1/2/1/0 (25 checks).
 * Rebuilt PE import directory alone cannot name these original slots.
 * Host pool lifetime/ownership/contention remain outside this evidence. */
typedef LONG (NTAPI *SvNativeCriticalSectionFn)(LPCRITICAL_SECTION section);
#define SV_POOL_FIELD_LOCK            0x10
/* RV STATIC build131585 voice-setters-v1/input-static-v1/poolIntern:
 * RCX=out Identifier String slot, RDX=pool, R8=const char** narrow UTF-8,
 * RAX=out. Both found/new branches retain an independent String reference;
 * caller releases it. Pool holds its own reference. Not a borrowed token.
 * LIVE live-v2/sdk-replay-v2 exercises fixed scalar dictionary keys owned
 * through invocation and released afterwards. Partial construction/reverse
 * cleanup is isolated-test covered; no live per-atomic refcount trace. */
typedef uintptr_t* (*SvHostIdentifierInternFn)(uintptr_t* out,uintptr_t pool,const char** utf8);
/* Wire registry generations are separate from this native weak handle:
 * handle-identity-v1/live-v1 proves stale SDK token rejection on free/reload,
 * not the validity of this native target after model deletion. */
#define SV_VA_HANDLE_VTABLE           0x141597128ULL /* RV STATIC build131585 properties-static-v1/0x140bc2fa0.json: weak model handle in wrapper __ptr__; distinguish from plain DynamicObject. Bridge nested-model retain/rollback is offline-tested, not arbitrary live lifetime proof. */
#define SV_THUNK_TABLE_BYTES          24
/* RV binding-wrapper/method-table.json: this is the required three-slot
 * prefix, not a complete vtable size. SV.getProject slot2 directly takes the
 * closure (env+8), result and separate24B CallContext; argc at+10. */
#define SV_THUNK_METHOD_INVOKE_OFFSET 16     /* method table slot 2 */

/* Thunk result ARRAY object: {vt, refcnt, +0x10 varArrPtr, +0x18 cap, +0x1C cnt};
 * each element is a 16B SvThunkVar {tag, value} */
#define SV_ARRAY_FIELD_ELEMENTS       0x10 /* CURRENT automation-read-current: native32B owner data pointer; retained C file/cleanup evidence. Borrow children until outer cleanup; not arbitrary lifetime proof. */
#define SV_ARRAY_FIELD_COUNT          0x1C /* RV LIVE-READ L3: int32 count matches351 complete file collections; excludes capacity/lifetime proof. */
/* Wrapper (mIDUYs3s) embedded BindingVector: +0x10 entry array, +0x18 cap, +0x1C count */
#define SV_WRAPPER_FIELD_ENTRIES      offsetof(SvThunkRawWrapper, entries)
#define SV_WRAPPER_FIELD_COUNT        offsetof(SvThunkRawWrapper, count)
/* Wrapper-entry var handle object internals (diag walk only) */
/* CURRENT layout-remainder: BC2FA0 validates token+8 before cell+10h;
 * handle token at+28h. WORD8 is a diagnostic word including padding, not an
 * independently established semantic field or allocation/lifetime owner. */
#define SV_THUNK_HANDLE_FIELD_CELL    offsetof(SvThunkHandle, cell)
#define SV_THUNK_HANDLE_FIELD_TOKEN   offsetof(SvThunkHandle, token)
#define SV_THUNK_HANDLE_FIELD_WORD8   offsetof(SvThunkHandle, f8)     /* diagnostic reads a whole word, including pad */
#define SV_THUNK_TOKEN_FIELD_ALIVE   8
#define SV_THUNK_TOKEN_WORDS         2
/* SDK-owned synthetic token has two QWORDs; alive is the low int32 at+8.
 * BC2FA0 reads handle.token at+28 and its int32 flag+8 before loading through
 * handle.cell at+10.
 * This storage view is not a native allocation size or a model retention. */
#define SV_THUNK_ENTRY_FIELD_TAG     offsetof(SvThunkEntry, tag)
#define SV_THUNK_ENTRY_FIELD_VALUE   offsetof(SvThunkEntry, value)
#define SV_THUNK_ENTRY_VALUE_INDEX   (SV_THUNK_ENTRY_FIELD_VALUE / sizeof(uintptr_t))     /* uintptr_t index; not a byte offset */
#define SV_THUNK_VAR_FIELD_VALUE     offsetof(SvThunkVar, value)
#define SV_THUNK_VAR_BYTES           sizeof(SvThunkVar)
#define SV_ARRAY_ACCESS_BYTES        0x20
#define SV_WRAPPER_ACCESS_BYTES      sizeof(SvThunkRawWrapper)
/* RV STATIC build131585 note-attributes-v1/input-static-v2 and
 * input-static-replay-v1 (64 checks): official attributeBuilder allocates32B,
 * refs+8, vtable below, Array<Var> header+10; ARRAY tag.slot40 RTTI casts
 * value-slot pointee from JEFUHNTJ to this type and returns object+10/null.
 * Borrowed diagnostic input only: do not copy/cleanup it as a native owner.
 * SCOPED LIVE input-admission-live-v1/input-admission-replay-v3: full,
 * Unicode,sparse,empty array/object;9 typed dictionaries,3 array admissions
 * (2,2,0 elements),unchanged borrowed storage and own cleanup. Native array
 * retain/copy/escape, setter/session/notification/undo are NOT proved. */
/* RV SCOPED LIVE build131585 pitch-control-setters-v1: borrowed outer4/0
 * views pass slot40 admission and actual setPoints/history; selected child
 * Vars come from a retained native getPoints owner. BODY copies children
 * via733020/tag60, ARRAY retains refs+8; tag58 destroys at oldrefs1. Never
 * supply borrowed stack owner-bearing children or release the borrowed outer.6 setter
 * calls/12undo/6redo and native result cleanup pass, not per-free tracing,
 * arbitrary arrays, malformed input, reentrancy or retention after return. */
/* RV SCOPED LIVE build131585 automation-vectors-v1/static-replay-v2,
 * live-v1/replay-v1: integer-only synchronous get/getLinear uses borrowed
 * INT64 Var children after proving trivial tag60 copy/tag58 cleanup.
 * Actual tag40 RTTI returns &borrowed.elements; header refs0/cap=count,
 * count0/dataNULL admitted. Do not copy/cleanup borrowed outer or extend
 * this exception to owned String/OBJECT/ARRAY children or retained inputs. */
#define SV_VA_VAR_ARRAY_VTABLE        0x1415C6048ULL
#define SV_TD_VAR_ARRAY               0x1418C2258ULL
#define SV_VAR_TAG_TO_DOUBLE_OFFSET  0x20
#define SV_VAR_TAG_TO_STRING_OFFSET  0x28
/* RV STATIC build131585 scale-coercions-v1/static-replay-v1(72): opaque
 * metadata byte compared with0 by setScale, not String identity. All8 captured
 * STRING/NUMBER/INT64/DOUBLE/BOOL/VOID/OBJECT/ARRAY prefixes have0 here.
 * Diagnostic reads only; no broader semantic name is inferred. */
#define SV_VAR_TAG_METADATA_0A_OFFSET 0x0A
/* Same batch read643/write1938 confirms8 fixed tags have0, accepted by
 * setScale's field guard. Not a String-only discriminator or setter-wide
 * input validation policy; the root is separately a typed DynamicObject. */
#define SV_VAR_TAG_TO_BOOL_OFFSET    0x30
/* Same vector evidence: value-slot pointer -> typed object+10 header/null;
 *96 admissions across6 batch shapes and8 curves/before-after snapshots.
 * Returned header is borrowed, not an independently releasable owner. */
#define SV_VAR_TAG_TO_ARRAY_OFFSET   0x40
/* CURRENT layout-remainder: selected slot40 consumes RCX=value slot and
 * returns borrowed array header/null in RAX; owning Var stays separate. */
typedef void* (*SvHostVarArrayAccessFn)(const uintptr_t* value_slot);
/* Same STATIC evidence: selected DOUBLE slot20 reads qword to XMM0,
 * BOOL slot30 reads low byte to EAX; STRING slot28 takes RCX=owned output
 * String slot, RDX=input value slot, retains text-16 except empty singleton
 * and returns output. SCOPED LIVE same batch:33 doubles,4 bools,4 String
 * copies (including CJK+supplementary Unicode),own copy/reference release.
 * No per-atomic/free trace or arbitrary tag/coercion acceptance follows. */
/* RV STATIC+SCOPED LIVE build131585 note-attributes-v1/coercions-static-v2,
 * coercions-static-replay-v3 (75) and coercions-admission-replay-v1 (376):
 * same signatures apply to selected NUMBER/BOOL/STRING/VOID slots. NUMBER
 * double reads signed int32; BOOL double tests low byte, yields0/1; STRING
 * double parses a copied text-pointer cell; VOID double returns0. NUMBER
 * bool tests int32 nonzero; fixed String "yes" ->true. NUMBER String42 ->
 * independently owned "42" via format/span allocation; VOID String ->empty
 * singleton. Output slots are released after synchronous native conversion.
 * Live17 numeric/3bool/2String conversions and3 array admissions preserve
 * borrowed storage/model/history/session. Fixed literals only, not arbitrary
 * locale/grammar/overflow, native array retain or per-atomic ownership proof.
 * Setter/history remains a separate gate; metadata+0A is not a strict
 * Number/BOOL/STRING identity discriminator. */
/* CURRENT layout-remainder: complete selected tag conversions unchanged:
 * double->XMM0, BOOL low AL, String RCX=owned out/RDX=input and RAX=out.
 * Reuses original coercion semantics, not arbitrary tags/locale/lifetime. */
typedef double (*SvHostVarDoubleFn)(const uintptr_t* value_slot);
typedef uint8_t (*SvHostVarBoolFn)(const uintptr_t* value_slot);
typedef uintptr_t* (*SvHostVarStringFn)(uintptr_t* out, const uintptr_t* value_slot);
/* RV STATIC+SCOPED LIVE build131585 scale-coercions-v1/static72/read643/
 * write1938: all8 selected String slots use owned out/RAX==out. NUMBER
 * reads int32,INT64 int64,DOUBLE qword toXMM1 for formatter; BOOL emits1/0,
 * VOID empty singleton,ARRAY literal[Array],OBJECT formats value low32 hex
 * (native tested pointees below4GiB; high-bit truncation is STATIC only).
 * STRING retains input text ref. VOID/ARRAY ignore source but callers still
 * pass common second argument. 200 recorded direct conversions released,
 * caller storage unchanged. No individual atomic/free trace,nonfinite or
 * arbitrary tags/pointees/format grammar proof. */

/* Synthetic host layouts (ledger 18.6). Keep field widths/order unchanged. */
/* RV build131585 STATIC V1/A1 and LIVE V2: 16-byte native Var, tag at0,
 * value at8. These bytes do not encode whether a value is owned or borrowed;
 * ownership belongs to the caller contract, not merely the tag. */
typedef struct { uintptr_t tag; uintptr_t value; } SvThunkVar;
typedef SvThunkVar* (*SvHostLuaEvaluateValueFn)(void* env,SvThunkVar* out,const char* const* source);
/* STATIC expanded-capabilities/{structured-arguments-static-v2,
 * value-owners-static-v1}: B839D0 constructs native32B dictionaries/arrays,
 * refs at+8 initialized0 then retained once for the returned Var. F2DC40
 * copies Identifier+Var into a24B property;762180 copies Var into16B array
 * elements. Their native deleting destructors release all children and host
 * storage. The SDK may construct these pure value owners, never model fields.
 * Children and Identifiers remain owned until native insertion has copied them. */
#define SV_VA_VALUE_DICTIONARY_INSERT  0x140F2DC40ULL
#define SV_VA_VALUE_ARRAY_APPEND       0x140762180ULL
typedef void (*SvHostDictionaryInsertFn)(void* header,const uintptr_t* key,const SvThunkVar* value);
typedef void (*SvHostValueArrayAppendFn)(void* header,const SvThunkVar* value);
/* STATIC same batch:32B array object, distinct from DynamicObject entries.
 * Header fields are data pointer/int32 capacity/int32 count;16B Var stride.
 * SCOPED LIVE same batch admits borrowed2/0 element headers on GUI.
 * Synthetic refs/pad are caller-owned; no native retain/destructor permitted.
 * pitch-control-setters-v1 extends only borrowed OUTER views with native-owned
 * child pairs kept alive until setter return; see vtable ownership note. */
typedef struct {
    uintptr_t vt;
    uint32_t refs, pad;
    uintptr_t elements;
    int32_t capacity, count;
} SvThunkBorrowedArray;
/* RV STATIC build131585 computed-pitch/static (2026-10-19): generated
 * SV.getComputedPitchForGroup table14159BFC0, slot2 B87600 -> BODY BC7670.
 * BODY(env-cell,Var*out,CallContext*) accepts4: typed GroupReference OBJECT,
 * int64 project-timeline start, int64 step, int32 COUNT (not an end time).
 * Owned outer ARRAY is empty when the render/reference/phrase state is not
 * ready, else count elements: promoted float32 semitone DOUBLE or unvoiced
 * VOID. Borrow children until outer native cleanup; no sample allocation ABI
 * is called directly. B38FD0/B390A0 actually consume RDX int64 blick omitted
 * by inherited decompiler types. B3A5C0 subtracts ref timeOffset to iterate
 * the group; B399E0 stores project coordinates. BEAC60 MIDI+detune/100,
 * B39590 reference/note offsets and B3A3C8 pitchDelta/100 establish semitones.
 * Functions, table and divisor1415EB978(100.0) match original image bytes.
 * C/runtime computed-pitch/live-v3: actual export's NOT_READY when official
 * array is empty, zero capacity, invalid bounds/step/NULL/type and unchanged
 * outputs/model/history pass. Voiced-value acceptance remains pending; an
 * empty result does not identify absent database vs unfinished computation. */
/* RV STATIC+LIVE build131585 properties-static-v1 and structured-reads-v1:
 * shared24B entry {interned UTF-8 text*, native Var.tag, native Var.value}.
 * Borrow entries/children only while the outer native owner is alive. */
typedef struct { uintptr_t id, tag, value; } SvThunkEntry;
/* RV same evidence: shared32B DynamicObject header, including plain
 * attribute/FX dictionaries. Vtable equality alone does not prove model type. */
typedef struct {
    uintptr_t vt;
    uintptr_t f8;
    uintptr_t entries;
    int32_t capacity;
    int32_t count;
} SvThunkRawWrapper;
/* SCOPED LIVE build131585 fx-setters-v1/tree-admission-live-v1/replay-v1:
 * borrowed call-local10-node FX graph with entries capacity5 passed actual
 * RTTI at every active node;32B headers and24B entry interpretation agree.
 * Full/sparse/empty admission only. Later tree-setter-live-v2/replay-v1 adds
 *6 arity1/VOID official FX calls with unchanged own tree and key release /
 * poison followed by exact model/undo checks. No general copy/escape claim. */
typedef struct {
    uintptr_t vt;
    uint32_t f8; uint32_t pad8;
    uintptr_t cell;
    uintptr_t f24;
    uintptr_t f32;
    uintptr_t token;
} SvThunkHandle;
/* RV binding-wrapper/static: view through token+28, with cell+10 and+8 word.
 * SDK synthetic shells are borrowed and never enter native cleanup. Legacy
 * chain now retains its last real OBJECT result through following calls and
 * releases all real results on success/error/limit; isolated callback verifies
 * release counts, live replay verifies pointer/string/int64 and full restore.
 * No native destructor trace or arbitrary borrowed-input copy/escape claim. */
/* Actual invoker context: separate self/argument pointers, not a trailing-slot array. */
typedef struct {
    uintptr_t self_p;
    uintptr_t args_p;
    int32_t argc;
    int32_t pad;
} SvThunkContext;
typedef struct { uintptr_t tbl; void* env; } SvThunkClosure;

/* Build131585 method-closure slot2 ABI; distinct from BODY's env-cell arg.
 * STATIC fx-setters-v1/static-v2/fxSetterClosure: B8ED20 receives closure in
 * RCX, result in RDX, separate24B CallContext in R8; passes closure+8 to
 * BODY and returns the original out pointer in RAX. SCOPED LIVE fixed-tree
 * tree-setter-live-v2/replay-v1 observes6 arity1/VOID invocations through
 * sv_thunk_invoke with these16B closure/Var and24B context representations.
 * Live RAX identity itself is not observed. No universal method arity or
 * arbitrary input copy/escape contract follows from this shared signature. */
typedef SvThunkVar* (*SvHostClosureInvokeFn)(SvThunkClosure* closure,
                                           SvThunkVar* out,
                                           SvThunkContext* context);

/* SV_PROBE_REF_RANGES_LAYOUT_BEGIN */
#ifdef SV_PROBE_REF_RANGES
/* Diagnostic-only build131585 GUI reads, not a product call ABI.
 * captures/revalidation-20261020/remaining-catalogue/static-v1/functions/
 * NoteGroupReference_setTimeRange_body.json writes signed64 begin and
 * begin+duration here. captures/revalidation-20261018/object-creation-v1/
 * sorted-ref-static-v4/ref_sort_key1.json and ref_sort_key2.json prove the
 * secondary-interface range reads; root-reads-v1/reference-default-end-static-v1/
 * referenceDefaultEnd.json in that same revalidation-20261018 directory proves
 * negative raw end requests a computed end. A nonnegative end is explicit;
 * never compare negative raw end directly to the effective getEnd result.
 * Fields serialize as blickAbsoluteBegin/End; distinct from timeOffset+58h.
 * SCOPED LIVE ref-time-range/{live-v1,replay-v1}:42 raw Ref pairs match the
 * sample, including20 negative end defaults. One extra Ref with nonzero
 * offset changes both positive bounds; zero duration rejects unchanged;
 * one undo/redo/undo and native reopen restore every pair and clean model.
 * No negative-end setter, overflow, transient snapshot or stale-pointer proof.
 * Point-in-time readability on GUI does not prove arbitrary object lifetime. */
#define SV_REF_PROBE_FIELD_RANGE_BEGIN 0x68
#define SV_REF_PROBE_FIELD_RANGE_END   0x70
#endif
/* SV_PROBE_REF_RANGES_LAYOUT_END */

/* SV_PROBE_RETAKES_LAYOUT_BEGIN */
#ifdef SV_PROBE_RETAKES
/* Diagnostic-only build131585 raw reader. RV scoped live/replay:
 * retake-core/live-v2 + replay-v2 match every saved Note occurrence's take
 * fields, generated ID1 seed records and three transactions of history.
 * Auxiliary+14 starts from observation, not a serialized oracle. No audio,
 * base0 deletion, arbitrary ID/lifetime or concurrent-access guarantee.
 * No product definition/call ABI. Note_getRetakes_body.json in
 * remaining-catalogue/static-v1 passes typed Note+C8 to the list factory;
 * sv_access.c note_at_main already returns the typed Note RTTI result.
 * retake-core/static-v1/generateTakeCore.json and static-v2/insertTakeCore.json
 * prove the pointer array and independently allocated/copied24B records.
 * static-v3/serializeTakeList.json proves signed ID/active, unsigned seed
 * names/order and liked; auxiliary+14 is not serialized. All full function
 * bytes match the original unpacked build. GUI/readability checks establish
 * only a synchronous point-in-time diagnostic, not concurrent lifetime. */
#define SV_NOTE_PROBE_FIELD_RETAKES       0xC8
#define SV_RETAKES_PROBE_FIELD_COLLECTION 0x38
#define SV_RETAKES_PROBE_FIELD_ACTIVE     0x48
#define SV_RETAKES_PROBE_MAX_COUNT        256
typedef struct {
    uintptr_t data;
    int32_t capacity;
    int32_t count;
} SvProbeRetakesCollection;
typedef struct {
    int32_t id;
    uint8_t liked;
    uint8_t padding[3];
    uint32_t seed_duration;
    uint32_t seed_pitch;
    uint32_t seed_timbre;
    int32_t aux;
} SvProbeRetakeRecord;
#endif
/* SV_PROBE_RETAKES_LAYOUT_END */
/* SV_PROBE_SELECTION_CALLBACKS_LAYOUT_BEGIN */
#ifdef SV_PROBE_SELECTION_CALLBACKS
/* Diagnostic-only build131585. selection-callback/static-v1: register and
 * manager scan/remove functions prove these current-container fields.
 * Arrangement root B86B10 and getSelection B95CB0 prove the owner chain.
 * Read the singleton slot; never call its lazy constructor. Record env/value
 * pointers are identity values only, especially after sv_session_end. */
#define SV_SELECTION_CB_MANAGER_SLOT           0x14191D7E0ULL
#define SV_SELECTION_CB_MANAGER_VTABLE         0x14159C628ULL
#define SV_SELECTION_CB_SELECTION_VTABLE       0x14159D4D8ULL
#define SV_SELECTION_CB_MANAGER_BYTES          168
#define SV_SELECTION_CB_MANAGER_BUCKETS        0x20
#define SV_SELECTION_CB_MANAGER_BUCKET_COUNT   0x2C
#define SV_SELECTION_CB_MANAGER_ENTRY_COUNT    0x30
#define SV_SELECTION_CB_WINDOW_ARRANGEMENT     0x160
#define SV_SELECTION_CB_ARRANGEMENT_SELECTION  0xF8
#define SV_SELECTION_CB_ENV_FINISHED           0x90
#define SV_SELECTION_CB_ARRAY_BYTES            16
#define SV_SELECTION_CB_NODE_BYTES             56
#define SV_SELECTION_CB_RECORD_BYTES           24
#define SV_SELECTION_CB_MAX_BUCKETS            4096
#define SV_SELECTION_CB_MAX_NODES              512
#define SV_SELECTION_CB_MAX_RECORDS            4096
typedef struct {
    uintptr_t data;
    int32_t capacity, count;
} SvProbeSelectionCallbackArray;
typedef struct {
    uintptr_t selection;
    SvProbeSelectionCallbackArray selection_callbacks, clear_callbacks;
    uintptr_t selection_owner, next;
} SvProbeSelectionCallbackNode;
typedef struct {
    uintptr_t tag, value, environment;
} SvProbeSelectionCallbackRecord;
#endif
/* SV_PROBE_SELECTION_CALLBACKS_LAYOUT_END */
/* SV_PROBE_COMPUTED_CACHE_LAYOUT_BEGIN */
#ifdef SV_PROBE_COMPUTED_CACHE
/* Diagnostic-only, build 131585; runtime-unverified until a nonempty read.
 * Complete original-PE/IDA bodies and join producer:
 * captures/revalidation-20261021/native-business-contracts/computed-cache-static-v1.
 * BC7CB0 reads per-note +80/+84 float32, +88 variant-pointer Array,
 * +A8 prerequisite; variant +8 accent/+18 phoneme-pointer Array;
 * phoneme +0/+8 Strings and +18/+20 float64. 73FF50 joins first-variant
 * symbols. Bounds below are diagnostic policies, not host limits. */
#define SV_COMPUTED_CACHE_MAX_NOTES       256
#define SV_COMPUTED_CACHE_MAX_VARIANTS     16
#define SV_COMPUTED_CACHE_MAX_PHONEMES    256
#define SV_COMPUTED_CACHE_MAX_STRING     1024
#define SV_COMPUTED_CACHE_MAX_ARRAY      4096
typedef struct {
    uintptr_t data;
    int32_t capacity, count;
} SvProbeComputedCacheArray;
typedef struct {
    unsigned char prefix[0x80];
    uint32_t rap_tone_bits, rap_intonation_bits;
    SvProbeComputedCacheArray variants;
    unsigned char gap[0x10];
    int32_t prerequisite_state, pitch_state;
} SvProbeComputedCacheNote;
typedef struct {
    uintptr_t unknown0, accent, unknown10;
    SvProbeComputedCacheArray phonemes;
} SvProbeComputedCacheVariant;
typedef struct {
    uintptr_t symbol, language;
    uint64_t unknown10, activity_bits, position_bits;
} SvProbeComputedCachePhoneme;
#endif
/* SV_PROBE_COMPUTED_CACHE_LAYOUT_END */
/* SV_PROBE_BUSINESS_STATE_LAYOUT_BEGIN */
#ifdef SV_PROBE_BUSINESS_STATE
/* Diagnostic-only build131585, native-business-contracts/business-state-static-v1.
 * 703F20/F4A950/F4AD20 prove prefs+50h ValueTree/category/property layout.
 * This reader never calls the lazy accessor or copies/converts a host Var.
 * B945C0 stores int64 loop bounds+80/+88h, minimum705600000blick duration.
 * B852E0 writes env+90h before notifying observer; SDK active state separate. */
#define SV_BUSINESS_ENV_FINISHED                0x90
#define SV_BUSINESS_PREF_TREE                   0x50
#define SV_BUSINESS_TREE_NODE_VTABLE            0x1415C7450ULL
#define SV_BUSINESS_LANGUAGE_DESCRIPTOR         0x1418A9788ULL
#define SV_BUSINESS_LANGUAGE_CATEGORY_LITERAL   0x141360B50ULL
#define SV_BUSINESS_LANGUAGE_KEY_LITERAL        0x141360B38ULL
#define SV_BUSINESS_PLAYBACK_LOOP_END           0x88
#define SV_BUSINESS_MAX_ARRAY                   4096
#define SV_BUSINESS_MAX_STRING                  512
typedef struct {
    uintptr_t data;
    int32_t capacity, count;
} SvProbeBusinessArray;
typedef struct {
    uintptr_t vtable;
    int32_t refs, padding;
    uintptr_t name;
    SvProbeBusinessArray properties, children;
} SvProbeBusinessTreeNode;
typedef struct {
    uintptr_t identifier, tag, value;
} SvProbeBusinessProperty;
#endif
/* SV_PROBE_BUSINESS_STATE_LAYOUT_END */
#endif /* SV_LAYOUT_H */
