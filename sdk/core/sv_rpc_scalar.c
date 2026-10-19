/* Strict JSON scalar mutations shared by both SDK backends. */
#include "sv_sdk.h"
#include "../third_party/yyjson/yyjson.h"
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
    sv_error_t status;
    char* result_text;
} ScalarCall;

static void scalar_main(void* parameter) {
    ScalarCall* call = parameter;
    sv_track_t* track = sv_project_get_track(sv_get_current_project(), call->track);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    sv_group_ref_t* ref = NULL;
    sv_note_t* note = NULL;
    if (call->op <= PITCH || call->op >= LYRICS) {
        ref = sv_track_get_group_ref(track, call->ref);
        if (!ref) { call->status = SV_ERR_OUT_OF_RANGE; return; }
        if (call->op >= LYRICS) {
            note = sv_note_group_get_note(sv_group_ref_get_target(ref), call->note);
            if (!note) { call->status = SV_ERR_OUT_OF_RANGE; return; }
        }
    }
    switch (call->op) {
    case TIME: call->status = sv_group_ref_set_time_offset(ref, call->value.integer); break;
    case PITCH: call->status = sv_group_ref_set_pitch_offset(ref, call->value.number); break;
    case MUTED: call->status = sv_track_set_muted(track, call->value.flag); break;
    case SOLO: call->status = sv_track_set_solo(track, call->value.flag); break;
    case BOUNCED: call->status = sv_track_set_bounced(track, call->value.flag); break;
    case GAIN: call->status = sv_mixer_set_gain_db(sv_track_get_mixer(track), call->value.number); break;
    case PAN: call->status = sv_mixer_set_pan(sv_track_get_mixer(track), call->value.number); break;
    case LYRICS: call->status = sv_note_set_lyrics(note, call->value.text); break;
    case PHONEMES: call->status = sv_note_set_phonemes(note, call->value.text); break;
    }
    if (call->status != SV_OK) return;
    switch (call->op) {
    case TIME: call->value.integer = sv_group_ref_get_time_offset(ref); break;
    case PITCH: call->value.number = sv_group_ref_get_pitch_offset(ref); break;
    case MUTED: call->value.flag = sv_track_is_muted(track); break;
    case SOLO: call->value.flag = sv_track_is_solo(track); break;
    case BOUNCED: call->value.flag = sv_track_is_bounced(track); break;
    case GAIN: call->value.number = sv_mixer_get_gain_db(sv_track_get_mixer(track)); break;
    case PAN: call->value.number = sv_mixer_get_pan(sv_track_get_mixer(track)); break;
    case LYRICS: call->value.text = sv_note_get_lyrics(note); break;
    case PHONEMES: call->value.text = sv_note_get_phonemes(note); break;
    }
    if (call->op >= LYRICS) {
        /* Copy before leaving this callback: a live getter's borrowed view
         * belongs to the callback thread/fiber. Serialization runs on caller.
         * Note text audit: captures/revalidation-20261018/note-text-v1. */
        size_t bytes = strlen(call->value.text) + 1;
        call->result_text = malloc(bytes);
        if (!call->result_text) { call->status = SV_ERR_INTERNAL; return; }
        memcpy(call->result_text, call->value.text, bytes);
        call->value.text = call->result_text;
    }
}

static bool index_value(yyjson_val* value, int* out) {
    if (!yyjson_is_int(value) || yyjson_get_sint(value) < 0 || yyjson_get_sint(value) > INT_MAX) return false;
    *out = (int)yyjson_get_sint(value);
    return true;
}

typedef struct { int track; sv_voice_info_t voice; sv_database_desc_t database; sv_error_t status; } VoiceCall;
static void voice_main(void* parameter) {
    VoiceCall* call = parameter;
    sv_track_t* track = sv_project_get_track(sv_get_current_project(),call->track);
    if (!track) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    call->status = sv_track_get_voice(track,&call->voice);
    if (call->status == SV_OK) call->status = sv_track_get_database(track,&call->database);
}

/* Shared legacy voice read: canonical scalar subset, actual preset label,
 * effective descriptor. NaN means unset and is omitted; explicit zero stays.
 * Full mode-parameter dictionaries remain the bridge getVoice contract.
 * RV voice-c-v1/sdk-live-v1 + sdk-replay-v1: 11 sample reads and six index
 * refusals; isolated test_rpc_voice covers escaping and SDK error propagation. */
static bool voice_rpc(const char* request, char* out, size_t capacity) {
    const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603}}";
    if (capacity < sizeof(fallback)) return true;
    memcpy(out,fallback,sizeof(fallback));
    yyjson_doc* input = yyjson_read(request,strlen(request),0);
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root,"id");
    yyjson_val* params = yyjson_obj_get(root,"params");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    VoiceCall call = {.status=SV_ERR_NOT_READY};
    int code = -32602;
    const char* error = "params.trackIndex must be a nonnegative int32";
    if (!input) { code = -32700; error = "invalid JSON"; }
    else if (!yyjson_is_obj(root) || !valid_id || !yyjson_equals_str(yyjson_obj_get(root,"method"),"sv_get_voice")) {
        code = -32600; error = "invalid request method or id";
    } else if (yyjson_is_obj(params) && index_value(yyjson_obj_get(params,"trackIndex"),&call.track)) {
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
    yyjson_mut_doc* output = yyjson_mut_doc_new(NULL);
    if (output) {
        yyjson_mut_val* response = yyjson_mut_obj(output),*payload = yyjson_mut_obj(output);
        bool ok = yyjson_mut_obj_add_str(output,response,"jsonrpc","2.0") &&
            yyjson_mut_obj_add_val(output,response,"id",id && valid_id ? yyjson_val_mut_copy(output,id) : yyjson_mut_null(output));
        if (code) {
            ok = ok && yyjson_mut_obj_add_int(output,payload,"code",code) &&
                yyjson_mut_obj_add_str(output,payload,"message",error) &&
                yyjson_mut_obj_add_int(output,payload,"sdkCode",call.status) &&
                yyjson_mut_obj_add_val(output,response,"error",payload);
        } else {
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
            ok = ok && yyjson_mut_obj_add_val(output,response,"result",payload);
        }
        size_t length = 0;char* encoded = ok ? yyjson_mut_val_write(response,0,&length) : NULL;
        if (encoded && length < capacity) memcpy(out,encoded,length+1);
        free(encoded);yyjson_mut_doc_free(output);
    }
    yyjson_doc_free(input);return true;
}

bool sv_rpc_scalar(const char* request, const char* method, char* out, size_t capacity) {
    if (!strcmp(method,"sv_get_voice")) return voice_rpc(request,out,capacity);
    size_t index = 0;
    while (index < sizeof(methods)/sizeof(*methods) && strcmp(method, methods[index].method)) index++;
    if (index == sizeof(methods)/sizeof(*methods)) return false;
    const char fallback[] = "{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603}}";
    if (capacity < sizeof(fallback)) return true;
    memcpy(out, fallback, sizeof(fallback));
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(input);
    yyjson_val* id = yyjson_obj_get(root, "id");
    yyjson_val* params = yyjson_obj_get(root, "params");
    yyjson_val* value = yyjson_obj_get(params, "value");
    bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
    ScalarCall call = {.op = methods[index].op, .status = SV_ERR_NOT_READY};
    ValueKind kind = methods[index].kind;
    int code = -32602;
    const char* error = "params indices must be nonnegative int32 values";
    if (!input) { code = -32700; error = "invalid JSON"; }
    else if (!yyjson_is_obj(root) || !valid_id || !yyjson_equals_str(yyjson_obj_get(root, "method"), method)) {
        code = -32600; error = "invalid request method or id";
    } else if (!yyjson_is_obj(params) || !index_value(yyjson_obj_get(params, "trackIndex"), &call.track) ||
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
            if (!sv_run_on_main_thread(scalar_main, &call)) call.status = SV_ERR_NOT_READY;
            code = call.status == SV_OK ? 0 : call.status == SV_ERR_INVALID_ARG ? -32602 : -32000;
            error = "scalar mutation failed";
        }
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
            yyjson_mut_val* result = kind == INTEGER_VALUE ? yyjson_mut_sint(output, call.value.integer) :
                kind == NUMBER_VALUE ? yyjson_mut_real(output, call.value.number) :
                kind == BOOL_VALUE ? yyjson_mut_bool(output, call.value.flag) : yyjson_mut_strcpy(output, call.value.text);
            ok = ok && yyjson_mut_obj_add_val(output, payload, "value", result) &&
                yyjson_mut_obj_add_val(output, response, "result", payload);
        }
        size_t length = 0;
        char* encoded = ok ? yyjson_mut_val_write(response, 0, &length) : NULL;
        if (encoded && length < capacity) memcpy(out, encoded, length + 1);
        free(encoded);
        yyjson_mut_doc_free(output);
    }
    free(call.result_text);
    yyjson_doc_free(input);
    return true;
}
