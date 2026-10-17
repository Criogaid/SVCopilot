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

#define SV_THUNK_MAX_ARGS 4

static bool sv_thunk_host_code_ptr(uintptr_t p) {
    return p >= 0x140001000ULL && p < 0x141F00000ULL;
}

void sv_thunk_var_number(SvThunkVar* v, int32_t n) {
    v->tag = SV_THUNK_TAG_NUMBER;
    v->value = (uintptr_t)(uint32_t)n;   /* identity toInt reads the low DWORD */
}

void sv_thunk_var_double(SvThunkVar* v, double d, int slot) {
    /* double arg var: value = raw IEEE754 bits (thunk reads *(double*)&value) */
    (void)slot;
    union { double d; uintptr_t u; } cvt;
    cvt.d = d;
    v->tag = SV_THUNK_TAG_DOUBLE;
    v->value = cvt.u;
}

void sv_thunk_var_object(SvThunkVar* v, void* wrapper) {
    v->tag = SV_THUNK_TAG_OBJECT;
    v->value = (uintptr_t)wrapper;
}

double sv_thunk_double_value(const SvThunkVar* r) {
    /* double var: value field carries the RAW IEEE754 bits (thunks do
     * *(double*)&value for both args and results) */
    union { uintptr_t u; double d; } cvt;
    cvt.u = r ? r->value : 0;
    return cvt.d;
}

bool sv_thunk_bool_value(const SvThunkVar* r) {
    return r && (uint8_t)r->value != 0;
}

SvThunkKind sv_thunk_result_kind(const SvThunkVar* r) {
    if (!r) return SV_THUNK_UNKNOWN;
    if (r->tag == SV_THUNK_TAG_BOOL)   return SV_THUNK_BOOL;
    if (r->tag == SV_THUNK_TAG_NUMBER) return SV_THUNK_NUMBER;
    if (r->tag == SV_THUNK_TAG_INT64)  return SV_THUNK_NUMBER;   /* int64 reads the same 8 bytes */
    if (r->tag == SV_THUNK_TAG_DOUBLE) return SV_THUNK_NUMBER;   /* printed via double_value */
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

/* gcc (MinGW) has no __try/__except and a VEH+longjmp catch corrupts CRT
 * state, so thunks must never be allowed to raise: the cast probe below
 * pre-validates every wrapper read-only (the host cast helper returns NULL
 * on failure without raising), and callers guard args/arity up front. */
typedef void* (*sv_thunk_cast_fn)(void*, int, void*, void*, int);
#define SV_VA_RTTC_CAST 0x140A0B4F0ULL
#define SV_VA_WRAPPER_VT   0x1415C55F0ULL   /* wrapper vtable (class mIDUYs3s) */
#define SV_TD_JEFUHNTJ  0x1418C5708ULL   /* binding root base (cast1 target) */
#define SV_TD_MIDUYS    0x1418B4B80ULL   /* wrapper class (cast1 source) */

/* returns the __ptr__ raw pointer if the wrapper survives the same cast
 * chain thunks use; NULL otherwise. Never raises. */
void* sv_thunk_probe_wrapper(void* wrapper) {
    if (!wrapper || !sv_memory_readable(wrapper, 32)) return NULL;
    if (*(uintptr_t*)wrapper != SV_VA_WRAPPER_VT) return NULL;
    sv_thunk_cast_fn cast = (sv_thunk_cast_fn)SV_VA_RTTC_CAST;
    void* base = cast(wrapper, 0, (void*)SV_TD_JEFUHNTJ, (void*)SV_TD_MIDUYS, 0);
    if (!base) return NULL;
    /* sub_140BC2FA0 unwrap: reads the binding entry (never raises) */
    typedef void* (*unwrap_fn)(void*, void*);
    return ((unwrap_fn)0x140BC2FA0ULL)(base, NULL);
}

/* Arguments tagged STRING borrow validated UTF-8 C strings; native storage is
 * owned here for the duration of the call. Run only on the host main thread. */
sv_error_t sv_thunk_invoke(const void* method_table,
                           const SvThunkVar* self,
                           const SvThunkVar* args, int argc,
                           SvThunkVar* out_result) {
    if (!g_sessionEnv || !is_valid_ptr(g_sessionEnv)) return SV_ERR_NOT_INITIALIZED;
    if (*(uintptr_t*)g_sessionEnv != 0x1415974a0ULL)  return SV_ERR_INTERNAL;
    uintptr_t tbl = (uintptr_t)method_table;
    if (tbl < 0x141400000ULL || tbl >= 0x141920000ULL || !sv_memory_readable(method_table, 24)) return SV_ERR_INVALID_ARG;
    if (!sv_thunk_host_code_ptr(*(uintptr_t*)(tbl + 16))) return SV_ERR_INVALID_ARG;
    if (argc < 0 || argc > SV_THUNK_MAX_ARGS || (argc && !args)) return SV_ERR_INVALID_ARG;
    if (sv_thunk_result_kind(self) == SV_THUNK_UNKNOWN || !out_result) return SV_ERR_INVALID_ARG;

    /* invoke.chain bypasses bridge's UTF-8 validation. Validate all strings
     * before allocating any native references or entering a host method. */
    for (int i = 0; i < argc; i++) {
        if (args[i].tag == SV_THUNK_TAG_STRING &&
            (!args[i].value || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                (const char*)args[i].value, -1, NULL, 0))) return SV_ERR_INVALID_ARG;
    }
    SvThunkVar native_args[SV_THUNK_MAX_ARGS];
    for (int i = 0; i < argc; i++) {
        native_args[i] = args[i];
        if (args[i].tag == SV_THUNK_TAG_STRING) {
            ((void(*)(uintptr_t*, const char*))SV_VA_JUCE_STRING_FROM_UTF8)(
                &native_args[i].value, (const char*)args[i].value);
        }
    }

    struct {
        uintptr_t self_p;   /* +0x00: pointer to the self var */
        uintptr_t args_p;   /* +0x08: pointer to the args var array */
        int32_t   argc;     /* +0x10: argument count (self not included) */
        int32_t   pad;
    } ctx;
    ctx.self_p = (uintptr_t)self;
    ctx.args_p = (uintptr_t)native_args;   /* unread when argc == 0 */
    ctx.argc = argc;
    ctx.pad = 0;

    struct { uintptr_t tbl; void* env; } closure = { tbl, g_sessionEnv };
    out_result->tag = 0;
    out_result->value = 0;

    typedef void* (*sv_thunk_invoke_fn)(void*, SvThunkVar*, void*);
    sv_thunk_invoke_fn fn = (sv_thunk_invoke_fn)*(uintptr_t*)(tbl + 16);  /* slot 2 */
    fn(&closure, out_result, &ctx);
    for (int i = 0; i < argc; i++) {
        if (native_args[i].tag == SV_THUNK_TAG_STRING)
            ((void(*)(uintptr_t*))SV_VA_JUCE_STRING_RELEASE)(&native_args[i].value);
    }
    return sv_thunk_result_kind(out_result) != SV_THUNK_UNKNOWN ? SV_OK : SV_ERR_INTERNAL;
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

typedef struct { uintptr_t id, tag, value; } SvThunkEntry;   /* 24B: value = SvThunkVar {tag, handle} */
typedef struct {                                            /* 32B wrapper */
    uintptr_t vt;         /* +0x00 */
    uintptr_t f8;         /* +0x08 */
    /* BindingVector embedded at +0x10: {qword arrayPtr; int32 capacity; int32 count} */
    uintptr_t entries;    /* +0x10 = vec+0x00: entry array pointer */
    int32_t   capacity;   /* +0x18 = vec+0x08 */
    int32_t   count;      /* +0x1C = vec+0x0C: entry count (scan terminator) */
} SvThunkRawWrapper;

/* 48B refcount handle (class HUILVr5W, vt 0x141597128). sub_140BC2FA0 validates
 * *(H+40)+8 != 0 (weak-ref alive flag) then returns **(H+16) (cell -> raw). */
typedef struct {
    uintptr_t vt;         /* +0  */
    uint32_t  f8; uint32_t pad8;   /* +8  */
    uintptr_t cell;       /* +16: pointer to {raw} */
    uintptr_t f24;
    uintptr_t f32;
    uintptr_t token;      /* +40: pointer to {any, nonzero} */
} SvThunkHandle;

static uintptr_t sv_thunk_intern_ptr_id(void* wrapper_base) {
    const char* s = "__ptr__";
    const char* sp = s;
    /* real signature sub_140F08AF0(binding_base, aux): the base comes from
     * cast1(wrapper -> jefuHnTj); calling it argless returns a wrong pool. */
    uintptr_t pool = ((uintptr_t(*)(void*, void*))SV_VA_POOL_GET)(wrapper_base, NULL);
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
    static SvThunkHandle handle;
    static uintptr_t cell;          /* raw holder: handle.cell -> {raw} */
    static uint64_t token[2] = {0, 1};  /* weak-alive flag: *(token+8) != 0 */
    static uintptr_t s_ptrId = 0;
    if (!raw || !sv_is_host_object(raw, sizeof(uintptr_t)) || !out_var) return SV_ERR_INVALID_ARG;
    /* build the full shell first so cast1 can yield the binding base */
    handle.vt = 0x141597128ULL;
    handle.f8 = 0; handle.pad8 = 0;
    handle.cell = (uintptr_t)&cell;
    handle.f24 = 0;
    handle.f32 = 0;
    handle.token = (uintptr_t)token;
    cell = (uintptr_t)raw;
    /* 24B entry layout from pushEntry24: {id, var.tag, var.value} - the value
     * field holds the handle pointer directly; getObject reads it in place. */
    entry.id = 0;
    entry.tag = SV_THUNK_TAG_OBJECT;
    entry.value = (uintptr_t)&handle;
    wrap.vt = SV_VA_WRAPPER_VT;
    wrap.f8 = 0;
    wrap.entries = (uintptr_t)&entry;
    wrap.capacity = 1;
    wrap.count = 1;
    sv_thunk_cast_fn cast = (sv_thunk_cast_fn)SV_VA_RTTC_CAST;
    void* base = cast(&wrap, 0, (void*)SV_TD_JEFUHNTJ, (void*)SV_TD_MIDUYS, 0);
    if (!base) return SV_ERR_INTERNAL;
    if (!s_ptrId) s_ptrId = sv_thunk_intern_ptr_id(base);
    if (!s_ptrId) return SV_ERR_INTERNAL;
    entry.id = s_ptrId;
    sv_thunk_var_object(out_var, &wrap);
    return SV_OK;
}
