/* sv_thunk.c — L2: generic host method-closure invoker (ledger §18).
 *
 * Drives the host's Lua-facing method closures exactly like the engine glue:
 *   invoke = methodTable[2](&closure, &result, &ctx)
 *   closure = { methodTable, env }   — both thunk forms read env at closure+8
 *   ctx = { var* self, var* args..., int32 argc } (argc trails the slot array)
 *   var / result = { typeTag, 8-byte value }
 * Number var: int32 value (tag 0x1415C0F80, tag+0x10 = identity toInt).
 * Object var: refcounted wrapper pointer (tag 0x1415C38B0, tag+0x38 = identity
 * getObject). Object results arrive with a reference held by the caller; we
 * keep them for the lifetime of the chain and let process teardown reclaim
 * (deliberate: never risk a wrong free on a host object). */

#include "sv_internal.h"
#include <setjmp.h>

#define SV_THUNK_MAX_ARGS 4

static bool sv_thunk_host_code_ptr(uintptr_t p) {
    return p >= 0x140001000ULL && p < 0x141F00000ULL;
}

void sv_thunk_var_number(SvThunkVar* v, int32_t n) {
    v->tag = SV_THUNK_TAG_NUMBER;
    v->value = (uintptr_t)(uint32_t)n;   /* identity toInt reads the low DWORD */
}

void sv_thunk_var_object(SvThunkVar* v, void* wrapper) {
    v->tag = SV_THUNK_TAG_OBJECT;
    v->value = (uintptr_t)wrapper;
}

SvThunkKind sv_thunk_result_kind(const SvThunkVar* r) {
    if (!r || !sv_is_valid_ptr((void*)r->tag)) return SV_THUNK_UNKNOWN;
    if (r->tag == SV_THUNK_TAG_NUMBER) return SV_THUNK_NUMBER;
    if (r->tag == SV_THUNK_TAG_OBJECT) return SV_THUNK_OBJECT;
    if (r->tag == SV_THUNK_TAG_VOID)   return SV_THUNK_VOID;
    if (r->tag == SV_THUNK_TAG_STRING) return SV_THUNK_STRING;
    if (r->tag == SV_THUNK_TAG_ARRAY)  return SV_THUNK_ARRAY;
    return SV_THUNK_UNKNOWN;
}

int32_t sv_thunk_number_value(const SvThunkVar* r) {
    return (int32_t)(uint32_t)(r ? r->value : 0);
}

void* sv_thunk_env_sv_wrapper(void) {
    if (!g_sessionEnv || !is_valid_ptr(g_sessionEnv)) return NULL;
    void* w = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_SV_WRAPPER);
    return (w && is_valid_ptr(w)) ? w : NULL;
}

/* C++ exceptions are legal control flow inside thunks (the engine's own
 * glue wraps every call in pcall). A bare call with an unhandled throw
 * terminates the host, so for the duration of the call we add a local VEH
 * that longjmps out instead. shortcut: the throw object leaks on this path;
 * fine for a control-plane bridge, revisit before any tight-loop use. */
static jmp_buf s_thunkJmp;

static LONG WINAPI sv_thunk_veh(PEXCEPTION_POINTERS ep) {
    PEXCEPTION_RECORD er = ep ? ep->ExceptionRecord : NULL;
    if (er && er->ExceptionCode == 0xE06D7363) {
        CONTEXT* c = ep->ContextRecord;
        uintptr_t rip = c ? c->Rip : 0;
        /* only catch throws raised from host engine code (0x140000000+) */
        if (rip >= 0x140000000ULL && rip < 0x142000000ULL) {
            longjmp(s_thunkJmp, 1);
        }
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

/* Invoke one method closure. Must run on the host main thread (the same rule
 * as every other host mutation in this SDK). */
sv_error_t sv_thunk_invoke(const void* method_table,
                           const SvThunkVar* self,
                           const SvThunkVar* args, int argc,
                           SvThunkVar* out_result) {
    if (!g_sessionEnv || !is_valid_ptr(g_sessionEnv)) return SV_ERR_NOT_INITIALIZED;
    if (*(uintptr_t*)g_sessionEnv != 0x1415974a0ULL)  return SV_ERR_INTERNAL;
    uintptr_t tbl = (uintptr_t)method_table;
    if (tbl < 0x141400000ULL || tbl >= 0x141920000ULL) return SV_ERR_INVALID_ARG;
    if (!sv_thunk_host_code_ptr(*(uintptr_t*)(tbl + 16))) return SV_ERR_INVALID_ARG;
    if (argc < 0 || argc > SV_THUNK_MAX_ARGS) return SV_ERR_INVALID_ARG;
    if (!self || !sv_is_valid_ptr((void*)self->tag) || !out_result) return SV_ERR_INVALID_ARG;

    struct {
        uintptr_t self_p;   /* +0x00: pointer to the self var */
        uintptr_t args_p;   /* +0x08: pointer to the args var array */
        int32_t   argc;     /* +0x10: argument count (self not included) */
        int32_t   pad;
    } ctx;
    ctx.self_p = (uintptr_t)self;
    ctx.args_p = (uintptr_t)args;   /* array base; unread when argc == 0 */
    ctx.argc = argc;
    ctx.pad = 0;

    struct { uintptr_t tbl; void* env; } closure = { tbl, g_sessionEnv };
    out_result->tag = 0;
    out_result->value = 0;

    typedef void* (*sv_thunk_invoke_fn)(void*, SvThunkVar*, void*);
    sv_thunk_invoke_fn fn = (sv_thunk_invoke_fn)*(uintptr_t*)(tbl + 16);  /* slot 2 */
    void* veh = AddVectoredExceptionHandler(1, sv_thunk_veh);
    if (setjmp(s_thunkJmp) == 0) {
        fn(&closure, out_result, &ctx);
        RemoveVectoredExceptionHandler(veh);
        return sv_is_valid_ptr((void*)out_result->tag) ? SV_OK : SV_ERR_INTERNAL;
    }
    RemoveVectoredExceptionHandler(veh);
    out_result->tag = 0;
    out_result->value = 0;
    return SV_ERR_INTERNAL;   /* thunk threw a C++ exception */
}
/* ---- synthetic binding wrapper (no wrap factory; ledger 18.6) ----
 * The host wrap factory (env vt[1]) registers its product in the env's
 * lua_State; on a self-made env those registrations are half-baked and a
 * host background thread later throws over them (observed 0xE06D7363 after
 * a successful return). Synthesizing the wrapper instead: class
 * mIDUYs3s instance (vt 0x1415C55F0) with one binding entry
 * {__ptr__ id, object tag, raw pointer}. Thunks only cast + look __ptr__ up,
 * so a static wrapper is never seen by any GC. */
#define SV_VA_POOL_GET     0x140F08AF0ULL
#define SV_VA_POOL_ENTER   0x140F08C80ULL
#define SV_VA_POOL_INTERN  0x140EEE270ULL
#define SV_VA_WRAPPER_VT   0x1415C55F0ULL

typedef struct { uintptr_t id, tag, value; } SvThunkEntry;   /* 24B binding entry */
typedef struct {                                            /* 32B wrapper */
    uintptr_t vt;
    uintptr_t f8;
    uintptr_t entries;   /* +16: entry array begin */
    uintptr_t f20;
    int32_t   count;     /* +28: entry count (scan terminator) */
    int32_t   pad;
} SvThunkRawWrapper;

static uintptr_t sv_thunk_intern_ptr_id(void) {
    const char* s = "__ptr__";
    const char* sp = s;
    uintptr_t pool = ((uintptr_t(*)(void))SV_VA_POOL_GET)();
    if (!pool || !sv_is_valid_ptr((void*)pool)) return 0;
    ((void(*)(uintptr_t))*(uintptr_t*)0x1411FB4B0ULL)(pool + 0x10);   /* pool lock */
    ((void(*)(uintptr_t))SV_VA_POOL_ENTER)(pool);
    uintptr_t out = 0;
    ((uintptr_t(*)(uintptr_t*, uintptr_t, const char**))SV_VA_POOL_INTERN)(&out, pool, &sp);
    ((void(*)(uintptr_t))*(uintptr_t*)0x1411FB4F8ULL)(pool + 0x10);   /* pool unlock */
    return out;
}

sv_error_t sv_thunk_wrap_object(SvThunkVar* out_var, void* raw) {
    static SvThunkEntry entry;        /* must outlive the thunk call */
    static SvThunkRawWrapper wrap;
    static uintptr_t s_ptrId = 0;
    if (!raw || !sv_is_valid_ptr(raw) || !out_var) return SV_ERR_INVALID_ARG;
    if (!s_ptrId) s_ptrId = sv_thunk_intern_ptr_id();
    if (!s_ptrId) return SV_ERR_INTERNAL;
    entry.id = s_ptrId;
    entry.tag = SV_THUNK_TAG_OBJECT;
    entry.value = (uintptr_t)raw;
    wrap.vt = SV_VA_WRAPPER_VT;
    wrap.f8 = 0;
    wrap.entries = (uintptr_t)&entry;
    wrap.f20 = 0;
    wrap.count = 1;
    wrap.pad = 0;
    sv_thunk_var_object(out_var, &wrap);
    return SV_OK;
}
