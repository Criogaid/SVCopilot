/* bridge.c — SVCopilot HostBridge adapter over the native thunk invoker.
 *
 * The MCP server's HostBridge contract (host-session.ts) speaks small op
 * commands: {op:"root"} / {op:"call",handle?,method,args} / {op:"free",
 * handle} / {op:"ping"}. This module implements them on top of the generic
 * invoker (sv_thunk.c) with an in-process handle registry: handles are
 * opaque generation tokens for slots holding object var values from thunks.
 *
 * Mapping rules:
 *  - args numbers -> int32 var when representable, otherwise double var
 *  - args strings -> borrowed UTF-8; sv_thunk_invoke owns native String copies
 *  - returned model objects -> {__handle__: id, __type__: class} records
 *  - untyped native dictionaries -> recursively encoded JSON objects
 *  - number/int64/double/string/array results -> plain JSON values
 */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>
#include "../../core/sv_bridge_json.h"

typedef struct {
    uintptr_t value;      /* one owned native OBJECT reference */
    char type[40];        /* "Class" from the method table name */
    bool used;
    int token;           /* last issued ID; survives free/reset/rollback */
    unsigned callback_id;
    void* callback_env;
    uint64_t callback_epoch;
} BridgeHandle;

/* RV LIVE-READ build131585: captures/revalidation-20261018/handle-identity-v1/
 * baseline-v1 reproduces stale reads/free after reuse/reload; live-v1 verifies
 * stale bare/qualified receivers, stale args and harmless stale free across
 * 520 allocation lifetimes and same-copy reload (3143 RPC, 2105 checks).
 * Tokens distinguish registry allocations; exhaustion/full512 capacity have
 * isolated test_bridge_json.c coverage, not live maximum-capacity evidence;
 * native weak target validity after model deletion remains unverified.
 * Registry lookup and native ownership operations stay on the GUI thread. */
static BridgeHandle s_handles[BRIDGE_MAX_HANDLES + 1];
static char s_argStrings[BRIDGE_MAX_ARGS][BRIDGE_ARG_STRING_BYTES];
static void bridge_callback_cleanup(BridgeHandle* handle);
static bool bridge_callback_usable(BridgeHandle* handle);
static void bridge_results_reset(void);

static BridgeHandle* bridge_handle_lookup(int token) {
    int slot = bridge_handle_slot(token);
    if (slot < 1 || !s_handles[slot].used || s_handles[slot].token != token) return NULL;
    return &s_handles[slot];
}

static int bridge_handle_new(uintptr_t value, const char* type) {
    /* reuse if already mapped */
    for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) {
        if (s_handles[i].used && s_handles[i].value == value) {
            if (type && type[0]) snprintf(s_handles[i].type, sizeof(s_handles[i].type), "%s", type);
            return s_handles[i].token;
        }
    }
    for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) {
        if (!s_handles[i].used) {
            int token = bridge_handle_next_token(i, s_handles[i].token);
            if (token < 1) continue; /* this slot's generation is exhausted */
            SvThunkVar source = {SV_THUNK_TAG_OBJECT, value}, owned = {0};
            if (sv_thunk_native_copy(&owned, &source) != SV_OK) return -1;
            s_handles[i].used = true;
            s_handles[i].value = owned.value;
            s_handles[i].token = token;
            s_handles[i].callback_id=0;s_handles[i].callback_env=NULL;
            snprintf(s_handles[i].type, sizeof(s_handles[i].type), "%s", type ? type : "Unknown");
            return token;
        }
    }
    return -1;
}

/* Internal cleanup takes a slot; wire free must pass exact token lookup. Never
 * erase the last-issued token on native release, project reset or rollback. */
static void bridge_handle_free_slot(int h) {
    if (!s_handles[h].used) return;
    if(s_handles[h].callback_id)bridge_callback_cleanup(&s_handles[h]);
    SvThunkVar owned = {SV_THUNK_TAG_OBJECT, s_handles[h].value};
    if (sv_thunk_native_release(&owned) == SV_OK) {
        s_handles[h].used = false;
        s_handles[h].value = 0;
        s_handles[h].type[0] = 0;
        s_handles[h].callback_id=0;s_handles[h].callback_env=NULL;
    }
}

static void bridge_handle_free(int token) {
    if (bridge_handle_lookup(token)) bridge_handle_free_slot(bridge_handle_slot(token));
}

/* One GUI-thread checkpoint spans both result-tree and envelope encoding.
 * Rollback releases only owners allocated since it; it never undoes a host
 * method or releases a handle the caller could already hold. */
typedef struct {
    bool used[BRIDGE_MAX_HANDLES + 1];
    char type[BRIDGE_MAX_HANDLES + 1][sizeof(s_handles[0].type)];
} BridgeHandleCheckpoint;
static void bridge_handles_checkpoint(BridgeHandleCheckpoint* checkpoint) {
    for (int h = 1; h <= BRIDGE_MAX_HANDLES; h++) {
        checkpoint->used[h] = s_handles[h].used;
        if (s_handles[h].used) memcpy(checkpoint->type[h], s_handles[h].type, sizeof(s_handles[h].type));
    }
}
static void bridge_handles_rollback(const BridgeHandleCheckpoint* checkpoint) {
    for (int h = 1; h <= BRIDGE_MAX_HANDLES; h++) {
        if (!checkpoint->used[h] && s_handles[h].used) bridge_handle_free_slot(h);
        else if (checkpoint->used[h] && s_handles[h].used)
            memcpy(s_handles[h].type, checkpoint->type[h], sizeof(s_handles[h].type));
    }
}

static void bridge_reset_main(void* unused) {
    (void)unused;
    bridge_results_reset();
    for (int h = 1; h <= BRIDGE_MAX_HANDLES; h++) bridge_handle_free_slot(h);
}

/* Project replacement invalidates every live bridge object. Native wrapper
 * destruction and registry access must remain on the GUI thread. */
void bridge_handles_reset(void) {
    sv_run_on_main_thread(bridge_reset_main, NULL);
}

static yyjson_mut_val* bridge_result_value(yyjson_mut_doc* doc, const SvThunkVar* r,
                                          const char* ret_class, unsigned depth,
                                          size_t* remaining_elements, bool* too_large) {
    switch (sv_thunk_result_kind(r)) {
    case SV_THUNK_BOOL: return yyjson_mut_bool(doc, sv_thunk_bool_value(r));
    case SV_THUNK_NUMBER:
        if (r->tag == SV_THUNK_TAG_DOUBLE) return yyjson_mut_real(doc, sv_thunk_double_value(r));
        if (r->tag == SV_THUNK_TAG_INT64) return yyjson_mut_sint(doc, (int64_t)r->value);
        return yyjson_mut_int(doc, sv_thunk_number_value(r));
    case SV_THUNK_STRING: {
        const char* chars = r->value ? (const char*)r->value : "";
        size_t len = strnlen(chars, BRIDGE_RESULT_MAX_BYTES + 1);
        if (len > BRIDGE_RESULT_MAX_BYTES) { *too_large = true; return NULL; }
        return yyjson_mut_strn(doc, chars, len);
    }
    case SV_THUNK_OBJECT: {
        /* RV build131585 pitch-controls-v1: getPitchControl returns a family
         * of siblings. Resolve the live model, never infer its subtype from
         * the caller or the catalogue's former fixed Point label. Result and
         * its weak model wrapper stay owned throughout this GUI callback.
         * legacy-live-v2 reproduces2 mistyped Curve returns; fixed-live-v2 /
         * fixed-replay-v1 validates38 return types and bare scalar getters.
         * Curve getPoints still exceeds the existing shared wire limits. */
        if (ret_class && !strcmp(ret_class, "PitchControl")) {
            void* model = sv_thunk_probe_wrapper((void*)r->value);
            if (!model || !sv_memory_readable(model, sizeof(uintptr_t))) return NULL;
            SvHostDynamicCastFn cast = (SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
            void* point = cast(model, 0, (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_PITCH_CONTROL_POINT, 0);
            void* curve = cast(model, 0, (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_PITCH_CONTROL_CURVE, 0);
            if ((point != NULL) == (curve != NULL)) return NULL;
            ret_class = curve ? "PitchControlCurve" : "PitchControlPoint";
        }
        /* RV build131585: ordinary dictionaries and model wrappers share
         * SV_VA_WRAPPER_VT. Structured-reads native evidence verifies the
         * 24B property entries; BC2FA0 identifies raw models through __ptr__.
         * Known model return classes keep their handle contract. For untyped
         * results, detect the weak-handle property before treating a shared
         * DynamicObject as a dictionary. Read only while its owner is alive. */
        /* The catalogue's absent return class reaches this encoder as the
         * literal "Unknown" at the top level, and NULL in nested values. */
        if ((!ret_class || !strcmp(ret_class, "Unknown")) &&
            sv_memory_readable((void*)r->value, SV_WRAPPER_ACCESS_BYTES) &&
            *(const uintptr_t*)r->value == SV_VA_WRAPPER_VT) {
            const SvThunkRawWrapper* object = (const SvThunkRawWrapper*)r->value;
            int32_t count = object->count;
            if (count < 0 || object->capacity < count) return NULL;
            if (count > BRIDGE_RESULT_MAX_ELEMENTS) { *too_large = true; return NULL; }
            if (count && !sv_memory_readable((void*)object->entries, sizeof(SvThunkEntry) * (size_t)count)) return NULL;
            const SvThunkEntry* entries = (const SvThunkEntry*)object->entries;
            bool model_wrapper = false;
            for (int32_t i = 0; i < count; i++) {
                const char* key = (const char*)entries[i].id;
                if (!key) return NULL;
                size_t bytes = strnlen(key, BRIDGE_RESULT_MAX_BYTES + 1);
                if (bytes > BRIDGE_RESULT_MAX_BYTES) { *too_large = true; return NULL; }
                if (bytes == sizeof("__ptr__") - 1 && !memcmp(key, "__ptr__", bytes) &&
                    entries[i].tag == SV_THUNK_TAG_OBJECT &&
                    sv_memory_readable((void*)entries[i].value, sizeof(uintptr_t)) &&
                    *(const uintptr_t*)entries[i].value == SV_VA_HANDLE_VTABLE) {
                    model_wrapper = true;
                    break;
                }
            }
            if (!model_wrapper) {
                if (depth >= BRIDGE_RESULT_MAX_DEPTH || (size_t)count > *remaining_elements) {
                    *too_large = true; return NULL;
                }
                *remaining_elements -= (size_t)count;
                yyjson_mut_val* value = yyjson_mut_obj(doc);
                if (!value) return NULL;
                for (int32_t i = 0; i < count; i++) {
                    const char* key = (const char*)entries[i].id;
                    if (yyjson_mut_obj_get(value, key)) return NULL;
                    SvThunkVar field = {entries[i].tag, entries[i].value};
                    yyjson_mut_val* name = yyjson_mut_str(doc, key);
                    yyjson_mut_val* child = bridge_result_value(doc, &field, NULL, depth + 1,
                                                               remaining_elements, too_large);
                    if (!name || !child || !yyjson_mut_obj_add(value, name, child)) return NULL;
                }
                return value;
            }
        }
        int h = bridge_handle_new(r->value, ret_class ? ret_class : "Unknown");
        if (h < 0) return NULL;
        yyjson_mut_val* value = yyjson_mut_obj(doc);
        if (!yyjson_mut_obj_add_int(doc, value, "__handle__", h)) return NULL;
        if (ret_class && !yyjson_mut_obj_add_str(doc, value, "__type__", bridge_handle_lookup(h)->type)) return NULL;
        return value;
    }
    case SV_THUNK_ARRAY: {
        /* RV 2026-10-18: official getAllPoints returns arrays of [blick,value].
         * The previous flat-only encoder rejected all7 nonempty sample curves
         * (sample-curves-v1). Bound recursion and total work, including cycles;
         * preserve the byte limit applied after full JSON escaping. */
        if (depth >= BRIDGE_RESULT_MAX_DEPTH) { *too_large = true; return NULL; }
        if (!sv_memory_readable((void*)r->value, SV_ARRAY_ACCESS_BYTES)) return NULL;
        uintptr_t els = *(uintptr_t*)(r->value + SV_ARRAY_FIELD_ELEMENTS);
        int32_t count = *(int32_t*)(r->value + SV_ARRAY_FIELD_COUNT);
        if (count > BRIDGE_RESULT_MAX_ELEMENTS ||
            (count >= 0 && (size_t)count > *remaining_elements)) { *too_large = true; return NULL; }
        if (count < 0 || (count && !sv_memory_readable((void*)els, sizeof(SvThunkVar) * (size_t)count))) return NULL;
        *remaining_elements -= (size_t)count;
        yyjson_mut_val* array = yyjson_mut_arr(doc);
        if (!array) return NULL;
        for (int32_t i = 0; i < count; i++) {
            SvThunkVar element;
            memcpy(&element, (const void*)(els + sizeof(element) * (size_t)i), sizeof(element));
            yyjson_mut_val* value = bridge_result_value(doc, &element, NULL, depth + 1,
                                                       remaining_elements, too_large);
            if (!value || !yyjson_mut_arr_append(array, value)) return NULL;
        }
        return array;
    }
    case SV_THUNK_NULL:
    case SV_THUNK_VOID: return yyjson_mut_null(doc);
    default: return NULL;
    }
}

static size_t bridge_encode_result(char* out, size_t max, const SvThunkVar* r,
                                    const char* ret_class) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    if (!doc) return BRIDGE_ENCODING_ERROR;
    bool too_large = false;
    BridgeHandleCheckpoint checkpoint;
    bridge_handles_checkpoint(&checkpoint);
    size_t remaining_elements = BRIDGE_RESULT_MAX_ELEMENTS;
    yyjson_mut_val* value = bridge_result_value(doc, r, ret_class, 0, &remaining_elements, &too_large);
    size_t len = value ? bridge_write_json(out, max, value)
                       : too_large ? BRIDGE_OVERFLOW : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    /* An error response exposes no new handles; roll back their references. */
    if (len == BRIDGE_OVERFLOW || len == BRIDGE_ENCODING_ERROR)
        bridge_handles_rollback(&checkpoint);
    return len;
}


static sv_error_t bridge_owned_value(yyjson_val* value,SvThunkVar* out) {
    *out=(SvThunkVar){0};
    if(yyjson_is_str(value))return sv_thunk_value_string(out,yyjson_get_str(value));
    if(yyjson_is_null(value)){*out=(SvThunkVar){SV_THUNK_TAG_NULL,0};return SV_OK;}
    if(yyjson_is_bool(value)){*out=(SvThunkVar){SV_THUNK_TAG_BOOL,yyjson_get_bool(value)};return SV_OK;}
    if(yyjson_is_num(value)) {
        if(yyjson_is_int(value)) {
            if(yyjson_is_uint(value)&&yyjson_get_uint(value)>INT64_MAX)return SV_ERR_INVALID_ARG;
            int64_t integer=yyjson_get_sint(value);
            if(integer>=INT32_MIN&&integer<=INT32_MAX)sv_thunk_var_number(out,(int32_t)integer);
            else *out=(SvThunkVar){SV_THUNK_TAG_INT64,(uintptr_t)integer};
            return SV_OK;
        }
        double n=yyjson_get_num(value);
        if(!isfinite(n))return SV_ERR_INVALID_ARG;
        if(n>=INT32_MIN&&n<=INT32_MAX&&trunc(n)==n)sv_thunk_var_number(out,(int32_t)n);
        else sv_thunk_var_double(out,n,0);
        return SV_OK;
    }
    yyjson_val* token=yyjson_obj_get(value,"__handle__");
    if(token) {
        BridgeHandle* handle=bridge_handle_lookup(bridge_json_get_handle(token));
        if(!handle||(handle->callback_id&&!bridge_callback_usable(handle)))return SV_ERR_INVALID_ARG;
        SvThunkVar borrowed={SV_THUNK_TAG_OBJECT,handle->value};
        return sv_thunk_native_copy(out,&borrowed);
    }
    bool array=yyjson_is_arr(value);
    sv_error_t status=sv_thunk_value_container(out,array);
    if(status!=SV_OK)return status;
    size_t i,count;yyjson_val *key,*child;
    if(array) {
        yyjson_arr_foreach(value,i,count,child) {
            SvThunkVar owned={0};status=bridge_owned_value(child,&owned);
            if(status==SV_OK)status=sv_thunk_value_insert(out,NULL,&owned);
            sv_error_t cleanup=sv_thunk_native_release(&owned);if(status==SV_OK)status=cleanup;
            if(status!=SV_OK)break;
        }
    } else {
        yyjson_obj_foreach(value,i,count,key,child) {
            SvThunkVar owned={0};status=bridge_owned_value(child,&owned);
            if(status==SV_OK)status=sv_thunk_value_insert(out,yyjson_get_str(key),&owned);
            sv_error_t cleanup=sv_thunk_native_release(&owned);if(status==SV_OK)status=cleanup;
            if(status!=SV_OK)break;
        }
    }
    if(status!=SV_OK)sv_thunk_native_release(out);
    return status;
}

static void bridge_release_args(SvThunkVar* args,unsigned owned) {
    for(int i=BRIDGE_MAX_ARGS-1;i>=0;i--)if(owned&(1u<<i))sv_thunk_native_release(&args[i]);
}

static int bridge_parse_args(yyjson_val* params, SvThunkVar* args, int max_args,unsigned* owned) {
    *owned=0;
    yyjson_val* array = yyjson_obj_get(params, "args");
    if (!array) return 0;
    if (!bridge_validate_arguments(array) || yyjson_arr_size(array) > (size_t)max_args) return -1;
    size_t i, count;
    yyjson_val* value;
    yyjson_arr_foreach(array, i, count, value) {
        if (yyjson_is_str(value)) {
            if (!bridge_copy_string(value, s_argStrings[i], sizeof(s_argStrings[i]))) return -1;
            args[i].tag = SV_THUNK_TAG_STRING;
            args[i].value = (uintptr_t)s_argStrings[i];
        } else if (yyjson_is_bool(value)) {
            args[i]=(SvThunkVar){SV_THUNK_TAG_BOOL,yyjson_get_bool(value)};
        } else if (yyjson_is_num(value)) {
            if (yyjson_is_int(value)) {
                if (yyjson_is_uint(value) && yyjson_get_uint(value) > INT64_MAX) goto failed;
                int64_t integer = yyjson_get_sint(value);
                if (integer >= INT32_MIN && integer <= INT32_MAX)
                    sv_thunk_var_number(&args[i], (int32_t)integer);
                else
                    args[i] = (SvThunkVar){SV_THUNK_TAG_INT64, (uintptr_t)integer};
                continue;
            }
            double number = yyjson_get_num(value);
            if (!isfinite(number)) return -1;
            if (number >= INT32_MIN && number <= INT32_MAX && trunc(number) == number)
                sv_thunk_var_number(&args[i], (int32_t)number);
            else
                sv_thunk_var_double(&args[i], number, (int)i);
        } else if (yyjson_is_obj(value)&&yyjson_obj_get(value,"__handle__")) {
            int handle = bridge_json_get_handle(yyjson_obj_get(value, "__handle__"));
            BridgeHandle* entry = bridge_handle_lookup(handle);
            if (!entry||(entry->callback_id&&!bridge_callback_usable(entry))) goto failed;
            sv_thunk_var_object(&args[i], (void*)entry->value);
        } else if(yyjson_is_arr(value)||yyjson_is_obj(value)||yyjson_is_null(value)) {
            if(bridge_owned_value(value,&args[i])!=SV_OK)goto failed;
            *owned|=1u<<i;
        } else {
            goto failed;
        }
    }
    return (int)yyjson_arr_size(array);
failed:
    bridge_release_args(args,*owned);*owned=0;return -1;
}

typedef struct {
    char method[BRIDGE_METHOD_BYTES];
    const char* ret_type;   /* explicit return class override (root getters) */
    SvThunkVar args[BRIDGE_MAX_ARGS];
    int argc;
    int handle;
    bool retain_result;
    int result_token;
    char out[BRIDGE_RESULT_MAX_BYTES + 1];
    size_t len;
    int rc_code;
    char rc_msg[160];
} BridgeCallCtx;

static bool bridge_ensure_session_ready(void) {
    if (!sv_session_env()) {
        if (sv_session_begin() != SV_OK) return false;
    }
    void* env = sv_session_env();
    if (!env || !is_valid_ptr(env)) return false;
    void* doc = *(void**)((uintptr_t)env + SV_ENV_FIELD_DOCUMENT);
    if (!doc || !is_valid_ptr(doc)) {
        if (sv_session_wire() != SV_OK) return false;
    }
    doc = *(void**)((uintptr_t)env + SV_ENV_FIELD_DOCUMENT);
    return doc && is_valid_ptr(doc);
}

#include "sv_bridge_results.h"
#include "sv_bridge_callbacks.h"

static void bridge_call_main_cb(void* param) {
    BridgeCallCtx* bc = (BridgeCallCtx*)param;
    const SvThunkTableEntry* entry = NULL;
    BridgeHandle* receiver = bridge_handle_lookup(bc->handle);
    if (bc->handle >= 0 && !receiver) {
        bc->rc_code = -32004;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "bad handle %d", bc->handle);
        return;
    }
    char full[160];               /* type(40) + '.' + method(96) fits whole */
    /* SVCopilot sends bare method names with a handle; resolve "Class.method"
     * from the handle's registered type. No handle -> "SV." prefix or a
     * caller-supplied full name both work. */
    if (receiver && !strchr(bc->method, '.')) {
        if (strcmp(receiver->type, "Unknown") == 0) {
            bc->rc_code = -32606;
            snprintf(bc->rc_msg, sizeof(bc->rc_msg),
                     "handle %d class unknown; use the full 'Class.method' name", bc->handle);
            return;
        }
        snprintf(full, sizeof(full), "%s.%s", receiver->type, bc->method);
    } else {
        snprintf(full, sizeof(full), "%.95s", bc->method);
        if (!strchr(full, '.')) snprintf(full, sizeof(full), "SV.%s", bc->method);
    }
    for (int i = 0; i < sv_thunk_table_count; i++) {
        if (strcmp(sv_thunk_tables[i].name, full) == 0) { entry = &sv_thunk_tables[i]; break; }
    }
    if (!entry) {
        bc->rc_code = -32601;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "unknown method %.120s", full);
        return;
    }
    /* RV build131585: SV.create BODY accepts1..2 (static-replay-v2 in
     * pitch-control-mutations-v1). Check inclusive bounds before session/native
     * entry; factory-arity-v1/live-v2/replay-v1 verifies4 global factories and
     *2 safe argc0/3 refusals, typed defaults/getters and owned handle release.
     * Other catalogue facts preserved; no universal factory coercion proof. */
    if (!sv_thunk_arity_accepts(entry, bc->argc)) {
        bc->rc_code = -32002;
        if (entry->arity_min == entry->arity_max)
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d args, got %d",
                     bc->method, entry->arity_min, bc->argc);
        else
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d..%d args, got %d",
                     bc->method, entry->arity_min, entry->arity_max, bc->argc);
        return;
    }
    SvThunkVar selfVar;
    if (bc->handle < 0) {
        if (!bridge_ensure_session_ready()) {
            bc->rc_code = -32003;
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "host document not ready");
            return;
        }
        void* sv = sv_thunk_env_sv_wrapper();
        if (!sv) { bc->rc_code = -32003; snprintf(bc->rc_msg, sizeof(bc->rc_msg), "no SV wrapper"); return; }
        sv_thunk_var_object(&selfVar, sv);
    } else {
        if (!receiver) {
            bc->rc_code = -32004;
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "bad handle %d", bc->handle);
            return;
        }
        /* Registry owns a native wrapper; self borrows it for this call. */
        sv_thunk_var_object(&selfVar, (void*)receiver->value);
    }
    SvThunkVar result = { 0, 0 };
    sv_error_t rc = sv_thunk_invoke((const void*)entry->table, &selfVar, bc->args, bc->argc, &result);
    if (rc != SV_OK) {
        bc->rc_code = -32005;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "invoke rc=%d tag=%llx",
                 (int)rc, (unsigned long long)result.tag);
        sv_thunk_native_release(&result); /* recognized partial result only */
        return;
    }
    /* returned class for typing: use catalog "Class." prefix of the SAME class
     * when the method returns self-type objects is not knowable here; use
     * inferReturnedHandleType on the MCP side from the method name. */
    char cls[40] = "Unknown";
    if (entry->ret) snprintf(cls, sizeof(cls), "%s", entry->ret);
    else if (bc->ret_type) snprintf(cls, sizeof(cls), "%s", bc->ret_type);
    if(bc->retain_result) {
        bc->result_token=bridge_results_store(&result,cls);
        if(bc->result_token>0)
            bc->len=(size_t)snprintf(bc->out,sizeof(bc->out),"{\"__result__\":%d}",bc->result_token);
        else bc->len=BRIDGE_ENCODING_ERROR;
    } else bc->len = bridge_encode_result(bc->out, sizeof(bc->out), &result, cls);
    /* JSON owns encoded text; object handles retained their own reference,
     * including objects inside an array. Only release the owned outer result. */
    if (sv_thunk_native_release(&result) != SV_OK) {
        bc->rc_code = -32603;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "result cleanup failed");
        return;
    }
    if (bc->len == BRIDGE_OVERFLOW) {
        bc->rc_code = -32006;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "resultTooLarge");
    } else if (bc->len == BRIDGE_ENCODING_ERROR) {
        bc->rc_code = -32603;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "result encoding failed");
    }
}

static void bridge_dispatch_main(const char* op, yyjson_val* params,
                                   char* out_response, size_t max_response_len, const char* req_id) {
    if(!strcmp(op,"callback.create")||!strcmp(op,"callback.poll")) {
        bridge_callback_dispatch(op,params,out_response,max_response_len,req_id);return;
    }
    if(!strcmp(op,"result.read")||!strcmp(op,"result.free")) {
        bridge_results_dispatch(!strcmp(op,"result.read")?"bridge.result.read":"bridge.result.free",
                                params,out_response,max_response_len,req_id);return;
    }
    if (strcmp(op, "ping") == 0) {
        bridge_ok(out_response, max_response_len, req_id, "{\"pong\":true}");
        return;
    }
    if (strcmp(op, "free") == 0) {
        int h = bridge_json_get_handle(yyjson_obj_get(params, "handle"));
        if (h < 1) {
            bridge_err(out_response, max_response_len, req_id, -32004, "bad handle");
            return;
        }
        bridge_handle_free(h);
        bridge_ok(out_response, max_response_len, req_id, "{\"freed\":true}");
        return;
    }
    if (strcmp(op, "root") == 0) {
        if (!bridge_ensure_session_ready()) {
            bridge_err(out_response, max_response_len, req_id, -32003, "host document not ready");
            return;
        }
        BridgeHandleCheckpoint checkpoint;
        bridge_handles_checkpoint(&checkpoint);
        /* four root getters, arity 0, all against the SV wrapper */
        static const struct { const char* method; const char* key; const char* type; } roots[] = {
            { "SV.getProject", "project", "Project" },
            { "SV.getArrangement", "arrangement", "Arrangement" },
            { "SV.getMainEditor", "mainEditor", "MainEditor" },
            { "SV.getPlayback", "playback", "PlaybackControl" },
        };
        struct { char method[96]; char out[128]; bool ok; } results[4] = { 0 };
        struct RootCtx { int idx; } rc = { 0 };
        (void)rc;
        /* run sequentially on the main thread via one callback per root */
        for (int i = 0; i < 4; i++) {
            BridgeCallCtx bc = { 0 };
            snprintf(bc.method, sizeof(bc.method), "%s", roots[i].method);
            bc.ret_type = roots[i].type;
            bc.argc = 0;
            bc.handle = -1;
            bridge_call_main_cb(&bc);
            results[i].ok = (bc.rc_code == 0);
            if (results[i].ok) snprintf(results[i].out, sizeof(results[i].out), "%.120s", bc.out);
            else snprintf(results[i].out, sizeof(results[i].out), "null");
        }
        char buf[720];
        snprintf(buf, sizeof(buf),
                 "{\"project\":%s,\"arrangement\":%s,\"mainEditor\":%s,\"playback\":%s}",
                 results[0].out, results[1].out, results[2].out, results[3].out);
        if (!bridge_ok(out_response, max_response_len, req_id, buf)) bridge_handles_rollback(&checkpoint);
        return;
    }
    if (strcmp(op, "index") == 0) {
        /* the MCP surface only indexes the global QUARTER constant (the
         * Lua bridge resolved obj[field]; no handle = globals table) */
        if (yyjson_equals_str(yyjson_obj_get(params, "field"), "QUARTER")) {
            bridge_ok(out_response, max_response_len, req_id, "705600000");
        } else {
            bridge_err(out_response, max_response_len, req_id, -32602, "unsupported index field");
        }
        return;
    }
    if (strcmp(op, "call") == 0) {
        /* stack ctx: the RPC accept loop is single-threaded (serial per connection,
         * adapter main.c) and the call below is synchronous, so no reentrancy */
        BridgeCallCtx bc;
        memset(&bc, 0, sizeof(bc));
        bc.handle = -1;
        yyjson_val* retain=yyjson_obj_get(params,"retainResult");
        if(retain&&!yyjson_is_bool(retain)) {
            bridge_err(out_response,max_response_len,req_id,-32602,"retainResult must be boolean");return;
        }
        bc.retain_result=yyjson_get_bool(retain);
        if(bc.retain_result&&!bridge_results_available()) {
            bridge_err(out_response,max_response_len,req_id,-32006,"result cursor capacity exhausted before invocation");return;
        }
        if (!bridge_copy_string(yyjson_obj_get(params, "method"), bc.method, sizeof(bc.method)) || !bc.method[0]) {
            bridge_err(out_response, max_response_len, req_id, -32602, "params.method must be a nonempty, bounded string without NUL");
            return;
        }
        unsigned owned_args=0;
        bc.argc = bridge_parse_args(params, bc.args, BRIDGE_MAX_ARGS,&owned_args);
        if (bc.argc < 0) {
            bridge_err(out_response, max_response_len, req_id, -32602, "invalid or oversized argument tree, string or handle");
            return;
        }
        yyjson_val* handle = yyjson_obj_get(params, "handle");
        if (handle) {
            bc.handle = bridge_json_get_handle(handle);
            if (!bridge_handle_lookup(bc.handle)) {
                bridge_release_args(bc.args,owned_args);
                bridge_err(out_response, max_response_len, req_id, -32004, "bad handle");
                return;
            }
        }
        BridgeHandleCheckpoint checkpoint;
        bridge_handles_checkpoint(&checkpoint);
        if (!sv_run_on_main_thread(bridge_call_main_cb, &bc)) {
            bridge_release_args(bc.args,owned_args);
            bridge_err(out_response, max_response_len, req_id, -32000, "dispatchFailed");
            return;
        }
        bridge_release_args(bc.args,owned_args);
        if (bc.rc_code != 0) {
            if(bc.result_token>0)bridge_results_free(bc.result_token);
            bridge_handles_rollback(&checkpoint);
            bridge_err(out_response, max_response_len, req_id, bc.rc_code, bc.rc_msg);
            return;
        }
        if (!bridge_ok(out_response, max_response_len, req_id, bc.out)) {
            if(bc.result_token>0)bridge_results_free(bc.result_token);
            bridge_handles_rollback(&checkpoint);
        }
        return;
    }
    bridge_err(out_response, max_response_len, req_id, -32601, "unknown bridge op");
}

typedef struct {
    const char* op;
    yyjson_val* params;
    char* response;
    size_t capacity;
    const char* id;
} BridgeDispatch;

static void bridge_dispatch_main_cb(void* param) {
    BridgeDispatch* call = (BridgeDispatch*)param;
    bridge_dispatch_main(call->op, call->params, call->response, call->capacity, call->id);
}

void bridge_dispatch_parsed(const char* op, yyjson_val* params,
                           char* response, size_t capacity, const char* id) {
    /* This also serializes root/free/argument lookup with project replacement.
     * The parsed document remains alive until synchronous dispatch completes. */
    BridgeDispatch call = {op, params, response, capacity, id};
    if (!sv_run_on_main_thread(bridge_dispatch_main_cb, &call))
        bridge_err(response, capacity, id, -32000, "dispatchFailed");
}
