/* Actual shared edit-note callback plus the pitch-only alias. Controlled SDK
 * stubs exercise invalid-input admission, stored-value readback and sessions. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int dispatches, writes, reads, finishes, begins, boundaries, selected, count;
static int main_groups, references;
static bool enabled, on_main, active, lazy_read, no_track, no_note;
static sv_error_t setter_error, finish_error, begin_error;
static double stored_pitch, observed_pitch;
static bool override_readback;

void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}
sv_project_t* sv_get_current_project(void) { assert(on_main); if (lazy_read) active = true; return (void*)(uintptr_t)1; }
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(on_main && project); return !no_track && index == 0 ? (void*)(uintptr_t)2 : NULL;
}
sv_note_group_t* sv_track_get_main_group(sv_track_t* track) { assert(on_main && track); ++main_groups; return (void*)(uintptr_t)4; }
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int index) {
    assert(on_main && track); ++references; return index == 0 ? (void*)(uintptr_t)3 : NULL;
}
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) { assert(on_main && ref); return (void*)(uintptr_t)4; }
int sv_note_group_get_num_notes_direct(sv_note_group_t* group) { assert(on_main && group); return count; }
sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* group, int index) {
    assert(on_main && group); selected = index; return !no_note && index >= 0 && index < count ? (void*)(uintptr_t)5 : NULL;
}
double sv_note_get_pitch(sv_note_t* note) { assert(on_main && note); ++reads; return override_readback ? observed_pitch : stored_pitch; }
int64_t sv_note_get_onset(sv_note_t* note) { assert(on_main && note); return 10; }
int64_t sv_note_get_duration(sv_note_t* note) { assert(on_main && note); return 20; }
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* group, double value) {
    assert(on_main && note && group && active); ++writes;
    if (setter_error == SV_OK) stored_pitch = trunc(value);
    return setter_error;
}
sv_error_t sv_note_set_onset_in_group(sv_note_t* n, sv_note_group_t* g, int64_t v) { (void)n; (void)g; (void)v; assert(false); return SV_ERR_INTERNAL; }
sv_error_t sv_note_set_duration_in_group(sv_note_t* n, sv_note_group_t* g, int64_t v) { (void)n; (void)g; (void)v; assert(false); return SV_ERR_INTERNAL; }
sv_error_t sv_note_set_lyrics_in_group(sv_note_t* n, sv_note_group_t* g, const char* v) { (void)n; (void)g; (void)v; assert(false); return SV_ERR_INTERNAL; }
sv_error_t sv_note_set_phonemes_in_group(sv_note_t* n, sv_note_group_t* g, const char* v) { (void)n; (void)g; (void)v; assert(false); return SV_ERR_INTERNAL; }
sv_error_t sv_note_group_remove_note(sv_note_group_t* g, int i) { (void)g; (void)i; assert(false); return SV_ERR_INTERNAL; }
sv_error_t sv_project_new_undo_record(sv_project_t* project) { assert(on_main && project); ++boundaries; return SV_OK; }
bool sv_session_is_active(void) { assert(on_main); return active; }
sv_error_t sv_session_begin(void) { assert(on_main); ++begins; if (!begin_error) active = true; return begin_error; }
sv_error_t sv_session_finish(void) { assert(on_main && active); ++finishes; if (!finish_error) active = false; return finish_error; }
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    ++dispatches; if (!enabled) return false;
    assert(!on_main); on_main = true; callback(parameter); on_main = false; return true;
}
#include "edit_note_under_test.c"
#include "../backend/live/sv_rpc_pitch.h"

static void reset(void) {
    dispatches = writes = reads = finishes = begins = boundaries = main_groups = references = 0;
    selected = -1; count = 4;
    enabled = true; on_main = active = lazy_read = no_track = no_note = override_readback = false;
    setter_error = finish_error = begin_error = SV_OK; stored_pitch = 60; observed_pitch = 61;
}
static yyjson_doc* request(const char* params, int error) {
    char input[2048], output[4097]; memset(output, 0x5a, sizeof(output));
    snprintf(input, sizeof(input), "{\"method\":\"sv_set_pitch\",\"params\":%s,\"id\":\"P\\\"🎵\"}", params);
    assert(set_pitch_rpc(input, output, 4096, "\"P\\\"🎵\"") == 0);
    assert(output[4096] == 0x5a && memchr(output, 0, 4096));
    yyjson_doc* doc = yyjson_read(output, strlen(output), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc), *failure = yyjson_obj_get(root, "error");
    assert(yyjson_equals_str(yyjson_obj_get(root, "id"), "P\"🎵"));
    if (error) assert(!yyjson_obj_get(root, "result") && yyjson_get_int(yyjson_obj_get(failure, "code")) == error);
    else {
        yyjson_val* result = yyjson_obj_get(root, "result");
        assert(!failure && yyjson_equals_str(yyjson_obj_get(result, "status"), "ok"));
        assert(yyjson_get_num(yyjson_obj_get(result, "pitch")) == stored_pitch);
    }
    assert(boundaries == 0);
    return doc;
}
static void run(const char* params, int error) { yyjson_doc_free(request(params, error)); }
static void failure_status(const char* params, int code, sv_error_t sdk, int completed, bool attempted) {
    yyjson_doc* doc = request(params, code);
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    assert(yyjson_get_int(yyjson_obj_get(error, "sdkCode")) == sdk);
    assert(yyjson_get_int(yyjson_obj_get(error, "cleanupCode")) == finish_error);
    assert(yyjson_get_int(yyjson_obj_get(error, "completedFields")) == completed);
    assert(yyjson_get_bool(yyjson_obj_get(error, "mutationMayHaveOccurred")) == attempted);
    yyjson_doc_free(doc);
}
int main(void) {
    /* Keep the pre-existing owner referenced: this harness compiles the exact
     * production extraction, including its ordinary edit/remove dispatcher. */
    (void)edit_note_rpc;
    const char* bad[] = {
        "null", "[]", "{}", "{\"pitch\":true}", "{\"pitch\":\"60\"}", "{\"pitch\":null}",
        "{\"pitch\":{\"pitch\":60}}", "{\"pitch\":[]}", "{\"pitch\":-0.5}", "{\"pitch\":127.5}",
        "{\"pitch\":1e999}", "{\"nested\":{\"pitch\":61}}", "{\"pitch\":60,\"pitch\":61}",
        "{\"pitch\":60,\"p\\u0069tch\":61}", "{\"pitch\\u0000\":61}",
        "{\"pitch\":61,\"track\":false}", "{\"pitch\":61,\"track\":0.0}",
        "{\"pitch\":61,\"track\":-1}", "{\"pitch\":61,\"track\":2147483648}",
        "{\"pitch\":61,\"track\":18446744073709551615}", "{\"pitch\":61,\"track\":0,\"track\":1}",
        "{\"pitch\":61,\"ref\":-2}", "{\"pitch\":61,\"ref\":true}", "{\"pitch\":61,\"ref\":0.1}",
        "{\"pitch\":61,\"ref\":2147483648}", "{\"pitch\":61,\"ref\":0,\"ref\":1}",
        "{\"pitch\":61,\"note\":-1}", "{\"pitch\":61,\"note\":\"0\"}", "{\"pitch\":61,\"note\":0.5}",
        "{\"pitch\":61,\"note\":2147483648}", "{\"pitch\":61,\"note\":0,\"note\":1}"
    };
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i) {
        reset(); run(bad[i], -32602);
        assert(!dispatches && !writes && !reads && !begins && !finishes && stored_pitch == 60);
    }
    reset(); run("{\"pitch\":61.9}", 0);
    assert(writes == 1 && reads == 1 && selected == 0 && references == 1 && !main_groups && stored_pitch == 61 && !active && finishes == 1);
    reset(); run("{\"ref\":-1,\"note\":2,\"pitch\":0}", 0);
    assert(main_groups == 1 && !references && selected == 2 && stored_pitch == 0);
    reset(); run("{\"pitch\":127}", 0); assert(stored_pitch == 127);
    reset(); run("{\"nested\":{\"note\":99,\"pitch\":0},\"note\":1,\"p\\u0069tch\":62.5,\"lyrics\":false,\"duration\":0}", 0);
    assert(selected == 1 && writes == 1 && stored_pitch == 62);
    reset(); lazy_read = true; run("{\"pitch\":61}", 0); assert(!active && finishes == 1);
    reset(); active = true; run("{\"pitch\":61}", 0); assert(active && !begins && !finishes);
    reset(); active = true; setter_error = SV_ERR_UNSUPPORTED;
    failure_status("{\"pitch\":61}", -32006, SV_ERR_UNSUPPORTED, 0, true); assert(active && !reads && !finishes);
    reset(); lazy_read = no_track = true;
    failure_status("{\"pitch\":61}", -32602, SV_ERR_OUT_OF_PROJECT, 0, false); assert(!writes && !reads && !active && finishes == 1);
    reset(); failure_status("{\"pitch\":61,\"note\":2147483647}", -32602, SV_ERR_OUT_OF_RANGE, 0, false); assert(!writes);
    reset(); no_note = true; failure_status("{\"pitch\":61}", -32000, SV_ERR_NOT_READY, 0, false); assert(!writes);
    reset(); setter_error = SV_ERR_INVALID_ARG;
    failure_status("{\"pitch\":61}", -32602, SV_ERR_INVALID_ARG, 0, true); assert(!reads && finishes == 1 && stored_pitch == 60);
    reset(); setter_error = SV_ERR_INTERNAL; finish_error = SV_ERR_NOT_READY;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_INTERNAL, 0, true); assert(active && !reads && finishes == 1);
    reset(); finish_error = SV_ERR_INTERNAL;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_INTERNAL, 1, true); assert(active && stored_pitch == 61 && reads == 1);
    reset(); begin_error = SV_ERR_INTERNAL;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_INTERNAL, 0, false); assert(!writes && !reads && !active);
    reset(); enabled = false;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_NOT_READY, 0, false); assert(!writes && !reads && !active);
    reset(); override_readback = true; observed_pitch = NAN;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_INTERNAL, 1, true); assert(writes == 1 && reads == 1 && !active);
    reset(); override_readback = true; observed_pitch = 128;
    failure_status("{\"pitch\":61}", -32000, SV_ERR_INTERNAL, 1, true); assert(writes == 1 && reads == 1 && !active);
    reset(); char tiny[129]; memset(tiny, 0x5a, sizeof(tiny));
    assert(set_pitch_rpc("{\"params\":{\"pitch\":61}}", tiny, 128,
        "\"012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789\"") == 0);
    assert(tiny[128] == 0x5a && !dispatches && !writes && !reads);
    yyjson_doc* error_doc = yyjson_read(tiny, strlen(tiny), 0); assert(error_doc);
    assert(yyjson_obj_get(yyjson_doc_get_root(error_doc), "error")); yyjson_doc_free(error_doc);
    puts("Pitch alias strict parameters/stored readback/SDK failures/session: passed");
    return 0;
}
