/* Resolve the public entry from the deployed adapter; retain raw C responses.
 * Read-only/rejected requests only. The shared probe captures model/history. */
#include "sv_rpc_dispatcher.h"
static int rpc_dispatch_probe(Capture* before, yyjson_mut_val* root) {
    HMODULE adapter = GetModuleHandleW(L"dwmapi.dll");
    __typeof__(&sv_rpc_dispatch) dispatch = adapter ?
        (__typeof__(&sv_rpc_dispatch))(uintptr_t)GetProcAddress(adapter, "sv_rpc_dispatch") : NULL;
    yyjson_mut_doc* d = before->doc;
    yyjson_mut_obj_add_bool(d, root, "rpcExported", dispatch != NULL);
    if (!dispatch) return SV_ERR_UNSUPPORTED;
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
