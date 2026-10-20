/* Production read header with controlled SDK getters. Borrowed text shares
 * one scratch buffer, poisoned by every later getter and session finish. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool enabled, on_main, active, lazy_getter, project_ready, track_ready, group_ready, ref_ready, axis_ready, playback_ready;
static int dispatches, reads, finishes, notes, tracks, refs, note_reads, missing_note, main_reads, ref_reads;
static sv_error_t finish_error, mark_error;
static double pitch, bpm, seconds;
static sv_playback_status_t playback_status;
static char scratch[4096], filename[2048], lyrics[512];
static const char name[] = "声部\"\\\n\r\t🎵";
static const char uuid[] = "12345678-abcd-1234-5678-123456789abc";
static const char phones[] = "p\"\\\n🎵";
static const char language[] = "日本語\t";
static void touch(void) { assert(on_main); ++reads; strcpy(scratch, "poisoned by next SDK getter"); }
static const char* text(const char* source) { touch(); strcpy(scratch, source); return scratch; }
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches; if (!enabled) return false;
    assert(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_finish(void) { assert(on_main && active); ++finishes; strcpy(scratch, "poisoned at finish"); if (!finish_error) active = false; return finish_error; }
sv_project_t* sv_get_current_project(void) { touch(); if (lazy_getter) active = true; return project_ready ? (void*)(uintptr_t)1 : NULL; }
int sv_project_get_track_count(sv_project_t* project) { assert(project); touch(); return tracks; }
sv_track_t* sv_project_get_track(sv_project_t* project, int index) { assert(project); touch(); return track_ready && index >= 0 && index < tracks ? (void*)(uintptr_t)2 : NULL; }
const char* sv_track_get_name(sv_track_t* track) { assert(track); return text(name); }
int sv_track_get_num_groups(sv_track_t* track) { assert(track); touch(); return refs; }
sv_note_group_t* sv_track_get_main_group(sv_track_t* track) { assert(track); touch(); ++main_reads; return group_ready ? (void*)(uintptr_t)3 : NULL; }
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int index) { assert(track); touch(); ++ref_reads; return ref_ready && index >= 0 && index < refs ? (void*)(uintptr_t)4 : NULL; }
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) { assert(ref); touch(); return group_ready ? (void*)(uintptr_t)3 : NULL; }
const char* sv_note_group_get_uuid(sv_note_group_t* group) { assert(group); return text(uuid); }
int sv_note_group_get_num_notes_direct(sv_note_group_t* group) { assert(group); touch(); return notes; }
sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* group, int index) { assert(group); touch(); ++note_reads; return index == missing_note ? NULL : (void*)(uintptr_t)(100 + index); }
double sv_note_get_pitch(sv_note_t* note) { assert(note); touch(); return pitch; }
int64_t sv_note_get_onset(sv_note_t* note) { assert(note); touch(); return INT64_MIN; }
int64_t sv_note_get_duration(sv_note_t* note) { assert(note); touch(); return INT64_MAX; }
int sv_note_get_detune(sv_note_t* note) { assert(note); touch(); return -25; }
const char* sv_note_get_lyrics(sv_note_t* note) { assert(note); return text(lyrics); }
const char* sv_note_get_phonemes(sv_note_t* note) { assert(note); return text(phones); }
const char* sv_note_get_language_override(sv_note_t* note) { assert(note); return text(language); }
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project) { assert(project); touch(); return axis_ready ? (void*)(uintptr_t)5 : NULL; }
int sv_timeaxis_get_tempo_count(sv_timeaxis_t* axis) { assert(axis); touch(); return 0; }
int sv_timeaxis_get_meter_count(sv_timeaxis_t* axis) { assert(axis); touch(); return 0; }
sv_error_t sv_timeaxis_get_tempo(sv_timeaxis_t* axis, int index, sv_tempo_mark_t* mark) {
    assert(axis); touch(); if (mark_error) return mark_error; if (index != 0) return SV_ERR_OUT_OF_RANGE;
    mark->blick = INT64_C(9007199254740993); mark->bpm = bpm; return SV_OK;
}
sv_error_t sv_timeaxis_get_meter(sv_timeaxis_t* axis, int index, sv_meter_mark_t* mark) {
    assert(axis); touch(); if (mark_error) return mark_error; if (index != 0) return SV_ERR_OUT_OF_RANGE;
    mark->blick = -INT64_C(9007199254740993); mark->measure = 3; mark->numerator = 17; mark->denominator = 3; return SV_OK;
}
const char* sv_project_get_file_name(sv_project_t* project) { assert(project); return text(filename); }
int64_t sv_project_get_duration(sv_project_t* project) { assert(project); touch(); return INT64_C(9007199254740993); }
sv_playback_t* sv_get_playback_control(void) { touch(); return playback_ready ? (void*)(uintptr_t)6 : NULL; }
sv_playback_status_t sv_playback_get_status(sv_playback_t* playback) { assert(playback); touch(); return playback_status; }
double sv_playback_get_playhead(sv_playback_t* playback) { assert(playback); touch(); return seconds; }
#include "../backend/live/sv_rpc_reads.h"

static void reset(void) {
    enabled = lazy_getter = project_ready = track_ready = group_ready = ref_ready = axis_ready = playback_ready = true;
    on_main = active = false;
    dispatches = reads = finishes = note_reads = main_reads = ref_reads = 0;
    notes = 50; tracks = refs = 1; missing_note = -1;
    finish_error = mark_error = SV_OK;
    pitch = 60; bpm = 137.123456789; seconds = 1.23456789; playback_status = SV_PLAYBACK_LOOPING;
    memset(filename, 'x', 1600); strcpy(filename + 1600, "\\音乐\"\n\t🎵.svp");
    memset(lyrics, 'a', 400); strcpy(lyrics + 400, "\"\\\n歌🎵");
}
static yyjson_doc* request(const char* method, const char* params, size_t capacity, int code, int sdk) {
    char input[2048]; unsigned char output[65537]; memset(output, 0x5a, sizeof(output));
    if (params) snprintf(input, sizeof(input), "{\"method\":\"%s\",\"params\":%s}", method, params);
    else snprintf(input, sizeof(input), "{\"method\":\"%s\"}", method);
    assert(read_rpc(method, input, (char*)output, capacity, "\"R\\\"🎵\""));
    assert(output[capacity] == 0x5a && memchr(output, 0, capacity));
    yyjson_doc* doc = yyjson_read((char*)output, strlen((char*)output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *error = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "R\"🎵"));
    if (code) {
        assert(!yyjson_obj_get(root, "result") && yyjson_get_int(yyjson_obj_get(error, "code")) == code);
        if (sdk) assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == sdk);
    } else assert(!error && yyjson_obj_get(root, "result"));
    return doc;
}
static void run(const char* method, const char* params, int code, int sdk) { yyjson_doc_free(request(method, params, 65536, code, sdk)); }
static void reject(const char* method, const char* params) {
    reset(); run(method, params, -32602, SV_ERR_INVALID_ARG);
    assert(!dispatches && !reads && !finishes && !active);
}
static yyjson_val* result(yyjson_doc* document) { return yyjson_obj_get(yyjson_doc_get_root(document), "result"); }
int main(void) {
    const char* methods[] = {"sv_get_track_info", "sv_get_notes", "sv_timeaxis_info", "sv_timeaxis_get_tempo", "sv_timeaxis_get_meter", "sv_get_project_info"};
    for (size_t i = 0; i < sizeof(methods)/sizeof(*methods); ++i) { reject(methods[i], "null"); reject(methods[i], "[]"); }
    const char* bad[] = {"false", "\"0\"", "0.0", "1e0", "-1", "2147483648", "18446744073709551615", "null", "{}"};
    char params[256];
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        snprintf(params, sizeof(params), "{\"trackIndex\":%s}", bad[i]); reject(methods[0], params);
        snprintf(params, sizeof(params), "{\"track\":%s}", bad[i]); reject(methods[1], params);
        snprintf(params, sizeof(params), "{\"max\":%s}", bad[i]); reject(methods[1], params);
        snprintf(params, sizeof(params), "{\"index\":%s}", bad[i]); reject(methods[3], params); reject(methods[4], params);
    }
    reject(methods[0], "{\"trackIndex\":0,\"trackIndex\":1}");
    reject(methods[1], "{\"track\":0,\"tr\\u0061ck\":1}");
    reject(methods[1], "{\"ref\":0,\"ref\":1}"); reject(methods[1], "{\"max\":1,\"max\":2}");
    reject(methods[1], "{\"ref\":-2}"); reject(methods[1], "{\"ref\":0.5}"); reject(methods[1], "{\"ref\":2147483648}");
    reject(methods[1], "{\"max\":257}");
    for (size_t i = 3; i <= 4; ++i) {
        reject(methods[i], "{}"); reject(methods[i], NULL);
        reject(methods[i], "{\"shadow\":{\"index\":0}}");
        reject(methods[i], "{\"index\":0,\"index\":1}");
        reject(methods[i], "{\"index\\u0000\":0}");
    }
    reset(); yyjson_doc* doc = request(methods[0], "{\"shadow\":{\"trackIndex\":99}}", 65536, 0, 0);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "name"), name));
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "mainGroupUuid"), uuid));
    assert(dispatches == 1 && finishes == 1 && !active); yyjson_doc_free(doc);
    reset(); doc = request(methods[1], NULL, 65536, 0, 0);
    assert(yyjson_get_int(yyjson_obj_get(result(doc), "total")) == 50);
    assert(yyjson_arr_size(yyjson_obj_get(result(doc), "notes")) == 32 && note_reads == 32); yyjson_doc_free(doc);
    reset(); doc = request(methods[1], "{\"ref\":-1,\"max\":50}", 65536, 0, 0);
    yyjson_val* list = yyjson_obj_get(result(doc), "notes"); assert(yyjson_arr_size(list) == 50 && main_reads == 1 && !ref_reads);
    for (size_t i = 0; i < 50; ++i) {
        yyjson_val* note = yyjson_arr_get(list, i);
        assert(yyjson_equals_str(yyjson_obj_get(note, "l"), lyrics));
        assert(yyjson_equals_str(yyjson_obj_get(note, "ph"), phones));
        assert(yyjson_equals_str(yyjson_obj_get(note, "lang"), language));
        assert(yyjson_get_sint(yyjson_obj_get(note, "on")) == INT64_MIN);
        assert(yyjson_get_sint(yyjson_obj_get(note, "d")) == INT64_MAX);
    }
    yyjson_doc_free(doc);
    reset(); doc = request(methods[1], "{\"max\":0}", 65536, 0, 0);
    assert(!yyjson_arr_size(yyjson_obj_get(result(doc), "notes")) && !note_reads); yyjson_doc_free(doc);
    reset(); notes = 0; doc = request(methods[1], "{}", 65536, 0, 0);
    assert(!yyjson_get_int(yyjson_obj_get(result(doc), "total")) && !yyjson_arr_size(yyjson_obj_get(result(doc), "notes"))); yyjson_doc_free(doc);
    reset(); doc = request(methods[1], "{\"max\":50}", 200, -32006, 0); yyjson_doc_free(doc); assert(!active && finishes == 1);
    reset(); doc = request(methods[2], "{}", 65536, 0, 0);
    assert(!yyjson_get_int(yyjson_obj_get(result(doc), "tempoCount")) && !yyjson_get_int(yyjson_obj_get(result(doc), "meterCount"))); yyjson_doc_free(doc);
    reset(); doc = request(methods[3], "{\"in\\u0064ex\":0}", 65536, 0, 0);
    assert(yyjson_get_sint(yyjson_obj_get(result(doc), "blick")) == INT64_C(9007199254740993));
    assert(yyjson_get_num(yyjson_obj_get(result(doc), "bpm")) == bpm); yyjson_doc_free(doc);
    reset(); doc = request(methods[4], "{\"index\":0}", 65536, 0, 0);
    assert(yyjson_get_sint(yyjson_obj_get(result(doc), "blick")) == -INT64_C(9007199254740993));
    assert(yyjson_get_int(yyjson_obj_get(result(doc), "denominator")) == 3); yyjson_doc_free(doc);
    reset(); doc = request(methods[5], NULL, 65536, 0, 0);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "fileName"), filename));
    assert(yyjson_get_sint(yyjson_obj_get(result(doc), "durationBlick")) == INT64_C(9007199254740993));
    assert(yyjson_get_num(yyjson_obj_get(result(doc), "playheadSeconds")) == seconds);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "playbackStatus"), "LOOPING")); yyjson_doc_free(doc);
    reset(); doc = request(methods[5], "{}", 200, -32006, 0); yyjson_doc_free(doc);
    for (size_t i = 0; i < sizeof(methods)/sizeof(*methods); ++i) {
        const char* p = i == 3 || i == 4 ? "{\"index\":0}" : "{}";
        reset(); active = true; run(methods[i], p, 0, 0); assert(active && !finishes && dispatches == 1);
        reset(); enabled = false; run(methods[i], p, -32000, SV_ERR_NOT_READY); assert(!reads && !finishes);
        reset(); project_ready = false; run(methods[i], p, -32000, SV_ERR_NOT_READY); assert(!active && finishes == 1);
        reset(); finish_error = SV_ERR_INTERNAL; run(methods[i], p, -32000, SV_ERR_INTERNAL); assert(active && finishes == 1);
    }
    reset(); run(methods[0], "{\"trackIndex\":2147483647}", -32007, SV_ERR_OUT_OF_RANGE);
    reset(); run(methods[1], "{\"ref\":2147483647}", -32007, SV_ERR_OUT_OF_RANGE);
    reset(); track_ready = false; run(methods[0], "{}", -32000, SV_ERR_NOT_READY);
    reset(); group_ready = false; run(methods[1], "{}", -32000, SV_ERR_NOT_READY);
    reset(); ref_ready = false; run(methods[1], "{}", -32000, SV_ERR_NOT_READY);
    reset(); missing_note = 1; run(methods[1], "{}", -32000, SV_ERR_NOT_READY); assert(note_reads == 2);
    reset(); axis_ready = false; run(methods[2], "{}", -32000, SV_ERR_NOT_READY);
    reset(); mark_error = SV_ERR_NOT_READY; finish_error = SV_ERR_INTERNAL;
    doc = request(methods[3], "{\"index\":0}", 65536, -32000, SV_ERR_NOT_READY);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "cleanupCode")) == SV_ERR_INTERNAL); yyjson_doc_free(doc);
    reset(); run(methods[4], "{\"index\":2147483647}", -32007, SV_ERR_OUT_OF_RANGE);
    reset(); playback_ready = false; run(methods[5], "{}", -32000, SV_ERR_NOT_READY);
    reset(); bpm = NAN; run(methods[3], "{\"index\":0}", -32006, SV_ERR_UNSUPPORTED);
    reset(); seconds = INFINITY; run(methods[5], "{}", -32006, SV_ERR_UNSUPPORTED);
    reset(); pitch = NAN; run(methods[1], "{}", -32006, SV_ERR_UNSUPPORTED);
    reset(); char buffer[16]; memset(buffer, 0x5a, sizeof(buffer));
    assert(!read_rpc("sv_get_tempo_marks", "{}", buffer, sizeof(buffer), "null") && !dispatches);
    for (size_t i = 0; i < sizeof(buffer); ++i) assert(buffer[i] == 0x5a);
    puts("Legacy read routes: strict params, GUI-owned text/result, exact numbers, SDK/session/encoding errors passed");
    return 0;
}
