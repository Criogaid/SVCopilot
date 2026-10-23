/* sv_thunk.c — L2: generic host method-closure invoker (ledger §18).
 *
 * Drives the host's Lua-facing method closures exactly like the engine glue:
 *   invoke = methodTable[2](&closure, &result, &ctx)
 *   closure = { methodTable, env }   — both thunk forms read env at closure+8
 *   ctx = { var* self, var* args, int32 argc, int32 pad }
 *   var / result = { typeTag, 8-byte value }
 * Number var: int32 value (tag 0x1415C0F80, tag+0x10 = identity toInt).
 * Object var: refcounted wrapper pointer (tag 0x1415C38B0, tag+0x38 = identity
 * getObject). Results own a native reference; use native_copy/native_release
 * on the GUI thread. Borrowed arguments and synthetic self wrappers are not
 * owned results. Each consumer must release or transfer its owned result. */

#include "sv_internal.h"

#define SV_THUNK_MAX_ARGS 8 /* SDK capacity policy; per-method native arity is separate. */

/* Static self wrapper is borrowed and must never enter native refcount code. */
static SvThunkRawWrapper s_synthetic_wrapper;
/* SDK-owned link storage, never a host allocation or native owner. */
typedef struct {
    SvThunkEntry entry;
    SvThunkHandle handle;
    uintptr_t cell;
    uint64_t token[SV_THUNK_TOKEN_WORDS];
} SvThunkObjectLinks;
static uintptr_t s_ptrId;
/* Host env+88 is already freed when its ctor returns. Own a separate native
 * namespace; method closures borrow the associated environment. GUI only. */
static SvThunkVar s_sv_namespace;
static void* s_sv_namespace_env;

static bool sv_thunk_host_code_ptr(uintptr_t p) {
    return p >= SV_HOST_CODE_BEGIN && p < SV_HOST_CODE_LIMIT;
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
    if (r->tag == SV_THUNK_TAG_NULL)   return SV_THUNK_NULL;
    if (r->tag == SV_THUNK_TAG_STRING) return SV_THUNK_STRING;
    if (r->tag == SV_THUNK_TAG_ARRAY)  return SV_THUNK_ARRAY;
    return SV_THUNK_UNKNOWN;
}

/* RV STATIC V1/build131585: tag+0x58 cleanup(&value), tag+0x60
 * copy(&destination.value, &source.value). See layout and V1 instruction
 * captures; do not dispatch arbitrary tags or the SDK's borrowed wrapper. */
static uintptr_t sv_thunk_native_operation(const SvThunkVar* v, size_t offset) {
    if (!v || sv_thunk_result_kind(v) == SV_THUNK_UNKNOWN ||
        (v->tag == SV_THUNK_TAG_STRING && !v->value) ||
        (v->tag == SV_THUNK_TAG_OBJECT && v->value == (uintptr_t)&s_synthetic_wrapper) ||
        !sv_memory_readable((void*)v->tag, offset + sizeof(uintptr_t))) return 0;
    uintptr_t operation = *(const uintptr_t*)(v->tag + offset);
    return sv_thunk_host_code_ptr(operation) ? operation : 0;
}

sv_error_t sv_thunk_native_copy(SvThunkVar* out, const SvThunkVar* source) {
    if (!out || !source || out == source) return SV_ERR_INVALID_ARG;
    uintptr_t operation = sv_thunk_native_operation(source, SV_VAR_COPY_OFFSET);
    if (!operation) return SV_ERR_INVALID_ARG;
    SvThunkVar copy = {source->tag, 0};
    ((SvHostVarCopyFn)operation)(&copy.value, &source->value);
    *out = copy;
    return SV_OK;
}

sv_error_t sv_thunk_native_release(SvThunkVar* owned) {
    if (!owned) return SV_ERR_NULL_PTR;
    if (!owned->tag && !owned->value) return SV_OK;
    uintptr_t operation = sv_thunk_native_operation(owned, SV_VAR_CLEANUP_OFFSET);
    if (!operation) return SV_ERR_INVALID_ARG;
    ((SvHostVarCleanupFn)operation)(&owned->value);
    owned->tag = owned->value = 0;
    return SV_OK;
}

int32_t sv_thunk_number_value(const SvThunkVar* r) {
    return (int32_t)(uint32_t)(r ? r->value : 0);
}

sv_error_t sv_thunk_value_container(SvThunkVar* out,bool array) {
    if(!out)return SV_ERR_NULL_PTR;
    /* Complete original Lua converter initializes precisely these32 bytes.
     * This is a native heap value, independent of model/session lifetime. */
    void* memory=((SvHostAllocateFn)SV_VA_HOST_OPERATOR_NEW)(sizeof(SvThunkRawWrapper));
    if(!memory)return SV_ERR_INTERNAL;
    memset(memory,0,sizeof(SvThunkRawWrapper));
    *(uintptr_t*)memory=array?SV_VA_VAR_ARRAY_VTABLE:SV_VA_WRAPPER_VT;
    ((SvThunkBorrowedArray*)memory)->refs=1;
    *out=(SvThunkVar){array?SV_THUNK_TAG_ARRAY:SV_THUNK_TAG_OBJECT,(uintptr_t)memory};
    return SV_OK;
}

sv_error_t sv_thunk_value_string(SvThunkVar* out,const char* text) {
    if(!out||!text||!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,text,-1,NULL,0))return SV_ERR_INVALID_ARG;
    *out=(SvThunkVar){SV_THUNK_TAG_STRING,0};
    ((SvHostUtf8StringCtorFn)SV_VA_JUCE_STRING_FROM_UTF8)(&out->value,text);
    return SV_OK;
}

sv_error_t sv_thunk_value_insert(SvThunkVar* container,const char* key,const SvThunkVar* child) {
    if(!container||!child||!container->value)return SV_ERR_INVALID_ARG;
    if(container->tag==SV_THUNK_TAG_ARRAY) {
        if(key||*(uintptr_t*)container->value!=SV_VA_VAR_ARRAY_VTABLE)return SV_ERR_INVALID_ARG;
        SvThunkBorrowedArray* array=(void*)container->value;
        ((SvHostValueArrayAppendFn)SV_VA_VALUE_ARRAY_APPEND)(&array->elements,child);
        return SV_OK;
    }
    if(container->tag!=SV_THUNK_TAG_OBJECT||!key||!key[0]||
       *(uintptr_t*)container->value!=SV_VA_WRAPPER_VT)return SV_ERR_INVALID_ARG;
    uintptr_t identifier=sv_thunk_intern_id(key);
    if(!identifier)return SV_ERR_INTERNAL;
    SvThunkRawWrapper* dictionary=(void*)container->value;
    ((SvHostDictionaryInsertFn)SV_VA_VALUE_DICTIONARY_INSERT)(&dictionary->entries,&identifier,child);
    ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&identifier);
    return SV_OK;
}

void* sv_thunk_env_sv_wrapper(void) {
    if (!g_sessionEnv || !is_valid_ptr(g_sessionEnv)) return NULL;
    if (s_sv_namespace.value)
        return s_sv_namespace_env == g_sessionEnv ? (void*)s_sv_namespace.value : NULL;

    /* Validate both ownership operations before allocating. The factory
     * returns refs0, so native copy establishes the first owner; there is no
     * source reference to release afterward. No source evaluation occurs. */
    SvThunkVar source = {SV_THUNK_TAG_OBJECT, 0};
    uintptr_t copy = sv_thunk_native_operation(&source, SV_VAR_COPY_OFFSET);
    if (!copy || !sv_thunk_native_operation(&source, SV_VAR_CLEANUP_OFFSET)) return NULL;
    source.value = (uintptr_t)((SvHostSvNamespaceCreateFn)SV_VA_SV_NAMESPACE_CREATE)(g_sessionEnv);
    if (!source.value) return NULL;
    SvThunkVar owned = {SV_THUNK_TAG_OBJECT, 0};
    ((SvHostVarCopyFn)copy)(&owned.value, &source.value);
    s_sv_namespace = owned;
    s_sv_namespace_env = g_sessionEnv;
    return (void*)owned.value;
}

sv_error_t sv_thunk_env_sv_clear(void) {
    sv_error_t status = sv_thunk_native_release(&s_sv_namespace);
    if (status == SV_OK) s_sv_namespace_env = NULL;
    return status;
}

/* The wrapper probe itself has no MSVC exception boundary. It checks a
 * still-live host wrapper before lookup, and callers guard known
 * args/arity. RTTI flag0 handles a valid object's type mismatch with NULL;
 * readable storage/vptr checks cannot make invalid or stale RTTI safe.
 * See rtti-current/static-v2; do not use a VEH+longjmp escape as unwinding. */
/* SV_VA_DYNAMIC_CAST (0x140A0B4F0), SV_VA_WRAPPER_VT, SV_TD_JEFUHNTJ, SV_TD_MIDUYS: sv_layout.h */

/* Returns the __ptr__ raw pointer for the represented binding lookup.
 * Protection checks do not establish arbitrary raw-pointer/RTTI lifetime;
 * this is not a universal exception-free or stale-object guarantee. */
void* sv_thunk_probe_wrapper(void* wrapper) {
    if (!wrapper || !sv_memory_readable(wrapper, SV_WRAPPER_ACCESS_BYTES)) return NULL;
    if (*(uintptr_t*)wrapper != SV_VA_WRAPPER_VT) return NULL;
    SvHostDynamicCastFn cast = (SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    void* base = cast(wrapper, 0, (void*)SV_TD_JEFUHNTJ, (void*)SV_TD_MIDUYS, 0);
    if (!base) return NULL;
    /* STATIC inline-signatures-v1: one effective DynamicObject argument;
     * result is borrowed. Pool/temporary Identifier effects are host-owned. */
    return ((SvHostBindingUnwrapFn)SV_VA_BINDING_UNWRAP)(base);
}

typedef struct {
    SvHostClosureInvokeFn invoke;
    SvThunkClosure* closure;
    SvThunkVar* result;
    SvThunkContext* context;
    bool entered;
} SvProtectedThunkCall;

/* Both callbacks are permanent adapter code. The light userdata borrows this
 * synchronous call's stack context; no global state or registry owner escapes.
 * The outer frame is needed by the host's InvocationError traceback. */
static int sv_thunk_lua_inner(void* state) {
    SvProtectedThunkCall* call = ((SvHostLuaToUserdataFn)SV_VA_LUA_TO_USERDATA)(state, 1);
    if (call) {
        call->entered = true;
        call->invoke(call->closure, call->result, call->context);
    }
    return 0;
}

static int sv_thunk_lua_outer(void* state) {
    void* call = ((SvHostLuaToUserdataFn)SV_VA_LUA_TO_USERDATA)(state, 1);
    if (!call) return 0;
    ((SvHostLuaPushCClosureFn)SV_VA_LUA_PUSH_C_CLOSURE)(state, sv_thunk_lua_inner, 0);
    ((SvHostLuaPushLightUserdataFn)SV_VA_LUA_PUSH_LIGHT_USERDATA)(state, call);
    ((SvHostLuaCallKFn)SV_VA_LUA_CALL_K)(state, 1, 0, 0, NULL);
    return 0;
}

/* Host pcall catches the host's C++ Lua error before it returns across the C
 * owner. It restores failed frames, while setTop drops the borrowed error
 * object. Native argument/result ownership remains with the existing caller.
 * This does not catch arbitrary invalid-pointer faults or roll back writes. */
static sv_error_t sv_thunk_call_protected(SvProtectedThunkCall* call) {
    if (!sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_LUA_STATE + sizeof(void*)))
        return SV_ERR_NOT_READY;
    void* state = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_LUA_STATE);
    if (!sv_memory_readable(state, SV_LUA_FIELD_STATUS + sizeof(uint8_t)) ||
        *(uint8_t*)((uintptr_t)state + SV_LUA_FIELD_STATUS) != 0)
        return SV_ERR_NOT_READY;
    if (!((SvHostLuaCheckStackFn)SV_VA_LUA_CHECK_STACK)(state, 2)) return SV_ERR_NOT_READY;
    int top = ((SvHostLuaGetTopFn)SV_VA_LUA_GET_TOP)(state);
    ((SvHostLuaPushCClosureFn)SV_VA_LUA_PUSH_C_CLOSURE)(state, sv_thunk_lua_outer, 0);
    ((SvHostLuaPushLightUserdataFn)SV_VA_LUA_PUSH_LIGHT_USERDATA)(state, call);
    int status = ((SvHostLuaPCallKFn)SV_VA_LUA_PCALL_K)(state, 1, 0, 0, 0, NULL);
    ((SvHostLuaSetTopFn)SV_VA_LUA_SET_TOP)(state, top);
    return status == 0 && call->entered ? SV_OK : SV_ERR_INTERNAL;
}

/* Arguments tagged STRING borrow validated UTF-8 C strings; native storage is
 * owned here for the duration of the call. Run only on the host main thread. */
sv_error_t sv_thunk_invoke(const void* method_table,
                           const SvThunkVar* self,
                           const SvThunkVar* args, int argc,
                           SvThunkVar* out_result) {
    if (!g_sessionEnv || !is_valid_ptr(g_sessionEnv)) return SV_ERR_NOT_INITIALIZED;
    if (*(uintptr_t*)g_sessionEnv != SV_VA_LUA_ENV_VTABLE)  return SV_ERR_INTERNAL;
    uintptr_t tbl = (uintptr_t)method_table;
    if (tbl < SV_HOST_TABLE_BEGIN || tbl >= SV_HOST_TABLE_LIMIT || !sv_memory_readable(method_table, SV_THUNK_TABLE_BYTES)) return SV_ERR_INVALID_ARG;
    if (!sv_thunk_host_code_ptr(*(uintptr_t*)(tbl + SV_THUNK_METHOD_INVOKE_OFFSET))) return SV_ERR_INVALID_ARG;
    if (argc < 0 || argc > SV_THUNK_MAX_ARGS || (argc && !args)) return SV_ERR_INVALID_ARG;
    if (sv_thunk_result_kind(self) == SV_THUNK_UNKNOWN || !out_result) return SV_ERR_INVALID_ARG;

    /* invoke.chain bypasses bridge's UTF-8 validation. Validate all strings
     * before allocating any native references or entering a host method. */
    for (int i = 0; i < argc; i++) {
        if (args[i].tag == SV_THUNK_TAG_STRING &&
            (!args[i].value || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                (const char*)args[i].value, -1, NULL, 0))) return SV_ERR_INVALID_ARG;
    }
    /* RV STATIC+LIVE build131585 note-text-setters-v1/live-v4: ctor ABI
     * returns the out slot; checked for Unicode/empty/long native arguments.
     * Caller-buffer clearing after the C setter cannot change stored text.
     * Type, VA and precise evidence live in sv_layout.h. */
    SvThunkVar native_args[SV_THUNK_MAX_ARGS];
    for (int i = 0; i < argc; i++) {
        native_args[i] = args[i];
        if (args[i].tag == SV_THUNK_TAG_STRING) {
            ((SvHostUtf8StringCtorFn)SV_VA_JUCE_STRING_FROM_UTF8)(
                &native_args[i].value, (const char*)args[i].value);
        }
    }

    SvThunkContext ctx;
    ctx.self_p = (uintptr_t)self;
    ctx.args_p = (uintptr_t)native_args;   /* unread when argc == 0 */
    ctx.argc = argc;
    ctx.pad = 0;

    SvThunkClosure closure = { tbl, g_sessionEnv };
    out_result->tag = 0;
    out_result->value = 0;

    /* The typed slot2 ABI is layout-owned, separate from a method BODY. */
    SvHostClosureInvokeFn fn = (SvHostClosureInvokeFn)*(uintptr_t*)(tbl + SV_THUNK_METHOD_INVOKE_OFFSET);
    SvProtectedThunkCall call = {fn, &closure, out_result, &ctx, false};
    sv_error_t status = sv_thunk_call_protected(&call);
    /* Same batch: one SDK release of each tested text argument, observed at
     * the native LOCK XADD, not by subtracting concurrent total refs. Other
     * model/history/notification owners may still retain the text. */
    for (int i = 0; i < argc; i++) {
        if (native_args[i].tag == SV_THUNK_TAG_STRING)
            ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&native_args[i].value);
    }
    return status != SV_OK ? status :
        sv_thunk_result_kind(out_result) != SV_THUNK_UNKNOWN ? SV_OK : SV_ERR_INTERNAL;
}
/* ---- synthetic binding wrapper (no wrap factory; ledger 18.6) ----
 * The host wrap factory (env vt[1]) registers its product in the env's
 * lua_State; on a self-made env those registrations are half-baked and a
 * host background thread later throws over them (observed 0xE06D7363 after
 * a successful return). Synthesizing the wrapper instead: class
 * mIDUYs3s instance (vt 0x1415C55F0) with one binding entry
 * {__ptr__ id, object tag, raw pointer}. Thunks only cast + look __ptr__ up,
 * so a static wrapper is never seen by any GC. */
/* SV_VA_POOL_GET / SV_VA_POOL_ENTER / SV_VA_POOL_INTERN: sv_layout.h */


uintptr_t sv_thunk_intern_id(const char* name) {
    const char* sp = name;
    /* RV STATIC C2/pool_get, build131585: no effective incoming arguments.
     * The inherited two-argument explanation contradicted its instructions. */
    /* Signatures are layout-owned. Pool entry may prune under its recursive
     * critical section; imports are dereferenced as slots, not code VAs. */
    uintptr_t pool = ((SvHostPoolGetFn)SV_VA_POOL_GET)();
    if (!pool || !sv_is_valid_ptr((void*)pool)) return 0;
    (*(SvNativeCriticalSectionFn*)SV_IAT_POOL_LOCK)((LPCRITICAL_SECTION)(pool + SV_POOL_FIELD_LOCK));
    ((SvHostPoolEntryFn)SV_VA_POOL_ENTER)(pool);
    uintptr_t out = 0;
    ((SvHostIdentifierInternFn)SV_VA_POOL_INTERN)(&out, pool, &sp);
    (*(SvNativeCriticalSectionFn*)SV_IAT_POOL_UNLOCK)((LPCRITICAL_SECTION)(pool + SV_POOL_FIELD_LOCK));
    return out;
}

/* RV STATIC build131585 voice-setters-v1/static-v1,v2/input-static-v1,v2:
 * scalar-only BAB510 input is read synchronously as an ordinary DynamicObject.
 * TAG_OBJECT+38 is701470: load [value-slot], no retain. Sparse scalar branches
 * only search Identifier/Var entries and convert numbers. No dictionary/key
 * escapes. Identifier intern returns an independent String owner. Keep keys,
 * entries and shell alive through the actual closure and release keys after.
 * LIVE live-v2/sdk-replay-v2:14 writes,13 refusals,42 history steps; all42
 * restored official voices/mode dictionaries match file. All255 masks and
 * partial-key cleanup are isolated-test covered, not live refcount traces.
 * This is not permission to pass arbitrary borrowed dictionaries to host APIs. */
sv_error_t sv_thunk_invoke_voice_fields(const void* table,const SvThunkVar* self,
                                      const sv_voice_info_t* voice,uint32_t mask,SvThunkVar* out) {
    static const char* keys[]={"paramLoudness","paramTension","paramBreathiness","paramGender",
                              "paramToneShift","consonantStrength","singers","spacing"};
    static const uint32_t flags[]={SV_VOICE_F_LOUDNESS,SV_VOICE_F_TENSION,SV_VOICE_F_BREATHINESS,SV_VOICE_F_GENDER,
                                   SV_VOICE_F_TONE_SHIFT,SV_VOICE_F_CONSONANT,SV_VOICE_F_SINGERS,SV_VOICE_F_SPACING};
    const float values[]={voice->loudnessDb,voice->tension,voice->breathiness,voice->gender,
                          voice->toneShift,voice->consonantStrength,0.0f,voice->stereoSpacing};
    SvThunkEntry entries[sizeof(flags)/sizeof(flags[0])];
    int count=0;sv_error_t status=SV_ERR_NOT_READY;
    for(size_t i=0;i<sizeof(flags)/sizeof(flags[0]);i++) {
        if(!(mask&flags[i]))continue;
        uintptr_t key=sv_thunk_intern_id(keys[i]);
        if(!key)goto done;
        SvThunkVar value;
        if(flags[i]==SV_VOICE_F_SINGERS)sv_thunk_var_number(&value,voice->numSingers);
        else sv_thunk_var_double(&value,(double)values[i],0);
        entries[count++]=(SvThunkEntry){key,value.tag,value.value};
    }
    {
        SvThunkRawWrapper dictionary={SV_VA_WRAPPER_VT,0,(uintptr_t)entries,count,count};
        void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(&dictionary,0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
        if(typed!=&dictionary){status=SV_ERR_INTERNAL;goto done;}
        SvThunkVar argument={SV_THUNK_TAG_OBJECT,(uintptr_t)&dictionary};
        status=sv_thunk_invoke(table,self,&argument,1,out);
    }
done:
    for(int i=count-1;i>=0;i--)((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&entries[i].id);
    return status;
}

static sv_error_t sv_thunk_wrap_at(SvThunkVar* out_var, void* raw,
                                 SvThunkRawWrapper* wrap, SvThunkObjectLinks* links) {
    if (!raw || !sv_is_host_object(raw, sizeof(uintptr_t)) || !out_var) return SV_ERR_INVALID_ARG;
    /* build the full shell first so cast1 can yield the binding base */
    links->handle = (SvThunkHandle){0};
    links->handle.vt = SV_VA_HANDLE_VTABLE;
    links->handle.cell = (uintptr_t)&links->cell;
    links->token[0] = 0; links->token[1] = 1;
    links->handle.token = (uintptr_t)links->token;
    links->cell = (uintptr_t)raw;
    /* 24B entry layout from pushEntry24: {id, var.tag, var.value} - the value
     * field holds the handle pointer directly; getObject reads it in place. */
    links->entry = (SvThunkEntry){0, SV_THUNK_TAG_OBJECT, (uintptr_t)&links->handle};
    wrap->vt = SV_VA_WRAPPER_VT;
    wrap->f8 = 0;
    wrap->entries = (uintptr_t)&links->entry;
    wrap->capacity = 1;
    wrap->count = 1;
    SvHostDynamicCastFn cast = (SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    void* base = cast(wrap, 0, (void*)SV_TD_JEFUHNTJ, (void*)SV_TD_MIDUYS, 0);
    if (!base) return SV_ERR_INTERNAL;
    if (!s_ptrId) s_ptrId = sv_thunk_intern_id("__ptr__");
    if (!s_ptrId) return SV_ERR_INTERNAL;
    links->entry.id = s_ptrId;
    sv_thunk_var_object(out_var, wrap);
    return SV_OK;
}

sv_error_t sv_thunk_wrap_object(SvThunkVar* out_var, void* raw) {
    static SvThunkObjectLinks links;
    return sv_thunk_wrap_at(out_var, raw, &s_synthetic_wrapper, &links);
}

/* RV build131585 selection-controller-v1: official MainEditorView setters
 * need distinct self and target wrappers at the same time. Calling the legacy
 * single static-shell helper twice aliases them. The shared initializer above
 * now also supports call-local storage; no host heap/refcount ownership is
 * assigned to either borrowed argument, and neither can escape this call.
 * The method helper transfers its owned result to its caller. The setter
 * helper below accepts only VOID and cleans unexpected owned results. */
/* LIVE same batch live-v2:53 normal C calls see distinct wrapper/cell and
 * raw self/target onGUI50972, including two cold SDK env setups. Isolated
 * production test covers a nested call plus legacy wrap without aliasing,
 * unexpected result cleanup and rejection of borrowed-result aliases.
 * This does not migrate the older single-static-wrapper consumers.
 * RV object-creation-v1/c-live-v4 + c-replay-v1 additionally covers NUMBER
 * addTrack/addGroupReference results and successful consumed model transfer.
 * Borrowed self/argument shells are valid only for non-copying input paths;
 * SV.create copies optional argv[1] and requires a real owned host wrapper. */
sv_error_t sv_thunk_invoke_object_method(const void* table, void* raw_self, void* raw_argument, SvThunkVar* out) {
    if (!out) return SV_ERR_NULL_PTR;
    *out = (SvThunkVar){0};
    SvThunkRawWrapper wrappers[2] = {0};
    SvThunkObjectLinks links[2] = {0};
    SvThunkVar self = {0}, argument = {0}, result = {0};
    sv_error_t status = sv_thunk_wrap_at(&self, raw_self, &wrappers[0], &links[0]);
    if (status != SV_OK) return status;
    status = sv_thunk_wrap_at(&argument, raw_argument, &wrappers[1], &links[1]);
    if (status != SV_OK) return status;
    status = sv_thunk_invoke(table, &self, &argument, 1, &result);
    /* An unexpected borrowed-argument alias is never an owned result. */
    if (result.tag == SV_THUNK_TAG_OBJECT &&
        (result.value == (uintptr_t)&wrappers[0] || result.value == (uintptr_t)&wrappers[1]))
    {
        /* A borrowed stack shell must never escape or enter native cleanup. */
        return SV_ERR_INTERNAL;
    }
    *out = result;
    return status;
}

sv_error_t sv_thunk_invoke_object_setter(const void* table, void* raw_self, void* raw_argument) {
    SvThunkVar result = {0};
    sv_error_t status = sv_thunk_invoke_object_method(table, raw_self, raw_argument, &result);
    if (status == SV_OK && result.tag != SV_THUNK_TAG_VOID) status = SV_ERR_INTERNAL;
    const sv_error_t cleanup = sv_thunk_native_release(&result);
    return status == SV_OK ? cleanup : status;
}
