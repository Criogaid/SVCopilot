/* Real control header and JSON writer with controlled public C results.
 * No host memory or process is touched by this standalone executable. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static bool on_main, active, cold_getter, dispatch_enabled, project_ready, editor_ready, playback_ready;
static bool ignore_select, missing_current, foreign_current, has_group, history_applied;
static int dispatches, roots, finishes, selections, plays, pauses, seeks, records, undos, redos;
static int current_index;
static int64_t group_offset;
static sv_error_t operation_status, finish_status;
static sv_playback_status_t playback_status;
static double playhead, actual_seek;
static const char* names[3];
static char borrowed_name[1024];
static sv_project_t* project(void) { return (sv_project_t*)(uintptr_t)10; }
static sv_editor_t* editor(void) { return (sv_editor_t*)(uintptr_t)20; }
static sv_playback_t* playback(void) { return (sv_playback_t*)(uintptr_t)30; }
static sv_group_ref_t* group(void) { return (sv_group_ref_t*)(uintptr_t)40; }
static sv_track_t* track(int index) { return (sv_track_t*)(uintptr_t)(100 + index); }
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id;
    assert(!"bridge dispatcher is outside this isolated control test");
}
static void root_read(void) { assert(on_main); ++roots; if (cold_getter) active = true; }
sv_project_t* sv_get_current_project(void) { root_read(); return project_ready ? project() : NULL; }
sv_editor_t* sv_get_main_editor(void) { root_read(); return editor_ready ? editor() : NULL; }
sv_playback_t* sv_get_playback_control(void) { root_read(); return playback_ready ? playback() : NULL; }
int sv_project_get_track_count(sv_project_t* p) { assert(on_main && p == project()); return 3; }
sv_track_t* sv_project_get_track(sv_project_t* p, int index) {
    assert(on_main && p == project()); return index >= 0 && index < 3 ? track(index) : NULL;
}
const char* sv_track_get_name(sv_track_t* t) {
    assert(on_main && (uintptr_t)t >= 100 && (uintptr_t)t <= 102);
    strcpy(borrowed_name, names[(uintptr_t)t - 100]); return borrowed_name;
}
sv_track_t* sv_editor_get_current_track(sv_editor_t* e) {
    assert(on_main && e == editor());
    return missing_current ? NULL : foreign_current ? track(99) : track(current_index);
}
sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* e) {
    assert(on_main && e == editor()); return has_group ? group() : NULL;
}
int64_t sv_group_ref_get_time_offset(sv_group_ref_t* g) { assert(on_main && g == group()); return group_offset; }
sv_error_t sv_editor_set_current_track(sv_editor_t* e, sv_track_t* t) {
    assert(on_main && e == editor()); ++selections;
    if (operation_status != SV_OK) return operation_status;
    if (!ignore_select) current_index = (int)((uintptr_t)t - 100);
    return SV_OK;
}
sv_playback_status_t sv_playback_get_status(sv_playback_t* p) { assert(on_main && p == playback()); return playback_status; }
double sv_playback_get_playhead(sv_playback_t* p) { assert(on_main && p == playback()); return playhead; }
sv_error_t sv_playback_play(sv_playback_t* p) {
    assert(on_main && p == playback()); ++plays;
    if (operation_status == SV_OK) playback_status = SV_PLAYBACK_PLAYING;
    return operation_status;
}
sv_error_t sv_playback_pause(sv_playback_t* p) {
    assert(on_main && p == playback()); ++pauses;
    if (operation_status == SV_OK) playback_status = SV_PLAYBACK_STOPPED;
    return operation_status;
}
sv_error_t sv_playback_seek(sv_playback_t* p, double seconds) {
    assert(on_main && p == playback()); ++seeks; actual_seek = seconds;
    if (operation_status == SV_OK) playhead = floor(seconds * 4) / 4;
    return operation_status;
}
sv_error_t sv_project_new_undo_record(sv_project_t* p) { assert(on_main && p == project()); ++records; return operation_status; }
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_finish(void) {
    assert(on_main); ++finishes; strcpy(borrowed_name, "overwritten on finish");
    if (finish_status != SV_OK) return finish_status;
    active = false; return SV_OK;
}
bool sv_project_undo(sv_project_t* p) {
    assert(on_main && p == project()); ++undos;
    if (history_applied && active) sv_session_finish();
    return history_applied;
}
bool sv_project_redo(sv_project_t* p) {
    assert(on_main && p == project()); ++redos;
    if (history_applied && active) sv_session_finish();
    return history_applied;
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches; if (!dispatch_enabled) return false;
    assert(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
#include "../backend/live/sv_rpc_control.h"

static void reset(void) {
    on_main = active = cold_getter = ignore_select = missing_current = foreign_current = history_applied = false;
    dispatch_enabled = project_ready = editor_ready = playback_ready = has_group = true;
    dispatches = roots = finishes = selections = plays = pauses = seeks = records = undos = redos = 0;
    current_index = 0; group_offset = INT64_C(9007199254740993);
    operation_status = finish_status = SV_OK;
    playback_status = SV_PLAYBACK_STOPPED; playhead = 1.125; actual_seek = -1;
    names[0] = "Original"; names[1] = "歌\"\\\n🎵"; names[2] = "Instrumental";
    borrowed_name[0] = 0;
}

static yyjson_doc* request(const char* method, const char* params, int code, sv_error_t sdk) {
    char input[2048]; unsigned char output[4097]; memset(output, 0x5a, sizeof(output));
    if (params) snprintf(input, sizeof(input), "{\"method\":\"%s\",\"params\":%s}", method, params);
    else snprintf(input, sizeof(input), "{\"method\":\"%s\"}", method);
    assert(control_rpc(method, input, (char*)output, 4096, "\"ID\\\"🎵\""));
    assert(output[4096] == 0x5a && memchr(output, 0, 4096));
    yyjson_doc* doc = yyjson_read((char*)output, strlen((char*)output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc);
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "ID\"🎵"));
    yyjson_val* error = yyjson_obj_get(root, "error");
    if (code) {
        if (!error || yyjson_get_int(yyjson_obj_get(error, "code")) != code) fprintf(stderr, "Unexpected response %s\n", output);
        assert(error && yyjson_get_int(yyjson_obj_get(error, "code")) == code);
        assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == sdk);
    } else assert(!error && yyjson_obj_get(root, "result"));
    return doc;
}
static void error(const char* method, const char* params, int code, sv_error_t sdk) { yyjson_doc_free(request(method, params, code, sdk)); }
static yyjson_val* result(yyjson_doc* doc) { return yyjson_obj_get(yyjson_doc_get_root(doc), "result"); }
static int mutations(void) { return selections + plays + pauses + seeks + records + undos + redos; }

int main(void) {
    const char* all[] = {"sv_select_track", "sv_get_selection", "sv_playback_play", "sv_playback_pause",
        "sv_playback_seek", "sv_playback_status", "sv_new_undo_record", "sv_undo", "sv_redo"};
    for (size_t i = 0; i < sizeof(all)/sizeof(*all); ++i) {
        reset(); error(all[i], "null", -32602, SV_ERR_INVALID_ARG);
        error(all[i], "[]", -32602, SV_ERR_INVALID_ARG);
        error(all[i], "{\"nested\":{\"trackIndex\":1,\"seconds\":2}}", -32602, SV_ERR_INVALID_ARG);
        assert(!dispatches && !roots && !mutations() && !finishes);
    }
    const char* bad_indices[] = {"{\"trackIndex\":0.5}", "{\"trackIndex\":0.0}", "{\"trackIndex\":-1}",
        "{\"trackIndex\":2147483648}", "{\"trackIndex\":18446744073709551615}", "{\"trackIndex\":\"1\"}",
        "{\"index\":true}", "{\"trackIndex\":1,\"trackIndex\":2}", "{\"trackIndex\":1,\"index\":1}",
        "{\"index\":1,\"in\\u0064ex\":2}", "{\"trackIndex\":{\"index\":1}}"};
    for (size_t i = 0; i < sizeof(bad_indices)/sizeof(*bad_indices); ++i) {
        reset(); error("sv_select_track", bad_indices[i], -32602, SV_ERR_INVALID_ARG);
        assert(!dispatches && !roots && !selections);
    }
    const char* bad_seconds[] = {"{}", "{\"seconds\":-0.01}", "{\"seconds\":false}", "{\"seconds\":\"1\"}",
        "{\"seconds\":null}", "{\"seconds\":1,\"seconds\":2}", "{\"seconds\":1,\"extra\":2}"};
    for (size_t i = 0; i < sizeof(bad_seconds)/sizeof(*bad_seconds); ++i) {
        reset(); error("sv_playback_seek", bad_seconds[i], -32602, SV_ERR_INVALID_ARG);
        assert(!dispatches && !roots && !seeks);
    }
    reset(); error("sv_playback_seek", NULL, -32602, SV_ERR_INVALID_ARG); assert(!dispatches);

    reset(); cold_getter = true;
    yyjson_doc* doc = request("sv_select_track", "{\"trackIndex\":1}", 0, SV_OK);
    assert(yyjson_get_int(yyjson_obj_get(result(doc), "trackIndex")) == 1);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "trackName"), names[1]));
    yyjson_doc_free(doc); assert(selections == 1 && dispatches == 1 && finishes == 1 && !active && !records);
    reset(); ignore_select = true;
    doc = request("sv_select_track", "{\"index\":2}", 0, SV_OK);
    assert(yyjson_get_int(yyjson_obj_get(result(doc), "trackIndex")) == 0);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "trackName"), names[0]));
    yyjson_doc_free(doc); assert(selections == 1 && !records);
    reset(); doc = request("sv_select_track", NULL, 0, SV_OK); yyjson_doc_free(doc); assert(current_index == 0 && selections == 1);
    reset(); active = cold_getter = true;
    doc = request("sv_select_track", "{\"index\":1}", 0, SV_OK); yyjson_doc_free(doc); assert(active && !finishes);
    reset(); cold_getter = true; error("sv_select_track", "{\"index\":3}", -32002, SV_ERR_OUT_OF_RANGE); assert(!selections && finishes == 1 && !active);
    reset(); cold_getter = true; operation_status = SV_ERR_OUT_OF_PROJECT;
    error("sv_select_track", "{\"index\":1}", -32004, SV_ERR_OUT_OF_PROJECT); assert(selections == 1 && finishes == 1 && !active);
    reset(); cold_getter = true; missing_current = true;
    error("sv_select_track", "{\"index\":1}", -32000, SV_ERR_NOT_READY); assert(selections == 1 && !active);
    reset(); active = cold_getter = true; operation_status = SV_ERR_NOT_READY;
    error("sv_select_track", "{\"index\":1}", -32000, SV_ERR_NOT_READY); assert(active && !finishes);

    reset(); cold_getter = true;
    doc = request("sv_get_selection", "{}", 0, SV_OK);
    assert(yyjson_get_sint(yyjson_obj_get(result(doc), "groupTimeOffset")) == group_offset);
    assert(yyjson_is_true(yyjson_obj_get(result(doc), "hasGroup")));
    yyjson_doc_free(doc); assert(!mutations() && !active && finishes == 1);
    reset(); group_offset = INT64_MIN; doc = request("sv_get_selection", NULL, 0, SV_OK);
    assert(yyjson_get_sint(yyjson_obj_get(result(doc), "groupTimeOffset")) == INT64_MIN); yyjson_doc_free(doc);
    reset(); has_group = false; missing_current = true;
    doc = request("sv_get_selection", NULL, 0, SV_OK);
    assert(yyjson_get_int(yyjson_obj_get(result(doc), "trackIndex")) == -1 &&
           yyjson_is_false(yyjson_obj_get(result(doc), "hasGroup")) &&
           yyjson_get_sint(yyjson_obj_get(result(doc), "groupTimeOffset")) == 0); yyjson_doc_free(doc);
    reset(); foreign_current = true; error("sv_get_selection", "{}", -32004, SV_ERR_OUT_OF_PROJECT); assert(!mutations());
    reset(); cold_getter = true; editor_ready = false;
    error("sv_get_selection", "{}", -32000, SV_ERR_NOT_READY); assert(!mutations() && finishes == 1 && !active);

    reset(); cold_getter = true;
    doc = request("sv_playback_play", NULL, 0, SV_OK);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "playbackStatus"), "PLAYING")); yyjson_doc_free(doc);
    assert(plays == 1 && !records && finishes == 1 && !active);
    doc = request("sv_playback_pause", "{}", 0, SV_OK);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "playbackStatus"), "STOPPED")); yyjson_doc_free(doc); assert(pauses == 1);
    doc = request("sv_playback_seek", "{\"seconds\":1.37}", 0, SV_OK);
    assert(actual_seek == 1.37 && yyjson_get_num(yyjson_obj_get(result(doc), "playheadSeconds")) == 1.25); yyjson_doc_free(doc);
    assert(seeks == 1 && !active && !records);
    reset(); active = cold_getter = true; playback_status = SV_PLAYBACK_LOOPING;
    doc = request("sv_playback_status", "{}", 0, SV_OK);
    assert(yyjson_equals_str(yyjson_obj_get(result(doc), "playbackStatus"), "LOOPING") &&
           yyjson_get_num(yyjson_obj_get(result(doc), "playheadSeconds")) == playhead);
    yyjson_doc_free(doc); assert(active && !finishes && !mutations());
    reset(); cold_getter = true; playback_ready = false;
    error("sv_playback_play", NULL, -32000, SV_ERR_NOT_READY); assert(!plays && !active && finishes == 1);
    const sv_error_t failures[] = {SV_ERR_INVALID_ARG, SV_ERR_NOT_READY, SV_ERR_UNSUPPORTED, SV_ERR_INTERNAL};
    const int codes[] = {-32602, -32000, -32006, -32000};
    for (size_t i = 0; i < sizeof(failures)/sizeof(*failures); ++i) {
        reset(); cold_getter = true; operation_status = failures[i];
        error("sv_playback_seek", "{\"seconds\":0}", codes[i], failures[i]); assert(seeks == 1 && finishes == 1 && !active);
    }
    reset(); playhead = NAN; error("sv_playback_status", "{}", -32000, SV_ERR_INTERNAL);
    reset(); playback_status = (sv_playback_status_t)99; error("sv_playback_status", "{}", -32000, SV_ERR_INTERNAL);

    reset(); cold_getter = true;
    doc = request("sv_new_undo_record", NULL, 0, SV_OK); yyjson_doc_free(doc);
    assert(records == 1 && !undos && finishes == 1 && !active);
    reset(); active = cold_getter = true;
    doc = request("sv_new_undo_record", "{}", 0, SV_OK); yyjson_doc_free(doc); assert(records == 1 && active && !finishes);
    reset(); operation_status = SV_ERR_NOT_READY;
    error("sv_new_undo_record", NULL, -32000, SV_ERR_NOT_READY); assert(records == 1);
    reset(); cold_getter = true;
    doc = request("sv_undo", NULL, 0, SV_OK); assert(yyjson_is_false(yyjson_obj_get(result(doc), "undone"))); yyjson_doc_free(doc);
    assert(undos == 1 && finishes == 1 && !active);
    reset(); active = cold_getter = true;
    doc = request("sv_redo", NULL, 0, SV_OK); assert(yyjson_is_false(yyjson_obj_get(result(doc), "redone"))); yyjson_doc_free(doc);
    assert(redos == 1 && active && !finishes);
    reset(); active = cold_getter = history_applied = true;
    doc = request("sv_undo", NULL, 0, SV_OK); assert(yyjson_is_true(yyjson_obj_get(result(doc), "undone"))); yyjson_doc_free(doc);
    assert(undos == 1 && finishes == 1 && !active); /* Existing C history semantics. */

    for (size_t i = 0; i < sizeof(all)/sizeof(*all); ++i) {
        reset(); dispatch_enabled = false;
        error(all[i], !strcmp(all[i], "sv_playback_seek") ? "{\"seconds\":0}" : "{}", -32000, SV_ERR_NOT_READY);
        assert(dispatches == 1 && !roots && !mutations() && !finishes);
    }
    reset(); cold_getter = true; project_ready = false;
    error("sv_new_undo_record", NULL, -32000, SV_ERR_NOT_READY); assert(!records && finishes == 1 && !active);
    reset(); cold_getter = true; finish_status = SV_ERR_INTERNAL;
    error("sv_playback_pause", NULL, -32000, SV_ERR_INTERNAL); assert(pauses == 1 && finishes == 1 && active);
    reset(); cold_getter = true; operation_status = SV_ERR_UNSUPPORTED; finish_status = SV_ERR_INTERNAL;
    error("sv_playback_pause", NULL, -32006, SV_ERR_UNSUPPORTED); assert(pauses == 1 && finishes == 1 && active);

    /* Caller capacity includes the envelope and escaped ID. Fixed results are
     * refused before GUI; track names are checked before the selection setter. */
    reset(); char short_output[128];
    const char* long_id = "\"012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789\"";
    assert(control_rpc("sv_playback_seek", "{\"params\":{\"seconds\":3}}", short_output, sizeof(short_output), long_id));
    assert(!dispatches && !seeks);
    reset(); cold_getter = true; names[2] = "This unrelated name is intentionally long enough to prevent the selection response from fitting in its tiny output buffer";
    assert(control_rpc("sv_select_track", "{\"params\":{\"index\":1}}", short_output, sizeof(short_output), "1"));
    doc = yyjson_read(short_output, strlen(short_output), 0); assert(doc);
    assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc); assert(!selections && current_index == 0 && !active && finishes == 1);
    reset(); memset(short_output, 'x', sizeof(short_output));
    assert(!control_rpc("sv_unrelated", "{}", short_output, sizeof(short_output), "1") && short_output[0] == 'x' && !dispatches);
    puts("Control/navigation RPC boundaries: passed");
    return 0;
}
