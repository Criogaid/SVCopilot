/* Legacy control/navigation routes using only the verified public C owners.
 * Include once in sv_rpc_legacy.c; no host layout or new native ABI lives here. */
#ifndef SV_RPC_CONTROL_H
#define SV_RPC_CONTROL_H
#include "sv_sdk.h"
#include "../../core/sv_bridge_json.h"
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum {
    CONTROL_SELECT_TRACK, CONTROL_GET_SELECTION, CONTROL_PLAY, CONTROL_PAUSE,
    CONTROL_SEEK, CONTROL_PLAYBACK_STATUS, CONTROL_NEW_RECORD, CONTROL_UNDO, CONTROL_REDO
} ControlOperation;
typedef struct {
    ControlOperation operation;
    int requested_index, actual_index;
    double seconds, playhead;
    int64_t group_offset;
    sv_playback_status_t playback_status;
    bool has_group, applied, attempted, wire_failed;
    sv_error_t status, cleanup;
    char* track_name;
    size_t track_name_capacity;
    char* output;
    size_t capacity;
    const char* id;
} ControlCall;

static const char* control_playback_name(sv_playback_status_t status) {
    switch (status) {
    case SV_PLAYBACK_STOPPED: return "STOPPED";
    case SV_PLAYBACK_PLAYING: return "PLAYING";
    case SV_PLAYBACK_PAUSED: return "PAUSED";
    case SV_PLAYBACK_LOOPING: return "LOOPING";
    default: return NULL;
    }
}

static bool control_result(ControlCall* call, const char* track_name) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = doc ? yyjson_mut_obj(doc) : NULL;
    bool ok = result != NULL;
    if (ok && call->operation != CONTROL_PLAYBACK_STATUS)
        ok = yyjson_mut_obj_add_str(doc, result, "status", "ok");
    if (ok) switch (call->operation) {
    case CONTROL_SELECT_TRACK:
        ok = track_name && yyjson_mut_obj_add_int(doc, result, "trackIndex", call->actual_index) &&
             yyjson_mut_obj_add_strcpy(doc, result, "trackName", track_name);
        break;
    case CONTROL_GET_SELECTION:
        ok = yyjson_mut_obj_add_int(doc, result, "trackIndex", call->actual_index) &&
             yyjson_mut_obj_add_bool(doc, result, "hasGroup", call->has_group) &&
             yyjson_mut_obj_add_sint(doc, result, "groupTimeOffset", call->group_offset);
        break;
    case CONTROL_PLAY: case CONTROL_PAUSE: case CONTROL_PLAYBACK_STATUS: {
        const char* name = control_playback_name(call->playback_status);
        ok = name && yyjson_mut_obj_add_str(doc, result, "playbackStatus", name);
        if (ok && call->operation == CONTROL_PLAYBACK_STATUS)
            ok = isfinite(call->playhead) && yyjson_mut_obj_add_real(doc, result, "playheadSeconds", call->playhead);
        break;
    }
    case CONTROL_SEEK:
        ok = isfinite(call->playhead) && yyjson_mut_obj_add_real(doc, result, "playheadSeconds", call->playhead);
        break;
    case CONTROL_UNDO: case CONTROL_REDO:
        ok = yyjson_mut_obj_add_bool(doc, result, call->operation == CONTROL_UNDO ? "undone" : "redone", call->applied);
        break;
    case CONTROL_NEW_RECORD: break;
    }
    char* json = ok ? yyjson_mut_val_write(result, 0, NULL) : NULL;
    bool written = json && bridge_ok(call->output, call->capacity, call->id, json);
    if (!json) bridge_err(call->output, call->capacity, call->id, -32603, "control result encoding failed");
    free(json);
    yyjson_mut_doc_free(doc);
    return written;
}

static void control_error(ControlCall* call) {
    int code = call->status == SV_ERR_INVALID_ARG ? -32602 :
               call->status == SV_ERR_OUT_OF_PROJECT ? -32004 :
               call->status == SV_ERR_OUT_OF_RANGE ? -32002 :
               call->status == SV_ERR_UNSUPPORTED ? -32006 : -32000;
    int written = snprintf(call->output, call->capacity,
        "{\"jsonrpc\":\"2.0\",\"id\":%s,\"error\":{\"code\":%d,\"message\":\"control operation failed\",\"sdkCode\":%d,\"cleanupCode\":%d,\"mutationMayHaveOccurred\":%s}}",
        call->id, code, (int)call->status, (int)call->cleanup, call->attempted ? "true" : "false");
    if (written < 0 || (size_t)written >= call->capacity)
        bridge_err(call->output, call->capacity, call->id, code, "control operation failed");
}

static bool control_index(yyjson_val* value, int* index) {
    if (!yyjson_is_int(value) || yyjson_get_sint(value) < 0 || yyjson_get_uint(value) > INT_MAX) return false;
    *index = (int)yyjson_get_sint(value);
    return true;
}

static bool control_params(yyjson_val* params, ControlCall* call) {
    if (!params) return call->operation != CONTROL_SEEK;
    if (!yyjson_is_obj(params)) return false;
    unsigned seen = 0;
    yyjson_obj_iter iterator = yyjson_obj_iter_with(params);
    yyjson_val* key;
    while ((key = yyjson_obj_iter_next(&iterator))) {
        unsigned bit = 0;
        if (call->operation == CONTROL_SELECT_TRACK) {
            if (yyjson_equals_str(key, "trackIndex")) bit = 1;
            else if (yyjson_equals_str(key, "index")) bit = 2;
        } else if (call->operation == CONTROL_SEEK && yyjson_equals_str(key, "seconds")) bit = 4;
        if (!bit || (seen & bit)) return false;
        seen |= bit;
    }
    if (call->operation == CONTROL_SELECT_TRACK) {
        if (seen == 3) return false; /* Ambiguous aliases, even if equal. */
        yyjson_val* index = yyjson_obj_get(params, seen == 2 ? "index" : "trackIndex");
        return !index || control_index(index, &call->requested_index);
    }
    if (call->operation == CONTROL_SEEK) {
        yyjson_val* seconds = yyjson_obj_get(params, "seconds");
        call->seconds = yyjson_get_num(seconds);
        return yyjson_is_num(seconds) && isfinite(call->seconds) && call->seconds >= 0;
    }
    return true;
}

static int control_current_index(sv_project_t* project, sv_track_t* current) {
    if (!current) return -1;
    int count = sv_project_get_track_count(project);
    for (int i = 0; i < count; ++i)
        if (sv_project_get_track(project, i) == current) return i;
    return -1;
}

static void control_main(void* parameter) {
    ControlCall* call = parameter;
    const bool own_session = !sv_session_is_active();
    call->status = SV_ERR_NOT_READY;
    if (call->operation == CONTROL_SELECT_TRACK || call->operation == CONTROL_GET_SELECTION) {
        sv_project_t* project = sv_get_current_project();
        sv_editor_t* editor = project ? sv_get_main_editor() : NULL;
        if (!project || !editor) goto finish;
        if (call->operation == CONTROL_SELECT_TRACK) {
            sv_track_t* target = sv_project_get_track(project, call->requested_index);
            if (!target) { call->status = SV_ERR_OUT_OF_RANGE; goto finish; }
            /* The official setter can leave another Track selected. Reserve
             * every possible current name before changing navigation, keeping
             * JSON escaping and the request ID within the real caller budget. */
            int count = sv_project_get_track_count(project);
            if (count <= 0) goto finish;
            size_t longest = 0;
            call->actual_index = INT_MAX;
            for (int i = 0; i < count; ++i) {
                sv_track_t* track = sv_project_get_track(project, i);
                if (!track) goto finish;
                const char* name = sv_track_get_name(track);
                if (!name) { call->status = SV_ERR_INTERNAL; goto finish; }
                size_t length = strlen(name);
                if (length > longest) longest = length;
                if (!control_result(call, name)) { call->wire_failed = true; goto finish; }
            }
            call->track_name_capacity = longest + 1;
            call->track_name = malloc(call->track_name_capacity);
            if (!call->track_name) { call->status = SV_ERR_INTERNAL; goto finish; }
            call->attempted = true;
            call->status = sv_editor_set_current_track(editor, target);
            if (call->status != SV_OK) goto finish;
            sv_track_t* current = sv_editor_get_current_track(editor);
            call->actual_index = control_current_index(project, current);
            if (!current || call->actual_index < 0) { call->status = SV_ERR_NOT_READY; goto finish; }
            const char* name = sv_track_get_name(current);
            if (!name || strlen(name) >= call->track_name_capacity) { call->status = SV_ERR_INTERNAL; goto finish; }
            memcpy(call->track_name, name, strlen(name) + 1);
        } else {
            sv_track_t* current = sv_editor_get_current_track(editor);
            call->actual_index = control_current_index(project, current);
            if (current && call->actual_index < 0) { call->status = SV_ERR_OUT_OF_PROJECT; goto finish; }
            sv_group_ref_t* group = sv_editor_get_current_group(editor);
            call->has_group = group != NULL;
            call->group_offset = group ? sv_group_ref_get_time_offset(group) : 0;
            call->status = SV_OK;
        }
    } else if (call->operation >= CONTROL_PLAY && call->operation <= CONTROL_PLAYBACK_STATUS) {
        sv_playback_t* playback = sv_get_playback_control();
        if (!playback) goto finish;
        call->status = SV_OK;
        if (call->operation != CONTROL_PLAYBACK_STATUS) {
            call->attempted = true;
            if (call->operation == CONTROL_PLAY) call->status = sv_playback_play(playback);
            else if (call->operation == CONTROL_PAUSE) call->status = sv_playback_pause(playback);
            else call->status = sv_playback_seek(playback, call->seconds);
        }
        if (call->status != SV_OK) goto finish;
        if (call->operation != CONTROL_SEEK) {
            call->playback_status = sv_playback_get_status(playback);
            if (!control_playback_name(call->playback_status)) { call->status = SV_ERR_INTERNAL; goto finish; }
        }
        if (call->operation == CONTROL_SEEK || call->operation == CONTROL_PLAYBACK_STATUS) {
            call->playhead = sv_playback_get_playhead(playback);
            if (!isfinite(call->playhead)) call->status = SV_ERR_INTERNAL;
        }
    } else {
        sv_project_t* project = sv_get_current_project();
        if (!project) goto finish;
        call->attempted = true;
        if (call->operation == CONTROL_NEW_RECORD) call->status = sv_project_new_undo_record(project);
        else {
            /* These existing C APIs expose only bool: false includes empty
             * history and internal refusal. An applied step can finish even
             * a caller-owned session; preserve that existing C behavior. */
            call->applied = call->operation == CONTROL_UNDO ? sv_project_undo(project) : sv_project_redo(project);
            call->status = SV_OK;
        }
    }
finish:
    if (own_session && sv_session_is_active()) {
        call->cleanup = sv_session_finish();
        if (call->status == SV_OK) call->status = call->cleanup;
    }
}

/* True means handled. The public dispatcher owns envelope validation and its
 * final whole-response check; this boundary owns only these nine methods. */
static bool control_rpc(const char* method, const char* request, char* out, size_t capacity, const char* id) {
    static const struct { const char* method; ControlOperation operation; } routes[] = {
        {"sv_select_track", CONTROL_SELECT_TRACK}, {"sv_get_selection", CONTROL_GET_SELECTION},
        {"sv_playback_play", CONTROL_PLAY}, {"sv_playback_pause", CONTROL_PAUSE},
        {"sv_playback_seek", CONTROL_SEEK}, {"sv_playback_status", CONTROL_PLAYBACK_STATUS},
        {"sv_new_undo_record", CONTROL_NEW_RECORD}, {"sv_undo", CONTROL_UNDO}, {"sv_redo", CONTROL_REDO}
    };
    size_t route = 0;
    if (!method) return false;
    while (route < sizeof(routes)/sizeof(*routes) && strcmp(method, routes[route].method)) ++route;
    if (route == sizeof(routes)/sizeof(*routes)) return false;
    if (!request || !out || !capacity || !id) return true;
    ControlCall call = {.operation = routes[route].operation, .actual_index = -1,
        .playhead = -DBL_MIN, .status = SV_ERR_INVALID_ARG, .output = out, .capacity = capacity, .id = id};
    yyjson_doc* input = yyjson_read(request, strlen(request), 0);
    if (!input) { bridge_err(out, capacity, id, -32700, "invalid JSON"); return true; }
    bool valid = control_params(yyjson_obj_get(yyjson_doc_get_root(input), "params"), &call);
    yyjson_doc_free(input);
    if (!valid) { control_error(&call); return true; }
    /* Fixed-size results can be reserved before entering the host. Selection
     * reserves the actual project names inside its one GUI callback. */
    if (call.operation != CONTROL_SELECT_TRACK && call.operation != CONTROL_GET_SELECTION &&
        !control_result(&call, NULL)) return true;
    if (!sv_run_on_main_thread(control_main, &call)) call.status = SV_ERR_NOT_READY;
    if (!call.wire_failed) {
        if (call.status == SV_OK) control_result(&call, call.track_name);
        else control_error(&call);
    }
    free(call.track_name);
    return true;
}
#endif
