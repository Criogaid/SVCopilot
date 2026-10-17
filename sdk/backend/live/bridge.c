/* bridge.c — SVCopilot HostBridge adapter over the native thunk invoker.
 *
 * The MCP server's HostBridge contract (host-session.ts) speaks small op
 * commands: {op:"root"} / {op:"call",handle?,method,args} / {op:"free",
 * handle} / {op:"ping"}. This module implements them on top of the generic
 * invoker (sv_thunk.c) with an in-process handle registry: handles are
 * registry slots holding object var values returned by thunks.
 *
 * Mapping rules:
 *  - args numbers -> int32 var when representable, otherwise double var
 *  - args strings -> borrowed UTF-8; sv_thunk_invoke owns native String copies
 *  - returned object vars -> {__handle__: id, __type__: class} records
 *  - number/int64/double/string/array results -> plain JSON values
 */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>
#include "../../third_party/yyjson/yyjson.h"
#define BRIDGE_MAX_HANDLES 512
#define BRIDGE_MAX_ARGS 8
#define BRIDGE_METHOD_BYTES 96
#define BRIDGE_ARG_STRING_BYTES 256
/* Contract and boundary tests: docs/BRIDGE_JSON.md. Excludes the final NUL. */
#define BRIDGE_RESULT_MAX_BYTES 2048
#define BRIDGE_RESULT_MAX_ELEMENTS 512
#define BRIDGE_OVERFLOW ((size_t)-1)
#define BRIDGE_ENCODING_ERROR ((size_t)-2)

typedef struct {
    uintptr_t value;      /* object wrapper pointer (var.value) */
    char type[40];        /* "Class" from the method table name */
    bool used;
} BridgeHandle;

/* Handles are 1-based positive safe integers; slot 0 is reserved/unused
 * because SVCopilot validates handleId >= 1 (host-session.ts:295). */
static BridgeHandle s_handles[BRIDGE_MAX_HANDLES + 1];
static char s_argStrings[BRIDGE_MAX_ARGS][BRIDGE_ARG_STRING_BYTES];

static int bridge_handle_new(uintptr_t value, const char* type) {
    /* reuse if already mapped */
    for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) {
        if (s_handles[i].used && s_handles[i].value == value) {
            if (type && type[0]) snprintf(s_handles[i].type, sizeof(s_handles[i].type), "%s", type);
            return i;
        }
    }
    for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) {
        if (!s_handles[i].used) {
            s_handles[i].used = true;
            s_handles[i].value = value;
            snprintf(s_handles[i].type, sizeof(s_handles[i].type), "%s", type ? type : "Unknown");
            return i;
        }
    }
    return -1;
}

/* The writer owns JSON escaping, UTF-8 checks and number formatting. */
static size_t bridge_write_json(char* out, size_t max, yyjson_mut_val* value) {
    size_t len = 0;
    char* json = yyjson_mut_val_write(value, 0, &len);
    if (!json) return BRIDGE_ENCODING_ERROR;
    size_t result = len < max ? len : BRIDGE_OVERFLOW;
    if (len < max) memcpy(out, json, len + 1);
    free(json);
    return result;
}

static void bridge_err(char* out, size_t max, const char* id, int code, const char* msg) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_val* error = yyjson_mut_obj(doc);
    bool ok = yyjson_mut_obj_add_str(doc, root, "jsonrpc", "2.0")
        && yyjson_mut_obj_add_val(doc, root, "id", yyjson_mut_raw(doc, id))
        && yyjson_mut_obj_add_int(doc, error, "code", code)
        && yyjson_mut_obj_add_str(doc, error, "message", msg)
        && yyjson_mut_obj_add_val(doc, root, "error", error);
    size_t len = ok ? bridge_write_json(out, max, root) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    if (len == BRIDGE_ENCODING_ERROR || len == BRIDGE_OVERFLOW) {
        /* Allocation-free fallback; never publish a truncated JSON document. */
        const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603,\"message\":\"response encoding failed\"}}";
        if (max >= sizeof(fallback)) memcpy(out, fallback, sizeof(fallback));
        else if (max) out[0] = 0;
    }
}

static void bridge_ok(char* out, size_t max, const char* id, const char* result_json) {
    int len = snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, result_json);
    if (len < 0 || (size_t)len >= max) bridge_err(out, max, id, -32006, "resultTooLarge");
}

static yyjson_mut_val* bridge_result_value(yyjson_mut_doc* doc, const SvThunkVar* r,
                                          const char* ret_class, bool allow_array, bool* too_large) {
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
        int h = bridge_handle_new(r->value, ret_class ? ret_class : "Unknown");
        if (h < 0) return NULL;
        yyjson_mut_val* value = yyjson_mut_obj(doc);
        if (!yyjson_mut_obj_add_int(doc, value, "__handle__", h)) return NULL;
        if (ret_class && !yyjson_mut_obj_add_str(doc, value, "__type__", s_handles[h].type)) return NULL;
        return value;
    }
    case SV_THUNK_ARRAY: {
        if (!allow_array || !sv_memory_readable((void*)r->value, 0x20)) return NULL;
        uintptr_t els = *(uintptr_t*)(r->value + 0x10);
        int32_t count = *(int32_t*)(r->value + 0x1C);
        if (count > BRIDGE_RESULT_MAX_ELEMENTS) { *too_large = true; return NULL; }
        if (count < 0 || (count && !sv_memory_readable((void*)els, sizeof(SvThunkVar) * (size_t)count))) return NULL;
        yyjson_mut_val* array = yyjson_mut_arr(doc);
        if (!array) return NULL;
        for (int32_t i = 0; i < count; i++) {
            SvThunkVar element;
            memcpy(&element, (const void*)(els + sizeof(element) * (size_t)i), sizeof(element));
            yyjson_mut_val* value = bridge_result_value(doc, &element, NULL, false, too_large);
            if (!value || !yyjson_mut_arr_append(array, value)) return NULL;
        }
        return array;
    }
    case SV_THUNK_VOID: return yyjson_mut_null(doc);
    default: return NULL;
    }
}

static size_t bridge_encode_result(char* out, size_t max, const SvThunkVar* r,
                                    const char* ret_class) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    if (!doc) return BRIDGE_ENCODING_ERROR;
    bool too_large = false;
    yyjson_mut_val* value = bridge_result_value(doc, r, ret_class, true, &too_large);
    size_t len = value ? bridge_write_json(out, max, value)
                       : too_large ? BRIDGE_OVERFLOW : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    return len;
}

static bool bridge_copy_string(yyjson_val* value, char* out, size_t max) {
    const char* str = yyjson_get_str(value);
    size_t len = yyjson_get_len(value);
    if (!str || len >= max || memchr(str, 0, len)) return false;
    memcpy(out, str, len + 1);
    return true;
}

static int bridge_json_get_handle(yyjson_val* value) {
    if (!yyjson_is_num(value)) return -1;
    double number = yyjson_get_num(value);
    if (number < 1 || number > BRIDGE_MAX_HANDLES || trunc(number) != number) return -1;
    return (int)number;
}

static int bridge_parse_args(yyjson_val* params, SvThunkVar* args, int max_args) {
    yyjson_val* array = yyjson_obj_get(params, "args");
    if (!array) return 0;
    if (!yyjson_is_arr(array) || yyjson_arr_size(array) > (size_t)max_args) return -1;
    size_t i, count;
    yyjson_val* value;
    yyjson_arr_foreach(array, i, count, value) {
        if (yyjson_is_str(value)) {
            if (!bridge_copy_string(value, s_argStrings[i], sizeof(s_argStrings[i]))) return -1;
            args[i].tag = SV_THUNK_TAG_STRING;
            args[i].value = (uintptr_t)s_argStrings[i];
        } else if (yyjson_is_bool(value)) {
            sv_thunk_var_number(&args[i], yyjson_get_bool(value) ? 1 : 0);
        } else if (yyjson_is_num(value)) {
            double number = yyjson_get_num(value);
            if (!isfinite(number)) return -1;
            if (number >= INT32_MIN && number <= INT32_MAX && trunc(number) == number)
                sv_thunk_var_number(&args[i], (int32_t)number);
            else
                sv_thunk_var_double(&args[i], number, (int)i);
        } else if (yyjson_is_obj(value)) {
            int handle = bridge_json_get_handle(yyjson_obj_get(value, "__handle__"));
            if (handle < 1 || !s_handles[handle].used) return -1;
            sv_thunk_var_object(&args[i], (void*)s_handles[handle].value);
        } else {
            return -1;
        }
    }
    return (int)yyjson_arr_size(array);
}

typedef struct {
    char method[BRIDGE_METHOD_BYTES];
    const char* ret_type;   /* explicit return class override (root getters) */
    SvThunkVar args[BRIDGE_MAX_ARGS];
    int argc;
    int handle;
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

static void bridge_call_main_cb(void* param) {
    BridgeCallCtx* bc = (BridgeCallCtx*)param;
    const SvThunkTableEntry* entry = NULL;
    char full[160];               /* type(40) + '.' + method(96) fits whole */
    /* SVCopilot sends bare method names with a handle; resolve "Class.method"
     * from the handle's registered type. No handle -> "SV." prefix or a
     * caller-supplied full name both work. */
    if (bc->handle >= 1 && bc->handle <= BRIDGE_MAX_HANDLES && s_handles[bc->handle].used
        && !strchr(bc->method, '.')) {
        snprintf(full, sizeof(full), "%s.%s", s_handles[bc->handle].type, bc->method);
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
    if (entry->arity >= 0 && bc->argc != entry->arity) {
        bc->rc_code = -32002;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d args, got %d",
                 bc->method, entry->arity, bc->argc);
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
        if (bc->handle < 1 || bc->handle > BRIDGE_MAX_HANDLES || !s_handles[bc->handle].used) {
            bc->rc_code = -32004;
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "bad handle %d", bc->handle);
            return;
        }
        /* rebuild a synthetic wrapper for the stored raw object: handles store
         * var values (wrapper pointers); pass them straight through. */
        sv_thunk_var_object(&selfVar, (void*)s_handles[bc->handle].value);
    }
    SvThunkVar result = { 0, 0 };
    sv_error_t rc = sv_thunk_invoke((const void*)entry->table, &selfVar, bc->args, bc->argc, &result);
    if (rc != SV_OK) {
        bc->rc_code = -32005;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "invoke rc=%d tag=%llx",
                 (int)rc, (unsigned long long)result.tag);
        return;
    }
    /* returned class for typing: use catalog "Class." prefix of the SAME class
     * when the method returns self-type objects is not knowable here; use
     * inferReturnedHandleType on the MCP side from the method name. */
    char cls[40] = "Unknown";
    if (entry->ret) snprintf(cls, sizeof(cls), "%s", entry->ret);
    else if (bc->ret_type) snprintf(cls, sizeof(cls), "%s", bc->ret_type);
    bc->len = bridge_encode_result(bc->out, sizeof(bc->out), &result, cls);
    if (bc->len == BRIDGE_OVERFLOW) {
        bc->rc_code = -32006;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "resultTooLarge");
    } else if (bc->len == BRIDGE_ENCODING_ERROR) {
        bc->rc_code = -32603;
        snprintf(bc->rc_msg, sizeof(bc->rc_msg), "result encoding failed");
    }
}

static void bridge_dispatch_parsed(const char* op, yyjson_val* params,
                                   char* out_response, size_t max_response_len, const char* req_id) {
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
        s_handles[h].used = false;
        bridge_ok(out_response, max_response_len, req_id, "{\"freed\":true}");
        return;
    }
    if (strcmp(op, "root") == 0) {
        if (!bridge_ensure_session_ready()) {
            bridge_err(out_response, max_response_len, req_id, -32003, "host document not ready");
            return;
        }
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
        bridge_ok(out_response, max_response_len, req_id, buf);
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
        if (!bridge_copy_string(yyjson_obj_get(params, "method"), bc.method, sizeof(bc.method)) || !bc.method[0]) {
            bridge_err(out_response, max_response_len, req_id, -32602, "params.method must be a nonempty, bounded string without NUL");
            return;
        }
        bc.argc = bridge_parse_args(params, bc.args, BRIDGE_MAX_ARGS);
        if (bc.argc < 0) {
            bridge_err(out_response, max_response_len, req_id, -32602, "params.args must contain bounded strings without NUL, finite numbers, booleans or live handle objects");
            return;
        }
        yyjson_val* handle = yyjson_obj_get(params, "handle");
        if (handle) {
            bc.handle = bridge_json_get_handle(handle);
            if (bc.handle < 1 || !s_handles[bc.handle].used) {
                bridge_err(out_response, max_response_len, req_id, -32004, "bad handle");
                return;
            }
        }
        if (!sv_run_on_main_thread(bridge_call_main_cb, &bc)) {
            bridge_err(out_response, max_response_len, req_id, -32000, "dispatchFailed");
            return;
        }
        if (bc.rc_code != 0) {
            bridge_err(out_response, max_response_len, req_id, bc.rc_code, bc.rc_msg);
            return;
        }
        bridge_ok(out_response, max_response_len, req_id, bc.out);
        return;
    }
    bridge_err(out_response, max_response_len, req_id, -32601, "unknown bridge op");
}

void bridge_dispatch(const char* op, const char* json_request,
                     char* out_response, size_t max_response_len) {
    yyjson_doc* doc = yyjson_read(json_request, strlen(json_request), 0);
    if (!doc) {
        bridge_err(out_response, max_response_len, "null", -32700, "invalid JSON");
        return;
    }
    yyjson_val* root = yyjson_doc_get_root(doc);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* params = yyjson_obj_get(root, "params");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    char* encoded_id = id && valid_id ? yyjson_val_write(id, 0, NULL) : NULL;
    const char* req_id = encoded_id ? encoded_id : "null";
    if (!yyjson_is_obj(root) || !valid_id)
        bridge_err(out_response, max_response_len, req_id, -32600, "request must be an object with a string, number or null id");
    else if (id && !encoded_id)
        bridge_err(out_response, max_response_len, "null", -32603, "id encoding failed");
    else if (!yyjson_is_obj(params))
        bridge_err(out_response, max_response_len, req_id, -32602, "params must be an object");
    else
        bridge_dispatch_parsed(op, params, out_response, max_response_len, req_id);
    free(encoded_id);
    yyjson_doc_free(doc);
}
