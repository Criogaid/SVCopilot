/* bridge.c — SVCopilot HostBridge adapter over the native thunk invoker.
 *
 * The MCP server's HostBridge contract (host-session.ts) speaks small op
 * commands: {op:"root"} / {op:"call",handle?,method,args} / {op:"free",
 * handle} / {op:"ping"}. This module implements them on top of the generic
 * invoker (sv_thunk.c) with an in-process handle registry: handles are
 * registry slots holding object var values returned by thunks.
 *
 * Mapping rules:
 *  - args numbers -> int var (integral) or double var (fractional)
 *  - args strings -> string var (CharPointer of the parsed JSON buffer)
 *  - returned object vars -> {__handle__: id, __type__: class} records
 *  - number/int64/double/string/array results -> plain JSON values
 */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define BRIDGE_MAX_HANDLES 512
#define BRIDGE_MAX_ARGS 8

typedef struct {
    uintptr_t value;      /* object wrapper pointer (var.value) */
    char type[40];        /* "Class" from the method table name */
    bool used;
} BridgeHandle;

/* Handles are 1-based positive safe integers; slot 0 is reserved/unused
 * because SVCopilot validates handleId >= 1 (host-session.ts:295). */
static BridgeHandle s_handles[BRIDGE_MAX_HANDLES + 1];
static char s_argStrings[BRIDGE_MAX_ARGS][256];   /* backing for string args */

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

static int bridge_json_get_handle(const char* json, const char* key) {
    char pattern[80];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* scope = strstr(json, "\"params\"");
    const char* p = strstr(scope ? scope : json, pattern);
    if (!p) return -1;
    p += strlen(pattern);
    while (*p == ' ' || *p == ':' || *p == ' ') p++;
    long v = strtol(p, NULL, 10);
    return (int)v;
}

static void bridge_ok(char* out, size_t max, const char* id, const char* result_json) {
    snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, result_json);
}

static void bridge_err(char* out, size_t max, const char* id, int code, const char* msg) {
    snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"%s\"}}",
             id, code, msg);
}

/* Encode one SvThunkVar result into a compact JSON string appended to out. */
static size_t bridge_encode_result(char* out, size_t max, const SvThunkVar* r,
                                   const char* ret_class) {
    SvThunkKind kind = sv_thunk_result_kind(r);
    size_t n = 0;
    switch (kind) {
    case SV_THUNK_NUMBER:
        if (r->tag == SV_THUNK_TAG_DOUBLE)
            n = (size_t)snprintf(out, max, "%.10g", sv_thunk_double_value(r));
        else
            n = (size_t)snprintf(out, max, "%d", sv_thunk_number_value(r));
        break;
    case SV_THUNK_STRING: {
        const char* chars = (const char*)r->value;
        n = (size_t)snprintf(out, max, "\"%s\"", chars ? chars : "");
        break;
    }
    case SV_THUNK_OBJECT: {
        int h = bridge_handle_new(r->value, ret_class ? ret_class : "Unknown");
        if (h < 0) { n = (size_t)snprintf(out, max, "null"); break; }
        n = (size_t)snprintf(out, max, "{\"__handle__\":%d,\"__type__\":\"%s\"}",
                             h, s_handles[h].type);
        break;
    }
    case SV_THUNK_ARRAY: {
        uintptr_t arr = r->value;
        uintptr_t els = 0; int32_t cnt = 0;
        if (arr > 0x10000 && arr < 0x7FFFFFFFFFFF) {
            els = *(uintptr_t*)(arr + 0x10);
            cnt = *(int32_t*)(arr + 0x1C);
            if (cnt < 0 || cnt > 512) cnt = 0;
            if (!(els > 0x10000 && els < 0x7FFFFFFFFFFF)) { els = 0; cnt = 0; }
        }
        n = (size_t)snprintf(out, max, "[");
        for (int i = 0; i < cnt && n < max - 64; i++) {
            SvThunkVar ev;
            ev.tag = *(uintptr_t*)(els + 16*i);
            ev.value = *(uintptr_t*)(els + 16*i + 8);
            if (i) out[n++] = ',';
            SvThunkKind ek = sv_thunk_result_kind(&ev);
            if (ek == SV_THUNK_NUMBER && ev.tag == SV_THUNK_TAG_DOUBLE)
                n += (size_t)snprintf(out + n, max - n, "%.10g", sv_thunk_double_value(&ev));
            else if (ek == SV_THUNK_NUMBER)
                n += (size_t)snprintf(out + n, max - n, "%d", sv_thunk_number_value(&ev));
            else if (ek == SV_THUNK_STRING)
                n += (size_t)snprintf(out + n, max - n, "\"%s\"", (const char*)ev.value);
            else if (ek == SV_THUNK_OBJECT) {
                int h = bridge_handle_new(ev.value, "Unknown");
                n += (size_t)snprintf(out + n, max - n,
                                      h >= 0 ? "{\"__handle__\":%d}" : "null", h);
            } else
                n += (size_t)snprintf(out + n, max - n, "null");
        }
        n += (size_t)snprintf(out + n, max - n, "]");
        break;
    }
    case SV_THUNK_VOID:
    default:
        n = (size_t)snprintf(out, max, "null");
        break;
    }
    return n;
}

/* Find the PARAMS "method":"..." (skip the JSON-RPC envelope method). */
static bool bridge_json_get_method(const char* json, char* out, size_t max) {
    const char* p = strstr(json, "\"params\"");
    if (!p) return false;
    p = strstr(p, "\"method\"");
    if (!p) return false;
    p = strchr(p + 8, '"');
    if (!p) return false;
    p++;
    size_t n = 0;
    while (p[n] && p[n] != '"' && n < max - 1) { out[n] = p[n]; n++; }
    out[n] = 0;
    return n > 0;
}

/* Parse "args":[...] into thunk vars. Numbers may be fractional -> double. */
static int bridge_parse_args(const char* json, SvThunkVar* args, int max_args) {
    const char* scope = strstr(json, "\"params\"");
    const char* p = strstr(scope ? scope : json, "\"args\"");
    if (!p) return 0;
    p = strchr(p + 6, '[');
    if (!p) return 0;
    p++;
    int argc = 0;
    while (*p && *p != ']' && argc < max_args) {
        while (*p == ' ' || *p == ',') p++;
        if (*p == ']') break;
        if (*p == '"') {
            p++;
            size_t n = 0;
            while (p[n] && p[n] != '"' && n < sizeof(s_argStrings[0]) - 1) {
                s_argStrings[argc][n] = p[n]; n++;
            }
            s_argStrings[argc][n] = 0;
            args[argc].tag = SV_THUNK_TAG_STRING;
            args[argc].value = (uintptr_t)s_argStrings[argc];
            argc++;
            p += n + 1;
        } else if (*p == 't' || *p == 'f') {
            sv_thunk_var_number(&args[argc], (*p == 't') ? 1 : 0);
            argc++;
            while (*p && *p != ',' && *p != ']') p++;
        } else if (*p == '{') {
            const char* hp = strstr(p, "\"__handle__\"");
            if (hp) {
                while (*hp && (*hp < '0' || *hp > '9')) hp++;
                int h = atoi(hp);
                if (h >= 1 && h <= BRIDGE_MAX_HANDLES && s_handles[h].used) {
                    sv_thunk_var_object(&args[argc], (void*)s_handles[h].value);
                    argc++;
                } else {
                    return -1;
                }
            }
            int depth = 0;
            while (*p) {
                if (*p == '{') depth++;
                else if (*p == '}') {
                    depth--;
                    if (depth == 0) { p++; break; }
                }
                p++;
            }
        } else {
            char* endp = NULL;
            double d = strtod(p, &endp);
            if (endp == p) return -1;
            if (d == (double)(long long)d && d > -9.0e15 && d < 9.0e15)
                sv_thunk_var_number(&args[argc], (int32_t)(long long)d);
            else
                sv_thunk_var_double(&args[argc], d, argc);
            argc++;
            p = endp;
        }
    }
    return argc;
}

typedef struct {
    char method[96];
    const char* ret_type;   /* explicit return class override (root getters) */
    SvThunkVar args[BRIDGE_MAX_ARGS];
    int argc;
    int handle;
    char out[2048];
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
}

void bridge_dispatch(const char* op, const char* json_request,
                     char* out_response, size_t max_response_len, const char* req_id) {
    if (strcmp(op, "ping") == 0) {
        bridge_ok(out_response, max_response_len, req_id, "{\"pong\":true}");
        return;
    }
    if (strcmp(op, "free") == 0) {
        int h = bridge_json_get_handle(json_request, "handle");
        if (h >= 1 && h <= BRIDGE_MAX_HANDLES) s_handles[h].used = false;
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
        if (strstr(json_request, "\"QUARTER\"")) {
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
        if (!bridge_json_get_method(json_request, bc.method, sizeof(bc.method))) {
            bridge_err(out_response, max_response_len, req_id, -32602, "method required");
            return;
        }
        bc.argc = bridge_parse_args(json_request, bc.args, BRIDGE_MAX_ARGS);
        if (bc.argc < 0) {
            bridge_err(out_response, max_response_len, req_id, -32602, "bad args");
            return;
        }
        int h = bridge_json_get_handle(json_request, "handle");
        if (h >= 0) bc.handle = h;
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
