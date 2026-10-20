/* Legacy read routes use only public SDK calls. All borrowed model/text
 * access and result copies belong to one synchronous GUI callback. */
#ifndef SV_RPC_READS_H
#define SV_RPC_READS_H
#include "sv_sdk.h"
#include "../../core/sv_bridge_json.h"
#include <limits.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef enum { RPC_READ_TRACK, RPC_READ_NOTES, RPC_READ_AXIS, RPC_READ_TEMPO,
               RPC_READ_METER, RPC_READ_PROJECT } RpcReadKind;
typedef struct {
    RpcReadKind kind;
    int track, ref, maximum, index;
    yyjson_mut_doc* document;
    yyjson_mut_val* result;
    sv_error_t status, cleanup;
} RpcRead;

static bool read_rpc_integer(yyjson_val* params, const char* key, int minimum, int maximum, bool required, int* value) {
    yyjson_val* field = yyjson_obj_get(params, key);
    if (!field) return !required;
    if (!yyjson_is_int(field) || (yyjson_is_uint(field) && yyjson_get_uint(field) > INT_MAX)) return false;
    int64_t number = yyjson_get_sint(field);
    if (number < minimum || number > maximum) return false;
    *value = (int)number; return true;
}

static bool read_rpc_params(RpcRead* call, yyjson_val* params) {
    if (params && !yyjson_is_obj(params)) return false;
    const char* keys[3] = {NULL, NULL, NULL};
    if (call->kind == RPC_READ_TRACK) keys[0] = "trackIndex";
    else if (call->kind == RPC_READ_NOTES) { keys[0] = "track"; keys[1] = "ref"; keys[2] = "max"; }
    else if (call->kind == RPC_READ_TEMPO || call->kind == RPC_READ_METER) keys[0] = "index";
    unsigned seen = 0;
    yyjson_obj_iter iterator = yyjson_obj_iter_with(params); yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iterator))) {
        for (size_t i = 0; i < 3 && keys[i]; ++i) {
            if (!yyjson_equals_str(key, keys[i])) continue;
            if (seen & (1u << i)) return false;
            seen |= 1u << i;
        }
    }
    if (call->kind == RPC_READ_TRACK) return read_rpc_integer(params, "trackIndex", 0, INT_MAX, false, &call->track);
    if (call->kind == RPC_READ_NOTES) return read_rpc_integer(params, "track", 0, INT_MAX, false, &call->track) &&
        read_rpc_integer(params, "ref", -1, INT_MAX, false, &call->ref) &&
        read_rpc_integer(params, "max", 0, 256, false, &call->maximum);
    if (call->kind == RPC_READ_TEMPO || call->kind == RPC_READ_METER)
        return read_rpc_integer(params, "index", 0, INT_MAX, true, &call->index);
    return true;
}

static bool read_rpc_text(RpcRead* call, yyjson_mut_val* object, const char* key, const char* text) {
    if (!text) { call->status = SV_ERR_NOT_READY; return false; }
    return yyjson_mut_obj_add_strcpy(call->document, object, key, text);
}

static bool read_rpc_track(RpcRead* call, sv_project_t* project) {
    int tracks = sv_project_get_track_count(project);
    if (tracks < 0) { call->status = SV_ERR_NOT_READY; return false; }
    if (call->track >= tracks) { call->status = SV_ERR_OUT_OF_RANGE; return false; }
    sv_track_t* track = sv_project_get_track(project, call->track);
    if (!track) { call->status = SV_ERR_NOT_READY; return false; }
    yyjson_mut_doc* document = call->document; yyjson_mut_val* result = call->result;
    if (call->kind == RPC_READ_TRACK) {
        /* Copy each borrowed text before invoking another SDK getter. */
        if (!read_rpc_text(call, result, "name", sv_track_get_name(track))) return false;
        int count = sv_track_get_num_groups(track);
        sv_note_group_t* group = sv_track_get_main_group(track);
        if (count < 0 || !group) { call->status = SV_ERR_NOT_READY; return false; }
        return yyjson_mut_obj_add_str(document, result, "status", "ok") &&
            yyjson_mut_obj_add_int(document, result, "numGroups", count) &&
            read_rpc_text(call, result, "mainGroupUuid", sv_note_group_get_uuid(group));
    }
    sv_note_group_t* group = NULL;
    if (call->ref == -1) group = sv_track_get_main_group(track);
    else {
        int count = sv_track_get_num_groups(track);
        if (count < 0) { call->status = SV_ERR_NOT_READY; return false; }
        if (call->ref >= count) { call->status = SV_ERR_OUT_OF_RANGE; return false; }
        sv_group_ref_t* ref = sv_track_get_group_ref(track, call->ref);
        if (ref) group = sv_group_ref_get_target(ref);
    }
    if (!group) { call->status = SV_ERR_NOT_READY; return false; }
    int count = sv_note_group_get_num_notes_direct(group);
    if (count < 0) { call->status = SV_ERR_NOT_READY; return false; }
    yyjson_mut_val* notes = yyjson_mut_arr(document);
    if (!notes || !yyjson_mut_obj_add_int(document, result, "total", count) ||
        !yyjson_mut_obj_add_val(document, result, "notes", notes)) return false;
    for (int i = 0; i < count && i < call->maximum; ++i) {
        sv_note_t* note = sv_note_group_get_note_direct(group, i);
        if (!note) { call->status = SV_ERR_NOT_READY; return false; }
        double pitch = sv_note_get_pitch(note);
        if (!isfinite(pitch) || pitch < INT_MIN || pitch > INT_MAX) { call->status = SV_ERR_UNSUPPORTED; return false; }
        yyjson_mut_val* row = yyjson_mut_obj(document);
        if (!row || !yyjson_mut_arr_add_val(notes, row) ||
            !yyjson_mut_obj_add_int(document, row, "p", (int)pitch) ||
            !yyjson_mut_obj_add_sint(document, row, "on", sv_note_get_onset(note)) ||
            !yyjson_mut_obj_add_sint(document, row, "d", sv_note_get_duration(note)) ||
            !yyjson_mut_obj_add_int(document, row, "dt", sv_note_get_detune(note)) ||
            !read_rpc_text(call, row, "l", sv_note_get_lyrics(note)) ||
            !read_rpc_text(call, row, "ph", sv_note_get_phonemes(note)) ||
            !read_rpc_text(call, row, "lang", sv_note_get_language_override(note))) return false;
    }
    return true;
}

static bool read_rpc_axis(RpcRead* call, sv_project_t* project) {
    sv_timeaxis_t* axis = sv_project_get_time_axis(project);
    if (!axis) { call->status = SV_ERR_NOT_READY; return false; }
    yyjson_mut_doc* document = call->document; yyjson_mut_val* result = call->result;
    if (call->kind == RPC_READ_AXIS) {
        int tempo = sv_timeaxis_get_tempo_count(axis), meter = sv_timeaxis_get_meter_count(axis);
        if (tempo < 0 || meter < 0) { call->status = SV_ERR_NOT_READY; return false; }
        /* Count APIs deliberately return zero for both empty and failed
         * storage. The RPC does not invent a stronger readiness assertion. */
        return yyjson_mut_obj_add_int(document, result, "tempoCount", tempo) &&
            yyjson_mut_obj_add_int(document, result, "meterCount", meter);
    }
    if (call->kind == RPC_READ_TEMPO) {
        sv_tempo_mark_t mark;
        sv_error_t status = sv_timeaxis_get_tempo(axis, call->index, &mark);
        if (status != SV_OK) { call->status = status; return false; }
        if (!isfinite(mark.bpm)) { call->status = SV_ERR_UNSUPPORTED; return false; }
        return yyjson_mut_obj_add_int(document, result, "index", call->index) &&
            yyjson_mut_obj_add_sint(document, result, "blick", mark.blick) &&
            yyjson_mut_obj_add_real(document, result, "bpm", mark.bpm);
    }
    sv_meter_mark_t mark;
    sv_error_t status = sv_timeaxis_get_meter(axis, call->index, &mark);
    if (status != SV_OK) { call->status = status; return false; }
    return yyjson_mut_obj_add_int(document, result, "index", call->index) &&
        yyjson_mut_obj_add_sint(document, result, "blick", mark.blick) &&
        yyjson_mut_obj_add_int(document, result, "measure", mark.measure) &&
        yyjson_mut_obj_add_int(document, result, "numerator", mark.numerator) &&
        yyjson_mut_obj_add_int(document, result, "denominator", mark.denominator);
}

static bool read_rpc_project(RpcRead* call, sv_project_t* project) {
    yyjson_mut_doc* document = call->document; yyjson_mut_val* result = call->result;
    if (!read_rpc_text(call, result, "fileName", sv_project_get_file_name(project))) return false;
    int64_t duration = sv_project_get_duration(project);
    int tracks = sv_project_get_track_count(project);
    sv_playback_t* playback = sv_get_playback_control();
    if (tracks < 0 || !playback) { call->status = SV_ERR_NOT_READY; return false; }
    sv_playback_status_t status = sv_playback_get_status(playback);
    double seconds = sv_playback_get_playhead(playback);
    if (!isfinite(seconds)) { call->status = SV_ERR_UNSUPPORTED; return false; }
    const char* label = status == SV_PLAYBACK_PLAYING ? "PLAYING" : status == SV_PLAYBACK_PAUSED ? "PAUSED" :
        status == SV_PLAYBACK_LOOPING ? "LOOPING" : "STOPPED";
    return yyjson_mut_obj_add_sint(document, result, "durationBlick", duration) &&
        yyjson_mut_obj_add_int(document, result, "trackCount", tracks) &&
        yyjson_mut_obj_add_str(document, result, "playbackStatus", label) &&
        yyjson_mut_obj_add_real(document, result, "playheadSeconds", seconds);
}

static void read_rpc_main(void* parameter) {
    RpcRead* call = parameter;
    const bool own_session = !sv_session_is_active();
    sv_project_t* project = sv_get_current_project();
    call->status = SV_ERR_INTERNAL;
    if (!project) call->status = SV_ERR_NOT_READY;
    else {
        bool ok = call->kind <= RPC_READ_NOTES ? read_rpc_track(call, project) :
            call->kind == RPC_READ_PROJECT ? read_rpc_project(call, project) : read_rpc_axis(call, project);
        if (ok) call->status = SV_OK;
    }
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

/* The public dispatcher has already validated the envelope and encoded id.
 * True means handled; unknown methods leave out and the SDK untouched. */
static bool read_rpc(const char* method, const char* request, char* out, size_t capacity, const char* id) {
    static const char* methods[] = {"sv_get_track_info", "sv_get_notes", "sv_timeaxis_info",
        "sv_timeaxis_get_tempo", "sv_timeaxis_get_meter", "sv_get_project_info"};
    size_t index = 0;
    while (index < sizeof(methods)/sizeof(*methods) && strcmp(method, methods[index])) ++index;
    if (index == sizeof(methods)/sizeof(*methods)) return false;
    RpcRead call = {.kind = (RpcReadKind)index, .maximum = 32, .status = SV_ERR_INVALID_ARG};
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(input);
    bool valid = yyjson_is_obj(root) && read_rpc_params(&call, yyjson_obj_get(root, "params"));
    yyjson_doc_free(input);
    call.document = yyjson_mut_doc_new(NULL);
    if (!call.document) { bridge_err(out, capacity, id, -32603, "result allocation failed"); return true; }
    call.result = yyjson_mut_obj(call.document);
    if (!call.result) call.status = SV_ERR_INTERNAL;
    else if (valid && !sv_run_on_main_thread(read_rpc_main, &call)) call.status = SV_ERR_NOT_READY;
    yyjson_mut_val* response = yyjson_mut_obj(call.document);
    bool ok = response && yyjson_mut_obj_add_str(call.document, response, "jsonrpc", "2.0") &&
        yyjson_mut_obj_add_val(call.document, response, "id", yyjson_mut_raw(call.document, id));
    if (call.status == SV_OK) ok = ok && yyjson_mut_obj_add_val(call.document, response, "result", call.result);
    else {
        int code = call.status == SV_ERR_INVALID_ARG ? -32602 : call.status == SV_ERR_OUT_OF_PROJECT ? -32004 :
            call.status == SV_ERR_OUT_OF_RANGE ? -32007 : call.status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
        yyjson_mut_val* error = yyjson_mut_obj(call.document);
        ok = ok && error && yyjson_mut_obj_add_int(call.document, error, "code", code) &&
            yyjson_mut_obj_add_str(call.document, error, "message", "read operation failed") &&
            yyjson_mut_obj_add_int(call.document, error, "sdkCode", call.status) &&
            yyjson_mut_obj_add_int(call.document, error, "cleanupCode", call.cleanup) &&
            yyjson_mut_obj_add_val(call.document, response, "error", error);
    }
    size_t written = ok ? bridge_write_json(out, capacity, response) : BRIDGE_ENCODING_ERROR;
    yyjson_mut_doc_free(call.document);
    if (written == BRIDGE_OVERFLOW) bridge_err(out, capacity, id, -32006, "resultTooLarge");
    else if (written == BRIDGE_ENCODING_ERROR) bridge_err(out, capacity, id, -32603, "result encoding failed");
    return true;
}
#endif
