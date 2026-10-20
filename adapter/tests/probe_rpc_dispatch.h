/* Resolve the public entry from the deployed adapter; retain raw C responses.
 * Fixed read/rejection cases or one bounded product request. The enclosing
 * exact-owner probe captures model/history before and after. */
#include "sv_rpc_dispatcher.h"
/* Single exported public query on the worker; no private manager ABI. */
static int installed_database_query(yyjson_val* request, Capture* before, yyjson_mut_val* root,
                                    HMODULE adapter) {
    yyjson_val* input = yyjson_obj_get(request, "installedDatabaseQuery");
    yyjson_val* name = yyjson_obj_get(input, "name");
    yyjson_val* version = yyjson_obj_get(input, "version");
    yyjson_val* setup = yyjson_obj_get(input, "setup");
    const char* optional[] = {"nullName", "nullVersion", "nullOutput", "invalidNameUtf8"};
    bool valid = yyjson_is_obj(input) && yyjson_is_str(name) && yyjson_is_str(version)
        && yyjson_get_len(name) <= 128 && yyjson_get_len(version) <= 64
        && !memchr(yyjson_get_str(name), 0, yyjson_get_len(name))
        && !memchr(yyjson_get_str(version), 0, yyjson_get_len(version))
        && yyjson_is_int(setup) && yyjson_get_sint(setup) >= 0 && yyjson_get_sint(setup) <= 2;
    for (size_t i = 0; i < sizeof(optional)/sizeof(*optional); ++i) {
        yyjson_val* value = yyjson_obj_get(input, optional[i]);
        if (value && !yyjson_is_bool(value)) valid = false;
    }
    if (!valid) return SV_ERR_INVALID_ARG;
    __typeof__(&sv_singers_get_installed_database) query = adapter ?
        (__typeof__(&sv_singers_get_installed_database))(uintptr_t)GetProcAddress(adapter, "sv_singers_get_installed_database") : NULL;
    yyjson_mut_doc* doc = before->doc;
    yyjson_mut_obj_add_bool(doc, root, "installedDatabaseExported", query != NULL);
    if (!query) return SV_ERR_UNSUPPORTED;
    int preparation = SV_OK;
    int mode = (int)yyjson_get_sint(setup);
    if (mode == 2) preparation = api_sv_session_end();
    else if (mode == 1 && api_sv_session_is_active()) preparation = api_sv_session_finish();
    if (preparation != SV_OK) return preparation;
    void* environment = api_sv_session_env();
    bool active = api_sv_session_is_active();
    bool null_name = yyjson_get_bool(yyjson_obj_get(input, "nullName"));
    bool null_version = yyjson_get_bool(yyjson_obj_get(input, "nullVersion"));
    bool null_output = yyjson_get_bool(yyjson_obj_get(input, "nullOutput"));
    const char* name_bytes = yyjson_get_bool(yyjson_obj_get(input, "invalidNameUtf8")) ? "\xc0\xaf" : yyjson_get_str(name);
    struct { uint64_t prefix; sv_database_desc_t data; uint64_t suffix; } storage;
    memset(&storage, 0xa5, sizeof(storage));
    yyjson_mut_val* value = yyjson_mut_obj(doc);
    yyjson_mut_obj_add_val(doc, root, "installedDatabaseC", value);
    text(doc, value, "name", null_name ? NULL : yyjson_get_str(name));
    text(doc, value, "version", null_version ? NULL : yyjson_get_str(version));
    yyjson_mut_obj_add_bool(doc, value, "nullOutput", null_output);
    yyjson_mut_obj_add_uint(doc, value, "bytes", sizeof(storage.data));
    hex_value(doc, value, "beforeHex", &storage.data, sizeof(storage.data));
    hex_value(doc, value, "guardedBeforeHex", &storage, sizeof(storage));
    hex_value(doc, value, "nameHex", name_bytes, strlen(name_bytes));
    sv_error_t status = query(null_name ? NULL : name_bytes,
                             null_version ? NULL : yyjson_get_str(version),
                             null_output ? NULL : &storage.data);
    bool guards = storage.prefix == UINT64_C(0xa5a5a5a5a5a5a5a5)
        && storage.suffix == storage.prefix;
    yyjson_mut_obj_add_int(doc, value, "status", status);
    yyjson_mut_obj_add_bool(doc, value, "guards", guards);
    yyjson_mut_obj_add_uint(doc, value, "worker", GetCurrentThreadId());
    yyjson_mut_obj_add_bool(doc, value, "environmentBefore", environment != NULL);
    yyjson_mut_obj_add_bool(doc, value, "environmentAfter", api_sv_session_env() != NULL);
    yyjson_mut_obj_add_bool(doc, value, "sameEnvironment", environment == api_sv_session_env());
    yyjson_mut_obj_add_bool(doc, value, "activeBefore", active);
    yyjson_mut_obj_add_bool(doc, value, "activeAfter", api_sv_session_is_active());
    hex_value(doc, value, "afterHex", &storage.data, sizeof(storage.data));
    hex_value(doc, value, "guardedAfterHex", &storage, sizeof(storage));
    if (status == SV_OK && !null_output)
        yyjson_mut_obj_add_val(doc, value, "database", sdk_database_value(doc, &storage.data));
    return guards ? SV_OK : SV_ERR_INTERNAL;
}

static int rpc_scalar_request(yyjson_val* request, Capture* before, yyjson_mut_val* root,
                              __typeof__(&sv_rpc_dispatch) dispatch) {
    yyjson_val* wire = yyjson_obj_get(request, "rawRpc");
    yyjson_val* cap = yyjson_obj_get(request, "rawRpcCapacity");
    yyjson_val* setup = yyjson_obj_get(request, "rawRpcSetup");
    if (!yyjson_is_str(wire) || yyjson_get_len(wire) > 8192 ||
        memchr(yyjson_get_str(wire), 0, yyjson_get_len(wire)) ||
        !yyjson_is_int(cap) || yyjson_get_sint(cap) < 64 || yyjson_get_sint(cap) > 4096 ||
        !yyjson_is_int(setup) || yyjson_get_sint(setup) < 0 || yyjson_get_sint(setup) > 2)
        return SV_ERR_INVALID_ARG;
    yyjson_doc* input = yyjson_read(yyjson_get_str(wire), yyjson_get_len(wire), 0);
    yyjson_val* method = yyjson_obj_get(yyjson_doc_get_root(input), "method");
    static const char* allowed[] = {
        "sv_set_group_ref_time_offset", "sv_set_group_ref_pitch_offset", "sv_set_track_muted",
        "sv_set_track_solo", "sv_set_track_bounced", "sv_set_mixer_gain", "sv_set_mixer_pan",
        "sv_set_note_lyrics", "sv_set_note_phonemes", "sv_get_voice", "sv_get_track_name",
        "sv_set_track_name", "sv_track_add_main_ref", "sv_add_notes", "sv_batch_edit_notes",
        "sv_list_singers", "sv_list_installed_singers", "sv_add_track",
        "sv_get_installed_database", "sv_bind_installed_singer"
    };
    bool accepted = false;
    for (size_t i = 0; i < sizeof(allowed)/sizeof(*allowed); ++i)
        accepted = accepted || yyjson_equals_str(method, allowed[i]);
    yyjson_doc_free(input);
    if (!accepted) return SV_ERR_INVALID_ARG;
    int preparation = SV_OK;
    int mode = (int)yyjson_get_sint(setup);
    if (mode == 2) preparation = api_sv_session_end();
    else if (mode == 1 && api_sv_session_is_active()) preparation = api_sv_session_finish();
    if (preparation != SV_OK) return preparation;
    void* environment = api_sv_session_env();
    bool active = api_sv_session_is_active();
    struct { uint64_t prefix; unsigned char data[4096]; uint64_t suffix; } storage;
    memset(&storage, 0x5a, sizeof(storage));
    size_t capacity = (size_t)yyjson_get_sint(cap);
    int status = dispatch(yyjson_get_str(wire), (char*)storage.data, capacity);
    bool guards = storage.prefix == UINT64_C(0x5a5a5a5a5a5a5a5a) && storage.suffix == storage.prefix;
    for (size_t i = capacity; i < sizeof(storage.data); ++i)
        if (storage.data[i] != 0x5a) guards = false;
    bool terminated = memchr(storage.data, 0, capacity) != NULL;
    yyjson_mut_doc* doc = before->doc;
    yyjson_mut_val* row = yyjson_mut_obj(doc);
    yyjson_mut_obj_add_val(doc, root, "rawRpcC", row);
    text(doc, row, "request", yyjson_get_str(wire));
    text(doc, row, "response", terminated ? (char*)storage.data : NULL);
    yyjson_mut_obj_add_int(doc, row, "status", status);
    yyjson_mut_obj_add_uint(doc, row, "capacity", capacity);
    yyjson_mut_obj_add_bool(doc, row, "guards", guards);
    yyjson_mut_obj_add_bool(doc, row, "environmentBefore", environment != NULL);
    yyjson_mut_obj_add_bool(doc, row, "environmentAfter", api_sv_session_env() != NULL);
    yyjson_mut_obj_add_bool(doc, row, "sameEnvironment", environment == api_sv_session_env());
    yyjson_mut_obj_add_bool(doc, row, "activeBefore", active);
    yyjson_mut_obj_add_bool(doc, row, "activeAfter", api_sv_session_is_active());
    return guards && terminated ? SV_OK : SV_ERR_INTERNAL;
}
static int rpc_dispatch_probe(yyjson_val* request, Capture* before, yyjson_mut_val* root) {
    HMODULE adapter = GetModuleHandleW(L"dwmapi.dll");
    __typeof__(&sv_rpc_dispatch) dispatch = adapter ?
        (__typeof__(&sv_rpc_dispatch))(uintptr_t)GetProcAddress(adapter, "sv_rpc_dispatch") : NULL;
    yyjson_mut_doc* d = before->doc;
    yyjson_mut_obj_add_bool(d, root, "rpcExported", dispatch != NULL);
    if (!dispatch) return SV_ERR_UNSUPPORTED;
    if (yyjson_obj_get(request, "installedDatabaseQuery"))
        return installed_database_query(request, before, root, adapter);
    if (yyjson_obj_get(request, "rawRpc")) return rpc_scalar_request(request, before, root, dispatch);
    static const struct {
        const char* request; size_t capacity; bool null_output; int status, error; const char* id;
    } cases[] = {
        {"{\"method\":\"session.status\",\"id\":11}", 4096, false, 0, 0, "11"},
        {"{\"method\":\"\\u0073ession.status\",\"id\":\"C\\\"\\n🎵\\u0000\"}", 4096, false, 0, 0, "\"C\\\"\\n🎵\\u0000\""},
        {"{\"method\":\"bad\\\"method\",\"id\":18446744073709551615}", 4096, false, 0, -32601, "18446744073709551615"},
        {"{\"method\":\"session.begin\",\"id\":false}", 4096, false, 0, -32600, "null"},
        {"{\"method\":\"session.begin\",\"id\":1,\"id\":2}", 4096, false, 0, -32600, "null"},
        {"{\"method\":\"session.begin\",\"id\":7} junk", 4096, false, 0, -32700, "null"},
        {"{\"method\":\"tools/list\",\"id\":31}", 256, false, 0, -32006, "31"},
        {"{\"method\":\"sv_get_notes\",\"params\":{\"track\":0,\"ref\":1,\"max\":2},\"id\":32}", 4096, false, 0, 0, "32"},
        {"{\"method\":\"session.status\",\"id\":\"0123456789012345678901234567890123456789012345678901234567890123456789\"}", 64, false, -1, 0, "null"},
        {NULL, 4096, false, -1, 0, "null"},
        {"{}", 64, true, -1, 0, "null"},
        {"{}", 0, false, -1, 0, "null"},
    };
    yyjson_mut_val* rows = yyjson_mut_arr(d); yyjson_mut_obj_add_val(d, root, "rpcCases", rows);
    bool valid = true;
    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        struct { uint64_t prefix; unsigned char data[4096]; uint64_t suffix; } storage;
        memset(&storage, 0x5a, sizeof(storage));
        int status = dispatch(cases[i].request, cases[i].null_output ? NULL : (char*)storage.data, cases[i].capacity);
        bool guard = storage.prefix == UINT64_C(0x5a5a5a5a5a5a5a5a) && storage.suffix == storage.prefix;
        for (size_t j = cases[i].null_output ? 0 : cases[i].capacity; j < sizeof(storage.data); ++j)
            if (storage.data[j] != 0x5a) guard = false;
        const char* response = !cases[i].null_output && cases[i].capacity &&
            memchr(storage.data, 0, cases[i].capacity) ? (char*)storage.data : NULL;
        yyjson_mut_val* row = yyjson_mut_obj(d); yyjson_mut_arr_add_val(rows, row);
        text(d, row, "request", cases[i].request); text(d, row, "response", response);
        text(d, row, "expectedId", cases[i].id);
        yyjson_mut_obj_add_uint(d, row, "capacity", cases[i].capacity);
        yyjson_mut_obj_add_bool(d, row, "nullOutput", cases[i].null_output);
        yyjson_mut_obj_add_sint(d, row, "status", status);
        yyjson_mut_obj_add_sint(d, row, "expectedStatus", cases[i].status);
        yyjson_mut_obj_add_sint(d, row, "expectedError", cases[i].error);
        yyjson_mut_obj_add_bool(d, row, "guards", guard);
        valid = valid && status == cases[i].status && guard;
    }
    return valid ? SV_OK : SV_ERR_INTERNAL;
}
