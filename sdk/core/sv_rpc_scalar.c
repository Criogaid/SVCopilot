/* Strict JSON scalar mutations shared by both SDK backends. */
#include "sv_sdk.h"
#include "sv_bridge_json.h"
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef enum { TIME, PITCH, MUTED, SOLO, BOUNCED, GAIN, PAN, LYRICS, PHONEMES } ScalarOp;
typedef enum { INTEGER_VALUE, NUMBER_VALUE, BOOL_VALUE, TEXT_VALUE } ValueKind;
static const struct { const char* method; ScalarOp op; ValueKind kind; } methods[] = {
    {"sv_set_group_ref_time_offset", TIME, INTEGER_VALUE},
    {"sv_set_group_ref_pitch_offset", PITCH, NUMBER_VALUE},
    {"sv_set_track_muted", MUTED, BOOL_VALUE},
    {"sv_set_track_solo", SOLO, BOOL_VALUE},
    {"sv_set_track_bounced", BOUNCED, BOOL_VALUE},
    {"sv_set_mixer_gain", GAIN, NUMBER_VALUE},
    {"sv_set_mixer_pan", PAN, NUMBER_VALUE},
    {"sv_set_note_lyrics", LYRICS, TEXT_VALUE},
    {"sv_set_note_phonemes", PHONEMES, TEXT_VALUE},
};
typedef struct {
    int track, ref, note;
    ScalarOp op;
    union { int64_t integer; double number; bool flag; const char* text; } value;
    sv_error_t status, cleanup;
    bool attempted;
    char* result_text;
} ScalarCall;

static void scalar_main(void* parameter) {
    ScalarCall* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project, call->track);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    sv_group_ref_t* ref = NULL;
    sv_note_t* note = NULL;
    sv_mixer_t* mixer = NULL;
    if (call->op <= PITCH || call->op >= LYRICS) {
        ref = sv_track_get_group_ref(track, call->ref);
        if (!ref) { call->status = SV_ERR_OUT_OF_RANGE; goto finish; }
        if (call->op >= LYRICS) {
            sv_note_group_t* group = sv_group_ref_get_target(ref);
            if (!group) { call->status = SV_ERR_NOT_READY; goto finish; }
            note = sv_note_group_get_note(group, call->note);
            if (!note) { call->status = SV_ERR_OUT_OF_RANGE; goto finish; }
        }
    }
    if (call->op == GAIN || call->op == PAN) {
        mixer = sv_track_get_mixer(track);
        if (!mixer) { call->status = SV_ERR_NOT_READY; goto finish; }
    }
    call->attempted = true;
    switch (call->op) {
    case TIME: call->status = sv_group_ref_set_time_offset(ref, call->value.integer); break;
    case PITCH: call->status = sv_group_ref_set_pitch_offset(ref, call->value.number); break;
    case MUTED: call->status = sv_track_set_muted(track, call->value.flag); break;
    case SOLO: call->status = sv_track_set_solo(track, call->value.flag); break;
    case BOUNCED: call->status = sv_track_set_bounced(track, call->value.flag); break;
    case GAIN: call->status = sv_mixer_set_gain_db(mixer, call->value.number); break;
    case PAN: call->status = sv_mixer_set_pan(mixer, call->value.number); break;
    case LYRICS: call->status = sv_note_set_lyrics(note, call->value.text); break;
    case PHONEMES: call->status = sv_note_set_phonemes(note, call->value.text); break;
    }
    if (call->status != SV_OK) goto finish;
    switch (call->op) {
    case TIME: call->value.integer = sv_group_ref_get_time_offset(ref); break;
    case PITCH: call->value.number = sv_group_ref_get_pitch_offset(ref); break;
    case MUTED: call->value.flag = sv_track_is_muted(track); break;
    case SOLO: call->value.flag = sv_track_is_solo(track); break;
    case BOUNCED: call->value.flag = sv_track_is_bounced(track); break;
    case GAIN: call->value.number = sv_mixer_get_gain_db(mixer); break;
    case PAN: call->value.number = sv_mixer_get_pan(mixer); break;
    case LYRICS: call->value.text = sv_note_get_lyrics(note); break;
    case PHONEMES: call->value.text = sv_note_get_phonemes(note); break;
    }
    if (call->op >= LYRICS) {
        /* Copy before leaving this callback: a live getter's borrowed view
         * belongs to the callback thread/fiber. Serialization runs on caller.
         * Note text audit: captures/revalidation-20261018/note-text-v1. */
        if (!call->value.text) { call->status = SV_ERR_NOT_READY; goto finish; }
        size_t bytes = strlen(call->value.text) + 1;
        call->result_text = malloc(bytes);
        if (!call->result_text) { call->status = SV_ERR_INTERNAL; goto finish; }
        memcpy(call->result_text, call->value.text, bytes);
        call->value.text = call->result_text;
    } else if ((call->op == PITCH || call->op == GAIN || call->op == PAN) && !isfinite(call->value.number)) {
        call->status = SV_ERR_UNSUPPORTED;
    }
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

static bool index_value(yyjson_val* value, int* out) {
    if (!yyjson_is_int(value) || yyjson_get_sint(value) < 0 || yyjson_get_sint(value) > INT_MAX) return false;
    *out = (int)yyjson_get_sint(value);
    return true;
}

/* Unknown keys retain their existing compatibility behavior. Only fields
 * interpreted by this route must be unique, including decoded escaped keys. */
static bool unique_params(yyjson_val* params, const char* const* keys, size_t count) {
    if (!yyjson_is_obj(params)) return false;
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
    return true;
}

static void scalar_error(char* out, size_t capacity, const char* id, int code, const char* message,
                         sv_error_t status, sv_error_t cleanup, bool attempted) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = doc ? yyjson_mut_obj(doc) : NULL;
    yyjson_mut_val* error = doc ? yyjson_mut_obj(doc) : NULL;
    bool ok = root && error && yyjson_mut_obj_add_str(doc, root, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(doc, root, "id", yyjson_mut_raw(doc, id)) &&
        yyjson_mut_obj_add_int(doc, error, "code", code) &&
        yyjson_mut_obj_add_str(doc, error, "message", message) &&
        yyjson_mut_obj_add_int(doc, error, "sdkCode", status) &&
        yyjson_mut_obj_add_int(doc, error, "cleanupCode", cleanup) &&
        yyjson_mut_obj_add_bool(doc, error, "attempted", attempted) &&
        yyjson_mut_obj_add_val(doc, root, "error", error);
    size_t written = ok ? bridge_write_json(out, capacity, root) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(doc);
    if (written == BRIDGE_OVERFLOW) bridge_err(out, capacity, id, -32006, "resultTooLarge");
    else if (written == BRIDGE_ENCODING_ERROR) bridge_err(out, capacity, id, -32603, "result encoding failed");
}

static bool scalar_result(char* out, size_t capacity, const char* id, ValueKind kind, const ScalarCall* call) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = doc ? yyjson_mut_obj(doc) : NULL;
    yyjson_mut_val* value = !doc ? NULL : kind == INTEGER_VALUE ? yyjson_mut_sint(doc, call->value.integer) :
        kind == NUMBER_VALUE ? yyjson_mut_real(doc, call->value.number) :
        kind == BOOL_VALUE ? yyjson_mut_bool(doc, call->value.flag) : yyjson_mut_strcpy(doc, call->value.text);
    bool ok = result && value && yyjson_mut_obj_add_val(doc, result, "value", value);
    char* encoded = ok ? yyjson_mut_val_write(result, 0, NULL) : NULL;
    bool written = encoded && bridge_ok(out, capacity, id, encoded);
    if (!encoded) bridge_err(out, capacity, id, -32603, "result encoding failed");
    free(encoded);
    yyjson_mut_doc_free(doc);
    return written;
}

typedef struct { int track; sv_voice_info_t voice; sv_database_desc_t database; sv_error_t status, cleanup; } VoiceCall;
static void voice_main(void* parameter) {
    VoiceCall* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; goto finish; }
    sv_track_t* track = sv_project_get_track(project,call->track);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
    call->status = sv_track_get_voice(track,&call->voice);
    if (call->status == SV_OK) call->status = sv_track_get_database(track,&call->database);
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

/* Shared legacy voice read: canonical scalar subset, actual preset label,
 * effective descriptor. NaN means unset and is omitted; explicit zero stays.
 * Full mode-parameter dictionaries remain the bridge getVoice contract.
 * RV voice-c-v1/sdk-live-v1 + sdk-replay-v1: 11 sample reads and six index
 * refusals; isolated test_rpc_voice covers escaping and SDK error propagation. */
static bool voice_rpc(const char* request, char* out, size_t capacity) {
    SvRpcEnvelope envelope;
    if (!sv_rpc_request_begin(&envelope, request, out, capacity)) {
        sv_rpc_response_end(&envelope, out, capacity); return true;
    }
    const char* id = envelope.encoded_id ? envelope.encoded_id : "null";
    yyjson_val* root = yyjson_doc_get_root(envelope.document);
    yyjson_val* params = yyjson_obj_get(root,"params");
    const char* keys_read[] = {"trackIndex"};
    VoiceCall call = {.status=SV_ERR_INVALID_ARG};
    int code = -32602;
    const char* error = "params.trackIndex must be a nonnegative int32";
    if (strcmp(envelope.method, "sv_get_voice")) {
        code = -32600; error = "invalid request method";
    } else if (unique_params(params, keys_read, 1) && index_value(yyjson_obj_get(params,"trackIndex"),&call.track)) {
        call.status = SV_ERR_NOT_READY;
        if (!sv_run_on_main_thread(voice_main,&call)) call.status = SV_ERR_NOT_READY;
        code = call.status == SV_OK ? 0 : call.status == SV_ERR_OUT_OF_PROJECT ? -32004 :
               call.status == SV_ERR_UNSUPPORTED ? -32006 : call.status == SV_ERR_INVALID_ARG ? -32602 : -32000;
        error = "voice read failed";
    }
    const char* keys[] = {"loudness","tension","breathiness","gender","toneShift","consonantStrength"};
    const float values[] = {call.voice.loudnessDb,call.voice.tension,call.voice.breathiness,
                           call.voice.gender,call.voice.toneShift,call.voice.consonantStrength};
    if (!code) {
        bool encodable = isfinite(call.voice.stereoSpacing);
        for (size_t i = 0; i < sizeof(values)/sizeof(values[0]); i++)
            if (!isnan(values[i]) && !isfinite(values[i])) encodable = false;
        if (!encodable) { code = -32006; error = "voice contains a non-JSON numeric value"; call.status = SV_ERR_UNSUPPORTED; }
    }
    if (code) scalar_error(out, capacity, id, code, error, call.status, call.cleanup, false);
    else {
        yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
        yyjson_mut_val* payload = output ? yyjson_mut_obj(output) : NULL;
        bool ok = payload != NULL;
        if (ok) {
            yyjson_mut_val* db = yyjson_mut_obj(output);
            ok = ok && yyjson_mut_obj_add_str(output,payload,"status","ok") &&
                yyjson_mut_obj_add_strcpy(output,payload,"vdbUri",call.voice.vdbUri) &&
                yyjson_mut_obj_add_strcpy(output,payload,"vocalMode",call.voice.vocalMode) &&
                yyjson_mut_obj_add_int(output,payload,"singers",call.voice.numSingers) &&
                yyjson_mut_obj_add_real(output,payload,"spacing",call.voice.stereoSpacing) &&
                yyjson_mut_obj_add_strcpy(output,db,"name",call.database.name) &&
                yyjson_mut_obj_add_strcpy(output,db,"language",call.database.language) &&
                yyjson_mut_obj_add_strcpy(output,db,"phoneset",call.database.phoneset) &&
                yyjson_mut_obj_add_strcpy(output,db,"languageOverride",call.database.language_override) &&
                yyjson_mut_obj_add_strcpy(output,db,"phonesetOverride",call.database.phoneset_override) &&
                yyjson_mut_obj_add_strcpy(output,db,"backend",call.database.backend) &&
                yyjson_mut_obj_add_strcpy(output,db,"version",call.database.version) &&
                yyjson_mut_obj_add_val(output,payload,"database",db);
            for (size_t i = 0; i < sizeof(values)/sizeof(values[0]); i++)
                if (!isnan(values[i])) ok = ok && yyjson_mut_obj_add_real(output,payload,keys[i],values[i]);
        }
        char* encoded = ok ? yyjson_mut_val_write(payload,0,NULL) : NULL;
        if (encoded) bridge_ok(out, capacity, id, encoded);
        else bridge_err(out, capacity, id, -32603, "result encoding failed");
        free(encoded);yyjson_mut_doc_free(output);
    }
    sv_rpc_response_end(&envelope, out, capacity); return true;
}

bool sv_rpc_scalar(const char* request, const char* method, char* out, size_t capacity) {
    if (!method) return false;
    bool voice = !strcmp(method,"sv_get_voice");
    size_t index = 0;
    while (index < sizeof(methods)/sizeof(*methods) && strcmp(method, methods[index].method)) index++;
    if (!voice && index == sizeof(methods)/sizeof(*methods)) return false;
    if (!request || !out || capacity < 64) { if (out && capacity) out[0] = 0; return true; }
    if (voice) return voice_rpc(request,out,capacity);
    SvRpcEnvelope envelope;
    if (!sv_rpc_request_begin(&envelope, request, out, capacity)) {
        sv_rpc_response_end(&envelope, out, capacity); return true;
    }
    const char* id = envelope.encoded_id ? envelope.encoded_id : "null";
    yyjson_val* root = yyjson_doc_get_root(envelope.document);
    yyjson_val* params = yyjson_obj_get(root, "params");
    yyjson_val* value = yyjson_obj_get(params, "value");
    ScalarCall call = {.op = methods[index].op, .status = SV_ERR_INVALID_ARG};
    ValueKind kind = methods[index].kind;
    int code = -32602;
    const char* error = "params indices must be nonnegative int32 values";
    const char* keys[] = {"trackIndex", "value", "refIndex", "noteIndex"};
    size_t key_count = call.op >= LYRICS ? 4 : call.op <= PITCH ? 3 : 2;
    if (strcmp(envelope.method, method)) {
        code = -32600; error = "invalid request method";
    } else if (!unique_params(params, keys, key_count) || !index_value(yyjson_obj_get(params, "trackIndex"), &call.track) ||
               ((call.op <= PITCH || call.op >= LYRICS) && !index_value(yyjson_obj_get(params, "refIndex"), &call.ref)) ||
               (call.op >= LYRICS && !index_value(yyjson_obj_get(params, "noteIndex"), &call.note))) {
        /* Keep the index validation error. */
    } else {
        bool valid = false;
        switch (kind) {
        case INTEGER_VALUE:
            valid = yyjson_is_int(value) && (!yyjson_is_uint(value) || yyjson_get_uint(value) <= INT64_MAX);
            call.value.integer = yyjson_get_sint(value);
            error = "params.value must be a signed int64 (blick)"; break;
        case NUMBER_VALUE:
            call.value.number = yyjson_get_num(value);
            valid = yyjson_is_num(value) && isfinite(call.value.number) &&
                (call.op == PITCH ? call.value.number >= INT32_MIN && call.value.number <= INT32_MAX :
                 call.op == GAIN ? call.value.number >= -24 && call.value.number <= 24 :
                                  call.value.number >= -1 && call.value.number <= 1);
            error = "params.value must be finite and within the SDK field range"; break;
        case BOOL_VALUE:
            valid = yyjson_is_bool(value); call.value.flag = yyjson_get_bool(value);
            error = "params.value must be a JSON boolean"; break;
        case TEXT_VALUE:
            call.value.text = yyjson_get_str(value);
            valid = yyjson_is_str(value) && !memchr(call.value.text, 0, yyjson_get_len(value));
            error = "params.value must be a UTF-8 string without NUL"; break;
        }
        if (valid) {
            /* Reserve complete success bytes before any GUI/navigation call.
             * Numeric SDK readback can round differently from the request;
             * bound its encoded type width. Text setters preserve the actual
             * submitted UTF-8, whose escaping is encoded by the same writer. */
            ScalarCall reserve = call;
            if (kind == INTEGER_VALUE) reserve.value.integer = INT64_MIN;
            else if (kind == NUMBER_VALUE) reserve.value.number = -DBL_MIN;
            else if (kind == BOOL_VALUE) reserve.value.flag = false;
            if (!scalar_result(out, capacity, id, kind, &reserve)) goto done;
            call.status = SV_ERR_NOT_READY;
            if (!sv_run_on_main_thread(scalar_main, &call)) call.status = SV_ERR_NOT_READY;
            code = call.status == SV_OK ? 0 : call.status == SV_ERR_INVALID_ARG ? -32602 : -32000;
            error = "scalar mutation failed";
        }
    }
    if (code) scalar_error(out, capacity, id, code, error, call.status, call.cleanup, call.attempted);
    else scalar_result(out, capacity, id, kind, &call);
done:
    free(call.result_text);
    sv_rpc_response_end(&envelope, out, capacity);
    return true;
}
