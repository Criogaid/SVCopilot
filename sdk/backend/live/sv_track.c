/* C Note/Track factories and Track attachment. Host ownership stays on GUI.
 * RV build131585 object-creation-v1: official reference and complete static
 * bytes verified; c-live-v4/c-replay-v1 observes18 actual C calls on an owned
 * sample-copy host, GUI-only native events, ownership disposal/transfer and
 * three undo/redo/undo cycles. NULL/long UTF8, populated library Track and
 * attached/main-target rejections covered. Not general stale-pointer safety,
 * allocation-failure, reentrancy, rendering or all project/clone topologies.
 * No raw model mutation, host allocator call or invented deletion ABI.
 * RV note-collection-setters-v1 extends native owner storage to Notes.
 * INDIRECT LIVE live-v2/live-replay-v1: actual C factory defaults, configured
 * Note attachment/history and detached session_end discard pass. cold-live-v1/
 * live-replay-v2 adds actual NULL-env create/wire/finish/discard. No per-atomic
 * lifetime, general failure/reentrancy or mock Note semantic parity proof. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdlib.h>
#include <string.h>

typedef struct CreatedOwner {
    struct CreatedOwner* next;
    void* raw;
    SvThunkVar wrapper;
} CreatedOwner;
static CreatedOwner* s_created_models;

/* Own one factory result, not a wire handle. Successful attachment transfers
 * Track to Project / Note to Group; end/error/open releases untransferred results.
 * finish deliberately retains these owners together with the native env. */
static sv_error_t created_owner_remove(void* raw) {
    CreatedOwner** slot = &s_created_models;
    while (*slot && (*slot)->raw != raw) slot = &(*slot)->next;
    if (!*slot) return SV_OK;
    CreatedOwner* owner = *slot;
    sv_error_t status = sv_thunk_native_release(&owner->wrapper);
    if (status != SV_OK) return status;
    *slot = owner->next;
    free(owner);
    return SV_OK;
}

sv_error_t host_created_models_clear(void) {
    while (s_created_models) {
        sv_error_t status = created_owner_remove(s_created_models->raw);
        if (status != SV_OK) return status;
    }
    return SV_OK;
}

static void* track_typed(void* raw, uintptr_t type, size_t span) {
    if (!sv_is_host_object(raw, span)) return NULL;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(raw, 0,
                  (void*)SV_TD_NESTED_OBJECT, (void*)type, 0);
    return typed && sv_memory_readable(typed, span) ? typed : NULL;
}

static const SvThunkTableEntry* track_method(const char* name, int count) {
    /* RV factory-arity-v1: admit known inclusive SV.create1..2, still refuse
     * unknown metadata. Actual C Note argc2/defaults/discard passed live-v2;
     * Track owner paths remain covered by offline test_track_creation. */
    for (int i = 0; i < sv_thunk_table_count; i++)
        if (!strcmp(sv_thunk_tables[i].name, name))
            return sv_thunk_arity_known_accepts(&sv_thunk_tables[i], count) ? &sv_thunk_tables[i] : NULL;
    return NULL;
}

static sv_error_t track_invoke(const char* name, const SvThunkVar* self,
                               const SvThunkVar* args, int count, SvThunkVar* out) {
    const SvThunkTableEntry* method = track_method(name, count);
    return method ? sv_thunk_invoke((const void*)method->table, self, args, count, out) : SV_ERR_UNSUPPORTED;
}

static sv_error_t track_release(SvThunkVar* value, sv_error_t status) {
    sv_error_t cleanup = sv_thunk_native_release(value);
    return status == SV_OK ? cleanup : status;
}

static sv_error_t track_session_begin(void) {
    sv_error_t status = sv_session_begin();
    if (status != SV_OK) return status;
    if (!sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_DOCUMENT + sizeof(void*))) return SV_ERR_NOT_READY;
    return *(void**)((char*)g_sessionEnv + SV_ENV_FIELD_DOCUMENT) ? SV_OK : sv_session_wire();
}

static sv_error_t track_session_finish(bool owned, sv_error_t status) {
    if (owned && sv_session_is_active()) {
        sv_error_t finish = sv_session_finish();
        if (status == SV_OK) status = finish;
    }
    return status;
}

static sv_error_t track_factory(const char* type, const SvThunkVar* target, SvThunkVar* out) {
    void* sv = sv_thunk_env_sv_wrapper();
    if (!sv) return SV_ERR_NOT_READY;
    SvThunkVar self = {SV_THUNK_TAG_OBJECT, (uintptr_t)sv};
    SvThunkVar args[2] = {{SV_THUNK_TAG_STRING, (uintptr_t)type}, {SV_THUNK_TAG_VOID, 0}};
    /* BCA680 owns copies of optional argv[1]. A synthetic borrowed wrapper
     * cannot enter that path: copy/cleanup would eventually delete its shell.
     * Pass only an owned real host getter result, kept alive by this caller.
     * RV STATIC factory-static-v1/factory_body; LIVE c-live-v4 detached main
     * case succeeds/disposes. c-live-v2 host exit remains unattributed; its
     * synthetic optional object argument was a separately confirmed defect. */
    if (target) args[1] = *target;
    /* BODY accepts1..2; explicit VOID preserves generated arity2 unchanged. */
    sv_error_t status = track_invoke("SV.create", &self, args, 2, out);
    return status == SV_OK && out->tag != SV_THUNK_TAG_OBJECT ? SV_ERR_INTERNAL : status;
}

static sv_error_t track_main_target(void* track, SvThunkVar* target) {
    /* RV STATIC build131585 c-getters-static-v1/v2: Track.getGroupReference
     * Lua1 -> owned embedded Ref wrapper; getTarget -> owned Group wrapper.
     * Neither is the synthetic borrowed shell passed as getter self. LIVE
     * c-live-v4 covers these through detached add-main-ref. */
    SvThunkVar self = {0}, index, reference = {0};
    sv_error_t status = sv_thunk_wrap_object(&self, track);
    sv_thunk_var_number(&index, 1);
    if (status == SV_OK) status = track_invoke("Track.getGroupReference", &self, &index, 1, &reference);
    if (status == SV_OK && reference.tag != SV_THUNK_TAG_OBJECT) status = SV_ERR_INTERNAL;
    if (status == SV_OK) status = track_invoke("NoteGroupReference.getTarget", &reference, NULL, 0, target);
    if (status == SV_OK && (target->tag != SV_THUNK_TAG_OBJECT ||
        sv_thunk_probe_wrapper((void*)target->value) != sv_track_get_main_group(track))) status = SV_ERR_INTERNAL;
    return track_release(&reference, status);
}

/* RV STATIC note-collection-setters-v1/static-v5: Note and Track factory
 * results share the same native wrapper ownership protocol. Keep detached
 * results across finish, release on transfer/discard, publish after finish.
 * INDIRECT LIVE live-v2/live-replay-v1 verifies Note defaults, configured
 * attachment/history and discard through actual exports. cold-live-v1/
 * live-replay-v2 ends the probe-owned env AFTER its initial snapshots, then
 * directly creates Note without a root getter; observes NULL env -> wired,
 * implicit inactive finish -> NULL on discard, on GUI54176. No atomic trace. */
typedef struct { const char* name; bool note; void* result; } ModelCreate;
static void model_create_main(void* parameter) {
    ModelCreate* call = parameter;
    CreatedOwner* owner = calloc(1, sizeof(*owner));
    if (!owner) return;
    const bool own_session = !sv_session_is_active();
    sv_error_t status = track_session_begin();
    if (status == SV_OK) status = track_factory(call->note ? "Note" : "Track", NULL, &owner->wrapper);
    if (status == SV_OK) {
        owner->raw = track_typed(sv_thunk_probe_wrapper((void*)owner->wrapper.value),
                     call->note ? SV_TD_NOTE : SV_TD_TRACK,
                     call->note ? SV_NOTE_ACCESS_BYTES : SV_TRACK_ACCESS_BYTES);
        if (!owner->raw) status = SV_ERR_INTERNAL;
    }
    if (status == SV_OK && !call->note) {
        SvThunkVar name = {SV_THUNK_TAG_STRING, (uintptr_t)call->name}, result = {0};
        status = track_invoke("Track.setName", &owner->wrapper, &name, 1, &result);
        if (status == SV_OK && result.tag != SV_THUNK_TAG_VOID) status = SV_ERR_INTERNAL;
        status = track_release(&result, status);
    }
    if (status != SV_OK) {
        sv_error_t cleanup = sv_thunk_native_release(&owner->wrapper);
        if (cleanup == SV_OK) free(owner);
        else {
            /* Keep failed cleanup owned and retryable at explicit discard. */
            owner->next = s_created_models;
            s_created_models = owner;
        }
        track_session_finish(own_session, status);
        return;
    }
    owner->next = s_created_models;
    s_created_models = owner;
    void* raw = owner->raw;
    status = track_session_finish(own_session, SV_OK);
    if (status != SV_OK) { created_owner_remove(raw); return; }
    /* Only publish after completion; a reentrant discard may have removed it. */
    for (CreatedOwner* current = s_created_models; current; current = current->next)
        if (current->raw == raw) { call->result = raw; break; }
}

sv_error_t host_created_track_discard(sv_track_t* track) {
    return created_owner_remove(track);
}

sv_error_t host_created_note_discard(sv_note_t* note) {
    return created_owner_remove(note);
}

sv_error_t host_created_note_discard_if_owned(sv_note_t* note) {
    if (!note) return SV_ERR_NULL_PTR;
    for (CreatedOwner* owner = s_created_models; owner; owner = owner->next)
        if (owner->raw == note) return created_owner_remove(note);
    return SV_OK;
}

sv_note_t* sv_note_create(void) {
    ModelCreate call = {.note = true};
    return sv_run_on_main_thread(model_create_main, &call) ? call.result : NULL;
}

sv_track_t* sv_track_create(const char* name) {
    if (!name) name = "";
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, NULL, 0)) return NULL;
    ModelCreate call = {.name = name};
    return sv_run_on_main_thread(model_create_main, &call) ? call.result : NULL;
}

/* Match addTrack's UUID membership check before entering a host script-error
 * branch. Official getters supply the library: no guessed Project container
 * layout or borrowed target pointer equality is used as membership proof.
 * RV STATIC c-getters-static-v1/v2: count BODY BA1140 -> NUMBER; getNoteGroup
 * BODY BA0280 takes Lua-base1 numeric index -> owned OBJECT. UUID lookup is
 * a different branch, not exercised by this consumer. LIVE c-live-v4 verifies
 * missing-main rejection and attachment of a library-populated official Track.
 * RV CURRENT library-parent-current/static and current-library-parent-reuse:
 * whole validation/attachment functions and used constants match that compiled
 * producer; closure tables retain compatible fixed arguments. Main-ref and
 * Project attachment are both signed; this does not revalidate all factories. */
static sv_error_t track_validate_library(void* project, void* track) {
    int count = sv_track_get_num_groups(track);
    if (count < 1) return SV_ERR_NOT_READY;
    if (count == 1) return SV_OK;
    SvThunkVar self = {0}, result = {0};
    sv_error_t status = sv_thunk_wrap_object(&self, project);
    if (status != SV_OK) return status;
    status = track_invoke("Project.getNumNoteGroupsInLibrary", &self, NULL, 0, &result);
    int groups = 0;
    if (status == SV_OK) {
        if (result.tag != SV_THUNK_TAG_NUMBER || sv_thunk_number_value(&result) < 0) status = SV_ERR_INTERNAL;
        else groups = sv_thunk_number_value(&result);
    }
    status = track_release(&result, status);
    if (status != SV_OK) return status;
    for (int i = 1; i < count; i++) {
        void* ref = sv_track_get_group_ref(track, i);
        if (!ref) return SV_ERR_NOT_READY;
        const char* uuid = *(const char**)((char*)ref + SV_REF_FIELD_TARGET_UUID);
        if (!uuid || !sv_memory_readable(uuid, 1)) return SV_ERR_NOT_READY;
        if (!*uuid) return SV_ERR_INVALID_ARG;
        bool found = false;
        for (int j = 0; j < groups && !found; j++) {
            SvThunkVar index;
            sv_thunk_var_number(&index, j + 1); /* Verified Lua index base1. */
            status = track_invoke("Project.getNoteGroup", &self, &index, 1, &result);
            void* group = status == SV_OK && result.tag == SV_THUNK_TAG_OBJECT
                        ? track_typed(sv_thunk_probe_wrapper((void*)result.value), SV_TD_NOTE_GROUP, SV_GROUP_ACCESS_BYTES) : NULL;
            if (status == SV_OK && !group) status = SV_ERR_INTERNAL;
            if (status == SV_OK) {
                const char* candidate = *(const char**)((char*)group + SV_GROUP_FIELD_UUID);
                if (!candidate || !sv_memory_readable(candidate, 1)) status = SV_ERR_NOT_READY;
                else found = !strcmp(uuid, candidate);
            }
            status = track_release(&result, status);
            if (status != SV_OK) return status;
        }
        if (!found) return SV_ERR_OUT_OF_PROJECT;
    }
    return SV_OK;
}

typedef struct { sv_project_t* project; sv_track_t* track; bool main_ref; int index; sv_error_t status; } TrackAttach;
static void track_attach_main(void* parameter) {
    TrackAttach* call = parameter;
    void* track = track_typed(call->track, SV_TD_TRACK, SV_TRACK_ACCESS_BYTES);
    void* project = call->main_ref ? NULL : track_typed(call->project, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
    if (!track || (!call->main_ref && !project)) { call->status = SV_ERR_INVALID_ARG; return; }
    /* Official detached predicate is parent+28h==NULL, independently verified.
     * An attached Track's own main group belongs to Track, never its Project. */
    if (*(void**)((char*)track + SV_NESTED_FIELD_INDEX_PROVIDER)) { call->status = SV_ERR_INVALID_ARG; return; }
    if (*(int32_t*)((char*)track + SV_TRACK_FIELD_UNFINISHED_EDITS)) { call->status = SV_ERR_NOT_READY; return; }
    const bool own_session = !sv_session_is_active();
    call->status = track_session_begin();
    if (call->status == SV_OK && !call->main_ref && project != sv_get_current_project()) call->status = SV_ERR_OUT_OF_PROJECT;
    if (call->status == SV_OK && !call->main_ref) call->status = track_validate_library(project, track);
    SvThunkVar reference = {0}, target = {0}, result = {0};
    void* argument = track;
    const char* name = "Project.addTrack";
    if (call->status == SV_OK && call->main_ref) {
        call->status = track_main_target(track, &target);
        if (call->status == SV_OK) call->status = track_factory("NoteGroupReference", &target, &reference);
        argument = call->status == SV_OK ? sv_thunk_probe_wrapper((void*)reference.value) : NULL;
        if (call->status == SV_OK && !track_typed(argument, SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES)) call->status = SV_ERR_INTERNAL;
        name = "Track.addGroupReference";
    }
    const SvThunkTableEntry* method = track_method(name, 1);
    if (call->status == SV_OK && !method) call->status = SV_ERR_UNSUPPORTED;
    if (call->status == SV_OK && !call->main_ref) call->status = sv_project_new_undo_record(project);
    if (call->status == SV_OK) {
        call->status = sv_thunk_invoke_object_method((void*)method->table, call->main_ref ? track : project, argument, &result);
        if (call->status == SV_OK && (result.tag != SV_THUNK_TAG_NUMBER || sv_thunk_number_value(&result) < 1)) call->status = SV_ERR_INTERNAL;
        if (call->status == SV_OK) call->index = sv_thunk_number_value(&result) - 1;
        if (call->status == SV_OK && !call->main_ref) call->status = created_owner_remove(track);
    }
    call->status = track_release(&result, call->status);
    call->status = track_release(&reference, call->status);
    call->status = track_release(&target, call->status);
    call->status = track_session_finish(own_session, call->status);
}

sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    if (!project || !track) return SV_ERR_NULL_PTR;
    TrackAttach call = {.project = project, .track = track, .index = -1, .status = SV_ERR_NOT_READY};
    return sv_run_on_main_thread(track_attach_main, &call) ? call.status : SV_ERR_NOT_READY;
}

int sv_track_add_main_group_ref(sv_track_t* track) {
    if (!track) return SV_ERR_NULL_PTR;
    TrackAttach call = {.track = track, .main_ref = true, .index = -1, .status = SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(track_attach_main, &call)) return SV_ERR_NOT_READY;
    return call.status == SV_OK ? call.index : call.status;
}

/* RV STATIC build131585 track-removal-v1/static-v1: official BODY B9F060
 * requires one Lua-base1 index and returns VOID. Raw core BEF3E0 cannot
 * tolerate invalid indices. Check all model state in this GUI callback;
 * reuse the Track module's typed/session/invoker and first-error cleanup.
 * LIVE live-v1/verification-live-v1:3 actual C removals (indices0/6/10),
 *5 typed/bounds rejections, official first-track reference and12 C history
 *steps;612 Track/28368 Note snapshots and full pre-reload library agree with
 *file/request oracle. D9B120 notifications precede deleting-dtor flags1.
 * Undo rebuilds main UUID and model; do not reuse deleted raw pointers.
 * Subsequent last-track-live-v1 FAILED in the official Lua reference: GUI
 * AV A853D4/read@441/RDX0, host subsequently absent; no C last-track call.
 * No pending edit/stale/foreign Project, dirty-indicator,
 *FX/database preservation or audio/render completion proof in this batch. */
typedef struct { sv_project_t* project; int index; sv_error_t status; } TrackRemove;

/* RV STATIC build131585 track-removal-v1/fallback-static-v1/v2:
 * generated NoteGroupReference.isInstrumental closure141599DE8 -> invoker
 * B8D300 -> BODY BAEBC0, arity0, typed Ref, byte+51h -> BOOL. Track's
 * embedded main Ref+3F0h therefore supplies the same flag as listener's
 * Track+441h. Use the official getter with a borrowed self, not a new raw
 * offset or a copied owning result. Result cleanup preserves the first error.
 * LIVE boundary-native-live-v2/replay-v1: actual C current removal/rejection
 * uses this getter; source and official flags agree (single vocal and mixed
 * vocal/instrumental). Full invoker/BODY loaded bytes match static evidence.
 * No native-entry hook trace or general arbitrary Ref/pending-state proof. */
static sv_error_t track_instrumental(void* track, bool* instrumental) {
    void* reference = sv_track_get_group_ref(track, 0);
    if (!reference) return SV_ERR_NOT_READY;
    SvThunkVar self = {0}, result = {0};
    sv_error_t status = sv_thunk_wrap_object(&self, reference);
    if (status == SV_OK) status = track_invoke("NoteGroupReference.isInstrumental", &self, NULL, 0, &result);
    if (status == SV_OK && result.tag != SV_THUNK_TAG_BOOL) status = SV_ERR_INTERNAL;
    if (status == SV_OK) *instrumental = result.value != 0;
    return track_release(&result, status);
}

/* RV STATIC last-track-fault-static-v1/documentTrackListener:
 * A80CB6 compares removed Track with document current Track. On equality,
 * A80CE7..D13 selects a remaining noninstrumental Track, otherwise NULL;
 * activateTrack with an existing current slot dereferences newTrack+441h.
 * Reject that fatal state before undo/mutation, including count>1 with only
 * instrumental survivors. Do not fabricate a successful zero-track state or
 * change selection. This explicit NOT_READY differs from the crashing Lua
 * boundary. RV 2026-10-19 track-final-contract/static: official track-header
 * menu C7C100 counts Track+441h==0 entries and enables Delete Track only for
 * an instrumental target or vocal count>1 (and its mode gate). Its callback
 * C7A040 calls this same BEF3E0 core; no replacement Track branch exists.
 * The guard contains the host bug and reflects that structural UI limit;
 * it is not a successful zero-vocal transition. Other UI paths remain unproved.
 * LIVE boundary-native-live-v2/replay-v1: single vocal and vocal+instrumental
 * current removals rejected in implicit/explicit sessions without Track/Ref/
 * Note changes; ordinary C0/6/10 and mixed noncurrent instrumental removal
 * pass, with12 C undo/redo steps.34 steps/68 snapshots/23332 Note comparisons;
 * snapshots run GUI75516, C operations on native worker. No native hooks. */
static sv_error_t track_removal_ready(void* project, void* selected, int index, int count) {
    sv_editor_t* editor = sv_get_main_editor();
    void* current = editor ? sv_editor_get_current_track(editor) : NULL;
    if (!current) return SV_ERR_NOT_READY;
    if (current != selected) return SV_OK;
    for (int i = 0; i < count; i++) {
        if (i == index) continue;
        void* candidate = track_typed(sv_project_get_track(project, i), SV_TD_TRACK, SV_TRACK_ACCESS_BYTES);
        if (!candidate) return SV_ERR_NOT_READY;
        bool instrumental = false;
        sv_error_t status = track_instrumental(candidate, &instrumental);
        if (status != SV_OK) return status;
        if (!instrumental) return SV_OK;
    }
    return SV_ERR_NOT_READY;
}

static void track_remove_main(void* parameter) {
    TrackRemove* call = parameter;
    void* project = track_typed(call->project, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
    if (!project) { call->status = SV_ERR_INVALID_ARG; return; }
    const int count = sv_project_get_track_count(project);
    if (call->index >= count) { call->status = SV_ERR_OUT_OF_RANGE; return; }
    /* A count alone does not prove the selected storage/Track is available. */
    void* selected = track_typed(sv_project_get_track(project, call->index), SV_TD_TRACK, SV_TRACK_ACCESS_BYTES);
    if (!selected) { call->status = SV_ERR_NOT_READY; return; }
    const bool own_session = !sv_session_is_active();
    call->status = track_session_begin();
    if (call->status == SV_OK && project != sv_get_current_project()) call->status = SV_ERR_OUT_OF_PROJECT;
    if (call->status == SV_OK) call->status = track_removal_ready(project, selected, call->index, count);
    SvThunkVar self = {0}, result = {0};
    /* Widen before adding1: INT_MAX must not overflow on the caller thread. */
    const SvThunkVar index = {SV_THUNK_TAG_INT64, (uintptr_t)((int64_t)call->index + 1)};
    if (call->status == SV_OK) call->status = sv_project_new_undo_record(project);
    if (call->status == SV_OK) call->status = sv_thunk_wrap_object(&self, project);
    if (call->status == SV_OK) call->status = track_invoke("Project.removeTrack", &self, &index, 1, &result);
    if (call->status == SV_OK && result.tag != SV_THUNK_TAG_VOID) call->status = SV_ERR_INTERNAL;
    call->status = track_release(&result, call->status);
    call->status = track_session_finish(own_session, call->status);
}

sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    /* Preserve the existing NULL/negative-index error contract. */
    if (!project || track_index < 0) return SV_ERR_INVALID_ARG;
    TrackRemove call = {.project = project, .index = track_index, .status = SV_ERR_NOT_READY};
    return sv_run_on_main_thread(track_remove_main, &call) ? call.status : SV_ERR_NOT_READY;
}
