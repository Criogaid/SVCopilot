/**
 * @file test_mock.c
 * @brief Standalone Offline Mock Pipeline Test
 *
 * Exercises the supported offline subset without the Synthesizer V host.
 * This runner is not a complete SDK feature or host ABI/parity verification.
 */

#include "../include/sv_sdk.h"
#include "../include/sv_mock.h"
#include <stdio.h>
#include <math.h>
#include <assert.h>
#include <string.h>

int main(void) {
    printf("============================================================\n");
    printf("Synthesizer V Studio 2 Standalone Offline Mock Test\n");
    printf("(100%% Independent of synthv-studio.exe host process)\n");
    printf("============================================================\n");

    /* 1. Initialize offline mock environment */
    sv_mock_reset();
    sv_project_t* proj = sv_get_current_project();
    assert(proj != NULL);
    printf("[1] Offline Mock Environment Initialized: Project '%s'\n", sv_project_get_file_name(proj));

    /* 2. In-memory track creation and attachment */
    sv_track_t* track = sv_mock_create_track("Lead Vocal AI");
    sv_project_add_track(proj, track);
    assert(sv_track_add_main_group_ref(track) >= 0);   /* content host for duration */
    assert(sv_project_get_track_count(proj) == 1);
    printf("[2] Added Track: '%s' (Total Tracks: %d)\n", sv_track_get_name(track), sv_project_get_track_count(proj));

    /* 3. In-memory NoteGroup and Note sequence creation (Do Re Mi) */
    sv_note_group_t* group = sv_track_get_main_group(track);
    sv_note_t* n1 = sv_mock_create_note(60.0, 0, SV_BLICK_PER_QUARTER, "Do", "d ow");
    sv_note_t* n2 = sv_mock_create_note(62.0, SV_BLICK_PER_QUARTER, SV_BLICK_PER_QUARTER, "Re", "r ey");
    sv_note_t* n3 = sv_mock_create_note(64.0, 2 * SV_BLICK_PER_QUARTER, SV_BLICK_PER_QUARTER, "Mi", "m iy");

    sv_note_group_add_note(group, n1);
    sv_note_group_add_note(group, n2);
    sv_note_group_add_note(group, n3);
    assert(sv_note_group_get_num_notes(group) == 3);
    printf("[3] Created NoteGroup '%s' with %d notes:\n", sv_note_group_get_name(group), sv_note_group_get_num_notes(group));
    for (int i = 0; i < 3; i++) {
        sv_note_t* n = sv_note_group_get_note(group, i);
        printf("    - Note %d: Pitch=%.1f, Onset=%lld, Duration=%lld, Lyrics='%s', Phonemes='%s'\n",
               i + 1, sv_note_get_pitch(n), (long long)sv_note_get_onset(n),
               (long long)sv_note_get_duration(n), sv_note_get_lyrics(n), sv_note_get_phonemes(n));
    }

    /* 4. Track solo, mute and DSP mixer parameters */
    sv_track_set_solo(track, true);
    sv_track_set_muted(track, false);
    assert(sv_track_is_solo(track) == true);
    assert(sv_track_is_muted(track) == false);

    sv_mixer_t* mixer = sv_track_get_mixer(track);
    sv_fx_params_v2_t complete_fx, unchanged_fx;
    memset(&complete_fx, 0x5a, sizeof(complete_fx));
    memcpy(&unchanged_fx, &complete_fx, sizeof(complete_fx));
    assert(sv_mixer_get_fx_params_v2(NULL, &complete_fx) == SV_ERR_NULL_PTR);
    assert(sv_mixer_get_fx_params_v2(mixer, NULL) == SV_ERR_NULL_PTR);
    assert(sv_mixer_get_fx_params_v2(mixer, &complete_fx) == SV_ERR_UNSUPPORTED);
    assert(!memcmp(&complete_fx, &unchanged_fx, sizeof(complete_fx)));
    sv_mixer_set_gain_db(mixer, -2.5);
    sv_mixer_set_pan(mixer, 0.15);
    assert(fabs(sv_mixer_get_gain_db(mixer) - (-2.5)) < 0.001);
    assert(fabs(sv_mixer_get_pan(mixer) - 0.15) < 0.001);

    sv_fx_params_t fx;
    sv_fx_params_init_defaults(&fx);
    fx.reverb.enabled = true;
    fx.reverb.mix = 0.35f;
    fx.compressor.enabled = true;
    fx.compressor.ratio = 4.5f;
    sv_mixer_set_fx_params(mixer, &fx);

    sv_fx_params_t read_fx;
    sv_mixer_get_fx_params(mixer, &read_fx);
    assert(read_fx.reverb.enabled == true);
    assert(fabs(read_fx.reverb.mix - 0.35f) < 0.001);
    assert(read_fx.compressor.enabled == true);
    printf("[4] Track Mixer & FX: Solo=%d, Gain=%.1f dB, Reverb Mix=%.2f, Comp Ratio=%.1f\n",
           sv_track_is_solo(track), sv_mixer_get_gain_db(mixer), read_fx.reverb.mix, read_fx.compressor.ratio);

    /* 5. TimeAxis tempo and meter simulation */
    sv_timeaxis_t* ta = sv_project_get_time_axis(proj);
    sv_timeaxis_add_tempo_mark(ta, 0, 128.0);
    sv_timeaxis_add_meter_mark(ta, 0, 3, 4);
    assert(sv_timeaxis_get_tempo_count(ta) == 1);   /* same blick replaces the mark */
    assert(sv_timeaxis_get_meter_count(ta) == 1);
    printf("[5] TimeAxis: Configured Tempos (%d marks), Meters (%d marks)\n",
           sv_timeaxis_get_tempo_count(ta), sv_timeaxis_get_meter_count(ta));

    /* 6. Virtual transport state machine and clock advancement */
    sv_playback_t* pb = sv_get_playback_control();
    assert(sv_playback_get_status(pb) == SV_PLAYBACK_STOPPED);
    sv_playback_play(pb);
    assert(sv_playback_get_status(pb) == SV_PLAYBACK_PLAYING);

    sv_mock_playback_tick(1.25);
    double cur_head = sv_playback_get_playhead(pb);
    printf("[6] Virtual Playback Engine: Status=PLAYING, Ticked 1.25s -> Playhead = %.2f s\n", cur_head);
    assert(fabs(cur_head - 1.25) < 0.001);

    sv_playback_pause(pb);
    assert(sv_playback_get_status(pb) == SV_PLAYBACK_STOPPED);   /* official pause -> stopped */
    assert(sv_playback_seek(pb, -1.0) == SV_ERR_INVALID_ARG);
    assert(sv_playback_seek(pb, NAN) == SV_ERR_INVALID_ARG);
    assert(sv_playback_seek(pb, INFINITY) == SV_ERR_INVALID_ARG);
    assert(sv_playback_seek(pb, -INFINITY) == SV_ERR_INVALID_ARG);
    assert(sv_playback_get_playhead(pb) == cur_head);
    assert(sv_playback_seek(pb, 4.25) == SV_OK);
    assert(sv_playback_get_playhead(pb) == 4.25);

    /* 7. Musical Blick unit conversions */
    int64_t blick_1s = sv_seconds_to_blick(1.0, 120.0);
    double sec_back = sv_blick_to_seconds(blick_1s, 120.0);
    printf("[7] Blick Unit Conversions: 1.0s @ 120BPM = %lld Blick (Roundtrip: %.3fs)\n",
           (long long)blick_1s, sec_back);
    assert(fabs(sec_back - 1.0) < 0.0001);

    /* 8. Continuous acoustic F0 trajectory sampling simulation */
    sv_f0_sample_t f0_samples[16];
    size_t sample_count = 0;
    assert(sv_acoustics_sample_f0(proj, sv_track_get_group_ref(track, 0), 0, 705600, 70560, f0_samples, 16, &sample_count) == SV_OK);
    assert(sample_count == 11);
    printf("[8] Acoustics Simulation: Sampled %u F0 points in [0, 705600] Blick:\n", (unsigned int)sample_count);
    for (size_t i = 0; i < sample_count && i < 3; i++) {
        printf("    - Point %u: Blick=%lld, Pitch=%.2f, HasVoice=%d\n",
               (unsigned int)i, (long long)f0_samples[i].blick, (double)f0_samples[i].pitch, (int)f0_samples[i].hasVoice);
    }
    assert(sample_count > 0);

    /* 9. History and Undo record management */
    sv_error_t undo_err = sv_project_new_undo_record(proj);
    assert(undo_err == SV_OK);
    printf("[9] Undo Manager: Pushed undo record successfully.\n");

    /* 10. Script session lifecycle (host parity) */
    assert(!sv_session_is_active());
    assert(sv_session_begin() == SV_OK);
    assert(sv_session_is_active());
    assert(sv_session_begin() == SV_OK);          /* nested begin keeps bracket */
    assert(sv_session_finish() == SV_OK);
    assert(!sv_session_is_active());
    assert(sv_session_finish() == SV_ERR_NOT_INITIALIZED); /* finish outside bracket */
    assert(sv_session_commit_count() == 1);
    printf("[10] Script Session: begin/finish bracket verified (commits=%d).\n",
           sv_session_commit_count());

    /* 11. Live-parity validation gates (must mirror sv_live exactly) */
    sv_note_t* vn = sv_note_create();
    assert(sv_note_set_pitch(vn, -5.0) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_pitch(vn, 130.0) == SV_ERR_INVALID_ARG);
    assert(sv_note_set_pitch(vn, 65.0) == SV_OK);
    assert(sv_note_set_onset(vn, -1) == SV_OK);
    assert(sv_note_get_onset(vn) == -1); /* signed group-local time, no clamp */
    sv_mixer_t* mx = sv_track_get_mixer(sv_project_get_track(sv_get_current_project(), 0));
    assert(sv_mixer_set_pan(mx, 1.5) == SV_ERR_INVALID_ARG);
    assert(sv_mixer_set_pan(mx, -0.25) == SV_OK);
    assert(sv_track_add_main_group_ref(track) >= 0);   /* track needs a main ref for voice */
    sv_track_t* vt = sv_project_get_track(sv_get_current_project(), 0);
    sv_voice_info_t vi;
    assert(sv_track_get_voice(vt, &vi) == SV_OK);
    sv_voice_info_t bad = vi; bad.numSingers = 99;
    assert(sv_track_set_voice(vt, &bad) == SV_ERR_INVALID_ARG);
    sv_voice_info_t keep = vi; keep.vdbUri[0] = '\0'; keep.tension = 0.5f;
    assert(sv_track_set_voice(vt, &keep) == SV_OK);
    sv_voice_info_t after; assert(sv_track_get_voice(vt, &after) == SV_OK);
    assert(after.vdbUri[0] != '\0');            /* empty uri kept current singer */
    assert(after.tension == 0.5f);
    printf("[11] Live-parity validation gates verified.\n");

    /* 12. Real undo/redo roundtrip (inverse-op stack) */
    sv_note_t* un = sv_mock_create_note(60.0, 0, 705600, "Do", "d ow");
    sv_note_group_t* ug = sv_mock_create_group("UndoGroup");
    assert(sv_note_group_add_note(ug, un) == SV_OK);
    assert(sv_note_group_get_num_notes(ug) == 1);
    assert(sv_note_set_pitch(un, 72.0) == SV_OK);
    assert(sv_note_get_pitch(un) == 72.0);
    assert(sv_project_undo(proj) == true);
    assert(sv_note_get_pitch(un) == 60.0);          /* undo restored the old pitch */
    assert(sv_project_redo(proj) == true);
    assert(sv_note_get_pitch(un) == 72.0);          /* redo replayed the new pitch */
    assert(sv_project_undo(proj) == true);          /* back to 60 */
    assert(sv_note_group_remove_note(ug, 0) == SV_OK);
    assert(sv_note_group_get_num_notes(ug) == 0);
    assert(sv_project_undo(proj) == true);          /* undo restores the removed note */
    assert(sv_note_group_get_num_notes(ug) == 1);
    assert(sv_note_get_pitch(sv_note_group_get_note(ug, 0)) == 60.0);   /* values survive the cycle */
    printf("[12] Real undo/redo roundtrip verified.\n");

    /* Public curve read errors preserve the caller's output on failure. */
    sv_automation_t* curve = sv_mock_create_automation("pitchDelta");
    sv_auto_point_t point = {-17, 0.125};
    assert(sv_automation_get_points_count(curve) == 0);
    assert(sv_automation_get_point(curve, 0, &point) == SV_ERR_OUT_OF_RANGE);
    assert(point.blick == -17 && point.value == 0.125);
    assert(sv_automation_add_point(curve, 705600000, -0.25) == SV_OK);
    assert(sv_automation_get_point(curve, 0, &point) == SV_OK);
    assert(point.blick == 705600000 && point.value == -0.25);
    assert(sv_automation_get_point(curve, -1, &point) == SV_ERR_INVALID_ARG);
    assert(sv_automation_get_point(curve, 1, &point) == SV_ERR_OUT_OF_RANGE);
    assert(point.blick == 705600000 && point.value == -0.25);

    /* Machine inventory is an explicitly simulated catalogue in this backend. */
    sv_singer_info_t installed[5], untouched[5];
    memset(installed, 0xA5, sizeof(installed));
    memcpy(untouched, installed, sizeof(installed));
    assert(sv_singers_get_installed_count() == 4);
    assert(sv_singers_scan_installed(NULL, 4) == SV_ERR_NULL_PTR);
    assert(sv_singers_scan_installed(installed, 0) == SV_ERR_INVALID_ARG);
    assert(sv_singers_scan_installed(installed, 3) == SV_ERR_OUT_OF_RANGE);
    assert(!memcmp(installed, untouched, sizeof(installed)));
    assert(sv_singers_scan_installed(installed, 5) == 4);
    assert(installed[0].name[0]);
    assert(!memcmp(&installed[4], &untouched[4], sizeof(installed[4])));

    printf("\n============================================================\n");
    printf("Offline mock scenarios passed; native behavior requires live evidence.\n");
    printf("Coverage is limited to the supported mock subset.\n");
    printf("============================================================\n");
    return 0;
}
