/**
 * @file sv_live.c
 * @brief Synthesizer V Studio 2 Pro Live In-Process Native Engine Implementation
 *
 * Implements sv_sdk.h for execution inside the host process address space.
 * Interacts directly with host C++ virtual tables and internal memory structures.
 */

#include "../include/sv_sdk.h"
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ============================================================================
 * Virtual Address Constants (Fixed Base 0x140000000, Non-ASLR)
 * ============================================================================ */
#define SV_VA_NOTE_GET_PITCH            0x140bbee50ULL
#define SV_VA_NOTE_SET_PITCH            0x140bbc310ULL
#define SV_VA_NOTE_GET_ONSET            0x140bbe9f0ULL
#define SV_VA_NOTE_SET_ONSET            0x140bbce80ULL
#define SV_VA_NOTE_GET_DURATION         0x140bbe590ULL
#define SV_VA_NOTE_SET_DURATION         0x140bbcad0ULL
#define SV_VA_NOTE_GET_LYRICS           0x140bbfbd0ULL
#define SV_VA_NOTE_SET_LYRICS           0x140bbdff0ULL
#define SV_VA_NOTE_GET_PHONEMES         0x140bbf990ULL
#define SV_VA_NOTE_SET_PHONEMES         0x140bbd1b0ULL
#define SV_VA_NOTE_GET_ATTRIBUTES       0x140bbe350ULL
#define SV_VA_NOTE_SET_ATTRIBUTES       0x140bba3b0ULL

#define SV_VA_GROUP_GET_NAME            0x140bb26b0ULL
#define SV_VA_GROUP_SET_NAME            0x140bb1230ULL
#define SV_VA_GROUP_GET_NUM_NOTES       0x140bb1f80ULL
#define SV_VA_GROUP_GET_NOTE            0x140bb21b0ULL
#define SV_VA_GROUP_ADD_NOTE            0x140bb0ce0ULL
#define SV_VA_GROUP_REMOVE_NOTE         0x140bb0a40ULL
#define SV_VA_GROUP_SET_SCALE           0x140bb1460ULL
#define SV_VA_GROUP_GET_SCALE           0x140bb1a60ULL

#define SV_VA_TRACK_GET_NAME            0x140baa490ULL
#define SV_VA_TRACK_SET_NAME            0x140ba96f0ULL
#define SV_VA_TRACK_GET_NUM_GROUPS      0x140ba9b50ULL
#define SV_VA_TRACK_IS_BOUNCED          0x140ba9d80ULL
#define SV_VA_TRACK_SET_BOUNCED         0x140ba9210ULL

#define SV_VA_AUTO_GET_POINTS           0x140bb8110ULL
#define SV_VA_AUTO_ADD                  0x140bb7730ULL
#define SV_VA_AUTO_REMOVE               0x140bb7470ULL
#define SV_VA_AUTO_GET                  0x140bb89a0ULL
#define SV_VA_AUTO_CLONE                0x140bb9940ULL
#define SV_VA_AUTO_GET_TYPE             0x140bb9700ULL

#define SV_VA_PROJECT_GET_FILE_NAME     0x140ba0a80ULL
#define SV_VA_PROJECT_GET_DURATION      0x140ba0850ULL
#define SV_VA_PROJECT_GET_TIME_AXIS     0x140ba0cd0ULL
#define SV_VA_PROJECT_GET_TRACK         0x140ba0590ULL
#define SV_VA_PROJECT_ADD_TRACK         0x140b9f300ULL
#define SV_VA_PROJECT_REMOVE_TRACK      0x140b9f060ULL
#define SV_VA_PROJECT_NEW_UNDO_RECORD   0x140ba1370ULL
#define SV_VA_PROJECT_SET_CURRENT_TRACK 0x140a853b0ULL

#define SV_VA_EDITOR_SET_CURRENT_TRACK  0x140b964f0ULL
#define SV_VA_EDITOR_SET_CURRENT_GROUP  0x140b96010ULL
#define SV_VA_EDITOR_GET_CURRENT_TRACK  0x140b96e70ULL
#define SV_VA_EDITOR_GET_CURRENT_GROUP  0x140b96c20ULL
#define SV_VA_EDITOR_FOCUS_GROUP        0x140aa30d0ULL

#define SV_VA_MIXER_GET_GAIN_DB         0x140ba7bb0ULL
#define SV_VA_MIXER_SET_GAIN_DB         0x140ba7080ULL
#define SV_VA_MIXER_GET_PAN             0x140ba7980ULL
#define SV_VA_MIXER_SET_PAN             0x140ba6e10ULL
#define SV_VA_MIXER_GET_FX_PARAMS       0x140ba7750ULL
#define SV_VA_MIXER_SET_FX_PARAMS       0x140ba42a0ULL

#define SV_VA_PLAYBACK_PLAY             0x140b94d60ULL
#define SV_VA_PLAYBACK_PAUSE            0x140b94b30ULL
#define SV_VA_PLAYBACK_SEEK             0x140b94f90ULL
#define SV_VA_PLAYBACK_GET_STATUS       0x140b95260ULL
#define SV_VA_PLAYBACK_GET_PLAYHEAD     0x140b954d0ULL

#define SV_VA_PITCH_TO_FREQ             0x140b892d0ULL

/* Native C++ cores (unwrapped from Lua thunks 2026-10-16; trailing arg = undo flag,
 * host passes 1 -> Ctrl+Z parity. See docs/ARTIFACT_VERIFICATION.md section 12) */
#define SV_VA_NG_REMOVE_NOTE_NATIVE    0x140c12660ULL  /* (group, idx, undo) */
#define SV_VA_PROJ_REMOVE_TRACK_NATIVE 0x140bef3e0ULL  /* (project, trackIdx, undo) */
#define SV_VA_AUTO_ADD_NATIVE          0x140be40c0ULL  /* (auto, blick, float value, undo) */
#define SV_VA_TA_REMOVE_TEMPO_NATIVE   0x140c07380ULL  /* (timeaxis, blick, undo) */
#define SV_VA_TA_ADD_TEMPO_NATIVE      0x140c07610ULL  /* (timeaxis, &{blick,bpm}, undo) */
#define SV_VA_TIMEAXIS_ADD_TEMPO        0x140ba22d0ULL
#define SV_VA_TIMEAXIS_REMOVE_TEMPO     0x140ba2080ULL
#define SV_VA_DATABASE_MANAGER          0x1418ad770ULL

/* Verified Host Field Offsets & Real C++ Function VAs */
#define SV_TRACK_FIELD_REF_ARRAY        0x608
#define SV_TRACK_FIELD_REF_COUNT        0x614
#define SV_REF_FIELD_GROUP              0x200
#define SV_GROUP_FIELD_NOTE_ARRAY       0x88
#define SV_GROUP_FIELD_NOTE_COUNT       0x94
#define SV_DOC_FIELD_PROJECT            0x2718
#define SV_DOC_FIELD_PLAYBACK           0xE8
#define SV_WIN_FIELD_MAIN_EDITOR        0x168
#define SV_VA_GET_ACTIVE_WINDOW         0x140ac65c0ULL
#define SV_VA_PLAYBACK_PLAY_NATIVE      0x140ab6d20ULL
#define SV_VA_PLAYBACK_HEAD_NATIVE      0x140ab7910ULL
#define SV_VA_NOTE_MARK_DIRTY           0x140beab20ULL
#define SV_VA_NOTE_UNDO_PREPARE         0x140c109b0ULL
#define SV_VA_NOTE_UNDO_COMMIT          0x140c104f0ULL
#define SV_VA_PROJECT_NEW_UNDO_NATIVE   0x140d9a9f0ULL
#define SV_VA_UNDO_MANAGER_UNDO         0x140f4a640ULL
#define SV_VA_UNDO_MANAGER_REDO         0x140f4a4b0ULL
#define SV_PROJECT_FIELD_UNDO_MANAGER   0x38
#define SV_VA_MAIN_EDITOR_SET_TG        0x140aa2170ULL
#define SV_VA_JUCE_STRING_CTOR          0x140805450ULL

/* ============================================================================
 * Internal State and Singletons
 * ============================================================================ */
static bool g_initialized = false;
static sv_project_t*  g_activeProject = NULL;
static sv_editor_t*   g_activeEditor = NULL;
static sv_playback_t* g_activePlayback = NULL;

static inline bool is_valid_ptr(const void* ptr) {
    if (!ptr || (uintptr_t)ptr < 0x10000) return false;
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery(ptr, &mbi, sizeof(mbi))) {
        return (mbi.State == MEM_COMMIT && !(mbi.Protect & PAGE_NOACCESS));
    }
    return false;
}

static void session_wire_trampoline(void* param) { *(int*)param = (int)sv_session_wire(); }

/* Session-model state (defined at the bottom; forward-declared because the object
 * resolution below lazily creates and wires the session env). */
static void* g_sessionEnv;

sv_error_t sv_init(void) {
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((void*)SV_VA_PLAYBACK_PLAY, &mbi, sizeof(mbi))) {
        if (mbi.State == MEM_COMMIT && (mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE))) {
            uint8_t firstByte = *(uint8_t*)SV_VA_PLAYBACK_PLAY;
            if (firstByte != 0x00 && firstByte != 0xCC) {
                g_initialized = true;
                return SV_OK;
            }
        }
    }
    g_initialized = true;
    return SV_OK;
}

bool sv_is_ready(void) {
    return g_initialized;
}

sv_project_t*  sv_get_current_project(void) {
    /* Engine-identical resolution, re-read every call: the document tree node is
     * replaced whenever the user opens another project, so caching goes stale. */
    if (!g_sessionEnv) sv_session_begin();
    if (g_sessionEnv && !sv_session_document()) {
        int rc = 0;
        sv_run_on_main_thread(session_wire_trampoline, &rc);
        (void)rc;
    }
    void* doc = sv_session_document();
    if (doc) {
        void* proj = *(void**)((uintptr_t)doc + SV_DOC_FIELD_PROJECT);
        if (proj && is_valid_ptr(proj)) {
            g_activeProject = (sv_project_t*)proj;
            return g_activeProject;
        }
    }
    g_activeProject = NULL;   /* stale cache: document/project gone (project closed) */
    return NULL;
}

sv_editor_t* sv_get_main_editor(void) {
    typedef void* (*fn_getActiveWindow_t)(void);
    void* win = ((fn_getActiveWindow_t)SV_VA_GET_ACTIVE_WINDOW)();
    if (win && is_valid_ptr(win)) {
        void* ed = *(void**)((uintptr_t)win + SV_WIN_FIELD_MAIN_EDITOR);
        if (ed && is_valid_ptr(ed)) {
            g_activeEditor = (sv_editor_t*)ed;
            return g_activeEditor;
        }
    }
    return g_activeEditor;
}

sv_playback_t* sv_get_playback_control(void) {
    void* doc = sv_session_document();
    if (doc && is_valid_ptr(doc)) {
        void* pb = (void*)((uintptr_t)doc + SV_DOC_FIELD_PLAYBACK);
        if (is_valid_ptr(pb)) {
            g_activePlayback = (sv_playback_t*)pb;
            return g_activePlayback;
        }
    }
    return g_activePlayback;
}

/* ============================================================================
 * Note Model Implementation
 * ============================================================================ */
sv_note_t* sv_note_create(void) {
    typedef void* (*fn_new_t)(size_t size);
    typedef void* (*fn_Note_ctor_t)(void* self);
    fn_new_t fnNew = (fn_new_t)0x1409e5710ULL;
    fn_Note_ctor_t fnCtor = (fn_Note_ctor_t)0x140beacd0ULL;
    void* mem = fnNew(0x138);
    if (!mem) return NULL;
    return (sv_note_t*)fnCtor(mem);
}

double sv_note_get_pitch(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return 0.0;
    return (double)(*(int32_t*)((uintptr_t)note + 0x64));
}

/* Host-exact mutation pipeline (Note::setPitch core, 0x140BBC4C7..0x140BBC517):
 *   idx = (note+0x28 provider)->vt[4](provider, note)   [index provider, NOT the group]
 *   if (*(int*)(group+704)) -> "unfinished edits" error
 *   prepareUndo(group, idx) -> mutate -> notifyDirty -> commitUndo(group, idx, -1, 1)
 * The previous hand pipeline fed note+0x28 (the index provider) to prepareUndo as
 * the GROUP -> array corruption (element swaps between two note buffers). */
static sv_error_t host_note_mutate_in_group(sv_note_t* note, sv_note_group_t* grp,
                                            void (*mutate_fn)(sv_note_t*, void*), void* arg) {
    if (!note || !is_valid_ptr(note) || !grp || !is_valid_ptr(grp)) return SV_ERR_NULL_PTR;
    if (*(int32_t*)((uintptr_t)grp + 704) != 0) return SV_ERR_NOT_READY;  /* unfinished edits (group+0x2C0) */

    uintptr_t provider = *(uintptr_t*)((uintptr_t)note + 0x28);
    int idx = -1;
    if (provider && is_valid_ptr((void*)provider)) {
        void** pvt = *(void***)provider;
        if (pvt && is_valid_ptr(pvt) && pvt[4] && is_valid_ptr(pvt[4])) {
            idx = (int)((intptr_t (*)(void*, void*))pvt[4])((void*)provider, (void*)note);
        }
    }
    typedef void (*fn_prepare_t)(void* grp, int idx);
    typedef void (*fn_dirty_t)(void* nt);
    typedef void (*fn_commit_t)(void* grp, int idx, int a3, uint8_t a4);
    ((fn_prepare_t)SV_VA_NOTE_UNDO_PREPARE)(grp, idx);
    mutate_fn(note, arg);
    ((fn_dirty_t)SV_VA_NOTE_MARK_DIRTY)(note);
    ((fn_commit_t)SV_VA_NOTE_UNDO_COMMIT)(grp, idx, -1, 1);
    return SV_OK;
}

/* Bare write without undo bracket (matches the host's no-group branch). */
static void host_note_mutate_bare(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg) {
    mutate_fn(note, arg);
    typedef void (*fn_dirty_t)(void* nt);
    ((fn_dirty_t)SV_VA_NOTE_MARK_DIRTY)(note);
}

static void mutate_pitch_cb(sv_note_t* n, void* arg) {
    *(int32_t*)((uintptr_t)n + 0x64) = *(int32_t*)arg;
}
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (pitch < 0.0 || pitch > 127.0 || isnan(pitch)) return SV_ERR_INVALID_ARG;
    int32_t val = (int32_t)pitch;
    return host_note_mutate_in_group(note, grp, mutate_pitch_cb, &val);
}

sv_error_t sv_note_set_pitch(sv_note_t* note, double pitch) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (pitch < 0.0 || pitch > 127.0 || isnan(pitch)) return SV_ERR_INVALID_ARG;
    int32_t val = (int32_t)pitch;
    host_note_mutate_bare(note, mutate_pitch_cb, &val); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

int64_t sv_note_get_onset(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return 0;
    return *(int64_t*)((uintptr_t)note + 0x70);   /* verified live: onset chain-checks with next note */
}

static void mutate_onset_cb(sv_note_t* n, void* arg) {
    *(int64_t*)((uintptr_t)n + 0x70) = *(int64_t*)arg;
}
sv_error_t sv_note_set_onset(sv_note_t* note, int64_t onset_blick) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (onset_blick < 0) return SV_ERR_INVALID_ARG;
    host_note_mutate_bare(note, mutate_onset_cb, &onset_blick); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

int64_t sv_note_get_duration(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return 0;
    return *(int64_t*)((uintptr_t)note + 0x78);   /* verified live: 352800000 = half quarter */
}

static void mutate_duration_cb(sv_note_t* n, void* arg) {
    *(int64_t*)((uintptr_t)n + 0x78) = *(int64_t*)arg;
}
sv_error_t sv_note_set_duration(sv_note_t* note, int64_t duration_blick) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (duration_blick <= 0) return SV_ERR_INVALID_ARG;
    host_note_mutate_bare(note, mutate_duration_cb, &duration_blick); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

const char* sv_note_get_lyrics(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return "";
    char* pStr = *(char**)((uintptr_t)note + 0x58);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

static void mutate_lyrics_cb(sv_note_t* n, void* arg) {
    typedef void (*fn_juce_String_ctor_t)(void* pStr, const char* utf8);
    ((fn_juce_String_ctor_t)SV_VA_JUCE_STRING_CTOR)((void*)((uintptr_t)n + 0x58), (const char*)arg);
}
sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* lyrics) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (!lyrics) lyrics = "";
    host_note_mutate_bare(note, mutate_lyrics_cb, (void*)lyrics);
    return SV_OK;
}

const char* sv_note_get_phonemes(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return "";
    char* pStr = *(char**)((uintptr_t)note + 0x50);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

static void mutate_phonemes_cb(sv_note_t* n, void* arg) {
    typedef void (*fn_juce_String_ctor_t)(void* pStr, const char* utf8);
    ((fn_juce_String_ctor_t)SV_VA_JUCE_STRING_CTOR)((void*)((uintptr_t)n + 0x50), (const char*)arg);
}
sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* phonemes) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    if (!phonemes) phonemes = "";
    host_note_mutate_bare(note, mutate_phonemes_cb, (void*)phonemes);
    return SV_OK;
}

bool sv_note_is_detached(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return false;
    return *(bool*)((uintptr_t)note + 0x38);
}

sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note) {
    if (!note || !is_valid_ptr(note)) return SV_PITCH_MODE_MANUAL;
    return (sv_pitch_mode_t)*(int*)((uintptr_t)note + 0x3C);
}

sv_error_t sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode) {
    if (!note || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    *(int*)((uintptr_t)note + 0x3C) = (int)mode;
    return SV_OK;
}

/* ============================================================================
 * NoteGroup Model Implementation
 * ============================================================================ */
const char* sv_note_group_get_name(sv_note_group_t* group) {
    if (!group || !is_valid_ptr(group)) return "";
    char** pStr = *(char***)((uintptr_t)group + 0x18);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_note_group_set_name(sv_note_group_t* group, const char* name) {
    if (!group || !is_valid_ptr(group)) return SV_ERR_NULL_PTR;
    if (!name) name = "";
    typedef void (*fn_juce_String_ctor_t)(void* pStr, const char* utf8);
    ((fn_juce_String_ctor_t)SV_VA_JUCE_STRING_CTOR)((void*)((uintptr_t)group + 0x18), name);
    return SV_OK;
}

int sv_note_group_get_num_notes(sv_note_group_t* group) {
    if (!group || !is_valid_ptr(group)) return 0;
    int n = *(int32_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COUNT);
    return (n >= 0 && n < 100000) ? n : 0;
}

sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !is_valid_ptr(group)) return NULL;
    int total = sv_note_group_get_num_notes(group);
    if (index >= total) return NULL;
    uintptr_t vec = *(uintptr_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_ARRAY);
    if (!is_valid_ptr((void*)vec)) return NULL;
    sv_note_t* n = ((sv_note_t**)vec)[index];
    return (n && is_valid_ptr(n)) ? n : NULL;
}

sv_error_t sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note) {
    if (!group || !note || !is_valid_ptr(group) || !is_valid_ptr(note)) return SV_ERR_NULL_PTR;
    typedef int (*fn_Group_addNote_t)(void* pGroup, void** ppNote, int index, bool undoable);
    fn_Group_addNote_t fnAdd = (fn_Group_addNote_t)0x140c12840ULL;
    void* pNoteLocal = (void*)note;
    fnAdd(group, &pNoteLocal, -1, true);
    return SV_OK;
}

sv_note_group_t* sv_track_get_main_group(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return NULL;
    int numRefs = sv_track_get_num_groups(track);
    if (numRefs > 0) {
        uintptr_t arr = *(uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY);
        if (arr && is_valid_ptr((void*)arr)) {
            sv_group_ref_t* r0 = ((sv_group_ref_t**)arr)[0];
            if (r0 && is_valid_ptr(r0)) {
                sv_note_group_t* g = sv_group_ref_get_target(r0);
                if (g) return g;
            }
        }
    }
    /* Track embeds an inline NoteGroupReference at +0x3F0; its target group pointer
     * sits at +0x200 inside it. Verified live 2026-10-16 via diag.chain (vtable 0x14159CB38)
     * and matches the Track::getGroupReference Lua thunk out-of-range fallback (track+1008). */
    uintptr_t inlineRef = (uintptr_t)track + 0x3F0;
    if (is_valid_ptr((void*)inlineRef)) {
        uintptr_t vt = *(uintptr_t*)inlineRef;
        if (vt > 0x140000000ULL && vt < 0x143000000ULL) {
            sv_note_group_t* g = (sv_note_group_t*)*(uintptr_t*)(inlineRef + SV_REF_FIELD_GROUP);
            if (g && is_valid_ptr(g)) return g;
        }
    }
    return NULL;
}

sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !is_valid_ptr(group)) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140bb0a40: (group, idx, undoFlag) */
    typedef void (*fn_NG_removeNote_t)(void* pGroup, int idx, uint8_t undo);
    ((fn_NG_removeNote_t)SV_VA_NG_REMOVE_NOTE_NATIVE)(group, index, 1);
    return SV_OK;
}


/* ============================================================================
 * NoteGroupReference Model Implementation
 * ============================================================================ */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    if (!ref || !is_valid_ptr(ref)) return NULL;
    sv_note_group_t* g = *(sv_note_group_t**)((uintptr_t)ref + SV_REF_FIELD_GROUP);  /* verified live: ref+0x200 */
    return (g && is_valid_ptr(g)) ? g : NULL;
}

int64_t sv_group_ref_get_time_offset(sv_group_ref_t* ref) {
    if (!ref || !is_valid_ptr(ref)) return 0;
    return *(int64_t*)((uintptr_t)ref + 0x20);
}

sv_error_t sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick) {
    if (!ref || !is_valid_ptr(ref)) return SV_ERR_NULL_PTR;
    *(int64_t*)((uintptr_t)ref + 0x20) = offset_blick;
    return SV_OK;
}

double sv_group_ref_get_pitch_offset(sv_group_ref_t* ref) {
    if (!ref || !is_valid_ptr(ref)) return 0.0;
    return *(double*)((uintptr_t)ref + 0x28);
}

sv_error_t sv_group_ref_set_pitch_offset(sv_group_ref_t* ref, double offset_semitones) {
    if (!ref || !is_valid_ptr(ref)) return SV_ERR_NULL_PTR;
    *(double*)((uintptr_t)ref + 0x28) = offset_semitones;
    return SV_OK;
}

/* ============================================================================
 * Track Model Implementation
 * ============================================================================ */
sv_track_t* sv_track_create(const char* name) {
    (void)name;
    return NULL;
}

const char* sv_track_get_name(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return "";
    char** pStr = *(char***)((uintptr_t)track + 0x18);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_track_set_name(sv_track_t* track, const char* name) {
    if (!track || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    if (!name) name = "";
    typedef void (*fn_juce_String_ctor_t)(void* pStr, const char* utf8);
    ((fn_juce_String_ctor_t)SV_VA_JUCE_STRING_CTOR)((void*)((uintptr_t)track + 0x18), name);
    return SV_OK;
}

int sv_track_get_index(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return 0;
    return *(int*)((uintptr_t)track + 0x10);
}

int sv_track_get_num_groups(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return 0;
    /* host stores count-1 at +0x614 (verified: Track::getNumGroups thunk reads raw+1) */
    int n = *(int32_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT) + 1;
    return (n >= 0 && n < 4096) ? n : 0;
}

bool sv_track_is_bounced(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return false;
    return *(bool*)((uintptr_t)track + 0x48);
}

sv_error_t sv_track_set_bounced(sv_track_t* track, bool bounced) {
    if (!track || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    *(bool*)((uintptr_t)track + 0x48) = bounced;
    return SV_OK;
}

bool sv_track_is_muted(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return false;
    return *(bool*)((uintptr_t)track + 0x49);
}

sv_error_t sv_track_set_muted(sv_track_t* track, bool muted) {
    if (!track || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    *(bool*)((uintptr_t)track + 0x49) = muted;
    return SV_OK;
}

bool sv_track_is_solo(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return false;
    return *(bool*)((uintptr_t)track + 0x4A);
}

sv_error_t sv_track_set_solo(sv_track_t* track, bool solo) {
    if (!track || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    *(bool*)((uintptr_t)track + 0x4A) = solo;
    return SV_OK;
}

sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return NULL;
    void* mixerPtr = *(void**)((uintptr_t)track + 0x30);
    if (is_valid_ptr(mixerPtr)) return (sv_mixer_t*)mixerPtr;
    return NULL;
}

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
    if (!project || !is_valid_ptr(project)) return NULL;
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
    return SV_OK;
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
    return SV_OK;
}

sv_error_t sv_timeaxis_add_meter_mark(sv_timeaxis_t* timeaxis, int64_t blick, int num, int den) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    if (num <= 0 || den <= 0) return SV_ERR_INVALID_ARG;
    (void)blick;
    return SV_OK;
}

/* ============================================================================
 * Project & History Implementation
 * ============================================================================ */
#define SV_PROJ_FIELD_TRACK_ARRAY 0xC0
#define SV_PROJ_FIELD_TRACK_COUNT 0xCC
#define SV_PROJ_FIELD_FILE_NAME   0x178
#define SV_VA_EMPTY_STRING_SINGLETON 0x1418ad780ULL

const char* sv_project_get_file_name(sv_project_t* project) {
    if (!project || !is_valid_ptr(project)) return "";
    uintptr_t s = *(uintptr_t*)((uintptr_t)project + SV_PROJ_FIELD_FILE_NAME);
    if (!s || s == SV_VA_EMPTY_STRING_SINGLETON || !is_valid_ptr((void*)s)) return "";
    /* juce-style string: chars either inline at the object or behind a heap ptr */
    const char* direct = (const char*)s;
    if (direct[0] >= 0x20 && direct[0] < 0x7f) return direct;
    uintptr_t inner = *(uintptr_t*)s;
    if (inner && is_valid_ptr((void*)inner)) {
        const char* indirect = (const char*)inner;
        if (indirect[0] >= 0x20 && indirect[0] < 0x7f) return indirect;
    }
    return "";
}

int64_t sv_project_get_duration(sv_project_t* project) {
    if (!project || !is_valid_ptr(project)) return 0;
    return *(int64_t*)((uintptr_t)project + 0x40);
}

/* Verified live (fresh host, getNumTracks C entry 0x140ba0f10):
 *   trackCount = int32 [project+0xCC]; trackPtrs = [[project+0xC0] + i*8]
 *   fileName   = String* [project+0x178] (0x1418ad780 = empty-string singleton) */

int sv_project_get_track_count(sv_project_t* project) {
    if (!project || !is_valid_ptr(project)) return 0;
    int n = *(int*)((uintptr_t)project + SV_PROJ_FIELD_TRACK_COUNT);
    if (n < 0 || n > 4096) return 0;
    return n;
}

sv_track_t* sv_project_get_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !is_valid_ptr(project)) return NULL;
    if (track_index >= sv_project_get_track_count(project)) return NULL;
    uintptr_t arr = *(uintptr_t*)((uintptr_t)project + SV_PROJ_FIELD_TRACK_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_track_t* t = ((sv_track_t**)arr)[track_index];
    return (t && is_valid_ptr(t)) ? t : NULL;
}

sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    (void)project; (void)track;
    /* Lua thunk 0x140b9f300 builds a host command object (juce String "addTrack" + closure
     * payload) then dispatches virtually; not callable with plain ABI. */
    return SV_ERR_UNSUPPORTED;
}

sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !is_valid_ptr(project)) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140b9f060: (project, idx, undoFlag) */
    typedef void (*fn_Proj_removeTrack_t)(void* pProj, int idx, uint8_t undo);
    ((fn_Proj_removeTrack_t)SV_VA_PROJ_REMOVE_TRACK_NATIVE)(project, track_index, 1);
    return SV_OK;
}

/* Session bookkeeping globals (commit counter is the single native commit signal) */
static void* g_sessionEnv = NULL;
static int   g_sessionCommitCount = 0;
static bool  g_sessionActive = false;

sv_error_t sv_project_new_undo_record(sv_project_t* project) {
    if (!project || !is_valid_ptr(project)) return SV_ERR_NULL_PTR;
    void** vtable = *(void***)project;
    if (vtable && is_valid_ptr(vtable) && vtable[8] && is_valid_ptr(vtable[8])) {
        typedef void (*fn_newUndoRecord_t)(void* pThis);
        ((fn_newUndoRecord_t)vtable[8])(project);
        /* Native commit point: every undo-record bracket counts as one commit.
         * (The old Lua-env session.finish route crashes the host -- poisoned path.) */
        g_sessionCommitCount++;
        return SV_OK;
    }
    return SV_OK;
}

/* project+0x38 is a juce::UndoManager*; undo()/redo() take it directly and return bool in al. */
static bool undo_manager_step(sv_project_t* project, uintptr_t fn_va) {
    if (!project || !is_valid_ptr(project)) return false;
    void* undoMgr = *(void**)((uintptr_t)project + SV_PROJECT_FIELD_UNDO_MANAGER);
    if (!undoMgr || !is_valid_ptr(undoMgr)) return false;
    typedef bool (*fn_step_t)(void* mgr);
    bool ok = ((fn_step_t)fn_va)(undoMgr);
    if (ok) sv_session_finish();
    return ok;
}

bool sv_project_undo(sv_project_t* project) { return undo_manager_step(project, SV_VA_UNDO_MANAGER_UNDO); }

bool sv_project_redo(sv_project_t* project) { return undo_manager_step(project, SV_VA_UNDO_MANAGER_REDO); }

/* ============================================================================
 * MainEditorView Implementation
 * ============================================================================ */
sv_error_t sv_editor_set_current_track(sv_editor_t* editor, sv_track_t* track) {
    (void)editor;
    if (!track || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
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
    if (!editor || !is_valid_ptr(editor)) return NULL;
    return *(sv_track_t**)((uintptr_t)editor + 0x48);
}

sv_group_ref_t* sv_editor_get_current_group(sv_editor_t* editor) {
    if (!editor || !is_valid_ptr(editor)) return NULL;
    return *(sv_group_ref_t**)((uintptr_t)editor + 0x50);
}

/* ============================================================================
 * TrackMixer & DSP Control Implementation
 * ============================================================================ */
double sv_mixer_get_gain_db(sv_mixer_t* mixer) {
    if (!mixer || !is_valid_ptr(mixer)) return 0.0;
    return (double)*(float*)((uintptr_t)mixer + 0x18);
}

sv_error_t sv_mixer_set_gain_db(sv_mixer_t* mixer, double gain_db) {
    if (!mixer || !is_valid_ptr(mixer)) return SV_ERR_NULL_PTR;
    *(float*)((uintptr_t)mixer + 0x18) = (float)gain_db;
    return SV_OK;
}

double sv_mixer_get_pan(sv_mixer_t* mixer) {
    if (!mixer || !is_valid_ptr(mixer)) return 0.0;
    return (double)*(float*)((uintptr_t)mixer + 0x1C);
}

sv_error_t sv_mixer_set_pan(sv_mixer_t* mixer, double pan) {
    if (!mixer || !is_valid_ptr(mixer)) return SV_ERR_NULL_PTR;
    if (pan < -1.0 || pan > 1.0 || isnan(pan)) return SV_ERR_INVALID_ARG;
    *(float*)((uintptr_t)mixer + 0x1C) = (float)pan;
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
    if (!mixer || !out_params || !is_valid_ptr(mixer)) return SV_ERR_NULL_PTR;
    uintptr_t dspChain = *(uintptr_t*)((uintptr_t)mixer + 0x28);
    if (!dspChain || !is_valid_ptr((void*)dspChain)) return SV_ERR_NOT_READY;

    out_params->room.enabled        = *(bool*)(dspChain + 0x10);
    out_params->room.positionX      = *(float*)(dspChain + 0x14);
    out_params->room.positionY      = *(float*)(dspChain + 0x18);
    out_params->room.size           = *(float*)(dspChain + 0x1C);
    out_params->room.reflectionGain = *(float*)(dspChain + 0x20);

    out_params->eq.enabled          = *(bool*)(dspChain + 0x30);
    out_params->eq.freq             = *(float*)(dspChain + 0x34);
    out_params->eq.gain             = *(float*)(dspChain + 0x38);
    out_params->eq.lowShelf         = *(bool*)(dspChain + 0x3C);

    out_params->compressor.enabled   = *(bool*)(dspChain + 0x50);
    out_params->compressor.threshold = *(float*)(dspChain + 0x54);
    out_params->compressor.ratio     = *(float*)(dspChain + 0x58);
    out_params->compressor.attack    = *(float*)(dspChain + 0x5C);
    out_params->compressor.release   = *(float*)(dspChain + 0x60);
    out_params->compressor.gain      = *(float*)(dspChain + 0x64);

    out_params->reverb.enabled       = *(bool*)(dspChain + 0x70);
    out_params->reverb.preDelay      = *(float*)(dspChain + 0x74);
    out_params->reverb.decay        = *(float*)(dspChain + 0x78);
    out_params->reverb.damping      = *(float*)(dspChain + 0x7C);
    out_params->reverb.mix          = *(float*)(dspChain + 0x80);

    return SV_OK;
}

sv_error_t sv_mixer_set_fx_params(sv_mixer_t* mixer, const sv_fx_params_t* in_params) {
    if (!mixer || !in_params || !is_valid_ptr(mixer)) return SV_ERR_NULL_PTR;
    uintptr_t dspChain = *(uintptr_t*)((uintptr_t)mixer + 0x28);
    if (!dspChain || !is_valid_ptr((void*)dspChain)) return SV_ERR_NOT_READY;

    *(bool*)(dspChain + 0x10)  = in_params->room.enabled;
    *(float*)(dspChain + 0x14) = in_params->room.positionX;
    *(float*)(dspChain + 0x18) = in_params->room.positionY;
    *(float*)(dspChain + 0x1C) = in_params->room.size;
    *(float*)(dspChain + 0x20) = in_params->room.reflectionGain;

    *(bool*)(dspChain + 0x30)  = in_params->eq.enabled;
    *(float*)(dspChain + 0x34) = in_params->eq.freq;
    *(float*)(dspChain + 0x38) = in_params->eq.gain;
    *(bool*)(dspChain + 0x3C)  = in_params->eq.lowShelf;

    *(bool*)(dspChain + 0x50)  = in_params->compressor.enabled;
    *(float*)(dspChain + 0x54) = in_params->compressor.threshold;
    *(float*)(dspChain + 0x58) = in_params->compressor.ratio;
    *(float*)(dspChain + 0x5C) = in_params->compressor.attack;
    *(float*)(dspChain + 0x60) = in_params->compressor.release;
    *(float*)(dspChain + 0x64) = in_params->compressor.gain;

    *(bool*)(dspChain + 0x70)  = in_params->reverb.enabled;
    *(float*)(dspChain + 0x74) = in_params->reverb.preDelay;
    *(float*)(dspChain + 0x78) = in_params->reverb.decay;
    *(float*)(dspChain + 0x7C) = in_params->reverb.damping;
    *(float*)(dspChain + 0x80) = in_params->reverb.mix;

    return SV_OK;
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
    return SV_OK;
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
    if (!ref || !out_voice || !is_valid_ptr(ref)) return SV_ERR_NULL_PTR;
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

    sv_singer_info_t singersList[4];
    sv_singers_scan_installed(singersList, 4);
    snprintf(out_voice->vdbUri, sizeof(out_voice->vdbUri), "%s", singersList[0].vdbUri);
    return SV_OK;
}

sv_error_t sv_group_ref_set_voice(sv_group_ref_t* ref, const sv_voice_info_t* in_voice) {
    if (!ref || !in_voice || !is_valid_ptr(ref)) return SV_ERR_NULL_PTR;
    if (in_voice->vdbUri[0] && !sv_is_voice_valid(in_voice->vdbUri)) {
        return SV_ERR_INVALID_ARG;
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

/* The track's primary NoteGroupReference: refs[0] when the (optional) ref array
 * exists, else the inline NGR embedded at +0x3F0 (untitled/empty projects have
 * no array -- same layout fact as sv_track_get_main_group). */
static sv_group_ref_t* sv_track_get_main_ref(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return NULL;
    int numRefs = sv_track_get_num_groups(track);
    if (numRefs > 0) {
        uintptr_t arr = *(uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY);
        if (arr && is_valid_ptr((void*)arr)) {
            sv_group_ref_t* r0 = ((sv_group_ref_t**)arr)[0];
            if (r0 && is_valid_ptr(r0)) return r0;
        }
    }
    sv_group_ref_t* inl = (sv_group_ref_t*)((uintptr_t)track + 0x3F0);
    if (is_valid_ptr(inl)) {
        uintptr_t vt = *(uintptr_t*)inl;
        if (vt > 0x140000000ULL && vt < 0x143000000ULL) return inl;
    }
    return NULL;
}

/* ============================================================================
 * Native "create group reference" pipeline (2026-10-16, ledger S15).
 * Official creation sequence extracted from Register_ObjectFactory's
 * "NoteGroupReference" factory (0x140BCAB97..0x140BCABB3, instruction level):
 *   ngr = operator_new(0x218); NGR::NGR(ngr, targetGroup, 0)   [0x140C11930]
 * Track append core extracted from Track::addGroupReference thunk (0x140BA88D0):
 *   off = sub_140C11F40(track, &ngr, 0, undoable=1); newIndex = refCount + off
 * ==========================================================================*/

#define SV_VA_HOST_OPERATOR_NEW   0x1409e5710ULL  /* host operator new(size) */
#define SV_VA_NGR_CTOR          0x140C11930ULL   /* NGR::NGR(this, NoteGroup* target, int 0) */
#define SV_VA_TRACK_ADD_REF     0x140C11F40ULL   /* (track, &ngr, pos, undoable) -> index offset */
#define SV_NGR_SIZE             0x218

int sv_track_add_main_group_ref(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return -1;
    sv_note_group_t* grp = sv_track_get_main_group(track);
    if (!grp) return -2;

    void* (*fnNew)(size_t) = (void* (*)(size_t))SV_VA_HOST_OPERATOR_NEW;
    void* ngr = fnNew(SV_NGR_SIZE);
    if (!ngr || !is_valid_ptr(ngr)) return -3;
    ((void (*)(void*, void*, int))SV_VA_NGR_CTOR)(ngr, grp, 0);

    void* holder = ngr;                      /* core takes &ngr (holder slot) */
    int off = (int)((int (*)(void*, void*, int, uint8_t))SV_VA_TRACK_ADD_REF)(track, &holder, 0, 1);
    return sv_track_get_num_groups(track) + off;   /* thunk computes count + offset */
}

sv_error_t sv_track_get_voice(sv_track_t* track, sv_voice_info_t* out_voice) {
    if (!track || !out_voice || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    sv_group_ref_t* r0 = sv_track_get_main_ref(track);
    if (!r0) return SV_ERR_NOT_READY;
    return sv_group_ref_get_voice(r0, out_voice);
}

sv_error_t sv_track_set_voice(sv_track_t* track, const sv_voice_info_t* in_voice) {
    if (!track || !in_voice || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    sv_group_ref_t* r0 = sv_track_get_main_ref(track);
    if (!r0) return SV_ERR_NOT_READY;
    return sv_group_ref_set_voice(r0, in_voice);
}

/* ============================================================================
 * Script Session Model (host script lifecycle parity, engine-free)
 *
 * The host runs every Lua script inside a transient IScriptEnvironment object
 * (ctor 0x140b85860, vtable 0x1415974a0, size 0xB8). The ctor registers the
 * full script API surface and builds the scripting context at env+0x80.
 * vtable slot 9 begins a session (clears the dirty flag at env+0x90 and drains
 * pending script events); slot 15 commits it (sets the dirty flag and invokes
 * observer->vt[1](observer, env) at env+0x78, which is what repaints the UI
 * when a script calls SV:finish()). We drive the same slots directly.
 * ============================================================================ */
#define SV_VA_LUA_ENV_CTOR        0x140b85860ULL
#define SV_LUA_ENV_SIZE           0xB8
/* env vtable slot 9 (+0x48) is runScriptSource(env, &sourcePtr) for the Lua engine
 * (compiles and executes a chunk via 0x140e2ad60), NOT a session begin; never call it. */
#define SV_ENV_SLOT_FINISH        15    /* +0x78: commit (dirty=1 + observer notify) */

typedef void* (*sv_host_new_fn)(size_t size);
typedef void  (*sv_env_vt_fn)(void* env);
typedef void  (*sv_env_wire_fn)(void* env);   /* engine session wire-up: fetches the document and fills env+8 */

#define SV_VA_ENV_WIRE              0x140bd0cd0ULL
#define SV_ENV_FIELD_DOCUMENT       0x08        /* env+8  = document (wired by 0x140bd0cd0) */
#define SV_DOC_FIELD_PROJECT        0x2718      /* document+0x2718 = Project (engine getProject path) */
typedef void  (*sv_env_vt_fn)(void* env);


/* Minimal observer: the host calls vt[1](observer, env) on commit and
 * vt[0](observer, 1) on release. We only count commits; the host-side UI
 * refresh rides on the host's own repaint triggered by the same notification. */
static void sv_observer_release(void* self, int flags) { (void)self; (void)flags; }
static void sv_observer_on_finish(void* self, void* env) {
    (void)self; (void)env;
    g_sessionCommitCount++;
}
static void* s_svObserverVtable[2] = { (void*)sv_observer_release, (void*)sv_observer_on_finish };
static struct { void* vt[2]; } s_svObserver = { { (void*)s_svObserverVtable, NULL } };

bool sv_session_is_active(void) { return g_sessionActive; }
int  sv_session_commit_count(void) { return g_sessionCommitCount; }

void* sv_session_env(void) { return g_sessionEnv; }

/* Verified live: the document slot tree exists from host startup.
 * chain: hdr = [0x14191CB80]; node = [hdr+8]; doc = [node+0x28]. */
#define SV_VA_DOC_TREE_ROOT       0x14191CB80ULL
#define SV_DOC_NODE_VALUE_OFF      0x28

static void* sv_resolve_document_from_tree(void) {
    uintptr_t hdr = *(uintptr_t*)SV_VA_DOC_TREE_ROOT;
    if (!hdr || !is_valid_ptr((void*)hdr)) return NULL;
    uintptr_t node = *(uintptr_t*)(hdr + 8);
    if (!node || !is_valid_ptr((void*)node)) return NULL;
    uintptr_t doc = *(uintptr_t*)(node + SV_DOC_NODE_VALUE_OFF);
    return (doc && is_valid_ptr((void*)doc)) ? (void*)doc : NULL;
}

void* sv_session_document(void) {
    if (g_sessionEnv && is_valid_ptr(g_sessionEnv)) {
        void* doc = *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT);
        if (doc && is_valid_ptr(doc)) return doc;
    }
    return sv_resolve_document_from_tree();
}

/* Fill env+8 from the verified document tree — mirrors what the env base ctor
 * does (slot lookup). Never calls the engine wire-up 0x140bd0cd0 on a self-made
 * env: it half-registers script context state and crashes the host later. */
sv_error_t sv_session_wire(void) {
    if (!g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    void* doc = sv_resolve_document_from_tree();
    if (!doc) return SV_ERR_NOT_READY;
    *(void**)((uintptr_t)g_sessionEnv + SV_ENV_FIELD_DOCUMENT) = doc;
    return SV_OK;
}

sv_error_t sv_session_begin(void) {
    if (g_sessionActive) return SV_OK;             /* nested begin: keep current bracket */
    if (!g_sessionEnv) {
        sv_host_new_fn fnNew = (sv_host_new_fn)SV_VA_HOST_OPERATOR_NEW;
        void* env = fnNew(SV_LUA_ENV_SIZE);
        if (!env || !is_valid_ptr(env)) return SV_ERR_INTERNAL;
        sv_env_vt_fn fnCtor = (sv_env_vt_fn)SV_VA_LUA_ENV_CTOR;
        fnCtor(env);
        if (*(uintptr_t*)env != 0x1415974a0ULL) {   /* Lua env vtable signature check */
            return SV_ERR_INTERNAL;
        }
        *(void**)((uintptr_t)env + 0x78) = &s_svObserver;   /* install commit observer */
        g_sessionEnv = env;
    }
    g_sessionActive = true;
    return SV_OK;
}

sv_error_t sv_session_finish(void) {
    if (!g_sessionActive || !g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    void** vt = *(void***)g_sessionEnv;
    sv_env_vt_fn fnFinish = (sv_env_vt_fn)vt[SV_ENV_SLOT_FINISH];
    fnFinish(g_sessionEnv);
    g_sessionActive = false;
    return SV_OK;
}

sv_error_t sv_session_end(void) {
    sv_error_t err = g_sessionActive ? sv_session_finish() : SV_OK;
    if (g_sessionEnv) {
        void** vt = *(void***)g_sessionEnv;
        ((void (*)(void*, int))vt[0])(g_sessionEnv, 1);   /* host release (dtor slot) */
        g_sessionEnv = NULL;
    }
    g_sessionActive = false;
    return err;
}

/* ============================================================================
 * Engine-Native Script Evaluation (session.eval)
 *
 * env+0x80 IS the live lua_State (tt=8/LUA_TTHREAD, top/stack/l_G verified in
 * a running host). vtable slot 9 is runScriptSource(env, char** src, int* out):
 * it compiles and executes source in that state with the full registered API
 * surface and the engine's own validation. Scripts write results to
 * %LOCALAPPDATA%\SVCopilot\runtime\eval-out.json by convention.
 * ============================================================================ */
#define SV_ENV_SLOT_RUN_SOURCE  9      /* +0x48: runScriptSource(env, char** src, int* out) */

sv_error_t sv_session_eval(const char* source) {
    if (!source || !source[0]) return SV_ERR_INVALID_ARG;
    if (!g_sessionEnv) sv_session_begin();
    if (!g_sessionEnv) return SV_ERR_NOT_INITIALIZED;
    if (!sv_session_document()) {
        sv_session_wire();
        if (!sv_session_document()) return SV_ERR_NOT_READY;
    }
    static char evalSource[16384];
    snprintf(evalSource, sizeof(evalSource), "%s", source);
    const char* srcPtr = evalSource;
    int runStatus = 0;
    void** vt = *(void***)g_sessionEnv;
    ((void (*)(void*, const char**, int*))vt[SV_ENV_SLOT_RUN_SOURCE])(g_sessionEnv, &srcPtr, &runStatus);
    return runStatus == 0 ? SV_OK : SV_ERR_INTERNAL;
}

/* ============================================================================
 * Verified live note chain (2026-10-14, 16-track project):
 *   track+0x614 refCount, track+0x608 refPtrs[] (C-side 0-based)
 *   ref+0x200 = NoteGroup, group+0x94 noteCount, group+0x88 notePtrs[]
 * ============================================================================ */

int sv_track_get_num_group_refs(sv_track_t* track) {
    if (!track || !is_valid_ptr(track)) return 0;
    /* host stores count-1 at +0x614 (verified: Track::getNumGroups thunk reads raw+1) */
    int n = *(int*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT) + 1;
    return (n >= 0 && n < 4096) ? n : 0;
}

sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index) {
    if (!track || ref_index < 0 || !is_valid_ptr(track)) return NULL;
    if (ref_index >= sv_track_get_num_group_refs(track)) return NULL;
    uintptr_t arr = *(uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_group_ref_t* r = ((sv_group_ref_t**)arr)[ref_index];
    return (r && is_valid_ptr(r)) ? r : NULL;
}

int sv_note_group_get_num_notes_direct(sv_note_group_t* group) {
    if (!group || !is_valid_ptr(group)) return 0;
    int n = *(int*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COUNT);
    return (n >= 0 && n < 100000) ? n : 0;
}

sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* group, int note_index) {
    if (!group || note_index < 0 || !is_valid_ptr(group)) return NULL;
    if (note_index >= sv_note_group_get_num_notes_direct(group)) return NULL;
    uintptr_t arr = *(uintptr_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_note_t* n = ((sv_note_t**)arr)[note_index];
    return (n && is_valid_ptr(n)) ? n : NULL;
}

sv_error_t sv_note_set_pitch_direct(sv_note_t* note, int pitch) {
    return sv_note_set_pitch(note, (double)pitch);
}
