/* Include after the single-note RPC owner in sv_rpc_legacy.c. The legacy
 * pitch-only route shares its typed parent, setter and session handling;
 * it never applies the other edit-note fields or adds an undo record. */
#ifndef SV_RPC_PITCH_H
#define SV_RPC_PITCH_H

static bool pitch_rpc_result(char* out, size_t capacity, const char* id, double pitch) {
    char result[64];
    snprintf(result, sizeof(result), "{\"status\":\"ok\",\"pitch\":%.1f}", pitch);
    return bridge_ok(out, capacity, id, result);
}

static int set_pitch_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    const char* keys[] = {"track", "ref", "note", "pitch"};
    RpcEditNote call = {.remaining = -1, .mask = 1u, .status = SV_ERR_INVALID_ARG};
    yyjson_val* value = yyjson_obj_get(params, "pitch");
    bool valid = rpc_unique_fields(params, keys, sizeof(keys)/sizeof(*keys)) &&
        rpc_note_index(params, "track", 0, &call.track) &&
        rpc_note_index(params, "ref", -1, &call.ref) &&
        rpc_note_index(params, "note", 0, &call.note) && yyjson_is_num(value);
    call.pitch = yyjson_get_num(value);
    valid = valid && isfinite(call.pitch) && call.pitch >= 0 && call.pitch <= 127;
    yyjson_doc_free(input);
    if (valid) {
        /* Reserve the widest permitted readback before any side effect. The
         * one-decimal success format is retained from this legacy route. */
        if (!pitch_rpc_result(out, capacity, id, 127.0)) return 0;
        if (!sv_run_on_main_thread(edit_note_main, &call)) call.status = SV_ERR_NOT_READY;
        /* edit_note_main replaces pitch with the actual C getter result after
         * its successful setter; a bad readback must not become JSON success. */
        if (call.status == SV_OK && (!isfinite(call.pitch) || call.pitch < 0 || call.pitch > 127))
            call.status = SV_ERR_INTERNAL;
    }
    if (call.status == SV_OK) {
        pitch_rpc_result(out, capacity, id, call.pitch);
    } else {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_OUT_OF_PROJECT ||
            call.status == SV_ERR_OUT_OF_RANGE ? -32602 : call.status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
        int written = snprintf(out, capacity,
            "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"pitch operation failed\",\"sdkCode\":%d,\"cleanupCode\":%d,\"completedFields\":%d,\"mutationMayHaveOccurred\":%s}}",
            id, code, (int)call.status, (int)call.cleanup, call.completed, call.attempted ? "true" : "false");
        if (written < 0 || (size_t)written >= capacity)
            bridge_err(out, capacity, id, -32006, "resultTooLarge");
    }
    return 0;
}
#endif
