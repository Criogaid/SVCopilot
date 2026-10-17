/**
 * @file sv_sdk.h
 * @brief Synthesizer V Studio 2 Pro Unified Native C SDK Header
 *
 * Provides a standardized C ABI interface for programmatic interaction with
 * Synthesizer V Studio 2 Pro without requiring script interpreters.
 *
 * Dual implementation architecture:
 * - Live Engine (libsv_live.a): In-process host implementation.
 * - Mock Engine (libsv_mock.a): Standalone in-memory simulation for offline development and testing.
 */

#ifndef SV_SDK_H
#define SV_SDK_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * 1. Constants and Units
 * ============================================================================ */
#define SV_BLICK_PER_QUARTER            705600000LL

/* ============================================================================
 * 2. Status Enums and Error Codes
 * ============================================================================ */
typedef enum {
    SV_OK                  =  0,
    SV_ERR_NOT_INITIALIZED = -1,
    SV_ERR_NULL_PTR        = -2,
    SV_ERR_INVALID_ARG     = -3,
    SV_ERR_OUT_OF_PROJECT  = -4,
    SV_ERR_NOT_READY       = -5,
    SV_ERR_UNSUPPORTED    = -6,
    SV_ERR_OUT_OF_RANGE    = -7,
    SV_ERR_INTERNAL        = -99
} sv_error_t;

typedef enum {
    SV_PLAYBACK_STOPPED = 0,
    SV_PLAYBACK_PLAYING = 1,
    SV_PLAYBACK_PAUSED  = 2,
    SV_PLAYBACK_LOOPING = 3
} sv_playback_status_t;

typedef enum {
    SV_PITCH_MODE_MANUAL = 0,
    SV_PITCH_MODE_AUTO   = 1
} sv_pitch_mode_t;

/* ============================================================================
 * 3. Opaque Object Handles
 * ============================================================================ */
typedef struct sv_project_s      sv_project_t;
typedef struct sv_track_s        sv_track_t;
typedef struct sv_mixer_s        sv_mixer_t;
typedef struct sv_editor_s       sv_editor_t;
typedef struct sv_group_ref_s    sv_group_ref_t;
typedef struct sv_note_group_s   sv_note_group_t;
typedef struct sv_note_s         sv_note_t;
typedef struct sv_automation_s   sv_automation_t;
typedef struct sv_timeaxis_s     sv_timeaxis_t;
typedef struct sv_playback_s     sv_playback_t;

/* ============================================================================
 * 4. Data Models and Parameter Structures
 * ============================================================================ */

/** Spatial stereo positioning DSP parameters */
typedef struct {
    bool  enabled;
    float positionX;       /**< Stereo pan position [-1.0, 1.0] */
    float positionY;       /**< Front/back depth [-1.0, 1.0] */
    float size;            /**< Virtual room size [0.0, 1.0] */
    float reflectionGain;  /**< Early reflection gain in dB */
} sv_fx_room_t;

/** Post-equalizer DSP parameters */
typedef struct {
    bool  enabled;
    float freq;            /**< Center frequency in Hz */
    float gain;            /**< Boost/cut gain in dB */
    bool  lowShelf;        /**< True for low-shelf mode, false for bell */
} sv_fx_eq_t;

/** Dynamic compressor DSP parameters */
typedef struct {
    bool  enabled;
    float threshold;       /**< Compression threshold in dB */
    float ratio;           /**< Compression ratio (e.g. 4.0 for 4:1) */
    float attack;          /**< Attack time in milliseconds */
    float release;         /**< Release time in milliseconds */
    float gain;            /**< Makeup gain in dB */
} sv_fx_compressor_t;

/** Reverb DSP parameters */
typedef struct {
    bool  enabled;
    float preDelay;        /**< Pre-delay in milliseconds */
    float decay;           /**< Decay time in seconds */
    float damping;         /**< High-frequency damping factor [0.0, 1.0] */
    float mix;             /**< Wet/dry balance [0.0, 1.0] */
} sv_fx_reverb_t;

/** Aggregate parameters for all track DSP effect units */
typedef struct {
    sv_fx_room_t       room;
    sv_fx_eq_t         eq;
    sv_fx_compressor_t compressor;
    sv_fx_reverb_t     reverb;
} sv_fx_params_t;

/** Installed voice database metadata */
typedef struct {
    char name[64];
    char vendor[64];
    char version[32];
    char language[32];
    char pitchRange[32];
    char vdbUri[256];
} sv_singer_info_t;

/** Track & NoteGroup Voice configuration (VDB binding, vocal mode, acoustic params) */
typedef struct {
    char  vdbUri[256];         /**< Primary VDB URI, e.g. "vdb:?name=AVER%%20AI%%202&vendor=Bushiroad%%20Music%%20Inc.&version=100" */
    char  vocalMode[32];       /**< Vocal mode name, default "Default" (e.g. "Power", "Soft") */
    float loudnessDb;          /**< Parameter Loudness in dB */
    float tension;             /**< Parameter Tension [-1.0, 1.0] */
    float breathiness;         /**< Parameter Breathiness [-1.0, 1.0] */
    float gender;              /**< Parameter Gender [-1.0, 1.0] */
    float toneShift;           /**< Parameter Tone Shift (semitones) */
    float consonantStrength;  /**< Parameter Consonant Strength, host default when untouched */
    int   numSingers;          /**< Choir voice count [1, 16], default 1 */
    float stereoSpacing;       /**< Stereo spacing factor [0.0, 1.0] */
} sv_voice_info_t;

/** Voice database descriptor bound to a NoteGroupReference (live: ref+0x80,
 *  .svp mainRef.database). Field order matches the project file. */
typedef struct {
    char name[64];               /**< Database name: the binding identity */
    char language[32];
    char phoneset[32];
    char language_override[32];  /**< Empty when not overridden */
    char phoneset_override[32];
    char backend[32];            /**< e.g. "SVR3" */
    char version[32];            /**< "-1" when unspecified */
} sv_database_desc_t;

/** Continuous fundamental frequency (F0) trajectory sample point */
typedef struct {
    int64_t blick;         /**< Timestamp in musical Blicks */
    float   pitch;         /**< Semitone pitch value */
    bool    hasVoice;      /**< True if within active phonation interval */
} sv_f0_sample_t;

/** Automation curve control point */
typedef struct {
    int64_t blick;
    double  value;
} sv_auto_point_t;

/** Tempo marker entry */
typedef struct {
    int64_t blick;
    double  bpm;
} sv_tempo_mark_t;

/** Time signature (meter) marker entry */
typedef struct {
    int64_t blick;
    int     numerator;
    int     denominator;
} sv_meter_mark_t;

/* ============================================================================
 * 5. Public SDK Function Prototypes (Standard C ABI)
 * ============================================================================ */

/** Initialize the selected SDK backend */
sv_error_t sv_init(void);

/** Check whether the SDK is fully initialized and ready */
bool sv_is_ready(void);

/* --- Root Singleton Accessors --- */
sv_project_t*  sv_get_current_project(void);
sv_editor_t*   sv_get_main_editor(void);
sv_playback_t* sv_get_playback_control(void);

/* --- Note Object Operations --- */
sv_note_t*      sv_note_create(void);
double          sv_note_get_pitch(sv_note_t* note);
sv_error_t      sv_note_set_pitch(sv_note_t* note, double pitch);
int             sv_note_get_detune(sv_note_t* note);   /* detune cents */
const char*     sv_note_get_language_override(sv_note_t* note);
const char*     sv_note_group_get_uuid(sv_note_group_t* group);
sv_error_t      sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch);
sv_error_t      sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset_blick);
sv_error_t      sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t duration_blick);
sv_error_t      sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics);
sv_error_t      sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* phonemes);
int             sv_track_add_main_group_ref(sv_track_t* track);  /* >=0 new ref index, <0 typed error */
int64_t         sv_note_get_onset(sv_note_t* note);
sv_error_t      sv_note_set_onset(sv_note_t* note, int64_t onset_blick);
int64_t         sv_note_get_duration(sv_note_t* note);
sv_error_t      sv_note_set_duration(sv_note_t* note, int64_t duration_blick);
const char*     sv_note_get_lyrics(sv_note_t* note);
sv_error_t      sv_note_set_lyrics(sv_note_t* note, const char* lyrics);
const char*     sv_note_get_phonemes(sv_note_t* note);
sv_error_t      sv_note_set_phonemes(sv_note_t* note, const char* phonemes);
bool            sv_note_is_detached(sv_note_t* note);
sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note);
sv_error_t      sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode);

/* --- NoteGroup Operations --- */
const char* sv_note_group_get_name(sv_note_group_t* group);
sv_error_t  sv_note_group_set_name(sv_note_group_t* group, const char* name);
int         sv_note_group_get_num_notes(sv_note_group_t* group);
sv_note_t*  sv_note_group_get_note(sv_note_group_t* group, int index);
sv_error_t  sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note);
sv_error_t  sv_note_group_remove_note(sv_note_group_t* group, int index);
sv_note_group_t* sv_track_get_main_group(sv_track_t* track);

/* --- NoteGroupReference Operations --- */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref);
int64_t          sv_group_ref_get_time_offset(sv_group_ref_t* ref);
/* Signed blick offsets are supported. Live setters open an undo record and finish
 * an implicit session; an explicitly opened session remains caller-owned. */
sv_error_t       sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick);
double           sv_group_ref_get_pitch_offset(sv_group_ref_t* ref);
/* Finite int32-range semitones; fractional values truncate toward zero like the host. */
sv_error_t       sv_group_ref_set_pitch_offset(sv_group_ref_t* ref, double offset_semitones);

/* --- Track Operations --- */
sv_track_t* sv_track_create(const char* name);
const char* sv_track_get_name(sv_track_t* track);
sv_error_t  sv_track_set_name(sv_track_t* track, const char* name);
int         sv_track_get_index(sv_track_t* track);
int         sv_track_get_num_groups(sv_track_t* track);
bool        sv_track_is_bounced(sv_track_t* track);
/** Matches the official setter: observer notification, but no host undo action. */
sv_error_t  sv_track_set_bounced(sv_track_t* track, bool bounced);
bool        sv_track_is_muted(sv_track_t* track);
sv_error_t  sv_track_set_muted(sv_track_t* track, bool muted);
bool        sv_track_is_solo(sv_track_t* track);
sv_error_t  sv_track_set_solo(sv_track_t* track, bool solo);
sv_mixer_t* sv_track_get_mixer(sv_track_t* track);

/* --- Automation Curve Operations --- */
const char* sv_automation_get_type(sv_automation_t* auto_curve);
int         sv_automation_get_points_count(sv_automation_t* auto_curve);
sv_error_t  sv_automation_get_point(sv_automation_t* auto_curve, int index, sv_auto_point_t* out_point);
sv_error_t  sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value);
sv_error_t  sv_automation_remove_point(sv_automation_t* auto_curve, int index);

/* --- TimeAxis & Meter Operations --- */
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project);
int            sv_timeaxis_get_tempo_count(sv_timeaxis_t* timeaxis);
sv_error_t     sv_timeaxis_get_tempo(sv_timeaxis_t* timeaxis, int index, sv_tempo_mark_t* out_mark);
sv_error_t     sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm);
sv_error_t     sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick);
int            sv_timeaxis_get_meter_count(sv_timeaxis_t* timeaxis);
sv_error_t     sv_timeaxis_get_meter(sv_timeaxis_t* timeaxis, int index, sv_meter_mark_t* out_mark);
sv_error_t     sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int64_t blick, int num, int den);

/* --- Project & History Operations --- */
const char* sv_project_get_file_name(sv_project_t* project);
int64_t     sv_project_get_duration(sv_project_t* project);
int         sv_project_get_track_count(sv_project_t* project);
sv_track_t* sv_project_get_track(sv_project_t* project, int track_index);
sv_error_t  sv_project_add_track(sv_project_t* project, sv_track_t* track);
sv_error_t  sv_project_remove_track(sv_project_t* project, int track_index);
sv_error_t  sv_project_new_undo_record(sv_project_t* project);
bool        sv_project_undo(sv_project_t* project);
bool        sv_project_redo(sv_project_t* project);

/** Load an .svp project through the host's native open path on the GUI thread.
 *  Replaces the current project without saving it and without any prompt;
 *  refuses while a script session is active, on non-.svp paths, or when the
 *  file does not exist. The caller must only target disposable host state. */
sv_error_t  sv_open_project(const char* utf8_path);

/* --- MainEditorView Navigation & Selection --- */
sv_error_t      sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track);
sv_error_t      sv_editor_set_current_group(sv_editor_t* editor, sv_group_ref_t* group_ref);
sv_track_t*     sv_editor_get_current_track(sv_editor_t* editor);
sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor);

/* --- TrackMixer & DSP Control --- */
double      sv_mixer_get_gain_db(sv_mixer_t* mixer);
/** Accepts finite decibels in [-24, 24]; rejects rather than clamps. */
sv_error_t  sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db);
double      sv_mixer_get_pan(sv_mixer_t* mixer);
sv_error_t  sv_mixer_set_pan(sv_mixer_t* mixer, double pan);
/** Live FX structured-value ABI is not bound: returns SV_ERR_UNSUPPORTED. */
sv_error_t  sv_mixer_get_fx_params(sv_mixer_t* mixer, sv_fx_params_t* out_params);
sv_error_t  sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params);
void        sv_fx_params_init_defaults(sv_fx_params_t* params);

/* --- PlaybackControl & Transport --- */
sv_playback_status_t sv_playback_get_status(sv_playback_t* playback);
double               sv_playback_get_playhead(sv_playback_t* playback);
sv_error_t           sv_playback_play(sv_playback_t* playback);
sv_error_t           sv_playback_pause(sv_playback_t* playback);
sv_error_t           sv_playback_seek(sv_playback_t* playback, double seconds);

/* --- Acoustic Inference & F0 Trajectory Sampling --- */
sv_error_t sv_acoustics_sample_f0(
    sv_project_t*   project,
    sv_group_ref_t* group_ref,
    int64_t         blick_begin,
    int64_t         blick_end,
    int32_t         step_blick,
    sv_f0_sample_t* out_samples,
    size_t          max_samples,
    size_t*         out_count
);

/* --- Musical Theory, Physical Units & SSE Calculations --- */
double  sv_pitch_to_freq(double pitch);
double  sv_freq_to_pitch(double freq);
int64_t sv_seconds_to_blick(double seconds, double bpm);
double  sv_blick_to_seconds(int64_t blick, double bpm);
int64_t sv_quarter_to_blick(double quarters);
double  sv_blick_to_quarter(int64_t blick);
int64_t sv_blick_round_div(int64_t val, int64_t unit);

/* --- Voice Database Enumeration --- */
int        sv_singers_get_installed_count(void);
int        sv_singers_scan_installed(sv_singer_info_t* out_singers, int max_singers);
bool       sv_is_voice_valid(const char* vdb_uri);

/* --- Track & NoteGroup Voice Assignment --- */
/* Field mask for *_set_voice_fields: bit set = write that field. The official
 * host applies only params present in the request; set_voice writes all. */
#define SV_VOICE_F_LOUDNESS     0x01u
#define SV_VOICE_F_TENSION      0x02u
#define SV_VOICE_F_BREATHINESS  0x04u
#define SV_VOICE_F_GENDER       0x08u
#define SV_VOICE_F_TONE_SHIFT   0x10u
#define SV_VOICE_F_SINGERS      0x20u
#define SV_VOICE_F_SPACING      0x40u
#define SV_VOICE_F_CONSONANT    0x80u
#define SV_VOICE_F_ALL          0xFFu
sv_error_t sv_group_ref_get_voice(sv_group_ref_t* ref, sv_voice_info_t* out_voice);
sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice);
/** Writes only the masked fields; unset fields keep host defaults (NaN). */
sv_error_t sv_group_ref_set_voice_fields(sv_group_ref_t* ref, const sv_voice_info_t* in_voice, uint32_t mask);
sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out_voice);
sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice);
sv_error_t sv_track_set_voice_fields(sv_track_t* track, const sv_voice_info_t* in_voice, uint32_t mask);
sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref, sv_database_desc_t* out);
/** Binds the descriptor through the host's undoable assignment; the
 *  descriptor must come from a known-good binding (e.g. another ref). */
sv_error_t sv_group_ref_set_database(sv_group_ref_t* ref, const sv_database_desc_t* in);
sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* out);
sv_error_t sv_track_set_database(sv_track_t* track, const sv_database_desc_t* in);

/* --- Script Session Model (host script lifecycle parity, engine-free) ---
 * Mirrors the host's Lua script session: begin clears the session dirty flag,
 * finish commits and fires the observer notification that repaints the UI. */
sv_error_t sv_session_begin(void);
sv_error_t sv_session_finish(void);
sv_error_t sv_session_end(void);
bool       sv_session_is_active(void);
int        sv_session_commit_count(void);

/* --- Main GUI Thread Dispatcher --- */
void*      sv_session_env(void);          /* live IScriptEnvironment object */
void*      sv_session_document(void);     /* backend document object, or NULL */
sv_error_t sv_session_wire(void);        /* run engine env wire-up to resolve the document */
sv_error_t sv_session_eval(const char* lua_source); /* run source in the env's live lua_State (engine-native path) */

/* --- Verified live note chain (direct C-side access, no engine calls) --- */
int             sv_track_get_num_group_refs(sv_track_t* track);
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index);
int             sv_note_group_get_num_notes_direct(sv_note_group_t* group);
sv_note_t*      sv_note_group_get_note_direct(sv_note_group_t* group, int note_index);
sv_error_t      sv_note_set_pitch_direct(sv_note_t* note, int pitch);

/* Returns true iff cb executed on the host GUI thread (exactly once). */
bool sv_run_on_main_thread(void (*cb)(void*), void* param);

#ifdef __cplusplus
}
#endif

#endif /* SV_SDK_H */
