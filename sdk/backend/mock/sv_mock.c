/**
 * @file sv_mock.c
 * @brief Standalone Offline Mock Simulation Engine Implementation
 *
 * Implements sv_sdk.h and sv_mock.h entirely within process heap memory.
 * Completely decoupled from the Synthesizer V host process.
 */

#include "sv_sdk.h"
#include "sv_mock.h"
#include "sv_mock_internal.h"
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define MAX_MOCK_NOTES      1024
#define MAX_MOCK_GROUPS     64
#define MAX_MOCK_TRACKS     32
#define MAX_MOCK_POINTS     512
#define MAX_MOCK_TEMPOS     64
#define MAX_MOCK_METERS     64

typedef struct {
    char lyrics[SV_MOCK_TEXT_BYTES];
    char phonemes[SV_MOCK_TEXT_BYTES];
    char language_override[32];   /* Note.getLanguageOverride parity */
    int   detune;                 /* cents, Note+0x68 parity */
    int64_t onset;
    int64_t duration;
    double  pitch;
    bool    detached;
    sv_pitch_mode_t pitch_mode;
} MockNote;

typedef struct {
    char name[SV_MOCK_TEXT_BYTES];
    char uuid[40];                /* NoteGroup.getUUID parity (stable per instance) */
    MockNote* notes[MAX_MOCK_NOTES];
    int num_notes;
} MockGroup;

typedef struct {
    MockGroup* target;
    int64_t    time_offset;
    double     pitch_offset;
    sv_voice_info_t voice;         /* per-ref voice config (live: NGR+0xC0 block) */
    sv_database_desc_t database;  /* per-ref binding (live: NGR+0x80 block) */
} MockGroupRef;

typedef struct {
    sv_fx_params_t fx;
    double gain_db;
    double pan;
} MockMixer;

typedef struct {
    char name[SV_MOCK_TEXT_BYTES];
    int  index;
    bool muted;
    bool solo;
    bool bounced;
    MockGroupRef* groups[MAX_MOCK_GROUPS];
    int num_groups;
    MockMixer mixer;
} MockTrack;

typedef struct {
    sv_tempo_mark_t tempos[MAX_MOCK_TEMPOS];
    int num_tempos;
    sv_meter_mark_t meters[MAX_MOCK_METERS];
    int num_meters;
} MockTimeAxis;

typedef struct {
    char type[64];
    sv_auto_point_t points[MAX_MOCK_POINTS];
    int num_points;
} MockAutomation;

typedef struct {
    sv_playback_status_t status;
    double playhead;
    bool looping;
} MockPlayback;

typedef struct {
    MockTrack*    current_track;
    MockGroupRef* current_group;
} MockEditor;

typedef struct {
    char file_name[MAX_PATH];
    int64_t duration;
    MockTrack* tracks[MAX_MOCK_TRACKS];
    int num_tracks;
    MockTimeAxis timeaxis;
    MockPlayback playback;
    MockEditor   editor;
    int undo_count;
} MockProject;

static unsigned s_mockUuidCounter = 0;
static MockProject* g_mock_project = NULL;
static unsigned long long s_generation;
static bool g_mockSessionActive;
static int g_mockSessionCommits;

unsigned long long sv_mock_generation(void) { return s_generation; }

static bool mock_text_valid(const char* text) {
    if (!text) return true;
    if (strnlen(text, SV_MOCK_TEXT_BYTES) == SV_MOCK_TEXT_BYTES) return false;
    return MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, NULL, 0) != 0;
}

/* Allocation registries: the mock owns everything its factories return;
 * teardown (reset / create_project) frees through these lists. */
static MockNote*     s_allNotes[MAX_MOCK_NOTES];    static int s_numNotes;
static MockGroup*    s_allGroups[MAX_MOCK_GROUPS];   static int s_numGroups;
static MockGroupRef* s_allRefs[MAX_MOCK_GROUPS];     static int s_numRefs;
static MockTrack*    s_allTracks[MAX_MOCK_TRACKS];   static int s_numTracks;

static const sv_singer_info_t kMockSingers[] = {
    {"AVER AI 2", "Bushiroad Music Inc.", "201", "japanese", "A3 - G5", "vdb:?name=AVER%20AI%202&vendor=Bushiroad%20Music%20Inc.&version=100"},
    {"Kasane Teto AI 2", "AHS Co., Ltd.", "201", "japanese", "C3 - A4", "vdb:?name=Kasane%20Teto%20AI%202&vendor=AHS%20Co.%2C%20Ltd.&version=100"},
    {"Cheng Xiao 2", "Dreamtonics Co., Ltd.", "201", "mandarin", "D4 - D5", "vdb:?name=Cheng%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100"},
    {"An Xiao 2", "Dreamtonics Co., Ltd.", "200", "mandarin", "C#3 - D#4", "vdb:?name=An%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100"}
};
static const int kMockSingerCount = (int)(sizeof(kMockSingers) / sizeof(kMockSingers[0]));

static void sv_mock_voice_default(sv_voice_info_t* v) {
    memset(v, 0, sizeof(*v));
    snprintf(v->vdbUri, sizeof(v->vdbUri), "%s", kMockSingers[0].vdbUri);
    snprintf(v->vocalMode, sizeof(v->vocalMode), "Default");
    v->numSingers = 1;
    v->stereoSpacing = 0.7f;
}

static void sv_mock_registry_add_note(MockNote* n)     { if (s_numNotes  < MAX_MOCK_NOTES)  s_allNotes[s_numNotes++]  = n; }
static void sv_mock_registry_add_group(MockGroup* g)   { if (s_numGroups < MAX_MOCK_GROUPS) s_allGroups[s_numGroups++] = g; }
static void sv_mock_registry_add_ref(MockGroupRef* r)  { if (s_numRefs   < MAX_MOCK_GROUPS) s_allRefs[s_numRefs++]   = r; }
static void sv_mock_registry_add_track(MockTrack* t)   { if (s_numTracks < MAX_MOCK_TRACKS) s_allTracks[s_numTracks++] = t; }

static void sv_mock_registry_remove_note(MockNote* n) {
    for (int i = 0; i < s_numNotes; i++) if (s_allNotes[i] == n) { s_allNotes[i] = s_allNotes[--s_numNotes]; return; }
}


/* ---- real undo/redo: inverse ops with value snapshots (host Ctrl+Z granularity).
 * Removed entities stay registered (freed only at teardown), so op pointers
 * remain valid across undo/redo interleavings. */
#define MAX_UNDO_OPS 256
typedef enum { MU_NOTE_FIELD, MU_NOTE_ADDED, MU_NOTE_REMOVED, MU_TRACK_ADDED, MU_TRACK_REMOVED } MockUndoKind;
typedef struct { double pitch; int64_t onset; int64_t duration; char lyrics[SV_MOCK_TEXT_BYTES]; char phonemes[SV_MOCK_TEXT_BYTES]; } MockNoteSnap;
typedef struct {
    MockUndoKind kind;
    MockNote* note; MockGroup* group; MockTrack* track;
    MockNoteSnap old, neu;
} MockUndoOp;
static MockUndoOp s_undoStack[MAX_UNDO_OPS]; static int s_undoTop;
static MockUndoOp s_redoStack[MAX_UNDO_OPS]; static int s_redoTop;

static void sv_mock_snap_note(MockNote* n, MockNoteSnap* s) {
    s->pitch = n->pitch; s->onset = n->onset; s->duration = n->duration;
    memcpy(s->lyrics, n->lyrics, sizeof(s->lyrics));
    memcpy(s->phonemes, n->phonemes, sizeof(s->phonemes));
}

static void sv_mock_apply_note_snap(MockNote* n, const MockNoteSnap* s) {
    n->pitch = s->pitch; n->onset = s->onset; n->duration = s->duration;
    memcpy(n->lyrics, s->lyrics, sizeof(n->lyrics));
    memcpy(n->phonemes, s->phonemes, sizeof(n->phonemes));
}

static void sv_mock_push_op(MockUndoOp* op) {
    if (s_undoTop == MAX_UNDO_OPS) {   /* depth cap: drop the oldest entry */
        memmove(s_undoStack, s_undoStack + 1, sizeof(MockUndoOp) * (MAX_UNDO_OPS - 1));
        s_undoTop--;
    }
    s_undoStack[s_undoTop++] = *op;
    s_redoTop = 0;   /* any new action invalidates the redo chain */
}

static void sv_mock_note_field_before(MockNote* n, const MockNoteSnap* neu) {
    MockUndoOp op = { MU_NOTE_FIELD, n, NULL, NULL, {{0}}, {{0}} };
    sv_mock_snap_note(n, &op.old);
    op.neu = *neu;
    sv_mock_push_op(&op);
}

static void mock_group_remove_ptr(MockGroup* g, MockNote* n) {
    for (int i = 0; i < g->num_notes; i++) {
        if (g->notes[i] == n) {
            for (int j = i; j < g->num_notes - 1; j++) g->notes[j] = g->notes[j + 1];
            g->num_notes--;
            return;
        }
    }
}

static void mock_group_insert_at(MockGroup* g, MockNote* n, int idx) {
    if (g->num_notes >= MAX_MOCK_NOTES) return;
    if (idx < 0) idx = 0;
    if (idx > g->num_notes) idx = g->num_notes;
    for (int i = g->num_notes; i > idx; i--) g->notes[i] = g->notes[i - 1];
    g->notes[idx] = n;
    g->num_notes++;
}


static void sv_mock_free_all(void) {
    ++s_generation;
    g_mockSessionActive = false;
    g_mockSessionCommits = 0;
    for (int i = 0; i < s_numNotes; i++)  free(s_allNotes[i]);
    for (int i = 0; i < s_numRefs; i++)   free(s_allRefs[i]);
    for (int i = 0; i < s_numGroups; i++) free(s_allGroups[i]);
    for (int i = 0; i < s_numTracks; i++) free(s_allTracks[i]);
    free(g_mock_project);
    s_numNotes = s_numGroups = s_numRefs = s_numTracks = 0;
    s_undoTop = s_redoTop = 0;   /* history belongs to the torn-down world */
    g_mock_project = NULL;
}

void sv_mock_reset(void) {
    sv_mock_free_all();
    sv_mock_create_project("MockProject.svp");
}

sv_project_t* sv_mock_create_project(const char* name) {
    sv_mock_free_all();   /* replace semantics: release the previous world first */
    MockProject* proj = (MockProject*)calloc(1, sizeof(MockProject));
    if (!proj) return NULL;

    snprintf(proj->file_name, sizeof(proj->file_name), "%s", name ? name : "MockProject.svp");
    proj->duration = 100 * SV_BLICK_PER_QUARTER;
    
    proj->timeaxis.num_tempos = 1;
    proj->timeaxis.tempos[0].blick = 0;
    proj->timeaxis.tempos[0].bpm = 120.0;

    proj->timeaxis.num_meters = 1;
    proj->timeaxis.meters[0].blick = 0;
    proj->timeaxis.meters[0].numerator = 4;
    proj->timeaxis.meters[0].denominator = 4;

    proj->playback.status = SV_PLAYBACK_STOPPED;
    proj->playback.playhead = 0.0;
    proj->playback.looping = false;
    g_mock_project = proj;
    return (sv_project_t*)proj;
}

sv_track_t* sv_mock_create_track(const char* name) {
    MockTrack* trk = (MockTrack*)calloc(1, sizeof(MockTrack));
    if (!trk) return NULL;
    snprintf(trk->name, sizeof(trk->name), "%s", name ? name : "Track 1");
    sv_fx_params_init_defaults(&trk->mixer.fx);
    trk->mixer.gain_db = 0.0;
    trk->mixer.pan = 0.0;
    sv_mock_registry_add_track(trk);
    return (sv_track_t*)trk;
}

sv_track_t* sv_track_create(const char* name) {
    return sv_mock_create_track(name);
}

sv_note_group_t* sv_mock_create_group(const char* name) {
    MockGroup* grp = (MockGroup*)calloc(1, sizeof(MockGroup));
    if (!grp) return NULL;
    snprintf(grp->name, sizeof(grp->name), "%s", name ? name : "Main Group");
    snprintf(grp->uuid, sizeof(grp->uuid), "mock-uuid-%u", ++s_mockUuidCounter);
    sv_mock_registry_add_group(grp);
    return (sv_note_group_t*)grp;
}

sv_group_ref_t* sv_mock_create_group_ref(sv_note_group_t* target) {
    MockGroupRef* ref = (MockGroupRef*)calloc(1, sizeof(MockGroupRef));
    if (!ref) return NULL;
    ref->target = (MockGroup*)target;
    ref->time_offset = 0;
    ref->pitch_offset = 0.0;
    sv_mock_voice_default(&ref->voice);
    sv_database_desc_t* db = &ref->database;
    memset(db, 0, sizeof(*db));
    snprintf(db->name, sizeof(db->name), "Mock Voice");
    snprintf(db->language, sizeof(db->language), "japanese");
    snprintf(db->phoneset, sizeof(db->phoneset), "romaji");
    snprintf(db->backend, sizeof(db->backend), "SVR3");
    snprintf(db->version, sizeof(db->version), "-1");
    sv_mock_registry_add_ref(ref);
    return (sv_group_ref_t*)ref;
}

sv_note_t* sv_mock_create_note(double pitch, int64_t onset, int64_t duration, const char* lyrics, const char* phonemes) {
    MockNote* n = (MockNote*)calloc(1, sizeof(MockNote));
    if (!n) return NULL;
    n->pitch = pitch;
    n->onset = onset;
    n->duration = duration;
    snprintf(n->lyrics, sizeof(n->lyrics), "%s", lyrics ? lyrics : "la");
    snprintf(n->phonemes, sizeof(n->phonemes), "%s", phonemes ? phonemes : "l aa");
    n->detached = false;
    n->pitch_mode = SV_PITCH_MODE_AUTO;
    sv_mock_registry_add_note(n);
    return (sv_note_t*)n;
}

sv_automation_t* sv_mock_create_automation(const char* type) {
    MockAutomation* a = (MockAutomation*)calloc(1, sizeof(MockAutomation));
    if (!a) return NULL;
    snprintf(a->type, sizeof(a->type), "%s", type ? type : "tension");
    return (sv_automation_t*)a;
}

void sv_mock_playback_tick(double delta_seconds) {
    if (!g_mock_project) return;
    MockPlayback* pb = &g_mock_project->playback;
    if (pb->status == SV_PLAYBACK_PLAYING || pb->status == SV_PLAYBACK_LOOPING) {
        pb->playhead += delta_seconds;
        double max_sec = sv_blick_to_seconds(g_mock_project->duration, 120.0);
        if (pb->playhead >= max_sec) {
            if (pb->status == SV_PLAYBACK_LOOPING) {
                pb->playhead = 0.0;
            } else {
                pb->playhead = max_sec;
                pb->status = SV_PLAYBACK_STOPPED;
            }
        }
    }
}

/* ============================================================================
 * Standard SDK Interface Implementation (In-Memory Mock)
 * ============================================================================ */
sv_error_t sv_init(void) {
    if (!g_mock_project) {
        sv_mock_create_project("MockProject.svp");
    }
    return SV_OK;
}

bool sv_is_ready(void) {
    return true;
}

sv_project_t* sv_get_current_project(void) {
    if (!g_mock_project) sv_init();
    return (sv_project_t*)g_mock_project;
}

sv_editor_t* sv_get_main_editor(void) {
    if (!g_mock_project) sv_init();
    return (sv_editor_t*)&g_mock_project->editor;
}

sv_playback_t* sv_get_playback_control(void) {
    if (!g_mock_project) sv_init();
    return (sv_playback_t*)&g_mock_project->playback;
}

/* --- Note --- */
sv_note_t* sv_note_create(void) {
    MockNote* n = (MockNote*)calloc(1, sizeof(MockNote));
    if (n) {
        n->duration = SV_BLICK_PER_QUARTER;
        n->pitch = 60.0;
        snprintf(n->lyrics, sizeof(n->lyrics), "la");
        sv_mock_registry_add_note(n);
    }
    return (sv_note_t*)n;
}
double sv_note_get_pitch(sv_note_t* note) {
    return note ? ((MockNote*)note)->pitch : 0.0;
}

sv_error_t sv_note_set_pitch(sv_note_t* note, double pitch) {
    if (!note) return SV_ERR_NULL_PTR;
    if (pitch < 0.0 || pitch > 127.0 || isnan(pitch)) return SV_ERR_INVALID_ARG;   /* live parity */
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.pitch = pitch;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->pitch = pitch;
    return SV_OK;
}

int64_t sv_note_get_onset(sv_note_t* note) {
    return note ? ((MockNote*)note)->onset : 0;
}

sv_error_t sv_note_set_onset(sv_note_t* note, int64_t onset_blick) {
    if (!note) return SV_ERR_NULL_PTR;
    if (onset_blick < 0) return SV_ERR_INVALID_ARG;   /* live parity: reject, never clamp */
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.onset = onset_blick;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->onset = onset_blick;
    return SV_OK;
}

int64_t sv_note_get_duration(sv_note_t* note) {
    return note ? ((MockNote*)note)->duration : 0;
}

sv_error_t sv_note_set_duration(sv_note_t* note, int64_t duration_blick) {
    if (!note) return SV_ERR_NULL_PTR;
    if (duration_blick <= 0) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.duration = duration_blick;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->duration = duration_blick;
    return SV_OK;
}

const char* sv_note_get_lyrics(sv_note_t* note) {
    return note ? ((MockNote*)note)->lyrics : "";
}

sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* lyrics) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_text_valid(lyrics)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu);
    snprintf(neu.lyrics, sizeof(neu.lyrics), "%s", lyrics ? lyrics : "");
    sv_mock_note_field_before((MockNote*)note, &neu);
    snprintf(((MockNote*)note)->lyrics, sizeof(((MockNote*)note)->lyrics), "%s", neu.lyrics);
    return SV_OK;
}

const char* sv_note_get_phonemes(sv_note_t* note) {
    return note ? ((MockNote*)note)->phonemes : "";
}

sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* phonemes) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_text_valid(phonemes)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu);
    snprintf(neu.phonemes, sizeof(neu.phonemes), "%s", phonemes ? phonemes : "");
    sv_mock_note_field_before((MockNote*)note, &neu);
    snprintf(((MockNote*)note)->phonemes, sizeof(((MockNote*)note)->phonemes), "%s", neu.phonemes);
    return SV_OK;
}

bool sv_note_is_detached(sv_note_t* note) {
    return note ? ((MockNote*)note)->detached : false;
}

sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note) {
    return note ? ((MockNote*)note)->pitch_mode : SV_PITCH_MODE_MANUAL;
}

sv_error_t sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode) {
    if (!note) return SV_ERR_NULL_PTR;
    ((MockNote*)note)->pitch_mode = mode;
    return SV_OK;
}

/* Note-layer extras: field accessors mirroring the live offsets (detune, lang). */
int sv_note_get_detune(sv_note_t* note) {
    return note ? ((MockNote*)note)->detune : 0;
}

const char* sv_note_get_language_override(sv_note_t* note) {
    return note ? ((MockNote*)note)->language_override : "";
}

/* in-group variants: the mock has no separate undo bracket, group is implicit. */
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch) {
    (void)grp;
    return sv_note_set_pitch(note, pitch);
}

sv_error_t sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset_blick) {
    (void)grp;
    return sv_note_set_onset(note, onset_blick);
}

sv_error_t sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t duration_blick) {
    (void)grp;
    return sv_note_set_duration(note, duration_blick);
}

sv_error_t sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics) {
    (void)grp;
    return sv_note_set_lyrics(note, lyrics);
}

sv_error_t sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* phonemes) {
    (void)grp;
    return sv_note_set_phonemes(note, phonemes);
}

/* --- NoteGroup --- */
/* --- NoteGroup --- */
const char* sv_note_group_get_name(sv_note_group_t* group) {
    return group ? ((MockGroup*)group)->name : "";
}

sv_error_t sv_note_group_set_name(sv_note_group_t* group, const char* name) {
    if (!group) return SV_ERR_NULL_PTR;
    if (!mock_text_valid(name)) return SV_ERR_INVALID_ARG;
    snprintf(((MockGroup*)group)->name, sizeof(((MockGroup*)group)->name), "%s", name ? name : "");
    return SV_OK;
}

int sv_note_group_get_num_notes(sv_note_group_t* group) {
    return group ? ((MockGroup*)group)->num_notes : 0;
}

sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    if (!group || index < 0) return NULL;
    MockGroup* g = (MockGroup*)group;
    if (index >= g->num_notes) return NULL;
    return (sv_note_t*)g->notes[index];
}

sv_error_t sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note) {
    if (!group || !note) return SV_ERR_NULL_PTR;
    MockGroup* g = (MockGroup*)group;
    if (g->num_notes >= MAX_MOCK_NOTES) return SV_ERR_INTERNAL;
    g->notes[g->num_notes++] = (MockNote*)note;
    MockUndoOp op = { MU_NOTE_ADDED, (MockNote*)note, g, NULL, {{0}}, {{0}} };
    sv_mock_push_op(&op);
    return SV_OK;
}

sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group || index < 0) return SV_ERR_INVALID_ARG;
    MockGroup* g = (MockGroup*)group;
    if (index >= g->num_notes) return SV_ERR_INVALID_ARG;
    MockNote* removed = g->notes[index];
    for (int i = index; i < g->num_notes - 1; i++) {
        g->notes[i] = g->notes[i + 1];
    }
    g->num_notes--;
    /* keep the note registered: undo must be able to resurrect it; teardown frees */
    if (removed) {
        MockUndoOp op = { MU_NOTE_REMOVED, removed, g, NULL, {{0}}, {{0}} };
        sv_mock_push_op(&op);
    }
    return SV_OK;
}


const char* sv_note_group_get_uuid(sv_note_group_t* group) {
    return group ? ((MockGroup*)group)->uuid : "";
}

/* --- NoteGroupReference --- */
/* --- NoteGroupReference --- */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    return ref ? (sv_note_group_t*)((MockGroupRef*)ref)->target : NULL;
}

int64_t sv_group_ref_get_time_offset(sv_group_ref_t* ref) {
    return ref ? ((MockGroupRef*)ref)->time_offset : 0;
}

sv_error_t sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick) {
    if (!ref) return SV_ERR_NULL_PTR;
    ((MockGroupRef*)ref)->time_offset = offset_blick;
    return SV_OK;
}

double sv_group_ref_get_pitch_offset(sv_group_ref_t* ref) {
    return ref ? ((MockGroupRef*)ref)->pitch_offset : 0.0;
}

sv_error_t sv_group_ref_set_pitch_offset(sv_group_ref_t* ref, double offset_semitones) {
    if (!ref) return SV_ERR_NULL_PTR;
    if (!isfinite(offset_semitones) || offset_semitones < INT32_MIN || offset_semitones > INT32_MAX)
        return SV_ERR_INVALID_ARG;
    ((MockGroupRef*)ref)->pitch_offset = (double)(int32_t)offset_semitones;
    return SV_OK;
}

/* --- Track --- */
sv_note_group_t* sv_track_get_main_group(sv_track_t* track) {
    if (!track) return NULL;
    MockTrack* trk = (MockTrack*)track;
    if (trk->num_groups > 0) {
        return (sv_note_group_t*)trk->groups[0]->target;
    }
    return NULL;
}
const char* sv_track_get_name(sv_track_t* track) {
    return track ? ((MockTrack*)track)->name : "";
}

sv_error_t sv_track_set_name(sv_track_t* track, const char* name) {
    if (!track) return SV_ERR_NULL_PTR;
    if (!mock_text_valid(name)) return SV_ERR_INVALID_ARG;
    snprintf(((MockTrack*)track)->name, sizeof(((MockTrack*)track)->name), "%s", name ? name : "");
    return SV_OK;
}

int sv_track_get_index(sv_track_t* track) {
    return track ? ((MockTrack*)track)->index : 0;
}

int sv_track_get_num_groups(sv_track_t* track) {
    return track ? ((MockTrack*)track)->num_groups : 0;
}

bool sv_track_is_bounced(sv_track_t* track) {
    return track ? ((MockTrack*)track)->bounced : false;
}

sv_error_t sv_track_set_bounced(sv_track_t* track, bool bounced) {
    if (!track) return SV_ERR_NULL_PTR;
    ((MockTrack*)track)->bounced = bounced;
    return SV_OK;
}

bool sv_track_is_muted(sv_track_t* track) {
    return track ? ((MockTrack*)track)->muted : false;
}

sv_error_t sv_track_set_muted(sv_track_t* track, bool muted) {
    if (!track) return SV_ERR_NULL_PTR;
    ((MockTrack*)track)->muted = muted;
    return SV_OK;
}

bool sv_track_is_solo(sv_track_t* track) {
    return track ? ((MockTrack*)track)->solo : false;
}

sv_error_t sv_track_set_solo(sv_track_t* track, bool solo) {
    if (!track) return SV_ERR_NULL_PTR;
    ((MockTrack*)track)->solo = solo;
    return SV_OK;
}

sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    return track ? (sv_mixer_t*)&((MockTrack*)track)->mixer : NULL;
}

int sv_track_get_num_group_refs(sv_track_t* track) {
    return track ? ((MockTrack*)track)->num_groups : 0;
}

sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index) {
    if (!track || ref_index < 0) return NULL;
    MockTrack* t = (MockTrack*)track;
    if (ref_index >= t->num_groups) return NULL;
    return (sv_group_ref_t*)t->groups[ref_index];
}

int sv_track_add_main_group_ref(sv_track_t* track) {
    if (!track) return -1;
    MockTrack* t = (MockTrack*)track;
    if (t->num_groups >= MAX_MOCK_GROUPS) return -2;
    /* host parity: a track always owns a main group via its first reference */
    sv_note_group_t* grp = sv_mock_create_group("Main Group");
    if (!grp) return -3;
    sv_group_ref_t* ref = sv_mock_create_group_ref(grp);
    if (!ref) return -4;
    t->groups[t->num_groups++] = (MockGroupRef*)ref;
    return t->num_groups - 1;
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

/* --- Automation --- */
/* --- Automation --- */
const char* sv_automation_get_type(sv_automation_t* auto_curve) {
    return auto_curve ? ((MockAutomation*)auto_curve)->type : "";
}

int sv_automation_get_points_count(sv_automation_t* auto_curve) {
    return auto_curve ? ((MockAutomation*)auto_curve)->num_points : 0;
}

sv_error_t sv_automation_get_point(sv_automation_t* auto_curve, int index, sv_auto_point_t* out_point) {
    if (!auto_curve || !out_point || index < 0) return SV_ERR_INVALID_ARG;
    MockAutomation* a = (MockAutomation*)auto_curve;
    if (index >= a->num_points) return SV_ERR_INVALID_ARG;
    *out_point = a->points[index];
    return SV_OK;
}

sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve) return SV_ERR_NULL_PTR;
    MockAutomation* a = (MockAutomation*)auto_curve;
    if (a->num_points >= MAX_MOCK_POINTS) return SV_ERR_INTERNAL;
    a->points[a->num_points].blick = blick;
    a->points[a->num_points].value = value;
    a->num_points++;
    return SV_OK;
}

sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    if (!auto_curve || index < 0) return SV_ERR_INVALID_ARG;
    MockAutomation* a = (MockAutomation*)auto_curve;
    if (index >= a->num_points) return SV_ERR_INVALID_ARG;
    for (int i = index; i < a->num_points - 1; i++) {
        a->points[i] = a->points[i + 1];
    }
    a->num_points--;
    return SV_OK;
}

/* --- TimeAxis --- */
sv_timeaxis_t* sv_project_get_time_axis(sv_project_t* project) {
    return project ? (sv_timeaxis_t*)&((MockProject*)project)->timeaxis : NULL;
}

int sv_timeaxis_get_tempo_count(sv_timeaxis_t* timeaxis) {
    return timeaxis ? ((MockTimeAxis*)timeaxis)->num_tempos : 0;
}

sv_error_t sv_timeaxis_get_tempo(sv_timeaxis_t* timeaxis, int index, sv_tempo_mark_t* out_mark) {
    if (!timeaxis || !out_mark || index < 0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    if (index >= ta->num_tempos) return SV_ERR_INVALID_ARG;
    *out_mark = ta->tempos[index];
    return SV_OK;
}

sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (bpm <= 0.0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    if (ta->num_tempos >= MAX_MOCK_TEMPOS) return SV_ERR_INTERNAL;
    ta->tempos[ta->num_tempos].blick = blick;
    ta->tempos[ta->num_tempos].bpm = bpm;
    ta->num_tempos++;
    return SV_OK;
}

sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    for (int i = 0; i < ta->num_tempos; i++) {
        if (ta->tempos[i].blick == blick) {
            for (int j = i; j < ta->num_tempos - 1; j++) {
                ta->tempos[j] = ta->tempos[j + 1];
            }
            ta->num_tempos--;
            return SV_OK;
        }
    }
    return SV_OK;
}

int sv_timeaxis_get_meter_count(sv_timeaxis_t* timeaxis) {
    return timeaxis ? ((MockTimeAxis*)timeaxis)->num_meters : 0;
}

sv_error_t sv_timeaxis_get_meter(sv_timeaxis_t* timeaxis, int index, sv_meter_mark_t* out_mark) {
    if (!timeaxis || !out_mark || index < 0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    if (index >= ta->num_meters) return SV_ERR_INVALID_ARG;
    *out_mark = ta->meters[index];
    return SV_OK;
}

sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int64_t blick, int num, int den) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (num <= 0 || den <= 0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    if (ta->num_meters >= MAX_MOCK_METERS) return SV_ERR_INTERNAL;
    ta->meters[ta->num_meters].blick = blick;
    ta->meters[ta->num_meters].numerator = num;
    ta->meters[ta->num_meters].denominator = den;
    ta->num_meters++;
    return SV_OK;
}

/* --- Project --- */
const char* sv_project_get_file_name(sv_project_t* project) {
    return project ? ((MockProject*)project)->file_name : "";
}

int64_t sv_project_get_duration(sv_project_t* project) {
    return project ? ((MockProject*)project)->duration : 0;
}

int sv_project_get_track_count(sv_project_t* project) {
    return project ? ((MockProject*)project)->num_tracks : 0;
}

sv_track_t* sv_project_get_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0) return NULL;
    MockProject* p = (MockProject*)project;
    if (track_index >= p->num_tracks) return NULL;
    return (sv_track_t*)p->tracks[track_index];
}

sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    if (!project || !track) return SV_ERR_NULL_PTR;
    MockProject* p = (MockProject*)project;
    if (p->num_tracks >= MAX_MOCK_TRACKS) return SV_ERR_INTERNAL;
    ((MockTrack*)track)->index = p->num_tracks;
    p->tracks[p->num_tracks++] = (MockTrack*)track;
    MockUndoOp op = { MU_TRACK_ADDED, NULL, NULL, (MockTrack*)track, {{0}}, {{0}} };
    sv_mock_push_op(&op);
    return SV_OK;
}

sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0) return SV_ERR_INVALID_ARG;
    MockProject* p = (MockProject*)project;
    if (track_index >= p->num_tracks) return SV_ERR_INVALID_ARG;
    MockTrack* removed = p->tracks[track_index];
    for (int i = track_index; i < p->num_tracks - 1; i++) {
        p->tracks[i] = p->tracks[i + 1];
        p->tracks[i]->index = i;
    }
    p->num_tracks--;
    if (removed) {
        MockUndoOp op = { MU_TRACK_REMOVED, NULL, NULL, removed, {{0}}, {{0}} };
        sv_mock_push_op(&op);
    }
    return SV_OK;
}

sv_error_t sv_project_new_undo_record(sv_project_t* project) {
    if (!project) return SV_ERR_NULL_PTR;
    ((MockProject*)project)->undo_count++;
    return SV_OK;
}

static void sv_mock_apply_inverse(MockUndoOp* op) {
    switch (op->kind) {
    case MU_NOTE_FIELD: sv_mock_apply_note_snap(op->note, &op->old); break;
    case MU_NOTE_ADDED: mock_group_remove_ptr(op->group, op->note); break;
    case MU_NOTE_REMOVED: mock_group_insert_at(op->group, op->note, 0); break;
    case MU_TRACK_ADDED: {
        MockProject* p = g_mock_project;
        for (int i = 0; i < p->num_tracks; i++) {
            if (p->tracks[i] == op->track) {
                for (int j = i; j < p->num_tracks - 1; j++) { p->tracks[j] = p->tracks[j + 1]; p->tracks[j]->index = j; }
                p->num_tracks--;
                return;
            }
        }
        break;
    }
    case MU_TRACK_REMOVED: {
        MockProject* p = g_mock_project;
        if (p && p->num_tracks < MAX_MOCK_TRACKS) {
            p->tracks[p->num_tracks] = op->track;
            op->track->index = p->num_tracks;
            p->num_tracks++;
        }
        break;
    }
    }
}

static void sv_mock_apply_forward(MockUndoOp* op) {
    switch (op->kind) {
    case MU_NOTE_FIELD: sv_mock_apply_note_snap(op->note, &op->neu); break;
    case MU_NOTE_ADDED: mock_group_insert_at(op->group, op->note, op->group->num_notes); break;
    case MU_NOTE_REMOVED: mock_group_remove_ptr(op->group, op->note); break;
    case MU_TRACK_ADDED: {
        MockProject* p = g_mock_project;
        if (p && p->num_tracks < MAX_MOCK_TRACKS) {
            p->tracks[p->num_tracks] = op->track;
            op->track->index = p->num_tracks;
            p->num_tracks++;
        }
        break;
    }
    case MU_TRACK_REMOVED: {
        MockProject* p = g_mock_project;
        for (int i = 0; i < p->num_tracks; i++) {
            if (p->tracks[i] == op->track) {
                for (int j = i; j < p->num_tracks - 1; j++) { p->tracks[j] = p->tracks[j + 1]; p->tracks[j]->index = j; }
                p->num_tracks--;
                return;
            }
        }
        break;
    }
    }
}

bool sv_project_undo(sv_project_t* project) {
    if (!project) return false;
    if (s_undoTop == 0) return false;
    MockUndoOp op = s_undoStack[--s_undoTop];
    sv_mock_apply_inverse(&op);
    if (s_redoTop < MAX_UNDO_OPS) s_redoStack[s_redoTop++] = op;
    MockProject* p = (MockProject*)project;
    if (p->undo_count > 0) p->undo_count--;
    return true;
}

bool sv_project_redo(sv_project_t* project) {
    if (!project) return false;
    if (s_redoTop == 0) return false;
    MockUndoOp op = s_redoStack[--s_redoTop];
    sv_mock_apply_forward(&op);
    if (s_undoTop < MAX_UNDO_OPS) s_undoStack[s_undoTop++] = op;
    ((MockProject*)project)->undo_count++;
    return true;
}

/* --- MainEditorView --- */
sv_error_t sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track) {
    if (!track) return SV_ERR_NULL_PTR;
    if (editor) ((MockEditor*)editor)->current_track = (MockTrack*)track;
    if (g_mock_project) g_mock_project->editor.current_track = (MockTrack*)track;
    return SV_OK;
}

sv_error_t sv_editor_set_current_group(sv_editor_t* editor, sv_group_ref_t* group_ref) {
    if (!group_ref) return SV_ERR_NULL_PTR;
    if (editor) ((MockEditor*)editor)->current_group = (MockGroupRef*)group_ref;
    if (g_mock_project) g_mock_project->editor.current_group = (MockGroupRef*)group_ref;
    return SV_OK;
}

sv_track_t* sv_editor_get_current_track(sv_editor_t* editor) {
    return editor ? (sv_track_t*)((MockEditor*)editor)->current_track : NULL;
}

sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor) {
    return editor ? (sv_group_ref_t*)((MockEditor*)editor)->current_group : NULL;
}

/* --- TrackMixer --- */
double sv_mixer_get_gain_db(sv_mixer_t* mixer) {
    return mixer ? ((MockMixer*)mixer)->gain_db : 0.0;
}

sv_error_t sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db) {
    if (!mixer) return SV_ERR_NULL_PTR;
    if (!isfinite(gain_db) || gain_db < -24.0 || gain_db > 24.0) return SV_ERR_INVALID_ARG;
    ((MockMixer*)mixer)->gain_db = gain_db;
    return SV_OK;
}

double sv_mixer_get_pan(sv_mixer_t* mixer) {
    return mixer ? ((MockMixer*)mixer)->pan : 0.0;
}

sv_error_t sv_mixer_set_pan(sv_mixer_t* mixer, double pan) {
    if (!mixer) return SV_ERR_NULL_PTR;
    if (pan < -1.0 || pan > 1.0 || isnan(pan)) return SV_ERR_INVALID_ARG;   /* live parity */
    ((MockMixer*)mixer)->pan = pan;
    return SV_OK;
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
    if (!mixer || !out_params) return SV_ERR_NULL_PTR;
    *out_params = ((MockMixer*)mixer)->fx;
    return SV_OK;
}

sv_error_t sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params) {
    if (!mixer || !in_params) return SV_ERR_NULL_PTR;
    ((MockMixer*)mixer)->fx = *in_params;
    return SV_OK;
}

/* --- PlaybackControl --- */
sv_playback_status_t sv_playback_get_status(sv_playback_t* playback) {
    return playback ? ((MockPlayback*)playback)->status : SV_PLAYBACK_STOPPED;
}

double sv_playback_get_playhead(sv_playback_t* playback) {
    return playback ? ((MockPlayback*)playback)->playhead : 0.0;
}

sv_error_t sv_playback_play(sv_playback_t* playback) {
    if (!playback) return SV_ERR_NULL_PTR;
    ((MockPlayback*)playback)->status = SV_PLAYBACK_PLAYING;
    return SV_OK;
}

sv_error_t sv_playback_pause(sv_playback_t* playback) {
    if (!playback) return SV_ERR_NULL_PTR;
    ((MockPlayback*)playback)->status = SV_PLAYBACK_PAUSED;
    return SV_OK;
}

sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    if (!playback) return SV_ERR_NULL_PTR;
    if (seconds < 0.0) seconds = 0.0;
    ((MockPlayback*)playback)->playhead = seconds;
    return SV_OK;
}

/* --- Acoustics Simulation --- */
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
    size_t count = 0;
    for (int64_t b = blick_begin; b <= blick_end && count < max_samples; b += step_blick) {
        out_samples[count].blick = b;
        out_samples[count].hasVoice = true;
        double t_sec = sv_blick_to_seconds(b, 120.0);
        out_samples[count].pitch = (float)(60.0 + 0.3 * sin(2.0 * 3.14159265 * 5.5 * t_sec));
        count++;
    }
    *out_count = count;
    (void)project;
    (void)group_ref;
    return SV_OK;
}

/* --- Mathematical Calculations & Unit Conversions --- */
double sv_pitch_to_freq(double pitch) {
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
 * In-Memory Mock Voice Database Pool
 * ============================================================================ */
/* kMockSingers lives at the top of the file (shared with the ref default voice). */

int sv_singers_get_installed_count(void) {
    return kMockSingerCount;
}

int sv_singers_scan_installed(sv_singer_info_t* out_singers, int max_singers) {
    if (!out_singers || max_singers <= 0) return 0;
    int to_copy = max_singers < kMockSingerCount ? max_singers : kMockSingerCount;
    for (int i = 0; i < to_copy; i++) {
        out_singers[i] = kMockSingers[i];
    }
    return to_copy;
}

bool sv_is_voice_valid(const char* vdb_uri) {
    if (!vdb_uri || !vdb_uri[0]) return false;
    for (int i = 0; i < kMockSingerCount; i++) {
        if (strcmp(kMockSingers[i].vdbUri, vdb_uri) == 0 ||
            strstr(vdb_uri, kMockSingers[i].name) != NULL) {
            return true;
        }
    }
    return false;
}

/* live-parity range validation shared by both set_voice entry points */
static bool sv_voice_params_valid(const sv_voice_info_t* v) {
    if (v->numSingers < 1 || v->numSingers > 16) return false;
    if (v->numSingers < 1 || v->numSingers > 16) return false;
    if (v->tension < -1.0f || v->tension > 1.0f ||
        v->breathiness < -1.0f || v->breathiness > 1.0f ||
        v->gender < -1.0f || v->gender > 1.0f ||
        v->stereoSpacing < 0.0f || v->stereoSpacing > 1.0f) return false;
    return true;
}

sv_error_t sv_group_ref_get_voice(sv_group_ref_t* ref, sv_voice_info_t* out_voice) {
    if (!ref || !out_voice) return SV_ERR_NULL_PTR;
    *out_voice = ((MockGroupRef*)ref)->voice;
    snprintf(out_voice->vdbUri, sizeof(out_voice->vdbUri), "%s",
             ((MockGroupRef*)ref)->database.name);
    return SV_OK;
    return SV_OK;
}

sv_error_t sv_group_ref_set_voice_fields(sv_group_ref_t* ref, const sv_voice_info_t* in_voice, uint32_t mask) {
    if (!ref || !in_voice) return SV_ERR_NULL_PTR;
    if (!mask || (mask & ~SV_VOICE_F_ALL)) return SV_ERR_INVALID_ARG;
    if ((mask & SV_VOICE_F_SINGERS) && (in_voice->numSingers < 1 || in_voice->numSingers > 16))
        return SV_ERR_INVALID_ARG;
    if ((mask & SV_VOICE_F_TENSION) && (in_voice->tension < -1.0f || in_voice->tension > 1.0f))
        return SV_ERR_INVALID_ARG;
    if ((mask & SV_VOICE_F_BREATHINESS) && (in_voice->breathiness < -1.0f || in_voice->breathiness > 1.0f))
        return SV_ERR_INVALID_ARG;
    if ((mask & SV_VOICE_F_GENDER) && (in_voice->gender < -1.0f || in_voice->gender > 1.0f))
        return SV_ERR_INVALID_ARG;
    if ((mask & SV_VOICE_F_SPACING) && (in_voice->stereoSpacing < 0.0f || in_voice->stereoSpacing > 1.0f))
        return SV_ERR_INVALID_ARG;
    MockGroupRef* r = (MockGroupRef*)ref;
    if (in_voice->vdbUri[0] && strcmp(in_voice->vdbUri, r->database.name) != 0)
        return SV_ERR_INVALID_ARG;   /* identity change: bind via set_database */
    if (mask & SV_VOICE_F_LOUDNESS)    r->voice.loudnessDb = in_voice->loudnessDb;
    if (mask & SV_VOICE_F_TENSION)     r->voice.tension = in_voice->tension;
    if (mask & SV_VOICE_F_BREATHINESS) r->voice.breathiness = in_voice->breathiness;
    if (mask & SV_VOICE_F_GENDER)      r->voice.gender = in_voice->gender;
    if (mask & SV_VOICE_F_TONE_SHIFT)  r->voice.toneShift = in_voice->toneShift;
    if (mask & SV_VOICE_F_CONSONANT)   r->voice.consonantStrength = in_voice->consonantStrength;
    if (mask & SV_VOICE_F_SINGERS)     r->voice.numSingers = in_voice->numSingers;
    if (mask & SV_VOICE_F_SPACING)     r->voice.stereoSpacing = in_voice->stereoSpacing;
    return SV_OK;
}

sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice) {
    return sv_group_ref_set_voice_fields(ref, in_voice, SV_VOICE_F_ALL);
}

sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out_voice) {
    if (!track || !out_voice) return SV_ERR_NULL_PTR;
    MockTrack* t = (MockTrack*)track;
    if (t->num_groups <= 0 || !t->groups[0]) return SV_ERR_NOT_READY;   /* live parity: no main ref */
    return sv_group_ref_get_voice((sv_group_ref_t*)t->groups[0], out_voice);
}

sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice) {
    return sv_track_set_voice_fields(track, in_voice, SV_VOICE_F_ALL);
}

sv_error_t sv_track_set_voice_fields(sv_track_t* track, const sv_voice_info_t* in_voice, uint32_t mask) {
    if (!track || !in_voice) return SV_ERR_NULL_PTR;
    MockTrack* t = (MockTrack*)track;
    if (t->num_groups <= 0 || !t->groups[0]) return SV_ERR_NOT_READY;
    return sv_group_ref_set_voice_fields((sv_group_ref_t*)t->groups[0], in_voice, mask);
}

sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref, sv_database_desc_t* out) {
    if (!ref || !out) return SV_ERR_NULL_PTR;
    *out = ((MockGroupRef*)ref)->database;
    return SV_OK;
}

sv_error_t sv_group_ref_set_database(sv_group_ref_t* ref, const sv_database_desc_t* in) {
    if (!ref || !in) return SV_ERR_NULL_PTR;
    if (!in->name[0]) return SV_ERR_INVALID_ARG;
    /* Bind only to descriptors already present in the mock project (live parity:
     * binding by arbitrary name is not verified against any catalog). */
    sv_project_t* proj = sv_get_current_project();
    if (proj) {
        int tracks = sv_project_get_track_count(proj);
        for (int i = 0; i < tracks; i++) {
            MockGroupRef* donor = NULL;
            MockTrack* t = (MockTrack*)sv_project_get_track(proj, i);
            for (int g = 0; t && g < t->num_groups; g++) {
                if (strcmp(t->groups[g]->database.name, in->name) == 0) { donor = t->groups[g]; break; }
            }
            if (donor) { ((MockGroupRef*)ref)->database = donor->database; return SV_OK; }
        }
    }
    return SV_ERR_INVALID_ARG;
}

sv_error_t sv_track_get_database(sv_track_t* track, sv_database_desc_t* out) {
    if (!track || !out) return SV_ERR_NULL_PTR;
    MockTrack* t = (MockTrack*)track;
    if (t->num_groups <= 0 || !t->groups[0]) return SV_ERR_NOT_READY;
    return sv_group_ref_get_database((sv_group_ref_t*)t->groups[0], out);
}

sv_error_t sv_track_set_database(sv_track_t* track, const sv_database_desc_t* in) {
    if (!track || !in) return SV_ERR_NULL_PTR;
    MockTrack* t = (MockTrack*)track;
    if (t->num_groups <= 0 || !t->groups[0]) return SV_ERR_NOT_READY;
    return sv_group_ref_set_database((sv_group_ref_t*)t->groups[0], in);
}

bool sv_run_on_main_thread(void (*cb)(void*), void* param) {
    /* offline mock executes inline and always succeeds */
    if (cb) cb(param);
    return true;
}

/* ============================================================================
 * Script Session Model (mock parity with sv_live)
 * ============================================================================ */

bool sv_session_is_active(void) { return g_mockSessionActive; }
int  sv_session_commit_count(void) { return g_mockSessionCommits; }

sv_error_t sv_session_begin(void) {
    if (!g_mock_project) sv_init();
    g_mockSessionActive = true;
    return g_mock_project ? SV_OK : SV_ERR_INTERNAL;
}

sv_error_t sv_session_finish(void) {
    if (!g_mockSessionActive) return SV_ERR_NOT_INITIALIZED;
    g_mockSessionCommits++;
    g_mockSessionActive = false;
    return SV_OK;
}

sv_error_t sv_session_end(void) {
    sv_error_t err = g_mockSessionActive ? sv_session_finish() : SV_OK;
    return err;
}

void* sv_session_env(void) { return (void*)g_mock_project; }
void* sv_session_document(void) { return (void*)g_mock_project; }
sv_error_t sv_session_wire(void) { return g_mock_project ? SV_OK : SV_ERR_INTERNAL; }

sv_error_t sv_open_project(const char* utf8_path) {
    (void)utf8_path;
    return SV_ERR_UNSUPPORTED;  /* offline mock performs no disk or project I/O */
}

sv_error_t sv_session_eval(const char* source) {
    if (!source || !source[0]) return SV_ERR_INVALID_ARG;
    return SV_ERR_UNSUPPORTED;
}
