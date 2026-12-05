/**
 * Native singer listing and undoable database binding for Synthesizer V Studio 2 Pro 2.3.1.0.
 *
 * Official SV.* Lua APIs do not expose singer database enumeration or binding; NoteGroupReference's
 * getVoice/setVoice only cover acoustic parameters. This module accesses the verified 2.3.1.0
 * VoiceDbManager and NoteGroupReference 5-field DBInfo helpers on the host UI thread.
 */

#include <windows.h>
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
#define DB_ENTRY_FIELD_PREFERRED    0x004c
#define DB_ENTRY_FIELD_VERSIONS     0x0148
#define DB_ENTRY_ACCESS_BYTES       0x0160
#define DB_VERSION_FIELD_KEY        0x0028
#define DB_VERSION_ACCESS_BYTES     0x0034

static const uint8_t BYTES_RESOLVE_DB[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x48,0x89,0x54,0x24,0x10,0x56 };
static const uint8_t BYTES_SET_DB[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x48,0x89,0x54,0x24,0x10,0x56 };
static const uint8_t BYTES_POPULATE_DB[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57 };
static const uint8_t BYTES_DB_DTOR[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x57,0x48,0x83,0xec,0x20,0x48 };
static const uint8_t BYTES_STRING_UTF8[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x41 };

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
        || !voice_bytes_match(RVA_DB_INFO_DTOR, BYTES_DB_DTOR, sizeof(BYTES_DB_DTOR))
        || !voice_bytes_match(RVA_STRING_FROM_UTF8, BYTES_STRING_UTF8, sizeof(BYTES_STRING_UTF8))) {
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

static void add_db_json(yyjson_mut_doc* doc, yyjson_mut_val* parent, const char* key, const HostDbInfo* info) {
    char buf[512];
    yyjson_mut_val* obj = key ? yyjson_mut_obj_add_obj(doc, parent, key) : yyjson_mut_arr_add_obj(doc, parent);
    const char* fields[5] = { info->name, info->language, info->language_override, info->backend_type, info->version };
    const char* names[5] = { "name", "language", "languageOverride", "backendType", "version" };
    for (int i = 0; i < 5; i++) {
        if (!copy_host_str(fields[i], buf, sizeof(buf))) buf[0] = '\0';
        yyjson_mut_obj_add_strcpy(doc, obj, names[i], buf);
    }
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

/* Iterate ready installed versions under VoiceDbManager lock. If match_name != NULL, fills out_match and stops. */
static bool scan_installed(yyjson_mut_doc* doc, yyjson_mut_val* arr,
                           const char* match_name, HostDbInfo* out_match, bool* found_match) {
    if (found_match) *found_match = false;
    uintptr_t base = sv_host_base();
    const uintptr_t* slot = (const uintptr_t*)(base + RVA_VOICE_DB_MANAGER_SLOT);
    if (!sv_host_readable(slot, sizeof(uintptr_t)) || !*slot) return false;
    uint8_t* mgr = (uint8_t*)(*slot);
    if (!sv_host_readable(mgr, DB_MANAGER_FIELD_LOCK + sizeof(CRITICAL_SECTION))) return false;
    if (*(const uintptr_t*)mgr != base + RVA_VOICE_DB_MANAGER_VTABLE) return false;

    LPCRITICAL_SECTION lock = (LPCRITICAL_SECTION)(mgr + DB_MANAGER_FIELD_LOCK);
    if (!TryEnterCriticalSection(lock)) return false;

    bool ok = false;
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
            if (!selected || !version_is_ready(selected)) continue;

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
                add_db_json(doc, arr, NULL, &info);
                db_info_destroy(&info);
            }
        }
    }
    LeaveCriticalSection(lock);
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
    scan_installed(doc, installed, NULL, NULL, NULL);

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
    if (!singer_name || !singer_name[0]) {
        /* Clearing an extra group reference lets it inherit the track's main singer. */
        db_info_init_empty(&desc);
        resolved = true;
    } else {
        scan_installed(NULL, NULL, singer_name, &desc, &resolved);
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
