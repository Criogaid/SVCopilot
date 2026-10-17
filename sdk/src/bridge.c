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
#include <string.h>

/* ---- request parsing via jsmn (vendored MIT single-header lexer) ----
 * Replaces the former strstr/strchr hand lexer, which could not see object
 * boundaries (the __handle__ cross-object bleed) or string escapes. */
#define JSMN_STATIC
#include "jsmn.h"

#define BRIDGE_MAX_TOKENS 96

typedef struct {
    jsmntok_t toks[BRIDGE_MAX_TOKENS];
    int count;
} BridgeJson;

static bool bridge_json_parse(BridgeJson* j, const char* json) {
    jsmn_parser p;
    jsmn_init(&p);
    int r = jsmn_parse(&p, json, strlen(json), j->toks, BRIDGE_MAX_TOKENS);
    j->count = (r > 0) ? r : 0;
    return r > 0 && j->toks[0].type == JSMN_OBJECT;
}

static bool tok_streq(const char* js, const jsmntok_t* t, const char* s) {
    size_t len = (size_t)(t->end - t->start);
    return strlen(s) == len && strncmp(js + t->start, s, len) == 0;
}

/* textual nesting depth (containers only); O(n^2) at n<=96 is nothing */
static int tok_depth(const BridgeJson* j, int idx) {
    int d = 0;
    for (int c = 0; c < j->count; c++) {
        if (c == idx || j->toks[c].type == JSMN_STRING || j->toks[c].type == JSMN_PRIMITIVE) continue;
        if (j->toks[c].start <= j->toks[idx].start && j->toks[idx].end <= j->toks[c].end) d++;
    }
    return d;
}

/* value token following a "key" string token at the given depth, or -1 */
static int tok_key_value(const BridgeJson* j, const char* js, int depth, const char* key) {
    for (int i = 1; i < j->count - 1; i++) {   /* a value always follows */
        if (j->toks[i].type == JSMN_STRING && tok_depth(j, i) == depth && tok_streq(js, &j->toks[i], key))
            return i + 1;
    }
    return -1;
}

/* decode a JSON string slice (t) into dst (cap max); returns length or -1 */
static int bridge_unescape(char* dst, size_t max, const char* js, const jsmntok_t* t) {
    size_t n = 0;
    const char* src = js + t->start;
    size_t len = (size_t)(t->end - t->start);
    for (size_t r = 0; r < len && n < max - 1; r++) {
        char ch = src[r];
        if (ch == '\\' && r + 1 < len) {
            char e = src[++r];
            switch (e) {
            case 'n': ch = '\n'; break;
            case 't': ch = '\t'; break;
            case 'r': ch = '\r'; break;
            case 'b': ch = '\b'; break;
            case 'f': ch = '\f'; break;
            case 'u': {
                unsigned cp = 0;
                for (int k = 0; k < 4 && r + 1 < len; k++) {
                    char h = src[++r];
                    unsigned v;
                    if (h >= '0' && h <= '9') v = (unsigned)(h - '0');
                    else if (h >= 'a' && h <= 'f') v = (unsigned)(h - 'a' + 10);
                    else if (h >= 'A' && h <= 'F') v = (unsigned)(h - 'A' + 10);
                    else v = 0;
                    cp = (cp << 4) | v;
                }
                if (cp < 0x80) { ch = (char)cp; break; }
                if (cp < 0x800) {
                    if (n + 2 >= max - 1) return -1;
                    dst[n++] = (char)(0xC0 | (cp >> 6));
                    dst[n++] = (char)(0x80 | (cp & 0x3F));
                } else if (cp < 0xD800 || (cp >= 0xE000 && cp < 0x10000)) {
                    if (n + 3 >= max - 1) return -1;
                    dst[n++] = (char)(0xE0 | (cp >> 12));
                    dst[n++] = (char)(0x80 | ((cp >> 6) & 0x3F));
                    dst[n++] = (char)(0x80 | (cp & 0x3F));
                } else {
                    ch = '?';   /* lone surrogate: no pairing support */
                    break;
                }
                continue;
            }
            default: ch = e; break;   /* \" \\ \/ and unknown */
            }
        }
        dst[n++] = ch;
    }
    dst[n] = 0;
    return (int)n;
}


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

static int bridge_json_get_handle(const char* json, const char* key);   /* jsmn impl below */

static void bridge_ok(char* out, size_t max, const char* id, const char* result_json) {
    snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, result_json);
}

static void bridge_err(char* out, size_t max, const char* id, int code, const char* msg) {
    snprintf(out, max, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"%s\"}}",
             id, code, msg);
}


/* Append src to out as a JSON-escaped string body (no quotes).
 * Returns bytes written, or (size_t)-1 when it does not fit. */
#define BRIDGE_OVERFLOW ((size_t)-1)
static size_t bridge_json_escape(char* out, size_t max, const char* s) {
    size_t n = 0;
    if (max == 0) return BRIDGE_OVERFLOW;
    for (const unsigned char* c = (const unsigned char*)(s ? s : ""); *c; c++) {
        char esc[8]; size_t w;
        switch (*c) {
        case '"':  esc[0] = '\\'; esc[1] = '"';  w = 2; break;
        case '\\': esc[0] = '\\'; esc[1] = '\\'; w = 2; break;
        case '\n': esc[0] = '\\'; esc[1] = 'n';  w = 2; break;
        case '\r': esc[0] = '\\'; esc[1] = 'r';  w = 2; break;
        case '\t': esc[0] = '\\'; esc[1] = 't';  w = 2; break;
        case '\b': esc[0] = '\\'; esc[1] = 'b';  w = 2; break;
        case '\f': esc[0] = '\\'; esc[1] = 'f';  w = 2; break;
        default:
            if (*c < 0x20) {   /* control chars -> \u00XX */
                static const char hex[] = "0123456789abcdef";
                esc[0] = '\\'; esc[1] = 'u'; esc[2] = '0'; esc[3] = '0';
                esc[4] = hex[*c >> 4]; esc[5] = hex[*c & 0xF]; w = 6;
            } else {
                if (n + 1 >= max) return BRIDGE_OVERFLOW;
                out[n++] = (char)*c;
                continue;
            }
        }
        if (n + w >= max) return BRIDGE_OVERFLOW;
        memcpy(out + n, esc, w);
        n += w;
    }
    if (n >= max) return BRIDGE_OVERFLOW;
    out[n] = 0;
    return n;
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
        if (max < 2) { n = BRIDGE_OVERFLOW; break; }
        out[0] = '"';
        size_t w = bridge_json_escape(out + 1, max - 2, chars);
        if (w == BRIDGE_OVERFLOW) { n = BRIDGE_OVERFLOW; break; }
        out[1 + w] = '"';
        n = w + 2;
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
            else if (ek == SV_THUNK_STRING) {
                if (n + 2 >= max) return BRIDGE_OVERFLOW;
                size_t w = bridge_json_escape(out + n + 1, max - n - 2, (const char*)ev.value);
                if (w == BRIDGE_OVERFLOW) return BRIDGE_OVERFLOW;
                out[n] = '"'; out[n + 1 + w] = '"'; n += w + 2;
            }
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

static bool bridge_json_get_method(const char* json, char* out, size_t max);   /* jsmn impl below */

/* ---- jsmn implementations (parse once, answer handle/method/args) ---- */
static int bridge_json_get_handle(const char* json, const char* key) {
    BridgeJson j;
    if (!bridge_json_parse(&j, json)) return -1;
    int depth_of_params = -1;
    int v = tok_key_value(&j, json, 1, "params");   /* envelope-level "params" key */
    if (v > 0 && j.toks[v].type != JSMN_PRIMITIVE) depth_of_params = tok_depth(&j, v);
    int kv = tok_key_value(&j, json, (depth_of_params > 0) ? depth_of_params + 1 : 1, key);
    if (kv < 0 || j.toks[kv].type != JSMN_PRIMITIVE) return -1;
    const char* p = json + j.toks[kv].start;
    size_t len = (size_t)(j.toks[kv].end - j.toks[kv].start);
    char buf[24];
    if (len >= sizeof(buf)) return -1;
    memcpy(buf, p, len); buf[len] = 0;
    return (int)strtol(buf, NULL, 10);
}

static bool bridge_json_get_method(const char* json, char* out, size_t max) {
    BridgeJson j;
    if (!bridge_json_parse(&j, json)) return false;
    int v = tok_key_value(&j, json, 1, "params");
    if (v <= 0) return false;
    int d = tok_depth(&j, v);   /* params object depth; its keys sit one deeper */
    int kv = tok_key_value(&j, json, d + 1, "method");
    if (kv < 0 || j.toks[kv].type != JSMN_STRING) return false;
    return bridge_unescape(out, max, json, &j.toks[kv]) > 0;
}

static int bridge_parse_args(const char* json, SvThunkVar* args, int max_args) {
    BridgeJson j;
    if (!bridge_json_parse(&j, json)) return -1;
    int pv = tok_key_value(&j, json, 1, "params");
    if (pv <= 0) return 0;
    int v = tok_key_value(&j, json, tok_depth(&j, pv) + 1, "args");   /* params.args */
    if (v < 0 || j.toks[v].type != JSMN_ARRAY) return 0;
    int dArgs = tok_depth(&j, v);
    int argc = 0;
    for (int i = 0; i < j.count && argc < max_args; i++) {
        /* direct elements only: right depth AND textually inside the args array
         * (params-level sibling keys like "handle" share the depth) */
        if (tok_depth(&j, i) != dArgs + 1) continue;
        if (j.toks[i].start < j.toks[v].start || j.toks[i].end > j.toks[v].end) continue;
        const jsmntok_t* t = &j.toks[i];
        if (t->type == JSMN_STRING) {
            if (bridge_unescape(s_argStrings[argc], sizeof(s_argStrings[0]), json, t) < 0) return -1;
            args[argc].tag = SV_THUNK_TAG_STRING;
            args[argc].value = (uintptr_t)s_argStrings[argc];
            argc++;
        } else if (t->type == JSMN_PRIMITIVE) {
            const char* p = json + t->start;
            if (*p == 't' || *p == 'f') {
                sv_thunk_var_number(&args[argc], (*p == 't') ? 1 : 0);
            } else {
                char buf[64];
                size_t len = (size_t)(t->end - t->start);
                if (len >= sizeof(buf)) return -1;
                memcpy(buf, p, len); buf[len] = 0;
                char* endp = NULL;
                double d = strtod(buf, &endp);
                if (endp == buf) return -1;
                if (d == (double)(long long)d && d > -9.0e15 && d < 9.0e15)
                    sv_thunk_var_number(&args[argc], (int32_t)(long long)d);
                else
                    sv_thunk_var_double(&args[argc], d, argc);
            }
            argc++;
        } else if (t->type == JSMN_OBJECT) {
            /* object arg: only {"__handle__": N} is meaningful; keys sit one deeper */
            int dObj = tok_depth(&j, i);
            int kv = tok_key_value(&j, json, dObj + 1, "__handle__");
            if (kv > 0 && j.toks[kv].type == JSMN_PRIMITIVE) {
                int h = atoi(json + j.toks[kv].start);
                if (h >= 1 && h <= BRIDGE_MAX_HANDLES && s_handles[h].used) {
                    sv_thunk_var_object(&args[argc], (void*)s_handles[h].value);
                    argc++;
                } else {
                    return -1;
                }
            }
            /* object without __handle__: skipped (arity check will catch it) */
        } else {
            return -1;   /* arrays are not valid thunk args today */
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
    char out[16384];              /* adapter response buffer is 64KB; 16KB covers large arrays */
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
    }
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
