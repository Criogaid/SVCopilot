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
        if (argErr || !entry) {
            ic->ok = false;
            snprintf(ic->err, sizeof(ic->err), "bad step \"%.60s\"", cursor);
            return;
        }
        /* arity mismatch walks the thunk's error branch, which needs a live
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
                else if (tag == SV_THUNK_TAG_VOID)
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
