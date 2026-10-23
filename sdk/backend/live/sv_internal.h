#ifndef SV_INTERNAL_H
#define SV_INTERNAL_H
/* Internal cross-layer contracts (not public ABI). */
#include "sv_sdk.h"
#include "sv_layout.h"
#include <windows.h>
#include <string.h>
#ifndef is_valid_ptr
#define is_valid_ptr sv_is_valid_ptr
#endif

#ifdef __cplusplus
extern "C" {
#endif
/* sv_access.c (L1) */
sv_project_t* sv_get_current_project(void);
sv_playback_t* sv_get_playback_control(void);

/* sv_live.c (L3) shared internals */
sv_group_ref_t* sv_track_get_main_ref(sv_track_t* track);

/* sv_scalar_setters.cpp (L2): C-callable host transaction orchestration. */
/* Private typed name owner; type is Track/NoteGroup RTTI, not a native VA. */
sv_error_t host_set_name(void* object, const char* name, uintptr_t type);
/* GUI typed transport owner; native play/pause, no model undo boundary. */
sv_error_t host_playback_control(sv_playback_t* playback, bool play);
sv_error_t host_set_ref_offset(sv_group_ref_t* ref, int64_t value, bool pitch);
sv_error_t host_bind_database(sv_group_ref_t* ref, const sv_database_desc_t* desc);
sv_error_t host_bind_track_database(sv_track_t* track, const sv_database_desc_t* desc);
sv_error_t host_set_voice_params(sv_group_ref_t* ref, const sv_voice_info_t* voice, uint32_t mask);
sv_error_t host_set_track_voice_params(sv_track_t* track, const sv_voice_info_t* voice, uint32_t mask);
sv_error_t host_remove_automation_point(sv_automation_t* curve, int index);
sv_error_t host_add_note(sv_note_group_t* group, sv_note_t* note);
/* Requires an active session. One transaction for the attached prefix;
 * on failure, added reports actual attachments, including a late SDK error.
 * Caller owns preparation, remaining factory wrappers and session finish. */
sv_error_t host_add_notes(sv_note_group_t* group, sv_note_t* const* notes, int count, int* added);
sv_error_t host_remove_note(sv_note_group_t* group, int index);
/* GUI-only typed receiver/wired env precondition; owns getDefinition result.
 * No session/history changes. The caller supplies the adjusted raw curve. */
sv_error_t host_automation_validate_value(sv_automation_t* curve, double value);

/* sv_thunk.c (L2) — generic host method-closure invoker (ledger §18) */
typedef enum {
    SV_THUNK_VOID = 0, SV_THUNK_NUMBER, SV_THUNK_OBJECT, SV_THUNK_STRING,
    SV_THUNK_ARRAY, SV_THUNK_BOOL, SV_THUNK_NULL, SV_THUNK_UNKNOWN
} SvThunkKind;
/* GUI-only borrowed ARRAY view; keep the native outer owner alive until all
 * elements have been decoded. Shared by Automation and computed pitch reads;
 * no bridge wire-size limit and no child ownership transfer. */
static inline bool sv_thunk_array_view(const SvThunkVar* value, const SvThunkVar** elements, int* count) {
    if (value->tag != SV_THUNK_TAG_ARRAY ||
        !sv_memory_readable((void*)value->value, SV_ARRAY_ACCESS_BYTES)) return false;
    const uintptr_t data = *(const uintptr_t*)(value->value + SV_ARRAY_FIELD_ELEMENTS);
    const int32_t size = *(const int32_t*)(value->value + SV_ARRAY_FIELD_COUNT);
    if (size < 0 || (size && !sv_memory_readable((void*)data, (size_t)size * sizeof(SvThunkVar)))) return false;
    *elements = (const SvThunkVar*)data;
    *count = size;
    return true;
}
sv_error_t host_set_values(void* object, const char* method, uintptr_t type, const SvThunkVar* values, int count);
/* GUI only; returns one owned Identifier String. Release even duplicate keys.
 * Shared by verified fixed voice/FX trees; never exposed by the public ABI. */
uintptr_t sv_thunk_intern_id(const char* name);
/* Flat RPC arguments cannot construct the verified nested FX setter tree. */
static inline bool sv_thunk_flat_args_allowed(const char* method) {
    return strcmp(method, "TrackMixer.setFxParams") != 0;
}
/* GUI owner resolves typed Track->embedded Mixer and rejects pending edits. */
sv_error_t host_set_track_mixer_value(sv_track_t* track, const char* method, const SvThunkVar* value);
sv_error_t host_set_note_value(sv_note_t* note, sv_note_group_t* required_group,
                               const char* method, const SvThunkVar* value);
void sv_thunk_var_number(SvThunkVar* v, int32_t n);
void sv_thunk_var_object(SvThunkVar* v, void* wrapper);
void sv_thunk_var_double(SvThunkVar* v, double d, int slot);
double sv_thunk_double_value(const SvThunkVar* r);
bool sv_thunk_bool_value(const SvThunkVar* r);
SvThunkKind sv_thunk_result_kind(const SvThunkVar* r);
int32_t sv_thunk_number_value(const SvThunkVar* r);
/* GUI-only: borrowed SV namespace backed by an SDK-owned native reference.
 * Finish keeps it alive; discard must clear it before destroying its env. */
void* sv_thunk_env_sv_wrapper(void);
sv_error_t sv_thunk_env_sv_clear(void);
void* sv_thunk_probe_wrapper(void* wrapper);
/* Main-thread boundary: STRING args borrow NUL-terminated UTF-8 C strings,
 * which are copied into native reference-counted Strings for this call.
 * Results retain the host's native representation and ownership. */
sv_error_t sv_thunk_invoke(const void* method_table, const SvThunkVar* self,
                           const SvThunkVar* args, int argc, SvThunkVar* out_result);
/* GUI-only: scalar-only setVoice's audited synchronous, non-retaining input.
 * Own Identifier keys across invocation, borrow the call-local dictionary.
 * No generic dictionary/preset/model input or escaping ownership support. */
sv_error_t sv_thunk_invoke_voice_fields(const void* table,const SvThunkVar* self,
                                       const sv_voice_info_t* voice,uint32_t mask,SvThunkVar* out);
sv_error_t sv_thunk_wrap_object(SvThunkVar* out_var, void* raw);
/* GUI-only, synchronous VOID setter with a single raw-object argument.
 * Caller validates both model types/membership. Uses separate call-local
 * borrowed wrappers, so wrapping the argument cannot overwrite self. */
sv_error_t sv_thunk_invoke_object_setter(const void* method_table, void* self, void* argument);
/* Same call-local borrowed shells; caller owns the returned native value,
 * including recognized partial results on failure. No borrowed shell escapes. */
sv_error_t sv_thunk_invoke_object_method(const void* method_table, void* self, void* argument, SvThunkVar* out);
/* GUI-only C detached Note/Track owners; discard releases these before env.
 * Transfer to a host container must complete before releasing that owner. */
sv_error_t host_created_models_clear(void);
sv_error_t host_created_track_discard(sv_track_t* track);
sv_error_t host_created_note_discard(sv_note_t* note);
/* GUI-only: release this factory wrapper if still retained. Attachment may
 * already have transferred it; this never removes the model from its group. */
sv_error_t host_created_note_discard_if_owned(sv_note_t* note);
/* Native Var ownership, GUI thread only. copy initializes an unowned output;
 * release consumes one owned native value and clears it (zero is harmless).
 * Never pass borrowed STRING args or synthetic wrappers. Unknown tags reject
 * without calling through their tables. Source ownership survives a copy. */
sv_error_t sv_thunk_native_copy(SvThunkVar* out, const SvThunkVar* source);
sv_error_t sv_thunk_native_release(SvThunkVar* owned);
/* GUI-only native pure value owners. Insertion retains/copies a child, and
 * release recursively destroys the tree. They are not synthetic model shells. */
sv_error_t sv_thunk_value_container(SvThunkVar* out,bool array);
sv_error_t sv_thunk_value_insert(SvThunkVar* container,const char* key,const SvThunkVar* child);
sv_error_t sv_thunk_value_string(SvThunkVar* out,const char* text);
/* GUI only, private fixed bridge callback lifecycle expressions, never a
 * public arbitrary-source RPC. Returns an owned native value. */
sv_error_t host_eval_value_gui(const char* source,SvThunkVar* out);
uint64_t sv_session_callback_epoch(void);
const char* host_session_script_error(void);
extern void* g_sessionEnv;
extern int   g_sessionCommitCount;
extern bool  g_sessionActive;
extern sv_project_t*  g_activeProject;
extern sv_editor_t*   g_activeEditor;
extern sv_playback_t* g_activePlayback;

#ifdef __cplusplus
}
#endif

#endif /* SV_INTERNAL_H */
