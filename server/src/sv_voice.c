/**
 * Native singer listing, undoable database binding and vocal-mode inheritance for
 * Synthesizer V Studio 2 Pro 2.3.1.0.
 *
 * Official SV.* Lua APIs do not expose singer database enumeration, a voicebank's vocal-mode names
 * or binding; NoteGroupReference's getVoice/setVoice only cover acoustic parameters and never read
 * or clear the per-group vocalModeInherited flag. This module accesses the verified 2.3.1.0
 * VoiceDbManager (including each ready version's vocal-mode name list), NoteGroupReference 5-field
 * DBInfo helpers and the reference edit/undo path on the host UI thread.
 *
 * It also reads the synthesized phoneme timing of a group: the duration model's per-phoneme durations sit in the
 * same per-note result objects SV:getPhonemesForGroup and SV:getComputedAttributesForGroup read, but no Lua API
 * returns them.
 */

#include <windows.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_voice.h"

/* ---- Verified 2.3.1.0 RVAs ---- */
#define RVA_EMPTY_STRING_TEXT       0x017a34e0u
#define RVA_STRING_FROM_UTF8        0x00e5c100u
#define RVA_DB_INFO_DTOR            0x00876ea0u
#define RVA_REF_RESOLVE_DB          0x00ae8300u
#define RVA_REF_SET_DB              0x00ae84f0u
#define RVA_VOICE_DB_MANAGER_SLOT   0x01809988u
#define RVA_VOICE_DB_MANAGER_VTABLE 0x014d24c0u
#define RVA_DB_VERSION_POPULATE_DB  0x008d2a00u
#define RVA_DB_VERSION_VOCAL_MODES  0x008caf70u
#define RVA_REF_VTABLE              0x014e4ab8u
#define RVA_REF_NEW_UNDO_RECORD     0x00c23900u
#define RVA_TRACK_BEGIN_REF_EDIT    0x00aead60u
#define RVA_REF_NOTIFY_CHANGE       0x00ae8bb0u
#define RVA_TRACK_END_REF_EDIT      0x00aeae40u
#define RVA_DB_SCAN_FLAG_SITE       0x008d9834u   /* the voicebank scan sets the manager's scanning flag on entry */
#define RVA_GROUP_RESULT            0x0095ff60u   /* (document's synthesis results, NoteGroupReference*) -> group result */
#define RVA_PHONEMES_BINDING_SITE   0x00a04a1au   /* SV:getPhonemesForGroup: fetch the group result, walk its notes */
#define RVA_NOTE_PHONEME_TEXT_BODY  0x0096f77fu   /* the binding's per-note helper: first syllable's phoneme list */

/* ---- Verified 2.3.1.0 object offsets ---- */
#define DOCUMENT_FIELD_PROJECT      0x2ae8
#define PROJECT_FIELD_TRACK_ARRAY   0x00c0
#define PROJECT_FIELD_TRACK_COUNT   0x00cc
#define TRACK_FIELD_NAME            0x0038
#define TRACK_FIELD_MAIN_REF        0x0428
#define TRACK_FIELD_EXTRA_REFS      0x0638
#define TRACK_FIELD_EXTRA_REF_COUNT 0x0644
#define DB_MANAGER_FIELD_ENTRIES    0x0010
#define DB_MANAGER_FIELD_LOCK       0x0030
#define DB_MANAGER_FIELD_SCANNING   0x0098        /* bool: set while a voicebank scan rebuilds the list */

/* Synthesis results, as the Lua phoneme bindings read them. */
#define DOCUMENT_FIELD_SYNTH_RESULTS 0x2cb0       /* passed to RVA_GROUP_RESULT */
#define GROUP_RESULT_FIELD_NOTES    0x0018        /* array of note results (HostArrayHeader) */
#define NOTE_RESULT_FIELD_ONSET     0x0000        /* int64 group-local blicks */
#define NOTE_RESULT_FIELD_END       0x0008        /* int64 group-local blicks */
#define NOTE_RESULT_FIELD_START_SEC 0x0090        /* double: note start on the project timeline, seconds */
#define NOTE_RESULT_FIELD_END_SEC   0x0098        /* double: note end, seconds */
#define NOTE_RESULT_FIELD_SYLLABLES 0x00d0        /* array of syllables (HostArrayHeader); the bindings use the first */
#define NOTE_RESULT_FIELD_STATUS    0x00f0        /* int: 1 once the note's phonemes are computed */
#define NOTE_RESULT_ACCESS_BYTES    0x00f4
#define SYLLABLE_FIELD_OFFSET       0x0000        /* double: first phoneme's start relative to the note start, seconds */
#define SYLLABLE_FIELD_PHONEMES     0x0018        /* array of phonemes (HostArrayHeader) */
#define PHONEME_FIELD_SYMBOL        0x0000        /* juce::String */
#define PHONEME_FIELD_DURATION      0x0010        /* double: synthesized duration, seconds */
#define NOTE_RESULT_STATUS_READY    1
#define DB_ENTRY_FIELD_PREFERRED    0x004c
#define DB_ENTRY_FIELD_VERSIONS     0x0148
#define DB_ENTRY_ACCESS_BYTES       0x0160
#define DB_VERSION_FIELD_KEY        0x0028
#define DB_VERSION_ACCESS_BYTES     0x0034
#define DB_VERSION_SLOT_VOCAL_MODES 0x0068
#define DB_VERSION_FIELD_VOCAL_MODES 0x0070
#define TRACK_FIELD_REF_EDIT_DEPTH  0x0648
#define REF_FIELD_IS_MAIN           0x0050
#define REF_FIELD_MODE_INHERITED    0x0114
#define REF_FIELD_EDIT_SNAPSHOT     0x0208
#define REF_ACCESS_BYTES            0x0210

static const uint8_t BYTES_DB_SCAN_FLAG_SITE[] = {
    0x48,0x8d,0xb1,0x88,0x00,0x00,0x00,0x48,0x89,0x75,0xf7,0xc6,0x46,0x10,0x01,
};
static const uint8_t BYTES_GROUP_RESULT[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x41,0x57,0x48,0x83,0xec,
    0x30,0x33,0xdb,0x4c,0x89,0x74,0x24,0x40,0x4c,0x8b,0xf2,0x4c,0x8b,0xf9,0xbf,0xff,0xff,0xff,0xff,0x38,
};
/* add rcx, DOCUMENT_FIELD_SYNTH_RESULTS; call RVA_GROUP_RESULT; ...; mov rdi, [rax+0x18]; movsxd rax, [rax+0x24];
   ...; mov rcx, [rdi]; cmp dword [rcx+NOTE_RESULT_FIELD_STATUS], 1 */
static const uint8_t BYTES_PHONEMES_BINDING_SITE[] = {
    0x48,0x81,0xc1,0xb0,0x2c,0x00,0x00,0xe8,0x3a,0xb5,0xf5,0xff,0x4c,0x8b,0xe6,0x48,0x89,0x75,0xa7,0x44,
    0x8b,0xee,0x48,0x89,0x75,0xaf,0x44,0x8b,0xf6,0x48,0x8b,0x78,0x18,0x48,0x63,0x40,0x24,0x48,0x8d,0x04,
    0xc7,0x48,0x89,0x45,0x97,0x48,0x3b,0xf8,0x0f,0x84,0xfb,0x00,0x00,0x00,0x48,0x8d,0x35,0x79,0xea,0xd9,
    0x00,0xbb,0xff,0xff,0xff,0xff,0x0f,0x1f,0x40,0x00,0x48,0x8b,0x0f,0x83,0xb9,0xf0,0x00,0x00,0x00,0x01,
};
/* mov eax, [rcx+0xdc]; test; jle; mov rax, [rcx+0xd0]; mov rcx, [rax]; mov rdi, [rcx+0x18]; movsxd rax, [rcx+0x24] */
static const uint8_t BYTES_NOTE_PHONEME_TEXT_BODY[] = {
    0x8b,0x81,0xdc,0x00,0x00,0x00,0x85,0xc0,0x0f,0x8e,0x87,0x00,0x00,0x00,0x48,0x8b,0x81,0xd0,0x00,0x00,
    0x00,0x48,0x8b,0x08,0x48,0x8b,0x79,0x18,0x48,0x63,0x41,0x24,0x4c,0x8d,0x3c,0xc7,0x49,0x3b,0xff,0x74,
};
static const uint8_t BYTES_RESOLVE_DB[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x48,0x89,0x54,0x24,0x10,0x56 };
static const uint8_t BYTES_SET_DB[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x48,0x89,0x54,0x24,0x10,0x56 };
static const uint8_t BYTES_POPULATE_DB[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57 };
/* Returns a copy of the juce::StringArray at DB_VERSION_FIELD_VOCAL_MODES (data +0x70, count +0x7c). */
static const uint8_t BYTES_VOCAL_MODES[] = {
    0x40,0x53,0x48,0x83,0xec,0x20,0x33,0xc0,0x48,0x8b,0xda,0x48,0x89,0x02,0x48,0x89,
    0x42,0x08,0x44,0x8b,0x41,0x7c,0x48,0x8b,0x51,0x70,0x48,0x8b,0xcb };
static const uint8_t BYTES_DB_DTOR[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x57,0x48,0x83,0xec,0x20,0x48 };
static const uint8_t BYTES_STRING_UTF8[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x41 };
static const uint8_t BYTES_NEW_UNDO_RECORD[] = {
    0x48,0x8b,0x49,0x28,0x48,0x85,0xc9,0x74,0x07,0x48,0x8b,0x01,0x48,0xff,0x60,0x40 };
static const uint8_t BYTES_BEGIN_REF_EDIT[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x20,0x4c };
static const uint8_t BYTES_NOTIFY_CHANGE[] = {
    0x40,0x53,0x41,0x54,0x41,0x56,0x48,0x83,0xec,0x60,0x4c,0x8b,0xf1,0x0f,0xb6,0xda };
static const uint8_t BYTES_END_REF_EDIT[] = {
    0x44,0x88,0x4c,0x24,0x20,0x44,0x89,0x44,0x24,0x18,0x89,0x54,0x24,0x10,0x48,0x89 };

typedef struct {
    const char* name;
    const char* language;
    const char* language_override;
    const char* backend_type;
    const char* version;
} HostDbInfo;

typedef struct { uintptr_t data; int32_t capacity, count; } HostArrayHeader;
typedef struct { uintptr_t object, control; } HostSharedPair;
typedef struct { uintptr_t begin, end, capacity; } HostVectorRange;
typedef struct { int32_t major; char tag; char pad[3]; int32_t minor; } HostVersionKey;

typedef void (*StringFromUtf8Fn)(const char** out, const char* utf8, size_t length);
typedef void (*DbInfoDtorFn)(HostDbInfo* info);
typedef HostDbInfo* (*RefResolveDbFn)(void* ref, HostDbInfo* out);
typedef void (*RefSetDbFn)(void* ref, HostDbInfo* in_consumed, uint8_t undo_flag);
typedef void (*VersionPopulateDbFn)(void* version, HostDbInfo* out);
typedef bool (*VersionIsReadyFn)(void* version);
/* Forwards up the parent chain to the project's newUndoRecord (same call as the UI's slider drag start). */
typedef void (*RefNewUndoRecordFn)(void* ref);
/* Increments track edit depth and stores a heap copy of the reference at REF_FIELD_EDIT_SNAPSHOT. */
typedef void (*TrackBeginRefEditFn)(void* track, int32_t host_index);
/* Diffs the reference against its snapshot (including the voice struct) and broadcasts a change event. */
typedef void (*RefNotifyChangeFn)(void* ref, uint8_t final_change);
/* Pushes an undo action built from snapshot + current copies, frees the snapshot, decrements edit depth. */
typedef void (*TrackEndRefEditFn)(void* track, int32_t host_index, int32_t unused_minus_one, uint8_t undoable);
/* Looks up a reference's result in the document's synthesis results; NULL when there is none. Reads only. */
typedef void* (*GroupResultFn)(void* synth_results, void* ref);

static SvVoiceResult voice_error(const char* message) {
    SvVoiceResult r = { _strdup(message), false };
    return r;
}

static bool voice_bytes_match(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* addr = (const void*)(sv_host_base() + rva);
    return sv_host_readable(addr, size) && memcmp(addr, expected, size) == 0;
}

static const char* verify_voice_host(void) {
    const char* problem = sv_host_verify();
    if (problem) return problem;
    static const char* voice_problem;
    static bool done;
    if (done) return voice_problem;
    if (!voice_bytes_match(RVA_REF_RESOLVE_DB, BYTES_RESOLVE_DB, sizeof(BYTES_RESOLVE_DB))
        || !voice_bytes_match(RVA_REF_SET_DB, BYTES_SET_DB, sizeof(BYTES_SET_DB))
        || !voice_bytes_match(RVA_DB_VERSION_POPULATE_DB, BYTES_POPULATE_DB, sizeof(BYTES_POPULATE_DB))
        || !voice_bytes_match(RVA_DB_VERSION_VOCAL_MODES, BYTES_VOCAL_MODES, sizeof(BYTES_VOCAL_MODES))
        || !voice_bytes_match(RVA_DB_INFO_DTOR, BYTES_DB_DTOR, sizeof(BYTES_DB_DTOR))
        || !voice_bytes_match(RVA_STRING_FROM_UTF8, BYTES_STRING_UTF8, sizeof(BYTES_STRING_UTF8))
        || !voice_bytes_match(RVA_DB_SCAN_FLAG_SITE, BYTES_DB_SCAN_FLAG_SITE, sizeof(BYTES_DB_SCAN_FLAG_SITE))) {
        voice_problem = "Host code at a voice-database location does not match verified 2.3.1.0 bytes.";
    }
    done = true;
    return voice_problem;
}

static const char* host_empty_string(void) {
    return (const char*)(sv_host_base() + RVA_EMPTY_STRING_TEXT);
}

static void db_info_init_empty(HostDbInfo* info) {
    const char* empty = host_empty_string();
    info->name = empty;
    info->language = empty;
    info->language_override = empty;
    info->backend_type = empty;
    info->version = empty;
}

static void db_info_destroy(HostDbInfo* info) {
    ((DbInfoDtorFn)(sv_host_base() + RVA_DB_INFO_DTOR))(info);
}

static const char* host_string_from_utf8(const char* text) {
    if (!text || !text[0]) return host_empty_string();
    const char* out = host_empty_string();
    ((StringFromUtf8Fn)(sv_host_base() + RVA_STRING_FROM_UTF8))(&out, text, strlen(text));
    return out;
}

const char* sv_host_empty_string(void) {
    return verify_voice_host() ? NULL : host_empty_string();
}

const char* sv_host_string_from_utf8(const char* text) {
    return verify_voice_host() ? NULL : host_string_from_utf8(text);
}

/* Safely copy a NUL-terminated host string into a bounded buffer. */
static bool copy_host_str(const char* src, char* dst, size_t cap) {
    if (!src || !cap) return false;
    for (size_t i = 0; i < cap; i++) {
        if (!sv_host_readable(src + i, 1)) return false;
        dst[i] = src[i];
        if (!src[i]) return true;
    }
    dst[cap - 1] = '\0';
    return true;
}

static yyjson_mut_val* add_db_json(yyjson_mut_doc* doc, yyjson_mut_val* parent, const char* key, const HostDbInfo* info) {
    char buf[512];
    yyjson_mut_val* obj = key ? yyjson_mut_obj_add_obj(doc, parent, key) : yyjson_mut_arr_add_obj(doc, parent);
    const char* fields[5] = { info->name, info->language, info->language_override, info->backend_type, info->version };
    const char* names[5] = { "name", "language", "languageOverride", "backendType", "version" };
    for (int i = 0; i < 5; i++) {
        if (!copy_host_str(fields[i], buf, sizeof(buf))) buf[0] = '\0';
        yyjson_mut_obj_add_strcpy(doc, obj, names[i], buf);
    }
    return obj;
}

static bool get_project_tracks(void*** out_tracks, int32_t* out_count) {
    uint8_t* doc = (uint8_t*)sv_host_document();
    if (!doc || !sv_host_readable(doc, DOCUMENT_FIELD_PROJECT + sizeof(void*))) return false;
    uint8_t* project = *(uint8_t**)(doc + DOCUMENT_FIELD_PROJECT);
    if (!project || !sv_host_readable(project, PROJECT_FIELD_TRACK_COUNT + sizeof(int32_t))) return false;
    void** tracks = *(void***)(project + PROJECT_FIELD_TRACK_ARRAY);
    int32_t count = *(int32_t*)(project + PROJECT_FIELD_TRACK_COUNT);
    if (count < 0 || count > 4096) return false;
    if (count > 0 && (!tracks || !sv_host_readable(tracks, (size_t)count * sizeof(void*)))) return false;
    *out_tracks = tracks;
    *out_count = count;
    return true;
}

static void* resolve_group_ref(uint8_t* track, int group_index) {
    if (!track || !sv_host_readable(track, TRACK_FIELD_EXTRA_REF_COUNT + sizeof(int32_t))) return NULL;
    if (group_index == 1) return track + TRACK_FIELD_MAIN_REF;
    int32_t extra_count = *(int32_t*)(track + TRACK_FIELD_EXTRA_REF_COUNT);
    if (group_index < 2 || group_index - 2 >= extra_count) return NULL;
    void** extras = *(void***)(track + TRACK_FIELD_EXTRA_REFS);
    if (!extras || !sv_host_readable(extras, (size_t)extra_count * sizeof(void*))) return NULL;
    void* ref = extras[group_index - 2];
    return (ref && sv_host_readable(ref, 0xa8)) ? ref : NULL;
}

static bool version_is_ready(void* version) {
    if (!version || !sv_host_readable(version, DB_VERSION_ACCESS_BYTES)) return false;
    uintptr_t vtable = *(const uintptr_t*)version;
    if (!sv_host_readable((const void*)vtable, 2 * sizeof(uintptr_t))) return false;
    VersionIsReadyFn fn = *(const VersionIsReadyFn*)(vtable + sizeof(uintptr_t));
    return fn && fn(version);
}

/* Vocal-mode names of a ready version, read in place from the StringArray its virtual getter copies
   (the list the Voice panel builds its mode sliders from). null when the version's class has another getter. */
static yyjson_mut_val* vocal_modes_json(yyjson_mut_doc* doc, const uint8_t* version) {
    uintptr_t base = sv_host_base();
    if (!sv_host_readable(version, DB_VERSION_FIELD_VOCAL_MODES + sizeof(HostArrayHeader))) return yyjson_mut_null(doc);
    uintptr_t vtable = *(const uintptr_t*)version;
    if (!sv_host_readable((const void*)(vtable + DB_VERSION_SLOT_VOCAL_MODES), sizeof(uintptr_t))
        || *(const uintptr_t*)(vtable + DB_VERSION_SLOT_VOCAL_MODES) != base + RVA_DB_VERSION_VOCAL_MODES) {
        return yyjson_mut_null(doc);
    }
    HostArrayHeader modes;
    memcpy(&modes, version + DB_VERSION_FIELD_VOCAL_MODES, sizeof(modes));
    if (modes.count < 0 || modes.count > 256 || modes.capacity < modes.count
        || (modes.count && (!modes.data || !sv_host_readable((const void*)modes.data,
                                                             (size_t)modes.count * sizeof(const char*))))) {
        return yyjson_mut_null(doc);
    }
    yyjson_mut_val* arr = yyjson_mut_arr(doc);
    for (int32_t i = 0; i < modes.count; i++) {
        char buf[256];
        if (copy_host_str(((const char* const*)modes.data)[i], buf, sizeof(buf))) {
            yyjson_mut_arr_add_strcpy(doc, arr, buf);
        }
    }
    return arr;
}

/* Why a listing may be incomplete. VoiceDbManager::getInstance runs a first voicebank scan and only then publishes the
   manager in its global slot; every scan (later ones run when another host service notifies the manager) sets
   +0x98 while it rebuilds the list and swaps the new list in under the lock. Right after the host starts, the first
   scan can find nothing and a later one fill the list a fraction of a second after the project is open, so a list
   with no ready voicebank is reported as "empty", not "ready". */
typedef enum { CATALOG_READY, CATALOG_SCANNING, CATALOG_BUSY, CATALOG_EMPTY, CATALOG_UNREADABLE } CatalogState;

/* Iterate ready installed versions under VoiceDbManager lock. If match_name != NULL, fills out_match and stops.
   *state (optional) says whether the catalog could be read; *not_ready (optional) counts installed voicebanks
   skipped because their preferred version is not ready yet. */
static bool scan_installed(yyjson_mut_doc* doc, yyjson_mut_val* arr,
                           const char* match_name, HostDbInfo* out_match, bool* found_match,
                           CatalogState* state, int* not_ready) {
    CatalogState ignored_state;
    int ignored_count;
    if (!state) state = &ignored_state;
    if (!not_ready) not_ready = &ignored_count;
    *state = CATALOG_UNREADABLE;
    *not_ready = 0;
    if (found_match) *found_match = false;
    uintptr_t base = sv_host_base();
    const uintptr_t* slot = (const uintptr_t*)(base + RVA_VOICE_DB_MANAGER_SLOT);
    if (!sv_host_readable(slot, sizeof(uintptr_t))) return false;
    if (!*slot) {
        *state = CATALOG_SCANNING;
        return false;
    }
    uint8_t* mgr = (uint8_t*)(*slot);
    if (!sv_host_readable(mgr, DB_MANAGER_FIELD_LOCK + sizeof(CRITICAL_SECTION))) return false;
    if (*(const uintptr_t*)mgr != base + RVA_VOICE_DB_MANAGER_VTABLE) return false;
    if (!sv_host_readable(mgr + DB_MANAGER_FIELD_SCANNING, 1)) return false;
    bool scanning = mgr[DB_MANAGER_FIELD_SCANNING] != 0;

    LPCRITICAL_SECTION lock = (LPCRITICAL_SECTION)(mgr + DB_MANAGER_FIELD_LOCK);
    if (!TryEnterCriticalSection(lock)) {
        *state = scanning ? CATALOG_SCANNING : CATALOG_BUSY;
        return false;
    }

    bool ok = false;
    int usable = 0;   /* voicebanks whose database is ready: "ready" means at least one could be listed */
    HostArrayHeader entries;
    memcpy(&entries, mgr + DB_MANAGER_FIELD_ENTRIES, sizeof(entries));
    if (entries.count >= 0 && entries.count <= 4096 && entries.capacity >= entries.count
        && (!entries.count || (entries.data && sv_host_readable((const void*)entries.data,
                                                                 (size_t)entries.count * sizeof(HostSharedPair))))) {
        ok = true;
        VersionPopulateDbFn populate = (VersionPopulateDbFn)(base + RVA_DB_VERSION_POPULATE_DB);
        for (int32_t i = 0; i < entries.count; i++) {
            HostSharedPair pair;
            memcpy(&pair, (const uint8_t*)entries.data + (size_t)i * sizeof(pair), sizeof(pair));
            if (!pair.object || !sv_host_readable((const void*)pair.object, DB_ENTRY_ACCESS_BYTES)) continue;
            const uint8_t* entry = (const uint8_t*)pair.object;
            HostVectorRange versions;
            HostVersionKey preferred;
            memcpy(&versions, entry + DB_ENTRY_FIELD_VERSIONS, sizeof(versions));
            memcpy(&preferred, entry + DB_ENTRY_FIELD_PREFERRED, sizeof(preferred));
            if (versions.begin == versions.end || versions.begin > versions.end
                || ((versions.end - versions.begin) % sizeof(HostSharedPair)) != 0
                || !sv_host_readable((const void*)versions.begin, (size_t)(versions.end - versions.begin))) {
                continue;
            }
            void* selected = NULL;
            for (uintptr_t cur = versions.begin; cur < versions.end; cur += sizeof(HostSharedPair)) {
                HostSharedPair vp;
                memcpy(&vp, (const void*)cur, sizeof(vp));
                if (!vp.object || !sv_host_readable((const void*)vp.object, DB_VERSION_ACCESS_BYTES)) continue;
                HostVersionKey key;
                memcpy(&key, (const uint8_t*)vp.object + DB_VERSION_FIELD_KEY, sizeof(key));
                if (key.major == preferred.major && key.tag == preferred.tag && key.minor == preferred.minor) {
                    selected = (void*)vp.object;
                    break;
                }
            }
            if (!selected || !version_is_ready(selected)) {
                (*not_ready)++;
                continue;
            }
            usable++;

            HostDbInfo info;
            db_info_init_empty(&info);
            populate(selected, &info);
            if (match_name) {
                char name_buf[512];
                if (copy_host_str(info.name, name_buf, sizeof(name_buf)) && strcmp(name_buf, match_name) == 0) {
                    *out_match = info;
                    if (found_match) *found_match = true;
                    break;
                }
                db_info_destroy(&info);
            } else {
                yyjson_mut_val* item = add_db_json(doc, arr, NULL, &info);
                yyjson_mut_obj_add_val(doc, item, "vocalModes", vocal_modes_json(doc, (const uint8_t*)selected));
                db_info_destroy(&info);
            }
        }
    }
    LeaveCriticalSection(lock);
    if (ok) *state = scanning ? CATALOG_SCANNING : usable == 0 ? CATALOG_EMPTY : CATALOG_READY;
    return ok;
}

SvVoiceResult sv_voice_list_singers(void) {
    const char* problem = verify_voice_host();
    if (problem) return voice_error(problem);

    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count)) {
        return voice_error("No open Synthesizer V project is available.");
    }

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);

    yyjson_mut_val* installed = yyjson_mut_obj_add_arr(doc, root, "installed");
    CatalogState state;
    int not_ready;
    scan_installed(doc, installed, NULL, NULL, NULL, &state, &not_ready);
    static const char* const STATE_NAMES[] = { "ready", "scanning", "busy", "empty", "unreadable" };
    yyjson_mut_obj_add_str(doc, root, "catalog", STATE_NAMES[state]);
    yyjson_mut_obj_add_int(doc, root, "notReady", not_ready);

    yyjson_mut_val* tracks_json = yyjson_mut_obj_add_arr(doc, root, "tracks");
    RefResolveDbFn resolve_db = (RefResolveDbFn)(sv_host_base() + RVA_REF_RESOLVE_DB);
    for (int32_t i = 0; i < track_count; i++) {
        uint8_t* track = (uint8_t*)tracks[i];
        void* main_ref = resolve_group_ref(track, 1);
        if (!main_ref) continue;
        char track_name[512];
        const char* raw_name = *(const char* const*)(track + TRACK_FIELD_NAME);
        if (!copy_host_str(raw_name, track_name, sizeof(track_name))) track_name[0] = '\0';

        HostDbInfo db;
        resolve_db(main_ref, &db);
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, tracks_json);
        yyjson_mut_obj_add_int(doc, item, "trackIndex", i + 1);
        yyjson_mut_obj_add_strcpy(doc, item, "trackName", track_name);
        add_db_json(doc, item, "database", &db);
        db_info_destroy(&db);
    }

    char* text = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    SvVoiceResult result = { text, text != NULL };
    return result;
}

SvVoiceResult sv_voice_set_singer(int track_index, int group_index, const char* singer_name,
                                  bool has_language_override, const char* language_override) {
    const char* problem = verify_voice_host();
    if (problem) return voice_error(problem);

    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count)) {
        return voice_error("No open Synthesizer V project is available.");
    }
    if (track_index < 1 || track_index > track_count) {
        return voice_error("trackIndex is out of range (1-based).");
    }
    uint8_t* track = (uint8_t*)tracks[track_index - 1];
    void* target_ref = resolve_group_ref(track, group_index);
    if (!target_ref) {
        return voice_error("groupIndex is out of range (1-based; 1 is the track main group).");
    }

    RefResolveDbFn resolve_db = (RefResolveDbFn)(sv_host_base() + RVA_REF_RESOLVE_DB);
    RefSetDbFn set_db = (RefSetDbFn)(sv_host_base() + RVA_REF_SET_DB);

    HostDbInfo desc;
    bool resolved = false;
    bool catalog_loading = false;
    if (!singer_name || !singer_name[0]) {
        /* Clearing an extra group reference lets it inherit the track's main singer. */
        db_info_init_empty(&desc);
        resolved = true;
    } else {
        CatalogState state;
        int not_ready = 0;
        scan_installed(NULL, NULL, singer_name, &desc, &resolved, &state, &not_ready);
        /* A voicebank whose database is still loading is left out, so a missing name may only be late. */
        catalog_loading = state == CATALOG_SCANNING || state == CATALOG_BUSY || state == CATALOG_EMPTY || not_ready > 0;
        if (!resolved) {
            /* Fall back to an existing bound singer in the current project. */
            for (int32_t i = 0; i < track_count && !resolved; i++) {
                void* donor_ref = resolve_group_ref((uint8_t*)tracks[i], 1);
                if (!donor_ref) continue;
                HostDbInfo donor;
                resolve_db(donor_ref, &donor);
                char name_buf[512];
                if (copy_host_str(donor.name, name_buf, sizeof(name_buf)) && strcmp(name_buf, singer_name) == 0) {
                    desc = donor;
                    resolved = true;
                } else {
                    db_info_destroy(&donor);
                }
            }
        }
    }
    if (!resolved && catalog_loading) {
        return voice_error("The host is still loading its voicebank list; retry in a moment (sv_list_singers reports "
                           "catalog \"ready\" once it can be read).");
    }
    if (!resolved) {
        return voice_error("Singer not found among installed local voicebanks or current project tracks. Call sv_list_singers to inspect available names.");
    }

    if (has_language_override) {
        const char* old_override = desc.language_override;
        desc.language_override = host_string_from_utf8(language_override);
        HostDbInfo tmp;
        db_info_init_empty(&tmp);
        tmp.name = old_override;
        db_info_destroy(&tmp);
    }

    /* RVA_REF_SET_DB consumes all 5 String references in desc on every path. */
    set_db(target_ref, &desc, 1);

    HostDbInfo after;
    resolve_db(target_ref, &after);
    char track_name[512];
    const char* raw_name = *(const char* const*)(track + TRACK_FIELD_NAME);
    if (!copy_host_str(raw_name, track_name, sizeof(track_name))) track_name[0] = '\0';

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    yyjson_mut_obj_add_strcpy(doc, root, "trackName", track_name);
    add_db_json(doc, root, "database", &after);
    db_info_destroy(&after);

    char* text = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    SvVoiceResult result = { text, text != NULL };
    return result;
}

/* ---- Vocal mode inheritance (NoteGroupReference voice.vocalModeInherited) ---- */

static const char* verify_inherit_host(void) {
    const char* problem = sv_host_verify();
    if (problem) return problem;
    static const char* inherit_problem;
    static bool done;
    if (done) return inherit_problem;
    if (!voice_bytes_match(RVA_REF_NEW_UNDO_RECORD, BYTES_NEW_UNDO_RECORD, sizeof(BYTES_NEW_UNDO_RECORD))
        || !voice_bytes_match(RVA_TRACK_BEGIN_REF_EDIT, BYTES_BEGIN_REF_EDIT, sizeof(BYTES_BEGIN_REF_EDIT))
        || !voice_bytes_match(RVA_REF_NOTIFY_CHANGE, BYTES_NOTIFY_CHANGE, sizeof(BYTES_NOTIFY_CHANGE))
        || !voice_bytes_match(RVA_TRACK_END_REF_EDIT, BYTES_END_REF_EDIT, sizeof(BYTES_END_REF_EDIT))) {
        inherit_problem = "Host code at a group-reference edit location does not match verified 2.3.1.0 bytes.";
    }
    done = true;
    return inherit_problem;
}

/* Returns the NoteGroupReference only when the whole object is readable and its vtable is the verified one. */
static uint8_t* resolve_verified_ref(uint8_t* track, int group_index) {
    uint8_t* ref = (uint8_t*)resolve_group_ref(track, group_index);
    if (!ref || !sv_host_readable(ref, REF_ACCESS_BYTES)) return NULL;
    if (*(const uintptr_t*)ref != sv_host_base() + RVA_REF_VTABLE) return NULL;
    return ref;
}

static int32_t track_extra_ref_count(const uint8_t* track) {
    return *(const int32_t*)(track + TRACK_FIELD_EXTRA_REF_COUNT);
}

static void add_track_name(yyjson_mut_doc* doc, yyjson_mut_val* obj, const uint8_t* track) {
    char track_name[512];
    const char* raw_name = *(const char* const*)(track + TRACK_FIELD_NAME);
    if (!copy_host_str(raw_name, track_name, sizeof(track_name))) track_name[0] = '\0';
    yyjson_mut_obj_add_strcpy(doc, obj, "trackName", track_name);
}

static SvVoiceResult finish_json(yyjson_mut_doc* doc) {
    char* text = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    SvVoiceResult result = { text, text != NULL };
    return result;
}

static bool ref_edit_idle(const uint8_t* track, const uint8_t* ref) {
    return *(const int32_t*)(track + TRACK_FIELD_REF_EDIT_DEPTH) == 0
        && *(void* const*)(ref + REF_FIELD_EDIT_SNAPSHOT) == NULL;
}

/* Same sequence as the host's group vocal-mode slider and Lua setVoice: (optionally) a new undo record,
   snapshot, write, change broadcast (voice struct diff covers this byte), undoable commit. Without a new
   record the change joins the undo record that is currently open, e.g. the one an sv_eval script opened. */
static void write_inherited(uint8_t* track, uint8_t* ref, int group_index, bool inherited, bool new_record) {
    uintptr_t base = sv_host_base();
    int32_t host_index = group_index - 1;
    if (new_record) ((RefNewUndoRecordFn)(base + RVA_REF_NEW_UNDO_RECORD))(ref);
    ((TrackBeginRefEditFn)(base + RVA_TRACK_BEGIN_REF_EDIT))(track, host_index);
    ref[REF_FIELD_MODE_INHERITED] = inherited ? 1 : 0;
    ((RefNotifyChangeFn)(base + RVA_REF_NOTIFY_CHANGE))(ref, 1);
    ((TrackEndRefEditFn)(base + RVA_TRACK_END_REF_EDIT))(track, host_index, -1, 1);
}

/* Current 1-based group index of ref on track, or 0. References are re-sorted by the host after some edits. */
static int find_group_index(uint8_t* track, const uint8_t* ref) {
    int32_t extra = track_extra_ref_count(track);
    if (extra < 0 || extra > 65535) return 0;
    for (int g = 1; g <= extra + 1; g++) {
        if (resolve_group_ref(track, g) == ref) return g;
    }
    return 0;
}

#define DEFERRED_MAX 65536

SvVoiceResult sv_voice_apply_deferred_inheritance(const char* lines) {
    const char* problem = verify_inherit_host();
    if (problem) return voice_error(problem);
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count)) return voice_error("No open Synthesizer V project is available.");

    typedef struct { uint8_t* track; uint8_t* ref; bool inherited; } Request;
    size_t capacity = 1;
    for (const char* p = lines; *p; p++) capacity += *p == '\n';
    if (capacity > DEFERRED_MAX) return voice_error("Too many SVMCP.setVocalModeInherited requests in one script.");
    Request* requests = calloc(capacity, sizeof(Request));
    if (!requests) return voice_error("Out of memory while applying vocal-mode inheritance.");

    /* Resolve every request to its reference object before writing anything, so nothing is written
       unless all of them are valid, and later writes do not depend on indices that may shift. */
    size_t count = 0;
    char message[160];
    for (const char* p = lines; *p; ) {
        int track_index = 0, group_index = 0, inherited = -1, used = 0;
        if (sscanf(p, "%d %d %d%n", &track_index, &group_index, &inherited, &used) != 3
            || (inherited != 0 && inherited != 1)) {
            free(requests);
            return voice_error("Internal error: malformed SVMCP.setVocalModeInherited request list.");
        }
        p += used;
        while (*p == '\n' || *p == '\r' || *p == ' ') p++;
        if (track_index < 1 || track_index > track_count) {
            free(requests);
            snprintf(message, sizeof(message), "SVMCP.setVocalModeInherited: track %d no longer exists.", track_index);
            return voice_error(message);
        }
        uint8_t* track = (uint8_t*)tracks[track_index - 1];
        if (!track || !sv_host_readable(track, TRACK_FIELD_REF_EDIT_DEPTH + sizeof(int32_t))) {
            free(requests);
            return voice_error("The track object is not readable.");
        }
        uint8_t* ref = resolve_verified_ref(track, group_index);
        if (!ref) {
            free(requests);
            snprintf(message, sizeof(message),
                     "SVMCP.setVocalModeInherited: group %d of track %d does not match the verified layout.",
                     group_index, track_index);
            return voice_error(message);
        }
        if (count < capacity) requests[count++] = (Request){ track, ref, inherited != 0 };
    }

    int changed = 0;
    for (size_t i = 0; i < count; i++) {
        Request* r = &requests[i];
        if ((r->ref[REF_FIELD_MODE_INHERITED] != 0) == r->inherited) continue;
        int group_index = find_group_index(r->track, r->ref);
        if (!group_index || !ref_edit_idle(r->track, r->ref)) {
            free(requests);
            snprintf(message, sizeof(message),
                     "SVMCP.setVocalModeInherited: %d of %d changes were applied before a group edit got in the way.",
                     changed, (int)count);
            return voice_error(message);
        }
        write_inherited(r->track, r->ref, group_index, r->inherited, false);
        changed++;
    }
    free(requests);
    snprintf(message, sizeof(message), "{\"requested\":%d,\"changed\":%d}", (int)count, changed);
    SvVoiceResult result = { _strdup(message), true };
    return result;
}

int sv_voice_read_inherited(int track_index, int group_index) {
    if (verify_inherit_host()) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count) || track_index < 1 || track_index > track_count) return -1;
    uint8_t* ref = resolve_verified_ref((uint8_t*)tracks[track_index - 1], group_index);
    return ref ? (ref[REF_FIELD_MODE_INHERITED] != 0) : -1;
}

int sv_voice_track_count(void) {
    void** tracks = NULL;
    int32_t track_count = 0;
    if (verify_voice_host() || !get_project_tracks(&tracks, &track_count)) return -1;
    return (int)track_count;
}

void* sv_voice_group_ref(int track_index, int group_index) {
    void** tracks = NULL;
    int32_t track_count = 0;
    if (verify_voice_host() || !get_project_tracks(&tracks, &track_count)) return NULL;
    if (track_index < 1 || track_index > track_count) return NULL;
    return resolve_verified_ref((uint8_t*)tracks[track_index - 1], group_index);
}

int sv_voice_track_index(const char* name) {
    if (verify_voice_host()) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!name || !get_project_tracks(&tracks, &track_count)) return -1;
    int found = 0;
    for (int32_t t = 0; t < track_count; t++) {
        const uint8_t* track = (const uint8_t*)tracks[t];
        if (!track || !sv_host_readable(track, TRACK_FIELD_NAME + sizeof(char*))) return -1;
        char track_name[1024];
        if (!copy_host_str(*(const char* const*)(track + TRACK_FIELD_NAME), track_name, sizeof(track_name))) return -1;
        if (strcmp(track_name, name) != 0) continue;
        if (found) return -2;
        found = (int)t + 1;
    }
    return found;
}

char* sv_voice_inheritance_snapshot(void) {
    if (verify_inherit_host()) return NULL;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count)) return NULL;
    size_t capacity = 256, length = 0;
    char* text = malloc(capacity);
    if (!text) return NULL;
    text[0] = '\0';
    for (int32_t t = 0; t < track_count; t++) {
        uint8_t* track = (uint8_t*)tracks[t];
        if (!track || !sv_host_readable(track, TRACK_FIELD_REF_EDIT_DEPTH + sizeof(int32_t))) continue;
        int32_t extra = track_extra_ref_count(track);
        if (extra < 0 || extra > 65535) continue;
        for (int g = 1; g <= extra + 1; g++) {
            uint8_t* ref = resolve_verified_ref(track, g);
            if (!ref) continue;
            if (capacity - length < 32) {
                char* grown = realloc(text, capacity * 2);
                if (!grown) { free(text); return NULL; }
                text = grown;
                capacity *= 2;
            }
            length += (size_t)snprintf(text + length, capacity - length, "%d %d %d\n", (int)t + 1, g,
                                       ref[REF_FIELD_MODE_INHERITED] != 0);
        }
    }
    return text;
}

int sv_voice_group_has_singer(int track_index, int group_index) {
    if (verify_voice_host()) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count) || track_index < 1 || track_index > track_count) return -1;
    uint8_t* track = (uint8_t*)tracks[track_index - 1];
    RefResolveDbFn resolve_db = (RefResolveDbFn)(sv_host_base() + RVA_REF_RESOLVE_DB);
    /* The group's own database first; an empty one means the group uses the track's (main group's). */
    int refs[2] = { group_index, 1 };
    for (int i = 0; i < 2; i++) {
        void* ref = resolve_group_ref(track, refs[i]);
        if (!ref) return -1;
        HostDbInfo db;
        resolve_db(ref, &db);
        char name[8];
        bool readable = copy_host_str(db.name, name, sizeof(name));
        db_info_destroy(&db);
        if (!readable) return -1;
        if (name[0] != '\0') return 1;
        if (group_index == 1) break;
    }
    return 0;
}

SvVoiceResult sv_voice_vocal_mode_inheritance(int track_index, int group_index, int inherited) {
    const char* problem = verify_inherit_host();
    if (problem) return voice_error(problem);

    void** tracks = NULL;
    int32_t track_count = 0;
    if (!get_project_tracks(&tracks, &track_count)) {
        return voice_error("No open Synthesizer V project is available.");
    }
    if (track_index < 1 || track_index > track_count) {
        return voice_error("trackIndex is out of range (1-based).");
    }
    uint8_t* track = (uint8_t*)tracks[track_index - 1];
    if (!track || !sv_host_readable(track, TRACK_FIELD_REF_EDIT_DEPTH + sizeof(int32_t))) {
        return voice_error("The track object is not readable.");
    }

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    add_track_name(doc, root, track);

    if (group_index == 0) {
        int32_t extra = track_extra_ref_count(track);
        if (extra < 0 || extra > 65535) {
            yyjson_mut_doc_free(doc);
            return voice_error("The track group list is not readable.");
        }
        yyjson_mut_val* groups = yyjson_mut_obj_add_arr(doc, root, "groups");
        for (int g = 1; g <= extra + 1; g++) {
            uint8_t* ref = resolve_verified_ref(track, g);
            if (!ref) {
                yyjson_mut_doc_free(doc);
                return voice_error("A group reference does not match the verified 2.3.1.0 layout.");
            }
            yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, groups);
            yyjson_mut_obj_add_int(doc, item, "groupIndex", g);
            yyjson_mut_obj_add_bool(doc, item, "isMain", ref[REF_FIELD_IS_MAIN] != 0);
            yyjson_mut_obj_add_bool(doc, item, "vocalModeInherited", ref[REF_FIELD_MODE_INHERITED] != 0);
        }
        return finish_json(doc);
    }

    uint8_t* ref = resolve_verified_ref(track, group_index);
    if (!ref) {
        yyjson_mut_doc_free(doc);
        return voice_error("groupIndex is out of range (1-based; 1 is the track main group) or the reference does not match the verified layout.");
    }
    bool before = ref[REF_FIELD_MODE_INHERITED] != 0;
    bool changed = false;
    if (inherited >= 0 && (inherited != 0) != before) {
        if (!ref_edit_idle(track, ref)) {
            yyjson_mut_doc_free(doc);
            return voice_error("The track has a group edit in progress; retry after the current edit finishes.");
        }
        write_inherited(track, ref, group_index, inherited != 0, true);
        changed = true;
    }
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    yyjson_mut_obj_add_bool(doc, root, "isMain", ref[REF_FIELD_IS_MAIN] != 0);
    yyjson_mut_obj_add_bool(doc, root, "vocalModeInherited", ref[REF_FIELD_MODE_INHERITED] != 0);
    yyjson_mut_obj_add_bool(doc, root, "changed", changed);
    return finish_json(doc);
}

/* ---- Synthesized phoneme timing ---- */

static const char* verify_timing_host(void) {
    const char* problem = verify_voice_host();
    if (problem) return problem;
    if (!voice_bytes_match(RVA_GROUP_RESULT, BYTES_GROUP_RESULT, sizeof(BYTES_GROUP_RESULT))
        || !voice_bytes_match(RVA_PHONEMES_BINDING_SITE, BYTES_PHONEMES_BINDING_SITE, sizeof(BYTES_PHONEMES_BINDING_SITE))
        || !voice_bytes_match(RVA_NOTE_PHONEME_TEXT_BODY, BYTES_NOTE_PHONEME_TEXT_BODY, sizeof(BYTES_NOTE_PHONEME_TEXT_BODY))) {
        return "The host's synthesis result layout does not match verified Synthesizer V Studio 2 Pro 2.3.1.0.";
    }
    return NULL;
}

static bool read_array(const uint8_t* object, size_t field, int32_t limit, HostArrayHeader* out) {
    if (!sv_host_readable(object + field, sizeof(*out))) return false;
    memcpy(out, object + field, sizeof(*out));
    if (out->count < 0 || out->count > limit || out->capacity < out->count) return false;
    return out->count == 0 || (out->data && sv_host_readable((const void*)out->data, (size_t)out->count * sizeof(void*)));
}

static bool plausible_seconds(double value) { return value == value && value > -1e6 && value < 1e6; }

/* Microsecond precision: the host's sums of float durations otherwise print as 6.000000000000001. */
static double round_us(double seconds) { return floor(seconds * 1e6 + 0.5) / 1e6; }

/* One note's phonemes, laid end to end from the first syllable's offset. false when the layout looks wrong. */
static bool add_note_phonemes(yyjson_mut_doc* doc, yyjson_mut_val* note_obj, const uint8_t* note, double note_start) {
    HostArrayHeader syllables;
    if (!read_array(note, NOTE_RESULT_FIELD_SYLLABLES, 64, &syllables)) return false;
    yyjson_mut_val* phonemes = yyjson_mut_obj_add_arr(doc, note_obj, "phonemes");
    if (syllables.count == 0) return true;
    const uint8_t* syllable = ((const uint8_t* const*)syllables.data)[0];
    if (!syllable || !sv_host_readable(syllable, SYLLABLE_FIELD_PHONEMES + sizeof(HostArrayHeader))) return false;
    double offset;
    memcpy(&offset, syllable + SYLLABLE_FIELD_OFFSET, sizeof(offset));
    HostArrayHeader list;
    if (!(offset == offset && offset > -60.0 && offset < 60.0) || !read_array(syllable, SYLLABLE_FIELD_PHONEMES, 256, &list)) {
        return false;
    }
    double at = note_start + offset;
    for (int32_t i = 0; i < list.count; i++) {
        const uint8_t* phoneme = ((const uint8_t* const*)list.data)[i];
        if (!phoneme || !sv_host_readable(phoneme, PHONEME_FIELD_DURATION + sizeof(double))) return false;
        double duration;
        memcpy(&duration, phoneme + PHONEME_FIELD_DURATION, sizeof(duration));
        if (!(duration >= 0.0 && duration < 600.0)) return false;
        char symbol[64];
        if (!copy_host_str(*(const char* const*)(phoneme + PHONEME_FIELD_SYMBOL), symbol, sizeof(symbol))) return false;
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, phonemes);
        yyjson_mut_obj_add_strcpy(doc, item, "symbol", symbol);
        yyjson_mut_obj_add_real(doc, item, "start", round_us(at));
        yyjson_mut_obj_add_real(doc, item, "end", round_us(at + duration));
        at += duration;
    }
    return true;
}

#define TIMING_NOTE_LIMIT (1 << 20)

static const char* add_group_timing(yyjson_mut_doc* doc, yyjson_mut_val* root, const uint8_t* result,
                                    int track_index, int group_index, int* remaining) {
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    yyjson_mut_val* notes = yyjson_mut_obj_add_arr(doc, root, "notes");
    int pending = 0;
    HostArrayHeader list = { 0, 0, 0 };
    if (result && !read_array(result, GROUP_RESULT_FIELD_NOTES, TIMING_NOTE_LIMIT, &list)) {
        return "The group's synthesis result is not readable.";
    }
    if (list.count > *remaining) return "Too many notes in this batch. Request fewer groups.";
    *remaining -= list.count;
    for (int32_t i = 0; i < list.count; i++) {
        const uint8_t* note = ((const uint8_t* const*)list.data)[i];
        if (!note || !sv_host_readable(note, NOTE_RESULT_ACCESS_BYTES)) {
            return "The group's synthesis result is not readable.";
        }
        int64_t onset, end;
        double start_sec, end_sec;
        memcpy(&onset, note + NOTE_RESULT_FIELD_ONSET, sizeof(onset));
        memcpy(&end, note + NOTE_RESULT_FIELD_END, sizeof(end));
        memcpy(&start_sec, note + NOTE_RESULT_FIELD_START_SEC, sizeof(start_sec));
        memcpy(&end_sec, note + NOTE_RESULT_FIELD_END_SEC, sizeof(end_sec));
        if (end < onset || !plausible_seconds(start_sec) || !plausible_seconds(end_sec) || end_sec < start_sec) {
            return "The group's synthesis result does not have the verified layout.";
        }
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, notes);
        yyjson_mut_obj_add_int(doc, item, "onset", onset);
        yyjson_mut_obj_add_int(doc, item, "duration", end - onset);
        yyjson_mut_obj_add_real(doc, item, "start", round_us(start_sec));
        yyjson_mut_obj_add_real(doc, item, "end", round_us(end_sec));
        if (*(const int32_t*)(note + NOTE_RESULT_FIELD_STATUS) != NOTE_RESULT_STATUS_READY) {
            yyjson_mut_obj_add_null(doc, item, "phonemes");
            pending++;
        } else if (!add_note_phonemes(doc, item, note, start_sec)) {
            return "The group's phoneme results do not have the verified layout.";
        }
    }
    yyjson_mut_obj_add_bool(doc, root, "computed", result != NULL);
    yyjson_mut_obj_add_int(doc, root, "pending", pending);
    return NULL;
}

SvVoiceResult sv_voice_phoneme_timing(const SvTimingTarget* targets, int count, bool batch) {
    const char* problem = verify_timing_host();
    if (problem) return voice_error(problem);

    void** tracks = NULL;
    int32_t track_count = 0;
    uint8_t* document = sv_host_document();
    if (!get_project_tracks(&tracks, &track_count) || !document ||
        !sv_host_readable(document, DOCUMENT_FIELD_SYNTH_RESULTS + 0x10)) {
        return voice_error("No open Synthesizer V project is available.");
    }

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_val* groups = batch ? yyjson_mut_obj_add_arr(doc, root, "groups") : NULL;
    GroupResultFn lookup = (GroupResultFn)(sv_host_base() + RVA_GROUP_RESULT);
    int remaining = TIMING_NOTE_LIMIT;
    for (int i = 0; i < count; ++i) {
        int track = targets[i].track_index, group = targets[i].group_index;
        if (track < 1 || track > track_count) {
            problem = "trackIndex is out of range (1-based).";
        } else {
            void* ref = resolve_verified_ref(tracks[track - 1], group);
            if (!ref) {
                problem = "groupIndex is out of range (1-based; 1 is the track main group) or the reference layout is unknown.";
            } else {
                const uint8_t* result = lookup(document + DOCUMENT_FIELD_SYNTH_RESULTS, ref);
                yyjson_mut_val* item = batch ? yyjson_mut_arr_add_obj(doc, groups) : root;
                problem = add_group_timing(doc, item, result, track, group, &remaining);
            }
        }
        if (problem) {
            yyjson_mut_doc_free(doc);
            if (!batch) return voice_error(problem);
            char message[256];
            snprintf(message, sizeof(message), "groups entry %d (track %d, group %d): %s", i + 1, track, group, problem);
            return voice_error(message);
        }
    }
    return finish_json(doc);
}
