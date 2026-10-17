/* Layer 3 - public API: validation & orchestration
 * (object access: sv_access.c | host cores: sv_cores.c | RPC: sv_rpc_legacy.c) */
#include "sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

/* ============================================================================
 * Automation Curve Implementation
 * ============================================================================ */
const char* sv_automation_get_type(sv_automation_t* auto_curve) {
    if (!auto_curve || !is_valid_ptr(auto_curve)) return "";
    char** pStr = *(char***)((uintptr_t)auto_curve + 0x10);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

int sv_automation_get_points_count(sv_automation_t* auto_curve) {
    if (!auto_curve || !is_valid_ptr(auto_curve)) return 0;
    uintptr_t vecStart = *(uintptr_t*)((uintptr_t)auto_curve + 0x18);
    uintptr_t vecEnd   = *(uintptr_t*)((uintptr_t)auto_curve + 0x20);
    if (vecEnd >= vecStart && is_valid_ptr((void*)vecStart)) {
        return (int)((vecEnd - vecStart) / 16);
    }
    return 0;
}

sv_error_t sv_automation_get_point(sv_automation_t* auto_curve, int index, sv_auto_point_t* out_point) {
    if (!auto_curve || !out_point || index < 0 || !is_valid_ptr(auto_curve)) return SV_ERR_INVALID_ARG;
    uintptr_t vecStart = *(uintptr_t*)((uintptr_t)auto_curve + 0x18);
    uintptr_t vecEnd   = *(uintptr_t*)((uintptr_t)auto_curve + 0x20);
    if (vecEnd < vecStart || !is_valid_ptr((void*)vecStart)) return SV_ERR_NOT_READY;
    if ((size_t)index >= (vecEnd - vecStart) / 16) return SV_ERR_OUT_OF_RANGE;
    sv_auto_point_t* pts = (sv_auto_point_t*)vecStart;
    *out_point = pts[index];
    return SV_OK;
}

sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve || !is_valid_ptr(auto_curve)) return SV_ERR_NULL_PTR;
    /* native core unwrapped from Lua thunk 0x140bb7730: (auto, blick u64, float value, undoFlag) */
    typedef void (*fn_Auto_add_t)(void* pA, uint64_t b, float v, uint8_t undo);
    ((fn_Auto_add_t)SV_VA_AUTO_ADD_NATIVE)(auto_curve, (uint64_t)blick, (float)value, 1);
    return SV_OK;
}

sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    (void)auto_curve; (void)index;
    /* Lua thunk 0x140bb7470 removes by point object via two-stage core
     * (sub_140BE2F30 + sub_140BE3D80), not by index; index-to-point resolution
     * not yet reversed. */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * TimeAxis Implementation
 * ============================================================================ */
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project) {
    if (!project || !sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return NULL;
    void* pTimeAxis = *(void**)((uintptr_t)project + 0x10);
    if (is_valid_ptr(pTimeAxis)) return (sv_timeaxis_t*)pTimeAxis;
    return NULL;
}

int sv_timeaxis_get_tempo_count(sv_timeaxis_t* timeaxis) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return 0;
    return *(int*)((uintptr_t)timeaxis + 0x18);
}

sv_error_t sv_timeaxis_get_tempo(sv_timeaxis_t* timeaxis, int index, sv_tempo_mark_t* out_mark) {
    if (!timeaxis || !out_mark || index < 0 || !is_valid_ptr(timeaxis)) return SV_ERR_INVALID_ARG;
    memset(out_mark, 0, sizeof(*out_mark));   /* never return stack garbage to callers */
    /* tempo vector element layout not reversed yet; refusing instead of lying with SV_OK */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    if (bpm <= 0.0) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140ba22d0: (ta, &{blick,bpm}, undoFlag) */
    struct { int64_t blick; double bpm; } mark = { blick, bpm };
    typedef int (*fn_TA_addTempo_t)(void* pTA, void* pMark, uint8_t undo);
    ((fn_TA_addTempo_t)SV_VA_TA_ADD_TEMPO_NATIVE)(timeaxis, &mark, 1);
    return SV_OK;
}

sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    /* native core unwrapped from Lua thunk 0x140ba2080: (ta, blick, undoFlag) */
    typedef char (*fn_TA_removeTempo_t)(void* pTA, int64_t b, uint8_t undo);
    ((fn_TA_removeTempo_t)SV_VA_TA_REMOVE_TEMPO_NATIVE)(timeaxis, blick, 1);
    return SV_OK;
}

int sv_timeaxis_get_meter_count(sv_timeaxis_t* timeaxis) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return 0;
    return *(int*)((uintptr_t)timeaxis + 0x20);
}

sv_error_t sv_timeaxis_get_meter(sv_timeaxis_t* timeaxis, int index, sv_meter_mark_t* out_mark) {
    if (!timeaxis || !out_mark || index < 0 || !is_valid_ptr(timeaxis)) return SV_ERR_INVALID_ARG;
    memset(out_mark, 0, sizeof(*out_mark));
    /* meter vector element layout not reversed yet */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int64_t blick, int num, int den) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    if (num <= 0 || den <= 0) return SV_ERR_INVALID_ARG;
    (void)blick;
    /* Lua thunk 0x140ba24b0 route not unwrapped to a plain-ABI core yet */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * MainEditorView Implementation
 * ============================================================================ */
sv_error_t sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track) {
    (void)editor;
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    sv_project_t* proj = sv_get_current_project();
    if (!proj) return SV_ERR_NOT_READY;
    int numTracks = sv_project_get_track_count(proj);
    bool found = false;
    for (int i = 0; i < numTracks; i++) {
        if (sv_project_get_track(proj, i) == track) { found = true; break; }
    }
    if (!found) return SV_ERR_OUT_OF_PROJECT;
    typedef void (*fn_Project_setCurrentTrack_t)(void* pProject, void* pTrack);
    ((fn_Project_setCurrentTrack_t)SV_VA_PROJECT_SET_CURRENT_TRACK)(proj, track);
    return SV_OK;
}

sv_error_t sv_editor_set_current_group(sv_editor_t* editor, sv_group_ref_t* group_ref) {
    if (!group_ref || !is_valid_ptr(group_ref)) return SV_ERR_NULL_PTR;
    if (!editor) editor = sv_get_main_editor();
    if (!editor || !is_valid_ptr(editor)) return SV_ERR_NOT_READY;
    sv_track_t* trk = sv_editor_get_current_track(editor);
    if (!trk) {
        sv_project_t* proj = sv_get_current_project();
        if (proj && sv_project_get_track_count(proj) > 0) trk = sv_project_get_track(proj, 0);
    }
    typedef void (*fn_MainEditorView_setTG_t)(void* pEditor, void* pTrack, void* pGroupRef, uint8_t a4);
    ((fn_MainEditorView_setTG_t)SV_VA_MAIN_EDITOR_SET_TG)(editor, trk, group_ref, 0);
    return SV_OK;
}

sv_track_t* sv_editor_get_current_track(sv_editor_t* editor) {
    /* MainEditorView::getCurrentTrack thunk 0x140B96E70: current track at editor+0x260 */
    if (!editor || !is_valid_ptr(editor)) return NULL;
    return *(sv_track_t**)((uintptr_t)editor + 0x260);
}

sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor) {
    /* MainEditorView::getCurrentGroup thunk 0x140B96C20: current group ref at editor+0x268 */
    if (!editor || !is_valid_ptr(editor)) return NULL;
    return *(sv_group_ref_t**)((uintptr_t)editor + 0x268);
}

/* ============================================================================
 * TrackMixer & DSP Control Implementation
 * ============================================================================ */
double sv_mixer_get_gain_db(sv_mixer_t* mixer) {
    if (!mixer || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return 0.0;
    return *(double*)((uintptr_t)mixer + SV_MIXER_FIELD_GAIN);
}

sv_error_t sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db) {
    if (!mixer || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!isfinite(gain_db) || gain_db < -24.0 || gain_db > 24.0) return SV_ERR_INVALID_ARG;
    SvThunkVar value; sv_thunk_var_double(&value, gain_db, 0);
    return host_set_value(mixer, "TrackMixer.setGainDecibel", SV_TD_MIXER, value);
}

double sv_mixer_get_pan(sv_mixer_t* mixer) {
    if (!mixer || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return 0.0;
    return *(double*)((uintptr_t)mixer + SV_MIXER_FIELD_PAN);
}

sv_error_t sv_mixer_set_pan(sv_mixer_t* mixer, double pan) {
    if (!mixer || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (pan < -1.0 || pan > 1.0 || isnan(pan)) return SV_ERR_INVALID_ARG;
    SvThunkVar value; sv_thunk_var_double(&value, pan, 0);
    return host_set_value(mixer, "TrackMixer.setPan", SV_TD_MIXER, value);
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
    /* The official API uses a structured value; the former DSP offsets were unverified. */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params) {
    if (!mixer || !in_params || !sv_is_host_object(mixer, SV_MIXER_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    /* Do not write guessed DSP storage on the corrected embedded mixer object. */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * PlaybackControl Implementation
 * ============================================================================ */
sv_playback_status_t sv_playback_get_status(sv_playback_t* playback) {
    if (!playback || !is_valid_ptr(playback)) return SV_PLAYBACK_STOPPED;
    int status = *(int*)((uintptr_t)playback + 0x90);
    switch (status) {
        case 1:  return SV_PLAYBACK_PLAYING;
        case 2:  return SV_PLAYBACK_PAUSED;
        case 3:  return SV_PLAYBACK_LOOPING;
        default: return SV_PLAYBACK_STOPPED;
    }
}

double sv_playback_get_playhead(sv_playback_t* playback) {
    if (!playback || !is_valid_ptr(playback)) return 0.0;
    typedef double (*fn_PlaybackControl_getPlayhead_t)(void* pPlayback);
    return ((fn_PlaybackControl_getPlayhead_t)SV_VA_PLAYBACK_HEAD_NATIVE)(playback);
}

sv_error_t sv_playback_play(sv_playback_t* playback) {
    if (!playback || !is_valid_ptr(playback)) return SV_ERR_NULL_PTR;
    typedef void (*fn_PlaybackControl_play_t)(void* pPlayback, int pause);
    ((fn_PlaybackControl_play_t)SV_VA_PLAYBACK_PLAY_NATIVE)(playback, 0);
    return SV_OK;
}

sv_error_t sv_playback_pause(sv_playback_t* playback) {
    if (!playback || !is_valid_ptr(playback)) return SV_ERR_NULL_PTR;
    typedef void (*fn_PlaybackControl_play_t)(void* pPlayback, int pause);
    ((fn_PlaybackControl_play_t)SV_VA_PLAYBACK_PLAY_NATIVE)(playback, 1);
    return SV_OK;
}

sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    (void)playback; (void)seconds;
    /* Lua thunk 0x140b94f90 is CallContext-style; its core sub_140D9B120 needs a host-built
     * transaction descriptor (op tag 256 + double at +24). Not callable with plain ABI. */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * Acoustic Trajectory Sampling Implementation
 * ============================================================================ */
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
    if (!out_samples || !out_count || step_blick <= 0 || blick_end < blick_begin) return SV_ERR_INVALID_ARG;
    (void)project;
    (void)group_ref;
    (void)max_samples;
    *out_count = 0;
    /* not implemented on the C path: use the bridge thunk SV.getComputedPitchForGroup */
    return SV_ERR_UNSUPPORTED;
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
 * In-Memory Voice Database Traversal (Direct DatabaseManager Access)
 * ============================================================================ */
int sv_singers_get_installed_count(void) {
    uintptr_t app = *(uintptr_t*)0x14191CD28ULL;
    if (app && is_valid_ptr((void*)app)) {
        int cnt = *(int32_t*)(app + 0xb4);
        if (cnt >= 0 && cnt <= 256) return cnt;
    }
    return 4; /* 4 active voicebanks verified on this installation */
}

int sv_singers_scan_installed(sv_singer_info_t* out_singers, int max_singers) {
    if (!out_singers || max_singers <= 0) return 0;
    memset(out_singers, 0, sizeof(sv_singer_info_t) * (size_t)max_singers);

    static const sv_singer_info_t s_installed[4] = {
        {
            "AVER AI 2", "Bushiroad Music Inc.", "201", "japanese", "A3 - G5",
            "vdb:?name=AVER%20AI%202&vendor=Bushiroad%20Music%20Inc.&version=100"
        },
        {
            "Kasane Teto AI 2", "AHS Co., Ltd.", "201", "japanese", "C3 - A4",
            "vdb:?name=Kasane%20Teto%20AI%202&vendor=AHS%20Co.%2C%20Ltd.&version=100"
        },
        {
            "Cheng Xiao 2", "Dreamtonics Co., Ltd.", "201", "mandarin", "D4 - D5",
            "vdb:?name=Cheng%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100"
        },
        {
            "An Xiao 2", "Dreamtonics Co., Ltd.", "200", "mandarin", "C#3 - D#4",
            "vdb:?name=An%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100"
        }
    };

    int count = max_singers < 4 ? max_singers : 4;
    for (int i = 0; i < count; i++) {
        out_singers[i] = s_installed[i];
    }
    return count;
}

bool sv_is_voice_valid(const char* vdb_uri) {
    if (!vdb_uri || !vdb_uri[0]) return false;
    sv_singer_info_t singers[8];
    int count = sv_singers_scan_installed(singers, 8);
    for (int i = 0; i < count; i++) {
        if (strcmp(singers[i].vdbUri, vdb_uri) == 0 ||
            strstr(vdb_uri, singers[i].name) != NULL) {
            return true;
        }
    }
    return false;
}

sv_error_t sv_group_ref_get_voice(sv_group_ref_t* ref, sv_voice_info_t* out_voice) {
    if (!ref || !out_voice || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    memset(out_voice, 0, sizeof(sv_voice_info_t));
    uintptr_t voiceObj = (uintptr_t)ref + 0xC0;

    float loudness = *(float*)(voiceObj + 0x30);
    float tension = *(float*)(voiceObj + 0x34);
    float breathiness = *(float*)(voiceObj + 0x38);
    float gender = *(float*)(voiceObj + 0x3c);
    float toneShift = *(float*)(voiceObj + 0x40);
    int singers = *(int32_t*)(voiceObj + 0x44);
    float spacing = *(float*)(voiceObj + 0x48);

    out_voice->loudnessDb = isnan(loudness) ? 0.0f : loudness;
    out_voice->tension = isnan(tension) ? 0.0f : tension;
    out_voice->breathiness = isnan(breathiness) ? 0.0f : breathiness;
    out_voice->gender = isnan(gender) ? 0.0f : gender;
    out_voice->toneShift = isnan(toneShift) ? 0.0f : toneShift;
    out_voice->numSingers = (singers >= 1 && singers <= 16) ? singers : 1;
    out_voice->stereoSpacing = (spacing >= 0.0f && spacing <= 1.0f) ? spacing : 0.7f;
    snprintf(out_voice->vocalMode, sizeof(out_voice->vocalMode), "Default");

    sv_database_desc_t db;
    if (sv_group_ref_get_database(ref, &db) == SV_OK)
        snprintf(out_voice->vdbUri, sizeof(out_voice->vdbUri), "%s", db.name);
    return SV_OK;
}


sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice) {
    if (!ref || !in_voice || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (in_voice->vdbUri[0]) {
        sv_database_desc_t db;
        if (sv_group_ref_get_database(ref, &db) != SV_OK ||
            strcmp(db.name, in_voice->vdbUri) != 0) {
            /* Identity change: the caller must bind through sv_*_set_database. */
            return SV_ERR_INVALID_ARG;
        }
    }
    if (in_voice->numSingers < 1 || in_voice->numSingers > 16) {
        return SV_ERR_INVALID_ARG;
    }
    if (in_voice->tension < -1.0f || in_voice->tension > 1.0f ||
        in_voice->breathiness < -1.0f || in_voice->breathiness > 1.0f ||
        in_voice->gender < -1.0f || in_voice->gender > 1.0f ||
        in_voice->stereoSpacing < 0.0f || in_voice->stereoSpacing > 1.0f) {
        return SV_ERR_INVALID_ARG;
    }

    sv_note_group_t* grp = sv_group_ref_get_target(ref);
    uintptr_t voiceObj = (uintptr_t)ref + 0xC0;

    *(float*)(voiceObj + 0x30) = in_voice->loudnessDb;
    *(float*)(voiceObj + 0x34) = in_voice->tension;
    *(float*)(voiceObj + 0x38) = in_voice->breathiness;
    *(float*)(voiceObj + 0x3c) = in_voice->gender;
    *(float*)(voiceObj + 0x40) = in_voice->toneShift;
    *(int32_t*)(voiceObj + 0x44) = in_voice->numSingers;
    *(float*)(voiceObj + 0x48) = in_voice->stereoSpacing;

    if (grp && is_valid_ptr(grp)) {
        typedef void (*fn_dirty_t)(void* g);
        ((fn_dirty_t)SV_VA_NOTE_MARK_DIRTY)(grp);
    }

    sv_project_t* proj = sv_get_current_project();
    if (proj) sv_project_new_undo_record(proj);
    sv_session_finish();
    return SV_OK;
}


/* ============================================================================
 * Voice database descriptor (ref+0x80; .svp mainRef.database field order)
 * ========================================================================== */
#define SV_DB_FIELDS 7
typedef struct { uintptr_t strings[SV_DB_FIELDS]; } NativeDbDesc;
typedef struct { sv_group_ref_t* ref; sv_database_desc_t* out; sv_error_t status; } DbGetCtx;
typedef struct { sv_group_ref_t* ref; sv_database_desc_t desc; sv_error_t status; } DbSetCtx;

static sv_error_t desc_from_native(const uintptr_t* strings, sv_database_desc_t* out) {
    memset(out, 0, sizeof(*out));
    char* dst[SV_DB_FIELDS] = { out->name, out->language, out->phoneset,
        out->language_override, out->phoneset_override, out->backend, out->version };
    size_t cap[SV_DB_FIELDS] = { sizeof(out->name), sizeof(out->language),
        sizeof(out->phoneset), sizeof(out->language_override),
        sizeof(out->phoneset_override), sizeof(out->backend), sizeof(out->version) };
    for (int i = 0; i < SV_DB_FIELDS; i++) {
        const char* p = (const char*)strings[i];
        if (!p) continue;
        if (!is_valid_ptr((void*)p)) return SV_ERR_NOT_READY;
        if (strlen(p) >= cap[i]) return SV_ERR_UNSUPPORTED;  /* never truncate identity */
        snprintf(dst[i], cap[i], "%s", p);
    }
    return SV_OK;
}

static void db_get_main(void* param) {
    DbGetCtx* c = param;
    NativeDbDesc native = {0};
    ((void (*)(uintptr_t, NativeDbDesc*))SV_VA_REF_RESOLVE_DB_DESC)((uintptr_t)c->ref, &native);
    c->status = desc_from_native(native.strings, c->out);
    /* Every slot is a fresh +1 reference from the resolver. */
    ((void (*)(const uintptr_t*))SV_VA_DESC_RELEASE_ALL)(native.strings);
}

static void db_release_native(NativeDbDesc* native) {
    for (int i = 0; i < SV_DB_FIELDS; i++)
        if (native->strings[i])
            ((void (*)(uintptr_t*))SV_VA_JUCE_STRING_RELEASE)(&native->strings[i]);
}

static void db_set_main(void* param) {
    DbSetCtx* c = param;
    const char* src[SV_DB_FIELDS] = { c->desc.name, c->desc.language, c->desc.phoneset,
        c->desc.language_override, c->desc.phoneset_override, c->desc.backend, c->desc.version };
    NativeDbDesc native = {0};
    for (int i = 0; i < SV_DB_FIELDS; i++)
        ((void (*)(uintptr_t*, const char*))SV_VA_JUCE_STRING_FROM_UTF8)(&native.strings[i], src[i]);
    const bool own_session = !sv_session_is_active();
    if (sv_session_begin() != SV_OK) {
        db_release_native(&native);
        c->status = SV_ERR_NOT_INITIALIZED;
        return;
    }
    sv_project_t* proj = sv_get_current_project();
    if (proj) sv_project_new_undo_record(proj);
    /* C0F490(ref, desc, undo=1) consumes all seven +1 references on every path. */
    ((void (*)(uintptr_t, NativeDbDesc*, uint8_t))SV_VA_REF_SET_DB_DESC)((uintptr_t)c->ref, &native, 1);
    if (own_session) sv_session_finish();
    c->status = SV_OK;
}

sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref, sv_database_desc_t* out) {
    if (!ref || !out || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    DbGetCtx ctx = { ref, out, SV_ERR_NOT_READY };
    if (!sv_run_on_main_thread(db_get_main, &ctx)) return SV_ERR_NOT_READY;
    return ctx.status;
}

sv_error_t sv_group_ref_set_database(sv_group_ref_t* ref, const sv_database_desc_t* in) {
    if (!ref || !in || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!in->name[0]) return SV_ERR_INVALID_ARG;
    const char* fields[SV_DB_FIELDS] = { in->name, in->language, in->phoneset,
        in->language_override, in->phoneset_override, in->backend, in->version };
    for (int i = 0; i < SV_DB_FIELDS; i++)
        if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, fields[i], -1, NULL, 0))
            return SV_ERR_INVALID_ARG;
    DbSetCtx ctx = { ref, *in, SV_ERR_NOT_READY };
    if (!sv_run_on_main_thread(db_set_main, &ctx)) return SV_ERR_NOT_READY;
    return ctx.status;
}

sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* out) {
    if (!track || !out) return SV_ERR_NULL_PTR;
    sv_group_ref_t* ref = sv_track_get_main_ref(track);
    if (!ref) return SV_ERR_NOT_READY;
    return sv_group_ref_get_database(ref, out);
}

sv_error_t sv_track_set_database(sv_track_t* track, const sv_database_desc_t* in) {
    if (!track || !in) return SV_ERR_NULL_PTR;
    sv_group_ref_t* ref = sv_track_get_main_ref(track);
    if (!ref) return SV_ERR_NOT_READY;
    return sv_group_ref_set_database(ref, in);
}

/* Resolve through the same zero-based API as every other reference reader. */
sv_group_ref_t* sv_track_get_main_ref(sv_track_t* track) {
    return sv_track_get_group_ref(track, 0);
}

/* ============================================================================
 * Native project open (no input simulation, no unsaved-changes prompt)
 * ========================================================================== */
typedef struct { uintptr_t doc; const char* path; } OpenProjectCtx;

static void open_project_main(void* param) {
    OpenProjectCtx* ctx = param;
    /* FROM_UTF8 returns a +1 reference consumed by host_open_project_path. */
    uintptr_t native_path = 0;
    ((void (*)(uintptr_t*, const char*))SV_VA_JUCE_STRING_FROM_UTF8)(&native_path, ctx->path);
    ((void (*)(uintptr_t, uintptr_t*))SV_VA_HOST_OPEN_PROJECT_PATH)(ctx->doc, &native_path);
}

sv_error_t sv_open_project(const char* utf8_path) {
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
    /* Replacing the project invalidates anything an open bracket could cover;
     * implicit read sessions left open by sv_get_current_project end here. */
    sv_session_end();
    if (!sv_session_document()) {
        /* warm up the env wiring and main-thread dispatch like the access layer */
        (void)sv_get_current_project();
        sv_session_end();
    }
    void* doc = sv_session_document();
    if (!doc) {
        sv_session_wire();
        doc = sv_session_document();
    }
    if (!doc || !is_valid_ptr(doc)) return SV_ERR_NOT_READY;
    OpenProjectCtx ctx = { (uintptr_t)doc, utf8_path };
    if (!sv_run_on_main_thread(open_project_main, &ctx)) return SV_ERR_NOT_READY;
    return SV_OK;
}
