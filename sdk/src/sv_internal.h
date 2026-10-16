#ifndef SV_INTERNAL_H
#define SV_INTERNAL_H
/* Internal cross-layer contracts (not public ABI). */
#include "sv_sdk.h"
#include "sv_layout.h"
#include <windows.h>
#ifndef is_valid_ptr
#define is_valid_ptr sv_is_valid_ptr
#endif

/* sv_access.c (L1) */
sv_project_t* sv_get_current_project(void);
sv_playback_t* sv_get_playback_control(void);

/* sv_live.c (L3) shared internals */
sv_group_ref_t* sv_track_get_main_ref(sv_track_t* track);

/* sv_cores.c (L2) */
sv_error_t host_note_mutate_in_group(sv_note_t* note, sv_note_group_t* grp,
                                     void (*mutate_fn)(sv_note_t*, void*), void* arg);
void host_note_mutate_bare(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg);
extern void* g_sessionEnv;
extern int   g_sessionCommitCount;
extern bool  g_sessionActive;
extern bool  g_initialized;
extern sv_project_t*  g_activeProject;
extern sv_editor_t*   g_activeEditor;
extern sv_playback_t* g_activePlayback;

#endif /* SV_INTERNAL_H */
