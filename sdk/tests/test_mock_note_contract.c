/* Offline Note contract, grounded in note-collection-setters-v1 raw file/C
 * matrix and static contracts. This does not verify a native ABI, pointer
 * deletion/reconstruction, host sessions, pending edits, or tied-key order. */
#include "sv_mock.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static sv_note_t* note(int pitch, int64_t onset, int64_t duration, const char* text) {
    sv_note_t* value = sv_note_create();
    assert(value && sv_note_is_detached(value));
    assert(sv_note_set_pitch(value, pitch) == SV_OK);
    assert(sv_note_set_onset(value, onset) == SV_OK);
    assert(sv_note_set_duration(value, duration) == SV_OK);
    assert(sv_note_set_lyrics(value, text) == SV_OK);
    assert(sv_note_set_phonemes(value, "hh ah") == SV_OK);
    return value;
}

static void order(sv_note_group_t* group, const int* pitches, int count) {
    assert(sv_note_group_get_num_notes(group) == count);
    for (int i = 0; i < count; ++i) {
        sv_note_t* value = sv_note_group_get_note(group, i);
        assert(value && !sv_note_is_detached(value));
        assert(sv_note_get_pitch(value) == pitches[i]);
    }
}

int main(void) {
    sv_mock_reset();
    sv_project_t* project = sv_get_current_project();
    sv_note_t* defaults = sv_note_create();
    assert(defaults && sv_note_get_pitch(defaults) == 60);
    assert(sv_note_get_onset(defaults) == 0 && sv_note_get_duration(defaults) == 0);
    assert(!strcmp(sv_note_get_lyrics(defaults), "") && !strcmp(sv_note_get_phonemes(defaults), ""));
    assert(sv_note_get_detune(defaults) == 0 && !strcmp(sv_note_get_language_override(defaults), ""));
    assert(sv_note_is_detached(defaults) && !sv_note_is_detached(NULL));
    assert(sv_note_set_pitch(defaults, 61.75) == SV_OK && sv_note_get_pitch(defaults) == 61);
    assert(sv_note_set_pitch(defaults, NAN) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_pitch(defaults, INFINITY) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_pitch((sv_note_t*)project, 60) == SV_ERR_INVALID_ARG);
    assert(sv_note_get_pitch((sv_note_t*)project) == 0);
    assert(!sv_note_is_detached((sv_note_t*)project));
    assert(!sv_project_undo(project)); /* Detached changes do not enter host history. */

    sv_note_group_t* group = sv_mock_create_group("contract");
    sv_note_group_t* other = sv_mock_create_group("other");
    /* Large signed differences exercise comparisons without subtract/overflow. */
    const int64_t late = INT64_C(9007199254740993);
    sv_note_t* a = note(60, late, 9, "late");
    sv_note_t* b = note(61, 17, 9, "long");
    sv_note_t* c = note(62, 17, 3, "short");
    sv_note_t* d = note(63, 23, 5, "middle");
    for (int i = 0; i < 4; ++i) {
        sv_note_t* values[] = {a, b, c, d};
        assert(sv_note_group_add_note(group, values[i]) == SV_OK);
    }
    const int original[] = {62, 61, 63, 60};
    order(group, original, 4);
    assert(sv_note_group_add_note(group, a) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_add_note(other, a) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_add_note(NULL, a) == SV_ERR_NULL_PTR);
    assert(sv_note_group_add_note(group, NULL) == SV_ERR_NULL_PTR);
    assert(sv_note_group_add_note((sv_note_group_t*)project, defaults) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_add_note(group, (sv_note_t*)project) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_remove_note(NULL, 0) == SV_ERR_NULL_PTR);
    assert(sv_note_group_remove_note((sv_note_group_t*)project, 0) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_remove_note(group, -1) == SV_ERR_INVALID_ARG);
    assert(sv_note_group_remove_note(group, 4) == SV_ERR_OUT_OF_RANGE);
    assert(sv_note_group_remove_note(group, INT_MAX) == SV_ERR_OUT_OF_RANGE);
    order(group, original, 4);

    for (int index = 0; index < 4; ++index) {
        assert(sv_note_group_remove_note(group, index) == SV_OK);
        int removed[3];
        for (int i = 0, j = 0; i < 4; ++i) if (i != index) removed[j++] = original[i];
        order(group, removed, 3);
        assert(sv_project_undo(project));
        order(group, original, 4);
        assert(sv_project_redo(project));
        order(group, removed, 3);
        assert(sv_project_undo(project));
        order(group, original, 4);
    }
    /* Reacquire after collection history, as required by the live contract. */
    sv_note_t* current = sv_note_group_get_note(group, 1);
    assert(sv_note_set_lyrics_in_group(current, other, "bad") == SV_ERR_INVALID_ARG);
    assert(sv_note_set_onset_in_group(current, other, 0) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_duration_in_group(current, other, 10) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_phonemes_in_group(current, other, "bad") == SV_ERR_INVALID_ARG);
    assert(sv_note_set_pitch_in_group(current, NULL, 72) == SV_ERR_NULL_PTR);
    assert(sv_note_set_duration_in_group(defaults, group, 5) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_lyrics_in_group(current, group, NULL) == SV_ERR_NULL_PTR);
    assert(sv_note_set_pitch_in_group(current, group, 72.75) == SV_OK);
    assert(sv_note_get_pitch(current) == 72);
    assert(sv_note_group_remove_note(group, 1) == SV_OK);
    assert(sv_project_undo(project));
    current = sv_note_group_get_note(group, 1);
    assert(sv_note_get_pitch(current) == 72);
    assert(sv_project_undo(project));
    assert(sv_note_get_pitch(sv_note_group_get_note(group, 1)) == 61);
    assert(sv_project_redo(project));
    assert(sv_note_get_pitch(sv_note_group_get_note(group, 1)) == 72);
    current = sv_note_group_get_note(group, 1);
    assert(sv_note_set_lyrics_in_group(current, group, "复核🎵") == SV_OK);
    assert(sv_note_set_phonemes_in_group(current, group, "t eh s t") == SV_OK);
    assert(sv_note_group_remove_note(group, 1) == SV_OK);
    assert(sv_project_undo(project));
    current = sv_note_group_get_note(group, 1);
    assert(!strcmp(sv_note_get_lyrics(current), "复核🎵"));
    assert(!strcmp(sv_note_get_phonemes(current), "t eh s t"));
    assert(sv_project_undo(project));
    assert(!strcmp(sv_note_get_phonemes(sv_note_group_get_note(group, 1)), "hh ah"));
    assert(sv_project_undo(project));
    assert(!strcmp(sv_note_get_lyrics(sv_note_group_get_note(group, 1)), "long"));

    /* Undo/replay add must use its original insertion position and snapshot. */
    sv_mock_reset(); project = sv_get_current_project();
    group = sv_mock_create_group("add history");
    a = note(60, 100, 3, "tail");
    b = note(61, 1, 3, "head");
    assert(sv_note_group_add_note(group, a) == SV_OK);
    assert(sv_note_group_add_note(group, b) == SV_OK);
    const int added[] = {61, 60}, tail[] = {60};
    order(group, added, 2);
    assert(sv_project_undo(project)); order(group, tail, 1);
    assert(sv_project_redo(project)); order(group, added, 2);
    assert(sv_project_undo(project)); order(group, tail, 1);
    assert(sv_project_undo(project)); order(group, NULL, 0);
    assert(!sv_project_undo(project));
    assert(sv_project_redo(project)); order(group, tail, 1);
    assert(sv_project_redo(project)); order(group, added, 2);

    /* Registry exhaustion is a bounded mock limit, never a native limit. */
    sv_mock_reset();
    int allocated = 0;
    while (allocated < 2048 && sv_note_create()) ++allocated;
    assert(allocated > 0 && allocated < 2048 && !sv_note_create());
    sv_mock_reset();
    assert(sv_note_create());
    sv_mock_reset();
    puts("Mock Note defaults/membership/signed sorting/bounds/actual parent/history: passed");
    return 0;
}
