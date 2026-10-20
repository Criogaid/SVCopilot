/* Include after rpc_track_index/rpc_unique_fields in sv_rpc_legacy.c.
 * This compatibility route cannot normally add to a project Track: its
 * embedded main reference already exists and the C sharing API is detached
 * only. Preserve that C contract rather than constructing a synthetic success. */
#ifndef SV_RPC_MAIN_REF_H
#define SV_RPC_MAIN_REF_H

typedef struct {
    int track_index, ref_index, refs_count;
    bool attempted;
    sv_error_t status, cleanup;
} RpcMainRef;

static void main_ref_rpc_main(void* parameter) {
    RpcMainRef* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project, call->track_index);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    call->attempted = true;
    call->ref_index = sv_track_add_main_group_ref(track);
    if (call->ref_index < 0) { call->status = (sv_error_t)call->ref_index; goto finish; }
    call->refs_count = sv_track_get_num_groups(track);
    call->status = call->refs_count > call->ref_index ? SV_OK : SV_ERR_INTERNAL;
    /* The C owner supplies its actual result and native history semantics.
     * Do not add another newUndoRecord or navigate outside this callback. */
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static bool main_ref_rpc_result(char* out, size_t capacity, const char* id, int index, int count) {
    char result[96];
    snprintf(result, sizeof(result), "{\"status\":\"ok\",\"refIndex\":%d,\"refsCount\":%d}", index, count);
    return bridge_ok(out, capacity, id, result);
}

static int main_ref_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* params = yyjson_obj_get(root, "params");
    const char* keys[] = {"trackIndex"};
    RpcMainRef call = {.ref_index = -1, .status = SV_ERR_INVALID_ARG};
    bool valid = yyjson_is_obj(root) && (!params || rpc_unique_fields(params, keys, 1)) &&
        rpc_track_index(params, &call.track_index);
    yyjson_doc_free(input);
    if (valid) {
        if (!main_ref_rpc_result(out, capacity, id, INT_MAX, INT_MAX)) return 0;
        if (!sv_run_on_main_thread(main_ref_rpc_main, &call)) call.status = SV_ERR_NOT_READY;
    }
    if (call.status == SV_OK) main_ref_rpc_result(out, capacity, id, call.ref_index, call.refs_count);
    else {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_NULL_PTR ||
            call.status == SV_ERR_OUT_OF_PROJECT || call.status == SV_ERR_OUT_OF_RANGE ? -32602 :
            call.status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
        const char* message = "main reference operation or readback failed";
        if (!valid) message = "params must be an object with a nonnegative int32 trackIndex and no duplicate trackIndex";
        else if (call.cleanup != SV_OK && call.ref_index >= 0 && call.refs_count > call.ref_index)
            message = "main reference session finish failed";
        else if (call.ref_index == SV_ERR_INVALID_ARG && call.attempted)
            message = "main-group sharing requires a detached Track; an attached Track already has its main reference";
        else if (call.status == SV_ERR_OUT_OF_PROJECT || call.status == SV_ERR_OUT_OF_RANGE)
            message = "target Track is outside the current project";
        else if (call.status == SV_ERR_NULL_PTR) message = "main reference receiver is missing";
        else if (call.status == SV_ERR_NOT_READY || call.status == SV_ERR_NOT_INITIALIZED)
            message = "main reference model or session is not ready";
        else if (call.status == SV_ERR_UNSUPPORTED) message = "main reference operation is unsupported";
        int written = snprintf(out, capacity,
            "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"%s\",\"sdkCode\":%d,\"cleanupCode\":%d,\"mutationMayHaveOccurred\":%s}}",
            id, code, message, (int)call.status, (int)call.cleanup, call.attempted ? "true" : "false");
        if (written < 0 || (size_t)written >= capacity) bridge_err(out, capacity, id, -32006, "resultTooLarge");
    }
    return 0;
}
#endif
