/* Resolve the public entry from the deployed adapter; retain raw C responses.
 * Fixed read/rejection cases or one bounded product request. The enclosing
 * exact-owner probe captures model/history before and after. */
#include "sv_rpc_dispatcher.h"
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
        "sv_list_singers", "sv_list_installed_singers", "sv_add_track"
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
