/* Layer 1 - object graph navigation & field access */
#include "sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include "sv_caller_text.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <limits.h>

/* Count/index reads share one synchronous GUI boundary. Returned model
 * pointers and their lifetime are a separate navigation audit. */
typedef enum { NAV_PROJECT_COUNT, NAV_TRACK_COUNT, NAV_NOTE_COUNT, NAV_TRACK_INDEX } NavScalarOp;
typedef struct { void* object; NavScalarOp operation; int value; } NavScalarRead;
static void nav_scalar_main(void* parameter) {
    NavScalarRead* read = (NavScalarRead*)parameter;
    bool project = read->operation == NAV_PROJECT_COUNT;
    bool group = read->operation == NAV_NOTE_COUNT;
    size_t span = project ? SV_PROJECT_ACCESS_BYTES : group ? SV_GROUP_ACCESS_BYTES : SV_TRACK_ACCESS_BYTES;
    uintptr_t type = project ? SV_TD_PROJECT : group ? SV_TD_NOTE_GROUP : SV_TD_TRACK;
    if (!sv_is_host_object(read->object, span)) return;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(read->object, 0,
                   (void*)SV_TD_NESTED_OBJECT, (void*)type, 0);
    if (!typed || !sv_memory_readable(typed, span)) return;
    if (read->operation == NAV_TRACK_INDEX) {
        /* Replicate the official generic index receiver adjustment after
         * requiring Track, then query its provider with both ABI arguments. */
        void* indexed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(typed, 0,
                         (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_PARENT_OBJECT, 0);
        if (!indexed || !sv_memory_readable(indexed, SV_NESTED_FIELD_INDEX_PROVIDER + sizeof(uintptr_t))) return;
        void* provider = *(void**)((uintptr_t)indexed + SV_NESTED_FIELD_INDEX_PROVIDER);
        if (!provider) { read->value = -1; return; }
        if (!sv_is_host_object(provider, sizeof(uintptr_t))) return;
        uintptr_t table = *(uintptr_t*)provider;
        if (!sv_memory_readable((void*)table, (SV_INDEX_PROVIDER_SLOT_INDEX+1)*sizeof(uintptr_t))) return;
        uintptr_t method = ((uintptr_t*)table)[SV_INDEX_PROVIDER_SLOT_INDEX];
        if (!sv_memory_readable((void*)method, 1)) return;
        read->value = ((SvHostIndexProviderFn)method)(provider, indexed);
        return;
    }
    size_t field = project ? SV_PROJECT_FIELD_TRACK_COUNT : group ? SV_GROUP_FIELD_NOTE_COUNT : SV_TRACK_FIELD_REF_COUNT;
    int32_t count = *(const int32_t*)((uintptr_t)typed + field);
    if (count < 0) return;
    if (!project && !group) {
        /* Embedded main ref adds one. No arbitrary 4096 limit; reject an
         * unrepresentable/inconsistent total without signed overflow. */
        if (count == INT_MAX) return;
        count++;
    }
    read->value = count;
}

static int nav_scalar_read(void* object, NavScalarOp operation) {
    if (!object) return 0;
    NavScalarRead read = {.object = object, .operation = operation};
    return sv_run_on_main_thread(nav_scalar_main, &read) ? read.value : 0;
}

int sv_project_get_track_count(sv_project_t* project) {
    /* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
     * signed int32 CC, no4096 cap; sample11, GUI/Project RTTI and worker
     * dispatch verified. Huge counts only covered by isolated boundary tests. */
    return nav_scalar_read(project, NAV_PROJECT_COUNT);
}

/* Borrowed model navigation belongs to one synchronous GUI boundary. The
 * caller must keep the relevant model graph alive during and after lookup. */
typedef enum { NAV_TRACK, NAV_REF, NAV_TARGET, NAV_MAIN_GROUP, NAV_MIXER, NAV_AXIS,
               NAV_EDITOR_TRACK, NAV_EDITOR_REF } NavPointerOp;
typedef struct { void* object; int index; NavPointerOp operation; void* result; } NavPointerRead;

static void* nav_typed(void* object, uintptr_t type, size_t span) {
    if (!sv_is_host_object(object, span)) return NULL;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(object, 0,
                  (void*)SV_TD_NESTED_OBJECT, (void*)type, 0);
    return typed && sv_memory_readable(typed, span) ? typed : NULL;
}

static void* nav_array_entry(uintptr_t array, int index) {
    if (!array || index < 0 || (size_t)index > (UINTPTR_MAX - array) / sizeof(uintptr_t)) return NULL;
    uintptr_t slot = array + (size_t)index * sizeof(uintptr_t);
    /* Check the complete selected slot, not merely the first array element.
     * This is a readability guard; the model owner still supplies lifetime. */
    return sv_memory_readable((void*)slot, sizeof(uintptr_t)) ? *(void**)slot : NULL;
}

static void* nav_track_ref(void* track, int index) {
    int32_t extras = *(const int32_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT);
    if (extras < 0 || extras == INT_MAX || index > extras) return NULL;
    if (index == 0) return (void*)((uintptr_t)track + SV_TRACK_FIELD_MAIN_REF);
    return nav_array_entry(*(const uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY), index - 1);
}

static void nav_pointer_main(void* parameter) {
    NavPointerRead* read = (NavPointerRead*)parameter;
    void* parent;
    void* child = NULL;
    uintptr_t type;
    size_t span;
    if (read->operation == NAV_TRACK || read->operation == NAV_AXIS) {
        parent = nav_typed(read->object, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
        if (!parent) return;
        if (read->operation == NAV_TRACK) {
            int32_t count = *(const int32_t*)((uintptr_t)parent + SV_PROJECT_FIELD_TRACK_COUNT);
            if (count < 0 || read->index >= count) return;
            child = nav_array_entry(*(const uintptr_t*)((uintptr_t)parent + SV_PROJECT_FIELD_TRACK_ARRAY), read->index);
            type = SV_TD_TRACK; span = SV_TRACK_ACCESS_BYTES;
        } else {
            child = (void*)((uintptr_t)parent + SV_PROJECT_FIELD_TIMEAXIS);
            type = SV_TD_TIMEAXIS; span = SV_TIMEAXIS_ACCESS_BYTES;
        }
    } else if (read->operation == NAV_EDITOR_TRACK || read->operation == NAV_EDITOR_REF) {
        parent = nav_typed(read->object, SV_TD_MAIN_EDITOR, SV_EDITOR_ACCESS_BYTES);
        if (!parent) return;
        bool track = read->operation == NAV_EDITOR_TRACK;
        child = *(void**)((uintptr_t)parent + (track ? SV_EDITOR_FIELD_CURRENT_TRACK : SV_EDITOR_FIELD_CURRENT_GROUP));
        type = track ? SV_TD_TRACK : SV_TD_GROUP_REF;
        span = track ? SV_TRACK_ACCESS_BYTES : SV_REF_ACCESS_BYTES;
    } else if (read->operation == NAV_TARGET) {
        parent = nav_typed(read->object, SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES);
        if (!parent) return;
        child = *(void**)((uintptr_t)parent + SV_REF_FIELD_GROUP);
        type = SV_TD_NOTE_GROUP; span = SV_GROUP_ACCESS_BYTES;
    } else {
        parent = nav_typed(read->object, SV_TD_TRACK, SV_TRACK_ACCESS_BYTES);
        if (!parent) return;
        if (read->operation == NAV_MIXER) {
            child = (void*)((uintptr_t)parent + SV_TRACK_FIELD_MIXER);
            type = SV_TD_MIXER; span = SV_MIXER_ACCESS_BYTES;
        } else if (read->operation == NAV_MAIN_GROUP) {
            void* ref = nav_typed(nav_track_ref(parent, 0), SV_TD_GROUP_REF, SV_REF_ACCESS_BYTES);
            if (!ref) return;
            child = *(void**)((uintptr_t)ref + SV_REF_FIELD_GROUP);
            type = SV_TD_NOTE_GROUP; span = SV_GROUP_ACCESS_BYTES;
        } else {
            child = nav_track_ref(parent, read->index);
            type = SV_TD_GROUP_REF; span = SV_REF_ACCESS_BYTES;
        }
    }
    read->result = nav_typed(child, type, span);
}

static void* nav_pointer_read(void* object, int index, NavPointerOp operation) {
    if (!object || ((operation == NAV_TRACK || operation == NAV_REF) && index < 0)) return NULL;
    NavPointerRead read = {.object = object, .index = index, .operation = operation};
    return sv_run_on_main_thread(nav_pointer_main, &read) ? read.result : NULL;
}

sv_track_t* sv_project_get_track(sv_project_t* project, int index) {
    /* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1 uses navigation-v1/static-v2:
     * Project C0/CC pointer array with zero-based C index. The complete read
     * stays on GUI, validates Project/Track and the selected pointer slot.
     *11 file/official Tracks match both C callers, worker casts onGUI32696;
     * indices/NULL/wrong type reject. No model retention/stale-pointer guarantee. */
    return (sv_track_t*)nav_pointer_read(project, index, NAV_TRACK);
}

sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project) {
    /* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1:
     * embedded Project+48h; official/file tempo list and C pointer match.
     * Project/TimeAxis worker RTTI onGUI32696; borrowed with Project. */
    return (sv_timeaxis_t*)nav_pointer_read(project, 0, NAV_AXIS);
}

sv_track_t* sv_editor_get_current_track(sv_editor_t* editor) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}:
     * canonical Editor+260h; both C callers agree with official selection,
     * worker Editor/Track RTTI onGUI34760; NULL/wrong receiver reject.
     * Borrowed selection, no serialized selection or deletion-lifetime proof. */
    return (sv_track_t*)nav_pointer_read(editor, 0, NAV_EDITOR_TRACK);
}

sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}:
     * canonical Ref*+268h; worker Editor/Ref checks onGUI34760, target UUID
     * readback agrees with file. NULL/wrong receiver reject. Borrowed;
     * no serialized selection, selection-change or deletion-lifetime proof. */
    return (sv_group_ref_t*)nav_pointer_read(editor, 0, NAV_EDITOR_REF);
}

typedef struct { sv_project_t* project; int64_t duration; } ProjectDurationRead;
static void project_duration_main(void* parameter) {
    ProjectDurationRead* read = (ProjectDurationRead*)parameter;
    void* project = nav_typed(read->project, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
    if (project) read->duration = ((SvHostProjectDurationFn)SV_VA_PROJECT_DURATION_NATIVE)(project);
}

int64_t sv_project_get_duration(sv_project_t* project) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}:
     * int64(Project*), type/span/call onGUI34760. All42 Ref ends match file
     * clip/last-note/audio oracle (audio tolerance1blick);249182796800 total.
     * NULL/wrong type reject. Saved sample, not transient/overflow coverage. */
    if (!project) return 0;
    ProjectDurationRead read = {.project = project};
    return sv_run_on_main_thread(project_duration_main, &read) ? read.duration : 0;
}

/* One GUI callback owns receiver adjustment, optional embedded child check,
 * and the scalar read. Returning a Mixer pointer to a worker first would
 * leave the subsequent field read outside that boundary. Borrowed objects
 * must remain alive; no point-in-time guard can validate a deleted model.
 * RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}:
 * seven C exports,139 sample positions/292 calls incl14 rejections;161
 * normal worker casts on GUI. No transient-edit, deletion or audio proof. */
typedef enum {
    MODEL_REF_TIME, MODEL_REF_PITCH, MODEL_TRACK_BOUNCED,
    MODEL_TRACK_MUTED, MODEL_TRACK_SOLO, MODEL_MIXER_GAIN, MODEL_MIXER_PAN
} ModelScalarOp;
typedef union { int64_t integer; double real; } ModelScalarValue;
typedef struct { void* object; ModelScalarOp operation; ModelScalarValue value; } ModelScalarRead;

static void model_scalar_main(void* parameter) {
    ModelScalarRead* read = (ModelScalarRead*)parameter;
    bool ref = read->operation == MODEL_REF_TIME || read->operation == MODEL_REF_PITCH;
    bool mixer = read->operation == MODEL_MIXER_GAIN || read->operation == MODEL_MIXER_PAN;
    void* typed = nav_typed(read->object,
                           ref ? SV_TD_GROUP_REF : mixer ? SV_TD_MIXER : SV_TD_TRACK,
                           ref ? SV_REF_ACCESS_BYTES : mixer ? SV_MIXER_ACCESS_BYTES : SV_TRACK_ACCESS_BYTES);
    if (!typed) return;
    if (read->operation == MODEL_TRACK_MUTED || read->operation == MODEL_TRACK_SOLO) {
        typed = nav_typed((void*)((uintptr_t)typed + SV_TRACK_FIELD_MIXER),
                          SV_TD_MIXER, SV_MIXER_ACCESS_BYTES);
        if (!typed) return;
    }
    switch (read->operation) {
    case MODEL_REF_TIME:
        read->value.integer = *(const int64_t*)((uintptr_t)typed + SV_REF_FIELD_TIME_OFFSET); break;
    case MODEL_REF_PITCH:
        read->value.integer = *(const int32_t*)((uintptr_t)typed + SV_REF_FIELD_PITCH_OFFSET); break;
    case MODEL_TRACK_BOUNCED:
        read->value.integer = *(const uint8_t*)((uintptr_t)typed + SV_TRACK_FIELD_BOUNCED) != 0; break;
    case MODEL_TRACK_MUTED:
        read->value.integer = *(const uint8_t*)((uintptr_t)typed + SV_MIXER_FIELD_MUTED) != 0; break;
    case MODEL_TRACK_SOLO:
        read->value.integer = *(const uint8_t*)((uintptr_t)typed + SV_MIXER_FIELD_SOLO) != 0; break;
    case MODEL_MIXER_GAIN:
        read->value.real = *(const double*)((uintptr_t)typed + SV_MIXER_FIELD_GAIN); break;
    case MODEL_MIXER_PAN:
        read->value.real = *(const double*)((uintptr_t)typed + SV_MIXER_FIELD_PAN); break;
    }
}

static ModelScalarValue model_scalar_read(void* object, ModelScalarOp operation) {
    ModelScalarRead read = {.object = object, .operation = operation};
    if (object && sv_run_on_main_thread(model_scalar_main, &read)) return read.value;
    return (ModelScalarValue){0};
}

double sv_mixer_get_gain_db(sv_mixer_t* mixer) {
    /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}:
     * canonical double dB+38h after Mixer RTTI;11 C/official/file values,
     * worker GUI cast, NULL/wrong type reject. Borrowed model must live.
     * Prior scalar-boundary-v1 covers +/-24/fractions on live GUI objects. */
    return model_scalar_read(mixer, MODEL_MIXER_GAIN).real;
}

double sv_mixer_get_pan(sv_mixer_t* mixer) {
    /* RV STATIC+LIVE same batch mixerPan: canonical double+40h;
     *11 C/official/file values and worker GUI/NULL/wrong type pass.
     * Prior scalar-boundary-v1 covers +/-1/fractions, not audio semantics. */
    return model_scalar_read(mixer, MODEL_MIXER_PAN).real;
}

/* Count and entry reads share the same typed snapshot boundary. No arbitrary
 * collection-size cutoff; only the selected pointer slot is inspected.
 * Keep the borrowed TimeAxis/model graph alive throughout this callback.
 * RV STATIC+LIVE build131585 timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}:
 * original sample + time-only five-tempo/five-meter fixture match file/official;
 * worker TimeAxis casts on GUI, bounds leave outputs unchanged. No transient
 * editing, arbitrary stale pointer, deletion or concurrent graph guarantee. */
typedef struct {
    void* object;
    int index, count;
    bool meter, entry;
    sv_error_t error;
    sv_tempo_mark_t tempo_mark;
    sv_meter_mark_t meter_mark;
} TimeAxisRead;

static void timeaxis_read_main(void* parameter) {
    TimeAxisRead* read = (TimeAxisRead*)parameter;
    void* axis = nav_typed(read->object, SV_TD_TIMEAXIS, SV_TIMEAXIS_ACCESS_BYTES);
    if (!axis) { read->error = SV_ERR_INVALID_ARG; return; }
    int32_t count = *(const int32_t*)((uintptr_t)axis +
                       (read->meter ? SV_TA_FIELD_METER_COUNT : SV_TA_FIELD_TEMPO_COUNT));
    if (count < 0) return; /* Inconsistent host state; NOT_READY, no output. */
    read->count = count;
    if (!read->entry) { read->error = SV_OK; return; }
    if (read->index >= count) { read->error = SV_ERR_OUT_OF_RANGE; return; }
    uintptr_t array = *(const uintptr_t*)((uintptr_t)axis +
                        (read->meter ? SV_TA_FIELD_METER_ARRAY : SV_TA_FIELD_TEMPO_ARRAY));
    void* mark = nav_array_entry(array, read->index);
    if (read->meter) {
        if (!sv_memory_readable(mark, sizeof(SvHostMeterMark))) return;
        const SvHostMeterMark* host = (const SvHostMeterMark*)mark;
        read->meter_mark.blick = host->position_blick;
        read->meter_mark.measure = host->measure;
        read->meter_mark.numerator = host->numerator;
        read->meter_mark.denominator = host->denominator;
    } else {
        if (!sv_memory_readable(mark, sizeof(SvHostTempoMark))) return;
        const SvHostTempoMark* host = (const SvHostTempoMark*)mark;
        read->tempo_mark.blick = host->blick;
        read->tempo_mark.bpm = host->bpm;
    }
    read->error = SV_OK;
}

static TimeAxisRead timeaxis_read(void* object, bool meter, bool entry, int index) {
    TimeAxisRead read = {.object = object, .meter = meter, .entry = entry,
                         .index = index, .error = SV_ERR_NOT_READY};
    if (!object || index < 0) read.error = SV_ERR_INVALID_ARG;
    else if (!sv_run_on_main_thread(timeaxis_read_main, &read)) read.error = SV_ERR_NOT_READY;
    return read;
}

int sv_timeaxis_get_tempo_count(sv_timeaxis_t* timeaxis) {
    /* RV STATIC+LIVE build131585: scalar-boundary-v1/static-v1/allTempos:
     * signed int32+54h, array+48h. timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}
     * verifies1/5 vs independent file/official, worker GUI/TimeAxis RTTI and
     * NULL/wrong type. Counts100000..INT_MAX only isolated tests. */
    TimeAxisRead read = timeaxis_read(timeaxis, false, false, 0);
    return read.error == SV_OK ? read.count : 0;
}

int sv_timeaxis_get_meter_count(sv_timeaxis_t* timeaxis) {
    /* RV STATIC+LIVE same evidence allMeters: signed int32+44h, array+38h;
     * same timeaxis-reads-v1 cases/counts/worker GUI and limits as tempo. */
    TimeAxisRead read = timeaxis_read(timeaxis, true, false, 0);
    return read.error == SV_OK ? read.count : 0;
}

sv_error_t sv_timeaxis_get_tempo(sv_timeaxis_t* timeaxis, int index, sv_tempo_mark_t* out_mark) {
    /* RV STATIC+LIVE build131585 scalar-boundary-v1/static-v1/tempoBuilder:
     * private24B descriptor -> public16B {int64 blick,double bpm}. Zero-based
     * selected8B slot and full descriptor guard/read in one GUI callback;
     * output copied only on success. timeaxis-reads-v1/{sdk-live-v1,markers-live-v1}
     * C/official/file positions incl nonzero/fractional BPM, worker GUI/RTTI,
     * NULL/wrong type/negative/one-past/INT_MAX and unchanged failure pass.
     * Protected pages/huge indices/adjusted receiver only isolated. */
    if (!out_mark) return SV_ERR_INVALID_ARG;
    TimeAxisRead read = timeaxis_read(timeaxis, false, true, index);
    if (read.error == SV_OK) *out_mark = read.tempo_mark;
    return read.error;
}

sv_error_t sv_timeaxis_get_meter(sv_timeaxis_t* timeaxis, int index, sv_meter_mark_t* out_mark) {
    /* RV STATIC+LIVE same evidence meterBuilder: private24B measure/num/den/opaque/
     * blick reordered into public {blick,measure,num,den}. GUI/TimeAxis RTTI,
     * selected-slot/full descriptor checks; output unchanged on failure.
     * timeaxis-reads-v1 cases include mixed4/4,3/4,5/8,7/8,6/8 and nonzero
     * absolute blicks independently integrated from preceding signatures;
     * worker GUI/RTTI, same errors/limits as tempo. Opaque word still unknown. */
    if (!out_mark) return SV_ERR_INVALID_ARG;
    TimeAxisRead read = timeaxis_read(timeaxis, true, true, index);
    if (read.error == SV_OK) *out_mark = read.meter_mark;
    return read.error;
}

/* ============================================================================
 * Note Model Implementation
 * ============================================================================ */
/* Note creation is owned by the official factory lifecycle in sv_track.c. */

/* Caller has already validated the typed live model on GUI. Native String
 * fields point directly at NUL-terminated UTF-8, not at a char** wrapper. */
static char* copy_host_text_field(const void* object, size_t field) {
    const char* source = *(const char* const*)((uintptr_t)object + field);
    if (!sv_memory_readable(source, 1)) return NULL;
    size_t bytes = strlen(source) + 1;
    char* text = (char*)malloc(bytes);
    if (text) memcpy(text, source, bytes);
    return text;
}

typedef enum {
    NOTE_READ_PITCH, NOTE_READ_DETUNE, NOTE_READ_ONSET, NOTE_READ_DURATION,
    NOTE_READ_MODE, NOTE_READ_DETACHED,
    NOTE_READ_LYRICS, NOTE_READ_PHONEMES, NOTE_READ_LANGUAGE
} NoteReadOperation;
static int64_t note_read_scalar(sv_note_t* note, NoteReadOperation operation);
static const char* note_read_text(sv_note_t* note, NoteReadOperation operation, SvCallerText* cache);
static SvCallerText s_note_lyrics_text = SV_CALLER_TEXT_INIT;
static SvCallerText s_note_phonemes_text = SV_CALLER_TEXT_INIT;
static SvCallerText s_note_language_text = SV_CALLER_TEXT_INIT;

double sv_note_get_pitch(sv_note_t* note) {
    /* RV STATIC+LIVE build131585 note-read-boundary-v1:
     * baseline-v1 observes old C=60 vs official/native=59 during commit.
     * Use the pure native int32(Note*) getter after GUI dispatch/Note RTTI;
     * it selects prepareUndo's owned clone instead of new canonical pitch.
     * transactions-v1 verifies fixed C/native59 at commit entry and60 after,
     * undo/redo/undo; all-notes-v1 adds451 C pitch/file/official comparisons.
     * worker-v1 confirms non-GUI55884 -> native onGUI56636. Keep Note alive;
     * no general deletion/arbitrary edit/notification proof is implied. */
    return (double)note_read_scalar(note, NOTE_READ_PITCH);
}

/* RV STATIC build131585 note-numeric-setters-v1/static-v1: all numeric
 * variants use generated official Note setter closures through the common
 * GUI/type/session owner. The optional explicit group is checked against the
 * actual typed parent before any session/history/native mutation. No raw
 * callback or hand-built Note transaction remains. RV LIVE live-v2 plus
 * verification-live-v1:17 actual C writes/51 history steps; two indices,
 * fractional/endpoints, implicit/explicit/cold sessions;44 rejections include
 * real pending selection. Whole12-Note C/official readback matches the file
 * and intended delta. No live detached/reorder/collision/extreme-time proof. */
static sv_error_t note_set_pitch(sv_note_t* note, sv_note_group_t* group, double pitch) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!isfinite(pitch) || pitch < 0.0 || pitch > 127.0) return SV_ERR_INVALID_ARG;
    const SvThunkVar value = {SV_THUNK_TAG_NUMBER, (uintptr_t)(uint32_t)(int32_t)pitch};
    return host_set_note_value(note, group, "Note.setPitch", &value);
}
static sv_error_t note_set_time(sv_note_t* note, sv_note_group_t* group, int64_t value, bool duration) {
    if (!note) return SV_ERR_NULL_PTR;
    if (duration ? value <= 0 : value < 0) return SV_ERR_INVALID_ARG;
    const SvThunkVar argument = {SV_THUNK_TAG_INT64, (uintptr_t)value};
    return host_set_note_value(note, group, duration ? "Note.setDuration" : "Note.setOnset", &argument);
}
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch) {
    return grp ? note_set_pitch(note, grp, pitch) : SV_ERR_NULL_PTR;
}

sv_error_t sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset) {
    return grp ? note_set_time(note, grp, onset, false) : SV_ERR_NULL_PTR;
}
sv_error_t sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t dur) {
    return grp ? note_set_time(note, grp, dur, true) : SV_ERR_NULL_PTR;
}
/* ---- Note text setter entrypoints ---- */
/* RV STATIC build131585 note-text-setters-v1/static-v1: official string
 * BODY uses the same typed-parent/pending/index/transaction path as numeric
 * Note setters. Assert an explicit group in the shared GUI owner rather than
 * reading host objects on the caller or discarding the group argument.
 * STRING arguments borrow UTF-8 until synchronous dispatch returns; the thunk
 * constructs and releases native arguments. RV LIVE live-v4 plus independent
 * verification-live-v2: four C entrypoints on two indices, Unicode/long/empty
 * and bare NULL clearing; caller-owned input bytes cleared after return,
 * whole12-Note C/official/file-delta and history stay correct. Actual group /
 * type / invalid UTF8 / NULL / real pending rejections have no mutation or
 * native entry. No detached/reentrant/general lifetime or synthesis proof. */
static sv_error_t note_set_text(sv_note_t* note, sv_note_group_t* group, const char* text, bool phonemes) {
    if (!note) return SV_ERR_NULL_PTR;
    const SvThunkVar value = {SV_THUNK_TAG_STRING, (uintptr_t)(text ? text : "")};
    return host_set_note_value(note, group, phonemes ? "Note.setPhonemes" : "Note.setLyrics", &value);
}
sv_error_t sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics) {
    return grp && lyrics ? note_set_text(note, grp, lyrics, false) : SV_ERR_NULL_PTR;
}
sv_error_t sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* ph) {
    return grp && ph ? note_set_text(note, grp, ph, true) : SV_ERR_NULL_PTR;
}

sv_error_t sv_note_set_pitch(sv_note_t* note, double pitch) {
    return note_set_pitch(note, NULL, pitch);
}

typedef struct { sv_note_t* note; NoteReadOperation operation; int64_t value; char* text; } NoteRead;

static void note_read_main(void* parameter) {
    /* Scalar and text reads share this GUI/type/lifetime precondition. Runtime
     * scalars: note-read-boundary-v1/{all-notes-v1,worker-v1}; text:
     * note-text-v1/sdk-live-v2,451 Notes/1356 C calls and worker GUI casts.
     * Caller owns Note lifetime; sv_is_host_object is only a point-in-time
     * range guard. */
    NoteRead* read = (NoteRead*)parameter;
    if (!sv_is_host_object(read->note, SV_NOTE_ACCESS_BYTES)) return;
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(read->note, 0,
                   (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_NOTE, 0);
    if (!typed || !sv_memory_readable(typed, SV_NOTE_ACCESS_BYTES)) return;
    switch (read->operation) {
    case NOTE_READ_PITCH:
        read->value = ((SvHostNotePitchFn)SV_VA_NOTE_PITCH_NATIVE)(typed);
        return;
    case NOTE_READ_DETUNE:
        read->value = *(const int32_t*)((uintptr_t)typed + SV_NOTE_FIELD_DETUNE);
        return;
    case NOTE_READ_MODE:
        /* Official getPitchAutoMode returns true after the same Note cast. */
        read->value = SV_PITCH_MODE_AUTO;
        return;
    case NOTE_READ_DETACHED:
        /* SDK convenience predicate, not a registered Note.isDetached method. */
        read->value = *(const uintptr_t*)((uintptr_t)typed + SV_NESTED_FIELD_INDEX_PROVIDER) == 0;
        return;
    case NOTE_READ_LYRICS: case NOTE_READ_PHONEMES: case NOTE_READ_LANGUAGE: {
        /* RV STATIC build131585 note-read-boundary-v1/static-v2: official
         * bodies retain these canonical Strings, independently of snapshots.
         * Copy while the typed Note/native text is alive on GUI, then adopt
         * on the original caller. No borrowed native pointer escapes. */
        size_t field = read->operation == NOTE_READ_LYRICS ? SV_NOTE_FIELD_LYRICS :
                       read->operation == NOTE_READ_PHONEMES ? SV_NOTE_FIELD_PHONEMES : SV_NOTE_FIELD_LANGUAGE;
        read->text = copy_host_text_field(typed, field);
        return;
    }
    case NOTE_READ_ONSET: case NOTE_READ_DURATION:
        break;
    }
    int slot = read->operation == NOTE_READ_ONSET ? SV_NOTE_TIME_SLOT_ONSET : SV_NOTE_TIME_SLOT_DURATION;
    void* secondary = (void*)((uintptr_t)typed + SV_NOTE_FIELD_TIME_INTERFACE);
    uintptr_t table = *(uintptr_t*)secondary;
    if (table != SV_VA_NOTE_TIME_VTABLE ||
        !sv_memory_readable((void*)table, (SV_NOTE_TIME_SLOT_DURATION + 1) * sizeof(uintptr_t))) return;
    uintptr_t method = ((const uintptr_t*)table)[slot];
    if (method != (slot == SV_NOTE_TIME_SLOT_ONSET ? SV_VA_NOTE_TIME_ONSET : SV_VA_NOTE_TIME_DURATION)) return;
    read->value = ((SvHostNoteTimeFn)method)(secondary);
}

static int64_t note_read_scalar(sv_note_t* note, NoteReadOperation operation) {
    if (!note) return 0;
    NoteRead read = {.note = note, .operation = operation};
    if (!sv_run_on_main_thread(note_read_main, &read)) return 0;
    return read.value;
}

static const char* note_read_text(sv_note_t* note, NoteReadOperation operation, SvCallerText* cache) {
    if (!note) return "";
    NoteRead read = {.note = note, .operation = operation};
    if (!sv_run_on_main_thread(note_read_main, &read)) { free(read.text); return ""; }
    return sv_caller_text_adopt(cache, read.text);
}

int64_t sv_note_get_onset(sv_note_t* note) {
    /* RV STATIC+LIVE build131585 note-time-v1/sdk-snapshots-v1: exported
     * int64(Note*) matches native secondary getter before/after actual official
     * time-setter commits and undo/redo/undo. baseline-v3 retains old mismatch.
     * all-notes-v1:451 Notes/902 C time reads match file/official; worker-read-v2
     * verifies native calls dispatch from non-GUI caller to GUI63520.
     * Read/type-check on GUI thread; no script session or owned result needed.
     * Keep the caller's Note alive; readability is not a lifetime guarantee. */
    /* Shared callback regression: note-read-boundary-v1,451 Notes/902 time C
     * reads and worker GUI cast observations, alongside four other scalars. */
    return note_read_scalar(note, NOTE_READ_ONSET);
}

sv_error_t sv_note_set_onset(sv_note_t* note, int64_t onset_blick) {
    return note_set_time(note, NULL, onset_blick, false);
}

int64_t sv_note_get_duration(sv_note_t* note) {
    /* RV same build/evidence/scope as getOnset; secondary slot2 returns signed
     * int64 blick duration, selecting transaction snapshot while flag nonzero. */
    return note_read_scalar(note, NOTE_READ_DURATION);
}

sv_error_t sv_note_set_duration(sv_note_t* note, int64_t duration_blick) {
    return note_set_time(note, NULL, duration_blick, true);
}

const char* sv_note_get_language_override(sv_note_t* note) {
    /* RV STATIC+LIVE build131585 note-text-v1: baseline-v1 old C text aliases
     * canonical+B8 and worker performs no GUI/RTTI; sdk-live-v2 verifies the
     * GUI/Note RTTI copy against451 file/official values, incl12 English.
     * Official retained STRING body: note-read-boundary-v1/static-v2/language.
     * Separate caller cache from lyrics/phonemes, no fixed truncation. */
    return note_read_text(note, NOTE_READ_LANGUAGE, &s_note_language_text);
}

int sv_note_get_detune(sv_note_t* note) {
    /* RV same batch: exported int(Note*) matches451 file/official values,
     * including signed -18..15 fixtures and saved -25 cents. Normal loaded
     * state only, no arbitrary stale-pointer guarantee. New shared GUI/Note
     * RTTI path: note-read-boundary-v1/all-notes-v1 and worker-v1. */
    /* detune cents at note+0x68 (verified live, ledger SS12/WORKLOG note-layer layout) */
    /* note-read-boundary-v1/static-v2: official BODY reads canonical signed
     * int32 cents even during an active pitch snapshot. GUI/RTTI now shared. */
    return (int)note_read_scalar(note, NOTE_READ_DETUNE);
}

const char* sv_note_get_lyrics(sv_note_t* note) {
    /* RV build131585 note-text-v1: baseline-v1 proves native pointer aliasing
     * and absent worker dispatch, not a UAF. sdk-live-v2:451 Notes match file/
     * official, including CJK; three non-GUI reads cast onGUI15520. Separate
     * caller slots survive other text getters. note-text-v1/static-v1/lyrics
     * confirms official retained canonical+48 STRING. Isolated test covers
     * long UTF-8, source poisoning, failure retention and thread/fiber cleanup;
     * a live Note must remain valid until GUI copy completes. */
    return note_read_text(note, NOTE_READ_LYRICS, &s_note_lyrics_text);
}

sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* lyrics) {
    return note_set_text(note, NULL, lyrics, false);
}

const char* sv_note_get_phonemes(sv_note_t* note) {
    /* Same STATIC+LIVE build131585 evidence as lyrics, canonical+50h and
     * independent caller cache. sdk-live-v2:450 empty/1 nonempty phonemes.
     * No claim about arbitrary dangling Note pointers or model deletion. */
    return note_read_text(note, NOTE_READ_PHONEMES, &s_note_phonemes_text);
}

sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* phonemes) {
    return note_set_text(note, NULL, phonemes, true);
}

bool sv_note_is_detached(sv_note_t* note) {
    /* RV build131585 note-read-boundary-v1: SDK convenience predicate
     * index-provider==NULL, not an official registered Note.isDetached ABI.
     * Grouped reads and detached->attached C/provider evidence now admitted by
     * note-capabilities (2026-10-19); rejects isolated, Note must stay alive. */
    return note_read_scalar(note, NOTE_READ_DETACHED) != 0;
}

sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note) {
    /* RV STATIC+LIVE build131585 note-read-boundary-v1: official BOOL1 maps
     * to C AUTO1 after Note RTTI; all451/worker reads pass. Failure0/MANUAL
     * is the C neutral result, not an observed host per-Note mode field. */
    return (sv_pitch_mode_t)note_read_scalar(note, NOTE_READ_MODE);
}

sv_error_t sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (mode != SV_PITCH_MODE_MANUAL && mode != SV_PITCH_MODE_AUTO) return SV_ERR_INVALID_ARG;
    /* note-capabilities: complete Note/base registration has no such setter;
     * official getter is constant true. No fabricated mode field or undo. */
    return SV_ERR_UNSUPPORTED;
}

/* ============================================================================
 * NoteGroup Model Implementation
 * ============================================================================ */
typedef enum { MODEL_TEXT_TRACK_NAME, MODEL_TEXT_GROUP_NAME, MODEL_TEXT_GROUP_UUID,
               MODEL_TEXT_PROJECT_FILE } ModelTextKind;
typedef struct { void* object; ModelTextKind kind; char* text; } ModelTextRead;
static SvCallerText s_track_name_text = SV_CALLER_TEXT_INIT;
static SvCallerText s_group_name_text = SV_CALLER_TEXT_INIT;
static SvCallerText s_group_uuid_text = SV_CALLER_TEXT_INIT;
static SvCallerText s_project_file_text = SV_CALLER_TEXT_INIT;

static void model_text_read_main(void* parameter) {
    ModelTextRead* read = (ModelTextRead*)parameter;
    bool track = read->kind == MODEL_TEXT_TRACK_NAME;
    bool project = read->kind == MODEL_TEXT_PROJECT_FILE;
    size_t span = project ? SV_PROJECT_ACCESS_BYTES : track ? SV_TRACK_ACCESS_BYTES : SV_GROUP_ACCESS_BYTES;
    if (!sv_is_host_object(read->object, span)) return;
    /* RV STATIC build131585 model-text-v1/static-v1: exact raw NestedObject
     * cast used by the respective official getName/getUUID BODY. Names alone
     * are not RTTI proof; main and library NoteGroups use the same target. */
    void* typed = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(read->object, 0,
                   (void*)SV_TD_NESTED_OBJECT, (void*)(project ? SV_TD_PROJECT : track ? SV_TD_TRACK : SV_TD_NOTE_GROUP), 0);
    if (!typed || !sv_memory_readable(typed, span)) return;
    size_t field = project ? SV_PROJECT_FIELD_FILE_NAME : track ? SV_TRACK_FIELD_NAME :
                   read->kind == MODEL_TEXT_GROUP_NAME ? SV_GROUP_FIELD_NAME : SV_GROUP_FIELD_UUID;
    read->text = copy_host_text_field(typed, field);
}

static const char* model_read_text(void* object, ModelTextKind kind, SvCallerText* cache) {
    if (!object) return "";
    ModelTextRead read = {.object = object, .kind = kind};
    if (!sv_run_on_main_thread(model_text_read_main, &read)) { free(read.text); return ""; }
    return sv_caller_text_adopt(cache, read.text);
}

const char* sv_note_group_get_name(sv_note_group_t* group) {
    /* RV STATIC build131585 model-text-v1/static-v1/groupName: official
     * retained canonical+38h STRING. sdk-live-v1 verifies39 main/library
     * groups vs file/official and worker GUI22852 casts; caller copy survives
     * UUID reads. retention-v2 verifies fresh C edited/history values while
     * the old worker copy is unchanged. Keep group alive during the call. */
    return model_read_text(group, MODEL_TEXT_GROUP_NAME, &s_group_name_text);
}

sv_error_t sv_note_group_set_name(sv_note_group_t* group, const char* name) {
    /* RV INDIRECT LIVE build131585 name-setters-v1/{live-v1,shared-live-v1,
     * live-replay-v1,shared-replay-v1}: official VOID closure via shared typed
     * GUI owner; main/nonempty/shared Group names, UTF8/empty/NULL/equal/1536B,
     * session/cold/undo-redo restore. Span/setup failures are isolated proof;
     * arbitrary pending/stale/foreign and atomic ownership remain unproved. */
    return host_set_name(group, name, SV_TD_NOTE_GROUP);
}

int sv_note_group_get_num_notes(sv_note_group_t* group) {
    /* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
     * int32 at94h, no100000 cap;39 main/library groups vs file/official/C,
     * alias and worker GUI/RTTI verified. Huge counts are isolated tests. */
    return nav_scalar_read(group, NAV_NOTE_COUNT);
}

typedef struct { sv_note_group_t* group; int index; sv_note_t* result; } NoteAtRead;

static void note_at_main(void* parameter) {
    NoteAtRead* read = (NoteAtRead*)parameter;
    if (!sv_is_host_object(read->group, SV_GROUP_ACCESS_BYTES)) return;
    void* group = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(read->group, 0,
                  (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_NOTE_GROUP, 0);
    if (!group || !sv_memory_readable(group, SV_GROUP_ACCESS_BYTES)) return;
    int32_t count = *(const int32_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COUNT);
    if (count < 0 || read->index >= count) return;
    /* Official getNote validates the script index before this helper, which
     * locks and rechecks the collection count. Do not read its array here. */
    void* raw = ((SvHostNoteCollectionAtFn)SV_VA_NOTE_COLLECTION_GET)(
                (void*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COLLECTION), read->index);
    if (!sv_is_host_object(raw, SV_NOTE_ACCESS_BYTES)) return;
    void* note = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(raw, 0,
                 (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_NOTE, 0);
    if (note && sv_memory_readable(note, SV_NOTE_ACCESS_BYTES)) read->result = (sv_note_t*)note;
}

sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    /* RV STATIC+LIVE build131585 navigation-pointers-v1: baseline451 normal C pointers
     * matched, but caller-thread array access bypassed the official lock.
     * Both aliases share GUI/Group RTTI -> locked native helper -> Note RTTI.
     * sdk-live-v1:451 Notes and1998 C calls,902 worker lookups trace each
     * stage onGUI85468;86 rejection cases/11 empty mains pass. Borrowed
     * child: keep group/Note alive; no concurrent deletion safety claim. */
    if (!group || index < 0) return NULL;
    NoteAtRead read = {.group = group, .index = index};
    return sv_run_on_main_thread(note_at_main, &read) ? read.result : NULL;
}

sv_error_t sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note) {
    /* RV STATIC note-collection-setters-v1: official typed detached input,
     * sorted insert and native ownership transfer share one GUI callback.
     * RV INDIRECT LIVE same batch live-v2/live-replay-v1: existing/empty
     * group sorted insert, default/configured factory values, UTF8 text,
     * typed refusals and implicit/explicit history pass. cold-live-v1/
     * live-replay-v2 separately covers NULL-env factory/discard. Equal-key,
     * real pending/arbitrary lifetime remain unproved. */
    return host_add_note(group, note);
}

sv_note_group_t* sv_track_get_main_group(sv_track_t* track) {
    /* All three receivers are checked inside one GUI callback; there is no
     * intermediate borrowed reference crossing a separate dispatch.
     * RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1:11 main
     * groups match file/official/C; Track/Ref/Group worker casts onGUI32696.
     * Borrowed return; caller still maintains Track and Group lifetime. */
    return (sv_note_group_t*)nav_pointer_read(track, 0, NAV_MAIN_GROUP);
}

sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    /* RV STATIC same batch: GUI typed/bounds/pending, official VOID closure.
     * Removal destroys Note; undo constructs a replacement. Reacquire it.
     * RV INDIRECT LIVE same batch live-v2/live-replay-v1: first/middle/last
     * and sole-child removal, invalid indices/types and undo/redo pass.
     * No raw-pointer lifetime, real pending or direct-core register proof. */
    return host_remove_note(group, index);
}

/* ============================================================================
 * NoteGroupReference Model Implementation
 * ============================================================================ */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    /* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1:
     * Ref+200h;42 target pointers/UUID/names/counts vs official/file/C,
     * Ref/Group worker checks onGUI32696. NULL target absent. Borrowed. */
    return (sv_note_group_t*)nav_pointer_read(ref, 0, NAV_TARGET);
}

int64_t sv_group_ref_get_time_offset(sv_group_ref_t* ref) {
    /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}:
     * signed int64 blicks+58h after Ref RTTI;42 C/official/file main/extra
     * values and worker GUI/NULL/wrong type pass. Extreme int64 only isolated.
     * Prior scalar-boundary-v1 file/official/C values cover42 main/extra refs. */
    return model_scalar_read(ref, MODEL_REF_TIME).integer;
}

sv_error_t sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    return host_set_ref_offset(ref, offset_blick, false);
}

double sv_group_ref_get_pitch_offset(sv_group_ref_t* ref) {
    /* RV STATIC+LIVE same batch refPitch: signed int32 semitones+60h -> C
     * double;42 C/official/file values and worker GUI/NULL/wrong type pass.
     * Prior scalar-boundary-v1 covers -24..24 incl0; extremes only isolated. */
    return (double)model_scalar_read(ref, MODEL_REF_PITCH).integer;
}

sv_error_t sv_group_ref_set_pitch_offset(sv_group_ref_t* ref, double offset_semitones) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!isfinite(offset_semitones) || offset_semitones < INT32_MIN || offset_semitones > INT32_MAX)
        return SV_ERR_INVALID_ARG;
    return host_set_ref_offset(ref, (int64_t)offset_semitones, true);
}

/* ============================================================================
 * Track Model Implementation
 * ============================================================================ */
/* sv_track_create: native factory/session ownership is in sv_track.c. */

const char* sv_note_group_get_uuid(sv_note_group_t* group) {
    /* Same STATIC+LIVE build131585 evidence as group name, canonical+40h.
     * model-text-v1/sdk-live-v1:39 UUIDs match file/official; new public export
     * is callable. baseline-v3 records that it was absent, not an old C pass.
     * Independent caller cache; wrong Track receiver rejects via GUI RTTI. */
    return model_read_text(group, MODEL_TEXT_GROUP_UUID, &s_group_uuid_text);
}

const char* sv_track_get_name(sv_track_t* track) {
    /* RV STATIC build131585 model-text-v1/static-v1/trackName: retained
     * canonical+38h STRING after Track RTTI. sdk-live-v1:11 tracks vs file and
     * official; worker cast onGUI22852 and wrong group rejection. retention-v2
     * verifies fresh C/history values and old worker text through rename and
     * undo/redo/undo. Caller
     * cache adopts GUI copy; no arbitrary stale/deleted Track guarantee. */
    return model_read_text(track, MODEL_TEXT_TRACK_NAME, &s_track_name_text);
}

sv_error_t sv_track_set_name(sv_track_t* track, const char* name) {
    /* RV INDIRECT LIVE name-setters-v1/live-v1 + live-replay-v1: actual C
     * typed GUI/String/session owner and official metadata action. UTF8/
     * empty/NULL/equal/1536B, caller free, history and all11 colors preserve;
     * span/setup/first-error failures isolated, arbitrary lifetime unproved. */
    return host_set_name(track, name, SV_TD_TRACK);
}

int sv_track_get_index(sv_track_t* track) {
    /* RV FAILED old +10h read: navigation-v1/baseline-v1,11 mismatches against
     * independent file order and official1-based result. Query the verified
     * provider interface on GUI; C stays0-based, detached valid Track ->-1.
     * sdk-live-v1: all11 indices0..10 match file/official minus1; worker
     * provider RCX/RDX/result recorded on GUI67368. Detached=-1 and adjusted
     * Parent receiver covered only in isolated tests; keep Track alive. */
    return nav_scalar_read(track, NAV_TRACK_INDEX);
}

int sv_track_get_num_groups(sv_track_t* track) {
    /* RV STATIC+LIVE build131585 navigation-v1/{static-v2,sdk-live-v1}:
     * extras int32 at614h plus embedded main;11 Track counts vs file/official/C,
     * alias and worker GUI/RTTI verified.4096/INT_MAX only isolated tests. */
    return nav_scalar_read(track, NAV_TRACK_COUNT);
}

bool sv_track_is_bounced(sv_track_t* track) {
    /* RV STATIC+LIVE build131585 model-scalars-v1/{static-v1,sdk-live-v1}:
     * Track.isBounced BODY copies canonical byte+48h after Track RTTI.
     * This is not a bool(Track*) native function VA.11 C/official values and
     * worker GUI/NULL/wrong type pass; sample lacks a serialized file oracle.
     * RV mixer-setters-v1/live-v1 + live-replay-v1 adds actual C/official
     * false/true/equal/readback, including nonundoable history preservation.
     * The original file still has no serialized bounced oracle. */
    return model_scalar_read(track, MODEL_TRACK_BOUNCED).integer != 0;
}

sv_error_t sv_track_set_bounced(sv_track_t* track, bool bounced) {
    /* RV STATIC mixer-setters-v1/bouncedBody: arity1/VOID, changed byte
     * notification only, no history action. GUI owner checks adjusted Track
     * span and skips newUndoRecord. INDIRECT LIVE live-v1/live-replay-v1:
     * changed/equal leave history, prior gain undo/redo leaves bounced, C
     * restores it; cold wiring/explicit equal retention, NULL/type pass.
     * No per-observer/UI repaint trace or arbitrary lifetime proof. */
    if (!track) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, bounced};
    return host_set_values(track, "Track.setBounced", SV_TD_TRACK, &value, 1);
}

bool sv_track_is_muted(sv_track_t* track) {
    /* RV STATIC+LIVE model-scalars-v1/{static-v1,sdk-live-v1}: Mixer byte+48h;
     * validate Track and embedded Mixer, then read inside the same callback.
     *11 C/official/file values, worker GUI/NULL/wrong type pass. Historical
     * scalar-boundary-v1 covers all mute/solo pairs, not effective audio. */
    return model_scalar_read(track, MODEL_TRACK_MUTED).integer != 0;
}

sv_error_t sv_track_set_muted(sv_track_t* track, bool muted) {
    /* RV STATIC mixer-setters-v1: official Mixer mutation records history.
     * Typed Track->Mixer and pending snapshot checks share one GUI callback.
     * INDIRECT LIVE live-v1/live-replay-v1: actual C changed/equal, native
     * history/undo/redo and nonzero FX preservation. Pending/adjusted/span
     * refusals are isolated tests. boolean-live-v1/boolean-replay-v1 adds
     * direct false/true in explicit sessions and six-step history per field. */
    if (!track) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, muted};
    return host_set_track_mixer_value(track, "TrackMixer.setMuted", &value);
}

bool sv_track_is_solo(sv_track_t* track) {
    /* RV STATIC+LIVE same batch mixerSolo: independent Mixer byte+49h;
     * Track/Mixer GUI checks and field read share one callback.11 C/official/
     * file values and worker GUI/NULL/wrong type pass. Keep models alive. */
    return model_scalar_read(track, MODEL_TRACK_SOLO).integer != 0;
}

sv_error_t sv_track_set_solo(sv_track_t* track, bool solo) {
    /* Same STATIC/GUI owner and INDIRECT LIVE scope as muted; Mixer+49h,
     * arity1/VOID; full captured content/history/FX preservation pass. */
    if (!track) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, solo};
    return host_set_track_mixer_value(track, "TrackMixer.setSolo", &value);
}

sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    /* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1:
     * embedded Track+50h;11 pointers/gains vs official/file/C. Track/Mixer
     * worker checks onGUI32696. Borrowed with Track, not DSP/FX proof. */
    return (sv_mixer_t*)nav_pointer_read(track, 0, NAV_MIXER);
}

/* ============================================================================
 * Verified live note chain (2026-10-14, 16-track project):
 *   track+0x614 refCount, track+0x608 refPtrs[] (C-side 0-based)
 *   ref+0x200 = NoteGroup, group+0x94 noteCount, group+0x88 notePtrs[]
 * ============================================================================ */

int sv_track_get_num_group_refs(sv_track_t* track) {
    return sv_track_get_num_groups(track);
}

sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index) {
    /* RV STATIC+LIVE build131585 parent-navigation-v1/sdk-live-v1:42 refs
     * match official typed receivers/file offset/target and both C callers;
     * Track/Ref worker checks onGUI32696. Index0 embedded main; extras608h/
     *614h use index-1. Isolated guard-page/overflow/large-array cases pass;
     * no concurrent graph mutation guarantee. Internal main-ref delegates. */
    return (sv_group_ref_t*)nav_pointer_read(track, ref_index, NAV_REF);
}

int sv_note_group_get_num_notes_direct(sv_note_group_t* group) {
    return sv_note_group_get_num_notes(group);
}

sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* group, int note_index) {
    return sv_note_group_get_note(group, note_index);
}

sv_error_t sv_note_set_pitch_direct(sv_note_t* note, int pitch) {
    return sv_note_set_pitch(note, (double)pitch);
}

/* ---- state accessors ---- */
const char* sv_project_get_file_name(sv_project_t* project) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1,
     * retention-live-v2}: typed GUI copy of canonical UTF-8 String+178h,
     * caller FLS adoption; ASCII/Unicode C/file/official agree. Worker copy
     * survives project replacement until next successful same-caller read.
     * root batch legacy escaped-open failure preserved; wire fix and escaped
     * Unicode retention now live in project-open-json-v1/escaped-retention-v1. */
    return model_read_text(project, MODEL_TEXT_PROJECT_FILE, &s_project_file_text);
}

typedef enum { ROOT_PROJECT, ROOT_EDITOR, ROOT_PLAYBACK } RootReadOp;
typedef struct { RootReadOp operation; void* result; } RootRead;
static void root_read_main(void* parameter) {
    RootRead* read = (RootRead*)parameter;
    if (read->operation == ROOT_EDITOR) {
        g_activeEditor = NULL;
        void* window = ((SvHostActiveWindowFn)SV_VA_GET_ACTIVE_WINDOW)();
        if (!sv_memory_readable(window, SV_WIN_FIELD_MAIN_EDITOR + sizeof(uintptr_t))) return;
        void* editor = *(void**)((uintptr_t)window + SV_WIN_FIELD_MAIN_EDITOR);
        read->result = nav_typed(editor, SV_TD_MAIN_EDITOR, SV_EDITOR_ACCESS_BYTES);
        g_activeEditor = (sv_editor_t*)read->result;
        return;
    }
    if (read->operation == ROOT_PROJECT) {
        g_activeProject = NULL;
        /* Keep lazy begin/wire behavior inside GUI. Cold environment and
         * observer semantics still need their separate lifecycle audit.
         * RV note-collection-setters-v1/live-v1,v2: after detached discard's
         * session_end, snapshot enters here before recording sessionActive;
         * read reopens the session. Controller finishes AFTER final reads. */
        if (!g_sessionEnv) sv_session_begin();
        if (g_sessionEnv) {
            /* session-foundation-v1 baseline: the ctor leaves env+8 NULL,
             * while document() can already return the tree fallback. Inspect
             * the actual slot before deciding that the environment is wired. */
            if (!sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_DOCUMENT + sizeof(uintptr_t))) return;
            void* wired = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT);
            if (!sv_memory_readable(wired, 1) && sv_session_wire() != SV_OK) return;
        }
    } else g_activePlayback = NULL;
    void* document = sv_session_document();
    if (read->operation == ROOT_PROJECT) {
        if (!sv_memory_readable(document, SV_DOC_FIELD_PROJECT + sizeof(uintptr_t))) return;
        void* project = *(void**)((uintptr_t)document + SV_DOC_FIELD_PROJECT);
        read->result = nav_typed(project, SV_TD_PROJECT, SV_PROJECT_ACCESS_BYTES);
        g_activeProject = (sv_project_t*)read->result;
    } else {
        if (!sv_memory_readable(document, SV_DOC_FIELD_PLAYBACK + SV_PLAYBACK_ACCESS_BYTES)) return;
        read->result = nav_typed((void*)((uintptr_t)document + SV_DOC_FIELD_PLAYBACK),
                                 SV_TD_PLAYBACK, SV_PLAYBACK_ACCESS_BYTES);
        g_activePlayback = (sv_playback_t*)read->result;
    }
}

static void* root_read(RootReadOp operation) {
    RootRead read = {.operation = operation};
    return sv_run_on_main_thread(root_read_main, &read) ? read.result : NULL;
}


bool sv_is_ready(void) {
    return g_initialized;
}



sv_project_t* sv_get_current_project(void) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1,
     * retention-live-v2}: env doc+2718h Project*, worker resolution/RTTI on
     * GUI34760; official/C agree across reload. Borrowed, no stale fallback.
     * Subsequent boundary-native-live-v1 recorded cold sample reads with SDK
     * sessionActive=true (tool's false expectation failed, no deletion). Native
     * v2 explicitly finishes after each open, then reads with inactive retained
     * env. Getter is not session-neutral when cold. This does not establish all
     * cold begin/wire/observer semantics or deleted-model lifetime. */
    return (sv_project_t*)root_read(ROOT_PROJECT);
}



sv_playback_t* sv_get_playback_control(void) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}:
     * embedded doc+E8h; worker resolution/Playback RTTI onGUI34760; C/official
     * pointer and stopped-status agree. Borrowed, no stale cache fallback;
     * no transport mutation or document-deletion lifetime proof. */
    return (sv_playback_t*)root_read(ROOT_PLAYBACK);
}

sv_editor_t* sv_get_main_editor(void) {
    /* RV STATIC+LIVE build131585 root-reads-v1/{static-v1,sdk-live-v1}:
     * window+168h Editor*, worker helper/read/RTTI onGUI34760; C/official
     * pointer agree, no prior-cache fallback. Borrowed; multiwindow/closed
     * editor cases only isolated tests, not live lifetime certification. */
    return (sv_editor_t*)root_read(ROOT_EDITOR);
}
