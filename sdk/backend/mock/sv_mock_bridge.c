/* Offline bridge subset. Objects remain owned by the mock allocation registry. */
#include "sv_sdk.h"
#include "sv_rpc_dispatcher.h"
#include "../../core/sv_bridge_json.h"
#include "sv_mock_internal.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum { ROOT, PROJECT, TRACK, REF, GROUP, NOTE, MIXER, EDITOR, PLAYBACK } ObjectKind;
static const char* const type_names[] = {
    "SV", "Project", "Track", "NoteGroupReference", "NoteGroup", "Note", "TrackMixer", "MainEditorView", "PlaybackControl"
};
/* Offline identity contract: test_mock_bridge.c covers 520 free/reuse cycles,
 * reset/reallocation, qualified receivers and stale free. Model allocation
 * ownership remains independent of bridge references; no host ABI proof. */
typedef struct { void* object; ObjectKind kind; int token; } Handle;
static Handle handles[BRIDGE_MAX_HANDLES + 1];
static unsigned long long generation;

static Handle* handle_lookup(int token) {
    int slot = bridge_handle_slot(token);
    if (slot < 1 || !handles[slot].object || handles[slot].token != token) return NULL;
    return &handles[slot];
}

typedef enum { NONE, INDEX, REAL, TEXT } ArgumentKind;
typedef enum {
    GET_PROJECT, GET_EDITOR, GET_PLAYBACK, CREATE, TRACK_COUNT, GET_TRACK,
    TRACK_NAME, SET_TRACK_NAME, REF_COUNT, GET_REF, GET_MIXER, BOUNCED,
    TARGET, TIME_OFFSET, PITCH_OFFSET, GROUP_NAME, NOTE_COUNT, GET_NOTE,
    PITCH, ONSET, DURATION, LYRICS, PHONEMES, SET_PITCH, SET_ONSET, SET_DURATION,
    SET_LYRICS, SET_PHONEMES, GAIN, PAN, MUTED, SOLO, CURRENT_TRACK, CURRENT_GROUP, PLAYHEAD
} Operation;
static const struct { ObjectKind kind; const char* name; ArgumentKind argument; Operation op; } methods[] = {
    {ROOT,"getProject",NONE,GET_PROJECT}, {ROOT,"getMainEditor",NONE,GET_EDITOR},
    {ROOT,"getPlayback",NONE,GET_PLAYBACK}, {ROOT,"create",TEXT,CREATE},
    {PROJECT,"getNumTracks",NONE,TRACK_COUNT}, {PROJECT,"getTrack",INDEX,GET_TRACK},
    {TRACK,"getName",NONE,TRACK_NAME}, {TRACK,"setName",TEXT,SET_TRACK_NAME},
    {TRACK,"getNumGroups",NONE,REF_COUNT}, {TRACK,"getGroupReference",INDEX,GET_REF},
    {TRACK,"getMixer",NONE,GET_MIXER}, {TRACK,"isBounced",NONE,BOUNCED},
    {REF,"getTarget",NONE,TARGET}, {REF,"getTimeOffset",NONE,TIME_OFFSET},
    {REF,"getPitchOffset",NONE,PITCH_OFFSET}, {GROUP,"getName",NONE,GROUP_NAME},
    {GROUP,"getNumNotes",NONE,NOTE_COUNT}, {GROUP,"getNote",INDEX,GET_NOTE},
    {NOTE,"getPitch",NONE,PITCH}, {NOTE,"getOnset",NONE,ONSET},
    {NOTE,"getDuration",NONE,DURATION}, {NOTE,"getLyrics",NONE,LYRICS},
    {NOTE,"getPhonemes",NONE,PHONEMES}, {NOTE,"setPitch",REAL,SET_PITCH},
    {NOTE,"setOnset",REAL,SET_ONSET}, {NOTE,"setDuration",REAL,SET_DURATION},
    {NOTE,"setLyrics",TEXT,SET_LYRICS}, {NOTE,"setPhonemes",TEXT,SET_PHONEMES},
    {MIXER,"getGainDecibel",NONE,GAIN}, {MIXER,"getPan",NONE,PAN},
    {MIXER,"isMuted",NONE,MUTED}, {MIXER,"isSolo",NONE,SOLO},
    {EDITOR,"getCurrentTrack",NONE,CURRENT_TRACK}, {EDITOR,"getCurrentGroup",NONE,CURRENT_GROUP},
    {PLAYBACK,"getPlayhead",NONE,PLAYHEAD}
};

static yyjson_mut_val* object_result(yyjson_mut_doc* doc, void* object, ObjectKind kind) {
    if (!object) return yyjson_mut_null(doc);
    int slot = 0;
    for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) {
        if (handles[i].object == object && handles[i].kind == kind) { slot = i; break; }
        if (!slot && !handles[i].object && bridge_handle_next_token(i, handles[i].token) > 0) slot = i;
    }
    if (!slot) return NULL;
    if (!handles[slot].object)
        handles[slot] = (Handle){object, kind, bridge_handle_next_token(slot, handles[slot].token)};
    yyjson_mut_val* result = yyjson_mut_obj(doc);
    if (!yyjson_mut_obj_add_int(doc, result, "__handle__", handles[slot].token) ||
        !yyjson_mut_obj_add_str(doc, result, "__type__", type_names[kind])) return NULL;
    return result;
}

typedef struct { double number; int index; const char* text; } CallArgument;

static yyjson_mut_val* invoke(yyjson_mut_doc* doc, Operation op, void* self,
                              CallArgument arg, sv_error_t* status) {
    double number = arg.number;
    const char* text = arg.text;
    int index = arg.index;
    switch (op) {
    case GET_PROJECT: return object_result(doc, sv_get_current_project(), PROJECT);
    case GET_EDITOR: return object_result(doc, sv_get_main_editor(), EDITOR);
    case GET_PLAYBACK: return object_result(doc, sv_get_playback_control(), PLAYBACK);
    case CREATE:
        if (!strcmp(text, "Note")) return object_result(doc, sv_note_create(), NOTE);
        *status = SV_ERR_UNSUPPORTED; break;
    case TRACK_COUNT: return yyjson_mut_int(doc, sv_project_get_track_count(self));
    case GET_TRACK: return object_result(doc, sv_project_get_track(self, index), TRACK);
    case TRACK_NAME: return yyjson_mut_str(doc, sv_track_get_name(self));
    case SET_TRACK_NAME: *status = sv_track_set_name(self, text); break;
    case REF_COUNT: return yyjson_mut_int(doc, sv_track_get_num_group_refs(self));
    case GET_REF: return object_result(doc, sv_track_get_group_ref(self, index), REF);
    case GET_MIXER: return object_result(doc, sv_track_get_mixer(self), MIXER);
    case BOUNCED: return yyjson_mut_bool(doc, sv_track_is_bounced(self));
    case TARGET: return object_result(doc, sv_group_ref_get_target(self), GROUP);
    case TIME_OFFSET: return yyjson_mut_sint(doc, sv_group_ref_get_time_offset(self));
    case PITCH_OFFSET: return yyjson_mut_real(doc, sv_group_ref_get_pitch_offset(self));
    case GROUP_NAME: return yyjson_mut_str(doc, sv_note_group_get_name(self));
    case NOTE_COUNT: return yyjson_mut_int(doc, sv_note_group_get_num_notes(self));
    case GET_NOTE: return object_result(doc, sv_note_group_get_note(self, index), NOTE);
    case PITCH: return yyjson_mut_real(doc, sv_note_get_pitch(self));
    case ONSET: return yyjson_mut_sint(doc, sv_note_get_onset(self));
    case DURATION: return yyjson_mut_sint(doc, sv_note_get_duration(self));
    case LYRICS: return yyjson_mut_str(doc, sv_note_get_lyrics(self));
    case PHONEMES: return yyjson_mut_str(doc, sv_note_get_phonemes(self));
    case SET_PITCH: *status = sv_note_set_pitch(self, number); break;
    case SET_ONSET: case SET_DURATION:
        if (number < 0 || number >= 0x1p63 || trunc(number) != number) *status = SV_ERR_INVALID_ARG;
        else *status = op == SET_ONSET ? sv_note_set_onset(self, (int64_t)number) : sv_note_set_duration(self, (int64_t)number);
        break;
    case SET_LYRICS: *status = sv_note_set_lyrics(self, text); break;
    case SET_PHONEMES: *status = sv_note_set_phonemes(self, text); break;
    case GAIN: return yyjson_mut_real(doc, sv_mixer_get_gain_db(self));
    case PAN: return yyjson_mut_real(doc, sv_mixer_get_pan(self));
    case MUTED: case SOLO: {
        sv_project_t* project = sv_get_current_project();
        for (int i = 0; i < sv_project_get_track_count(project); ++i) {
            sv_track_t* track = sv_project_get_track(project, i);
            if (sv_track_get_mixer(track) == self)
                return yyjson_mut_bool(doc, op == MUTED ? sv_track_is_muted(track) : sv_track_is_solo(track));
        }
        *status = SV_ERR_OUT_OF_PROJECT; break;
    }
    case CURRENT_TRACK: return object_result(doc, sv_editor_get_current_track(self), TRACK);
    case CURRENT_GROUP: return object_result(doc, sv_editor_get_current_group(self), REF);
    case PLAYHEAD: return yyjson_mut_real(doc, sv_playback_get_playhead(self));
    }
    return yyjson_mut_null(doc);
}

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    if (generation != sv_mock_generation()) {
        /* Allocation identity persists even when the mock frees all models. */
        for (int i = 1; i <= BRIDGE_MAX_HANDLES; i++) handles[i].object = NULL;
        generation = sv_mock_generation();
    }
    if (!strcmp(op, "ping")) { bridge_ok(out, capacity, id, "{\"pong\":true}"); return; }
    if (!strcmp(op, "free")) {
        int handle = bridge_json_get_handle(yyjson_obj_get(params, "handle"));
        if (handle < 1) bridge_err(out, capacity, id, -32004, "bad handle");
        else {
            Handle* entry = handle_lookup(handle);
            if (entry) entry->object = NULL; /* stale free is idempotent */
            bridge_ok(out, capacity, id, "{\"freed\":true}");
        }
        return;
    }
    if (!strcmp(op, "index")) {
        if (yyjson_equals_str(yyjson_obj_get(params, "field"), "QUARTER")) {
            char value[32]; snprintf(value, sizeof(value), "%lld", (long long)SV_BLICK_PER_QUARTER);
            bridge_ok(out, capacity, id, value);
        } else bridge_err(out, capacity, id, -32602, "unsupported index field");
        return;
    }
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* result = NULL;
    int code = 0;
    const char* error = "unsupported mock bridge method";
    if (!strcmp(op, "root")) {
        result = yyjson_mut_obj(doc);
        bool ok = yyjson_mut_obj_add_val(doc, result, "project", object_result(doc, sv_get_current_project(), PROJECT)) &&
            yyjson_mut_obj_add_null(doc, result, "arrangement") &&
            yyjson_mut_obj_add_val(doc, result, "mainEditor", object_result(doc, sv_get_main_editor(), EDITOR)) &&
            yyjson_mut_obj_add_val(doc, result, "playback", object_result(doc, sv_get_playback_control(), PLAYBACK));
        if (!ok) result = NULL;
    } else if (!strcmp(op, "call")) {
        char method[BRIDGE_METHOD_BYTES];
        char text[BRIDGE_ARG_STRING_BYTES];
        Handle receiver = {NULL, ROOT, 0};
        yyjson_val* handle = yyjson_obj_get(params, "handle");
        if (handle) {
            int h = bridge_json_get_handle(handle);
            Handle* entry = handle_lookup(h);
            if (!entry) { code = -32004; error = "bad handle"; }
            else receiver = *entry;
        }
        if (!bridge_copy_string(yyjson_obj_get(params, "method"), method, sizeof(method)) || !method[0]) {
            code = -32602; error = "params.method must be a bounded string without NUL";
        }
        if (!code) {
            char* dot = strchr(method, '.');
            const char* bare = dot ? dot + 1 : method;
            if (dot) *dot = 0;
            size_t i = 0;
            while (i < sizeof(methods)/sizeof(*methods) &&
                   (methods[i].kind != receiver.kind || strcmp(methods[i].name, bare) ||
                    (dot && strcmp(method, type_names[receiver.kind])))) i++;
            if (i == sizeof(methods)/sizeof(*methods)) code = -32601;
            else {
                yyjson_val* args = yyjson_obj_get(params, "args");
                yyjson_val* arg = yyjson_arr_get(args, 0);
                ArgumentKind kind = methods[i].argument;
                size_t count = kind == NONE ? 0 : 1;
                if (args && !yyjson_is_arr(args)) { code = -32602; error = "params.args must be an array"; }
                else if (yyjson_arr_size(args) != count) { code = -32002; error = "wrong argument count"; }
                else if ((kind == INDEX && (!yyjson_is_int(arg) || yyjson_get_sint(arg) < 1 || yyjson_get_sint(arg) > INT_MAX)) ||
                         (kind == REAL && (!yyjson_is_num(arg) || !isfinite(yyjson_get_num(arg)))) ||
                         (kind == TEXT && !bridge_copy_string(arg, text, sizeof(text)))) {
                    code = -32602; error = "params.args violates method value type or range";
                } else {
                    sv_error_t status = SV_OK;
                    CallArgument argument = {0};
                    if (kind == INDEX) argument.index = (int)yyjson_get_sint(arg) - 1;
                    if (kind == REAL) argument.number = yyjson_get_num(arg);
                    if (kind == TEXT) argument.text = text;
                    result = invoke(doc, methods[i].op, receiver.object, argument, &status);
                    if (status != SV_OK) { code = status == SV_ERR_UNSUPPORTED ? -32601 : -32005; error = "mock SDK invocation failed"; }
                }
            }
        }
    } else code = -32601;
    char encoded[BRIDGE_RESULT_MAX_BYTES + 1];
    size_t length = result ? bridge_write_json(encoded, sizeof(encoded), result) : BRIDGE_ENCODING_ERROR;
    if (code) bridge_err(out, capacity, id, code, error);
    else if (length == BRIDGE_OVERFLOW) bridge_err(out, capacity, id, -32006, "resultTooLarge");
    else if (length == BRIDGE_ENCODING_ERROR) bridge_err(out, capacity, id, -32603, "result encoding failed");
    else bridge_ok(out, capacity, id, encoded);
    yyjson_mut_doc_free(doc);
}

int sv_rpc_dispatch(const char* request, char* out, size_t capacity) {
    yyjson_doc* doc = yyjson_read(request, strlen(request), 0);
    yyjson_val* root = yyjson_doc_get_root(doc);
    char method[BRIDGE_METHOD_BYTES];
    if (!doc) bridge_err(out, capacity, "null", -32700, "invalid JSON");
    else if (!bridge_copy_string(yyjson_obj_get(root, "method"), method, sizeof(method)) || !method[0])
        bridge_err(out, capacity, "null", -32600, "request.method must be a nonempty bounded string");
    else if (!strncmp(method, "bridge.", 7)) bridge_dispatch(method + 7, request, out, capacity);
    else if (!sv_rpc_singers(request, method, out, capacity) && !sv_rpc_scalar(request, method, out, capacity)) {
        yyjson_val* id = yyjson_obj_get(root, "id");
        bool valid_id = !id || yyjson_is_str(id) || yyjson_is_num(id) || yyjson_is_null(id);
        char* encoded = id && valid_id ? yyjson_val_write(id, 0, NULL) : NULL;
        const char* request_id = encoded ? encoded : "null";
        if (!valid_id) bridge_err(out, capacity, request_id, -32600, "invalid request id");
        else if (!strcmp(method, "session.status")) {
            char status[80]; snprintf(status, sizeof(status), "{\"active\":%s,\"commits\":%d}",
                                     sv_session_is_active() ? "true" : "false", sv_session_commit_count());
            bridge_ok(out, capacity, request_id, status);
        } else bridge_err(out, capacity, request_id, -32601, "unsupported mock RPC method");
        free(encoded);
    }
    yyjson_doc_free(doc);
    return 0;
}
