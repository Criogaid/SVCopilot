/* Include after rpc_track_index/rpc_unique_fields in sv_rpc_legacy.c.
 * This wire patch composes the public C mixer APIs; it owns no host ABI. */
#ifndef SV_RPC_MIXER_H
#define SV_RPC_MIXER_H
#include "../../core/sv_fx_contract.h"

typedef struct {
    int track_index, completed;
    unsigned mask;
    double gain, pan, mix;
    bool attempted;
    sv_error_t status, cleanup;
} RpcSetMixer;

static void set_mixer_main(void* parameter) {
    RpcSetMixer* call = parameter;
    /* Navigation can activate a session even when no project/track is found. */
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project, call->track_index);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    sv_mixer_t* mixer = sv_track_get_mixer(track);
    if (!mixer) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_fx_params_v2_t fx;
    if (call->mask & 4u) {
        call->status = sv_mixer_get_fx_params_v2(mixer, &fx);
        if (call->status != SV_OK) goto finish;
        /* The wire defines normalized mix explicitly. Preserve enabled/type,
         * preDelay and every other field of the complete getter snapshot. */
        fx.reverb.dryWetRatio = call->mix;
        call->status = sv_fx_validate(&fx);
        if (call->status != SV_OK) goto finish;
    }
    call->status = own_session ? sv_session_begin() : SV_OK;
    if (call->status != SV_OK) goto finish;
    /* Each C setter keeps its own native undo semantics. A later failure does
     * not undo an earlier successful field or claim that the patch is atomic. */
    for (unsigned bit = 1; bit <= 4 && call->status == SV_OK; bit <<= 1) {
        if (!(call->mask & bit)) continue;
        call->attempted = true;
        if (bit == 1) call->status = sv_mixer_set_gain_db(mixer, call->gain);
        else if (bit == 2) call->status = sv_mixer_set_pan(mixer, call->pan);
        else call->status = sv_mixer_set_fx_params_v2(mixer, &fx);
        if (call->status == SV_OK) ++call->completed;
    }
    if (call->status != SV_OK) goto finish;
    if (call->mask & 1u) {
        const double readback = sv_mixer_get_gain_db(mixer);
        /* Gain's coefficient/dB roundtrip can change the last few bits.
         * The C getter has no error channel; reject nonfinite or materially
         * mismatched values while returning the actual rounded readback. */
        const double tolerance = 16 * DBL_EPSILON * fmax(1.0, fabs(call->gain));
        if (!isfinite(readback) || fabs(readback - call->gain) > tolerance) {
            call->status = SV_ERR_INTERNAL; goto finish;
        }
        call->gain = readback;
    }
    if (call->mask & 2u) {
        const double readback = sv_mixer_get_pan(mixer);
        if (!isfinite(readback) || readback != call->pan) {
            call->status = SV_ERR_INTERNAL; goto finish;
        }
        call->pan = readback;
    }
    if (call->mask & 4u) {
        call->status = sv_mixer_get_fx_params_v2(mixer, &fx);
        if (call->status != SV_OK) goto finish;
        const double readback = fx.reverb.dryWetRatio;
        if (!isfinite(readback) || readback < 0 || readback > 1 ||
            readback != (double)(float)call->mix) {
            call->status = SV_ERR_INTERNAL; goto finish;
        }
        call->mix = readback;
    }
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static bool mixer_rpc_result(char* out, size_t capacity, const char* id, const RpcSetMixer* call) {
    /* Fixed keys, finite doubles and an int32 index fit in this local buffer. */
    char result[256];
    int length = snprintf(result, sizeof(result), "{\"status\":\"ok\",\"trackIndex\":%d", call->track_index);
    if (call->mask & 1u) length += snprintf(result + length, sizeof(result) - (size_t)length, ",\"gainDb\":%.17g", call->gain);
    if (call->mask & 2u) length += snprintf(result + length, sizeof(result) - (size_t)length, ",\"pan\":%.17g", call->pan);
    if (call->mask & 4u) length += snprintf(result + length, sizeof(result) - (size_t)length, ",\"reverbMix\":%.17g", call->mix);
    result[length++] = '}'; result[length] = 0;
    return bridge_ok(out, capacity, id, result);
}

static int set_mixer_rpc(const char* request, char* out, size_t capacity, const char* id) {
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* params = yyjson_obj_get(yyjson_doc_get_root(input), "params");
    const char* keys[] = {"trackIndex", "gainDb", "pan", "reverbMix"};
    RpcSetMixer call = {.status = SV_ERR_INVALID_ARG};
    bool valid = rpc_unique_fields(params, keys, sizeof(keys)/sizeof(*keys)) &&
        rpc_track_index(params, &call.track_index);
    if (valid) {
        yyjson_obj_iter iter = yyjson_obj_iter_with(params);
        yyjson_val* key;
        while ((key = yyjson_obj_iter_next(&iter))) {
            bool known = false;
            for (size_t i = 0; i < sizeof(keys)/sizeof(*keys); ++i)
                known = known || yyjson_equals_str(key, keys[i]);
            if (!known) valid = false;
        }
    }
    struct { double* value; double lower, upper; } fields[] = {
        {&call.gain, -24, 24}, {&call.pan, -1, 1}, {&call.mix, 0, 1}
    };
    for (unsigned i = 0; valid && i < sizeof(fields)/sizeof(*fields); ++i) {
        yyjson_val* value = yyjson_obj_get(params, keys[i + 1]);
        if (!value) continue;
        const double number = yyjson_get_num(value);
        valid = yyjson_is_num(value) && isfinite(number) &&
            number >= fields[i].lower && number <= fields[i].upper;
        if (valid) { *fields[i].value = number; call.mask |= 1u << i; }
    }
    valid = valid && call.mask;
    yyjson_doc_free(input);
    if (valid) {
        /* Reserve the longest %.17g widths before dispatch, including values
         * whose native float32 readback is longer than the request spelling. */
        RpcSetMixer reserve = call;
        reserve.gain = reserve.pan = -DBL_MIN; reserve.mix = DBL_MIN;
        if (!mixer_rpc_result(out, capacity, id, &reserve)) return 0;
        if (!sv_run_on_main_thread(set_mixer_main, &call)) call.status = SV_ERR_NOT_READY;
    }
    if (call.status == SV_OK) mixer_rpc_result(out, capacity, id, &call);
    else {
        int code = call.status == SV_ERR_INVALID_ARG || call.status == SV_ERR_NULL_PTR ||
            call.status == SV_ERR_OUT_OF_PROJECT || call.status == SV_ERR_OUT_OF_RANGE ? -32602 :
            call.status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
        int written = snprintf(out, capacity,
            "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"mixer update failed\",\"sdkCode\":%d,\"cleanupCode\":%d,\"completedFields\":%d,\"mutationMayHaveOccurred\":%s}}",
            id, code, (int)call.status, (int)call.cleanup, call.completed, call.attempted ? "true" : "false");
        if (written < 0 || (size_t)written >= capacity) bridge_err(out, capacity, id, -32006, "resultTooLarge");
    }
    return 0;
}
#endif
