/* Layer 3 - public API: validation & orchestration
 * (object access: sv_access.c | host cores: sv_cores.c | RPC: sv_rpc_legacy.c) */
#include "sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include "sv_thunk_tables.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <limits.h>
#include <float.h>
#include "../../core/sv_project_singers.h"
#include "../../core/sv_f0_contract.h"

/* ============================================================================
 * Automation Curve Implementation
 * ============================================================================ */
/* Read getters live in sv_automation.c. The former direct String/vector
 * interpretation was disproved by the official getType/getAllPoints bodies. */

sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve) return SV_ERR_NULL_PTR;
    if (!isfinite(value)) return SV_ERR_INVALID_ARG;
    /* RV automation-setters-v1: typed GUI/parent/overlay checks, owned
     * official definition range preflight, shared session/history owner.
     * LIVE live-v1/sdk-replay-v1 includes new/upsert/float/no-op,negative
     * and>2^53 keys,3 curve types/endpoints/refusals/history. No arbitrary
     * pending/stale/foreign/detached or all native domains are inferred. */
    SvThunkVar values[2] = {{SV_THUNK_TAG_INT64, (uintptr_t)blick}, {0,0}};
    sv_thunk_var_double(&values[1], value, 0);
    return host_set_values(auto_curve, "Automation.add", SV_TD_AUTOMATION, values, 2);
}

sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    /* RV LIVE same batch: first/middle/last sorted index,negative/at-count/
     * INT_MAX refusals and undo/redo/undo. Official remove takes blick. */
    return host_remove_automation_point(auto_curve, index);
}

/* ============================================================================
 * TimeAxis Implementation
 * ============================================================================ */
/* Project->TimeAxis navigation is owned by sv_access.c with GUI/type checks. */

/* Count/entry snapshots belong to sv_access.c's complete GUI/type boundary. */
sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (!isfinite(bpm) || bpm <= 0.0) return SV_ERR_INVALID_ARG;
    /* Official thunk 0x140ba22d0 builds a 24-byte {blick, bpm, seconds}
     * descriptor; the old direct core call passed only 16 bytes (core
     * read 8 bytes past it). RV STATIC timeaxis-crud-v1: the BODY owns undo,
     * but duplicate keys are not an upsert; see layout evidence/limitations.
     * Model readability/RTTI checks run in the shared GUI setter owner.
     * LIVE live-v2/extension-v1 matches independent time math/C/official;
     * includes negative index0/duplicate/history; no last-mark proof. */
    SvThunkVar args[2] = {{SV_THUNK_TAG_INT64, (uintptr_t)blick}, {0, 0}};
    sv_thunk_var_double(&args[1], bpm, 0);
    return host_set_values(timeaxis, "TimeAxis.addTempoMark", SV_TD_TIMEAXIS, args, 2);
}

sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    /* Official core 0x140C07380 returns "a mark existed"; like the script
     * API, removing an absent blick stays a successful no-op.
     * RV LIVE timeaxis-crud-v1: existing/origin(with others)/absent, BOOL
     * true/false and full-list undo/redo; negative absent key supported. */
    SvThunkVar arg = {SV_THUNK_TAG_INT64, (uintptr_t)blick};
    return host_set_values(timeaxis, "TimeAxis.removeTempoMark", SV_TD_TIMEAXIS, &arg, 1);
}

sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int measure, int num, int den) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (measure < 0 || num <= 0 || den <= 0) return SV_ERR_INVALID_ARG;
    /* RV STATIC build131585 timeaxis-crud-v1/static-v1: BODY converts three
     * int32 values (measure, numerator, denominator), not a blick position.
     * Descriptor+Ch padding is not a proved flags field. Duplicate-key and
     * index0 branches are documented beside the layout BODY address.
     * LIVE timeaxis-crud-v1 two runs: sorted/mixed3/4,5/8,7/8,17/3, duplicate
     * no-op and origin reinsert3/4/index0/update/history all match oracle. */
    SvThunkVar args[3];
    args[0].tag = SV_THUNK_TAG_NUMBER; args[0].value = (uintptr_t)(uint32_t)measure;
    args[1].tag = SV_THUNK_TAG_NUMBER; args[1].value = (uintptr_t)(uint32_t)num;
    args[2].tag = SV_THUNK_TAG_NUMBER; args[2].value = (uintptr_t)(uint32_t)den;
    return host_set_values(timeaxis, "TimeAxis.addMeasureMark", SV_TD_TIMEAXIS, args, 3);
}

sv_error_t sv_timeaxis_remove_meter_mark(sv_timeaxis_t* timeaxis, int measure) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (measure < 0) return SV_ERR_INVALID_ARG;
    /* Boolean result: True when a mark existed; absence stays a no-op like
     * removeTempoMark. RV LIVE timeaxis-crud-v1: actual C export, existing,
     * absent and origin(with others), cold/explicit session and history.
     * Last-mark removal and stale/detached TimeAxis remain unverified. */
    SvThunkVar arg = {SV_THUNK_TAG_NUMBER, (uintptr_t)(uint32_t)measure};
    return host_set_values(timeaxis, "TimeAxis.removeMeasureMark", SV_TD_TIMEAXIS, &arg, 1);
}

/* ============================================================================
 * MainEditorView Implementation
 * ============================================================================ */
/* Editor selection ABI: selection-controller-v1 registration/navigation-static.
 * Run validation, membership and official invocation synchronously on GUI.
 * View navigation uses the host's notification/focus behavior; no invented
 * model undo boundary, dirty write or session finish. Native navigation may
 * finalize pre-existing edits; that state is outside this batch's live scope.
 * LIVE live-v2:59 actual C calls/11 tracks/42refs, distinct native wrapper
 * inputs and GUI50972 events, file/official target UUID+offset, two cold
 * setups and sixNULL/wrong-type rejections. Instrumental activation can be
 * ignored, and its group request focuses current vocal main. Preserve these
 * official limits. Detached/stale membership remains isolated-only coverage. */
typedef struct {
    sv_editor_t* editor;
    void* target;
    bool group;
    sv_error_t status;
} EditorSelection;

static void* editor_selection_typed(void* raw, uintptr_t type, size_t span) {
    if (!sv_is_host_object(raw, sizeof(uintptr_t))) return NULL;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(raw, 0,
        (void*)SV_TD_NESTED_OBJECT, (void*)type, 0);
    return typed && sv_memory_readable(typed, span) ? typed : NULL;
}

static void editor_selection_main(void* parameter) {
    EditorSelection* call = (EditorSelection*)parameter;
    void* editor = call->editor ? call->editor : sv_get_main_editor();
    if (!editor) { call->status = SV_ERR_NOT_READY; return; }
    editor = editor_selection_typed(editor, SV_TD_MAIN_EDITOR, SV_EDITOR_ACCESS_BYTES);
    void* target = editor_selection_typed(call->target,
        call->group ? SV_TD_GROUP_REF : SV_TD_TRACK,
        call->group ? SV_REF_ACCESS_BYTES : SV_TRACK_ACCESS_BYTES);
    if (!editor || !target) { call->status = SV_ERR_INVALID_ARG; return; }
    sv_project_t* project = sv_get_current_project();
    if (!project) { call->status = SV_ERR_NOT_READY; return; }
    bool member = false;
    const int tracks = sv_project_get_track_count(project);
    for (int ti = 0; ti < tracks && !member; ti++) {
        sv_track_t* track = sv_project_get_track(project, ti);
        if (!track) { call->status = SV_ERR_NOT_READY; return; }
        if (!call->group) member = target == track;
        else {
            const int groups = sv_track_get_num_groups(track);
            for (int ri = 0; ri < groups && !member; ri++)
                member = target == sv_track_get_group_ref(track, ri);
        }
    }
    if (!member) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    const char* method = call->group ? "MainEditorView.setCurrentGroup" : "MainEditorView.setCurrentTrack";
    const SvThunkTableEntry* entry = NULL;
    for (int i = 0; i < sv_thunk_table_count; i++)
        if (!strcmp(sv_thunk_tables[i].name, method)) { entry = &sv_thunk_tables[i]; break; }
    if (!sv_thunk_arity_is_exact(entry, 1)) { call->status = SV_ERR_UNSUPPORTED; return; }
    if (!sv_session_env()) {
        call->status = sv_session_begin();
        if (call->status != SV_OK) return;
    }
    call->status = sv_session_wire();
    if (call->status != SV_OK) return;
    call->status = sv_thunk_invoke_object_setter((void*)entry->table, editor, target);
}

static sv_error_t editor_selection(sv_editor_t* editor, void* target, bool group) {
    if (!target) return SV_ERR_NULL_PTR;
    EditorSelection call = {editor, target, group, SV_ERR_NOT_READY};
    return sv_run_on_main_thread(editor_selection_main, &call) ? call.status : SV_ERR_NOT_READY;
}

sv_error_t sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track) {
    return editor_selection(editor, track, false);
}

sv_error_t sv_editor_set_current_group(sv_editor_t* editor, sv_group_ref_t* group_ref) {
    return editor_selection(editor, group_ref, true);
}
/* End Editor selection ABI. */

/* ============================================================================
 * TrackMixer & DSP Control Implementation
 * ============================================================================ */
sv_error_t sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db) {
    /* RV STATIC mixer-setters-v1: official arity1/VOID, owned snapshot/history.
     * Shared GUI owner checks adjusted Mixer span/pending+C8 before session.
     * Finite SDK rejection is intentional. INDIRECT LIVE live-v1/live-replay-v1
     * adds actual C endpoints/fractions/equal/history/session/FX preservation;
     * real pending/stale/foreign/atomic/audio remain outside that matrix. */
    if (!mixer) return SV_ERR_NULL_PTR;
    if (!isfinite(gain_db) || gain_db < -24.0 || gain_db > 24.0) return SV_ERR_INVALID_ARG;
    SvThunkVar value; sv_thunk_var_double(&value, gain_db, 0);
    return host_set_values(mixer, "TrackMixer.setGainDecibel", SV_TD_MIXER, &value, 1);
}

sv_error_t sv_mixer_set_pan(sv_mixer_t* mixer, double pan) {
    /* Same STATIC/GUI owner and INDIRECT LIVE scope as gain, including
     * +/-1 endpoints, fractions, equal history and preserved nonzero FX. */
    if (!mixer) return SV_ERR_NULL_PTR;
    if (pan < -1.0 || pan > 1.0 || isnan(pan)) return SV_ERR_INVALID_ARG;
    SvThunkVar value; sv_thunk_var_double(&value, pan, 0);
    return host_set_values(mixer, "TrackMixer.setPan", SV_TD_MIXER, &value, 1);
}

void sv_fx_params_init_defaults(sv_fx_params_t* params) {
    if (!params) return;
    memset(params, 0, sizeof(sv_fx_params_t));
    params->room.enabled = false;
    params->room.size = 0.5f;
    params->eq.enabled = false;
    params->eq.freq = 1000.0f;
    params->compressor.enabled = false;
    params->compressor.threshold = -12.0f;
    params->compressor.ratio = 4.0f;
    params->compressor.attack = 20.0f;
    params->compressor.release = 200.0f;
    params->reverb.enabled = false;
    params->reverb.preDelay = 10.0f;
    params->reverb.decay = 1.5f;
    params->reverb.damping = 0.5f;
    params->reverb.mix = 0.2f;
}

sv_error_t sv_mixer_get_fx_params(sv_mixer_t* mixer, sv_fx_params_t* out_params) {
    if (!mixer || !out_params || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    memset(out_params, 0, sizeof(*out_params));
    /* RV build131585 structured-reads-v1/bridge-live-v1 verifies11 complete
     * official FX dictionaries, not this public C struct. sv_fx_params_t
     * cannot express the EQ filter array/q or reverb type. Keep this API
     * unsupported rather than report a lossy projection as full support.
     * Former direct DSP offsets were unverified. */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params) {
    if (!mixer || !in_params || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    /* PARTIAL STATIC build131585 fx-setters-v1/static-replay-v2: BA42A0 is
     * an official one-DynamicObject BODY, not a (Mixer*,legacy C struct*) ABI.
     * Legacy fields cannot represent full native FX schema. Subsequent
     * tree-setter-live-v2/tree-setter-replay-v1 verifies6 restricted native
     * full/sparse/empty closure calls and18 C history steps, not a legacy
     * struct mapping. Actual legacy call returns-6 without model/history
     * effects. Keep UNSUPPORTED; no guessed translation or DSP writes. */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * PlaybackControl Implementation
 * ============================================================================ */
/* Playback read ABI: typed GUI snapshots, no session or transport mutation. */
/* RV STATIC playback-v1/static-v1 + static-replay-v3. Receiver checks,
 * adjustment, dependency inspection and native head call share one GUI
 * owner. read-boundaries-before-v1 retains old50 failures; v3 passes11
 * original-byte child cases. LIVE build131585 read-live-v2/read-live-replay-v1:
 * ordinary/explicit/cold worker+GUI C reads, raw state4/cached+68h zero and
 * rate48000 agree with official getters; explicit session/no-env preserved.
 * No new playing/looping, pending/stale/audio-lifetime or control proof. */
typedef enum { PLAYBACK_READ_STATUS, PLAYBACK_READ_HEAD } PlaybackReadOperation;
typedef struct {
    void* playback;
    PlaybackReadOperation operation;
    sv_playback_status_t status;
    double playhead;
} PlaybackRead;

static void playback_read_main(void* parameter) {
    PlaybackRead* read = parameter;
    if (!sv_is_host_object(read->playback, sizeof(uintptr_t))) return;
    void* playback = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(read->playback, 0,
                     (const void*)SV_TD_NESTED_OBJECT, (const void*)SV_TD_PLAYBACK, 0);
    const size_t span = read->operation == PLAYBACK_READ_STATUS ? SV_PLAYBACK_ACCESS_BYTES : SV_PLAYBACK_HEAD_ACCESS_BYTES;
    if (!playback || !sv_memory_readable(playback, span)) return;
    if (read->operation == PLAYBACK_READ_STATUS) {
        const int32_t raw = *(const int32_t*)((const char*)playback + SV_PLAYBACK_FIELD_STATUS);
        read->status = raw == SV_PLAYBACK_STATE_PLAYING ? SV_PLAYBACK_PLAYING :
                       raw == SV_PLAYBACK_STATE_LOOPING ? SV_PLAYBACK_LOOPING : SV_PLAYBACK_STOPPED;
    } else if (sv_playback_head_dependencies_readable(playback)) {
        // Keep the host's actual branch/math behavior, including rate values;
        // the guard admits memory/code, it does not clamp native numbers.
        read->playhead = ((SvHostPlaybackHeadFn)SV_VA_PLAYBACK_HEAD_NATIVE)(playback);
    }
}

sv_playback_status_t sv_playback_get_status(sv_playback_t* playback) {
    if (!playback) return SV_PLAYBACK_STOPPED;
    PlaybackRead read = {.playback = playback, .operation = PLAYBACK_READ_STATUS, .status = SV_PLAYBACK_STOPPED};
    return sv_run_on_main_thread(playback_read_main, &read) ? read.status : SV_PLAYBACK_STOPPED;
}

double sv_playback_get_playhead(sv_playback_t* playback) {
    if (!playback) return 0.0;
    PlaybackRead read = {.playback = playback, .operation = PLAYBACK_READ_HEAD};
    return sv_run_on_main_thread(playback_read_main, &read) ? read.playhead : 0.0;
}

/* Playback control ABI: caller admits NULL only; typed GUI ownership and
 * branch dependencies are in sv_scalar_setters.cpp. STATIC build131585
 * playBody/pauseBody call the native cores directly after type resolution.
 * control-boundaries-after-v8:479 isolated assertions/three real-byte no-ops.
 * SCOPED LIVE control-live-v1/control-live-replay-v1:11 actual C controls,
 *4 refusals/3 no-ops/4 changes, new/reused wrapper, advancing head, explicit
 * session and seeded Note undo/redo retained; full captured model restored.
 * head-bracket-live-v1/replay adds2 changes and8 active counter intervals.
 * loop/pauseBehavior1, audio waveform and every callback remain unverified.
 * Before-v2's nine and after-v7's two failed assertions are preserved. */
sv_error_t sv_playback_play(sv_playback_t* playback) {
    return host_playback_control(playback, true);
}

sv_error_t sv_playback_pause(sv_playback_t* playback) {
    return host_playback_control(playback, false);
}

/* RV STATIC build131585 playback-v1/static-v1/seekBody + static-replay-v2:
 * official arity1/VOID BODY converts through Var slot20h, MAXSD with0,
 * sample-position int64 conversion and a40B typed notification descriptor
 * (word+20h=0100h; byte+21h is a flag, not proof of opcode256).
 * seek-boundaries-before-v1 retains17 isolated failures (legacy +Inf,
 * caller inspection, adjusted span/dependencies and generic undo boundary).
 * Repair uses the shared typed GUI owner/official closure, admits finite
 * nonnegative seconds representable in native int64 samples, and skips the
 * model undo boundary. SCOPED LIVE seek-live-v2/replay-v1:16 actual exported
 * seeks(6 changed/2 equal/8 rejected), exact caches/four sample counters,
 * explicit/cold session ownership, nextTransaction0/history retention and
 * Note undo/redo/undo/reopen restoration pass. Paused fixture only;
 * actual notification callback entry/exit and painting remain unobserved.
 * RV SCOPED LIVE notification-seek-live-v1/replay-v1 additionally verifies
 * file-derived doc blick/time-display consumer state across5 C seeks, before
 * explicit finish as well; complete captured model/history/UI cache restored. */
sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    if (!playback) return SV_ERR_NULL_PTR;
    if (!isfinite(seconds) || seconds < 0.0) return SV_ERR_INVALID_ARG;
    SvThunkVar arg = {SV_THUNK_TAG_DOUBLE, 0};
    memcpy(&arg.value, &seconds, sizeof(seconds));
    return host_set_values(playback, "PlaybackControl.seek", SV_TD_PLAYBACK, &arg, 1);
}

/* ============================================================================
 * Acoustic Trajectory Sampling Implementation
 * ============================================================================ */
typedef struct {
    sv_project_t* project;
    sv_group_ref_t* reference;
    int64_t begin;
    int32_t step, count;
    sv_f0_sample_t* samples;
    sv_error_t status;
} F0Read;

static void f0_read_main(void* parameter) {
    F0Read* call = (F0Read*)parameter;
    void* project = editor_selection_typed(call->project, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
    void* reference = editor_selection_typed(call->reference, SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES);
    if (!project || !reference) { call->status = SV_ERR_INVALID_ARG; return; }
    sv_project_t* current = sv_get_current_project();
    if (!current) { call->status = SV_ERR_NOT_READY; return; }
    if (project != current) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    bool member = false;
    const int tracks = sv_project_get_track_count(current);
    for (int ti = 0; ti < tracks && !member; ++ti) {
        sv_track_t* track = sv_project_get_track(current, ti);
        if (!track) { call->status = SV_ERR_NOT_READY; return; }
        const int groups = sv_track_get_num_groups(track);
        for (int ri = 0; ri < groups && !member; ++ri)
            member = reference == sv_track_get_group_ref(track, ri);
    }
    if (!member) { call->status = SV_ERR_OUT_OF_PROJECT; return; }
    const SvThunkTableEntry* entry = NULL;
    for (int i = 0; i < sv_thunk_table_count; ++i)
        if (!strcmp(sv_thunk_tables[i].name, "SV.getComputedPitchForGroup")) { entry = &sv_thunk_tables[i]; break; }
    if (!sv_thunk_arity_is_exact(entry, 4)) { call->status = SV_ERR_UNSUPPORTED; return; }
    if (!sv_session_env()) {
        call->status = sv_session_begin();
        if (call->status != SV_OK) return;
    }
    call->status = sv_session_wire();
    if (call->status != SV_OK) return;
    void* wrapper = sv_thunk_env_sv_wrapper();
    if (!wrapper) { call->status = SV_ERR_NOT_READY; return; }
    SvThunkVar self = {SV_THUNK_TAG_OBJECT, (uintptr_t)wrapper};
    SvThunkVar args[4] = {{0}, {SV_THUNK_TAG_INT64, (uintptr_t)call->begin},
                         {SV_THUNK_TAG_INT64, (uintptr_t)(int64_t)call->step},
                         {SV_THUNK_TAG_NUMBER, (uintptr_t)(uint32_t)call->count}};
    call->status = sv_thunk_wrap_object(&args[0], reference);
    if (call->status != SV_OK) return;
    SvThunkVar result = {0};
    call->status = sv_thunk_invoke((void*)entry->table, &self, args, 4, &result);
    if (call->status == SV_OK) {
        const SvThunkVar* values;
        int count;
        call->status = SV_ERR_INTERNAL;
        if (sv_thunk_array_view(&result, &values, &count)) {
            if (count == 0) call->status = SV_ERR_NOT_READY;
            else if (count == call->count) {
                call->status = SV_OK;
                for (int i = 0; i < count; ++i) {
                    sv_f0_sample_t* sample = &call->samples[i];
                    sample->blick = call->begin + (int64_t)i * call->step;
                    sample->hasVoice = values[i].tag == SV_THUNK_TAG_DOUBLE;
                    if (sample->hasVoice) {
                        double pitch;
                        memcpy(&pitch, &values[i].value, sizeof(pitch));
                        if (!isfinite(pitch) || fabs(pitch) > FLT_MAX) { call->status = SV_ERR_INTERNAL; break; }
                        sample->pitch = (float)pitch;
                    } else if (values[i].tag != SV_THUNK_TAG_VOID) {
                        call->status = SV_ERR_INTERNAL; break;
                    }
                }
            }
        }
    }
    const sv_error_t cleanup = sv_thunk_native_release(&result);
    if (call->status == SV_OK) call->status = cleanup;
    // Read-only environment caching matches the other SDK readers. No finish,
    // undo boundary, synthesis request or invented fallback Note pitch.
}

sv_error_t sv_acoustics_sample_f0(
    sv_project_t*   project,
    sv_group_ref_t* group_ref,
    int64_t         blick_begin,
    int64_t         blick_end,
    int32_t         step_blick,
    sv_f0_sample_t* out_samples,
    size_t          max_samples,
    size_t*         out_count
) {
    if (!project || !group_ref || !out_samples || !out_count) return SV_ERR_NULL_PTR;
    size_t count;
    sv_error_t status = sv_f0_sample_count(blick_begin, blick_end, step_blick, max_samples, &count);
    if (status != SV_OK) return status;
    if (!count) { *out_count = 0; return SV_OK; }
    sv_f0_sample_t* samples = (sv_f0_sample_t*)calloc(count, sizeof(*samples));
    if (!samples) return SV_ERR_INTERNAL;
    F0Read call = {project, group_ref, blick_begin, step_blick, (int32_t)count, samples, SV_ERR_NOT_READY};
    const bool dispatched = sv_run_on_main_thread(f0_read_main, &call);
    if (dispatched && call.status == SV_OK) {
        memcpy(out_samples, samples, count * sizeof(*samples));
        *out_count = count;
    }
    free(samples);
    return dispatched ? call.status : SV_ERR_NOT_READY;
}

/* ============================================================================
 * Mathematical Calculations and Unit Conversions
 * ============================================================================ */
double sv_pitch_to_freq(double pitch) {
    /* host thunk 0x140b892d0 is CallContext-style (not double(double)); its pure core
     * sub_140A33F10 returns 2^((p-69)/12), identical to this formula. */
    return 440.0 * pow(2.0, (pitch - 69.0) / 12.0);
}

double sv_freq_to_pitch(double freq) {
    if (freq <= 0.0) return 0.0;
    return 69.0 + 12.0 * (log(freq / 440.0) / 0.6931471805599453);
}

int64_t sv_seconds_to_blick(double seconds, double bpm) {
    if (bpm <= 0.0) bpm = 120.0;
    return (int64_t)(seconds * (bpm / 60.0) * (double)SV_BLICK_PER_QUARTER);
}

double sv_blick_to_seconds(int64_t blick, double bpm) {
    if (bpm <= 0.0) bpm = 120.0;
    return (double)blick / ((double)SV_BLICK_PER_QUARTER * (bpm / 60.0));
}

int64_t sv_quarter_to_blick(double quarters) {
    return (int64_t)(quarters * (double)SV_BLICK_PER_QUARTER);
}

double sv_blick_to_quarter(int64_t blick) {
    return (double)blick / (double)SV_BLICK_PER_QUARTER;
}

int64_t sv_blick_round_div(int64_t val, int64_t unit) {
    if (unit <= 0) return val;
    return ((val + unit / 2) / unit) * unit;
}

/* ============================================================================
 * Voice Database Enumeration (project-referenced bindings)
 *
 * The resolver chain echoes the descriptors STORED IN THE PROJECT FILE; a
 * project can reference voicebanks that are not installed on this machine
 * (user-corrected 2026-10-18 - a binding is NOT installation proof). The
 * installed/activated inventory needs separate host-state evidence. STATIC
 * voice-inventory-v1: D7CA30 returns selected/current Ref pointers, NOT DB
 * objects;7069B0's manager also holds record fallbacks, not just installed
 * versions. This API reports project bindings deduplicated by name only.
 * RV project-singers-v1: collect ALL main/extra Ref descriptors in one GUI
 * callback through the verified SDK navigation/owned descriptor reader.
 * First occurrence of each exact name wins. No fixed16/8 limits or substring
 * validity. Errors and insufficient capacity preserve caller output.
 * Project bindings do not establish machine-wide validity or installation.
 * LIVE build131585 fixed-live-v2/fixed-replay-v3: 11 Tracks/42 effective
 * descriptors/five names vs saved fixture; worker==GUI, 1/8/16/64 capacities,
 * NULL/zero/negative rejection, exact/decorated membership and raw480B records.
 * Count>16, distinct extra-only names and allocation/getter errors are isolated
 * core tests only; arbitrary stale/foreign/pending topology remains unproved.
 * ============================================================================ */
typedef struct { SvProjectSingers snapshot;sv_error_t status; } ProjectSingersRead;
static void project_singers_main(void* parameter) {
    ProjectSingersRead* call=parameter;
    call->status=sv_project_singers_snapshot(sv_get_current_project(),&call->snapshot);
}
static sv_error_t project_singers_snapshot(ProjectSingersRead* call) {
    *call=(ProjectSingersRead){.status=SV_ERR_NOT_READY};
    if(!sv_run_on_main_thread(project_singers_main,call)){free(call->snapshot.items);return SV_ERR_NOT_READY;}
    return call->status;
}
int sv_singers_get_project_count(void) {
    ProjectSingersRead call;sv_error_t status=project_singers_snapshot(&call);
    if(status!=SV_OK)return status;
    int count=call.snapshot.count;free(call.snapshot.items);return count;
}
int sv_singers_scan_project(sv_singer_info_t* out_singers,int max_singers) {
    if(!out_singers)return SV_ERR_NULL_PTR;
    if(max_singers<=0)return SV_ERR_INVALID_ARG;
    ProjectSingersRead call;sv_error_t status=project_singers_snapshot(&call);
    if(status!=SV_OK)return status;
    int count=sv_project_singers_copy(&call.snapshot,out_singers,max_singers);
    free(call.snapshot.items);return count;
}
bool sv_is_voice_valid(const char* vdb_uri) {
    if(!vdb_uri||!vdb_uri[0])return false;
    ProjectSingersRead call;if(project_singers_snapshot(&call)!=SV_OK)return false;
    bool valid=sv_project_singers_contains(&call.snapshot,vdb_uri);free(call.snapshot.items);return valid;
}

/* Canonical typed voice/database reads are owned by sv_voice.c. Historical
 * normalization/placeholder/error-swallowing code is frozen in voice-c-v1. */


/* RV voice-setters-v1: caller-data validation and a copy precede dispatch;
 * all host object inspection/identity checks and the official sparse setter
 * are in the shared typed GUI owner. The old raw algorithm is archived. */
sv_error_t sv_group_ref_set_voice_fields(sv_group_ref_t* ref, const sv_voice_info_t* in_voice, uint32_t mask) {
    return host_set_voice_params(ref, in_voice, mask);
}

sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice) {
    return sv_group_ref_set_voice_fields(ref, in_voice, SV_VOICE_F_ALL);
}


/* ============================================================================
 * Voice database descriptor (ref+0x80; .svp mainRef.database field order)
 * ========================================================================== */
/* Typed getter owner: sv_voice.c; assignment remains the transaction owner. */

/* RV database-setters-v1: caller data is bounded/copied before dispatch by
 * the common setter owner; model inspection and Track->mainRef stay on GUI.
 * LIVE build131585 database-setters-v1/live-v1 + sdk-replay-v1:both C APIs,
 * main/extra,4 binds/8 no-ops/12 history/20 refusals; full captured restoration.
 * No arbitrary lifetime, installed/activation or audible synthesis claim. */
sv_error_t sv_group_ref_set_database(sv_group_ref_t* ref, const sv_database_desc_t* in) {
    return host_bind_database(ref, in);
}

sv_error_t sv_track_set_database(sv_track_t* track, const sv_database_desc_t* in) {
    return host_bind_track_database(track, in);
}

/* Resolve through the same zero-based API as every other reference reader. */
sv_group_ref_t* sv_track_get_main_ref(sv_track_t* track) {
    return sv_track_get_group_ref(track, 0);
}

/* ============================================================================
 * Native project open (no input simulation, no unsaved-changes prompt)
 * ========================================================================== */
typedef struct { const char* path; sv_error_t status; } OpenProjectCtx;

static void open_project_main(void* param) {
    OpenProjectCtx* ctx = param;
    /* Environment finish/release and document resolution belong on the same
     * GUI thread as project replacement. A prior read can leave an env active. */
    ctx->status = sv_session_end();
    if (ctx->status != SV_OK) return;
    void* doc = sv_session_document();
    if (!doc || !is_valid_ptr(doc)) { ctx->status = SV_ERR_NOT_READY; return; }
    /* FROM_UTF8 returns a +1 reference consumed by host_open_project_path. */
    uintptr_t native_path = 0;
    ((SvHostUtf8StringCtorFn)SV_VA_JUCE_STRING_FROM_UTF8)(&native_path, ctx->path);
    ((SvHostProjectOpenFn)SV_VA_HOST_OPEN_PROJECT_PATH)(doc, &native_path);
    ctx->status = SV_OK; /* Caller must read back filename/content to confirm load. */
}

sv_error_t sv_open_project(const char* utf8_path) {
    /* RV STATIC+LIVE build131585 read-fixes-v1 plus project-open-json-v1:
     * native load on GUI after UTF-8/suffix/file checks; ASCII and escaped-JSON
     * Unicode exact sample copies load/read back11 tracks. Wire decoding now
     * belongs to project_open_rpc; missing file rejected before native entry.
     * Only disposable host state, returns OK require filename/content readback. */
    if (!utf8_path || !utf8_path[0]) return SV_ERR_NULL_PTR;
    size_t bytes = strlen(utf8_path);
    if (bytes >= 512) return SV_ERR_INVALID_ARG;
    static const char suffix[] = ".svp";
    if (bytes <= sizeof(suffix) - 1 ||
        _stricmp(utf8_path + bytes - (sizeof(suffix) - 1), suffix) != 0) return SV_ERR_INVALID_ARG;
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8_path, -1, NULL, 0))
        return SV_ERR_INVALID_ARG;
    wchar_t wide[512];
    if (!MultiByteToWideChar(CP_UTF8, 0, utf8_path, -1, wide, 512)) return SV_ERR_INVALID_ARG;
    DWORD attrs = GetFileAttributesW(wide);
    if (attrs == INVALID_FILE_ATTRIBUTES || (attrs & FILE_ATTRIBUTE_DIRECTORY))
        return SV_ERR_INVALID_ARG;
    OpenProjectCtx ctx = { utf8_path, SV_ERR_NOT_READY };
    if (!sv_run_on_main_thread(open_project_main, &ctx)) return SV_ERR_NOT_READY;
    return ctx.status;
}
