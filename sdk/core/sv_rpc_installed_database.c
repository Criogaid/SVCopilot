/* Exact installed selector and track binding; compose public C operations. */
#include "sv_sdk.h"
#include "sv_bridge_json.h"
#include "sv_database_contract.h"
#include "sv_rpc_database_json.h"
#include <limits.h>
#include <string.h>

typedef struct {
    char name[sizeof(((sv_database_desc_t*)0)->name)];
    char version[sizeof(((sv_database_desc_t*)0)->version)];
    int track_index, code;
    bool binding, attempted;
    sv_database_desc_t database;
    sv_error_t status, cleanup;
    const char* id;
    char* out;
    size_t capacity;
} InstalledDatabaseCall;

static size_t installed_database_result(const InstalledDatabaseCall* call) {
    yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* response = document ? yyjson_mut_obj(document) : NULL;
    yyjson_mut_val* result = document ? yyjson_mut_obj(document) : NULL;
    yyjson_mut_val* database = sv_rpc_database_json(document, &call->database);
    bool ok = response && result && database &&
        yyjson_mut_obj_add_str(document, response, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(document, response, "id", yyjson_mut_raw(document, call->id));
    if (ok && call->binding)
        ok = yyjson_mut_obj_add_str(document, result, "status", "ok") &&
             yyjson_mut_obj_add_int(document, result, "trackIndex", call->track_index);
    ok = ok && yyjson_mut_obj_add_val(document, result, "database", database) &&
        yyjson_mut_obj_add_val(document, response, "result", result);
    size_t written = ok ? bridge_write_json(call->out, call->capacity, response) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(document);
    return written;
}

static bool installed_database_encoding(InstalledDatabaseCall* call, size_t written) {
    if (written != BRIDGE_OVERFLOW && written != BRIDGE_ENCODING_ERROR) return true;
    call->code = written == BRIDGE_OVERFLOW ? -32006 : -32603;
    call->status = written == BRIDGE_OVERFLOW ? SV_ERR_OUT_OF_RANGE : SV_ERR_INTERNAL;
    return false;
}

static void installed_database_main(void* parameter) {
    InstalledDatabaseCall* call = parameter;
    /* Capture before either the installed query or lazy project navigation. */
    const bool own_session = !sv_session_is_active();
    call->status = sv_singers_get_installed_database(call->name, call->version, &call->database);
    if (call->status != SV_OK || !call->binding) goto finish;
    /* The C selector has released its manager lock. Reserve the complete
     * success, including escaped descriptor fields and ID, before any write. */
    if (!installed_database_encoding(call, installed_database_result(call))) goto finish;
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project, call->track_index);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    /* Keep the C setter inside this callback's bracket until readback; an
     * existing caller bracket is never finished or restarted by this route. */
    if (!sv_session_is_active()) {
        call->status = sv_session_begin();
        if (call->status != SV_OK) goto finish;
    }
    call->attempted = true;
    call->status = sv_track_set_database(track, &call->database);
    if (call->status == SV_OK) call->status = sv_track_get_database(track, &call->database);
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static bool installed_database_params(yyjson_val* params, InstalledDatabaseCall* call) {
    if (!yyjson_is_obj(params)) return false;
    const char* keys[] = {"name", "version", "trackIndex"};
    const size_t count = call->binding ? 3 : 2;
    unsigned seen = 0;
    yyjson_obj_iter iterator = yyjson_obj_iter_with(params);
    yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iterator))) {
        for (size_t i = 0; i < count; ++i) {
            if (!yyjson_equals_str(key, keys[i])) continue;
            if (seen & (1u << i)) return false;
            seen |= 1u << i;
        }
    }
    if (!bridge_copy_string(yyjson_obj_get(params, "name"), call->name, sizeof(call->name)) ||
        !bridge_copy_string(yyjson_obj_get(params, "version"), call->version, sizeof(call->version)) ||
        sv_installed_database_key_validate(call->name, call->version) != SV_OK) return false;
    if (call->binding) {
        yyjson_val* index = yyjson_obj_get(params, "trackIndex");
        if (!yyjson_is_int(index) || yyjson_get_sint(index) < 0 || yyjson_get_uint(index) > INT_MAX) return false;
        call->track_index = (int)yyjson_get_sint(index);
    }
    return true;
}

static void installed_database_error(const InstalledDatabaseCall* call, const char* message) {
    yyjson_mut_doc* document = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* response = document ? yyjson_mut_obj(document) : NULL;
    yyjson_mut_val* error = document ? yyjson_mut_obj(document) : NULL;
    bool ok = response && error &&
        yyjson_mut_obj_add_str(document, response, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(document, response, "id", yyjson_mut_raw(document, call->id)) &&
        yyjson_mut_obj_add_int(document, error, "code", call->code) &&
        yyjson_mut_obj_add_str(document, error, "message", message) &&
        yyjson_mut_obj_add_int(document, error, "sdkCode", call->status) &&
        yyjson_mut_obj_add_int(document, error, "cleanupCode", call->cleanup) &&
        yyjson_mut_obj_add_bool(document, error, "attempted", call->attempted) &&
        yyjson_mut_obj_add_val(document, response, "error", error);
    size_t written = ok ? bridge_write_json(call->out, call->capacity, response) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(document);
    if (written == BRIDGE_OVERFLOW) bridge_err(call->out, call->capacity, call->id, -32006, "resultTooLarge");
    else if (written == BRIDGE_ENCODING_ERROR) bridge_err(call->out, call->capacity, call->id, -32603, "result encoding failed");
}

bool sv_rpc_installed_database(const char* request, const char* method, char* out, size_t capacity) {
    if (!method) return false;
    const bool binding = !strcmp(method, "sv_bind_installed_singer");
    if (!binding && strcmp(method, "sv_get_installed_database")) return false;
    if (!request || !out || capacity < 64) { if (out && capacity) out[0] = 0; return true; }
    SvRpcEnvelope envelope;
    if (!sv_rpc_request_begin(&envelope, request, out, capacity)) {
        sv_rpc_response_end(&envelope, out, capacity); return true;
    }
    InstalledDatabaseCall call = {.binding = binding, .status = SV_ERR_INVALID_ARG,
        .id = envelope.encoded_id ? envelope.encoded_id : "null", .out = out, .capacity = capacity};
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(envelope.document), "params");
    const char* message = binding ? "installed database binding or readback failed" : "installed database query failed";
    if (strcmp(envelope.method, method)) {
        call.code = -32600; message = "request method does not match selected route";
    } else if (!installed_database_params(params, &call)) {
        call.code = -32602; message = "require unique direct name/version and a nonnegative int32 trackIndex for binding";
    } else {
        if (!sv_run_on_main_thread(installed_database_main, &call)) call.status = SV_ERR_NOT_READY;
        if (call.status == SV_OK) installed_database_encoding(&call, installed_database_result(&call));
        if (!call.code && call.status != SV_OK)
            call.code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_NULL_PTR ? -32602 :
                call.status == SV_ERR_OUT_OF_PROJECT ? -32004 : call.status == SV_ERR_UNSUPPORTED ? -32006 :
                call.status == SV_ERR_OUT_OF_RANGE ? -32007 : -32000;
        if (call.code == -32603) message = "result encoding failed";
        else if (call.code == -32006 && call.status == SV_ERR_OUT_OF_RANGE) message = "resultTooLarge";
    }
    if (call.code) installed_database_error(&call, message);
    sv_rpc_response_end(&envelope, out, capacity);
    return true;
}
