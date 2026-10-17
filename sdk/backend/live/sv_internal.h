#ifndef SV_INTERNAL_H
#define SV_INTERNAL_H
/* Internal cross-layer contracts (not public ABI). */
#include "sv_sdk.h"
#include "sv_layout.h"
#include <windows.h>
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

/* sv_cores.c (L2) */
sv_error_t host_set_name(void* object, const char* name, uintptr_t core);
sv_error_t host_note_mutate_in_group(sv_note_t* note, sv_note_group_t* grp,
                                     void (*mutate_fn)(sv_note_t*, void*), void* arg);
void host_note_mutate_bare(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg);

/* sv_scalar_setters.cpp (L2): C-callable host transaction orchestration. */
sv_error_t host_set_ref_offset(sv_group_ref_t* ref, int64_t value, bool pitch);
sv_error_t host_bind_database(sv_group_ref_t* ref, const sv_database_desc_t* desc);
sv_error_t host_set_voice_params(sv_group_ref_t* ref, const sv_voice_info_t* voice, uint32_t mask);

/* sv_thunk.c (L2) — generic host method-closure invoker (ledger §18) */
typedef struct { uintptr_t tag; uintptr_t value; } SvThunkVar;
typedef enum {
    SV_THUNK_VOID = 0, SV_THUNK_NUMBER, SV_THUNK_OBJECT, SV_THUNK_STRING,
    SV_THUNK_ARRAY, SV_THUNK_BOOL, SV_THUNK_UNKNOWN
} SvThunkKind;
sv_error_t host_set_value(void* object, const char* method, uintptr_t type, SvThunkVar value);
void sv_thunk_var_number(SvThunkVar* v, int32_t n);
void sv_thunk_var_object(SvThunkVar* v, void* wrapper);
void sv_thunk_var_double(SvThunkVar* v, double d, int slot);
double sv_thunk_double_value(const SvThunkVar* r);
bool sv_thunk_bool_value(const SvThunkVar* r);
SvThunkKind sv_thunk_result_kind(const SvThunkVar* r);
int32_t sv_thunk_number_value(const SvThunkVar* r);
void* sv_thunk_env_sv_wrapper(void);
/* Main-thread boundary: STRING args borrow NUL-terminated UTF-8 C strings,
 * which are copied into native reference-counted Strings for this call.
 * Results retain the host's native representation and ownership. */
sv_error_t sv_thunk_invoke(const void* method_table, const SvThunkVar* self,
                           const SvThunkVar* args, int argc, SvThunkVar* out_result);
sv_error_t sv_thunk_wrap_object(SvThunkVar* out_var, void* raw);
extern void* g_sessionEnv;
extern int   g_sessionCommitCount;
extern bool  g_sessionActive;
extern bool  g_initialized;
extern sv_project_t*  g_activeProject;
extern sv_editor_t*   g_activeEditor;
extern sv_playback_t* g_activePlayback;

#ifdef __cplusplus
}
#endif

#endif /* SV_INTERNAL_H */
