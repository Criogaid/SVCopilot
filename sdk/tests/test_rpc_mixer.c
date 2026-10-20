/* Compile the production mixer header with extracted production JSON helpers.
 * Controlled C API stubs exercise admission, full-snapshot preservation,
 * actual readback, partial failure and session ownership without a host. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static bool on_main, dispatch_enabled, active, lazy_root, no_project, no_track, no_mixer;
static bool write_before_error, override_gain, override_pan, override_mix;
static int dispatches, navigation, begins, finishes, gain_reads, pan_reads, fx_reads;
static int writes[3], selected, sequence[3], sequence_count;
static double gain, pan, gain_readback, pan_readback, mix_readback;
static sv_fx_params_v2_t fx, submitted_fx;
static sv_error_t begin_error, finish_error, write_errors[3], fx_read_error, fx_readback_error;

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches;
    if (!dispatch_enabled) return false;
    assert(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_begin(void) {
    assert(on_main); ++begins;
    if (begin_error == SV_OK) active = true;
    return begin_error;
}
sv_error_t sv_session_finish(void) {
    assert(on_main && active); ++finishes;
    if (finish_error == SV_OK) active = false;
    return finish_error;
}
sv_project_t* sv_get_current_project(void) {
    assert(on_main); ++navigation;
    if (lazy_root) active = true;
    return no_project ? NULL : (sv_project_t*)(uintptr_t)1;
}
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(on_main && project); selected = index;
    return !no_track && index == 0 ? (sv_track_t*)(uintptr_t)2 : NULL;
}
sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    assert(on_main && track); return no_mixer ? NULL : (sv_mixer_t*)(uintptr_t)3;
}
double sv_mixer_get_gain_db(sv_mixer_t* mixer) {
    assert(on_main && mixer); ++gain_reads; return override_gain ? gain_readback : gain;
}
double sv_mixer_get_pan(sv_mixer_t* mixer) {
    assert(on_main && mixer); ++pan_reads; return override_pan ? pan_readback : pan;
}
sv_error_t sv_mixer_get_fx_params_v2(sv_mixer_t* mixer, sv_fx_params_v2_t* value) {
    assert(on_main && mixer && value); ++fx_reads; active = true;
    sv_error_t error = sequence_count ? fx_readback_error : fx_read_error;
    if (error != SV_OK) return error;
    *value = fx;
    if (sequence_count && override_mix) value->reverb.dryWetRatio = mix_readback;
    return SV_OK;
}
static sv_error_t start_write(sv_mixer_t* mixer, int field) {
    assert(on_main && active && mixer && sequence_count < 3);
    sequence[sequence_count++] = field; ++writes[field]; return write_errors[field];
}
sv_error_t sv_mixer_set_gain_db(sv_mixer_t* mixer, double value) {
    sv_error_t error = start_write(mixer, 0);
    if (error == SV_OK || write_before_error) gain = value;
    return error;
}
sv_error_t sv_mixer_set_pan(sv_mixer_t* mixer, double value) {
    sv_error_t error = start_write(mixer, 1);
    if (error == SV_OK || write_before_error) pan = value;
    return error;
}
sv_error_t sv_mixer_set_fx_params_v2(sv_mixer_t* mixer, const sv_fx_params_v2_t* value) {
    sv_error_t error = start_write(mixer, 2); submitted_fx = *value;
    if (error == SV_OK || write_before_error) {
        fx = *value; fx.reverb.dryWetRatio = (double)(float)value->reverb.dryWetRatio;
    }
    return error;
}

#include "mixer_helpers_under_test.c"
#include "../backend/live/sv_rpc_mixer.h"

static void reset(void) {
    dispatch_enabled = true;
    on_main = active = lazy_root = no_project = no_track = no_mixer = false;
    write_before_error = override_gain = override_pan = override_mix = false;
    dispatches = navigation = begins = finishes = gain_reads = pan_reads = fx_reads = sequence_count = 0;
    memset(writes, 0, sizeof(writes)); memset(sequence, 0, sizeof(sequence)); selected = -1;
    memset(write_errors, 0, sizeof(write_errors));
    begin_error = finish_error = fx_read_error = fx_readback_error = SV_OK;
    gain = -3.75; pan = -0.125; gain_readback = pan_readback = mix_readback = NAN;
    memset(&fx, 0, sizeof(fx)); memset(&submitted_fx, 0, sizeof(submitted_fx));
    fx.room.enabled = true; fx.room.positionX = -0.75; fx.room.positionY = 0.25;
    fx.room.size = 12; fx.room.reflectionGain = -6;
    fx.postRoomEq.enabled = true;
    for (int i = 0; i < SV_FX_EQ_FILTER_COUNT; ++i) {
        fx.postRoomEq.filters[i].freq = 100 * (i + 1);
        fx.postRoomEq.filters[i].gain = i - 1;
        fx.postRoomEq.filters[i].q = i + 0.5;
    }
    fx.postRoomEq.lowShelf.freq = 80; fx.postRoomEq.lowShelf.gain = 2.25;
    fx.compressor.enabled = true; fx.compressor.attack = 0.125;
    fx.compressor.ratio = 4; fx.compressor.threshold = -15;
    fx.reverb.enabled = false; fx.reverb.type = SV_FX_REVERB_ROOM;
    fx.reverb.preDelay = 0.125; fx.reverb.decay = 3.5; fx.reverb.dryWetRatio = 0.625;
}
static yyjson_doc* request(const char* params, int code) {
    char input[2048], output[4097]; memset(output, 0x5a, sizeof(output));
    snprintf(input, sizeof(input), "{\"method\":\"sv_set_mixer_params\",\"params\":%s,\"id\":\"M\\\"🎵\"}", params);
    assert(set_mixer_rpc(input, output, 4096, "\"M\\\"🎵\"") == 0);
    assert(output[4096] == 0x5a && memchr(output, 0, 4096));
    yyjson_doc* doc = yyjson_read(output, strlen(output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *error = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "M\"🎵"));
    if (code) {
        if (yyjson_get_int(yyjson_obj_get(error, "code")) != code) fprintf(stderr, "%s\n", output);
        assert(!yyjson_obj_get(root, "result") && yyjson_get_int(yyjson_obj_get(error, "code")) == code);
    } else {
        yyjson_val* result = yyjson_obj_get(root, "result");
        assert(!error && yyjson_equals_str(yyjson_obj_get(result, "status"), "ok"));
        assert(yyjson_get_int(yyjson_obj_get(result, "trackIndex")) == selected);
        const char* fields[] = {"gainDb", "pan", "reverbMix"};
        const double values[] = {override_gain ? gain_readback : gain, pan, fx.reverb.dryWetRatio};
        size_t count = 2;
        for (int i = 0; i < 3; ++i) {
            yyjson_val* value = yyjson_obj_get(result, fields[i]);
            if (writes[i]) { assert(yyjson_is_num(value) && yyjson_get_num(value) == values[i]); ++count; }
            else assert(!value);
        }
        assert(yyjson_obj_size(result) == count);
    }
    return doc;
}
static void run(const char* params, int code) { yyjson_doc_free(request(params, code)); }
static void failure(const char* params, int code, sv_error_t sdk, sv_error_t cleanup, int completed, bool attempted) {
    yyjson_doc* doc = request(params, code);
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == sdk);
    assert(yyjson_get_int(yyjson_obj_get(error, "cleanupCode")) == cleanup);
    assert(yyjson_get_int(yyjson_obj_get(error, "completedFields")) == completed);
    assert(yyjson_get_bool(yyjson_obj_get(error, "mutationMayHaveOccurred")) == attempted);
    yyjson_doc_free(doc);
}
int main(void) {
    const char* all = "{\"gainDb\":-2.25,\"pan\":0.125,\"reverbMix\":0.3}";
    const char* bad[] = {
        "null", "[]", "{}", "{\"trackIndex\":0}", "{\"nested\":{\"gainDb\":1}}",
        "{\"gainDb\":1,\"nested\":{\"pan\":0}}", "{\"gainDb\":1,\"other\":0}",
        "{\"gainDb\":true}", "{\"gainDb\":\"1\"}", "{\"gainDb\":null}",
        "{\"gainDb\":[]}", "{\"gainDb\":{\"gainDb\":1}}", "{\"gainDb\":1e999}",
        "{\"gainDb\":-24.0000000001}", "{\"gainDb\":24.0000000001}",
        "{\"gainDb\":1,\"pan\":null}", "{\"gainDb\":1,\"pan\":-1.0000000001}",
        "{\"gainDb\":1,\"pan\":1.0000000001}", "{\"pan\":\"0\"}", "{\"pan\":true}",
        "{\"gainDb\":1,\"reverbMix\":null}", "{\"gainDb\":1,\"reverbMix\":-0.00000001}",
        "{\"gainDb\":1,\"reverbMix\":1.00000001}", "{\"reverbMix\":true}", "{\"reverbMix\":\"0.5\"}",
        "{\"gainDb\":1,\"gainDb\":2}", "{\"gainDb\":1,\"gai\\u006eDb\":2}",
        "{\"pan\":0,\"pan\":1}", "{\"reverbMix\":0.1,\"reverbMix\":0.2}",
        "{\"gainDb\\u0000\":1}", "{\"gainDb\":1,\"trackIndex\":0,\"trackIndex\":1}",
        "{\"gainDb\":1,\"trackIndex\":0.0}", "{\"gainDb\":1,\"trackIndex\":-1}",
        "{\"gainDb\":1,\"trackIndex\":2147483648}", "{\"gainDb\":1,\"trackIndex\":18446744073709551615}",
        "{\"gainDb\":1,\"trackIndex\":false}", "{\"gainDb\":1,\"trackIndex\":\"0\"}"
    };
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        reset(); failure(bad[i], -32602, SV_ERR_INVALID_ARG, SV_OK, 0, false);
        assert(!dispatches && !navigation && !sequence_count && !begins && !finishes && !fx_reads);
        assert(gain == -3.75 && pan == -0.125 && fx.reverb.dryWetRatio == 0.625);
    }
    reset(); sv_fx_params_v2_t original = fx;
    run("{\"gainDb\":-2.125}", 0);
    assert(gain == -2.125 && pan == -0.125 && !memcmp(&fx, &original, sizeof(fx)));
    assert(dispatches == 1 && gain_reads == 1 && !pan_reads && !fx_reads && begins == 1 && finishes == 1 && !active);
    reset(); run("{\"pan\":0.3125}", 0);
    assert(gain == -3.75 && !gain_reads && pan_reads == 1 && !fx_reads);
    reset(); original = fx; run("{\"reverbMix\":0.3}", 0);
    original.reverb.dryWetRatio = 0.3;
    assert(!memcmp(&submitted_fx, &original, sizeof(fx)) && !fx.reverb.enabled);
    original.reverb.dryWetRatio = (double)(float)0.3;
    assert(!memcmp(&fx, &original, sizeof(fx)) && fx_reads == 2 && !gain_reads && !pan_reads);
    assert(gain == -3.75 && pan == -0.125 && dispatches == 1 && !active && finishes == 1);
    reset(); lazy_root = true; fx.reverb.enabled = true; original = fx; run(all, 0);
    original.reverb.dryWetRatio = (double)(float)0.3;
    assert(!memcmp(&fx, &original, sizeof(fx)) && sequence_count == 3);
    assert(sequence[0] == 0 && sequence[1] == 1 && sequence[2] == 2 && !active && finishes == 1);
    reset(); run("{\"trackIndex\":0,\"gainDb\":-24,\"pan\":-1,\"reverbMix\":0}", 0);
    reset(); run("{\"gai\\u006eDb\":24,\"pan\":1,\"reverbMix\":1}", 0);
    reset(); run("{\"gainDb\":-2.2250738585072014e-308,\"pan\":-2.2250738585072014e-308,\"reverbMix\":2.2250738585072014e-308}", 0);
    reset(); override_gain = true; gain_readback = 3.600000000000001;
    yyjson_doc* rounded = request("{\"gainDb\":3.6}", 0);
    yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(rounded), "result");
    assert(yyjson_get_num(yyjson_obj_get(result, "gainDb")) == gain_readback && gain_readback != gain);
    yyjson_doc_free(rounded); assert(!active && finishes == 1);
    reset(); override_gain = true; gain_readback = 3.6 + 128 * DBL_EPSILON;
    failure("{\"gainDb\":3.6}", -32000, SV_ERR_INTERNAL, SV_OK, 1, true);

    /* Every prerequisite read/validation happens before the first write. */
    reset(); fx_read_error = SV_ERR_UNSUPPORTED;
    failure(all, -32006, SV_ERR_UNSUPPORTED, SV_OK, 0, false);
    assert(!sequence_count && !begins && !active && finishes == 1);
    reset(); fx.room.size = 0;
    failure(all, -32602, SV_ERR_INVALID_ARG, SV_OK, 0, false);
    assert(!sequence_count && fx_reads == 1 && !active && finishes == 1);
    reset(); lazy_root = true; no_project = true;
    failure(all, -32000, SV_ERR_NOT_READY, SV_OK, 0, false); assert(!active && finishes == 1 && !sequence_count);
    reset(); lazy_root = true; no_track = true;
    failure(all, -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, 0, false); assert(!active && finishes == 1);
    reset(); lazy_root = true; no_mixer = true;
    failure(all, -32000, SV_ERR_NOT_READY, SV_OK, 0, false); assert(!active && finishes == 1);
    reset(); failure("{\"trackIndex\":2147483647,\"gainDb\":0}", -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, 0, false);
    assert(selected == INT_MAX && !sequence_count);
    reset(); dispatch_enabled = false;
    failure(all, -32000, SV_ERR_NOT_READY, SV_OK, 0, false); assert(!navigation && !finishes);
    reset(); begin_error = SV_ERR_NOT_READY;
    failure(all, -32000, SV_ERR_NOT_READY, SV_OK, 0, false); assert(!sequence_count && !active && finishes == 1);
    reset(); begin_error = SV_ERR_NOT_READY;
    failure("{\"gainDb\":1}", -32000, SV_ERR_NOT_READY, SV_OK, 0, false); assert(!sequence_count && !active && !finishes);

    /* Failures keep completed native effects; no silent retry or rollback. */
    for (int field = 0; field < 3; ++field) {
        reset(); write_errors[field] = SV_ERR_INTERNAL; write_before_error = true;
        failure(all, -32000, SV_ERR_INTERNAL, SV_OK, field, true);
        assert(sequence_count == field + 1 && !active && finishes == 1);
        assert(gain == -2.25 && (field == 0 || pan == 0.125));
        assert(!gain_reads && !pan_reads && fx_reads == 1);
    }
    reset(); write_errors[1] = SV_ERR_INTERNAL; finish_error = SV_ERR_NOT_READY;
    failure(all, -32000, SV_ERR_INTERNAL, SV_ERR_NOT_READY, 1, true);
    assert(active && finishes == 1 && !writes[2]);
    reset(); finish_error = SV_ERR_INTERNAL;
    failure(all, -32000, SV_ERR_INTERNAL, SV_ERR_INTERNAL, 3, true); assert(active && finishes == 1);
    reset(); fx_readback_error = SV_ERR_INTERNAL;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true); assert(!active && fx_reads == 2);
    reset(); override_gain = true;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true); assert(!pan_reads && !active);
    reset(); override_gain = true; gain_readback = 0;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true);
    reset(); override_pan = true; pan_readback = 0;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true);
    reset(); override_mix = true;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true);
    reset(); override_mix = true; mix_readback = 0.5;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true);

    /* Explicit caller ownership survives success and each failure phase. */
    reset(); active = true; run(all, 0); assert(active && !begins && !finishes);
    reset(); active = true; no_track = true;
    failure(all, -32602, SV_ERR_OUT_OF_PROJECT, SV_OK, 0, false); assert(active && !finishes);
    reset(); active = true; fx_read_error = SV_ERR_INTERNAL;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 0, false); assert(active && !finishes && !sequence_count);
    reset(); active = true; write_errors[2] = SV_ERR_NOT_READY;
    failure(all, -32000, SV_ERR_NOT_READY, SV_OK, 2, true); assert(active && !finishes);
    reset(); active = true; fx_readback_error = SV_ERR_INTERNAL;
    failure(all, -32000, SV_ERR_INTERNAL, SV_OK, 3, true); assert(active && !finishes);

    /* A long ID or insufficient response capacity cannot start a mutation. */
    for (int long_id = 0; long_id < 2; ++long_id) {
        reset(); char output[257], id[242]; memset(output, 0x5a, sizeof(output));
        memset(id, 'x', sizeof(id)); id[0] = '"'; id[sizeof(id) - 2] = '"'; id[sizeof(id) - 1] = 0;
        size_t capacity = long_id ? 256 : 128;
        assert(set_mixer_rpc("{\"params\":{\"gainDb\":1,\"pan\":0.3,\"reverbMix\":0.3}}", output, capacity, long_id ? id : "1") == 0);
        assert((unsigned char)output[capacity] == 0x5a && memchr(output, 0, capacity));
        yyjson_doc* doc = yyjson_read(output, strlen(output), 0); assert(doc);
        assert(yyjson_obj_get(yyjson_doc_get_root(doc), "error") && !yyjson_obj_get(yyjson_doc_get_root(doc), "result"));
        yyjson_doc_free(doc); assert(!dispatches && !navigation && !sequence_count && !begins && !finishes);
    }
    puts("Mixer RPC strict patch/full FX/readback/partial failure/session contract: passed");
    return 0;
}
