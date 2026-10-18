/* Layer 1 - object graph navigation & field access */
#include "sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ============================================================================
 * Note Model Implementation
 * ============================================================================ */
/* field-write callbacks (consumed by the L2 undo bracket pipeline) */
static void mutate_pitch_cb(sv_note_t* n, void* arg) {
    *(int32_t*)((uintptr_t)n + SV_NOTE_FIELD_PITCH) = *(int32_t*)arg;
}

static void mutate_onset_cb(sv_note_t* n, void* arg) {
    *(int64_t*)((uintptr_t)n + SV_NOTE_FIELD_ONSET) = *(int64_t*)arg;
}

static void mutate_duration_cb(sv_note_t* n, void* arg) {
    *(int64_t*)((uintptr_t)n + SV_NOTE_FIELD_DURATION) = *(int64_t*)arg;
}

sv_note_t* sv_note_create(void) {
    typedef void* (*fn_new_t)(size_t size);
    typedef void* (*fn_Note_ctor_t)(void* self);
    fn_new_t fnNew = (fn_new_t)SV_VA_HOST_OPERATOR_NEW;
    fn_Note_ctor_t fnCtor = (fn_Note_ctor_t)SV_VA_NOTE_CTOR;
    void* mem = fnNew(SV_NOTE_SIZE);
    if (!mem) return NULL;
    return (sv_note_t*)fnCtor(mem);
}

double sv_note_get_pitch(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return 0.0;
    return (double)(*(int32_t*)((uintptr_t)note + SV_NOTE_FIELD_PITCH));
}

/* Host-exact mutation pipeline (Note::setPitch core, 0x140BBC4C7..0x140BBC517):
 *   idx = (note+0x28 provider)->vt[4](provider, note)   [index provider, NOT the group]
 *   if (*(int*)(group+704)) -> "unfinished edits" error
 *   prepareUndo(group, idx) -> mutate -> notifyDirty -> commitUndo(group, idx, -1, 1)
 * The previous hand pipeline fed note+0x28 (the index provider) to prepareUndo as
 * the GROUP -> array corruption (element swaps between two note buffers). */
/* Bare write without undo bracket (matches the host's no-group branch). */
sv_error_t sv_note_set_pitch_in_group(sv_note_t* note, sv_note_group_t* grp, double pitch) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (pitch < 0.0 || pitch > 127.0 || isnan(pitch)) return SV_ERR_INVALID_ARG;
    int32_t val = (int32_t)pitch;
    return host_note_mutate_in_group(note, grp, mutate_pitch_cb, &val);
}

sv_error_t sv_note_set_onset_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t onset) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (onset < 0) return SV_ERR_INVALID_ARG;
    return host_note_mutate_in_group(note, grp, mutate_onset_cb, &onset);
}
sv_error_t sv_note_set_duration_in_group(sv_note_t* note, sv_note_group_t* grp, int64_t dur) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (dur <= 0) return SV_ERR_INVALID_ARG;
    return host_note_mutate_in_group(note, grp, mutate_duration_cb, &dur);
}
sv_error_t sv_note_set_lyrics_in_group(sv_note_t* note, sv_note_group_t* grp, const char* lyrics) {
    if (!note || !lyrics || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!grp || !sv_is_host_object(grp, SV_GROUP_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    return sv_note_set_lyrics(note, lyrics);
}
sv_error_t sv_note_set_phonemes_in_group(sv_note_t* note, sv_note_group_t* grp, const char* ph) {
    if (!note || !ph || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!grp || !sv_is_host_object(grp, SV_GROUP_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    return sv_note_set_phonemes(note, ph);
}

sv_error_t sv_note_set_pitch(sv_note_t* note, double pitch) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (pitch < 0.0 || pitch > 127.0 || isnan(pitch)) return SV_ERR_INVALID_ARG;
    int32_t val = (int32_t)pitch;
    host_note_mutate_bare(note, mutate_pitch_cb, &val); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

int64_t sv_note_get_onset(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return 0;
    return *(int64_t*)((uintptr_t)note + SV_NOTE_FIELD_ONSET);   /* verified live: onset chain-checks with next note */
}

sv_error_t sv_note_set_onset(sv_note_t* note, int64_t onset_blick) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (onset_blick < 0) return SV_ERR_INVALID_ARG;
    host_note_mutate_bare(note, mutate_onset_cb, &onset_blick); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

int64_t sv_note_get_duration(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return 0;
    return *(int64_t*)((uintptr_t)note + SV_NOTE_FIELD_DURATION);   /* verified live: 352800000 = half quarter */
}

sv_error_t sv_note_set_duration(sv_note_t* note, int64_t duration_blick) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (duration_blick <= 0) return SV_ERR_INVALID_ARG;
    host_note_mutate_bare(note, mutate_duration_cb, &duration_blick); /* grouped variant: sv_note_set_*_in_group */
    return SV_OK;
}

const char* sv_note_get_language_override(sv_note_t* note) {
    /* Note::getLanguageOverride thunk 0x140BBF090 reads *(juce::String*)(note+0xB8) */
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return "";
    char** pStr = *(char***)((uintptr_t)note + SV_NOTE_FIELD_LANGUAGE);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

int sv_note_get_detune(sv_note_t* note) {
    /* detune cents at note+0x68 (verified live, ledger SS12/WORKLOG note-layer layout) */
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return 0;
    return *(int32_t*)((uintptr_t)note + SV_NOTE_FIELD_DETUNE);
}

const char* sv_note_get_lyrics(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return "";
    char* pStr = *(char**)((uintptr_t)note + SV_NOTE_FIELD_LYRICS);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_note_set_lyrics(sv_note_t* note, const char* lyrics) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!lyrics) lyrics = "";
    SvThunkVar value = {SV_THUNK_TAG_STRING, (uintptr_t)lyrics};
    return host_set_value(note, "Note.setLyrics", SV_TD_NOTE, value);
}

const char* sv_note_get_phonemes(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return "";
    char* pStr = *(char**)((uintptr_t)note + SV_NOTE_FIELD_PHONEMES);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_note_set_phonemes(sv_note_t* note, const char* phonemes) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    if (!phonemes) phonemes = "";
    SvThunkVar value = {SV_THUNK_TAG_STRING, (uintptr_t)phonemes};
    return host_set_value(note, "Note.setPhonemes", SV_TD_NOTE, value);
}

bool sv_note_is_detached(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return false;
    return *(bool*)((uintptr_t)note + SV_NOTE_FIELD_DETACHED);
}

sv_pitch_mode_t sv_note_get_pitch_auto_mode(sv_note_t* note) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_PITCH_MODE_MANUAL;
    return (sv_pitch_mode_t)*(int*)((uintptr_t)note + SV_NOTE_FIELD_PITCH_MODE);
}

sv_error_t sv_note_set_pitch_auto_mode(sv_note_t* note, sv_pitch_mode_t mode) {
    if (!note || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    *(int*)((uintptr_t)note + SV_NOTE_FIELD_PITCH_MODE) = (int)mode;
    return SV_OK;
}

/* ============================================================================
 * NoteGroup Model Implementation
 * ============================================================================ */
const char* sv_note_group_get_name(sv_note_group_t* group) {
    /* NoteGroup::getName thunk 0x140BB26B0 reads *(juce::String*)(group+0x38) */
    if (!group || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return "";
    char** pStr = *(char***)((uintptr_t)group + SV_GROUP_FIELD_NAME);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_note_group_set_name(sv_note_group_t* group, const char* name) {
    return host_set_name(group, name, SV_VA_NG_SET_NAME_CORE);
}

int sv_note_group_get_num_notes(sv_note_group_t* group) {
    if (!group || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return 0;
    int n = *(int32_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COUNT);
    return (n >= 0 && n < 100000) ? n : 0;
}

sv_note_t* sv_note_group_get_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return NULL;
    int total = sv_note_group_get_num_notes(group);
    if (index >= total) return NULL;
    uintptr_t vec = *(uintptr_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_ARRAY);
    if (!is_valid_ptr((void*)vec)) return NULL;
    sv_note_t* n = ((sv_note_t**)vec)[index];
    return (n && is_valid_ptr(n)) ? n : NULL;
}

sv_error_t sv_note_group_add_note(sv_note_group_t* group, sv_note_t* note) {
    if (!group || !note || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES) || !sv_is_host_object(note, SV_NOTE_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    typedef int (*fn_Group_addNote_t)(void* pGroup, void** ppNote, int index, bool undoable);
    fn_Group_addNote_t fnAdd = (fn_Group_addNote_t)SV_VA_NG_ADD_NOTE_NATIVE;
    void* pNoteLocal = (void*)note;
    fnAdd(group, &pNoteLocal, -1, true);
    return SV_OK;
}

sv_note_group_t* sv_track_get_main_group(sv_track_t* track) {
    return sv_group_ref_get_target(sv_track_get_group_ref(track, 0));
}

sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return SV_ERR_INVALID_ARG;
    if (index >= sv_note_group_get_num_notes_direct(group)) return SV_ERR_OUT_OF_RANGE;
    /* native core unwrapped from Lua thunk 0x140bb0a40: (group, idx, undoFlag) */
    typedef void (*fn_NG_removeNote_t)(void* pGroup, int idx, uint8_t undo);
    ((fn_NG_removeNote_t)SV_VA_NG_REMOVE_NOTE_NATIVE)(group, index, 1);
    return SV_OK;
}

/* ============================================================================
 * NoteGroupReference Model Implementation
 * ============================================================================ */
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return NULL;
    sv_note_group_t* g = *(sv_note_group_t**)((uintptr_t)ref + SV_REF_FIELD_GROUP);  /* verified live: ref+0x200 */
    return (g && is_valid_ptr(g)) ? g : NULL;
}

int64_t sv_group_ref_get_time_offset(sv_group_ref_t* ref) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return 0;
    return *(int64_t*)((uintptr_t)ref + SV_REF_FIELD_TIME_OFFSET);
}

sv_error_t sv_group_ref_set_time_offset(sv_group_ref_t* ref, int64_t offset_blick) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    return host_set_ref_offset(ref, offset_blick, false);
}

double sv_group_ref_get_pitch_offset(sv_group_ref_t* ref) {
    if (!ref || !sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) return 0.0;
    return (double)*(int32_t*)((uintptr_t)ref + SV_REF_FIELD_PITCH_OFFSET);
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
sv_track_t* sv_track_create(const char* name) {
    (void)name;
    return NULL;
}

const char* sv_note_group_get_uuid(sv_note_group_t* group) {
    /* NoteGroup::getUUID thunk 0x140BB2470 reads *(juce::String*)(group+0x40) */
    if (!group || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return "";
    char** pStr = *(char***)((uintptr_t)group + SV_GROUP_FIELD_UUID);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

const char* sv_track_get_name(sv_track_t* track) {
    /* Track::getName thunk 0x140BAA490 reads *(juce::String*)(track+0x38) */
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return "";
    char** pStr = *(char***)((uintptr_t)track + SV_TRACK_FIELD_NAME);
    if (pStr && is_valid_ptr(pStr)) return (const char*)pStr;
    return "";
}

sv_error_t sv_track_set_name(sv_track_t* track, const char* name) {
    return host_set_name(track, name, SV_VA_TRACK_SET_NAME_CORE);
}

int sv_track_get_index(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return 0;
    return *(int*)((uintptr_t)track + SV_TRACK_FIELD_INDEX);
}

int sv_track_get_num_groups(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return 0;
    /* host stores count-1 at +0x614 (verified: Track::getNumGroups thunk reads raw+1) */
    int n = *(int32_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT) + 1;
    return (n >= 0 && n < 4096) ? n : 0;
}

bool sv_track_is_bounced(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return false;
    return *(bool*)((uintptr_t)track + SV_TRACK_FIELD_BOUNCED);
}

sv_error_t sv_track_set_bounced(sv_track_t* track, bool bounced) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, bounced};
    return host_set_value(track, "Track.setBounced", SV_TD_TRACK, value);
}

bool sv_track_is_muted(sv_track_t* track) {
    sv_mixer_t* mixer = sv_track_get_mixer(track);
    return mixer && *(bool*)((uintptr_t)mixer + SV_MIXER_FIELD_MUTED);
}

sv_error_t sv_track_set_muted(sv_track_t* track, bool muted) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, muted};
    return host_set_value(sv_track_get_mixer(track), "TrackMixer.setMuted", SV_TD_MIXER, value);
}

bool sv_track_is_solo(sv_track_t* track) {
    sv_mixer_t* mixer = sv_track_get_mixer(track);
    return mixer && *(bool*)((uintptr_t)mixer + SV_MIXER_FIELD_SOLO);
}

sv_error_t sv_track_set_solo(sv_track_t* track, bool solo) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return SV_ERR_NULL_PTR;
    SvThunkVar value = {SV_THUNK_TAG_BOOL, solo};
    return host_set_value(sv_track_get_mixer(track), "TrackMixer.setSolo", SV_TD_MIXER, value);
}

sv_mixer_t* sv_track_get_mixer(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return NULL;
    return (sv_mixer_t*)((uintptr_t)track + SV_TRACK_FIELD_MIXER);
}

/* ============================================================================
 * Verified live note chain (2026-10-14, 16-track project):
 *   track+0x614 refCount, track+0x608 refPtrs[] (C-side 0-based)
 *   ref+0x200 = NoteGroup, group+0x94 noteCount, group+0x88 notePtrs[]
 * ============================================================================ */

int sv_track_get_num_group_refs(sv_track_t* track) {
    if (!track || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return 0;
    /* host stores count-1 at +0x614 (verified: Track::getNumGroups thunk reads raw+1) */
    int n = *(int*)((uintptr_t)track + SV_TRACK_FIELD_REF_COUNT) + 1;
    return (n >= 0 && n < 4096) ? n : 0;
}

sv_group_ref_t* sv_track_get_group_ref(sv_track_t* track, int ref_index) {
    if (!track || ref_index < 0 || !sv_is_host_object(track, SV_TRACK_ACCESS_BYTES)) return NULL;
    if (ref_index >= sv_track_get_num_group_refs(track)) return NULL;
    /* Host getGroupReference: index 0 is embedded; array entries begin at index 1. */
    if (ref_index == 0) return (sv_group_ref_t*)((uintptr_t)track + SV_TRACK_FIELD_MAIN_REF);
    uintptr_t arr = *(uintptr_t*)((uintptr_t)track + SV_TRACK_FIELD_REF_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_group_ref_t* ref = ((sv_group_ref_t**)arr)[ref_index - 1];
    return (ref && sv_is_host_object(ref, SV_REF_ACCESS_BYTES)) ? ref : NULL;
}

int sv_note_group_get_num_notes_direct(sv_note_group_t* group) {
    if (!group || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return 0;
    int n = *(int*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_COUNT);
    return (n >= 0 && n < 100000) ? n : 0;
}

sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* group, int note_index) {
    if (!group || note_index < 0 || !sv_is_host_object(group, SV_GROUP_ACCESS_BYTES)) return NULL;
    if (note_index >= sv_note_group_get_num_notes_direct(group)) return NULL;
    uintptr_t arr = *(uintptr_t*)((uintptr_t)group + SV_GROUP_FIELD_NOTE_ARRAY);
    if (!is_valid_ptr((void*)arr)) return NULL;
    sv_note_t* n = ((sv_note_t**)arr)[note_index];
    return (n && is_valid_ptr(n)) ? n : NULL;
}

sv_error_t sv_note_set_pitch_direct(sv_note_t* note, int pitch) {
    return sv_note_set_pitch(note, (double)pitch);
}

/* ---- state accessors ---- */
static void access_session_wire_trampoline(void* param) { *(int*)param = (int)sv_session_wire(); }


bool sv_is_ready(void) {
    return g_initialized;
}



sv_project_t*  sv_get_current_project(void) {
    /* Engine-identical resolution, re-read every call: the document tree node is
     * replaced whenever the user opens another project, so caching goes stale. */
    if (!g_sessionEnv) sv_session_begin();
    if (g_sessionEnv && !sv_session_document()) {
        int rc = 0;
        sv_run_on_main_thread(access_session_wire_trampoline, &rc);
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
