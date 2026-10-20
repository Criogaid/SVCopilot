/* Production diagnostic snapshot with controlled GUI and borrowed lifetimes. */
#include "sv_sdk.h"
#include "sv_layout.h"
#include "../third_party/yyjson/yyjson.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static unsigned char track[SV_TRACK_ACCESS_BYTES], group[SV_GROUP_ACCESS_BYTES];
static unsigned char extra[SV_REF_ACCESS_BYTES], note[SV_NOTE_ACCESS_BYTES], clone[SV_NOTE_ACCESS_BYTES];
static bool gui, enabled, no_project, no_track, invalid_clone, wrong_clone;
static int dispatches, count, notes, reads;
static void* main_ref(void) { return track + SV_TRACK_FIELD_MAIN_REF; }
static bool guarded(const void* object, size_t bytes) {
    assert(gui); reads++;
    return bytes && object && (!invalid_clone || object != clone);
}
static void* cast_note(void* object, int delta, const void* source, const void* target, int reference) {
    assert(gui && object == clone && !delta && !reference);
    assert((uintptr_t)source == SV_TD_NESTED_OBJECT && (uintptr_t)target == SV_TD_NOTE);
    return wrong_clone ? NULL : clone;
}
#define sv_is_host_object guarded
#define sv_memory_readable guarded
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast_note)

bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    assert(!gui); dispatches++;
    if (!enabled) return false;
    gui = true; callback(parameter); gui = false; return true;
}
sv_project_t* sv_get_current_project(void) { assert(gui); return no_project ? NULL : (void*)(uintptr_t)1; }
sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    assert(gui && project && index == 0); return no_track ? NULL : (void*)track;
}
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* object, int index) {
    assert(gui && object == (void*)track);
    return index == 0 ? main_ref() : count ? (void*)extra : NULL;
}
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    assert(gui && (ref == main_ref() || ref == (void*)extra)); return (void*)group;
}
sv_note_group_t* sv_track_get_main_group(sv_track_t* object) {
    assert(gui && object == (void*)track); return (void*)group;
}
int sv_note_group_get_num_notes(sv_note_group_t* object) { assert(gui && object == (void*)group); return notes; }
sv_note_t* sv_note_group_get_note(sv_note_group_t* object, int index) {
    assert(gui && object == (void*)group && index == 0); return notes ? (void*)note : NULL;
}
#include "diag_chain_under_test.c"

static void reset(void) {
    memset(track, 0, sizeof(track)); memset(note, 0, sizeof(note)); memset(clone, 0, sizeof(clone));
    enabled = true; gui = no_project = no_track = invalid_clone = wrong_clone = false;
    dispatches = reads = 0; count = notes = 1;
    memcpy(track + SV_TRACK_FIELD_REF_COUNT, &count, sizeof(count));
    uintptr_t unusable_array = 1; /* Navigation must own array access, even if count is zero. */
    memcpy(track + SV_TRACK_FIELD_REF_ARRAY, &unusable_array, sizeof(unusable_array));
    int32_t pitch = 60; memcpy(note + SV_NOTE_FIELD_PITCH, &pitch, sizeof(pitch));
    pitch = 59; memcpy(clone + SV_NOTE_FIELD_PITCH, &pitch, sizeof(pitch));
}
static yyjson_doc* request(bool success) {
    char out[1024]; diag_chain_rpc("\"D\\\"\"", out, sizeof(out));
    yyjson_doc* doc = yyjson_read(out, strlen(out), 0); assert(doc);
    yyjson_val* root = yyjson_doc_get_root(doc);
    assert(!strcmp(yyjson_get_str(yyjson_obj_get(root, "id")), "D\""));
    assert((yyjson_obj_get(root, "result") != NULL) == success);
    if (!success) assert(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(root, "error"), "code")) == -32005);
    assert(!gui && dispatches == 1);
    return doc;
}
static void string_field(yyjson_val* result, const char* key, uintptr_t expected) {
    char text[32]; snprintf(text, sizeof(text), "%llx", (unsigned long long)expected);
    assert(!strcmp(yyjson_get_str(yyjson_obj_get(result, key)), text));
}
int main(void) {
    reset(); yyjson_doc* doc = request(true); yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    assert(yyjson_obj_size(result) == 15 && reads > 0);
    string_field(result, "arr608", 1); string_field(result, "ref0", (uintptr_t)extra);
    string_field(result, "inlRef3F0", (uintptr_t)main_ref()); string_field(result, "grp", (uintptr_t)group);
    string_field(result, "arr0", (uintptr_t)note); string_field(result, "pitchRaw", 60);
    string_field(result, "undoState", 0); string_field(result, "stPitch", 0xbeef);
    assert(yyjson_get_int(yyjson_obj_get(result, "rawCnt614")) == 1);
    assert(yyjson_get_int(yyjson_obj_get(result, "inlNotes94")) == 1); yyjson_doc_free(doc);
    reset(); uintptr_t saved = (uintptr_t)clone; memcpy(note + SV_NOTE_FIELD_PITCH_SNAPSHOT, &saved, sizeof(saved));
    doc = request(true); result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    string_field(result, "pitchRaw", 60); string_field(result, "stPitch", 59); yyjson_doc_free(doc);
    reset(); memcpy(note + SV_NOTE_FIELD_PITCH_SNAPSHOT, &saved, sizeof(saved)); invalid_clone = true; yyjson_doc_free(request(false));
    reset(); memcpy(note + SV_NOTE_FIELD_PITCH_SNAPSHOT, &saved, sizeof(saved)); wrong_clone = true; yyjson_doc_free(request(false));
    reset(); count = notes = 0; memcpy(track + SV_TRACK_FIELD_REF_COUNT, &count, sizeof(count));
    doc = request(true); result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    string_field(result, "ref0", 0); string_field(result, "arr0", 0); string_field(result, "pitchRaw", 0xdead); yyjson_doc_free(doc);
    reset(); no_project = true; doc = request(true);
    assert(yyjson_is_null(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "proj"))); yyjson_doc_free(doc);
    reset(); no_track = true; yyjson_doc_free(request(true));
    reset(); enabled = false; yyjson_doc_free(request(false)); assert(reads == 0);
    reset(); count = -1; memcpy(track + SV_TRACK_FIELD_REF_COUNT, &count, sizeof(count)); yyjson_doc_free(request(false));
    puts("Diagnostic GUI snapshot: passed"); return 0;
}
