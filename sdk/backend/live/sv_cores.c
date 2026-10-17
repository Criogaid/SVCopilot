/* Layer 2 - host native core invocation & session model */
#include "sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

/* ============================================================================
 * Internal State and Singletons
 * ============================================================================ */
bool g_initialized = false;
sv_project_t*  g_activeProject = NULL;
sv_editor_t*   g_activeEditor = NULL;
sv_playback_t* g_activePlayback = NULL;

typedef struct {
    void* object;
    const char* name;
    uintptr_t core;
    sv_error_t status;
} HostNameContext;

static void host_set_name_main(void* param) {
    HostNameContext* context = param;
    sv_project_t* project = sv_get_current_project();
    if (project) {
        context->status = sv_project_new_undo_record(project);
        if (context->status != SV_OK) return;
    }
    uintptr_t temporary;
    ((void (*)(uintptr_t*, const char*))SV_VA_JUCE_STRING_FROM_UTF8)(&temporary, context->name);
    /* Both cores consume the by-value String, including its release; no second release. */
    ((void (*)(void*, uintptr_t*, uint8_t))context->core)(context->object, &temporary, 1);
    context->status = SV_OK;
}

sv_error_t host_set_name(void* object, const char* name, uintptr_t core) {
    if (!object || !is_valid_ptr(object)) return SV_ERR_NULL_PTR;
    if (!name) name = "";
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, NULL, 0))
        return SV_ERR_INVALID_ARG;
    HostNameContext context = {object, name, core, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(host_set_name_main, &context)) return SV_ERR_NOT_READY;
    return context.status;
}

/* Session-model state (forward-declared: object resolution below lazily wires the env). */

sv_error_t sv_init(void) {
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((void*)SV_VA_PLAYBACK_PLAY, &mbi, sizeof(mbi))) {
        if (mbi.State == MEM_COMMIT && (mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE))) {
            uint8_t firstByte = *(uint8_t*)SV_VA_PLAYBACK_PLAY;
            if (firstByte != 0x00 && firstByte != 0xCC) {
                g_initialized = true;
                return SV_OK;
            }
        }
    }
    g_initialized = true;
    return SV_OK;
}

sv_editor_t* sv_get_main_editor(void) {
    typedef void* (*fn_getActiveWindow_t)(void);
    void* win = ((fn_getActiveWindow_t)SV_VA_GET_ACTIVE_WINDOW)();
    if (win && is_valid_ptr(win)) {
        void* ed = *(void**)((uintptr_t)win + SV_WIN_FIELD_MAIN_EDITOR);
        if (ed && is_valid_ptr(ed)) {
            g_activeEditor = (sv_editor_t*)ed;
            return g_activeEditor;
        }
    }
    return g_activeEditor;
}

/* ============================================================================
 * Project & History Implementation
 * ============================================================================ */
#define SV_PROJ_FIELD_TRACK_ARRAY 0xC0
#define SV_PROJ_FIELD_TRACK_COUNT 0xCC
#define SV_PROJ_FIELD_FILE_NAME   0x178
#define SV_VA_EMPTY_STRING_SINGLETON 0x1418ad780ULL

const char* sv_project_get_file_name(sv_project_t* project) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return "";
    uintptr_t s = *(uintptr_t*)((uintptr_t)project + SV_PROJ_FIELD_FILE_NAME);
    if (!s || s == SV_VA_EMPTY_STRING_SINGLETON || !is_valid_ptr((void*)s)) return "";
    /* juce-style string: chars either inline at the object or behind a heap ptr */
    const char* direct = (const char*)s;
    if (direct[0] >= 0x20 && direct[0] < 0x7f) return direct;
    uintptr_t inner = *(uintptr_t*)s;
    if (inner && is_valid_ptr((void*)inner)) {
        const char* indirect = (const char*)inner;
        if (indirect[0] >= 0x20 && indirect[0] < 0x7f) return indirect;
    }
    return "";
}

int64_t sv_project_get_duration(sv_project_t* project) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return 0;
    return *(int64_t*)((uintptr_t)project + 0x40);
}

/* Verified live (fresh host, getNumTracks C entry 0x140ba0f10):
 *   trackCount = int32 [project+0xCC]; trackPtrs = [[project+0xC0] + i*8]
 *   fileName   = String* [project+0x178] (0x1418ad780 = empty-string singleton) */

int sv_project_get_track_count(sv_project_t* project) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return 0;
    int n = *(int*)((uintptr_t)project + SV_PROJ_FIELD_TRACK_COUNT);
    if (n < 0 || n > 4096) return 0;
    return n;
}

sv_track_t* sv_project_get_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return NULL;
    if (track_index >= sv_project_get_track_count(project)) return NULL;
    uintptr_t arr = *(uintptr_t*)((uintptr_t)project + SV_PROJ_FIELD_TRACK_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_track_t* t = ((sv_track_t**)arr)[track_index];
    return (t && is_valid_ptr(t)) ? t : NULL;
}

sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    (void)project; (void)track;
    /* Lua thunk 0x140b9f300 builds a host command object (juce String "addTrack" + closure
     * payload) then dispatches virtually; not callable with plain ABI. */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140b9f060: (project, idx, undoFlag) */
    typedef void (*fn_Proj_removeTrack_t)(void* pProj, int idx, uint8_t undo);
    ((fn_Proj_removeTrack_t)SV_VA_PROJ_REMOVE_TRACK_NATIVE)(project, track_index, 1);
    return SV_OK;
}

/* Session bookkeeping globals (commit counter is the single native commit signal) */
void* g_sessionEnv = NULL;
int   g_sessionCommitCount = 0;
bool  g_sessionActive = false;

sv_error_t sv_project_new_undo_record(sv_project_t* project) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    void** vtable = *(void***)project;
    if (vtable && is_valid_ptr(vtable) && vtable[8] && is_valid_ptr(vtable[8])) {
        typedef void (*fn_newUndoRecord_t)(void* pThis);
        ((fn_newUndoRecord_t)vtable[8])(project);
        /* Native commit point: every undo-record bracket counts as one commit.
         * (The old Lua-env session.finish route crashes the host -- poisoned path.) */
        g_sessionCommitCount++;
        return SV_OK;
    }
    return SV_OK;
}

/* project+0x38 is a juce::UndoManager*; undo()/redo() take it directly and return bool in al. */
static bool undo_manager_step(sv_project_t* project, uintptr_t fn_va) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return false;
    void* undoMgr = *(void**)((uintptr_t)project + SV_PROJECT_FIELD_UNDO_MANAGER);
    if (!undoMgr || !is_valid_ptr(undoMgr)) return false;
    typedef bool (*fn_step_t)(void* mgr);
    bool ok = ((fn_step_t)fn_va)(undoMgr);
    if (ok) sv_session_finish();
    return ok;
}

bool sv_project_undo(sv_project_t* project) { return undo_manager_step(project, SV_VA_UNDO_MANAGER_UNDO); }

bool sv_project_redo(sv_project_t* project) { return undo_manager_step(project, SV_VA_UNDO_MANAGER_REDO); }

/* ============================================================================
 * Native "create group reference" pipeline (2026-10-16, ledger S15).
 * Official creation sequence extracted from Register_ObjectFactory's
 * "NoteGroupReference" factory (0x140BCAB97..0x140BCABB3, instruction level):
 *   ngr = operator_new(0x218); NGR::NGR(ngr, targetGroup, 0)   [0x140C11930]
 * Track append core extracted from Track::addGroupReference thunk (0x140BA88D0):
 *   off = sub_140C11F40(track, &ngr, 0, undoable=1); newIndex = refCount + off
 * ==========================================================================*/

#define SV_VA_HOST_OPERATOR_NEW   0x1409e5710ULL  /* host operator new(size) */
#define SV_VA_NGR_CTOR          0x140C11930ULL   /* NGR::NGR(this, NoteGroup* target, int 0) */
#define SV_VA_TRACK_ADD_REF     0x140C11F40ULL   /* (track, &ngr, pos, undoable) -> index offset */
#define SV_NGR_SIZE             0x218

int sv_track_add_main_group_ref(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return -1;
    sv_note_group_t* grp = sv_track_get_main_group(track);
    if (!grp) return -2;

    void* (*fnNew)(size_t) = (void* (*)(size_t))SV_VA_HOST_OPERATOR_NEW;
    void* ngr = fnNew(SV_NGR_SIZE);
    if (!ngr || !is_valid_ptr(ngr)) return -3;
    ((void (*)(void*, void*, int))SV_VA_NGR_CTOR)(ngr, grp, 0);

    void* holder = ngr;                      /* core takes &ngr (holder slot) */
    int off = (int)((int (*)(void*, void*, int, uint8_t))SV_VA_TRACK_ADD_REF)(track, &holder, 0, 1);
    return sv_track_get_num_groups(track) + off;   /* thunk computes count + offset */
}

sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out_voice) {
    if (!track || !out_voice || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    sv_group_ref_t* r0 = sv_track_get_main_ref(track);
    if (!r0) return SV_ERR_NOT_READY;
    return sv_group_ref_get_voice(r0, out_voice);
}

sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice) {
    return sv_track_set_voice_fields(track, in_voice, SV_VOICE_F_ALL);
}

sv_error_t sv_track_set_voice_fields(sv_track_t* track, const sv_voice_info_t* in_voice, uint32_t mask) {
    if (!track || !in_voice || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    sv_group_ref_t* r0 = sv_track_get_main_ref(track);
    if (!r0) return SV_ERR_NOT_READY;
    return sv_group_ref_set_voice_fields(r0, in_voice, mask);
}

/* ============================================================================
 * Script Session Model (host script lifecycle parity, engine-free)
 *
 * The host runs every Lua script inside a transient IScriptEnvironment object
 * (ctor 0x140b85860, vtable 0x1415974a0, size 0xB8). The ctor registers the
 * full script API surface and builds the scripting context at env+0x80.
 * vtable slot 9 begins a session (clears the dirty flag at env+0x90 and drains
 * pending script events); slot 15 commits it (sets the dirty flag and invokes
 * observer->vt[1](observer, env) at env+0x78, which is what repaints the UI
 * when a script calls SV:finish()). We drive the same slots directly.
 * ============================================================================ */
#define SV_VA_LUA_ENV_CTOR        0x140b85860ULL
#define SV_LUA_ENV_SIZE           0xB8
/* env vtable slot 9 (+0x48) is runScriptSource(env, &sourcePtr) for the Lua engine
 * (compiles and executes a chunk via 0x140e2ad60), NOT a session begin; never call it. */
#define SV_ENV_SLOT_FINISH        15    /* +0x78: commit (dirty=1 + observer notify) */

typedef void* (*sv_host_new_fn)(size_t size);
typedef void  (*sv_env_vt_fn)(void* env);

/* SV_ENV_FIELD_DOCUMENT / SV_DOC_FIELD_PROJECT: single definition in sv_layout.h */


/* Minimal observer: the host calls vt[1](observer, env) on commit and
 * vt[0](observer, 1) on release. We only count commits; the host-side UI
 * refresh rides on the host's own repaint triggered by the same notification. */
static void sv_observer_release(void* self, int flags) { (void)self; (void)flags; }
static void sv_observer_on_finish(void* self, void* env) {
    (void)self; (void)env;
    g_sessionCommitCount++;
}
static void* s_svObserverVtable[2] = { (void*)sv_observer_release, (void*)sv_observer_on_finish };
static struct { void* vt[2]; } s_svObserver = { { (void*)s_svObserverVtable, NULL } };

bool sv_session_is_active(void) { return g_sessionActive; }
int  sv_session_commit_count(void) { return g_sessionCommitCount; }

void* sv_session_env(void) { return g_sessionEnv; }

/* Verified live: the document slot tree exists from host startup.
 * chain: hdr = [0x14191CB80]; node = [hdr+8]; doc = [node+0x28]. */
#define SV_VA_DOC_TREE_ROOT       0x14191CB80ULL
#define SV_DOC_NODE_VALUE_OFF      0x28

static void* sv_resolve_document_from_tree(void) {
    uintptr_t hdr = *(uintptr_t*)SV_VA_DOC_TREE_ROOT;
    if (!hdr || !is_valid_ptr((void*)hdr)) return NULL;
    uintptr_t node = *(uintptr_t*)(hdr + 8);
    if (!node || !is_valid_ptr((void*)node)) return NULL;
    uintptr_t doc = *(uintptr_t*)(node + SV_DOC_NODE_VALUE_OFF);
    return (doc && is_valid_ptr((void*)doc)) ? (void*)doc : NULL;
}

void* sv_session_document(void) {
    if (g_sessionEnv && is_valid_ptr(g_sessionEnv)) {
        void* doc = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT);
        if (doc && is_valid_ptr(doc)) return doc;
    }
    return sv_resolve_document_from_tree();
}

/* Fill env+8 from the verified document tree — mirrors what the env base ctor
 * does (slot lookup). Never calls the engine wire-up 0x140bd0cd0 on a self-made
 * env: it half-registers script context state and crashes the host later. */
sv_error_t sv_session_wire(void) {
    if (!g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    void* doc = sv_resolve_document_from_tree();
    if (!doc) return SV_ERR_NOT_READY;
    *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT) = doc;
    return SV_OK;
}

sv_error_t sv_session_begin(void) {
    if (g_sessionActive) return SV_OK;             /* nested begin: keep current bracket */
    if (!g_sessionEnv) {
        sv_host_new_fn fnNew = (sv_host_new_fn)SV_VA_HOST_OPERATOR_NEW;
        void* env = fnNew(SV_LUA_ENV_SIZE);
        if (!env || !is_valid_ptr(env)) return SV_ERR_INTERNAL;
        sv_env_vt_fn fnCtor = (sv_env_vt_fn)SV_VA_LUA_ENV_CTOR;
        fnCtor(env);
        if (*(uintptr_t*)env != 0x1415974a0ULL) {   /* Lua env vtable signature check */
            return SV_ERR_INTERNAL;
        }
        *(void**)((uintptr_t)env + 0x78) = &s_svObserver;   /* install commit observer */
        g_sessionEnv = env;
    }
    g_sessionActive = true;
    return SV_OK;
}

sv_error_t sv_session_finish(void) {
    if (!g_sessionActive || !g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    void** vt = *(void***)g_sessionEnv;
    sv_env_vt_fn fnFinish = (sv_env_vt_fn)vt[SV_ENV_SLOT_FINISH];
    fnFinish(g_sessionEnv);
    g_sessionActive = false;
    return SV_OK;
}

sv_error_t sv_session_end(void) {
    sv_error_t err = g_sessionActive ? sv_session_finish() : SV_OK;
    if (g_sessionEnv) {
        void** vt = *(void***)g_sessionEnv;
        ((void (*)(void*, int))vt[0])(g_sessionEnv, 1);   /* host release (dtor slot) */
        g_sessionEnv = NULL;
    }
    g_sessionActive = false;
    return err;
}

/* ============================================================================
 * Engine-Native Script Evaluation (session.eval)
 *
 * env+0x80 IS the live lua_State (tt=8/LUA_TTHREAD, top/stack/l_G verified in
 * a running host). vtable slot 9 is runScriptSource(env, char** src, int* out):
 * it compiles and executes source in that state with the full registered API
 * surface and the engine's own validation. Scripts write results to
 * %LOCALAPPDATA%\SVCopilot\runtime\eval-out.json by convention.
 * ============================================================================ */
#define SV_ENV_SLOT_RUN_SOURCE  9      /* +0x48: runScriptSource(env, char** src, int* out) */

sv_error_t sv_session_eval(const char* source) {
    if (!source || !source[0]) return SV_ERR_INVALID_ARG;
    if (!g_sessionEnv) sv_session_begin();
    if (!g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    if (!sv_session_document()) {
        sv_session_wire();
        if (!sv_session_document()) return SV_ERR_NOT_READY;
    }
    static char evalSource[16384];
    snprintf(evalSource, sizeof(evalSource), "%s", source);
    const char* srcPtr = evalSource;
    int runStatus = 0;
    void** vt = *(void***)g_sessionEnv;
    ((void (*)(void*, const char**, int*))vt[SV_ENV_SLOT_RUN_SOURCE])(g_sessionEnv, &srcPtr, &runStatus);
    return runStatus == 0 ? SV_OK : SV_ERR_INTERNAL;
}

/* ---- note mutation pipeline (host-exact, ledger SS14) ---- */

sv_error_t host_note_mutate_in_group(sv_note_t* note, sv_note_group_t* grp,
                                            void (*mutate_fn)(sv_note_t*, void*), void* arg) {
    if (!note || !is_valid_ptr(note) || !grp || !is_valid_ptr(grp)) return SV_ERR_NULL_PTR;
    if (*(int32_t*)((uintptr_t)grp + 704) != 0) return SV_ERR_NOT_READY;  /* unfinished edits (group+0x2C0) */

    /* Index source: linear search of the group's note array (group+0x88).
     * The provider object at note+0x28 (vt[4](provider,note), the host's own
     * path) returns STALE indices after repeated mutations -- observed writing
     * index 1 when note 0 was addressed and swapping arr[0] between two note
     * buffers (B-layer regression). Array search is authoritative. */
    int idx = -1;
    {
        uintptr_t* arr = *(uintptr_t**)((uintptr_t)grp + 0x88);
        int cnt = *(int32_t*)((uintptr_t)grp + 0x94);
        if (arr && is_valid_ptr((void*)arr) && cnt > 0 && cnt < 100000) {
            for (int i = 0; i < cnt; i++) {
                if (arr[i] == (uintptr_t)note) { idx = i; break; }
            }
        }
    }
    typedef void (*fn_prepare_t)(void* grp, int idx);
    typedef void (*fn_dirty_t)(void* nt);
    typedef void (*fn_commit_t)(void* grp, int idx, int a3, uint8_t a4);
    ((fn_prepare_t)SV_VA_NOTE_UNDO_PREPARE)(grp, idx);
    mutate_fn(note, arg);
    ((fn_dirty_t)SV_VA_NOTE_MARK_DIRTY)(note);
    ((fn_commit_t)SV_VA_NOTE_UNDO_COMMIT)(grp, idx, -1, 1);
    return SV_OK;
}



void host_note_mutate_bare(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg) {
    mutate_fn(note, arg);
    typedef void (*fn_dirty_t)(void* nt);
    ((fn_dirty_t)SV_VA_NOTE_MARK_DIRTY)(note);
}












