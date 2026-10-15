/**
 * @file test_live.c
 * @brief Host In-Process Native SDK Test
 *
 * Validates the core native C SDK data structures, math operations,
 * pointer boundary checks, and memory representations.
 */

#include "../include/sv_sdk.h"
#include <stdio.h>
#include <math.h>
#include <assert.h>
#include <string.h>

int main(void) {
    printf("============================================================\n");
    printf("Synthesizer V Studio 2 Native C SDK Live Engine Test\n");
    printf("============================================================\n");

    /* 1. Initialization */
    sv_error_t err = sv_init();
    printf("[1] sv_init() -> %d (SV_OK = 0)\n", err);
    assert(err == SV_OK);

    /* 2. Musical theory and SSE math calculations */
    double fA4 = sv_pitch_to_freq(69.0);
    double pA4 = sv_freq_to_pitch(440.0);
    printf("[2] Math: A4 (pitch 69.0) -> %.2f Hz, 440.00 Hz -> pitch %.2f\n", fA4, pA4);
    assert(fabs(fA4 - 440.0) < 0.001);
    assert(fabs(pA4 - 69.0) < 0.001);

    /* 3. Native Note object memory representation */
    struct MockNote {
        void*   vtable;
        int64_t onset;       /* +0x08 */
        int64_t duration;    /* +0x10 */
        double  pitch;       /* +0x18 */
        void*   reserved;    /* +0x20 */
        const char* lyrics;  /* +0x28 */
        const char* phonemes;/* +0x30 */
    } mock_note;

    memset(&mock_note, 0, sizeof(mock_note));
    sv_note_t* n = (sv_note_t*)&mock_note;

    sv_note_set_pitch(n, 60.0); /* Middle C (C4) */
    sv_note_set_onset(n, 1470000);
    sv_note_set_duration(n, 705600);
    sv_note_set_lyrics(n, "Hello");
    sv_note_set_phonemes(n, "hh ax l ow");

    printf("[3] Native Note Model:\n");
    printf("    - Pitch:    %.1f (Expected: 60.0)\n", sv_note_get_pitch(n));
    printf("    - Onset:    %lld Blick\n", (long long)sv_note_get_onset(n));
    printf("    - Duration: %lld Blick\n", (long long)sv_note_get_duration(n));
    printf("    - Lyrics:   '%s'\n", sv_note_get_lyrics(n));
    printf("    - Phonemes: '%s'\n", sv_note_get_phonemes(n));

    assert(sv_note_get_pitch(n) == 60.0);
    assert(sv_note_get_onset(n) == 1470000);
    assert(sv_note_get_duration(n) == 705600);
    assert(strcmp(sv_note_get_lyrics(n), "Hello") == 0);
    assert(strcmp(sv_note_get_phonemes(n), "hh ax l ow") == 0);

    /* 4. Native NoteGroup structure representation */
    struct MockGroup {
        void* vtable;
        void* reserved1;
        const char* name;    /* +0x18 */
        void* reserved2;     /* +0x20 */
        void* vec_start;     /* +0x28 */
        void* vec_end;       /* +0x30 */
    } mock_group;

    memset(&mock_group, 0, sizeof(mock_group));
    sv_note_group_t* g = (sv_note_group_t*)&mock_group;
    sv_note_group_set_name(g, "Chorus Main");
    printf("[4] Native NoteGroup Model:\n");
    printf("    - Group Name: '%s'\n", sv_note_group_get_name(g));
    assert(strcmp(sv_note_group_get_name(g), "Chorus Main") == 0);

    /* 5. Defensive memory boundary and null-pointer checks */
    assert(sv_note_get_pitch(NULL) == 0.0);
    assert(sv_note_set_lyrics(NULL, "test") == SV_ERR_NULL_PTR);
    assert(sv_project_get_track(NULL, 0) == NULL);
    assert(sv_editor_set_current_track(NULL, NULL) == SV_ERR_NULL_PTR);
    printf("[5] Defensive Safety Guards: Passed null-pointer checks without fault.\n");

    /* 6. Voice database traversal test */
    sv_singer_info_t singers[5];
    int singer_count = sv_singers_scan_installed(singers, 5);
    printf("[6] Singers Pool Scan: Found %d singers in memory pool.\n", singer_count);

    printf("\n============================================================\n");
    printf("SUCCESS! Native Live Engine representation verified.\n");
    printf("============================================================\n");
    return 0;
}
