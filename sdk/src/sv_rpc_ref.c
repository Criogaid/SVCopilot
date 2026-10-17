/* JSON adapter for the SDK's reference-offset setters. Indices are C-side (zero-based). */
#include "sv_sdk.h"
#include "../third_party/yyjson/yyjson.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int track_index, ref_index;
    bool pitch;
    union { int64_t time; double pitch; } value;
    sv_error_t status;
} RefOffsetRequest;

static void ref_offset_main(void* parameter) {
    RefOffsetRequest* call = parameter;
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = project ? sv_project_get_track(project, call->track_index) : NULL;
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    sv_group_ref_t* ref = sv_track_get_group_ref(track, call->ref_index);
    if (!ref) { call->status = SV_ERR_OUT_OF_RANGE; return; }
    call->status = call->pitch ? sv_group_ref_set_pitch_offset(ref, call->value.pitch)
                              : sv_group_ref_set_time_offset(ref, call->value.time);
    if (call->status != SV_OK) return;
    if (call->pitch) call->value.pitch = sv_group_ref_get_pitch_offset(ref);
    else call->value.time = sv_group_ref_get_time_offset(ref);
}

void sv_rpc_ref_offset(const char* request, bool pitch, char* out, size_t capacity) {
    const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603}}";
    if (capacity < sizeof(fallback)) return;
    memcpy(out, fallback, sizeof(fallback));
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* params = yyjson_obj_get(root, "params");
    yyjson_val* track = yyjson_obj_get(params, "trackIndex");
    yyjson_val* ref = yyjson_obj_get(params, "refIndex");
    yyjson_val* value = yyjson_obj_get(params, "value");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    int code = -32602;
    const char* error = "params.trackIndex and params.refIndex must be nonnegative int32 values";
    RefOffsetRequest call = {.pitch = pitch, .status = SV_ERR_NOT_READY};
    if (!input) { code = -32700; error = "invalid JSON"; }
    else if (!yyjson_is_obj(root) || !valid_id || !yyjson_equals_str(yyjson_obj_get(root, "method"),
             pitch ? "sv_set_group_ref_pitch_offset" : "sv_set_group_ref_time_offset")) {
        code = -32600; error = "invalid request method or id";
    } else if (!yyjson_is_obj(params) || !yyjson_is_int(track) || !yyjson_is_int(ref) ||
               yyjson_get_sint(track) < 0 || yyjson_get_sint(track) > INT_MAX ||
               yyjson_get_sint(ref) < 0 || yyjson_get_sint(ref) > INT_MAX) {
        /* Keep the index validation error. */
    } else if (pitch ? (!yyjson_is_num(value) || !isfinite(yyjson_get_num(value)) ||
                        yyjson_get_num(value) < INT32_MIN || yyjson_get_num(value) > INT32_MAX)
                     : (!yyjson_is_int(value) || (yyjson_is_uint(value) && yyjson_get_uint(value) > INT64_MAX))) {
        error = pitch ? "params.value must be a finite number in the int32 range (semitones)"
                      : "params.value must be a signed int64 (blick)";
    } else {
        call.track_index = (int)yyjson_get_sint(track);
        call.ref_index = (int)yyjson_get_sint(ref);
        if (pitch) call.value.pitch = yyjson_get_num(value);
        else call.value.time = yyjson_get_sint(value);
        if (!sv_run_on_main_thread(ref_offset_main, &call)) call.status = SV_ERR_NOT_READY;
        code = call.status == SV_OK ? 0 : call.status == SV_ERR_INVALID_ARG ? -32602 : -32000;
        error = "reference offset operation failed";
    }
    yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
    if (output) {
        yyjson_mut_val* response = yyjson_mut_obj(output);
        yyjson_mut_val* payload = yyjson_mut_obj(output);
        bool ok = yyjson_mut_obj_add_str(output, response, "jsonrpc", "2.0") &&
            yyjson_mut_obj_add_val(output, response, "id", id && valid_id ? yyjson_val_mut_copy(output, id) : yyjson_mut_null(output));
        if (code) {
            ok = ok && yyjson_mut_obj_add_int(output, payload, "code", code) &&
                yyjson_mut_obj_add_str(output, payload, "message", error) &&
                yyjson_mut_obj_add_int(output, payload, "sdkCode", call.status) &&
                yyjson_mut_obj_add_val(output, response, "error", payload);
        } else {
            ok = ok && yyjson_mut_obj_add_val(output, payload, "value", pitch ? yyjson_mut_real(output, call.value.pitch)
                                                                                 : yyjson_mut_sint(output, call.value.time)) &&
                yyjson_mut_obj_add_val(output, response, "result", payload);
        }
        size_t length = 0;
        char* encoded = ok ? yyjson_mut_val_write(response, 0, &length) : NULL;
        if (encoded && length < capacity) memcpy(out, encoded, length + 1);
        free(encoded);
        yyjson_mut_doc_free(output);
    }
    yyjson_doc_free(input);
}
