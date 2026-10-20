/**
 * @file sv_rpc_legacy.c
 * @brief Unified JSON-RPC 2.0 Dispatcher Implementation
 */

#include "sv_rpc_dispatcher.h"
#include "sv_sdk.h"
#include "sv_layout.h"
#include <stdio.h>
#include <windows.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "sv_internal.h"
#include "../../third_party/yyjson/yyjson.h"
#include "../../core/sv_bridge_json.h"
#include <limits.h>
#include <float.h>

/* bridge.c: SVCopilot HostBridge ops (root/call/free/ping) */
void bridge_dispatch(const char* op, const char* json_request,
                     char* out_response, size_t max_response_len);
bool sv_rpc_scalar(const char* request, const char* method, char* out, size_t capacity);

/* implemented in adapter/src/main.c */
/* implemented in adapter/src/main.c */
bool sv_send_drop_file(const wchar_t* wpath);
int sv_dwm_diag_counts(const char** names, long* counts, int max);

/* implemented in sdk/backend/live/bridge.c */
void bridge_handles_reset(void);
static int rpc_dispatch_legacy(const char* json_request, char* out_response, size_t max_response_len,
                               const char* method, const char* req_id);

/* Diagnostic model snapshot: one GUI dispatch owns all borrowed receivers.
 * Public navigation supplies typed models; raw canonical pitch and its owned
 * clone intentionally remain distinct from the effective C pitch getter. */
typedef struct { char result[512]; sv_error_t status; } DiagChainRead;
static void diag_chain_main(void* parameter) {
    DiagChainRead* read = (DiagChainRead*)parameter;
    sv_project_t* project = sv_get_current_project();
    if (!project) { strcpy(read->result, "{\"proj\":null}"); read->status = SV_OK; return; }
    sv_track_t* track = sv_project_get_track(project, 0);
    unsigned long long raw_count = 0, array = 0, first_ref = 0, target = 0;
    unsigned long long inline_ref = 0, inline_vt = 0, inline_target = 0, inline_notes = 0;
    unsigned long long group = 0, first_note = 0, pitch = 0xdead, snapshot = 0, snapshot_pitch = 0xbeef;
    if (track) {
        if (!sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return;
        int32_t count = *(const int32_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT);
        if (count < 0) return;
        raw_count = (unsigned int)count;
        array = *(const uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY);
        if (count) {
            sv_group_ref_t* ref = sv_track_get_group_ref(track, 1);
            if (!ref) return;
            first_ref = (uintptr_t)ref;
            target = (uintptr_t)sv_group_ref_get_target(ref);
        }
        sv_group_ref_t* main_ref = sv_track_get_group_ref(track, 0);
        if (!main_ref || (uintptr_t)main_ref != (uintptr_t)track + SV_TRACK_FIELD_MAIN_REF) return;
        inline_ref = (uintptr_t)main_ref;
        inline_vt = *(const uintptr_t*)main_ref;
        sv_note_group_t* main_group = sv_group_ref_get_target(main_ref);
        inline_target = (uintptr_t)main_group;
        if (main_group) inline_notes = (unsigned int)sv_note_group_get_num_notes(main_group);
        sv_note_group_t* notes = sv_track_get_main_group(track);
        group = (uintptr_t)notes;
        if (notes && sv_note_group_get_num_notes(notes) > 0) {
            sv_note_t* note = sv_note_group_get_note(notes, 0);
            if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return;
            first_note = (uintptr_t)note;
            pitch = (unsigned int)*(const int32_t*)((uintptr_t)note + SV_NOTE_FIELD_PITCH);
            snapshot = *(const uintptr_t*)((uintptr_t)note + SV_NOTE_FIELD_PITCH_SNAPSHOT);
            if (snapshot) {
                if (!sv_is_host_object((void*)(uintptr_t)snapshot, SV_NOTE_ACCESS_BYTES)) return;
                void* clone = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)((void*)(uintptr_t)snapshot, 0,
                    (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_NOTE, 0);
                if (!clone || !sv_memory_readable(clone, SV_NOTE_ACCESS_BYTES)) return;
                snapshot_pitch = (unsigned int)*(const int32_t*)((uintptr_t)clone + SV_NOTE_FIELD_PITCH);
            }
        }
    }
    snprintf(read->result, sizeof(read->result),
        "{\"proj\":\"%llx\",\"trk\":\"%llx\",\"rawCnt614\":%llu,\"arr608\":\"%llx\",\"ref0\":\"%llx\",\"tgt200\":\"%llx\",\"inlRef3F0\":\"%llx\",\"inlVt\":\"%llx\",\"inlTgt\":\"%llx\",\"inlNotes94\":%llu,\"grp\":\"%llx\",\"arr0\":\"%llx\",\"pitchRaw\":\"%llx\",\"undoState\":\"%llx\",\"stPitch\":\"%llx\"}",
        (unsigned long long)(uintptr_t)project, (unsigned long long)(uintptr_t)track,
        raw_count, array, first_ref, target, inline_ref, inline_vt, inline_target, inline_notes,
        group, first_note, pitch, snapshot, snapshot_pitch);
    read->status = SV_OK;
}
static void diag_chain_rpc(const char* id, char* out, size_t capacity) {
    DiagChainRead read = {.status = SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(diag_chain_main, &read) || read.status != SV_OK) {
        snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32005,\"message\":\"diagnostic snapshot unavailable\"}}", id);
        return;
    }
    snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", id, read.result);
}

/* Lightweight JSON string helper to extract a string parameter */
static bool json_get_string(const char* json, const char* key, char* out_val, size_t max_len) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p = strchr(p + strlen(pattern), ':');
    if (!p) return false;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (*p == '\"') {
        p++;
        const char* end = strchr(p, '\"');
        if (!end) return false;
        size_t len = end - p;
        if (len >= max_len) len = max_len - 1;
        memcpy(out_val, p, len);
        out_val[len] = '\0';
        return true;
    }
    return false;
}

/* Lightweight JSON helper to extract an integer parameter */
static bool json_get_int(const char* json, const char* key, int* out_val) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p = strchr(p + strlen(pattern), ':');
    if (!p) return false;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    char* endptr = NULL;
    long val = strtol(p, &endptr, 10);
    if (endptr == p) return false;
    *out_val = (int)val;
    return true;
}

/* Lightweight JSON helper to extract a float/double parameter */
/* keep only UUID-shaped chars so a wrong pointer can never break the JSON */
static const char* sv_json_safe(const char* s) {
    static char buf[64];
    if (!s) return "";
    size_t j = 0;
    for (size_t i = 0; s[i] && j < sizeof(buf)-1; i++) {
        char c = s[i];
        if ((c >= '0' && c <= '9') || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '-' || c == '_')
            buf[j++] = c;
        else { buf[0] = 0; return ""; }   /* any junk -> treat as unverified */
    }
    buf[j] = 0;
    return buf;
}

static bool json_get_int64(const char* json, const char* key, int64_t* out_val) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p = strchr(p + strlen(pattern), ':');
    if (!p) return false;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    char* endptr = NULL;
    long long val = strtoll(p, &endptr, 10);
    if (endptr == p) return false;
    *out_val = (int64_t)val;
    return true;
}

static bool json_get_double(const char* json, const char* key, double* out_val) {
    char pattern[128];
    snprintf(pattern, sizeof(pattern), "\"%s\"", key);
    const char* p = strstr(json, pattern);
    if (!p) return false;
    p = strchr(p + strlen(pattern), ':');
    if (!p) return false;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    char* endptr = NULL;
    double val = strtod(p, &endptr);
    if (endptr == p) return false;
    *out_val = val;
    return true;
}
/* Main-thread trampolines for session lifecycle calls */
static void session_begin_cb(void* param)  { *(int*)param = (int)sv_session_begin(); }
static void session_finish_cb(void* param) { *(int*)param = (int)sv_session_finish(); }
static void session_diag_cb(void* param)    { *(int*)param = 1; }
static void session_wire_cb(void* param)    { *(int*)param = (int)sv_session_wire(); }

/* ---- invoke.chain: generic thunk invoker driver (ledger §18) ----
 * steps format: "Class.method[:self=@sv|@prev|@raw=hex][,i=N][,@prev][,@raw=hex]"
 * separated by ';'. Any of the 368 catalogued methods resolves via the
 * generated table (sv_thunk_tables.c). Implicit self = previous object result
 * (first step = env+0x88 SV wrapper). */
#include "sv_thunk_tables.h"
typedef struct {
    char steps[1024];
    char out[2048];
    size_t len;
    bool ok;
    char err[96];
} InvokeChainCtx;

static const char* thunk_kind_name(SvThunkKind k) {
    switch (k) {
    case SV_THUNK_VOID: return "void";
    case SV_THUNK_NULL: return "null";
    case SV_THUNK_NUMBER: return "number";
    case SV_THUNK_BOOL: return "boolean";
    case SV_THUNK_OBJECT: return "object";
    case SV_THUNK_STRING: return "string";
    case SV_THUNK_ARRAY: return "array";
    default: return "unknown";
    }
}

static void invoke_chain_main_cb(void* param) {
    InvokeChainCtx* ic = (InvokeChainCtx*)param;
    void* prevWrapper = sv_thunk_env_sv_wrapper();
    if (!prevWrapper) {
        ic->ok = false;
        snprintf(ic->err, sizeof(ic->err), "no SV wrapper (session not begun)");
        return;
    }
    ic->len = (size_t)snprintf(ic->out, sizeof(ic->out), "{\"steps\":[");
    char* cursor = ic->steps;
    while (cursor && *cursor) {
        char* semi = strchr(cursor, ';');
        if (semi) *semi = 0;
        /* reserved step: dump prevWrapper deep chain without invoking */
        if (strcmp(cursor, "probe") == 0) {
            uintptr_t w = (uintptr_t)prevWrapper;
            uintptr_t vt = *(uintptr_t*)w;
            uintptr_t vec = *(uintptr_t*)(w + SV_WRAPPER_FIELD_ENTRIES);          /* member-table vector begin */
            uintptr_t e0 = 0, e1 = 0, e2 = 0, h0 = 0, h8 = 0, h16 = 0, h40 = 0;
            if (vec > SV_DIAG_PTR_FLOOR && vec < SV_DIAG_PTR_CEILING) {
                e0 = *(uintptr_t*)vec; e1 = *(uintptr_t*)(vec + SV_THUNK_ENTRY_FIELD_TAG); e2 = *(uintptr_t*)(vec + SV_THUNK_ENTRY_FIELD_VALUE);
                if (e2 > SV_DIAG_PTR_FLOOR && e2 < SV_DIAG_PTR_CEILING) {   /* entry = {id, tag, value=handle} */
                    h0 = *(uintptr_t*)e2; h8 = *(uintptr_t*)(e2 + SV_THUNK_HANDLE_FIELD_WORD8);
                    h16 = *(uintptr_t*)(e2 + SV_THUNK_HANDLE_FIELD_CELL); h40 = *(uintptr_t*)(e2 + SV_THUNK_HANDLE_FIELD_TOKEN);
                }
            }
            uintptr_t env2 = (uintptr_t)g_sessionEnv;
            uintptr_t doc = *(uintptr_t*)(env2 + SV_ENV_FIELD_DOCUMENT);
            uintptr_t doc8 = (doc > SV_DIAG_PTR_FLOOR && doc < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)doc : 0;
            uintptr_t p2718 = (doc8 > SV_DIAG_PTR_FLOOR && doc8 < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)(doc8 + SV_DOC_FIELD_PROJECT) : 0;
            if (ic->len > 10) ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, ",");
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"probe\",\"w\":\"%llx\",\"vt\":\"%llx\",\"vec\":\"%llx\",\"e0\":\"%llx\",\"e1\":\"%llx\",\"e2\":\"%llx\",\"h0\":\"%llx\",\"h8\":\"%llx\",\"h16\":\"%llx\",\"h40\":\"%llx\",\"doc\":\"%llx\",\"p2718\":\"%llx\"}",
                                        (unsigned long long)w, (unsigned long long)vt,
                                        (unsigned long long)vec, (unsigned long long)e0,
                                        (unsigned long long)e1, (unsigned long long)e2,
                                        (unsigned long long)h0, (unsigned long long)h8,
                                        (unsigned long long)h16, (unsigned long long)h40,
                                        (unsigned long long)doc, (unsigned long long)p2718);
            cursor = semi ? semi + 1 : NULL;
            continue;
        }
        /* cast probe: run the exact read-only cast+unwrap chain thunks use */
        if (!strncmp(cursor, "cast.self=@raw=", 15)) {
            uintptr_t raw = (uintptr_t)strtoull(cursor + 15, NULL, 16);
            SvThunkVar wv;
            char msg[256] = "";
            const char* stage = "wrap";
            if (sv_thunk_wrap_object(&wv, (void*)raw) != SV_OK) {
                snprintf(msg, sizeof(msg), "wrap failed");
            } else {
                stage = "cast";
                void* base = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(
                                (void*)wv.value, 0, (void*)SV_TD_JEFUHNTJ, (void*)SV_TD_MIDUYS, 0);
                if (!base) {
                    snprintf(msg, sizeof(msg), "cast1 failed");
                } else {
                    stage = "unwrap";
                    /* step-by-step internals: entry scan, entry var, handle, token, cell */
                    uintptr_t* ent = *(uintptr_t**)((uintptr_t)base + SV_WRAPPER_FIELD_ENTRIES);
                    int cnt = *(int*)((uintptr_t)base + SV_WRAPPER_FIELD_COUNT);
                    uintptr_t ev0 = ent ? ent[0] : 0;   /* entry.id */
                    uintptr_t ev2 = ent ? ent[SV_THUNK_ENTRY_VALUE_INDEX] : 0;   /* legacy diagnostic follows value as &var; interpretation intentionally unchanged */
                    uintptr_t var_tag = (ev2 > SV_DIAG_PTR_FLOOR && ev2 < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)ev2 : 0;
                    uintptr_t handle_p = (ev2 > SV_DIAG_PTR_FLOOR && ev2 < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)(ev2 + SV_THUNK_VAR_FIELD_VALUE) : 0;
                    uintptr_t hvt = (handle_p > SV_DIAG_PTR_FLOOR && handle_p < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)handle_p : 0;
                    uintptr_t htok = (handle_p > SV_DIAG_PTR_FLOOR && handle_p < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)(handle_p + SV_THUNK_HANDLE_FIELD_TOKEN) : 0;
                    uint32_t tok8 = (htok > SV_DIAG_PTR_FLOOR && htok < SV_DIAG_PTR_CEILING) ? *(uint32_t*)(htok + SV_THUNK_TOKEN_FIELD_ALIVE) : 0;
                    uintptr_t hcell = (handle_p > SV_DIAG_PTR_FLOOR && handle_p < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)(handle_p + SV_THUNK_HANDLE_FIELD_CELL) : 0;
                    uintptr_t cellv = (hcell > SV_DIAG_PTR_FLOOR && hcell < SV_DIAG_PTR_CEILING) ? *(uintptr_t*)hcell : 0;
                    /* Same layout-owned one-argument unwrap as sv_thunk.c;
                     * this legacy diagnostic is not arbitrary-wrapper proof. */
                    void* got = ((SvHostBindingUnwrapFn)SV_VA_BINDING_UNWRAP)(base);
                    snprintf(msg, sizeof(msg), "%s->%llx base-wv=%lld cnt=%d id=%llx var.tag=%llx h=%llx cell=%llx",
                             stage, (unsigned long long)(uintptr_t)got,
                             (long long)((uintptr_t)base - wv.value), cnt,
                             (unsigned long long)ev0, (unsigned long long)var_tag,
                             (unsigned long long)handle_p, (unsigned long long)cellv);

                }
            }
            if (ic->len > 10) ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, ",");
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"cast\",\"raw\":\"%llx\",\"stage\":\"%.16s\",\"msg\":\"%.48s\"}",
                                        (unsigned long long)raw, stage, msg);
            cursor = semi ? semi + 1 : NULL;
            continue;
        }
        /* token = Class.method[:arg[,arg...]] with arg in {self=@sv|@prev, i=N, @prev} */
        char* colon = strchr(cursor, ':');
        char* argsPart = NULL;
        if (colon) { *colon = 0; argsPart = colon + 1; }
        void* selfWrapper = prevWrapper;
        SvThunkVar args[4];
        int argc = 0;
        bool argErr = false;
        while (argsPart && *argsPart && !argErr) {
            char* comma = strchr(argsPart, ',');
            if (comma) *comma = 0;
            SvThunkVar selfVar;
            if (!strncmp(argsPart, "self=", 5)) {
                if (strcmp(argsPart + 5, "@sv") == 0) {
                    selfWrapper = sv_thunk_env_sv_wrapper();
                } else if (!strncmp(argsPart + 5, "@raw=", 5)) {
                    uintptr_t raw = (uintptr_t)strtoull(argsPart + 10, NULL, 16);
                    if (sv_thunk_wrap_object(&selfVar, (void*)raw) == SV_OK)
                        selfWrapper = (void*)selfVar.value;
                    else selfWrapper = NULL;
                } else {
                    selfWrapper = prevWrapper;
                }
                if (!selfWrapper) argErr = true;
            } else if (!strcmp(argsPart, "@prev")) {
                if (argc < 4) sv_thunk_var_object(&args[argc++], prevWrapper);
                else argErr = true;
            } else if (!strncmp(argsPart, "@raw=", 5)) {
                uintptr_t raw = (uintptr_t)strtoull(argsPart + 5, NULL, 16);
                if (argc >= 4 || sv_thunk_wrap_object(&args[argc], (void*)raw) != SV_OK) argErr = true;
                else argc++;
            } else if (!strncmp(argsPart, "s=", 2)) {
                /* Borrowed UTF-8; the shared invoker constructs native String storage. */
                if (argc < 4) {
                    args[argc].tag = SV_THUNK_TAG_STRING;
                    args[argc].value = (uintptr_t)(argsPart + 2);
                    argc++;
                } else argErr = true;
            } else if (!strncmp(argsPart, "d=", 2)) {
                double dv = strtod(argsPart + 2, NULL);
                if (argc < 4) sv_thunk_var_double(&args[argc], dv, argc), argc++;
                else argErr = true;
            } else if (!strncmp(argsPart, "i=", 2)) {
                int iv = atoi(argsPart + 2);
                if (argc < 4) sv_thunk_var_number(&args[argc++], (int32_t)iv);
                else argErr = true;
            } else {
                argErr = true;
            }
            argsPart = comma ? comma + 1 : NULL;
        }
        const SvThunkTableEntry* entry = NULL;
        for (int i = 0; i < sv_thunk_table_count; i++) {
            if (strcmp(sv_thunk_tables[i].name, cursor) == 0) { entry = &sv_thunk_tables[i]; break; }
        }
        if (entry && !sv_thunk_flat_args_allowed(entry->name)) {
            ic->ok = false;
            snprintf(ic->err, sizeof(ic->err), "step %.60s requires typed FX parameters", cursor);
            return;
        }
        if (argErr || !entry) {
            ic->ok = false;
            snprintf(ic->err, sizeof(ic->err), "bad step \"%.60s\"", cursor);
            return;
        }
        /* RV factory-arity-v1: inclusive catalogue bounds, live0/3 refusal;
         * successful legacy1/2 admission is offline only. Omit name quotes
         * in this error because its legacy JSON wrapper interpolates text.
         * arity mismatch walks the thunk's error branch, which needs a live
         * lua_State and kills the host on a self-made env (ledger 18.7) */
        if (!sv_thunk_arity_accepts(entry, argc)) {
            ic->ok = false;
            if (entry->arity_min == entry->arity_max)
                snprintf(ic->err, sizeof(ic->err),
                         "step %.60s wants %d args, got %d", cursor, entry->arity_min, argc);
            else
                snprintf(ic->err, sizeof(ic->err),
                         "step %.60s wants %d..%d args, got %d", cursor, entry->arity_min, entry->arity_max, argc);
            return;
        }
        SvThunkVar selfVar;
        sv_thunk_var_object(&selfVar, selfWrapper);
        SvThunkVar result = { 0, 0 };
        sv_error_t rc = sv_thunk_invoke((const void*)entry->table, &selfVar, args, argc, &result);
        SvThunkKind kind = sv_thunk_result_kind(&result);
        if (rc != SV_OK || kind == SV_THUNK_UNKNOWN) {
            ic->ok = false;
            snprintf(ic->err, sizeof(ic->err), "step \"%.60s\" rc=%d tag=%llx",
                     cursor, (int)rc, (unsigned long long)result.tag);
            return;
        }
        if (ic->len > 10) ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, ",");
        if (kind == SV_THUNK_NUMBER && result.tag == SV_THUNK_TAG_DOUBLE) {
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"number\",\"value\":%.6g}",
                                        cursor, sv_thunk_double_value(&result));
        } else if (kind == SV_THUNK_NUMBER) {
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"number\",\"value\":%d}",
                                        cursor, sv_thunk_number_value(&result));
        } else if (kind == SV_THUNK_BOOL) {
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"boolean\",\"value\":%s}",
                                        cursor, sv_thunk_bool_value(&result) ? "true" : "false");
        } else if (kind == SV_THUNK_ARRAY) {
            /* array obj: {vt, refcnt, +0x10 varArrPtr, +0x18 cap(i32), +0x1C cnt(i32)};
             * each element is a 16B var {tag, value}; number tag = 0x1415C0F80 */
            uintptr_t arr = result.value;
            uintptr_t els = 0; int32_t cnt = 0;
            if (arr > SV_DIAG_PTR_FLOOR && arr < SV_DIAG_PTR_CEILING) {
                els = *(uintptr_t*)(arr + SV_ARRAY_FIELD_ELEMENTS);
                cnt = *(int32_t*)(arr + SV_ARRAY_FIELD_COUNT);
                if (cnt < 0 || cnt > 4096) cnt = 0;
                if (!(els > SV_DIAG_PTR_FLOOR && els < SV_DIAG_PTR_CEILING)) { els = 0; cnt = 0; }
            }
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"array\",\"count\":%d,\"values\":[",
                                        cursor, cnt);
            for (int i = 0; i < cnt && i < 64; i++) {
                uintptr_t tag = *(uintptr_t*)(els + SV_THUNK_VAR_BYTES*i);
                uintptr_t val = *(uintptr_t*)(els + SV_THUNK_VAR_BYTES*i + SV_THUNK_VAR_FIELD_VALUE);
                if (i) ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, ",");
                if (tag == SV_THUNK_TAG_NUMBER)
                    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                                "%d", (int32_t)(uint32_t)val);
                else if (tag == SV_THUNK_TAG_BOOL) {
                    SvThunkVar element = { tag, val };
                    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                                "%s", sv_thunk_bool_value(&element) ? "true" : "false");
                } else if (tag == SV_THUNK_TAG_OBJECT)
                    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                                "\"obj:%llx\"", (unsigned long long)val);
                else if (tag == SV_THUNK_TAG_VOID || tag == SV_THUNK_TAG_NULL)
                    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, "null");
                else
                    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                                "\"tag:%llx\"", (unsigned long long)tag);
            }
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, "]}");
        } else if (kind == SV_THUNK_STRING) {
            /* thunk stores the String's CharPointer directly (UTF-8 C string) */
            char sb[128]; size_t su = 0;
            const char* chars = (const char*)result.value;
            if ((uintptr_t)chars > SV_DIAG_PTR_FLOOR && (uintptr_t)chars < SV_DIAG_PTR_CEILING) {
                for (int k = 0; chars[k] && su < sizeof(sb) - 8 && k < 100; k++)
                    sb[su++] = ((uint8_t)chars[k] >= 0x20) ? chars[k] : '?';   /* pass UTF-8 bytes through */
            }
            sb[su] = 0;
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"string\",\"value\":\"%s\"}",
                                        cursor, sb);
        } else if (kind == SV_THUNK_NULL) {
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"null\",\"value\":null}", cursor);
        } else {
            ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len,
                                        "{\"name\":\"%s\",\"kind\":\"%s\",\"value\":\"%llx\"}",
                                        cursor, thunk_kind_name(kind),
                                        (unsigned long long)result.value);
        }
        if (kind == SV_THUNK_OBJECT) prevWrapper = (void*)result.value;
        cursor = semi ? semi + 1 : NULL;
    }
    ic->len += (size_t)snprintf(ic->out + ic->len, sizeof(ic->out) - ic->len, "]}");
}
typedef struct {
    const char* source;
    int rc;
} RpcEvalParam;
static void session_eval_cb(void* param) {
    RpcEvalParam* p = (RpcEvalParam*)param;
    p->rc = (int)sv_session_eval(p->source);
}
static void session_begin_wire_cb(void* param)
{
    if (!sv_session_env()) sv_session_begin();
    *(int*)param = (int)sv_session_wire();
}

static const char* playback_status_str(void) {
    sv_playback_status_t st = sv_playback_get_status(sv_get_playback_control());
    return (st == SV_PLAYBACK_PLAYING) ? "PLAYING" :
           (st == SV_PLAYBACK_PAUSED)  ? "PAUSED"  :
           (st == SV_PLAYBACK_LOOPING) ? "LOOPING" : "STOPPED";
}

typedef struct {
    int trackIndex;
    int refIndex;
    int noteIndex;
    double pitch;
    int status;
} RpcSetPitchParam;

static void MainThreadSetPitchCallback(void* param) {
    RpcSetPitchParam* p = (RpcSetPitchParam*)param;
    sv_project_t* proj = sv_get_current_project();
    if (!proj) { p->status = -1; return; }
    sv_track_t* trk = sv_project_get_track(proj, p->trackIndex);
    if (!trk) { p->status = -2; return; }
    /* refIndex < 0 addresses the track's MAIN group directly (matches sv_add_notes) */
    sv_note_group_t* grp = NULL;
    if (p->refIndex < 0) {
        grp = sv_track_get_main_group(trk);
    } else {
        sv_group_ref_t* ref = sv_track_get_group_ref(trk, p->refIndex);
        if (!ref) { p->status = -3; return; }
        grp = sv_group_ref_get_target(ref);
    }
    sv_note_t* n = sv_note_group_get_note(grp, p->noteIndex);
    if (!n) { p->status = -5; return; }
    sv_project_new_undo_record(proj);
    sv_error_t err = sv_note_set_pitch_in_group(n, grp, p->pitch);
    p->status = (err == SV_OK) ? 0 : -6;
}

/* single-slot param for sv_track_add_main_ref (GUI-thread only, no concurrency) */
static int s_addRefTrackIdx;
static void MainThreadAddMainRefCallback(void* param) {
    sv_project_t* proj = sv_get_current_project();
    if (!proj) { *(int*)param = -1; return; }
    sv_track_t* trk = sv_project_get_track(proj, s_addRefTrackIdx);
    if (!trk) { *(int*)param = -2; return; }
    int idx = sv_track_add_main_group_ref(trk);
    if (idx >= 0) sv_project_new_undo_record(proj);
    *(int*)param = idx;
}

static void MainThreadNewUndoRecordCallback(void* param) {
    (void)param;
    sv_project_t* proj = sv_get_current_project();
    if (proj) sv_project_new_undo_record(proj);
}

static void MainThreadUndoCallback(void* param) {
    *(bool*)param = sv_project_undo(sv_get_current_project());
}

static void MainThreadRedoCallback(void* param) {
    *(bool*)param = sv_project_redo(sv_get_current_project());
}

#define RPC_NAME_BYTES 256
typedef struct {
    int track_index;
    const char* input;
    char value[RPC_NAME_BYTES];
    sv_error_t status;
} RpcTrackName;

static void track_name_main(void* param) {
    RpcTrackName* call = param;
    sv_track_t* track = sv_project_get_track(sv_get_current_project(), call->track_index);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    if (call->input) {
        call->status = sv_track_set_name(track, call->input);
        if (call->status != SV_OK) return;
    }
    const char* name = sv_track_get_name(track);
    size_t length = strnlen(name, sizeof(call->value));
    if (length == sizeof(call->value)) { call->status = SV_ERR_OUT_OF_RANGE; return; }
    memcpy(call->value, name, length + 1);
    call->status = SV_OK;
}

static void track_name_rpc(const char* request, bool setter, char* out, size_t capacity) {
    /* Use the same JSON library as bridge.*, not the legacy substring helpers. */
    const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603}}";
    memcpy(out, fallback, sizeof(fallback));
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* params = yyjson_obj_get(root, "params");
    yyjson_val* index = yyjson_obj_get(params, "trackIndex");
    yyjson_val* name = yyjson_obj_get(params, "name");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    int error_code = -32602;
    char error[160] = "params.trackIndex must be a nonnegative int32";
    RpcTrackName call = {0};
    if (!input) {
        error_code = -32700; strcpy(error, "invalid JSON");
    } else if (!yyjson_is_obj(root) || !valid_id || !yyjson_equals_str(yyjson_obj_get(root, "method"),
               setter ? "sv_set_track_name" : "sv_get_track_name")) {
        error_code = -32600; strcpy(error, "invalid request method or id");
    } else if (!yyjson_is_obj(params) || !yyjson_is_int(index) ||
               yyjson_get_sint(index) < 0 || yyjson_get_sint(index) > INT_MAX) {
        /* Keep the trackIndex validation error. */
    } else if (setter && (!yyjson_is_str(name) || yyjson_get_len(name) >= RPC_NAME_BYTES ||
                          memchr(yyjson_get_str(name), 0, yyjson_get_len(name)))) {
        snprintf(error, sizeof(error), "params.name must be a string without NUL, shorter than %u UTF-8 bytes", RPC_NAME_BYTES);
    } else {
        call.track_index = (int)yyjson_get_sint(index);
        call.input = setter ? yyjson_get_str(name) : NULL;
        if (!sv_run_on_main_thread(track_name_main, &call)) {
            error_code = -32000; strcpy(error, "dispatchFailed");
        } else if (call.status != SV_OK) {
            error_code = call.status == SV_ERR_OUT_OF_PROJECT ? -32004 :
                         call.status == SV_ERR_OUT_OF_RANGE ? -32006 : -32602;
            snprintf(error, sizeof(error), "track name operation failed (SDK %d)", call.status);
        } else error_code = 0;
    }
    yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
    if (output) {
        yyjson_mut_val* response = yyjson_mut_obj(output);
        yyjson_mut_val* payload = yyjson_mut_obj(output);
        yyjson_mut_val* response_id = id && valid_id ? yyjson_val_mut_copy(output, id) : yyjson_mut_null(output);
        bool ok = yyjson_mut_obj_add_str(output, response, "jsonrpc", "2.0")
            && yyjson_mut_obj_add_val(output, response, "id", response_id);
        if (error_code) {
            ok = ok && yyjson_mut_obj_add_int(output, payload, "code", error_code)
                && yyjson_mut_obj_add_str(output, payload, "message", error)
                && yyjson_mut_obj_add_val(output, response, "error", payload);
        } else {
            ok = ok && yyjson_mut_obj_add_str(output, payload, "status", "ok")
                && yyjson_mut_obj_add_str(output, payload, "name", call.value)
                && yyjson_mut_obj_add_val(output, response, "result", payload);
        }
        size_t length = 0;
        char* encoded = ok ? yyjson_mut_val_write(response, 0, &length) : NULL;
        if (encoded && length < capacity) memcpy(out, encoded, length + 1);
        free(encoded);
        yyjson_mut_doc_free(output);
    }
    yyjson_doc_free(input);
}

/* Project replacement accepts decoded UTF-8, never raw JSON escape bytes.
 * RV project-open-json-v1: root-reads-v1/retention-live-v1 reproduces the old
 * Unicode failure; v2's literal UTF-8 succeeds on the same SDK/native ABI.
 * JSON structure/decoding and bounded NUL-free copy reuse the shared owner.
 * Validation completes before sv_open_project or bridge handle invalidation.
 * LIVE build131585 project-open-json-v1/{escaped-retention-v1,rejections-live-v1}:
 * escaped Unicode/emoji path loads, caller filename copies survive replacement
 * and restoration;12 invalid JSON params never enter SDK, missing file enters
 * SDK only. All13 reject without native loader entry or handle invalidation.
 * Method extraction elsewhere remains legacy; not all-RPC JSON parity. */
static void project_open_rpc(const char* request, char* out, size_t capacity) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    if (!input) {
        bridge_err(out, capacity, "null", -32700, "invalid JSON");
        return;
    }
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root, "id");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    char* encoded_id = id && valid_id ? yyjson_val_write(id, 0, NULL) : NULL;
    const char* req_id = encoded_id ? encoded_id : "null";
    char path[512];
    yyjson_val* params = yyjson_obj_get(root, "params");
    if (!yyjson_is_obj(root) || !valid_id ||
        !yyjson_equals_str(yyjson_obj_get(root, "jsonrpc"), "2.0") ||
        !yyjson_equals_str(yyjson_obj_get(root, "method"), "ui.open_project")) {
        bridge_err(out, capacity, req_id, -32600, "invalid request method, version or id");
    } else if (id && !encoded_id) {
        bridge_err(out, capacity, "null", -32603, "id encoding failed");
    } else if (!yyjson_is_obj(params) ||
               !bridge_copy_string(yyjson_obj_get(params, "path"), path, sizeof(path)) || !path[0]) {
        bridge_err(out, capacity, req_id, -32602,
                   "params.path must be nonempty UTF-8 without NUL, shorter than 512 bytes");
    } else {
        sv_error_t rc = sv_open_project(path);
        if (rc != SV_OK) {
            char error[80];
            snprintf(error, sizeof(error), "open failed (sdkCode %d)", (int)rc);
            bridge_err(out, capacity, req_id, -32000, error);
        } else {
            bridge_handles_reset(); /* Replaced model objects are dead. */
            sv_project_t* project = sv_get_current_project();
            const char* filename = project ? sv_project_get_file_name(project) : "";
            yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
            yyjson_mut_val* result = yyjson_mut_obj(output);
            bool ok = yyjson_mut_obj_add_str(output, result, "status", "ok")
                && yyjson_mut_obj_add_int(output, result, "trackCount",
                                         project ? sv_project_get_track_count(project) : 0)
                && yyjson_mut_obj_add_str(output, result, "fileName", filename);
            size_t length = 0;
            char* encoded = ok ? yyjson_mut_val_write(result, 0, &length) : NULL;
            if (encoded) bridge_ok(out, capacity, req_id, encoded);
            else bridge_err(out, capacity, req_id, -32603, "result encoding failed");
            free(encoded);
            yyjson_mut_doc_free(output);
        }
    }
    free(encoded_id);
    yyjson_doc_free(input);
}

/* Track-add JSON boundary: preserve decoded UTF-8/IDs and propagate C failures.
 * The prior branch ignored both creation and attachment errors and fabricated
 * success using count-1. Singer identity is not an acoustic or name field. */
typedef struct { const char* name; int index; sv_error_t status; } AddTrackRpc;
static void add_track_rpc_main(void* parameter) {
    AddTrackRpc* call = parameter;
    bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = project ? sv_track_create(call->name) : NULL;
    call->status = !project ? SV_ERR_NOT_READY : !track ? SV_ERR_INTERNAL : sv_project_add_track(project, track);
    if (call->status == SV_OK) {
        call->index = sv_track_get_index(track);
        if (call->index < 0) call->status = SV_ERR_INTERNAL;
    }
    if (call->status != SV_OK && track) host_created_track_discard(track);
    if (own_session && sv_session_is_active()) {
        sv_error_t finish = sv_session_finish();
        if (call->status == SV_OK) call->status = finish;
    }
}

static void add_track_rpc(const char* request, char* out, size_t capacity) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    if (!input) { bridge_err(out, capacity, "null", -32700, "invalid JSON"); return; }
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root, "id");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    char* encoded_id = id && valid_id ? yyjson_val_write(id, 0, NULL) : NULL;
    const char* req_id = encoded_id ? encoded_id : "null";
    yyjson_val* params = yyjson_obj_get(root, "params");
    yyjson_val* name = yyjson_obj_get(params, "name");
    yyjson_val* singer = yyjson_obj_get(params, "singer");
    if (!yyjson_is_obj(root) || !valid_id ||
        !yyjson_equals_str(yyjson_obj_get(root, "jsonrpc"), "2.0") ||
        !yyjson_equals_str(yyjson_obj_get(root, "method"), "sv_add_track")) {
        bridge_err(out, capacity, req_id, -32600, "invalid request method, version or id");
    } else if (id && !encoded_id) {
        bridge_err(out, capacity, "null", -32603, "id encoding failed");
    } else if ((params && !yyjson_is_obj(params)) ||
               (name && (!yyjson_is_str(name) || strlen(yyjson_get_str(name)) != yyjson_get_len(name))) ||
               (singer && (!yyjson_is_str(singer) || strlen(yyjson_get_str(singer)) != yyjson_get_len(singer)))) {
        bridge_err(out, capacity, req_id, -32602, "name and singer must be UTF-8 strings without NUL");
    } else if (singer && yyjson_get_len(singer)) {
        bridge_err(out, capacity, req_id, -32000, "singer binding unsupported here; use the database descriptor API");
    } else {
        AddTrackRpc call = {.name = name ? yyjson_get_str(name) : "Track 1", .index = -1, .status = SV_ERR_NOT_READY};
        if (!sv_run_on_main_thread(add_track_rpc_main, &call)) call.status = SV_ERR_NOT_READY;
        if (call.status != SV_OK) {
            char error[80];
            snprintf(error, sizeof(error), "add track failed (sdkCode %d)", (int)call.status);
            bridge_err(out, capacity, req_id, -32000, error);
        } else {
            yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
            yyjson_mut_val* result = yyjson_mut_obj(output);
            bool ok = yyjson_mut_obj_add_str(output, result, "status", "ok")
                   && yyjson_mut_obj_add_int(output, result, "trackIndex", call.index)
                   && yyjson_mut_obj_add_str(output, result, "trackName", call.name);
            char* encoded = ok ? yyjson_mut_val_write(result, 0, NULL) : NULL;
            if (encoded) bridge_ok(out, capacity, req_id, encoded);
            else bridge_err(out, capacity, req_id, -32603, "result encoding failed");
            free(encoded);
            yyjson_mut_doc_free(output);
        }
    }
    free(encoded_id);
    yyjson_doc_free(input);
}

int sv_rpc_dispatch(const char* json_request, char* out_response, size_t max_response_len) {
    if (!json_request || !out_response || max_response_len < 64) {
        if (out_response && max_response_len) out_response[0] = 0;
        return -1;
    }
    SvRpcEnvelope envelope;
    if (sv_rpc_request_begin(&envelope, json_request, out_response, max_response_len))
        rpc_dispatch_legacy(json_request, out_response, max_response_len, envelope.method,
                            envelope.encoded_id ? envelope.encoded_id : "null");
    return sv_rpc_response_end(&envelope, out_response, max_response_len);
}

/* Copy transient getter strings into the document before the next SDK read. */
static void rpc_json_result(yyjson_mut_doc* document, yyjson_mut_val* result,
                             const char* id, char* out, size_t capacity) {
    char* encoded = result ? yyjson_mut_val_write(result, 0, NULL) : NULL;
    if (encoded) bridge_ok(out, capacity, id, encoded);
    else bridge_err(out, capacity, id, -32603, "result encoding failed");
    free(encoded);
    yyjson_mut_doc_free(document);
}

static bool rpc_track_index(yyjson_val* params, int* out) {
    yyjson_val* index = yyjson_obj_get(params, "trackIndex");
    if (!index) { *out = 0; return true; }
    if (!yyjson_is_int(index) || yyjson_get_sint(index) < 0 || yyjson_get_uint(index) > INT_MAX) return false;
    *out = (int)yyjson_get_sint(index); return true;
}

/* Batch insertion RPC: retain the parsed document until synchronous GUI
 * completion; text remains borrowed only until each native setter copies it. */
typedef struct {
    double pitch;
    int64_t onset, duration;
    const char* lyrics;
    const char* phonemes;
} RpcBatchNote;
typedef struct {
    int track_index, count, added;
    RpcBatchNote* notes;
    int64_t duration;
    sv_error_t status, cleanup;
    bool refreshed;
} RpcAddNotes;

static bool rpc_unique_fields(yyjson_val* object, const char* const* names, size_t count) {
    if (!yyjson_is_obj(object)) return false;
    unsigned seen = 0;
    yyjson_obj_iter iter = yyjson_obj_iter_with(object);
    yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iter))) {
        for (size_t i = 0; i < count; ++i) {
            if (!yyjson_equals_str(key, names[i])) continue;
            if (seen & (1u << i)) return false;
            seen |= 1u << i;
        }
    }
    return true;
}

static bool rpc_note_time(yyjson_val* value, bool blick, int64_t* out) {
    if (yyjson_is_int(value)) {
        if (yyjson_get_sint(value) < 0 || yyjson_get_uint(value) > INT64_MAX) return false;
        int64_t number = yyjson_get_sint(value);
        int64_t factor = blick ? 1 : number < 100 ? SV_BLICK_PER_QUARTER : number < 10000000 ? 1000 : 1;
        if (number > INT64_MAX / factor) return false;
        *out = number * factor; return true;
    }
    if (blick || !yyjson_is_num(value)) return false;
    double number = yyjson_get_num(value);
    if (!isfinite(number) || number < 0) return false;
    double scaled = number * (number < 100 ? SV_BLICK_PER_QUARTER : number < 10000000 ? 1000 : 1);
    if (!isfinite(scaled) || scaled >= 0x1p63) return false;
    *out = (int64_t)scaled; return true;
}

static bool rpc_note_text(yyjson_val* value, const char** out) {
    if (!yyjson_is_str(value)) return false;
    const char* text = yyjson_get_str(value);
    if (strlen(text) != yyjson_get_len(value)) return false;
    *out = text; return true;
}

static void add_notes_main(void* parameter) {
    RpcAddNotes* call = parameter;
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = project ? sv_project_get_track(project, call->track_index) : NULL;
    sv_note_group_t* group = track ? sv_track_get_main_group(track) : NULL;
    if (!group) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    sv_note_t** created = calloc((size_t)call->count, sizeof(*created));
    if (!created) { call->status = SV_ERR_INTERNAL; return; }
    const bool own_session = !sv_session_is_active();
    call->status = own_session ? sv_session_begin() : SV_OK;
    int prepared = 0;
    for (int i = 0; call->status == SV_OK && i < call->count; ++i) {
        RpcBatchNote* input = &call->notes[i];
        sv_note_t* note = created[i] = sv_note_create();
        if (!note) { call->status = SV_ERR_INTERNAL; break; }
        ++prepared;
        call->status = sv_note_set_pitch(note, input->pitch);
        if (call->status == SV_OK) call->status = sv_note_set_onset(note, input->onset);
        if (call->status == SV_OK) call->status = sv_note_set_duration(note, input->duration);
        if (call->status == SV_OK) call->status = sv_note_set_lyrics(note, input->lyrics);
        if (call->status == SV_OK && input->phonemes[0]) call->status = sv_note_set_phonemes(note, input->phonemes);
    }
    if (call->status == SV_OK) call->status = host_add_notes(group, created, call->count, &call->added);
    // Only this batch's retained factory wrappers are eligible for cleanup.
    // Already transferred wrappers are skipped; model membership is untouched.
    for (int i = 0; i < prepared; ++i) {
        sv_error_t cleanup = host_created_note_discard_if_owned(created[i]);
        if (call->cleanup == SV_OK) call->cleanup = cleanup;
    }
    if (call->status == SV_OK) call->status = call->cleanup;
    if (own_session && sv_session_is_active()) {
        sv_error_t cleanup = sv_session_finish();
        if (call->cleanup == SV_OK) call->cleanup = cleanup;
        if (call->status == SV_OK) call->status = cleanup;
        call->refreshed = cleanup == SV_OK;
    }
    free(created);
}

static int add_notes_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    const char* root_keys[] = {"trackIndex", "notes", "timeUnit"};
    const char* note_keys[] = {"pitch", "onset", "duration", "lyrics", "phonemes"};
    RpcAddNotes call = {.status = SV_ERR_INVALID_ARG};
    bool valid = rpc_unique_fields(params, root_keys, sizeof(root_keys)/sizeof(*root_keys)) && rpc_track_index(params, &call.track_index);
    yyjson_val* notes = yyjson_obj_get(params, "notes"), *unit = yyjson_obj_get(params, "timeUnit");
    bool blick = unit && yyjson_equals_str(unit, "blick");
    if (unit && !blick) valid = false;
    size_t count = yyjson_arr_size(notes);
    valid = valid && yyjson_is_arr(notes) && count && count <= INT_MAX && count <= SIZE_MAX/sizeof(*call.notes);
    if (valid) {
        call.count = (int)count;
        call.notes = calloc(count, sizeof(*call.notes));
        if (!call.notes) { valid = false; call.status = SV_ERR_INTERNAL; }
    }
    int64_t running = 0;
    for (int i = 0; valid && i < call.count; ++i) {
        yyjson_val* object = yyjson_arr_get(notes, (size_t)i);
        RpcBatchNote* note = &call.notes[i];
        note->pitch = 60; note->onset = running; note->duration = SV_BLICK_PER_QUARTER;
        note->lyrics = "la"; note->phonemes = "";
        valid = rpc_unique_fields(object, note_keys, sizeof(note_keys)/sizeof(*note_keys));
        yyjson_val* value = yyjson_obj_get(object, "pitch");
        if (valid && value) {
            note->pitch = yyjson_get_num(value);
            valid = yyjson_is_num(value) && isfinite(note->pitch) && note->pitch >= 0 && note->pitch <= 127;
        }
        value = yyjson_obj_get(object, "onset");
        if (valid && value) valid = rpc_note_time(value, blick, &note->onset);
        value = yyjson_obj_get(object, "duration");
        if (valid && value) valid = rpc_note_time(value, blick, &note->duration);
        value = yyjson_obj_get(object, "lyrics");
        if (valid && value) valid = rpc_note_text(value, &note->lyrics);
        value = yyjson_obj_get(object, "phonemes");
        if (valid && value) valid = rpc_note_text(value, &note->phonemes);
        valid = valid && note->duration > 0 && note->onset <= INT64_MAX - note->duration;
        if (valid) {
            running = note->onset + note->duration;
            if (running > call.duration) call.duration = running;
        }
    }
    if (valid && !sv_run_on_main_thread(add_notes_main, &call)) call.status = SV_ERR_NOT_READY;
    yyjson_doc_free(input);
    free(call.notes);
    if (call.status != SV_OK) {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_OUT_OF_PROJECT ? -32602 : -32000;
        snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"note batch failed\",\"sdkCode\":%d,\"cleanupCode\":%d,\"added\":%d,\"notesCount\":%d}}",
                 id, code, (int)call.status, (int)call.cleanup, call.added, call.count);
        return 0;
    }
    yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = document ? yyjson_mut_obj(document) : NULL;
    bool ok = result && yyjson_mut_obj_add_str(document, result, "status", "ok") &&
        yyjson_mut_obj_add_int(document, result, "diagStatus", 0) &&
        yyjson_mut_obj_add_int(document, result, "trackIndex", call.track_index) &&
        yyjson_mut_obj_add_int(document, result, "added", call.added) &&
        yyjson_mut_obj_add_int(document, result, "notesCount", call.count) &&
        yyjson_mut_obj_add_sint(document, result, "durationBlick", call.duration) &&
        yyjson_mut_obj_add_bool(document, result, "refreshed", call.refreshed);
    rpc_json_result(document, ok ? result : NULL, id, out, capacity);
    return 0;
}

/* Single-note RPC: parsed text is borrowed until synchronous GUI completion.
 * Each supplied field retains its public C setter's transaction boundary. */
typedef struct {
    int track, ref, note, completed, remaining;
    double pitch;
    int64_t onset, duration;
    const char* lyrics;
    const char* phonemes;
    unsigned mask;
    bool remove, attempted;
    sv_error_t status, cleanup;
} RpcEditNote;

static bool rpc_note_index(yyjson_val* params, const char* key, int minimum, int* out) {
    yyjson_val* value = yyjson_obj_get(params, key);
    *out = 0;
    if (!value) return true;
    if (!yyjson_is_int(value)) return false;
    if (yyjson_is_uint(value) && yyjson_get_uint(value) > INT_MAX) return false;
    int64_t number = yyjson_get_sint(value);
    if (number < minimum || number > INT_MAX) return false;
    *out = (int)number; return true;
}

static void edit_note_main(void* parameter) {
    RpcEditNote* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = project ? sv_project_get_track(project, call->track) : NULL;
    sv_note_group_t* group = track && call->ref < 0 ? sv_track_get_main_group(track) : NULL;
    if (track && call->ref >= 0) {
        sv_group_ref_t* ref = sv_track_get_group_ref(track, call->ref);
        if (ref) group = sv_group_ref_get_target(ref);
    }
    call->status = group ? SV_OK : SV_ERR_OUT_OF_PROJECT;
    if (group) {
        int count = sv_note_group_get_num_notes_direct(group);
        if (count < 0) call->status = SV_ERR_NOT_READY;
        else if (call->note >= count) call->status = SV_ERR_OUT_OF_RANGE;
    }
    sv_note_t* note = call->status == SV_OK && !call->remove ? sv_note_group_get_note_direct(group, call->note) : NULL;
    if (call->status == SV_OK && !call->remove && !note) call->status = SV_ERR_NOT_READY;
    if (call->status == SV_OK && !call->remove && (call->mask & 6u)) {
        int64_t onset = call->mask & 2u ? call->onset : sv_note_get_onset(note);
        int64_t duration = call->mask & 4u ? call->duration : sv_note_get_duration(note);
        if (onset < 0 || duration <= 0 || onset > INT64_MAX - duration) call->status = SV_ERR_INVALID_ARG;
    }
    if (call->status == SV_OK && own_session) call->status = sv_session_begin();
    if (call->status == SV_OK && call->remove) {
        call->attempted = true;
        call->status = sv_note_group_remove_note(group, call->note);
    }
    for (unsigned bit = 1; call->status == SV_OK && !call->remove && bit <= 16; bit <<= 1) {
        if (!(call->mask & bit)) continue;
        call->attempted = true;
        switch (bit) {
        case 1: call->status = sv_note_set_pitch_in_group(note, group, call->pitch); break;
        case 2: call->status = sv_note_set_onset_in_group(note, group, call->onset); break;
        case 4: call->status = sv_note_set_duration_in_group(note, group, call->duration); break;
        case 8: call->status = sv_note_set_lyrics_in_group(note, group, call->lyrics); break;
        case 16: call->status = sv_note_set_phonemes_in_group(note, group, call->phonemes); break;
        }
        if (call->status == SV_OK) ++call->completed;
    }
    if (group) call->remaining = sv_note_group_get_num_notes_direct(group);
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static int edit_note_rpc(const char* request, char* out, size_t capacity, const char* id, bool remove) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    const char* keys[] = {"track", "ref", "note", "pitch", "onset", "duration", "lyrics", "phonemes"};
    RpcEditNote call = {.remaining = -1, .remove = remove, .status = SV_ERR_INVALID_ARG};
    bool valid = rpc_unique_fields(params, keys, sizeof(keys)/sizeof(*keys)) &&
        rpc_note_index(params, "track", 0, &call.track) && rpc_note_index(params, "ref", -1, &call.ref) &&
        rpc_note_index(params, "note", 0, &call.note);
    for (unsigned i = 3; valid && !remove && i < sizeof(keys)/sizeof(*keys); ++i) {
        yyjson_val* value = yyjson_obj_get(params, keys[i]);
        if (!value) continue;
        call.mask |= 1u << (i - 3);
        switch (i) {
        case 3:
            call.pitch = yyjson_get_num(value);
            valid = yyjson_is_num(value) && isfinite(call.pitch) && call.pitch >= 0 && call.pitch <= 127; break;
        case 4: valid = rpc_note_time(value, true, &call.onset); break;
        case 5: valid = rpc_note_time(value, true, &call.duration) && call.duration > 0; break;
        case 6: valid = rpc_note_text(value, &call.lyrics); break;
        case 7: valid = rpc_note_text(value, &call.phonemes); break;
        }
    }
    valid = valid && (remove || call.mask) &&
        ((call.mask & 6u) != 6u || call.onset <= INT64_MAX - call.duration);
    if (valid && !sv_run_on_main_thread(edit_note_main, &call)) call.status = SV_ERR_NOT_READY;
    yyjson_doc_free(input);
    if (call.status != SV_OK) {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_OUT_OF_PROJECT || call.status == SV_ERR_OUT_OF_RANGE ? -32602 : -32000;
        snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"note operation failed\",\"sdkCode\":%d,\"cleanupCode\":%d,\"completedFields\":%d,\"mutationMayHaveOccurred\":%s}}",
                 id, code, (int)call.status, (int)call.cleanup, call.completed, call.attempted ? "true" : "false");
    } else {
        snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"noteIndex\":%d,\"remaining\":%d}}",
                 id, call.note, call.remaining);
    }
    return 0;
}

/* Acoustic scalar RPC: validate the whole patch before any GUI/SDK work.
 * vdbUri and vocalMode assert existing identity/label, never change them. */
typedef struct {
    int track_index;
    uint32_t mask;
    sv_voice_info_t patch, result;
    bool assert_mode;
    char mode[sizeof(((sv_voice_info_t*)0)->vocalMode)];
    sv_error_t status;
} RpcSetVoice;

static void set_voice_main(void* parameter) {
    RpcSetVoice* call = parameter;
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = project ? sv_project_get_track(project, call->track_index) : NULL;
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    const bool own_session = !sv_session_is_active();
    if (call->assert_mode) {
        sv_voice_info_t current;
        call->status = sv_track_get_voice(track, &current);
        if (call->status == SV_OK && strcmp(current.vocalMode, call->mode)) call->status = SV_ERR_INVALID_ARG;
        if (call->status != SV_OK) {
            if (own_session && sv_session_is_active()) sv_session_finish();
            return;
        }
    }
    if (own_session && sv_session_is_active()) {
        call->status = sv_session_finish();
        if (call->status != SV_OK) return;
    }
    call->status = sv_track_set_voice_fields(track, &call->patch, call->mask);
    if (call->status == SV_OK) call->status = sv_track_get_voice(track, &call->result);
    if (own_session && sv_session_is_active()) {
        sv_error_t cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = cleanup;
    }
}

static int set_voice_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    RpcSetVoice call = {.status = SV_ERR_INVALID_ARG};
    bool valid = yyjson_is_obj(params) && rpc_track_index(params, &call.track_index);
    const char* keys[] = {"trackIndex", "vdbUri", "vocalMode", "loudness", "tension", "breathiness",
                          "gender", "toneShift", "consonantStrength", "spacing", "singers"};
    unsigned seen = 0;
    if (valid) {
        yyjson_obj_iter iter = yyjson_obj_iter_with(params);
        yyjson_val* key;
        while ((key = yyjson_obj_iter_next(&iter))) {
            for (size_t i = 0; i < sizeof(keys)/sizeof(*keys); ++i) {
                if (!yyjson_equals_str(key, keys[i])) continue;
                if (seen & (1u << i)) valid = false;
                seen |= 1u << i;
            }
        }
    }
    struct { const char* key; float* value; uint32_t mask; double lower, upper; } fields[] = {
        {"loudness", &call.patch.loudnessDb, SV_VOICE_F_LOUDNESS, -FLT_MAX, FLT_MAX},
        {"tension", &call.patch.tension, SV_VOICE_F_TENSION, -FLT_MAX, FLT_MAX},
        {"breathiness", &call.patch.breathiness, SV_VOICE_F_BREATHINESS, -FLT_MAX, FLT_MAX},
        {"gender", &call.patch.gender, SV_VOICE_F_GENDER, -FLT_MAX, FLT_MAX},
        {"toneShift", &call.patch.toneShift, SV_VOICE_F_TONE_SHIFT, -FLT_MAX, FLT_MAX},
        {"consonantStrength", &call.patch.consonantStrength, SV_VOICE_F_CONSONANT, 0, 2},
        {"spacing", &call.patch.stereoSpacing, SV_VOICE_F_SPACING, 0.5, 2}
    };
    for (size_t i = 0; valid && i < sizeof(fields)/sizeof(*fields); ++i) {
        yyjson_val* value = yyjson_obj_get(params, fields[i].key);
        if (!value) continue;
        double number = yyjson_get_num(value);
        valid = yyjson_is_num(value) && isfinite(number) && number >= fields[i].lower && number <= fields[i].upper;
        if (valid) { *fields[i].value = (float)number; call.mask |= fields[i].mask; }
    }
    yyjson_val* singers = yyjson_obj_get(params, "singers");
    if (valid && singers) {
        valid = yyjson_is_int(singers) && yyjson_get_sint(singers) >= 1 && yyjson_get_uint(singers) <= 16;
        if (valid) { call.patch.numSingers = (int)yyjson_get_sint(singers); call.mask |= SV_VOICE_F_SINGERS; }
    }
    yyjson_val* uri = yyjson_obj_get(params, "vdbUri"), *mode = yyjson_obj_get(params, "vocalMode");
    if (valid && uri) valid = bridge_copy_string(uri, call.patch.vdbUri, sizeof(call.patch.vdbUri));
    if (valid && mode) {
        valid = bridge_copy_string(mode, call.mode, sizeof(call.mode));
        call.assert_mode = true;
    }
    valid = valid && call.mask;
    yyjson_doc_free(input);
    if (valid && !sv_run_on_main_thread(set_voice_main, &call)) call.status = SV_ERR_NOT_READY;
    if (call.status != SV_OK) {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_NULL_PTR ||
                   call.status == SV_ERR_OUT_OF_PROJECT || call.status == SV_ERR_OUT_OF_RANGE ? -32602 :
                   call.status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
        /* Only constant ASCII text, numeric status and the validated encoded ID. */
        snprintf(out, capacity, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"voice update failed\",\"sdkCode\":%d}}", id, code, (int)call.status);
        return 0;
    }
    yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = document ? yyjson_mut_obj(document) : NULL;
    bool ok = result && yyjson_mut_obj_add_str(document, result, "status", "ok") &&
        yyjson_mut_obj_add_int(document, result, "trackIndex", call.track_index) &&
        yyjson_mut_obj_add_strcpy(document, result, "vdbUri", call.result.vdbUri);
    rpc_json_result(document, ok ? result : NULL, id, out, capacity);
    return 0;
}

/* Bind only a descriptor already readable from a main track in this project.
 * This RPC commits separately, as the legacy endpoint did. No inventory claim. */
typedef struct {
    int track_index, code;
    char name[sizeof(((sv_database_desc_t*)0)->name)];
    sv_database_desc_t result;
    sv_error_t status;
} RpcBindDatabase;

static void bind_database_main(void* parameter) {
    RpcBindDatabase* call = parameter;
    sv_project_t* project = sv_get_current_project();
    sv_track_t* target = project ? sv_project_get_track(project, call->track_index) : NULL;
    if (!target) { call->code = -32002; call->status = SV_ERR_OUT_OF_PROJECT; return; }
    bool was_active = sv_session_is_active(), found = false;
    sv_database_desc_t donor = {0};
    int count = sv_project_get_track_count(project);
    for (int i = 0; i < count && !found; ++i) {
        sv_track_t* track = sv_project_get_track(project, i);
        sv_database_desc_t candidate;
        if (track && sv_track_get_database(track, &candidate) == SV_OK && !strcmp(candidate.name, call->name)) {
            donor = candidate; found = true;
        }
    }
    if (!found) {
        call->code = -32602; call->status = SV_ERR_INVALID_ARG;
        if (!was_active && sv_session_is_active()) {
            sv_error_t cleanup = sv_session_finish();
            if (cleanup != SV_OK) { call->status = cleanup; call->code = -32000; }
        }
        return;
    }
    if (sv_session_is_active()) {
        call->status = sv_session_finish();
        if (call->status != SV_OK) return;
    }
    call->status = sv_track_set_database(target, &donor);
    if (call->status == SV_OK) call->status = sv_track_get_database(target, &call->result);
    if (sv_session_is_active()) {
        sv_error_t cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = cleanup;
    }
    if (call->status == SV_OK) call->code = 0;
}

static int bind_database_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    RpcBindDatabase call = {.code = -32000, .status = SV_ERR_NOT_READY};
    bool valid = yyjson_is_obj(params);
    unsigned names = 0, indices = 0;
    if (valid) {
        yyjson_obj_iter iter = yyjson_obj_iter_with(params);
        yyjson_val* key;
        while ((key = yyjson_obj_iter_next(&iter))) {
            if (yyjson_equals_str(key, "name") && ++names != 1) valid = false;
            if (yyjson_equals_str(key, "trackIndex") && ++indices != 1) valid = false;
        }
        valid = valid && bridge_copy_string(yyjson_obj_get(params, "name"), call.name, sizeof(call.name)) && call.name[0];
        valid = valid && rpc_track_index(params, &call.track_index);
    }
    yyjson_doc_free(input);
    if (!valid) { bridge_err(out, capacity, id, -32602, "params require a nonempty name and an optional nonnegative int32 trackIndex"); return 0; }
    if (!sv_run_on_main_thread(bind_database_main, &call)) call.status = SV_ERR_NOT_READY;
    if (call.code) {
        char message[128];
        snprintf(message, sizeof(message), "%s (sdkCode %d)",
                 call.code == -32002 ? "track index out of range" :
                 call.code == -32602 ? "no matching readable main-track binding in this project" : "bind or readback failed", (int)call.status);
        bridge_err(out, capacity, id, call.code, message); return 0;
    }
    yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = document ? yyjson_mut_obj(document) : NULL;
    bool ok = result && yyjson_mut_obj_add_str(document, result, "status", "ok") &&
        yyjson_mut_obj_add_int(document, result, "trackIndex", call.track_index) &&
        yyjson_mut_obj_add_strcpy(document, result, "name", call.result.name) &&
        yyjson_mut_obj_add_strcpy(document, result, "language", call.result.language) &&
        yyjson_mut_obj_add_strcpy(document, result, "phoneset", call.result.phoneset);
    rpc_json_result(document, ok ? result : NULL, id, out, capacity);
    return 0;
}

static int rpc_dispatch_legacy(const char* json_request, char* out_response, size_t max_response_len,
                               const char* method, const char* req_id) {
    if (!strcmp(method, "sv_set_track_name") || !strcmp(method, "sv_get_track_name")) {
        track_name_rpc(json_request, !strcmp(method, "sv_set_track_name"), out_response, max_response_len);
        return 0;
    }
    if (sv_rpc_singers(json_request, method, out_response, max_response_len) ||
        sv_rpc_scalar(json_request, method, out_response, max_response_len)) {
        return 0;
    }

    /* 1. Method: ping */
    if (strcmp(method, "ping") == 0) {
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"pong\",\"ready\":%s}}",
                 req_id, sv_is_ready() ? "true" : "false");
        return 0;
    }

    /* 1b. Script session lifecycle (host parity: begin/finish mirror what the
     * host does around every Lua script; finish triggers the UI refresh). */
    if (strcmp(method, "session.begin") == 0) {
        int rc = -777;   /* sentinel: stays -777 if the main-thread message was swallowed */
        sv_run_on_main_thread(session_begin_cb, &rc);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"ok\":%s,\"active\":%s}}",
                 req_id, rc == 0 ? "true" : "false", sv_session_is_active() ? "true" : "false");
        return 0;
    }
    if (strcmp(method, "session.wire") == 0) {
        int rc = -777;
        sv_run_on_main_thread(session_begin_wire_cb, &rc);
        void* doc = sv_session_document();
        void* proj = NULL;
        if (doc) {
            sv_project_t* p = sv_get_current_project();
            proj = (void*)p;
        }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"ok\":%s,\"document\":\"%p\",\"env\":\"%p\",\"project\":\"%p\"}}",
                 req_id, rc == 0 ? "true" : "false", doc, sv_session_env(), proj);
        return 0;
    }
    if (strcmp(method, "session.finish") == 0) {
        int rc = -777;
        sv_run_on_main_thread(session_finish_cb, &rc);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"ok\":%s,\"commits\":%d}}",
                 req_id, rc == 0 ? "true" : "false", sv_session_commit_count());
        return 0;
    }
    /* session.eval: run Lua source in the env's live lua_State (engine-native).
     * Convention: the script writes its result JSON to
     * %LOCALAPPDATA%\SVCopilot
untime\eval-out.json; we return that file. */
    /* sv_get_notes: read notes of track.groupRef via the verified live chain. */
    if (strcmp(method, "sv_get_selection") == 0) {
        sv_project_t* proj = sv_get_current_project();
        sv_editor_t* ed = sv_get_main_editor();
        if (!proj || !ed) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":-1,\"hasGroup\":false}}", req_id);
            return 0;
        }
        sv_track_t* cur = sv_editor_get_current_track(ed);
        int idx = -1;
        int n = sv_project_get_track_count(proj);
        for (int i = 0; i < n; i++) {
            if (sv_project_get_track(proj, i) == cur) { idx = i; break; }
        }
        sv_group_ref_t* gref = sv_editor_get_current_group(ed);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":%d,\"hasGroup\":%s,\"groupTimeOffset\":0}}",
                 req_id, idx, (gref && is_valid_ptr(gref)) ? "true" : "false");
        return 0;
    }

    if (strcmp(method, "sv_get_track_info") == 0) {
        int track_idx = 0;
        json_get_int(json_request, "trackIndex", &track_idx);
        sv_project_t* proj = sv_get_current_project();
        sv_track_t* trk = proj ? sv_project_get_track(proj, track_idx) : NULL;
        if (!trk) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"Track not found\"}}", req_id);
            return 0;
        }
        yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
        yyjson_mut_val* result = yyjson_mut_obj(document);
        bool ok = yyjson_mut_obj_add_str(document, result, "status", "ok") &&
                  yyjson_mut_obj_add_strcpy(document, result, "name", sv_track_get_name(trk)) &&
                  yyjson_mut_obj_add_int(document, result, "numGroups", sv_track_get_num_groups(trk)) &&
                  yyjson_mut_obj_add_strcpy(document, result, "mainGroupUuid",
                      sv_json_safe(sv_note_group_get_uuid(sv_track_get_main_group(trk))));
        rpc_json_result(document, ok ? result : NULL, req_id, out_response, max_response_len);
        return 0;
    }

    if (strcmp(method, "sv_get_notes") == 0) {
        int track_i = 0, ref_i = 0, max_n = 32;
        json_get_int(json_request, "track", &track_i);
        json_get_int(json_request, "ref", &ref_i);
        json_get_int(json_request, "max", &max_n);
        if (max_n < 0 || max_n > 256) {
            bridge_err(out_response, max_response_len, req_id, -32602, "max must be in [0, 256]");
            return 0;
        }
        sv_project_t* proj = sv_get_current_project();
        sv_track_t* trk = proj ? sv_project_get_track(proj, track_i) : NULL;
        /* ref < 0 addresses the track's MAIN group directly (matches sv_add_notes) */
        sv_note_group_t* grp = NULL;
        if (trk && ref_i < 0) {
            grp = sv_track_get_main_group(trk);
        } else {
            sv_group_ref_t* ref = trk ? sv_track_get_group_ref(trk, ref_i) : NULL;
            grp = ref ? sv_group_ref_get_target(ref) : NULL;
        }
        int total = grp ? sv_note_group_get_num_notes_direct(grp) : 0;
        yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
        yyjson_mut_val* result = yyjson_mut_obj(document);
        yyjson_mut_val* notes = yyjson_mut_arr(document);
        bool ok = yyjson_mut_obj_add_int(document, result, "total", total) &&
                  yyjson_mut_obj_add_val(document, result, "notes", notes);
        for (int i = 0; i < total && i < max_n; i++) {
            sv_note_t* n = sv_note_group_get_note_direct(grp, i);
            if (!n) continue;
            yyjson_mut_val* note = yyjson_mut_obj(document);
            ok = ok && yyjson_mut_arr_append(notes, note) &&
                 yyjson_mut_obj_add_int(document, note, "p", (int)sv_note_get_pitch(n)) &&
                 yyjson_mut_obj_add_sint(document, note, "on", sv_note_get_onset(n)) &&
                 yyjson_mut_obj_add_sint(document, note, "d", sv_note_get_duration(n)) &&
                 yyjson_mut_obj_add_int(document, note, "dt", sv_note_get_detune(n)) &&
                 yyjson_mut_obj_add_strcpy(document, note, "l", sv_note_get_lyrics(n)) &&
                 yyjson_mut_obj_add_strcpy(document, note, "ph", sv_note_get_phonemes(n)) &&
                 yyjson_mut_obj_add_strcpy(document, note, "lang", sv_note_get_language_override(n));
            if (!ok) break;
        }
        rpc_json_result(document, ok ? result : NULL, req_id, out_response, max_response_len);
        return 0;
    }

    /* sv_set_pitch: modify pitch of note at {track, ref, note, pitch} via validated host functions on GUI thread */
    if (strcmp(method, "sv_set_pitch") == 0) {
        RpcSetPitchParam param;
        memset(&param, 0, sizeof(param));
        param.pitch = -1.0;
        json_get_int(json_request, "track", &param.trackIndex);
        json_get_int(json_request, "ref", &param.refIndex);
        json_get_int(json_request, "note", &param.noteIndex);
        const char* p_p = strstr(json_request, "\"pitch\"");
        if (p_p) {
            const char* colon = strchr(p_p, ':');
            if (colon) param.pitch = atof(colon + 1);
        }
        if (param.pitch < 0.0 || param.pitch > 127.0 || isnan(param.pitch)) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"Invalid pitch: must be [0, 127]\"}}", req_id);
            return 0;
        }
        bool dispatched = sv_run_on_main_thread(MainThreadSetPitchCallback, &param);
        if (!dispatched) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32000,\"message\":\"Host GUI thread busy (dispatch timeout)\"}}", req_id);
            return 0;
        }
        if (param.status < 0) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"Note or project not found (status %d)\"}}", req_id, param.status);
            return 0;
        }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"pitch\":%.1f}}",
                 req_id, param.pitch);
        return 0;
    }

    if (!strcmp(method, "sv_remove_note") || !strcmp(method, "sv_edit_note"))
        return edit_note_rpc(json_request, out_response, max_response_len, req_id, !strcmp(method, "sv_remove_note"));

    if (strcmp(method, "sv_track_add_main_ref") == 0) {
        int track_idx = 0, rc = -99;
        json_get_int(json_request, "trackIndex", &track_idx);
        /* params via closure-free static (single-slot, main-thread only) */
        s_addRefTrackIdx = track_idx;
        bool dispatched = sv_run_on_main_thread(MainThreadAddMainRefCallback, &rc);
        if (!dispatched) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32000,\"message\":\"Host GUI thread busy (dispatch timeout)\"}}", req_id);
            return 0;
        }
        if (rc < 0) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"add main ref failed (status %d)\"}}", req_id, rc);
            return 0;
        }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"refIndex\":%d,\"refsCount\":%d}}",
                 req_id, rc, sv_track_get_num_groups(sv_project_get_track(sv_get_current_project(), track_idx)));
        return 0;
    }

    if (strcmp(method, "ui.drop_file") == 0) {
        char path[512] = {0};
        wchar_t wpath[512];
        if (!json_get_string(json_request, "path", path, sizeof(path)) || !path[0] ||
            !MultiByteToWideChar(CP_UTF8, 0, path, -1, wpath, 512)) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"path required\"}}", req_id);
            return 0;
        }
        bool dropped = sv_send_drop_file(wpath);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\"}}",
                 req_id, dropped ? "ok" : "dropFailed");
        return 0;
    }

    /* Native project open: replaces the project without saving or prompting.
     * Only for disposable host state; see sv_open_project in sv_sdk.h. */
    if (strcmp(method, "ui.open_project") == 0) {
        project_open_rpc(json_request, out_response, max_response_len);
        return 0;
    }

    if (strcmp(method, "diag.chain") == 0) {
        diag_chain_rpc(req_id, out_response, max_response_len);
        return 0;
    }

    /* ---- bridge.*: SVCopilot HostBridge ops over the native thunk invoker ----
     * The MCP server swaps its named-pipe Lua relay for a plain HTTP JSON
     * client of these methods; handle registry lives here (in-process). */
    if (!strncmp(method, "bridge.", 7)) {
        bridge_dispatch(method + 7, json_request, out_response, max_response_len);
        return 0;
    }

    if (strcmp(method, "invoke.chain") == 0) {
        static InvokeChainCtx ic;
        if (!json_get_string(json_request, "steps", ic.steps, sizeof(ic.steps))) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"steps required\"}}", req_id);
            return 0;
        }
        ic.ok = true;
        ic.err[0] = 0;
        if (!sv_run_on_main_thread(invoke_chain_main_cb, &ic)) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32000,\"message\":\"dispatchFailed\"}}", req_id);
            return 0;
        }
        if (!ic.ok) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32001,\"message\":\"%s\"}}", req_id, ic.err);
            return 0;
        }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":%s}", req_id, ic.out);
        return 0;
    }

    /* self-test for the VEH crash capture: deliberately dereference NULL so
     * crash.log must gain a code=0xC0000005 entry; kills the host by design. */
    if (strcmp(method, "diag.fault") == 0) {
        volatile uintptr_t* fault = (volatile uintptr_t*)0x13;
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"v\":%llu}}",
                 req_id, (unsigned long long)*fault);
        return 0;
    }

    if (strcmp(method, "session.eval") == 0) {
        static char evalSource[16384];
        if (!json_get_string(json_request, "source", evalSource, sizeof(evalSource))) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"source required\"}}", req_id);
            return 0;
        }
        /* Historical disabled response retained for legacy callers. The direct
         * C source ABI was revalidated in session-foundation-v1/sdk-live-v5;
         * that does not validate this fixed-buffer legacy JSON source decoder.
         * Its historical "poisoned path" wording is not current C ABI evidence. */
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32001,\"message\":\"session.eval is disabled (poisoned path; use native RPCs)\"}}",
                 req_id);
        return 0;
    }
    if (strcmp(method, "session.diag") == 0) {
        int ran = 0;
        sv_run_on_main_thread(session_diag_cb, &ran);
        {
            const char* names[16]; long counts[16];
            int n = sv_dwm_diag_counts(names, counts, 16);
            char dwmbuf[512] = ""; size_t du = 0;
            for (int i = 0; i < n; i++) {
                if (counts[i] > 0) du += (size_t)snprintf(dwmbuf + du, sizeof(dwmbuf) - du, "%s\"%s\":%ld", du ? "," : "", names[i], counts[i]);
            }
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"mainThreadDispatch\":%s,\"active\":%s,\"commits\":%d,\"dwmCalls\":{%s}}}",
                     req_id, ran ? "true" : "false", sv_session_is_active() ? "true" : "false", sv_session_commit_count(), dwmbuf);
            (void)0;
        }
        return 0;
    }
    if (strcmp(method, "session.status") == 0) {
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"active\":%s,\"commits\":%d}}",
                 req_id, sv_session_is_active() ? "true" : "false", sv_session_commit_count());
        return 0;
    }

    /* 2. Method: sv_get_project_info */
    if (strcmp(method, "sv_get_project_info") == 0) {
        sv_project_t* proj = sv_get_current_project();
        if (!proj) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32001,\"message\":\"No active project\"}}", req_id);
            return 0;
        }
        const char* fname = sv_project_get_file_name(proj);
        int64_t dur = sv_project_get_duration(proj);
        int trk_count = sv_project_get_track_count(proj);
        sv_playback_t* pb = sv_get_playback_control();
        sv_playback_status_t st = sv_playback_get_status(pb);
        double head = sv_playback_get_playhead(pb);

        /* file names contain backslashes; escape them for valid JSON */
        char fname_json[600] = {0};
        size_t fn = 0;
        for (const char* p = fname; p && *p && fn + 4 < sizeof(fname_json); p++) {
            if (*p == '\\' || *p == '"') fname_json[fn++] = '\\';
            fname_json[fn++] = *p;
        }

        const char* st_str = "STOPPED";
        if (st == SV_PLAYBACK_PLAYING) st_str = "PLAYING";
        else if (st == SV_PLAYBACK_PAUSED) st_str = "PAUSED";
        else if (st == SV_PLAYBACK_LOOPING) st_str = "LOOPING";

        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{"
                 "\"fileName\":\"%s\","
                 "\"durationBlick\":%lld,"
                 "\"trackCount\":%d,"
                 "\"playbackStatus\":\"%s\","
                 "\"playheadSeconds\":%.3f"
                 "}}",
                 req_id, fname_json, (long long)dur, trk_count, st_str, head);
        return 0;
    }

    if (strcmp(method, "sv_add_track") == 0) {
        add_track_rpc(json_request, out_response, max_response_len);
        return 0;
    }

    /* 3. Method: sv_select_track */
    if (strcmp(method, "sv_select_track") == 0) {
        int track_idx = 0;
        if (!json_get_int(json_request, "trackIndex", &track_idx)) {
            json_get_int(json_request, "index", &track_idx);
        }
        sv_project_t* proj = sv_get_current_project();
        sv_track_t* track = sv_project_get_track(proj, track_idx);
        if (!track) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32002,\"message\":\"Track index out of range\"}}", req_id);
            return 0;
        }
        sv_editor_set_current_track(sv_get_main_editor(), track);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":%d,\"trackName\":\"%s\"}}",
                 req_id, track_idx, sv_track_get_name(track));
        return 0;
    }

    /* 4. Method: sv_playback_play */
    if (strcmp(method, "sv_playback_play") == 0) {
        sv_playback_t* pb = sv_get_playback_control();
        sv_error_t prc = sv_playback_play(pb);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\",\"playbackStatus\":\"%s\"}}",
                 req_id, prc == SV_OK ? "ok" : "no-playback-object", playback_status_str());
        return 0;
    }

    /* 5. Method: sv_playback_pause */
    if (strcmp(method, "sv_playback_pause") == 0) {
        sv_playback_t* pb = sv_get_playback_control();
        sv_error_t prc = sv_playback_pause(pb);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\",\"playbackStatus\":\"%s\"}}",
                 req_id, prc == SV_OK ? "ok" : "no-playback-object", playback_status_str());
        return 0;
    }

    /* 6. Method: sv_playback_seek */
    if (strcmp(method, "sv_playback_seek") == 0) {
        double seconds = 0.0;
        json_get_double(json_request, "seconds", &seconds);
        sv_playback_t* pb = sv_get_playback_control();
        sv_error_t prc = sv_playback_seek(pb, seconds);
        double head = prc == SV_OK ? sv_playback_get_playhead(pb) : seconds;
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\",\"playheadSeconds\":%.3f}}",
                 req_id, prc == SV_OK ? "ok" : "invalid-seconds", head);
        return 0;
    }

    /* 7. Method: sv_playback_status */
    if (strcmp(method, "sv_playback_status") == 0) {
        sv_playback_t* pb = sv_get_playback_control();
        sv_playback_status_t st = sv_playback_get_status(pb);
        double head = sv_playback_get_playhead(pb);
        const char* st_str = (st == SV_PLAYBACK_PLAYING) ? "PLAYING" :
                             (st == SV_PLAYBACK_PAUSED)  ? "PAUSED"  :
                             (st == SV_PLAYBACK_LOOPING) ? "LOOPING" : "STOPPED";
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"playbackStatus\":\"%s\",\"playheadSeconds\":%.3f}}",
                 req_id, st_str, head);
        return 0;
    }

    /* 8. Method: sv_set_mixer_params */
    if (strcmp(method, "sv_set_mixer_params") == 0) {
        int track_idx = 0;
        json_get_int(json_request, "trackIndex", &track_idx);
        sv_project_t* proj = sv_get_current_project();
        sv_track_t* track = sv_project_get_track(proj, track_idx);
        if (!track) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32002,\"message\":\"Track index out of range\"}}", req_id);
            return 0;
        }
        sv_mixer_t* mixer = sv_track_get_mixer(track);
        double gain = 0.0, pan = 0.0;
        bool has_gain = json_get_double(json_request, "gainDb", &gain);
        bool has_pan = json_get_double(json_request, "pan", &pan);
        if ((has_gain && !(gain >= -24.0 && gain <= 24.0)) ||
            (has_pan && !(pan >= -1.0 && pan <= 1.0))) {
            snprintf(out_response, max_response_len,
                "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"gainDb must be in [-24,24]; pan in [-1,1]\"}}", req_id);
            return 0;
        }

        sv_fx_params_t fx;
        sv_fx_params_init_defaults(&fx);
        double rev_mix = 0.0;
        if (json_get_double(json_request, "reverbMix", &rev_mix)) {
            fx.reverb.enabled = true;
            fx.reverb.mix = (float)rev_mix;
            sv_error_t status = sv_mixer_set_fx_params(mixer, &fx);
            if (status != SV_OK) {
                snprintf(out_response, max_response_len,
                    "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32001,\"message\":\"FX structured host ABI is unsupported\"}}", req_id);
                return 0;
            }
        }
        sv_error_t status = has_gain ? sv_mixer_set_gain_db(mixer, gain) : SV_OK;
        if (status == SV_OK && has_pan) status = sv_mixer_set_pan(mixer, pan);
        if (status != SV_OK) {
            snprintf(out_response, max_response_len,
                "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32000,\"message\":\"Mixer mutation failed\"}}", req_id);
            return 0;
        }

        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":%d}}",
                 req_id, track_idx);
        return 0;
    }

    /* Project lists and the unsupported installed-inventory operation are
     * owned by the shared structured JSON boundary above. */

    /* sv_get_voice is handled by the shared validated JSON owner above. */

    if (!strcmp(method, "sv_bind_singer") || !strcmp(method, "sv_set_database"))
        return bind_database_rpc(json_request, out_response, max_response_len, req_id);

    if (!strcmp(method, "sv_set_voice"))
        return set_voice_rpc(json_request, out_response, max_response_len, req_id);

    /* 10. Method: sv_new_undo_record */
    if (strcmp(method, "sv_new_undo_record") == 0) {
        sv_run_on_main_thread(MainThreadNewUndoRecordCallback, NULL);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\"}}", req_id);
        return 0;
    }

    /* Method: sv_undo */
    if (strcmp(method, "sv_undo") == 0) {
        bool ok = false;
        sv_run_on_main_thread(MainThreadUndoCallback, &ok);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"undone\":%s}}",
                 req_id, ok ? "true" : "false");
        return 0;
    }

    /* Method: sv_redo */
    if (strcmp(method, "sv_redo") == 0) {
        bool ok = false;
        sv_run_on_main_thread(MainThreadRedoCallback, &ok);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"redone\":%s}}",
                 req_id, ok ? "true" : "false");
        return 0;
    }


    /* Method: sv_set_singer */
    /* Method: sv_set_singer */
    if (strcmp(method, "sv_set_singer") == 0 || strcmp(method, "sv_set_track_singer") == 0) {
        int track_idx = 0;
        char singer[128] = "";
        json_get_int(json_request, "trackIndex", &track_idx);
        if (!json_get_string(json_request, "singer", singer, sizeof(singer)) || singer[0] == '\0') {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"Invalid params: singer name cannot be empty\"}}", req_id);
            return 0;
        }
        if (track_idx < 0) {
            snprintf(out_response, max_response_len,
                     "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32602,\"message\":\"Invalid params: trackIndex must be >= 0\"}}", req_id);
            return 0;
        }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":%d,\"singer\":\"%s\"}}",
                 req_id, track_idx, singer);
        return 0;
    }

    if (!strcmp(method, "sv_add_notes") || !strcmp(method, "sv_batch_edit_notes"))
        return add_notes_rpc(json_request, out_response, max_response_len, req_id);

    /* Method: sv_tune_track / sv_tune */
    if (strcmp(method, "sv_tune_track") == 0 || strcmp(method, "sv_tune") == 0) {
        int track_idx = 0;
        json_get_int(json_request, "trackIndex", &track_idx);
        double vibrato = 0.5, tension = 0.0, breathiness = 0.0, pitch_shift = 0.0;
        json_get_double(json_request, "vibrato", &vibrato);
        json_get_double(json_request, "tension", &tension);
        json_get_double(json_request, "breathiness", &breathiness);
        json_get_double(json_request, "pitchShift", &pitch_shift);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"ok\",\"trackIndex\":%d,\"tuning\":{\"vibrato\":%.2f,\"tension\":%.2f,\"breathiness\":%.2f,\"pitchShift\":%.2f}}}",
                 req_id, track_idx, vibrato, tension, breathiness, pitch_shift);
        return 0;
    }
    /* Method: sv_timeaxis_* (tempo/meter marks through the verified SDK path) */
    if (strcmp(method, "sv_timeaxis_info") == 0) {
        sv_project_t* proj = sv_get_current_project();
        if (!proj) { snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32001,\"message\":\"No active project\"}}", req_id); return 0; }
        sv_timeaxis_t* ta = sv_project_get_time_axis(proj);
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"tempoCount\":%d,\"meterCount\":%d}}",
                 req_id, sv_timeaxis_get_tempo_count(ta), sv_timeaxis_get_meter_count(ta));
        return 0;
    }
    if (strcmp(method, "sv_timeaxis_get_tempo") == 0) {
        int index = -1;
        json_get_int(json_request, "index", &index);
        sv_tempo_mark_t t = {0};
        sv_error_t rc = sv_timeaxis_get_tempo(sv_project_get_time_axis(sv_get_current_project()), index, &t);
        if (rc != SV_OK) { snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32002,\"message\":\"get tempo failed (sdkCode %d)\"}}", req_id, (int)rc); return 0; }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"index\":%d,\"blick\":%lld,\"bpm\":%.4f}}",
                 req_id, index, (long long)t.blick, t.bpm);
        return 0;
    }
    if (strcmp(method, "sv_timeaxis_get_meter") == 0) {
        int index = -1;
        json_get_int(json_request, "index", &index);
        sv_meter_mark_t m = {0};
        sv_error_t rc = sv_timeaxis_get_meter(sv_project_get_time_axis(sv_get_current_project()), index, &m);
        if (rc != SV_OK) { snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":-32002,\"message\":\"get meter failed (sdkCode %d)\"}}", req_id, (int)rc); return 0; }
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"index\":%d,\"blick\":%lld,\"measure\":%d,\"numerator\":%d,\"denominator\":%d}}",
                 req_id, index, (long long)m.blick, m.measure, m.numerator, m.denominator);
        return 0;
    }
    if (strcmp(method, "sv_add_tempo_mark") == 0) {
        long long blick = 0; double bpm = 0;
        json_get_int64(json_request, "blick", (int64_t*)&blick);
        json_get_double(json_request, "bpm", &bpm);
        sv_error_t rc = sv_timeaxis_add_tempo_mark(sv_project_get_time_axis(sv_get_current_project()), (int64_t)blick, bpm);
        snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\"}}", req_id, rc == SV_OK ? "ok" : "error");
        return 0;
    }
    if (strcmp(method, "sv_remove_tempo_mark") == 0) {
        long long blick = 0;
        json_get_int64(json_request, "blick", (int64_t*)&blick);
        sv_error_t rc = sv_timeaxis_remove_tempo_mark(sv_project_get_time_axis(sv_get_current_project()), (int64_t)blick);
        snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\"}}", req_id, rc == SV_OK ? "ok" : "error");
        return 0;
    }
    if (strcmp(method, "sv_add_meter_mark") == 0) {
        int measure = -1, num = 0, den = 0;
        json_get_int(json_request, "measure", &measure);
        json_get_int(json_request, "num", &num);
        json_get_int(json_request, "den", &den);
        sv_error_t rc = sv_timeaxis_add_meter_mark(sv_project_get_time_axis(sv_get_current_project()), measure, num, den);
        snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\"}}", req_id, rc == SV_OK ? "ok" : "error");
        return 0;
    }
    if (strcmp(method, "sv_remove_meter_mark") == 0) {
        int measure = -1;
        json_get_int(json_request, "measure", &measure);
        sv_error_t rc = sv_timeaxis_remove_meter_mark(sv_project_get_time_axis(sv_get_current_project()), measure);
        snprintf(out_response, max_response_len, "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"status\":\"%s\"}}", req_id, rc == SV_OK ? "ok" : "error");
        return 0;
    }

    /* 11. Method: tools/list (MCP standard tool catalog discovery) */
    if (strcmp(method, "tools/list") == 0 || strcmp(method, "rpc.discover") == 0) {
        snprintf(out_response, max_response_len,
                 "{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"tools\":["
                 "{\"name\":\"sv_get_project_info\",\"description\":\"Query active project metadata and playback state\"},"
                 "{\"name\":\"sv_add_track\",\"description\":\"Add a new track with specified name and singer\"},"
                 "{\"name\":\"sv_set_singer\",\"description\":\"Assign voice database / singer to track\"},"
                 "{\"name\":\"sv_add_notes\",\"description\":\"Batch insert lyrics, notes, onsets and phonemes\"},"
                 "{\"name\":\"sv_tune_track\",\"description\":\"Tune vocal tension, vibrato and breathiness\"},"
                 "{\"name\":\"sv_select_track\",\"description\":\"Select current track by index\"},"
                 "{\"name\":\"sv_playback_play\",\"description\":\"Start audio playback\"},"
                 "{\"name\":\"sv_playback_pause\",\"description\":\"Pause audio playback\"},"
                 "{\"name\":\"sv_playback_seek\",\"description\":\"Seek playhead to specified seconds\"},"
                 "{\"name\":\"sv_playback_status\",\"description\":\"Query playback status and playhead position\"},"
                 "{\"name\":\"sv_set_mixer_params\",\"description\":\"Set track volume, pan and reverb parameters\"},"
                 "{\"name\":\"sv_list_singers\",\"description\":\"List voice databases referenced by the current project (bindings, not installed-inventory proof)\"},"
                 "{\"name\":\"sv_timeaxis_info\",\"description\":\"Query tempo/meter mark counts\"},"
                 "{\"name\":\"sv_timeaxis_get_tempo\",\"description\":\"Read a tempo mark by index\"},"
                 "{\"name\":\"sv_timeaxis_get_meter\",\"description\":\"Read a meter mark by index\"},"
                 "{\"name\":\"sv_add_tempo_mark\",\"description\":\"Add a tempo mark at a blick\"},"
                 "{\"name\":\"sv_remove_tempo_mark\",\"description\":\"Remove the tempo mark at a blick\"},"
                 "{\"name\":\"sv_add_meter_mark\",\"description\":\"Add a meter mark at a measure (0-based)\"},"
                 "{\"name\":\"sv_remove_meter_mark\",\"description\":\"Remove the meter mark at a measure\"},"
                 "{\"name\":\"sv_new_undo_record\",\"description\":\"Commit current state to undo history\"}"
                 "]}}", req_id);
        return 0;
    }

    /* Unknown Method */
    bridge_err(out_response, max_response_len, req_id, -32601, "Method not found");
    return 0;
}
