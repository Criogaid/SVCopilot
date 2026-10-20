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
#include "../../core/sv_note_contract.h"
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "../../core/sv_project_singers.h"
#include "../../core/sv_voice_contract.h"
#include "../../core/sv_database_contract.h"
#include "../../core/sv_automation_contract.h"
#include "../../core/sv_f0_contract.h"
#include "../../core/sv_fx_contract.h"

#define MAX_MOCK_NOTES      1024
#define MAX_MOCK_GROUPS     64
#define MAX_MOCK_TRACKS     32
#define MAX_MOCK_POINTS     512
#define MAX_MOCK_TEMPOS     64
#define MAX_MOCK_METERS     64

typedef struct MockGroup MockGroup;
typedef struct {
    char lyrics[SV_MOCK_TEXT_BYTES];
    char phonemes[SV_MOCK_TEXT_BYTES];
    char language_override[32];   /* Note.getLanguageOverride parity */
    int   detune;                 /* cents, Note+0x68 parity */
    int64_t onset;
    int64_t duration;
    double  pitch;
    MockGroup* parent;             /* Membership is independent of reset ownership. */
} MockNote;

struct MockGroup {
    char name[SV_MOCK_TEXT_BYTES];
    char uuid[40];                /* NoteGroup.getUUID parity (stable per instance) */
    MockNote* notes[MAX_MOCK_NOTES];
    int num_notes;
};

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

typedef struct MockAutomation {
    char type[64];
    sv_auto_point_t points[MAX_MOCK_POINTS];
    int num_points;
    struct MockAutomation* next;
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

static bool mock_text_fits(const char* text, size_t capacity) {
    if (!text) return true;
    if (strnlen(text, capacity) == capacity) return false;
    return MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1, NULL, 0) != 0;
}
static bool mock_text_valid(const char* text) {
    return mock_text_fits(text, SV_MOCK_TEXT_BYTES);
}

/* Allocation registries: the mock owns everything its factories return;
 * teardown (reset / create_project) frees through these lists. */
static MockNote*     s_allNotes[MAX_MOCK_NOTES];    static int s_numNotes;
static MockGroup*    s_allGroups[MAX_MOCK_GROUPS];   static int s_numGroups;
static MockGroupRef* s_allRefs[MAX_MOCK_GROUPS];     static int s_numRefs;
static MockTrack*    s_allTracks[MAX_MOCK_TRACKS];   static int s_numTracks;
static MockAutomation* s_allAutomations;

/* Identity checks before interpreting Note/Group memory. These describe only
 * the current offline registry, not host RTTI or stale-pointer safety. */
static MockNote* mock_note(void* pointer) {
    for (int i = 0; i < s_numNotes; ++i) if (s_allNotes[i] == pointer) return s_allNotes[i];
    return NULL;
}
static MockGroup* mock_group(void* pointer) {
    for (int i = 0; i < s_numGroups; ++i) if (s_allGroups[i] == pointer) return s_allGroups[i];
    return NULL;
}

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
    v->loudnessDb = v->tension = v->breathiness = v->gender = v->toneShift = v->consonantStrength = NAN;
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


/* Offline inverse operations. Removed entities stay registered until reset;
 * content/index/membership history is modeled, native destruction and fresh
 * object identity are not. Reacquire after history even in mock callers. */
#define MAX_UNDO_OPS 256
typedef enum { MU_NOTE_FIELD, MU_NOTE_ADDED, MU_NOTE_REMOVED, MU_TRACK_ADDED, MU_TRACK_REMOVED } MockUndoKind;
typedef struct {
    double pitch;
    int64_t onset, duration;
    char lyrics[SV_MOCK_TEXT_BYTES], phonemes[SV_MOCK_TEXT_BYTES];
    char language_override[32];
    int detune;
} MockNoteSnap;
typedef struct {
    MockUndoKind kind;
    MockNote* note; MockGroup* group; MockTrack* track;
    MockNoteSnap old, neu;
    int note_index;
} MockUndoOp;
static MockUndoOp s_undoStack[MAX_UNDO_OPS]; static int s_undoTop;
static MockUndoOp s_redoStack[MAX_UNDO_OPS]; static int s_redoTop;

static void sv_mock_snap_note(MockNote* n, MockNoteSnap* s) {
    s->pitch = n->pitch; s->onset = n->onset; s->duration = n->duration;
    memcpy(s->lyrics, n->lyrics, sizeof(s->lyrics));
    memcpy(s->phonemes, n->phonemes, sizeof(s->phonemes));
    memcpy(s->language_override, n->language_override, sizeof(s->language_override));
    s->detune = n->detune;
}

static void sv_mock_apply_note_snap(MockNote* n, const MockNoteSnap* s) {
    n->pitch = s->pitch; n->onset = s->onset; n->duration = s->duration;
    memcpy(n->lyrics, s->lyrics, sizeof(n->lyrics));
    memcpy(n->phonemes, s->phonemes, sizeof(n->phonemes));
    memcpy(n->language_override, s->language_override, sizeof(n->language_override));
    n->detune = s->detune;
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
    if (!n->parent) return; /* Official detached setters do not record a group action. */
    MockUndoOp op = {.kind = MU_NOTE_FIELD, .note = n};
    sv_mock_snap_note(n, &op.old);
    op.neu = *neu;
    sv_mock_push_op(&op);
}

static void mock_group_remove_ptr(MockGroup* g, MockNote* n) {
    for (int i = 0; i < g->num_notes; i++) {
        if (g->notes[i] == n) {
            for (int j = i; j < g->num_notes - 1; j++) g->notes[j] = g->notes[j + 1];
            g->num_notes--;
            g->notes[g->num_notes] = NULL;
            n->parent = NULL;
            return;
        }
    }
}

static void mock_group_insert_at(MockGroup* g, MockNote* n, int idx) {
    if (g->num_notes >= MAX_MOCK_NOTES || idx < 0 || idx > g->num_notes || n->parent) return;
    for (int i = g->num_notes; i > idx; i--) g->notes[i] = g->notes[i - 1];
    g->notes[idx] = n;
    g->num_notes++;
    n->parent = g;
}


static void sv_mock_free_all(void) {
    ++s_generation;
    g_mockSessionActive = false;
    g_mockSessionCommits = 0;
    for (int i = 0; i < s_numNotes; i++)  free(s_allNotes[i]);
    for (int i = 0; i < s_numRefs; i++)   free(s_allRefs[i]);
    for (int i = 0; i < s_numGroups; i++) free(s_allGroups[i]);
    for (int i = 0; i < s_numTracks; i++) free(s_allTracks[i]);
    while (s_allAutomations) {
        MockAutomation* next = s_allAutomations->next;
        free(s_allAutomations);
        s_allAutomations = next;
    }
    free(g_mock_project);
    s_numNotes = s_numGroups = s_numRefs = s_numTracks = 0;
    s_undoTop = s_redoTop = 0;   /* history belongs to the torn-down world */
    g_mock_project = NULL;
}

void sv_mock_reset(void) {
    sv_mock_create_project("MockProject.svp");
}

sv_project_t* sv_mock_create_project(const char* name) {
    if (!mock_text_fits(name, sizeof(((MockProject*)0)->file_name))) return NULL;
    /* The argument may borrow the current project's own filename. */
    char file_name[MAX_PATH] = {0};
    snprintf(file_name, sizeof(file_name), "%s", name ? name : "MockProject.svp");
    sv_mock_free_all();   /* replace semantics: release the previous world first */
    MockProject* proj = (MockProject*)calloc(1, sizeof(MockProject));
    if (!proj) return NULL;

    memcpy(proj->file_name, file_name, sizeof(file_name));
    
    proj->timeaxis.num_tempos = 1;
    proj->timeaxis.tempos[0].blick = 0;
    proj->timeaxis.tempos[0].bpm = 120.0;

    proj->timeaxis.num_meters = 1;
    proj->timeaxis.meters[0].blick = 0;
    proj->timeaxis.meters[0].measure = 0;
    proj->timeaxis.meters[0].numerator = 4;
    proj->timeaxis.meters[0].denominator = 4;

    proj->playback.status = SV_PLAYBACK_STOPPED;
    proj->playback.playhead = 0.0;
    proj->playback.looping = false;
    g_mock_project = proj;
    return (sv_project_t*)proj;
}

sv_track_t* sv_mock_create_track(const char* name) {
    if (s_numTracks >= MAX_MOCK_TRACKS || !mock_text_valid(name)) return NULL;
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
    if (s_numGroups >= MAX_MOCK_GROUPS || !mock_text_valid(name)) return NULL;
    MockGroup* grp = (MockGroup*)calloc(1, sizeof(MockGroup));
    if (!grp) return NULL;
    snprintf(grp->name, sizeof(grp->name), "%s", name ? name : "Main Group");
    snprintf(grp->uuid, sizeof(grp->uuid), "mock-uuid-%u", ++s_mockUuidCounter);
    sv_mock_registry_add_group(grp);
    return (sv_note_group_t*)grp;
}

sv_group_ref_t* sv_mock_create_group_ref(sv_note_group_t* target) {
    if (s_numRefs >= MAX_MOCK_GROUPS || (target && !mock_group(target))) return NULL;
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
    if (!mock_text_valid(lyrics) || !mock_text_valid(phonemes)) return NULL;
    MockNote* n = (MockNote*)sv_note_create();
    if (!n) return NULL;
    if (sv_note_set_pitch((sv_note_t*)n, pitch) != SV_OK ||
        sv_note_set_onset((sv_note_t*)n, onset) != SV_OK ||
        sv_note_set_duration((sv_note_t*)n, duration) != SV_OK) {
        sv_mock_registry_remove_note(n);
        free(n);
        return NULL;
    }
    snprintf(n->lyrics, sizeof(n->lyrics), "%s", lyrics ? lyrics : "la");
    snprintf(n->phonemes, sizeof(n->phonemes), "%s", phonemes ? phonemes : "l aa");
    return (sv_note_t*)n;
}

sv_automation_t* sv_mock_create_automation(const char* type) {
    if (!mock_text_fits(type, sizeof(((MockAutomation*)0)->type))) return NULL;
    MockAutomation* a = (MockAutomation*)calloc(1, sizeof(MockAutomation));
    if (!a) return NULL;
    snprintf(a->type, sizeof(a->type), "%s", type ? type : "tension");
    a->next = s_allAutomations;
    s_allAutomations = a;
    return (sv_automation_t*)a;
}

void sv_mock_playback_tick(double delta_seconds) {
    if (!g_mock_project || !isfinite(delta_seconds) || delta_seconds < 0.0) return;
    MockPlayback* pb = &g_mock_project->playback;
    if (pb->status == SV_PLAYBACK_PLAYING || pb->status == SV_PLAYBACK_LOOPING) {
        pb->playhead += delta_seconds;
        double max_sec = sv_blick_to_seconds(sv_project_get_duration((sv_project_t*)g_mock_project), 120.0);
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
    if (!g_mock_project && !sv_mock_create_project("MockProject.svp")) return SV_ERR_INTERNAL;
    return SV_OK;
}

bool sv_is_ready(void) {
    return g_mock_project != NULL;
}

sv_project_t* sv_get_current_project(void) {
    if (!g_mock_project) sv_init();
    return (sv_project_t*)g_mock_project;
}

sv_editor_t* sv_get_main_editor(void) {
    if (!g_mock_project) sv_init();
    return g_mock_project ? (sv_editor_t*)&g_mock_project->editor : NULL;
}

sv_playback_t* sv_get_playback_control(void) {
    if (!g_mock_project) sv_init();
    return g_mock_project ? (sv_playback_t*)&g_mock_project->playback : NULL;
}

/* --- Note --- */
sv_note_t* sv_note_create(void) {
    /* RV note-collection-setters-v1/{cold-live-v1,live-replay-v2}: canonical
     * factory fields are pitch60, time0, empty text, detached. Offline memory
     * remains reset-owned; this does not model native session disposal. */
    if (s_numNotes >= MAX_MOCK_NOTES) return NULL;
    MockNote* n = (MockNote*)calloc(1, sizeof(MockNote));
    if (n) {
        n->pitch = 60.0;
        sv_mock_registry_add_note(n);
    }
    return (sv_note_t*)n;
}
double sv_note_get_pitch(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->pitch : 0.0;
}

sv_error_t sv_note_set_pitch(sv_note_t* note, double pitch) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    int32_t integer;
    if (!sv_note_pitch_value(pitch, &integer)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.pitch = integer;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->pitch = neu.pitch;
    return SV_OK;
}

int64_t sv_note_get_onset(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->onset : 0;
}

sv_error_t sv_note_set_onset(sv_note_t* note, int64_t onset_blick) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.onset = onset_blick;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->onset = onset_blick;
    return SV_OK;
}

int64_t sv_note_get_duration(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->duration : 0;
}

sv_error_t sv_note_set_duration(sv_note_t* note, int64_t duration_blick) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    if (duration_blick <= 0) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu); neu.duration = duration_blick;
    sv_mock_note_field_before((MockNote*)note, &neu);
    ((MockNote*)note)->duration = duration_blick;
    return SV_OK;
}

const char* sv_note_get_lyrics(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->lyrics : "";
}

sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* lyrics) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    if (!mock_text_valid(lyrics)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu);
    snprintf(neu.lyrics, sizeof(neu.lyrics), "%s", lyrics ? lyrics : "");
    sv_mock_note_field_before((MockNote*)note, &neu);
    snprintf(((MockNote*)note)->lyrics, sizeof(((MockNote*)note)->lyrics), "%s", neu.lyrics);
    return SV_OK;
}

const char* sv_note_get_phonemes(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->phonemes : "";
}

sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* phonemes) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    if (!mock_text_valid(phonemes)) return SV_ERR_INVALID_ARG;
    MockNoteSnap neu; sv_mock_snap_note((MockNote*)note, &neu);
    snprintf(neu.phonemes, sizeof(neu.phonemes), "%s", phonemes ? phonemes : "");
    sv_mock_note_field_before((MockNote*)note, &neu);
    snprintf(((MockNote*)note)->phonemes, sizeof(((MockNote*)note)->phonemes), "%s", neu.phonemes);
    return SV_OK;
}

bool sv_note_is_detached(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n && !n->parent;
}

sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note) {
    /* Live parity: this build's official getter is a constant true. */
    return mock_note(note) ? SV_PITCH_MODE_AUTO : SV_PITCH_MODE_MANUAL;
}

sv_error_t sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode) {
    if (!note) return SV_ERR_NULL_PTR;
    if (!mock_note(note)) return SV_ERR_INVALID_ARG;
    if (mode != SV_PITCH_MODE_MANUAL && mode != SV_PITCH_MODE_AUTO) return SV_ERR_INVALID_ARG;
    return SV_ERR_UNSUPPORTED; /* live parity: build 131585 registers no setter */
}

/* Note-layer extras: field accessors mirroring the live offsets (detune, lang). */
int sv_note_get_detune(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->detune : 0;
}

const char* sv_note_get_language_override(sv_note_t* note) {
    MockNote* n = mock_note(note);
    return n ? n->language_override : "";
}

/* Match the explicit actual-parent assertion, not a separate mock bracket. */
static sv_error_t mock_note_parent(sv_note_t* note, sv_note_group_t* group) {
    if (!note || !group) return SV_ERR_NULL_PTR;
    MockNote* n = mock_note(note);
    MockGroup* g = mock_group(group);
    return n && g && n->parent == g ? SV_OK : SV_ERR_INVALID_ARG;
}
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch) {
    sv_error_t status = mock_note_parent(note, grp);
    return status == SV_OK ? sv_note_set_pitch(note, pitch) : status;
}

sv_error_t sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset_blick) {
    sv_error_t status = mock_note_parent(note, grp);
    return status == SV_OK ? sv_note_set_onset(note, onset_blick) : status;
}

sv_error_t sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t duration_blick) {
    sv_error_t status = mock_note_parent(note, grp);
    return status == SV_OK ? sv_note_set_duration(note, duration_blick) : status;
}

sv_error_t sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics) {
    if (!lyrics) return SV_ERR_NULL_PTR;
    sv_error_t status = mock_note_parent(note, grp);
    return status == SV_OK ? sv_note_set_lyrics(note, lyrics) : status;
}

sv_error_t sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* phonemes) {
    if (!phonemes) return SV_ERR_NULL_PTR;
    sv_error_t status = mock_note_parent(note, grp);
    return status == SV_OK ? sv_note_set_phonemes(note, phonemes) : status;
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
    MockGroup* g = mock_group(group);
    return g ? g->num_notes : 0;
}

sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    if (!group || index < 0) return NULL;
    MockGroup* g = mock_group(group);
    if (!g) return NULL;
    if (index >= g->num_notes) return NULL;
    return (sv_note_t*)g->notes[index];
}

sv_error_t sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note) {
    if (!group || !note) return SV_ERR_NULL_PTR;
    /* RV note-collection-setters-v1/static-v1..v4 and live-v2: detached
     * validation, signed onset/duration ordering and saved-position history.
     * Equal keys use a stable offline policy, not proven host tie ordering. */
    MockGroup* g = mock_group(group);
    MockNote* n = mock_note(note);
    if (!g || !n || n->parent) return SV_ERR_INVALID_ARG;
    if (g->num_notes >= MAX_MOCK_NOTES) return SV_ERR_INTERNAL;
    int index = 0;
    while (index < g->num_notes && (g->notes[index]->onset < n->onset ||
           (g->notes[index]->onset == n->onset && g->notes[index]->duration <= n->duration))) ++index;
    MockUndoOp op = {.kind = MU_NOTE_ADDED, .note = n, .group = g, .note_index = index};
    sv_mock_snap_note(n, &op.old);
    mock_group_insert_at(g, n, index);
    sv_mock_push_op(&op);
    return SV_OK;
}

sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group) return SV_ERR_NULL_PTR;
    if (index < 0) return SV_ERR_INVALID_ARG;
    MockGroup* g = mock_group(group);
    if (!g) return SV_ERR_INVALID_ARG;
    if (index >= g->num_notes) return SV_ERR_OUT_OF_RANGE;
    MockNote* removed = g->notes[index];
    MockUndoOp op = {.kind = MU_NOTE_REMOVED, .note = removed, .group = g, .note_index = index};
    sv_mock_snap_note(removed, &op.old);
    mock_group_remove_ptr(g, removed);
    sv_mock_push_op(&op);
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
    if (!ref) {
        /* This fresh group has not escaped; failed composition owns rollback. */
        s_allGroups[--s_numGroups] = NULL;
        free(grp);
        return -4;
    }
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
    if (index >= a->num_points) return SV_ERR_OUT_OF_RANGE;
    *out_point = a->points[index];
    return SV_OK;
}

sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve) return SV_ERR_NULL_PTR;
    MockAutomation* a = (MockAutomation*)auto_curve;
    /* Offline definition snapshot, build131585 automation-setters-v1 native
     * table. Live obtains its actual bounds from official getDefinition.
     * Unknown IDs use the first native row; vocal modes use their shared row. */
    static const struct { const char* type; double lower, upper; } definitions[] = {
        {"pitchDelta",-1200,1200},{"vibratoEnv",0,2},{"loudness",-48,24},
        {"tension",-2,2},{"breathiness",-2,2},{"voicing",0,1},{"gender",-2,2},
        {"toneShift",-800,800},{"mouthOpening",-1,1},{"vocalMode",-150,150},{"rapIntonation",0,1}
    };
    size_t definition = 0;
    for (size_t i = 0; i < sizeof(definitions)/sizeof(definitions[0]); i++)
        if (!strcmp(a->type, definitions[i].type) || (i == 9 && !strncmp(a->type,"vocalMode_",10))) { definition=i; break; }
    sv_error_t status = sv_automation_value_validate(value,definitions[definition].lower,definitions[definition].upper);
    if (status != SV_OK) return status;
    int index = 0;
    while (index < a->num_points && a->points[index].blick < blick) index++;
    if (index < a->num_points && a->points[index].blick == blick) {
        a->points[index].value = (double)(float)value;
        return SV_OK;
    }
    if (a->num_points >= MAX_MOCK_POINTS) return SV_ERR_INTERNAL;
    memmove(&a->points[index+1], &a->points[index], (size_t)(a->num_points-index)*sizeof(a->points[0]));
    a->points[index].blick = blick;
    a->points[index].value = (double)(float)value;
    a->num_points++;
    return SV_OK;
}

sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    if (!auto_curve) return SV_ERR_NULL_PTR;
    if (index < 0) return SV_ERR_INVALID_ARG;
    MockAutomation* a = (MockAutomation*)auto_curve;
    if (index >= a->num_points) return SV_ERR_OUT_OF_RANGE;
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

/* Host parity: marks are keyed and sorted by blick; adding at an existing
 * blick replaces the mark instead of appending a duplicate. */
sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (!isfinite(bpm) || bpm <= 0.0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    for (int i = 0; i < ta->num_tempos; i++) {
        if (ta->tempos[i].blick == blick) { ta->tempos[i].bpm = bpm; return SV_OK; }
        if (ta->tempos[i].blick > blick) {
            if (ta->num_tempos >= MAX_MOCK_TEMPOS) return SV_ERR_INTERNAL;
            memmove(&ta->tempos[i + 1], &ta->tempos[i], sizeof(sv_tempo_mark_t) * (size_t)(ta->num_tempos - i));
            ta->tempos[i].blick = blick;
            ta->tempos[i].bpm = bpm;
            ta->num_tempos++;
            return SV_OK;
        }
    }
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

/* Official semantics: a mark's blick is derived by walking the meter map
 * (4/4 by default before the first mark). */
static void mock_meter_recompute(MockTimeAxis* ta) {
    int64_t blick = 0;
    int prev_measure = 0, num = 4, den = 4;
    for (int i = 0; i < ta->num_meters; i++) {
        sv_meter_mark_t* m = &ta->meters[i];
        blick += ((int64_t)num * 4 * SV_BLICK_PER_QUARTER / den) * (m->measure - prev_measure);
        m->blick = blick;
        prev_measure = m->measure; num = m->numerator; den = m->denominator;
    }
}

sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int measure, int num, int den) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (measure < 0 || num <= 0 || den <= 0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    for (int i = 0; i < ta->num_meters; i++) {
        if (ta->meters[i].measure == measure) {
            ta->meters[i].numerator = num;
            ta->meters[i].denominator = den;
            mock_meter_recompute(ta);
            return SV_OK;
        }
        if (ta->meters[i].measure > measure) {
            if (ta->num_meters >= MAX_MOCK_METERS) return SV_ERR_INTERNAL;
            memmove(&ta->meters[i + 1], &ta->meters[i], sizeof(sv_meter_mark_t) * (size_t)(ta->num_meters - i));
            ta->meters[i].measure = measure;
            ta->meters[i].numerator = num;
            ta->meters[i].denominator = den;
            ta->num_meters++;
            mock_meter_recompute(ta);
            return SV_OK;
        }
    }
    if (ta->num_meters >= MAX_MOCK_METERS) return SV_ERR_INTERNAL;
    ta->meters[ta->num_meters].measure = measure;
    ta->meters[ta->num_meters].numerator = num;
    ta->meters[ta->num_meters].denominator = den;
    ta->num_meters++;
    mock_meter_recompute(ta);
    return SV_OK;
}

sv_error_t sv_timeaxis_remove_meter_mark(sv_timeaxis_t* timeaxis, int measure) {
    if (!timeaxis) return SV_ERR_NULL_PTR;
    if (measure < 0) return SV_ERR_INVALID_ARG;
    MockTimeAxis* ta = (MockTimeAxis*)timeaxis;
    for (int i = 0; i < ta->num_meters; i++) {
        if (ta->meters[i].measure == measure) {
            memmove(&ta->meters[i], &ta->meters[i + 1],
                    sizeof(sv_meter_mark_t) * (size_t)(ta->num_meters - i - 1));
            ta->num_meters--;
            mock_meter_recompute(ta);
            return SV_OK;
        }
    }
    return SV_OK; /* absence is a no-op, like the official boolean */
}

/* --- Project --- */
const char* sv_project_get_file_name(sv_project_t* project) {
    return project ? ((MockProject*)project)->file_name : "";
}

int64_t sv_project_get_duration(sv_project_t* project) {
    /* Live parity: the official getter computes the extent of all note
     * content; there is no stored duration field. */
    MockProject* p = (MockProject*)project;
    if (!p) return 0;
    int64_t end = 0;
    for (int t = 0; t < p->num_tracks; t++) {
        for (int g = 0; g < p->tracks[t]->num_groups; g++) {
            MockGroupRef* ref = p->tracks[t]->groups[g];
            if (!ref || !ref->target) continue;
            for (int i = 0; i < ref->target->num_notes; i++) {
                MockNote* n = ref->target->notes[i];
                int64_t note_end = ref->time_offset + n->onset + n->duration;
                if (note_end > end) end = note_end;
            }
        }
    }
    return end;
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
    MockUndoOp op = {.kind = MU_TRACK_ADDED, .track = (MockTrack*)track};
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
        MockUndoOp op = {.kind = MU_TRACK_REMOVED, .track = removed};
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
    case MU_NOTE_REMOVED:
        sv_mock_apply_note_snap(op->note, &op->old);
        mock_group_insert_at(op->group, op->note, op->note_index); break;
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
    case MU_NOTE_ADDED:
        sv_mock_apply_note_snap(op->note, &op->old);
        mock_group_insert_at(op->group, op->note, op->note_index); break;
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

sv_error_t sv_mixer_get_fx_params_v2(sv_mixer_t* mixer, sv_fx_params_v2_t* out_params) {
    if (!mixer || !out_params) return SV_ERR_NULL_PTR;
    /* The legacy mock DSP state is not the complete official dictionary. */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_mixer_set_fx_params_v2(sv_mixer_t* mixer, const sv_fx_params_v2_t* in_params) {
    if (!mixer || !in_params) return SV_ERR_NULL_PTR;
    const sv_error_t status = sv_fx_validate(in_params);
    return status == SV_OK ? SV_ERR_UNSUPPORTED : status;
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
    /* Live parity: the official status vocabulary has no paused state; the
     * real pause core leaves status "stopped" with the playhead retained. */
    ((MockPlayback*)playback)->status = SV_PLAYBACK_STOPPED;
    return SV_OK;
}

sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    if (!playback) return SV_ERR_NULL_PTR;
    if (!isfinite(seconds) || seconds < 0.0) return SV_ERR_INVALID_ARG;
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
    if (!project || !group_ref || !out_samples || !out_count) return SV_ERR_NULL_PTR;
    size_t count;
    sv_error_t status = sv_f0_sample_count(blick_begin, blick_end, step_blick, max_samples, &count);
    if (status != SV_OK) return status;
    if (!count) { *out_count = 0; return SV_OK; }
    if ((MockProject*)project != g_mock_project) return SV_ERR_OUT_OF_PROJECT;
    bool typed = false, member = false;
    for (int i = 0; i < s_numRefs; ++i) if (s_allRefs[i] == (MockGroupRef*)group_ref) typed = true;
    if (!typed) return SV_ERR_INVALID_ARG;
    for (int ti = 0; ti < sv_project_get_track_count(project) && !member; ++ti) {
        sv_track_t* track = sv_project_get_track(project, ti);
        for (int ri = 0; ri < sv_track_get_num_groups(track) && !member; ++ri)
            member = group_ref == sv_track_get_group_ref(track, ri);
    }
    if (!member) return SV_ERR_OUT_OF_PROJECT;
    for (size_t i = 0; i < count; ++i) {
        const int64_t b = blick_begin + (int64_t)i * step_blick;
        out_samples[i].blick = b;
        out_samples[i].hasVoice = true;
        double t_sec = sv_blick_to_seconds(b, 120.0);
        out_samples[i].pitch = (float)(60.0 + 0.3 * sin(2.0 * 3.14159265 * 5.5 * t_sec));
    }
    *out_count = count;
    return SV_OK;
}

/* --- Mathematical Calculations & Unit Conversions --- */
#include "../../core/sv_math_contract.h"
double sv_pitch_to_freq(double pitch) {
    return sv_math_pitch_to_freq(pitch);
}

double sv_freq_to_pitch(double freq) {
    return sv_math_freq_to_pitch(freq);
}

int64_t sv_seconds_to_blick(double seconds, double bpm) {
    return sv_math_seconds_to_blick(seconds,bpm);
}

double sv_blick_to_seconds(int64_t blick, double bpm) {
    return sv_math_blick_to_seconds(blick,bpm);
}

int64_t sv_quarter_to_blick(double quarters) {
    return sv_math_quarter_to_blick(quarters);
}

double sv_blick_to_quarter(int64_t blick) {
    return sv_math_blick_to_quarter(blick);
}

int64_t sv_blick_round_div(int64_t val, int64_t unit) {
    return sv_math_blick_round_div(val,unit);
}

/* ============================================================================
 * In-Memory Mock Voice Database Pool
 * ============================================================================ */
/* kMockSingers lives at the top of the file (shared with the ref default voice). */

int sv_singers_get_project_count(void) {
    SvProjectSingers snapshot;sv_error_t status=sv_project_singers_snapshot(sv_get_current_project(),&snapshot);
    if(status!=SV_OK)return status;
    int count=snapshot.count;free(snapshot.items);return count;
}

/* Live parity: list the project's own bindings (see sv_sdk.h - a binding is
 * not an installation proof). kMockSingers stays the simulated catalogue for
 * sv_is_voice_valid and factory defaults. */
int sv_singers_scan_project(sv_singer_info_t* out_singers, int max_singers) {
    if(!out_singers)return SV_ERR_NULL_PTR;
    if(max_singers<=0)return SV_ERR_INVALID_ARG;
    SvProjectSingers snapshot;sv_error_t status=sv_project_singers_snapshot(sv_get_current_project(),&snapshot);
    if(status!=SV_OK)return status;
    int count=sv_project_singers_copy(&snapshot,out_singers,max_singers);free(snapshot.items);return count;
}

int sv_singers_get_installed_count(void) {return kMockSingerCount;}
int sv_singers_scan_installed(sv_singer_info_t* out_singers,int max_singers) {
    if(!out_singers)return SV_ERR_NULL_PTR;
    if(max_singers<=0)return SV_ERR_INVALID_ARG;
    if(max_singers<kMockSingerCount)return SV_ERR_OUT_OF_RANGE;
    memcpy(out_singers,kMockSingers,sizeof(kMockSingers));return kMockSingerCount;
}

sv_error_t sv_singers_get_installed_database(const char* name,const char* version,sv_database_desc_t* out) {
    if(!out)return SV_ERR_NULL_PTR;
    sv_error_t status=sv_installed_database_key_validate(name,version);
    if(status!=SV_OK)return status;
    const sv_singer_info_t* match=NULL;
    for(int i=0;i<kMockSingerCount;i++) {
        if(strcmp(name,kMockSingers[i].name)||strcmp(version,kMockSingers[i].version))continue;
        if(match)return SV_ERR_INVALID_ARG;
        match=&kMockSingers[i];
    }
    if(!match)return SV_ERR_INVALID_ARG;
    /* Explicit offline simulation: these catalogue fields are not host ABI or
     * installation evidence. Unmodelled phoneset/overrides remain empty. */
    sv_database_desc_t descriptor={0};
    snprintf(descriptor.name,sizeof(descriptor.name),"%s",match->name);
    snprintf(descriptor.language,sizeof(descriptor.language),"%s",match->language);
    snprintf(descriptor.version,sizeof(descriptor.version),"%s",match->version);
    snprintf(descriptor.backend,sizeof(descriptor.backend),"SVR3");
    *out=descriptor;
    return SV_OK;
}

bool sv_is_voice_valid(const char* vdb_uri) {
    if (!vdb_uri || !vdb_uri[0]) return false;
    for (int i = 0; i < kMockSingerCount; i++) {
        if (strcmp(kMockSingers[i].vdbUri, vdb_uri) == 0 ||
            strcmp(vdb_uri, kMockSingers[i].name) == 0) {
            return true;
        }
    }
    SvProjectSingers snapshot;if(sv_project_singers_snapshot(sv_get_current_project(),&snapshot)!=SV_OK)return false;
    bool valid=sv_project_singers_contains(&snapshot,vdb_uri);free(snapshot.items);return valid;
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
    sv_error_t status=sv_voice_fields_validate(in_voice,mask);
    if(status!=SV_OK)return status;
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
    const sv_database_desc_t copy=*in;
    sv_error_t status=sv_database_desc_validate(&copy);
    if(status!=SV_OK)return status;
    const char* fields[]={copy.name,copy.language,copy.phoneset,copy.language_override,
                         copy.phoneset_override,copy.backend,copy.version};
    for(size_t i=0;i<sizeof(fields)/sizeof(fields[0]);i++)
        if(!mock_text_valid(fields[i]))return SV_ERR_INVALID_ARG;
    /* Preserve all caller fields as the live descriptor setter does. This is
     * model assignment, not a claim that any named voice is installed. */
    ((MockGroupRef*)ref)->database=copy;
    return SV_OK;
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
    if (!g_mock_project && sv_init() != SV_OK) return SV_ERR_INTERNAL;
    g_mockSessionActive = true;
    return SV_OK;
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
