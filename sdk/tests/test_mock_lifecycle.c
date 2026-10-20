/* Actual mock factories: rejection, allocation ownership and reset. No host ABI
 * claims. Track allocator balance, including unattached and failed factories. */
#include "sv_mock.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int outstanding, fail_after = -1, failures;
static void* allocate_mock(size_t count, size_t size) {
    if (fail_after == 0) return NULL;
    if (fail_after > 0) --fail_after;
    void* result = calloc(count, size);
    if (result) ++outstanding;
    return result;
}
static void release_mock(void* pointer) {
    if (pointer) --outstanding;
    free(pointer);
}
#define calloc allocate_mock
#define free release_mock
#include "../backend/mock/sv_mock.c"
#undef calloc
#undef free
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL %d: %s\n", __LINE__, #c); ++failures; } } while (0)

static void reset(void) {
    fail_after = -1;
    sv_mock_reset();
    CHECK(sv_is_ready() && outstanding == 1);
    CHECK(sv_project_get_track_count(sv_get_current_project()) == 0);
    CHECK(!sv_session_is_active());
    CHECK(!sv_project_undo(sv_get_current_project()) && !sv_project_redo(sv_get_current_project()));
}

static void factories(void) {
    reset();
    sv_project_t* project = sv_get_current_project();
    CHECK(!strcmp(sv_project_get_file_name(project), "MockProject.svp"));
    sv_track_t* track = sv_mock_create_track(NULL);
    sv_note_group_t* group = sv_mock_create_group(NULL);
    sv_group_ref_t* ref = sv_mock_create_group_ref(group);
    sv_note_t* note = sv_mock_create_note(61.75, 10, 20, "汉字🎵", NULL);
    sv_automation_t* curve = sv_mock_create_automation(NULL);
    CHECK(track && group && ref && note && curve);
    CHECK(!strcmp(sv_track_get_name(track), "Track 1"));
    CHECK(!strcmp(sv_note_group_get_name(group), "Main Group"));
    CHECK(sv_group_ref_get_target(ref) == group);
    CHECK(sv_note_get_pitch(note) == 61 && sv_note_get_onset(note) == 10 && sv_note_get_duration(note) == 20);
    CHECK(!strcmp(sv_note_get_lyrics(note), "汉字🎵") && !strcmp(sv_note_get_phonemes(note), "l aa"));
    CHECK(sv_note_is_detached(note) && !strcmp(sv_automation_get_type(curve), "tension"));
    CHECK(sv_project_add_track(project, track) == SV_OK);
    CHECK(sv_note_group_add_note(group, note) == SV_OK);
    CHECK(sv_automation_add_point(curve, 0, 0.25) == SV_OK);
    CHECK(sv_session_begin() == SV_OK);
    unsigned long long generation = sv_mock_generation();
    reset();
    CHECK(sv_mock_generation() == generation + 1);
    /* A project name borrowed from the old world must survive its replacement. */
    project = sv_mock_create_project("工程🎵.svp");
    CHECK(project);
    project = sv_mock_create_project(sv_project_get_file_name(project));
    CHECK(project && !strcmp(sv_project_get_file_name(project), "工程🎵.svp"));
    CHECK(outstanding == 1);
}

static void rejection(void) {
    reset();
    char oversized[300]; memset(oversized, 'a', sizeof(oversized)); oversized[299] = 0;
    const char* invalid = "\xc0\xaf";
    sv_project_t* project = sv_get_current_project();
    CHECK(!sv_mock_create_project(oversized) && sv_get_current_project() == project);
    CHECK(!sv_mock_create_project(invalid) && sv_get_current_project() == project);
    CHECK(!sv_mock_create_track(oversized) && !sv_mock_create_track(invalid));
    CHECK(!sv_mock_create_group(oversized) && !sv_mock_create_group(invalid));
    CHECK(!sv_mock_create_automation(oversized) && !sv_mock_create_automation(invalid));
    CHECK(!sv_mock_create_group_ref((sv_note_group_t*)project));
    CHECK(!sv_mock_create_note(NAN, 0, 1, NULL, NULL));
    CHECK(!sv_mock_create_note(128, 0, 1, NULL, NULL));
    CHECK(!sv_mock_create_note(60, 0, 0, NULL, NULL));
    CHECK(!sv_mock_create_note(60, 0, 1, oversized, NULL));
    CHECK(!sv_mock_create_note(60, 0, 1, NULL, invalid));
    CHECK(outstanding == 1);
    sv_note_t* signed_note = sv_mock_create_note(127.5, -1, 1, NULL, NULL);
    CHECK(signed_note && sv_note_get_onset(signed_note) == -1 && sv_note_get_pitch(signed_note) == 127);
    CHECK(outstanding == 2); /* accepted detached Note remains owned until reset */
    char limit[SV_MOCK_TEXT_BYTES]; memset(limit, 'z', sizeof(limit)); limit[255] = 0;
    sv_track_t* track = sv_mock_create_track(limit);
    CHECK(track && !strcmp(sv_track_get_name(track), limit));
    sv_group_ref_t* ref = sv_mock_create_group_ref(NULL);
    CHECK(ref && !sv_group_ref_get_target(ref));
    reset();
}

static void capacity_and_failure(void) {
    reset();
    for (int i = 0; i < 32; ++i) CHECK(sv_mock_create_track(NULL));
    CHECK(!sv_mock_create_track(NULL));
    reset();
    sv_note_group_t* group = sv_mock_create_group(NULL);
    for (int i = 0; i < 64; ++i) CHECK(sv_mock_create_group_ref(group));
    CHECK(!sv_mock_create_group_ref(group));
    reset();
    for (int i = 0; i < 64; ++i) CHECK(sv_mock_create_group(NULL));
    CHECK(!sv_mock_create_group(NULL));
    reset();
    for (int i = 0; i < 1024; ++i) CHECK(sv_mock_create_note(60, 0, 1, NULL, NULL));
    CHECK(!sv_mock_create_note(60, 0, 1, NULL, NULL));
    reset();
    for (int i = 0; i < 70; ++i) CHECK(sv_mock_create_automation(NULL));
    reset();
    fail_after = 0;
    CHECK(!sv_mock_create_track(NULL) && !sv_mock_create_group(NULL));
    CHECK(!sv_mock_create_group_ref(NULL) && !sv_mock_create_automation(NULL));
    CHECK(!sv_mock_create_note(60, 0, 1, NULL, NULL));
    CHECK(outstanding == 1);
    fail_after = -1;
    sv_track_t* track = sv_mock_create_track(NULL);
    fail_after = 1; /* group succeeds, reference fails; no partial group leak */
    CHECK(sv_track_add_main_group_ref(track) < 0);
    CHECK(outstanding == 2 && sv_track_get_num_group_refs(track) == 0);
    fail_after = -1;
    CHECK(sv_track_add_main_group_ref(track) == 0);
    reset();
    fail_after = 0;
    CHECK(!sv_mock_create_project(NULL) && !sv_is_ready());
    CHECK(outstanding == 0); /* documented replace-before-allocation policy */
    reset();
}

static void clock_tick(void) {
    reset();
    sv_project_t* project = sv_get_current_project();
    sv_track_t* track = sv_mock_create_track(NULL);
    CHECK(sv_project_add_track(project, track) == SV_OK);
    CHECK(sv_track_add_main_group_ref(track) == 0);
    sv_note_group_t* group = sv_track_get_main_group(track);
    CHECK(sv_note_group_add_note(group, sv_mock_create_note(60, 0, SV_BLICK_PER_QUARTER * 4, NULL, NULL)) == SV_OK);
    sv_playback_t* playback = sv_get_playback_control();
    CHECK(sv_playback_play(playback) == SV_OK);
    sv_mock_playback_tick(0.5);
    CHECK(sv_playback_get_playhead(playback) == 0.5);
    sv_mock_playback_tick(-1); sv_mock_playback_tick(NAN); sv_mock_playback_tick(INFINITY);
    CHECK(sv_playback_get_playhead(playback) == 0.5);
    sv_mock_playback_tick(3);
    CHECK(sv_playback_get_playhead(playback) == 2 && sv_playback_get_status(playback) == SV_PLAYBACK_STOPPED);
    sv_mock_playback_tick(1);
    CHECK(sv_playback_get_playhead(playback) == 2);
    reset();
}

int main(void) {
    factories(); rejection(); capacity_and_failure(); clock_tick();
    printf("Mock factory ownership/rejection/rollback/reset/clock: %d failures\n", failures);
    return failures != 0;
}
