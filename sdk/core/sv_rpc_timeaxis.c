/* Strict legacy tempo/meter write boundary; no host ABI knowledge. */
#include "sv_rpc_timeaxis.h"
#include "sv_bridge_json.h"
#include "sv_sdk.h"
#include <limits.h>
#include <math.h>
#include <string.h>

typedef enum { ADD_TEMPO, REMOVE_TEMPO, ADD_METER, REMOVE_METER } TimeAxisOp;
static const struct { const char* name; TimeAxisOp operation; } methods[] = {
    {"sv_add_tempo_mark", ADD_TEMPO},
    {"sv_remove_tempo_mark", REMOVE_TEMPO},
    {"sv_add_meter_mark", ADD_METER},
    {"sv_remove_meter_mark", REMOVE_METER},
};
typedef struct {
    TimeAxisOp operation;
    int64_t blick;
    double bpm;
    int measure, numerator, denominator;
    sv_error_t status;
} TimeAxisCall;

static bool signed_blick(yyjson_val* value, int64_t* out) {
    if (!yyjson_is_int(value) || (yyjson_is_uint(value) && yyjson_get_uint(value) > INT64_MAX)) return false;
    *out = yyjson_get_sint(value);
    return true;
}

static bool meter_integer(yyjson_val* value, int minimum, int* out) {
    int64_t number;
    if (!signed_blick(value, &number) || number < minimum || number > INT_MAX) return false;
    *out = (int)number;
    return true;
}

static bool timeaxis_params(yyjson_val* params, TimeAxisCall* call) {
    if (!yyjson_is_obj(params)) return false;
    /* Only direct members supply arguments. Ignore unrelated extension keys,
     * but never let duplicate argument keys select competing values. */
    const char* fields[] = {"blick", "bpm", "measure", "num", "den"};
    unsigned seen = 0;
    yyjson_obj_iter iterator = yyjson_obj_iter_with(params);
    yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iterator))) {
        for (size_t i = 0; i < sizeof(fields)/sizeof(*fields); ++i) {
            if (!yyjson_equals_str(key, fields[i])) continue;
            if (seen & (1u << i)) return false;
            seen |= 1u << i;
        }
    }
    if (call->operation == ADD_TEMPO || call->operation == REMOVE_TEMPO) {
        if (!signed_blick(yyjson_obj_get(params, "blick"), &call->blick)) return false;
        if (call->operation == REMOVE_TEMPO) return true;
        yyjson_val* bpm = yyjson_obj_get(params, "bpm");
        call->bpm = yyjson_get_num(bpm);
        return yyjson_is_num(bpm) && isfinite(call->bpm) && call->bpm > 0;
    }
    if (!meter_integer(yyjson_obj_get(params, "measure"), 0, &call->measure)) return false;
    return call->operation == REMOVE_METER ||
        (meter_integer(yyjson_obj_get(params, "num"), 1, &call->numerator) &&
         meter_integer(yyjson_obj_get(params, "den"), 1, &call->denominator));
}

static void timeaxis_main(void* parameter) {
    TimeAxisCall* call = parameter;
    const bool own_session = !sv_session_is_active();
    /* The project getter may lazily begin a session. Record ownership before
     * navigation so the existing setter cannot leave that implicit session. */
    sv_project_t* project = sv_get_current_project();
    sv_timeaxis_t* axis = project ? sv_project_get_time_axis(project) : NULL;
    call->status = SV_ERR_NOT_READY;
    if (axis) {
        switch (call->operation) {
        case ADD_TEMPO: call->status = sv_timeaxis_add_tempo_mark(axis, call->blick, call->bpm); break;
        case REMOVE_TEMPO: call->status = sv_timeaxis_remove_tempo_mark(axis, call->blick); break;
        case ADD_METER: call->status = sv_timeaxis_add_meter_mark(axis, call->measure, call->numerator, call->denominator); break;
        case REMOVE_METER: call->status = sv_timeaxis_remove_meter_mark(axis, call->measure); break;
        }
    }
    if (own_session && sv_session_is_active()) {
        sv_error_t cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = cleanup;
    }
}

static void timeaxis_error(char* out, size_t capacity, const char* id,
                           int code, const char* message, sv_error_t status) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* response = doc ? yyjson_mut_obj(doc) : NULL;
    yyjson_mut_val* error = doc ? yyjson_mut_obj(doc) : NULL;
    bool ok = response && error && yyjson_mut_obj_add_str(doc, response, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(doc, response, "id", yyjson_mut_raw(doc, id)) &&
        yyjson_mut_obj_add_int(doc, error, "code", code) &&
        yyjson_mut_obj_add_str(doc, error, "message", message) &&
        yyjson_mut_obj_add_int(doc, error, "sdkCode", status) &&
        yyjson_mut_obj_add_val(doc, response, "error", error);
    size_t written = ok ? bridge_write_json(out, capacity, response) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    if (written == BRIDGE_ENCODING_ERROR || written == BRIDGE_OVERFLOW)
        bridge_err(out, capacity, id, code, message);
}

bool sv_rpc_timeaxis(const char* request, const char* method, char* out, size_t capacity) {
    if (!method) return false;
    size_t index = 0;
    while (index < sizeof(methods)/sizeof(*methods) && strcmp(method, methods[index].name)) ++index;
    if (index == sizeof(methods)/sizeof(*methods)) return false;
    if (!request || !out || capacity < 64) return true;
    SvRpcEnvelope envelope;
    if (!sv_rpc_request_begin(&envelope, request, out, capacity)) {
        sv_rpc_response_end(&envelope, out, capacity);
        return true;
    }
    const char* id = envelope.encoded_id ? envelope.encoded_id : "null";
    TimeAxisCall call = {.operation = methods[index].operation, .status = SV_ERR_INVALID_ARG};
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(envelope.document), "params");
    if (strcmp(envelope.method, method)) {
        bridge_err(out, capacity, id, -32600, "request method does not match selected route");
    } else if (!timeaxis_params(params, &call)) {
        timeaxis_error(out, capacity, id, -32602, "invalid tempo/meter parameters", SV_ERR_INVALID_ARG);
    } else if (bridge_ok(out, capacity, id, "{\"status\":\"ok\"}")) {
        /* Keep the fully encoded success only if the actual operation succeeds.
         * No mutation takes place if its complete success cannot be returned. */
        if (!sv_run_on_main_thread(timeaxis_main, &call)) call.status = SV_ERR_NOT_READY;
        if (call.status != SV_OK) {
            int code = call.status == SV_ERR_INVALID_ARG ? -32602 :
                call.status == SV_ERR_OUT_OF_PROJECT ? -32004 :
                call.status == SV_ERR_UNSUPPORTED ? -32006 :
                call.status == SV_ERR_OUT_OF_RANGE ? -32007 : -32000;
            timeaxis_error(out, capacity, id, code, "tempo/meter mutation failed", call.status);
        }
    }
    sv_rpc_response_end(&envelope, out, capacity);
    return true;
}
