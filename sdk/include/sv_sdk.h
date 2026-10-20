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

/** Legacy FX model retained for compatibility with mock callers. The field
 * labels/ranges/units below describe that historical schema, not verified
 * native DSP storage or the official FX contract. Live legacy get/set return
 * UNSUPPORTED. In particular, native room size is not this model's[0,1],
 * and the complete native EQ/reverb cannot be projected into these fields.
 * Use sv_fx_params_v2_t for complete live reads and writes. */
/** Spatial stereo positioning DSP parameters (legacy schema) */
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

/** Complete official FX getter snapshot. Independent of the legacy DSP
 * structures above: names and numeric values follow getFxParams unchanged.
 * No inferred units/ranges or synthetic release/gain/damping fields.
 * EQ contains exactly three ordered filters in this contract.
 * Numeric fields are double projections of stored float32 values; e.g. a
 * preDelay endpoint written as0.2 reads as0.20000000298023224. Getter names
 * and filter-array representation differ from the native script setter;
 * the C v2 setter translates them internally.
 * Evidence: build131585 fx-setters-v1/tree-setter-live-v2/replay-v1. */
#define SV_FX_EQ_FILTER_COUNT 3
typedef struct { double freq, gain, q; } sv_fx_filter_t;
typedef struct { double freq, gain; } sv_fx_shelf_t;
typedef enum {
    SV_FX_REVERB_CLEAN = 0,
    SV_FX_REVERB_HALL  = 1,
    SV_FX_REVERB_ROOM  = 2
} sv_fx_reverb_type_t;
typedef struct {
    struct {
        bool enabled;
        double positionX, positionY, size, reflectionGain;
    } room;
    struct {
        bool enabled;
        sv_fx_filter_t filters[SV_FX_EQ_FILTER_COUNT];
        sv_fx_shelf_t lowShelf;
    } postRoomEq;
    struct {
        bool enabled;
        double attack, ratio, threshold;
    } compressor;
    struct {
        bool enabled;
        sv_fx_reverb_type_t type;
        double preDelay, decay, dryWetRatio;
    } reverb;
} sv_fx_params_v2_t;

/** Voice database summary. Fields absent from the query's source remain empty. */
typedef struct {
    char name[64];
    char vendor[64];
    char version[32];
    char language[32];
    char pitchRange[32];
    char vdbUri[256];
} sv_singer_info_t;

/** Canonical local acoustic scalar subset and effective database binding.
 * Six acoustic floats preserve NaN when unset; these are not effective audible
 * values. Mode params and inheritance metadata require the structured API. */
typedef struct {
    char  vdbUri[256];         /**< Effective database name (legacy field name), not an installation/activation assertion. */
    char  vocalMode[32];       /**< Stored local preset label; empty or e.g. "Customized", not a mode-parameter dictionary. */
    float loudnessDb;          /**< Parameter Loudness in dB */
    float tension;             /**< Stored local Tension; official setter does not clamp to UI slider bounds. */
    float breathiness;         /**< Stored local Breathiness. */
    float gender;              /**< Stored local Gender. */
    float toneShift;           /**< Parameter Tone Shift (semitones) */
    float consonantStrength;  /**< Consonant Strength [0,2], NaN when unset. */
    int   numSingers;          /**< Choir voice count [1, 16], default 1 */
    float stereoSpacing;       /**< Local spacing [0.5,2]; NaN follows native numeric conversion, not a defined audible default. */
} sv_voice_info_t;

/** Voice database descriptor bound to a NoteGroupReference
 *  (.svp mainRef.database). Field order matches the project file. */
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
    int64_t blick;       /* absolute blick of the measure the mark sits on */
    int     measure;     /* 0-based measure index: the official script key */
    int     numerator;
    int     denominator;
} sv_meter_mark_t;

/* ============================================================================
 * 5. Public SDK Function Prototypes (Standard C ABI)
 * ============================================================================ */

/** Initialize the selected backend, idempotently. Live checks the fixed host
 * image/code. Unexpected image base/owner returns UNSUPPORTED; unavailable or
 * mismatching code returns NOT_READY (startup may be retried). This does not
 * create a script session or wait for GUI/project/acoustic readiness. Mock
 * creates its default project and returns INTERNAL on allocation failure. */
sv_error_t sv_init(void);

/** Live: initialization succeeded and a synchronous GUI callback completes now.
 * False before successful sv_init or when GUI dispatch is unavailable. Uses the
 * same completion/wait policy as sv_run_on_main_thread; no session/model calls.
 * Project objects, voices and synthesis have their own readiness checks.
 * Mock: its project exists (including after explicit create/reset). */
bool sv_is_ready(void);

/* --- Root Singleton Accessors --- */
/* Borrowed roots resolved synchronously on GUI in the live backend. No cached
 * object is returned if current resolution fails. Keep the owning project/
 * document/window alive for use; NULL means unavailable. The current-project
 * accessor can lazily create/wire a script environment and leave its session
 * active; session cleanup must follow the last read that can initialize it. */
sv_project_t*  sv_get_current_project(void);
sv_editor_t*   sv_get_main_editor(void);
sv_playback_t* sv_get_playback_control(void);

/* --- Note Object Operations --- */
/* Scalar reads (pitch/detune/onset/duration/auto-mode/detached) require a live
 * Note throughout the call. Live reads dispatch synchronously to the GUI
 * thread; this does not make a stale raw pointer safe. NULL/unavailable reads
 * return zero (false / MANUAL for the corresponding enum). */
/* Live factory creates a detached Note on GUI, retaining its native owner
 * across implicit finish. Successful group attachment transfers ownership;
 * session end/project replacement invalidates untransferred Notes. Keep all
 * objects alive through each call. Mock default fields match this factory,
 * while mock memory remains owned until reset (no native disposal simulation). */
sv_note_t*      sv_note_create(void);
/* Reads the host-visible pitch; an unfinished host transaction may still
 * expose its previous pitch snapshot until commit completes. */
double          sv_note_get_pitch(sv_note_t* note);
/* Live numeric Note setters dispatch synchronously to the GUI and invoke the
 * official host setters, including notifications and attached-Note undo.
 * Keep all objects alive throughout the call. Finite pitch is truncated toward
 * zero before checking integer semitones in[0,127] (thus -1<pitch<128).
 * Onset is signed group-local blick
 * (negative values are allowed), duration>0. Invalid bounds
 * return INVALID_ARG; a pending group edit returns NOT_READY without mutation.
 * An implicit session finishes; an explicit caller session remains active. */
sv_error_t      sv_note_set_pitch(sv_note_t* note, double pitch);
int             sv_note_get_detune(sv_note_t* note);   /* detune cents */
/* Text getters for Note (language_override, lyrics, phonemes), Track name,
 * and NoteGroup name/UUID return borrowed
 * NUL-terminated UTF-8; do not free it. Copy before object modification/deletion,
 * the next successful call to the same getter on this thread/fiber, or caller
 * exit. Different getters do not overwrite each other's views. NULL/failure
 * returns "". Live backend copies on the GUI thread after model type checking
 * and keeps that SDK copy in the calling thread/fiber; keep the object alive
 * throughout the call. This does not validate a stale raw model pointer. */
const char*     sv_note_get_language_override(sv_note_t* note);
const char*     sv_note_group_get_uuid(sv_note_group_t* group);
/* Live numeric _in_group variants additionally require a non-NULL actual
 * parent group. NULL returns NULL_PTR; wrong type/parent returns INVALID_ARG.
 * They use the same official transaction as the corresponding bare setter.
 * The historical mock group argument remains simplified, not host proof. */
sv_error_t      sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch);
sv_error_t      sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset_blick);
sv_error_t      sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t duration_blick);
/* Live text _in_group setters assert the same actual parent and pending-edit
 * contract. A NULL group or text returns NULL_PTR; invalid UTF-8 returns
 * INVALID_ARG. The bare text setters preserve NULL-as-empty behavior.
 * UTF-8 arguments are borrowed synchronously; no caller pointer is retained.
 * The mock's group argument remains simplified. */
sv_error_t      sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics);
sv_error_t      sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* phonemes);
/* >=0 new C ref index, <0 typed error. Live: official main-group sharing is
 * permitted only while Track is detached. An attached Track returns INVALID_ARG;
 * its embedded main group belongs to Track, not the Project library. A detached
 * Track containing that extra reference cannot enter a Project whose library
 * lacks the target UUID. The embedded main ref itself already exists at0. */
int             sv_track_add_main_group_ref(sv_track_t* track);
int64_t         sv_note_get_onset(sv_note_t* note);
sv_error_t      sv_note_set_onset(sv_note_t* note, int64_t onset_blick);
int64_t         sv_note_get_duration(sv_note_t* note);
sv_error_t      sv_note_set_duration(sv_note_t* note, int64_t duration_blick);
const char*     sv_note_get_lyrics(sv_note_t* note);
sv_error_t      sv_note_set_lyrics(sv_note_t* note, const char* lyrics);
const char*     sv_note_get_phonemes(sv_note_t* note);
sv_error_t      sv_note_set_phonemes(sv_note_t* note, const char* phonemes);
bool            sv_note_is_detached(sv_note_t* note); /* Live unattached-Note predicate; false also covers read failure. */
sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note); /* Live build 131585: AUTO only; MANUAL also means read failure. */
sv_error_t      sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode); /* Live build 131585: valid Note/mode returns UNSUPPORTED. */

/* --- NoteGroup Operations --- */
const char* sv_note_group_get_name(sv_note_group_t* group);
sv_error_t  sv_note_group_set_name(sv_note_group_t* group, const char* name);
int         sv_note_group_get_num_notes(sv_note_group_t* group);
/* This getter and sv_note_group_get_note_direct return a borrowed Note at a
 * zero-based index. Do not free the returned pointer. Keep the group/Note
 * alive during the call and subsequent use; removal or project replacement
 * invalidates it. Live reads synchronously dispatch to GUI, check receiver
 * and child types and use the host's synchronized collection lookup. NULL,
 * negative/out-of-range index or an unavailable read returns NULL. */
sv_note_t*  sv_note_group_get_note(sv_note_group_t* group, int index);
/* Live add requires a detached Note and sorts by host onset/duration order.
 * Remove takes a zero-based index. Both run on GUI with session notification
 * and host history; unfinished Note edits return NOT_READY, invalid receiver
 * types/attached add return INVALID_ARG, invalid index returns OUT_OF_RANGE
 * (negative INVALID_ARG), NULL inputs return NULL_PTR. An implicit session
 * finishes; an explicit session remains active. Removal destroys the Note;
 * undo/redo can create replacements, so reacquire through the group. The
 * offline mock's ownership/history simulation is not live lifetime proof. */
sv_error_t  sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note);
sv_error_t  sv_note_group_remove_note(sv_note_group_t* group, int index);
sv_note_group_t* sv_track_get_main_group(sv_track_t* track);

/* --- NoteGroupReference Operations --- */
/* Reference offsets, Track bounced/muted/solo and Mixer gain/pan getters in
 * the live backend synchronously read on GUI after receiver type checks.
 * Keep the model alive throughout the call. NULL or an unavailable/invalid
 * receiver returns zero/false; these scalar APIs have no separate error out. */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref);
int64_t          sv_group_ref_get_time_offset(sv_group_ref_t* ref);
/* Signed blick offsets are supported. Live setters open an undo record and finish
 * an implicit session; an explicitly opened session remains caller-owned. */
sv_error_t       sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick);
double           sv_group_ref_get_pitch_offset(sv_group_ref_t* ref);
/* Finite int32-range semitones; fractional values truncate toward zero like the host. */
sv_error_t       sv_group_ref_set_pitch_offset(sv_group_ref_t* ref, double offset_semitones);

/* --- Track Operations --- */
/* Live: creates a detached Track with embedded main group/ref, NULL name means
 * empty. UTF-8 is copied; failure returns NULL. SDK retains its native owner
 * until successful project_add_track or session disposal (end, failed eval,
 * project replacement). finish keeps it alive. Dispose or attach before ending
 * that environment; do not free the pointer. After attachment it is borrowed
 * from Project and removal/undo/replacement may invalidate it. Mock allocation
 * lifetime remains reset-owned; it is not evidence of native object support. */
sv_track_t* sv_track_create(const char* name);
const char* sv_track_get_name(sv_track_t* track);
sv_error_t  sv_track_set_name(sv_track_t* track, const char* name);
/* Zero-based position in the parent; a valid detached Track returns -1.
 * Project track count, Track index/group counts and NoteGroup note counts
 * dispatch to GUI and check the receiver type in the live backend. Keep
 * the object alive throughout the call; NULL/unavailable reads return0.
 * Track group counts include the embedded main reference. These counts have
 * no arbitrary SDK size cutoff; inconsistent/unrepresentable state returns0. */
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
/* Borrowed UTF-8; do not free. Copy before another get_type call, destruction
 * of the curve, or caller thread/fiber exit. Returns "" on failure. */
const char* sv_automation_get_type(sv_automation_t* auto_curve);
/* Mirrors the official point list. Returns 0 on failure or an empty list.
 * During an edit with every point selected the host can return an empty
 * list although selected points remain; zero does not prove model emptiness. */
int         sv_automation_get_points_count(sv_automation_t* auto_curve);
/* Zero-based index. Negative indices/NULL args: INVALID_ARG; index >= count:
 * OUT_OF_RANGE. Uses the same official list (and edit limitation) as count.
 * Failure leaves out_point unchanged. Live reads dispatch to GUI. */
sv_error_t  sv_automation_get_point(sv_automation_t* auto_curve, int index, sv_auto_point_t* out_point);
/* Add a key or update its existing value in signed blick order. Values must
 * be finite and within this curve's definition range; otherwise INVALID_ARG.
 * Stored values have float precision. NULL: NULL_PTR. Live dispatches to GUI
 * and rejects unfinished parent/selection edits with NOT_READY. */
sv_error_t  sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value);
/* Zero-based index in the official point list; resolved and removed in one
 * GUI callback. Negative: INVALID_ARG; index >= count: OUT_OF_RANGE;
 * NULL: NULL_PTR. Same pending-edit rejection as add. */
sv_error_t  sv_automation_remove_point(sv_automation_t* auto_curve, int index);

/* --- TimeAxis & Meter Operations --- */
/* Live count/entry reads synchronously dispatch to GUI and validate TimeAxis.
 * Keep the model alive. Counts return zero on failure, with no SDK size cap.
 * Entries use zero-based indices. NULL args, a negative index or an invalid
 * receiver: INVALID_ARG; index >= valid count: OUT_OF_RANGE; unavailable
 * dispatch/storage or inconsistent state: NOT_READY. Failure leaves out_mark
 * unchanged. The caller must supply a valid writable output on success. */
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project);
int            sv_timeaxis_get_tempo_count(sv_timeaxis_t* timeaxis);
sv_error_t     sv_timeaxis_get_tempo(sv_timeaxis_t* timeaxis, int index, sv_tempo_mark_t* out_mark);
sv_error_t     sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm);
/** Live preserves at least one tempo mark. Removing the sole existing mark
 * returns NOT_READY before undo/session mutation; an absent key stays a
 * successful no-op. This protects host consumers that require a mark. */
sv_error_t     sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick);
int            sv_timeaxis_get_meter_count(sv_timeaxis_t* timeaxis);
sv_error_t     sv_timeaxis_get_meter(sv_timeaxis_t* timeaxis, int index, sv_meter_mark_t* out_mark);
sv_error_t     sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int measure, int num, int den);
/** Live preserves at least one meter mark, with the same NOT_READY/absent-key
 * policy as tempo removal. The key is a measure index, not a blick. */
sv_error_t     sv_timeaxis_remove_meter_mark(sv_timeaxis_t* timeaxis, int measure);

/* --- Project & History Operations --- */
/* Borrowed UTF-8 SDK copy in the live backend. Do not free. Copy before the
 * next successful file-name call on this thread/fiber or caller exit. The
 * copy survives host project replacement; NULL/failure returns "". */
const char* sv_project_get_file_name(sv_project_t* project);
/* Live reads validate Project and compute native reference/clip/audio extent
 * on GUI. Keep Project alive throughout the call. NULL/failure returns0. */
int64_t     sv_project_get_duration(sv_project_t* project);
int         sv_project_get_track_count(sv_project_t* project);
/* This getter, project_get_time_axis, track_get_group_ref/main_group/mixer,
 * and group_ref_get_target return borrowed host models. Do not free them;
 * keep receiver and child alive throughout the call and subsequent use.
 * Removal/project replacement can invalidate them. Live navigation checks
 * receiver and child types synchronously on GUI; array indices are zero-based.
 * NULL, invalid index/type or an unavailable read returns NULL. */
sv_track_t* sv_project_get_track(sv_project_t* project, int track_index);
/* Live appends a detached Track to the active Project through the official
 * method. Extra references must identify groups in that Project's library.
 * NULL -> NULL_PTR; wrong type/already attached -> INVALID_ARG; foreign Project
 * or missing library target -> OUT_OF_PROJECT. Implicit session is finished;
 * explicit session remains active. Attachment records native undo. */
sv_error_t  sv_project_add_track(sv_project_t* project, sv_track_t* track);
/* Live: checked GUI removal from the current project, zero-based index.
 * NULL project/negative index/wrong type: INVALID_ARG; index>=count:
 * OUT_OF_RANGE; unavailable dispatch/selected/current Track: NOT_READY.
 * Removing the current Track requires a remaining vocal Track; otherwise
 * NOT_READY avoids a fatal host notification boundary without mutation. Build
 * 131585's Delete Track menu also disables a vocal target when only one vocal
 * Track remains. This structural limit does not become ready by waiting.
 * The SDK does not offer a successful zero-vocal transition here. Explicit
 * sessions stay open; an implicit session is finished. Removed model pointers
 * become invalid. Undo reconstructs models: reacquire pointers and UUIDs. */
sv_error_t  sv_project_remove_track(sv_project_t* project, int track_index);
/* Live history operations resolve Project and run synchronously on the GUI
 * thread. new_undo_record marks the next recorded action as a new transaction;
 * it neither records an action nor flushes model notifications. NULL returns
 * NULL_PTR, a readable wrong receiver INVALID_ARG, unavailable manager/slot or
 * GUI dispatch NOT_READY. undo/redo preserve the native boolean result;
 * rejected receivers, unavailable state/dispatch or no history return false.
 * Keep the Project alive for the entire call. */
sv_error_t  sv_project_new_undo_record(sv_project_t* project);
bool        sv_project_undo(sv_project_t* project);
bool        sv_project_redo(sv_project_t* project);

/** Load an .svp project through the host's native open path on the GUI thread.
 *  Replaces the current project without saving it and without any prompt;
 *  use only disposable host state. Ends the SDK session first (finishing it
 *  if active), releasing its environment and untransferred factory objects.
 *  Discard borrowed model pointers across replacement. NULL/empty path returns
 *  NULL_PTR; invalid UTF-8, >=512 bytes, non-.svp, missing/directory paths:
 *  INVALID_ARG before GUI dispatch. Keep the NUL-terminated path alive until return.
 *  SV_OK means the native call completed; read back filename/content to confirm
 *  loading. Legacy/corrupt-file conversion/error UI is outside this workflow.
 *  GUI/document unavailable: NOT_READY; session cleanup errors propagate.
 *  The RPC open endpoint also resets its bridge handles. Mock: UNSUPPORTED. */
sv_error_t  sv_open_project(const char* utf8_path);

/* --- MainEditorView Navigation & Selection --- */
/* Live: synchronous GUI navigation through official setters. NULL editor uses
 * the active main editor. NULL target: NULL_PTR; wrong type: INVALID_ARG;
 * target outside current project: OUT_OF_PROJECT; unavailable GUI/env:
 * NOT_READY (or the session error). Group selection can switch its track.
 * Track selection lets the host choose its current group. The SDK adds no
 * undo boundary; native navigation can finalize pre-existing edits.
 * The host can ignore instrumental-track activation; an
 * instrumental group request can focus the current vocal track's main group.
 * SV_OK means the official setter returned; inspect current selection when
 * that host limitation matters. Keep view and target alive until return. */
sv_error_t      sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track);
sv_error_t      sv_editor_set_current_group(sv_editor_t* editor, sv_group_ref_t* group_ref);
/* Borrowed current selection, or NULL. Live reads check Editor and child
 * types on GUI. Keep the view/models alive during the call and later use. */
sv_track_t*     sv_editor_get_current_track(sv_editor_t* editor);
sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor);

/* --- TrackMixer & DSP Control --- */
double      sv_mixer_get_gain_db(sv_mixer_t* mixer);
/** Accepts finite decibels in [-24, 24]; rejects rather than clamps. */
sv_error_t  sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db);
double      sv_mixer_get_pan(sv_mixer_t* mixer);
sv_error_t  sv_mixer_set_pan(sv_mixer_t* mixer, double pan);
/** Legacy schema cannot represent official FX: live returns UNSUPPORTED. */
sv_error_t  sv_mixer_get_fx_params(sv_mixer_t* mixer, sv_fx_params_t* out_params);
sv_error_t  sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params);
/* Initialize the legacy SDK value only; NULL is a no-op. All effects start
 * disabled. These compatibility defaults are not the host's complete FX
 * template and do not make the legacy live get/set supported. */
void        sv_fx_params_init_defaults(sv_fx_params_t* params);
/** Complete value snapshot; caller owns all output, with no borrowed pointers.
 * Live performs type validation, official getter and owned-result cleanup on
 * GUI. NULL -> NULL_PTR; wrong type -> INVALID_ARG; unavailable dispatch/env
 * -> NOT_READY; malformed/unknown result schema -> INTERNAL. Output is unchanged
 * on error. Model must remain alive throughout the synchronous call.
 * Mock does not model this complete schema and returns UNSUPPORTED.
 * This getter does not finish an active session or change model/history.
 * If no environment exists, it begins and retains one; the caller's session
 * lifecycle must finish/end it after the last read. */
sv_error_t  sv_mixer_get_fx_params_v2(sv_mixer_t* mixer, sv_fx_params_v2_t* out_params);
/** Replace all FX parameters through the official undoable setter on GUI.
 * Accepts the same v2 representation as the getter; translates setter keys,
 * filter objects and reverb type internally. Values must be finite. Ranges:
 * room size [5,30], reflectionGain [-15,15]; positionX/Y within finite float32;
 * filter freq [25,19500], gain [-24,24], q [.1,18]; lowShelf freq [20,20000],
 * gain [-24,24]; compressor attack [0,.5], ratio [1,40], threshold [-70,12];
 * reverb preDelay [0,.2], decay [.1,10], dryWetRatio [0,1], type CLEAN..ROOM.
 * Exact float32 projections of interval endpoints are also valid, allowing
 * getter-to-setter roundtrips. Other out-of-range/NaN/Inf values -> INVALID_ARG
 * before host mutation. Native float32 storage determines readback precision.
 * NULL -> NULL_PTR; wrong object type -> INVALID_ARG; pending mixer edits or
 * unavailable dispatch -> NOT_READY. Model must stay alive during the call.
 * A successful call records one undo action, even for equal values. Finishes
 * notifications only for its implicit session; explicit sessions stay open.
 * Mock does not model this schema and returns UNSUPPORTED for valid inputs. */
sv_error_t  sv_mixer_set_fx_params_v2(sv_mixer_t* mixer, const sv_fx_params_v2_t* in_params);

/* --- PlaybackControl & Transport --- */
sv_playback_status_t sv_playback_get_status(sv_playback_t* playback);
double               sv_playback_get_playhead(sv_playback_t* playback);
sv_error_t           sv_playback_play(sv_playback_t* playback);
sv_error_t           sv_playback_pause(sv_playback_t* playback);
/* Seek requires finite nonnegative seconds. The live backend also rejects
 * positions outside its current sample counter's signed 64-bit range.
 * It uses the host transport notification path without adding a model undo
 * boundary; an explicit caller session remains active. */
sv_error_t           sv_playback_seek(sv_playback_t* playback, double seconds);

/* --- Acoustic Inference & F0 Trajectory Sampling --- */
/* Sample the host's computed pitch on the inclusive project-timeline interval,
 * stepping from blick_begin, returning at most max_samples points. Both model
 * handles are required; group_ref must belong to the current project. Native
 * samples use semitones; an unvoiced element has hasVoice=false and pitch=0.
 * An unavailable/incomplete computation returns NOT_READY, never Note pitch.
 * Native sample count is int32; larger requests return OUT_OF_RANGE. Zero
 * capacity succeeds with count0. All pointers remain required. Failures leave
 * both outputs unchanged. Read sessions are retained like other live getters;
 * caller finishes/ends its session after its reads. No synthesis is started.
 * The offline mock provides a synthetic waveform, not acoustic host parity. */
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

/* --- Musical Theory, Physical Units & SSE Calculations ---
 * Both backends follow build 131585 numeric operation order. Pitch/frequency
 * inputs and results narrow to float32; nonpositive frequency gives IEEE
 * -Inf/NaN. BPM is used as supplied, including zero/negative values.
 * Integer conversions truncate; nonfinite/out-of-int64 results give INT64_MIN.
 * These constant-BPM helpers do not integrate a project's tempo map. */
double  sv_pitch_to_freq(double pitch);
double  sv_freq_to_pitch(double freq);
int64_t sv_seconds_to_blick(double seconds, double bpm);
double  sv_blick_to_seconds(int64_t blick, double bpm);
int64_t sv_quarter_to_blick(double quarters);
double  sv_blick_to_quarter(int64_t blick);
/* Rounded quotient, NOT a grid-aligned blick. Nonzero units preserve the
 * host's asymmetric negative rounding and 64-bit wrap. For unit=0 the SDK
 * retains its input-return fallback; native unit0 can divide by zero. */
int64_t sv_blick_round_div(int64_t val, int64_t unit);

/* --- Voice Database Enumeration ---
 * PROJECT-REFERENCED bindings, not an installed-inventory proof: the
 * resolver reads effective descriptors, including reference inheritance; a project
 * can reference voicebanks that are not installed (user-corrected
 * 2026-10-18). vdbUri mirrors the database name in this build. The host's
 * installed/activated inventory needs separate verified host-state evidence;
 * nothing here claims installation. The mock lists
 * its project bindings and additionally accepts its simulated catalogue in
 * sv_is_voice_valid. Enumeration visits tracks in order, main Ref then extra
 * Refs, deduplicating by exact database name; first descriptor wins. Count is
 * complete, without a fixed internal result limit. Count/scan return a
 * nonnegative count or a negative sv_error_t. Scan requires non-NULL output
 * and positive capacity; insufficient capacity returns SV_ERR_OUT_OF_RANGE
 * without changing output. Other failures also preserve output; successful
 * scans write only the returned elements. Live validity means exact project
 * binding-name membership; NULL/empty, errors and nonmembers return false.
 * RV build131585 project-singers-v1/fixed-live-v2 + fixed-replay-v3:
 * sample11 tracks/42 references/five names verified through GUI and worker C
 * calls against the saved file. >16/extra-only/error paths have isolated core
 * coverage, not live sample proof. Signatures/record layouts unchanged. */
int        sv_singers_get_project_count(void);
int        sv_singers_scan_project(sv_singer_info_t* out_singers, int max_singers);
bool       sv_is_voice_valid(const char* vdb_uri);

/* Registered local databases, independent of project bindings and online
 * catalogue entries. One record per database, using its preferred initialized
 * local version. language is the registered metadata's language names joined
 * by commas in host order; pitchRange is its descriptive range String (empty
 * when unspecified). These are not effective phoneme language or synthesis
 * bounds. Oversized metadata fails without truncating output. Live vdbUri is
 * the exact database name; version is the host's
 * version identifier (for example "201"), not a Studio version number.
 * An absent/unpopulated manager or unavailable preferred version returns
 * SV_ERR_NOT_READY. This queries existing host state; it never initializes a
 * database, refreshes account state, reads licensing files or validates a license.
 * Count/scan and output-preservation rules match the project queries above.
 * The mock returns its explicit simulated catalogue, not machine inventory. */
int        sv_singers_get_installed_count(void);
int        sv_singers_scan_installed(sv_singer_info_t* out_singers, int max_singers);

/* Copy the effective seven-field descriptor of one currently preferred,
 * initialized local version. Use the exact name/version from installed scan;
 * version is opaque, with no semantic-version normalization or older-version
 * selection. Both keys must be nonempty UTF-8, shorter than64/32 bytes.
 * NULL keys/output => NULL_PTR; invalid keys, no match or multiple matches =>
 * INVALID_ARG; unavailable/busy/unpopulated registry => NOT_READY. Every failure
 * preserves *out. Query-only: no project session, initialization or refresh.
 * The mock uses its explicit simulated catalogue. This query does not validate
 * a license. Pass a successful result to the existing database setters. */
sv_error_t sv_singers_get_installed_database(const char* name, const char* version,
                                            sv_database_desc_t* out);

/* --- Track & NoteGroup Voice Assignment --- */
/* Field mask for *_set_voice_fields: bit set = write that field. The official
 * host applies only params present in the request; set_voice writes all.
 * SDK rejects spacing outside0.5..2 and consonant outside0..2 (including
 * infinities), and singers outside1..16. Only selected numeric fields are checked
 * before invoking the host, rather than silently applying its clamps. First
 * five floats are passed through, including NaN/Inf; no UI-slider bounds are
 * imposed. NaNs follow native conversion and may quiet/change NaN payloads.
 * vdbUri must terminate within its fixed buffer; nonempty is an exact effective
 * database-name assertion, never a binding change. vocalMode is not written.
 * RV build131585 voice-setters-v1/live-v2 + sdk-replay-v2: all four APIs,
 * main/extra refs,14 writes,13 refusals,42 history operations. Generic
 * dictionaries, all NaN payloads/Inf on the host, arbitrary pending/stale/
 * foreign objects and audible synthesis are outside this evidence. */
#define SV_VOICE_F_LOUDNESS     0x01u
#define SV_VOICE_F_TENSION      0x02u
#define SV_VOICE_F_BREATHINESS  0x04u
#define SV_VOICE_F_GENDER       0x08u
#define SV_VOICE_F_TONE_SHIFT   0x10u
#define SV_VOICE_F_SINGERS      0x20u
#define SV_VOICE_F_SPACING      0x40u
#define SV_VOICE_F_CONSONANT    0x80u
#define SV_VOICE_F_ALL          0xFFu
/* Reads copy a typed snapshot on the GUI thread. Unset acoustic floats remain
 * NaN; strings are UTF-8. NULL input/output => NULL_PTR; wrong live type =>
 * INVALID_ARG; unavailable dispatch/data => NOT_READY; strings too long for
 * these fixed fields => UNSUPPORTED. Every failure leaves output unchanged.
 * RV build131585 voice-c-v1/sdk-live-v1, sdk-replay-v1: sample Track/Ref
 * reads and NULL/wrong-type refusals verified; arbitrary stale handles and
 * all string boundaries on the host remain outside this evidence. */
sv_error_t sv_group_ref_get_voice(sv_group_ref_t* ref, sv_voice_info_t* out_voice);
sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice);
/** Writes only the masked fields; unset fields keep host defaults (NaN). */
sv_error_t sv_group_ref_set_voice_fields(sv_group_ref_t* ref, const sv_voice_info_t* in_voice, uint32_t mask);
sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out_voice);
sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice);
sv_error_t sv_track_set_voice_fields(sv_track_t* track, const sv_voice_info_t* in_voice, uint32_t mask);
/* Reads the effective descriptor, resolving non-main reference inheritance.
 * Empty local name inherits the main descriptor; nonempty language override
 * replaces both override strings. Version "-2" inherits/normalizes to "-1".
 * This binding read does not establish installed or activated voicebanks. */
sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref, sv_database_desc_t* out);
/** Binds the descriptor through the host's undoable assignment; the
 *  descriptor must come from a known-good binding (e.g. another ref).
 *  All seven UTF-8 fields must terminate within their respective arrays;
 *  name must be nonempty. NULL => NULL_PTR, malformed data/wrong live type
 *  => INVALID_ARG, unavailable dispatch or pending parent => NOT_READY.
 *  Track resolves mainRef in the same GUI callback. Only implicit sessions
 *  are finished. Native equal descriptors are a no-op, including history.
 *  Installation/activation and audible synthesis are not validated here.
 *  RV build131585 database-setters-v1/live-v1 + sdk-replay-v1: Track/main/extra,
 *  4 binds,8 no-ops,12 history steps,20 refusals and restored42 descriptors.
 *  Stale/foreign/detached, all text limits and live pending states unproved. */
sv_error_t sv_group_ref_set_database(sv_group_ref_t* ref, const sv_database_desc_t* in);
sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* out);
sv_error_t sv_track_set_database(sv_track_t* track, const sv_database_desc_t* in);

/* --- Script Session Model ---
 * Live lifecycle operations dispatch synchronously to the GUI thread.
 * begin activates/reuses an SDK-owned script environment; nested begin is
 * idempotent. finish notifies its observer and leaves the environment alive;
 * end finishes an active session then disposes it. The SDK commit counter is
 * bookkeeping, not proof of model changes or repaint. Explicit sessions remain
 * caller-owned; finish on an inactive session returns NOT_INITIALIZED. */
sv_error_t sv_session_begin(void);
sv_error_t sv_session_finish(void);
sv_error_t sv_session_end(void);
bool       sv_session_is_active(void);
int        sv_session_commit_count(void);

/* --- Main GUI Thread Dispatcher --- */
void*      sv_session_env(void);          /* live IScriptEnvironment object */
void*      sv_session_document(void);     /* backend document object, or NULL */
sv_error_t sv_session_wire(void);        /* resolve current document into an existing environment */
/* Borrow NUL-terminated UTF-8 through the synchronous call; no truncation.
 * NULL/empty/invalid UTF-8 returns INVALID_ARG. Compilation/runtime callback
 * errors return INTERNAL. Successful source may explicitly finish the session;
 * otherwise its caller must finish/end it. A script error disposes the failed
 * environment after the native source call returns, without a finish callback;
 * the next eval creates a fresh Lua environment. This does not roll back model
 * changes made before the error. Native script errors do not open a host modal
 * dialog through this SDK observer. */
sv_error_t sv_session_eval(const char* lua_source);

/* --- Verified live note chain (direct C-side access, no engine calls) --- */
int             sv_track_get_num_group_refs(sv_track_t* track);
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index);
int             sv_note_group_get_num_notes_direct(sv_note_group_t* group);
sv_note_t*      sv_note_group_get_note_direct(sv_note_group_t* group, int note_index);
sv_error_t      sv_note_set_pitch_direct(sv_note_t* note, int pitch);

/* Live: returns true after cb finishes on the host GUI thread, exactly once.
 * This reports callback completion; cb must report its own operation result.
 * NULL cb returns false. A pending request may be cancelled after 30 seconds;
 * A request cancelled before starting returns false and cannot execute later.
 * Once cb starts this synchronous call waits for it even past that deadline.
 * cb and param are borrowed until return; the caller may then release them.
 * The offline mock invokes non-NULL cb inline on its caller thread. */
bool sv_run_on_main_thread(void (*cb)(void*), void* param);

#ifdef __cplusplus
}
#endif

#endif /* SV_SDK_H */
