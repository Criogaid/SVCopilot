/* Track-name wire boundary. Model ownership and native undo stay in the C SDK. */
#ifndef SV_RPC_TRACK_NAME_H
#define SV_RPC_TRACK_NAME_H
#include "sv_sdk.h"
#include "../../core/sv_bridge_json.h"
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define RPC_NAME_BYTES 256
typedef struct {
    int track_index;
    const char* input;
    char value[RPC_NAME_BYTES];
    bool attempted;
    sv_error_t status, cleanup;
} RpcTrackName;

static void track_name_main(void* parameter) {
    RpcTrackName* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project, call->track_index);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    if (call->input) {
        call->attempted = true;
        call->status = sv_track_set_name(track, call->input);
        if (call->status != SV_OK) goto finish;
    }
    const char* name = sv_track_get_name(track);
    if (!name) { call->status = SV_ERR_INTERNAL; goto finish; }
    size_t length = strnlen(name, sizeof(call->value));
    if (length == sizeof(call->value)) { call->status = SV_ERR_OUT_OF_RANGE; goto finish; }
    /* The borrowed getter must be copied before notification completion. */
    memcpy(call->value, name, length + 1);
    call->status = SV_OK;
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static bool track_name_result(char* out, size_t capacity, const char* id, const char* name) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = doc ? yyjson_mut_obj(doc) : NULL;
    bool ok = result && yyjson_mut_obj_add_str(doc, result, "status", "ok") &&
              yyjson_mut_obj_add_strcpy(doc, result, "name", name);
    char* json = ok ? yyjson_mut_val_write(result, 0, NULL) : NULL;
    bool written = json && bridge_ok(out, capacity, id, json);
    if (!json) bridge_err(out, capacity, id, -32603, "track name encoding failed");
    free(json);
    yyjson_mut_doc_free(doc);
    return written;
}

static void track_name_error(char* out, size_t capacity, const char* id,
                             const RpcTrackName* call, int code, const char* message) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = doc ? yyjson_mut_obj(doc) : NULL;
    yyjson_mut_val* error = doc ? yyjson_mut_obj(doc) : NULL;
    bool ok = root && error && yyjson_mut_obj_add_str(doc, root, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(doc, root, "id", yyjson_mut_raw(doc, id)) &&
        yyjson_mut_obj_add_int(doc, error, "code", code) &&
        yyjson_mut_obj_add_str(doc, error, "message", message) &&
        yyjson_mut_obj_add_int(doc, error, "sdkCode", call->status) &&
        yyjson_mut_obj_add_int(doc, error, "cleanupCode", call->cleanup) &&
        yyjson_mut_obj_add_bool(doc, error, "mutationMayHaveOccurred", call->attempted) &&
        yyjson_mut_obj_add_val(doc, root, "error", error);
    size_t length = ok ? bridge_write_json(out, capacity, root) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    if (length == BRIDGE_ENCODING_ERROR || length == BRIDGE_OVERFLOW)
        bridge_err(out, capacity, id, -32603, "track name error encoding failed");
}

static void track_name_rpc(const char* request, bool setter, char* out, size_t capacity) {
    if (!request || !out || capacity < 64) return;
    SvRpcEnvelope envelope;
    if (!sv_rpc_request_begin(&envelope, request, out, capacity)) goto finish;
    const char* id = envelope.encoded_id ? envelope.encoded_id : "null";
    const char* method = setter ? "sv_set_track_name" : "sv_get_track_name";
    RpcTrackName call = {.status = SV_ERR_INVALID_ARG};
    int code = -32602;
    const char* message = "params.trackIndex must be a nonnegative int32";
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(envelope.document), "params");
    yyjson_val* index = yyjson_obj_get(params, "trackIndex");
    yyjson_val* name = yyjson_obj_get(params, "name");
    unsigned seen = 0;
    bool duplicate = false;
    yyjson_obj_iter iterator = yyjson_obj_iter_with(params);
    yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iterator))) {
        unsigned bit = yyjson_equals_str(key, "trackIndex") ? 1u :
                       setter && yyjson_equals_str(key, "name") ? 2u : 0u;
        if (seen & bit) duplicate = true;
        seen |= bit;
    }
    if (strcmp(envelope.method, method)) {
        code = -32600; message = "invalid request method";
    } else if (duplicate) {
        message = "duplicate track name parameter";
    } else if (!yyjson_is_obj(params) || !yyjson_is_int(index) ||
               (yyjson_is_uint(index) && yyjson_get_uint(index) > INT_MAX) ||
               yyjson_get_sint(index) < 0 || yyjson_get_sint(index) > INT_MAX) {
        /* Preserve the index validation error. */
    } else if (setter && (!yyjson_is_str(name) || yyjson_get_len(name) >= RPC_NAME_BYTES ||
                          memchr(yyjson_get_str(name), 0, yyjson_get_len(name)))) {
        message = "params.name must be NUL-free UTF-8 shorter than 256 bytes";
    } else {
        call.track_index = (int)yyjson_get_sint(index);
        call.input = setter ? yyjson_get_str(name) : NULL;
        /* The official string setter stores this text verbatim. Reserve its
         * full encoded response, including ID, before attempting a write. */
        if (setter && !track_name_result(out, capacity, id, call.input)) goto finish;
        call.status = SV_ERR_NOT_READY;
        if (!sv_run_on_main_thread(track_name_main, &call)) call.status = SV_ERR_NOT_READY;
        if (call.status == SV_OK) {
            track_name_result(out, capacity, id, call.value);
            goto finish;
        }
        code = call.status == SV_ERR_OUT_OF_PROJECT ? -32004 :
               call.status == SV_ERR_OUT_OF_RANGE || call.status == SV_ERR_UNSUPPORTED ? -32006 :
               call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_NULL_PTR ? -32602 : -32000;
        message = "track name operation failed";
    }
    track_name_error(out, capacity, id, &call, code, message);
finish:
    sv_rpc_response_end(&envelope, out, capacity);
}
#endif
