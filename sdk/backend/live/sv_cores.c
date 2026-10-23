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
static volatile LONG s_initialized;
sv_project_t*  g_activeProject = NULL;
sv_editor_t*   g_activeEditor = NULL;
sv_playback_t* g_activePlayback = NULL;

/* Session-model state (forward-declared: object resolution below lazily wires the env). */

sv_error_t sv_init(void) {
    if (InterlockedCompareExchange(&s_initialized, 0, 0)) return SV_OK;
    if ((uintptr_t)GetModuleHandleW(NULL) != SV_HOST_IMAGE_BASE) return SV_ERR_UNSUPPORTED;
    const unsigned char* code = (const unsigned char*)SV_VA_PLAYBACK_PLAY;
    MEMORY_BASIC_INFORMATION mbi;
    if (!sv_memory_readable(code, SV_HOST_INIT_CODE_BYTES) || !sv_memory_executable(code) ||
        VirtualQuery(code, &mbi, sizeof(mbi)) != sizeof(mbi)) return SV_ERR_NOT_READY;
    if (mbi.Type != MEM_IMAGE || (uintptr_t)mbi.AllocationBase != SV_HOST_IMAGE_BASE)
        return SV_ERR_UNSUPPORTED;
    /* The packed startup image can be committed before its code is unpacked.
     * Compare a whole verified body, without calling it or touching a model.
     * FNV is a startup fingerprint, not authentication or proof of all ABIs. */
    uint64_t fingerprint = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < SV_HOST_INIT_CODE_BYTES; ++i)
        fingerprint = (fingerprint ^ code[i]) * UINT64_C(1099511628211);
    if (fingerprint != SV_HOST_INIT_CODE_FNV1A64) return SV_ERR_NOT_READY;
    InterlockedExchange(&s_initialized, 1);
    return SV_OK;
}

static void ready_main(void* parameter) { *(bool*)parameter = true; }

bool sv_is_ready(void) {
    if (!InterlockedCompareExchange(&s_initialized, 0, 0)) return false;
    bool completed = false;
    return sv_run_on_main_thread(ready_main, &completed) && completed;
}

/* Root/editor and Project read snapshots belong to sv_access.c. */

/* ============================================================================
 * Project & History Implementation
 * ============================================================================ */
/* SV_PROJECT_FIELD_* and SV_VA_EMPTY_STRING_SINGLETON come from sv_layout.h */

/* Verified live (fresh host, getNumTracks C entry 0x140ba0f10):
 *   trackCount = int32 [project+0xCC]; trackPtrs = [[project+0xC0] + i*8]
 *   fileName   = String* [project+0x178] (0x1418ad780 = empty-string singleton) */

/* Track count is a GUI/type-checked read owned by sv_access.c. */

/* Project->Track navigation is owned by sv_access.c with its GUI/type boundary. */

/* Track factory/attachment and its detached owners belong to sv_track.c. */

/* RV track-removal-v1: the unsafe caller-thread raw removal was removed.
 * Checked GUI/session/official-closure deletion belongs to sv_track.c. */

/* SDK session bookkeeping; counter is not a native notification proof. */
void* g_sessionEnv = NULL;
int   g_sessionCommitCount = 0;
bool  g_sessionActive = false;

/* Project history ABI: all model resolution and native calls stay on GUI.
 * RV STATIC notification-chain-v1/static-v1: newUndo only sets the next-action
 * boundary; actual notifications are inside native action perform/undo. */
typedef enum { HISTORY_NEW_RECORD, HISTORY_UNDO, HISTORY_REDO } HistoryOperation;
typedef struct { sv_project_t* project; HistoryOperation operation; sv_error_t status; bool applied; } HistoryCall;

static void history_main(void* parameter) {
    HistoryCall* call = parameter;
    if (!sv_is_host_object(call->project, SV_PROJECT_ACCESS_BYTES)) { call->status = SV_ERR_INVALID_ARG; return; }
    void* project = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(call->project, 0,
                    (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_PROJECT, 0);
    if (!project || !sv_memory_readable(project, SV_PROJECT_ACCESS_BYTES)) { call->status = SV_ERR_INVALID_ARG; return; }
    void* manager = *(void**)((uintptr_t)project + SV_PROJECT_FIELD_UNDO_MANAGER);
    if (!manager || !sv_memory_readable(manager, SV_UNDO_MANAGER_ACCESS_BYTES)) return;
    if (call->operation == HISTORY_NEW_RECORD) {
        void** vt = *(void***)project;
        if (!sv_memory_readable(vt, (SV_PROJECT_SLOT_NEW_UNDO_RECORD+1)*sizeof(void*)) ||
            !sv_memory_readable(vt[SV_PROJECT_SLOT_NEW_UNDO_RECORD], 1)) return;
        ((SvHostProjectUndoBoundaryFn)vt[SV_PROJECT_SLOT_NEW_UNDO_RECORD])(project);
        /* Preserve historical SDK bookkeeping, separate from model changes. */
        g_sessionCommitCount++;
    } else {
        SvHostUndoManagerStepFn step = (SvHostUndoManagerStepFn)(call->operation == HISTORY_UNDO
                                      ? SV_VA_UNDO_MANAGER_UNDO : SV_VA_UNDO_MANAGER_REDO);
        call->applied = step(manager);
        /* Preserve native bool; actual model effects require readback. Finishing
         * an active SDK session is separate, not a notification substitute.
         * RV LIVE notification-chain-v1/history-worker-v2: worker calls/native
         * Project cast/manager/boundary and -1/+1/-1 cursor on GUI40392; empty
         * native false and active-only finish verified for one onset history. */
        if (call->applied && sv_session_is_active()) sv_session_finish();
    }
    call->status = SV_OK;
}

sv_error_t sv_project_new_undo_record(sv_project_t* project) {
    if (!project) return SV_ERR_NULL_PTR;
    HistoryCall call = {.project=project, .operation=HISTORY_NEW_RECORD, .status=SV_ERR_NOT_READY};
    return sv_run_on_main_thread(history_main, &call) ? call.status : SV_ERR_NOT_READY;
}
static bool history_step(sv_project_t* project, HistoryOperation operation) {
    if (!project) return false;
    HistoryCall call = {.project=project, .operation=operation, .status=SV_ERR_NOT_READY};
    return sv_run_on_main_thread(history_main, &call) && call.status == SV_OK && call.applied;
}
bool sv_project_undo(sv_project_t* project) { return history_step(project, HISTORY_UNDO); }
bool sv_project_redo(sv_project_t* project) { return history_step(project, HISTORY_REDO); }
/* End Project history ABI. */

/* The disproved raw add-main-ref allocation/count+index path was removed.
 * sv_track.c uses the validated official factory/method and typed rejection. */

/* Voice/database reads share the single typed GUI snapshot in sv_voice.c. */

sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice) {
    return sv_track_set_voice_fields(track, in_voice, SV_VOICE_F_ALL);
}

sv_error_t sv_track_set_voice_fields(sv_track_t* track, const sv_voice_info_t* in_voice, uint32_t mask) {
    return host_set_track_voice_params(track,in_voice,mask);
}

/* Script session ABI lives in sv_layout.h. The source-execution slot is not
 * a session-begin method; session.eval remains disabled at the RPC boundary. */

/* SV_ENV_FIELD_DOCUMENT / SV_DOC_FIELD_PROJECT: single definition in sv_layout.h */


/* RV STATIC build131585 session-foundation-v1/static-v1/baseCtor initializes
 * env+78h to NULL; the Lua skill's uninitialized-observer claim is disproved.
 * Observer is borrowed from its runner: Lua/base dtors do not release it;
 * dependencies-static-v1/baseDtor and completion-static-v1 show the official
 * finish schedules env disposal, not a universal UI repaint. This SDK callback
 * counts only; complete error callbacks record C failure without a modal UI.
 * The five observed callback signatures are centralized in sv_layout.h. */
static sv_error_t s_eval_status = SV_OK;
static char s_eval_message[256];
const char* host_session_script_error(void) { return s_eval_status==SV_OK?NULL:s_eval_message; }
/* Observer String pointers are borrowed for this synchronous callback. Keep
 * an owned, bounded UTF-8 diagnostic before the native temporary is released. */
static void session_error_message(const uintptr_t* message) {
    s_eval_message[0]=0;
    if(!message||!*message)return;
    const char* text=(const char*)*message;size_t n=strnlen(text,sizeof(s_eval_message)-1);
    while(n&&!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,text,(int)n,NULL,0))n--;
    memcpy(s_eval_message,text,n);s_eval_message[n]=0;
}
/* Finish/disposal identity is separate from the legacy commit count, which
 * also increments for C newUndoRecord without ending the caller's session. */
static uint64_t s_callback_epoch;
uint64_t sv_session_callback_epoch(void) { return s_callback_epoch; }
static void sv_observer_release(void* self, uint32_t flags) { (void)self; (void)flags; }
static void sv_observer_on_finish(void* self, void* env) {
    (void)self; (void)env;
    g_sessionCommitCount++;
    s_callback_epoch++;
    g_sessionActive = false;
}
static void sv_observer_runtime_error(void* self, void* env, const uintptr_t* message, const void* location) {
    (void)self; (void)env; (void)location;session_error_message(message);s_eval_status = SV_ERR_INTERNAL;
}
static void sv_observer_compile_error(void* self, void* env, const uintptr_t* message) {
    (void)self; (void)env;session_error_message(message);s_eval_status = SV_ERR_INTERNAL;
}
static void sv_observer_invocation_error(void* self, void* env, const void* error, const void* location) {
    (void)self; (void)env; (void)error; (void)location;
    snprintf(s_eval_message,sizeof(s_eval_message),"native method invocation error");s_eval_status = SV_ERR_INTERNAL;
}
static const SvHostScriptObserverVtable s_svObserverVtable = {
    sv_observer_release, sv_observer_on_finish, sv_observer_runtime_error,
    sv_observer_compile_error, sv_observer_invocation_error
};
static struct { const SvHostScriptObserverVtable* vtable; void* reserved; } s_svObserver = { &s_svObserverVtable, NULL };

bool sv_session_is_active(void) { return g_sessionActive; }
int  sv_session_commit_count(void) { return g_sessionCommitCount; }

void* sv_session_env(void) { return g_sessionEnv; }

/* GUI-only borrowed document tree root/value chain; single-document consumer.
 * Roles, evidence and multiple-document/lifetime limits are in sv_layout.h. */

static void* sv_resolve_document_from_tree(void) {
    uintptr_t hdr = *(uintptr_t*)SV_VA_DOC_TREE_ROOT;
    if (!hdr || !sv_memory_readable((void*)hdr, SV_DOC_TREE_FIELD_NODE + sizeof(uintptr_t))) return NULL;
    uintptr_t node = *(uintptr_t*)(hdr + SV_DOC_TREE_FIELD_NODE);
    if (!node || !sv_memory_readable((void*)node, SV_DOC_NODE_VALUE_OFF + sizeof(uintptr_t))) return NULL;
    uintptr_t doc = *(uintptr_t*)(node + SV_DOC_NODE_VALUE_OFF);
    return (doc && is_valid_ptr((void*)doc)) ? (void*)doc : NULL;
}

static void* session_document_gui(void) {
    if (g_sessionEnv && sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_DOCUMENT + sizeof(uintptr_t))) {
        void* doc = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT);
        if (doc && is_valid_ptr(doc)) return doc;
    }
    return sv_resolve_document_from_tree();
}

/* Fill env+8 from the verified document tree. The base ctor instead uses the
 * official runner global/fallback and can leave this NULL for an SDK env.
 * Full native runner registration is outside this document-slot operation. */
static sv_error_t session_wire_gui(void) {
    if (!g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    if (!sv_memory_readable(g_sessionEnv, SV_LUA_ENV_SIZE)) return SV_ERR_NOT_READY;
    void* doc = sv_resolve_document_from_tree();
    if (!doc) return SV_ERR_NOT_READY;
    *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT) = doc;
    return SV_OK;
}

static sv_error_t session_discard_gui(void);
static sv_error_t session_begin_gui(void) {
    /* A failed disposal must not allow a later begin/eval to reuse dead Lua. */
    if (g_sessionEnv && s_eval_status != SV_OK) {
        sv_error_t cleanup = session_discard_gui();
        if (cleanup != SV_OK) return cleanup;
    }
    if (g_sessionActive) return SV_OK;             /* nested begin: keep current bracket */
    if (!g_sessionEnv) {
        SvHostAllocateFn fnNew = (SvHostAllocateFn)SV_VA_HOST_OPERATOR_NEW;
        void* env = fnNew(SV_LUA_ENV_SIZE);
        if (!env || !sv_memory_readable(env, SV_LUA_ENV_SIZE)) return SV_ERR_INTERNAL;
        SvHostLuaEnvCtorFn fnCtor = (SvHostLuaEnvCtorFn)SV_VA_LUA_ENV_CTOR;
        void* constructed = fnCtor(env);
        if (constructed != env || *(uintptr_t*)env != SV_VA_LUA_ENV_VTABLE) {
            return SV_ERR_INTERNAL;
        }
        *(void**)((uintptr_t)env + SV_ENV_FIELD_OBSERVER) = &s_svObserver;   /* install commit observer */
        g_sessionEnv = env;
        s_eval_status = SV_OK;
    }
    g_sessionActive = true;
    return SV_OK;
}

static sv_error_t session_finish_gui(void) {
    if (!g_sessionActive || !g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    if (!sv_memory_readable(g_sessionEnv, SV_LUA_ENV_SIZE)) return SV_ERR_NOT_READY;
    void** vt = *(void***)g_sessionEnv;
    if (!sv_memory_readable(vt, (SV_ENV_SLOT_FINISH + 1) * sizeof(void*)) ||
        !sv_memory_readable(vt[SV_ENV_SLOT_FINISH], 1)) return SV_ERR_NOT_READY;
    SvHostEnvFinishFn fnFinish = (SvHostEnvFinishFn)vt[SV_ENV_SLOT_FINISH];
    fnFinish(g_sessionEnv);
    g_sessionActive = false;
    return SV_OK;
}

static sv_error_t session_discard_gui(void) {
    s_callback_epoch++;
    g_sessionActive = false;
    /* C factories retain native wrappers until transfer or environment discard.
     * Includes end, project open and error disposal; finish keeps them alive.
     * RV object-creation-v1/c-live-v4/c-replay-v1 observes each actual C owner
     * released/deleted once per constructor lifetime, including address reuse
     * during reload. This is not universal raw-pointer generation protection. */
    sv_error_t owned_cleanup = host_created_models_clear();
    if (owned_cleanup != SV_OK) return owned_cleanup;
    /* Namespace method closures borrow env. Drop our reference before its
     * destructor; timers retain their own self copies until native cleanup. */
    owned_cleanup = sv_thunk_env_sv_clear();
    if (owned_cleanup != SV_OK) return owned_cleanup;
    if (g_sessionEnv) {
        if (!sv_memory_readable(g_sessionEnv, SV_LUA_ENV_SIZE)) return SV_ERR_NOT_READY;
        void** vt = *(void***)g_sessionEnv;
        if (!sv_memory_readable(vt, (SV_ENV_SLOT_RELEASE + 1) * sizeof(void*)) ||
            !sv_memory_readable(vt[SV_ENV_SLOT_RELEASE], 1)) return SV_ERR_NOT_READY;
        ((SvHostEnvReleaseFn)vt[SV_ENV_SLOT_RELEASE])(g_sessionEnv, 1);
        g_sessionEnv = NULL;
    }
    return SV_OK;
}

static sv_error_t session_end_gui(void) {
    sv_error_t status = g_sessionActive ? session_finish_gui() : SV_OK;
    return status == SV_OK ? session_discard_gui() : status;
}

/* ============================================================================
 * Engine-Native Script Evaluation (session.eval)
 *
 * RV STATIC+LIVE session-foundation-v1: env+80h holds lua_State*. Slot9
 * compiles and resumes source; source errors can leave a dead coroutine.
 * SDK disposes failed environments as the official runner does. Read-only
 * source/validation was tested; model mutations and asynchronous script APIs
 * require their own session/transaction/notification verification.
 * ============================================================================ */
/* SV_ENV_SLOT_RUN_SOURCE: sv_layout.h (+0x48 runScriptSource) */

static sv_error_t session_eval_gui(const char* source) {
    sv_error_t status = session_begin_gui();
    if (status != SV_OK) return status;
    if (!sv_memory_readable(g_sessionEnv, SV_LUA_ENV_SIZE)) return SV_ERR_NOT_READY;
    void* doc = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT);
    if (!doc || !is_valid_ptr(doc)) {
        status = session_wire_gui();
        if (status != SV_OK) return status;
    }
    void** vt = *(void***)g_sessionEnv;
    if (!sv_memory_readable(vt, (SV_ENV_SLOT_RUN_SOURCE + 1) * sizeof(void*)) ||
        !sv_memory_readable(vt[SV_ENV_SLOT_RUN_SOURCE], 1)) return SV_ERR_NOT_READY;
    /* RV STATIC build131585 session-foundation-v1: slot9 has two effective
     * inputs; compile/runtime errors arrive through borrowed observer3/2/4.
     * Source remains caller-owned throughout synchronous dispatch; no shared
     * truncating buffer. sdk-live-v5 verifies all three error callback sites,
     * source preservation and post-error reconstruction on GUI35004. */
    s_eval_status = SV_OK;
    ((SvHostLuaSourceFn)vt[SV_ENV_SLOT_RUN_SOURCE])(g_sessionEnv, &source);
    /* RV STATIC dependencies-static-v1/runner1 BD3341..BD335F discards an
     * environment after source errors, without finish. RV LIVE sdk-live-v4:
     * runtime failure leaves status=2 and a non-base CallInfo; merely restoring
     * top cannot make it reusable. Dispose only after source returns. Next eval
     * constructs a fresh environment; this does not undo earlier model writes. */
    if (s_eval_status != SV_OK) {
        sv_error_t cleanup = session_discard_gui();
        if (cleanup != SV_OK) return cleanup;
    }
    return s_eval_status;
}

sv_error_t host_eval_value_gui(const char* source,SvThunkVar* out) {
    if(!source||!out||!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,source,-1,NULL,0))return SV_ERR_INVALID_ARG;
    *out=(SvThunkVar){0};bool active=g_sessionActive;
    sv_error_t status=session_begin_gui();
    if(status==SV_OK)status=session_wire_gui();
    if(status!=SV_OK)return status;
    uintptr_t* table=*(uintptr_t**)g_sessionEnv;
    if(!sv_memory_readable(table,(SV_ENV_SLOT_EVALUATE_VALUE+1)*sizeof(uintptr_t))||
       !sv_memory_readable((void*)table[SV_ENV_SLOT_EVALUATE_VALUE],1))return SV_ERR_NOT_READY;
    void* state=*(void**)((uintptr_t)g_sessionEnv+SV_ENV_FIELD_LUA_STATE);
    if(!sv_memory_readable(state,SV_LUA_FIELD_STATUS+1)||
       *(uint8_t*)((uintptr_t)state+SV_LUA_FIELD_STATUS)!=0)return SV_ERR_NOT_READY;
    int top=((SvHostLuaGetTopFn)SV_VA_LUA_GET_TOP)(state);
    s_eval_status=SV_OK;
    SvThunkVar* returned=((SvHostLuaEvaluateValueFn)table[SV_ENV_SLOT_EVALUATE_VALUE])(g_sessionEnv,out,&source);
    status=s_eval_status;
    if(returned!=out&&status==SV_OK)status=SV_ERR_INTERNAL;
    /* B839D0's function conversion transfers the top into a registry owner.
     * Slot10 then also pops its result count. Restore the successful call's
     * original absolute top with Lua's API, while status/CallInfo are valid.
     * This does not repair a failed coroutine: errors still dispose it below. */
    if(status==SV_OK&&*(uint8_t*)((uintptr_t)state+SV_LUA_FIELD_STATUS)==0)
        ((SvHostLuaSetTopFn)SV_VA_LUA_SET_TOP)(state,top);
    else if(status==SV_OK)status=SV_ERR_INTERNAL;
    if(status!=SV_OK) {
        sv_thunk_native_release(out);
        sv_error_t cleanup=session_discard_gui();
        return cleanup==SV_OK?status:cleanup;
    }
    /* Preserve the caller's bracket. Creating a callback explicitly begins
     * one; freeing a callback after finish must not reactivate its siblings. */
    if(!active)status=session_finish_gui();
    return status;
}

typedef enum { SESSION_BEGIN, SESSION_FINISH, SESSION_END, SESSION_WIRE,
               SESSION_DOCUMENT, SESSION_EVAL } SessionOperation;
typedef struct { SessionOperation operation; const char* source; void* document; sv_error_t status; } SessionCall;
static void session_call_main(void* parameter) {
    SessionCall* call = parameter;
    switch (call->operation) {
    case SESSION_BEGIN: call->status = session_begin_gui(); break;
    case SESSION_FINISH: call->status = session_finish_gui(); break;
    case SESSION_END: call->status = session_end_gui(); break;
    case SESSION_WIRE: call->status = session_wire_gui(); break;
    case SESSION_DOCUMENT: call->document = session_document_gui(); call->status = SV_OK; break;
    case SESSION_EVAL: call->status = session_eval_gui(call->source); break;
    }
}
static sv_error_t session_call(SessionOperation operation, const char* source) {
    SessionCall call = {.operation = operation, .source = source, .status = SV_ERR_NOT_READY};
    return sv_run_on_main_thread(session_call_main, &call) ? call.status : SV_ERR_NOT_READY;
}
/* RV STATIC session-foundation-v1: complete lifecycle action is synchronous
 * GUI work, including private globals/observer installation and native calls.
 * sdk-live-v5 verifies worker APIs/cold init/three error callbacks and recovery;
 * dispatch/allocation/slot failures are isolated tests, not live fault injection. */
sv_error_t sv_session_begin(void) { return session_call(SESSION_BEGIN, NULL); }
sv_error_t sv_session_finish(void) { return session_call(SESSION_FINISH, NULL); }
sv_error_t sv_session_end(void) { return session_call(SESSION_END, NULL); }
sv_error_t sv_session_wire(void) { return session_call(SESSION_WIRE, NULL); }
void* sv_session_document(void) {
    SessionCall call = {.operation = SESSION_DOCUMENT, .status = SV_ERR_NOT_READY};
    return sv_run_on_main_thread(session_call_main, &call) ? call.document : NULL;
}
sv_error_t sv_session_eval(const char* source) {
    if (!source || !source[0] || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, source, -1, NULL, 0))
        return SV_ERR_INVALID_ARG;
    return session_call(SESSION_EVAL, source);
}

/* ---- end script session ABI ----
 * RV note-numeric-setters-v1: removed legacy raw Note callbacks/brackets.
 * Numeric setters now share the official closure owner in sv_scalar_setters.cpp. */












