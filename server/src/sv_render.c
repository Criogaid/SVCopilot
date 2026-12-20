/*
 * Audio export for Synthesizer V Studio Pro 1.11.0b1, the Render panel's "Export to Files".
 *
 * The engine chain, prepare, rate, abort and progress sites are pinned on this build.
 * There is no time-range export; a range argument is rejected. The synthesis-job count is walked the way
 * the export worker does at RVA 0x4B65A0: synth+0x58 tracks, each track's group references at +0x30/+0x3C,
 * then each group's pair vector (the host's own unfinished count, RVA 0x4A6F00).
 * Channel, rate and depth overrides stay in the project until the export is idle (1.11 opens its output files
 * when rendering starts, not during prepare); sv_save_project refuses meanwhile.
 */
#include <windows.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <wctype.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_project.h"
#include "sv_render.h"
#include "sv_voice.h"
#include "sv_flat.h"

#define PATH_MAX_UTF8 32768

/* The latest export started here, for sv_render_status. Touched on the UI thread only. */
static struct {
    bool started;
    bool aborted;
    FILETIME at;
    char** files;
    int count;
} g_last;

/* The format override of the export that is still running. Touched on the UI thread only. */
static struct {
    bool active;
    uint8_t* project;
    int32_t channels, depth, rate;
} g_override;

static SvRenderResult render_error(const char* message) {
    SvRenderResult result = { _strdup(message), false };
    return result;
}

static SvRenderResult render_json(yyjson_mut_doc* out) {
    SvRenderResult result = { yyjson_mut_write(out, 0, NULL), true };
    yyjson_mut_doc_free(out);
    if (!result.text) return render_error("Out of memory.");
    return result;
}

static void free_strings(char** items, int count) {
    for (int i = 0; i < count; i++) free(items[i]);
    free(items);
}

static yyjson_mut_val* string_list(yyjson_mut_doc* out, char** items, int count) {
    yyjson_mut_val* list = yyjson_mut_arr(out);
    for (int i = 0; i < count; i++) yyjson_mut_arr_add_strcpy(out, list, items[i]);
    return list;
}

static void flat_restore_override_when_idle(void);

/* True while an export started with a format override has not gone idle again; sv_save_project refuses then.
   Restores first, so a save right after the export ends is allowed without a status call. */
bool sv_render_channels_overridden(void) {
    flat_restore_override_when_idle();
    return g_override.active;
}

/* ---- 1.11.0b1 export ---- */

#define FLAT_RVA_AUDIO       0x0062129du
#define FLAT_RVA_ENGINE      0x006212a4u
#define FLAT_RVA_BUSY        0x006212abu
#define FLAT_RVA_ARM         0x006212deu
#define FLAT_RVA_ABORT       0x00621517u
#define FLAT_RVA_PREPARE     0x004b73c0u
#define FLAT_RVA_SYNTH_PROJ  0x004b73dcu
#define FLAT_RVA_RATE_FIELD  0x004b73f0u
#define FLAT_RVA_DEPTH       0x004b7293u
#define FLAT_RVA_ASPIRATION    0x004b74d4u
#define FLAT_RVA_NUM_CHANNELS    0x004b72a5u
#define FLAT_RVA_NUM_CHANNELS_MUL 0x004b72b9u
#define FLAT_RVA_MIX         0x004b74a9u
#define FLAT_RVA_COUNT       0x004b6f05u
#define FLAT_RVA_TRACKS      0x004b6f11u
#define FLAT_RVA_TRACK_NAME  0x004b6f1cu
#define FLAT_RVA_TRACK_FLAG  0x004b7527u
#define FLAT_RVA_PATTERN     0x004b6cf2u
#define FLAT_RVA_DEST        0x004b6ce5u
#define FLAT_RVA_RESOLVE     0x00521940u
#define FLAT_RVA_ABSOLUTE    0x0052197eu
#define FLAT_RVA_STOP        0x007ee8a0u
#define FLAT_RVA_SET_RATE    0x004bf520u
#define FLAT_RVA_CLEAR_USED  0x0062131cu
#define FLAT_RVA_CLEAR_PTRS  0x00621344u
#define FLAT_RVA_CLEAR_ALLOC 0x00621350u
#define FLAT_RVA_ARRAY_CLEAR 0x0001c000u
#define FLAT_RVA_HEAP_FREE   0x00398d80u
#define FLAT_RVA_PROGRESS    0x004b7700u

#define FLAT_AUDIO           0x25c8u
#define FLAT_ENGINE          0x0198u
#define FLAT_SOURCE          0x0018u
#define FLAT_SYNTH           0x0010u
#define FLAT_SYNTH_PROJECT   0x01a8u
#define FLAT_SYNTH_RATE      0x01c8u
#define FLAT_SYNTH_TRACK_GROUPS      0x0030u   /* synth-side track: group reference array, count at +0x3C */
#define FLAT_SYNTH_TRACK_GROUP_COUNT 0x003cu
#define FLAT_SAVED_RATE      0x0348u
#define FLAT_THREAD          0x0358u
#define FLAT_BUSY_FLAG       0x0400u
#define FLAT_PENDING_FLAG    0x0401u
#define FLAT_ABORT_FLAG      0x0402u
#define FLAT_PTRS            0x0418u
#define FLAT_PTRS_ALLOC      0x0420u
#define FLAT_INDEX_DATA      0x0428u
#define FLAT_INDEX_ALLOC     0x0430u
#define FLAT_INDEX_USED      0x0434u
#define FLAT_DEST_OBJECT     0x00b8u
#define FLAT_DEST_TEXT       0x00e8u
#define FLAT_PATTERN         0x00f0u
#define FLAT_CHANNELS        0x00f8u   /* numChannels */
#define FLAT_ASPIRATION      0x00fcu   /* aspirationFormat; 2 or 4 makes the host write <file>_Asp.wav too */
#define FLAT_DEPTH           0x0100u
#define FLAT_RATE            0x0104u
#define FLAT_MIX             0x0108u
#define FLAT_TRACK_FLAG      0x0040u
#define FLAT_ENGINE_BYTES    0x0438u

static const char FLAT_RENDER_BYTES[] =
    "Host code at a 1.11.0b1 render export location does not match the verified bytes.";
static const char FLAT_NO_RANGE[] =
    "Synthesizer V Studio Pro 1.11.0b1 does not export a time range.";

static const uint8_t BYTES_FLAT_AUDIO[] = { 0x49,0x8b,0x80,0xc8,0x25,0x00,0x00 };
static const uint8_t BYTES_FLAT_ENGINE[] = { 0x48,0x8b,0x98,0x98,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_BUSY[] = { 0x0f,0xb6,0x83,0x00,0x04,0x00,0x00 };
static const uint8_t BYTES_FLAT_ARM[] = {
    0x86,0x83,0x01,0x04,0x00,0x00, 0x86,0x8b,0x00,0x04,0x00,0x00, 0x48,0x8b,0x4b,0x10,
    0x48,0x8b,0x81,0xc8,0x01,0x00,0x00, 0x48,0x89,0x83,0x48,0x03,0x00,0x00
};
static const uint8_t BYTES_FLAT_ABORT[] = {
    0x86,0x8b,0x02,0x04,0x00,0x00, 0x48,0x8d,0x8b,0x58,0x03,0x00,0x00, 0xba,0xc8,0x00,0x00,0x00
};
static const uint8_t BYTES_FLAT_PREPARE[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x41,
    0x56,0x48,0x83,0xec,0x30,0x48,0x8b,0xf9
};
static const uint8_t BYTES_FLAT_SYNTH_PROJ[] = { 0x48,0x8b,0xb0,0xa8,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_RATE_FIELD[] = { 0x8b,0x86,0x04,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_DEPTH[] = { 0x41,0x8b,0x96,0x00,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_ASPIRATION[] = {
    0x8b,0x81,0xfc,0x00,0x00,0x00,0x83,0xe8,0x02,0xa9,0xfd,0xff,0xff,0xff
};
/* mov eax,[rcx+0xfc]; dec eax; and eax,0xfffffffd: the writer's channel count is (format in {1,3} ? 2 : 1) x
   [project+0xf8], read by the imul below. 0xf8 is numChannels; 0xfc only decides the _Asp files. */
static const uint8_t BYTES_FLAT_NUM_CHANNELS[] = { 0x8b,0x81,0xfc,0x00,0x00,0x00,0xff,0xc8,0x83,0xe0,0xfd };
static const uint8_t BYTES_FLAT_NUM_CHANNELS_MUL[] = { 0x44,0x0f,0xaf,0x89,0xf8,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_MIX[] = { 0x80,0xbe,0x08,0x01,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_COUNT[] = { 0x41,0x3b,0xb6,0xb4,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_TRACKS[] = { 0x49,0x8b,0x86,0xa8,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_TRACK_NAME[] = { 0x4d,0x8b,0x4d,0x30 };
static const uint8_t BYTES_FLAT_TRACK_FLAG[] = { 0x80,0x79,0x40,0x00 };
static const uint8_t BYTES_FLAT_PATTERN[] = { 0x49,0x8b,0x9e,0xf0,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_DEST[] = { 0x49,0x8d,0x8e,0xb8,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_RESOLVE[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x20,0x57,0x48,0x83,0xec,0x30,0x48
};
static const uint8_t BYTES_FLAT_ABSOLUTE[] = { 0x48,0x8b,0x4b,0x30 };
static const uint8_t BYTES_FLAT_STOP[] = {
    0x48,0x89,0x5c,0x24,0x10,0x55,0x56,0x57,0x48,0x83,0xec,0x30,0x48,0x63,0xda
};
static const uint8_t BYTES_FLAT_SET_RATE[] = { 0x4c,0x8b,0x41,0x58,0x4c,0x8b,0xd1,0x48,0x63,0x41,0x64 };
static const uint8_t BYTES_FLAT_CLEAR_USED[] = {
    0x89,0xbb,0x34,0x04,0x00,0x00, 0x83,0xbb,0x30,0x04,0x00,0x00,0x00, 0x74,0x13,
    0x48,0x8b,0x8b,0x28,0x04,0x00,0x00
};
static const uint8_t BYTES_FLAT_CLEAR_PTRS[] = { 0x48,0x8d,0x8b,0x18,0x04,0x00,0x00 };
static const uint8_t BYTES_FLAT_CLEAR_ALLOC[] = {
    0x83,0xbb,0x20,0x04,0x00,0x00,0x00, 0x74,0x13, 0x48,0x8b,0x8b,0x18,0x04,0x00,0x00
};
static const uint8_t BYTES_FLAT_ARRAY_CLEAR[] = {
    0x48,0x89,0x5c,0x24,0x20,0x41,0x57,0x48,0x83,0xec,0x20,0x8b,0x59,0x0c
};
static const uint8_t BYTES_FLAT_HEAP_FREE[] = {
    0xc7,0x44,0x24,0x10,0x00,0x00,0x00,0x00,0x8b,0x44,0x24,0x10,0xe9,0x7f,0xab,0x01
};
/* Whole progress function: source position / total length, the ratio the panel animates while bouncing. */
static const uint8_t BYTES_FLAT_PROGRESS[] = {
    0x40,0x53,0x48,0x83,0xec,0x30,0x48,0x8b,0x41,0x18,0x48,0x8d,0x59,0x18,0x48,0x8b,
    0xcb,0x0f,0x29,0x74,0x24,0x20,0xff,0x50,0x28,0x0f,0x57,0xf6,0x48,0x8b,0xcb,0xf2,
    0x48,0x0f,0x2a,0xf0,0x48,0x8b,0x03,0xff,0x50,0x30,0x0f,0x57,0xc9,0xf2,0x48,0x0f,
    0x2a,0xc8,0xf2,0x0f,0x5e,0xf1,0x0f,0x28,0xc6,0x0f,0x28,0x74,0x24,0x20,0x48,0x83,
    0xc4,0x30,0x5b,0xc3
};

typedef uint8_t (*FlatPrepareFn)(void* engine);
typedef void (*FlatSetRateFn)(void* synth, double rate);
typedef void (*FlatStopFn)(void* thread, int milliseconds);
typedef void (*FlatHeapFreeFn)(void* block);
typedef void (*FlatArrayClearFn)(void* array);
typedef const char** (*FlatResolveFn)(void* destination, const char** out);
typedef double (*FlatProgressFn)(void* engine);

static bool written_since(const char* path, const FILETIME* since);

static bool flat_render_ready(void) {
    if (!sv_flat_active()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_RVA_AUDIO, BYTES_FLAT_AUDIO, sizeof(BYTES_FLAT_AUDIO))
        && sv_flat_bytes(FLAT_RVA_ENGINE, BYTES_FLAT_ENGINE, sizeof(BYTES_FLAT_ENGINE))
        && sv_flat_bytes(FLAT_RVA_BUSY, BYTES_FLAT_BUSY, sizeof(BYTES_FLAT_BUSY))
        && sv_flat_bytes(FLAT_RVA_ARM, BYTES_FLAT_ARM, sizeof(BYTES_FLAT_ARM))
        && sv_flat_bytes(FLAT_RVA_ABORT, BYTES_FLAT_ABORT, sizeof(BYTES_FLAT_ABORT))
        && sv_flat_bytes(FLAT_RVA_PREPARE, BYTES_FLAT_PREPARE, sizeof(BYTES_FLAT_PREPARE))
        && sv_flat_bytes(FLAT_RVA_SYNTH_PROJ, BYTES_FLAT_SYNTH_PROJ, sizeof(BYTES_FLAT_SYNTH_PROJ))
        && sv_flat_bytes(FLAT_RVA_RATE_FIELD, BYTES_FLAT_RATE_FIELD, sizeof(BYTES_FLAT_RATE_FIELD))
        && sv_flat_bytes(FLAT_RVA_DEPTH, BYTES_FLAT_DEPTH, sizeof(BYTES_FLAT_DEPTH))
        && sv_flat_bytes(FLAT_RVA_ASPIRATION, BYTES_FLAT_ASPIRATION, sizeof(BYTES_FLAT_ASPIRATION))
        && sv_flat_bytes(FLAT_RVA_NUM_CHANNELS, BYTES_FLAT_NUM_CHANNELS, sizeof(BYTES_FLAT_NUM_CHANNELS))
        && sv_flat_bytes(FLAT_RVA_NUM_CHANNELS_MUL, BYTES_FLAT_NUM_CHANNELS_MUL, sizeof(BYTES_FLAT_NUM_CHANNELS_MUL))
        && sv_flat_bytes(FLAT_RVA_MIX, BYTES_FLAT_MIX, sizeof(BYTES_FLAT_MIX))
        && sv_flat_bytes(FLAT_RVA_COUNT, BYTES_FLAT_COUNT, sizeof(BYTES_FLAT_COUNT))
        && sv_flat_bytes(FLAT_RVA_TRACKS, BYTES_FLAT_TRACKS, sizeof(BYTES_FLAT_TRACKS))
        && sv_flat_bytes(FLAT_RVA_TRACK_NAME, BYTES_FLAT_TRACK_NAME, sizeof(BYTES_FLAT_TRACK_NAME))
        && sv_flat_bytes(FLAT_RVA_TRACK_FLAG, BYTES_FLAT_TRACK_FLAG, sizeof(BYTES_FLAT_TRACK_FLAG))
        && sv_flat_bytes(FLAT_RVA_PATTERN, BYTES_FLAT_PATTERN, sizeof(BYTES_FLAT_PATTERN))
        && sv_flat_bytes(FLAT_RVA_DEST, BYTES_FLAT_DEST, sizeof(BYTES_FLAT_DEST))
        && sv_flat_bytes(FLAT_RVA_RESOLVE, BYTES_FLAT_RESOLVE, sizeof(BYTES_FLAT_RESOLVE))
        && sv_flat_bytes(FLAT_RVA_ABSOLUTE, BYTES_FLAT_ABSOLUTE, sizeof(BYTES_FLAT_ABSOLUTE))
        && sv_flat_bytes(FLAT_RVA_STOP, BYTES_FLAT_STOP, sizeof(BYTES_FLAT_STOP))
        && sv_flat_bytes(FLAT_RVA_SET_RATE, BYTES_FLAT_SET_RATE, sizeof(BYTES_FLAT_SET_RATE))
        && sv_flat_bytes(FLAT_RVA_CLEAR_USED, BYTES_FLAT_CLEAR_USED, sizeof(BYTES_FLAT_CLEAR_USED))
        && sv_flat_bytes(FLAT_RVA_CLEAR_PTRS, BYTES_FLAT_CLEAR_PTRS, sizeof(BYTES_FLAT_CLEAR_PTRS))
        && sv_flat_bytes(FLAT_RVA_CLEAR_ALLOC, BYTES_FLAT_CLEAR_ALLOC, sizeof(BYTES_FLAT_CLEAR_ALLOC))
        && sv_flat_bytes(FLAT_RVA_ARRAY_CLEAR, BYTES_FLAT_ARRAY_CLEAR, sizeof(BYTES_FLAT_ARRAY_CLEAR))
        && sv_flat_bytes(FLAT_RVA_HEAP_FREE, BYTES_FLAT_HEAP_FREE, sizeof(BYTES_FLAT_HEAP_FREE));
    ready = ok ? 1 : -1;
    return ok;
}

static bool flat_flag(const uint8_t* engine, size_t field) {
    return *(volatile const uint8_t*)(engine + field) != 0;
}

static void flat_xchg_one(uint8_t* engine, size_t field) {
    __atomic_exchange_n((volatile uint8_t*)(engine + field), (uint8_t)1, __ATOMIC_SEQ_CST);
}

static uint8_t* flat_engine(uint8_t** project_out) {
    uint8_t* doc = (uint8_t*)sv_flat_document();
    if (!doc || !sv_host_readable(doc + FLAT_AUDIO, sizeof(void*))) return NULL;
    uint8_t* audio = *(uint8_t**)(doc + FLAT_AUDIO);
    if (!audio || !sv_host_readable(audio + FLAT_ENGINE, sizeof(void*))) return NULL;
    uint8_t* engine = *(uint8_t**)(audio + FLAT_ENGINE);
    if (!engine || !sv_host_readable(engine, FLAT_ENGINE_BYTES)) return NULL;
    uint8_t* synth = *(uint8_t**)(engine + FLAT_SYNTH);
    if (!synth || !sv_host_readable(synth, FLAT_SYNTH_RATE + sizeof(uint64_t))) return NULL;
    uint8_t* project = *(uint8_t**)(synth + FLAT_SYNTH_PROJECT);
    if (!project || project != sv_flat_project() || !sv_host_readable(project, FLAT_MIX + 1)) {
        return NULL;
    }
    if (project_out) *project_out = project;
    return engine;
}

static void flat_clear_writers(uint8_t* engine) {
    uintptr_t base = sv_host_base();
    FlatHeapFreeFn heap_free = (FlatHeapFreeFn)(base + FLAT_RVA_HEAP_FREE);
    *(volatile int32_t*)(engine + FLAT_INDEX_USED) = 0;
    if (*(volatile int32_t*)(engine + FLAT_INDEX_ALLOC) != 0) {
        heap_free(*(void**)(engine + FLAT_INDEX_DATA));
        *(void**)(engine + FLAT_INDEX_DATA) = NULL;
    }
    *(volatile int32_t*)(engine + FLAT_INDEX_ALLOC) = 0;
    ((FlatArrayClearFn)(base + FLAT_RVA_ARRAY_CLEAR))(engine + FLAT_PTRS);
    if (*(volatile int32_t*)(engine + FLAT_PTRS_ALLOC) != 0) {
        heap_free(*(void**)(engine + FLAT_PTRS));
        *(void**)(engine + FLAT_PTRS) = NULL;
    }
    *(volatile int32_t*)(engine + FLAT_PTRS_ALLOC) = 0;
}

typedef struct {
    uint8_t* project;
    void** tracks;
    int32_t count;
    uint8_t mix;
    uint8_t* enabled;
} FlatSelection;

static void flat_restore_selection(FlatSelection* saved) {
    if (!saved->project) return;
    saved->project[FLAT_MIX] = saved->mix;
    for (int32_t i = 0; i < saved->count; i++) ((uint8_t*)saved->tracks[i])[FLAT_TRACK_FLAG] = saved->enabled[i];
    free(saved->enabled);
    saved->project = NULL;
}

static const char* flat_apply_selection(uint8_t* project, int mixdown, const char* const* names, int track_count,
                                        FlatSelection* saved, char* message, size_t message_size) {
    memset(saved, 0, sizeof(*saved));
    if (mixdown < 0 && track_count < 0) return NULL;
    if (!sv_host_readable(project + FLAT_MIX, 1)) return "Could not read the project's render settings.";
    void** tracks = NULL;
    int32_t count = 0;
    if (!sv_flat_tracks(&tracks, &count)) return "Could not read the project's tracks.";
    for (int32_t i = 0; i < count; i++) {
        if (!tracks[i] || !sv_host_readable((uint8_t*)tracks[i] + FLAT_TRACK_FLAG, 1)) {
            return "Could not read the project's tracks.";
        }
    }
    uint8_t* selected = calloc((size_t)count + 1, 1);
    uint8_t* enabled = malloc((size_t)count + 1);
    if (!selected || !enabled) {
        free(selected);
        free(enabled);
        return "Out of memory.";
    }
    for (int i = 0; i < track_count; i++) {
        int index = sv_flat_track_index(names[i]);
        if (index <= 0 || index > count) {
            free(selected);
            free(enabled);
            snprintf(message, message_size, index == -2 ? "Several tracks are named \"%.200s\"; rename one first."
                     : index == 0 ? "No track is named \"%.200s\"." : "Could not read the track names (\"%.200s\").",
                     names[i]);
            return message;
        }
        selected[index - 1] = 1;
    }
    for (int32_t i = 0; i < count; i++) enabled[i] = ((uint8_t*)tracks[i])[FLAT_TRACK_FLAG];
    *saved = (FlatSelection){ project, tracks, count, project[FLAT_MIX], enabled };
    if (mixdown >= 0) project[FLAT_MIX] = mixdown ? 1 : 0;
    if (track_count >= 0) {
        for (int32_t i = 0; i < count; i++) ((uint8_t*)tracks[i])[FLAT_TRACK_FLAG] = selected[i];
    }
    free(selected);
    return NULL;
}

static const char* flat_set_output(uint8_t* project, const char* folder, const char* name) {
    if (!folder && !name) return NULL;
    if (!sv_host_readable(project + FLAT_DEST_TEXT, sizeof(char*) * 2)) {
        return "Could not read the project's render settings.";
    }
    if (folder) {
        wchar_t wide[MAX_PATH * 2];
        DWORD attributes = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, folder, -1, wide, MAX_PATH * 2)
                           ? GetFileAttributesW(wide) : INVALID_FILE_ATTRIBUTES;
        bool absolute = attributes != INVALID_FILE_ATTRIBUTES
                        && ((iswalpha(wide[0]) && wide[1] == L':' && (wide[2] == L'\\' || wide[2] == L'/'))
                            || (wide[0] == L'\\' && wide[1] == L'\\'));
        if (!absolute || !(attributes & FILE_ATTRIBUTE_DIRECTORY)) {
            return "\"destination\" must be an existing folder given as an absolute path.";
        }
        const char* assigned = sv_flat_from_utf8(folder);
        if (!assigned || assigned == sv_flat_empty()) return "Could not set the export folder.";
        const char* previous = InterlockedExchangePointer((void* volatile*)(project + FLAT_DEST_TEXT), (void*)assigned);
        sv_flat_release(previous);
    }
    if (name) {
        const char* assigned = sv_flat_from_utf8(name);
        if (!assigned || assigned == sv_flat_empty()) return "Could not set the file name.";
        const char* previous = InterlockedExchangePointer((void* volatile*)(project + FLAT_PATTERN), (void*)assigned);
        sv_flat_release(previous);
    }
    return NULL;
}

/* The filename builder at 0x4B6CA0: strip a trailing ".wav", append "_%T" when the pattern has neither token,
   replace %t with the raw name (or MixDown) and %T with spaces and tabs turned into underscores. */
static bool flat_replace_into(const char* src, const char* find, const char* repl, char* out, size_t cap) {
    size_t fl = strlen(find), rl = strlen(repl), n = 0;
    for (const char* p = src; *p; ) {
        if (fl && strncmp(p, find, fl) == 0) {
            if (n + rl >= cap) return false;
            memcpy(out + n, repl, rl);
            n += rl;
            p += fl;
        } else {
            if (n + 1 >= cap) return false;
            out[n++] = *p++;
        }
    }
    if (n >= cap) return false;
    out[n] = '\0';
    return true;
}

static bool flat_file_name(const char* pattern, const char* track, int index, bool aspiration,
                           char* out, size_t cap) {
    char base[1200];
    size_t n = strlen(pattern);
    if (n >= sizeof(base)) return false;
    memcpy(base, pattern, n + 1);
    if (n >= 4 && memcmp(base + n - 4, ".wav", 4) == 0) base[n - 4] = '\0';
    if (!strstr(base, "%t") && !strstr(base, "%T")) {
        if (strlen(base) + 3 >= sizeof(base)) return false;
        strcat(base, "_%T");
    }
    const char* raw = index < 0 ? "MixDown" : track;
    char clean[1024];
    if (!raw || strlen(raw) >= sizeof(clean)) return false;
    memcpy(clean, raw, strlen(raw) + 1);
    if (index >= 0) {
        for (char* p = clean; *p; ++p) if (*p == ' ' || *p == '\t') *p = '_';
    }
    char step[1600];
    if (!flat_replace_into(base, "%t", raw, step, sizeof(step))) return false;
    if (!flat_replace_into(step, "%T", index < 0 ? "MixDown" : clean, out, cap)) return false;
    if (aspiration) {
        if (strlen(out) + 4 >= cap) return false;
        strcat(out, "_Asp");
    }
    return true;
}

static char* flat_destination(uint8_t* project) {
    if (!sv_host_readable(project + FLAT_DEST_OBJECT, 0x38)) return NULL;
    const char* stored = *(const char**)(project + FLAT_DEST_TEXT);
    if (!stored || !sv_host_readable(stored, 1)) return NULL;
    const char* text = sv_flat_empty();
    ((FlatResolveFn)(sv_host_base() + FLAT_RVA_RESOLVE))(project + FLAT_DEST_OBJECT, &text);
    if (!text || !sv_host_readable(text, 1)) return NULL;
    char* dir = malloc(PATH_MAX_UTF8);
    bool copied = dir && sv_flat_copy_text(text, dir, PATH_MAX_UTF8) && strlen(dir) + 1 < PATH_MAX_UTF8;
    sv_flat_release(text);
    if (!copied) {
        free(dir);
        return NULL;
    }
    size_t length = strlen(dir);
    while (length > 3 && (dir[length - 1] == '\\' || dir[length - 1] == '/')) dir[--length] = '\0';
    return dir;
}

static const char* flat_push_file(char** files, int* count, int cap, const char* dir, const char* pattern,
                                  const char* track, int index, bool aspiration) {
    char name[1200];
    if (!flat_file_name(pattern, track, index, aspiration, name, sizeof(name))) {
        return "Could not read the project's render settings.";
    }
    size_t need = strlen(dir) + strlen(name) + 6;
    char* path = malloc(need);
    if (!path) return "Out of memory.";
    size_t dir_len = strlen(dir);
    bool slash = dir_len && (dir[dir_len - 1] == '\\' || dir[dir_len - 1] == '/');
    snprintf(path, need, slash ? "%s%s.wav" : "%s\\%s.wav", dir, name);
    if (*count >= cap) {
        free(path);
        return "Could not read the planned output files from the host.";
    }
    files[(*count)++] = path;
    return NULL;
}

static const char* flat_collect_files(uint8_t* project, const char* dir, char*** out_files, int* out_count) {
    *out_files = NULL;
    *out_count = 0;
    char pattern[1024];
    const char* raw_pattern = *(const char* const*)(project + FLAT_PATTERN);
    if (!raw_pattern || !sv_flat_copy_text(raw_pattern, pattern, sizeof(pattern))) {
        return "Could not read the project's render settings.";
    }
    int32_t aspiration_format = *(const int32_t*)(project + FLAT_ASPIRATION);
    bool aspiration = aspiration_format == 2 || aspiration_format == 4;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return "Could not read the project's tracks.";
    int cap = (track_count + 1) * 2;
    char** files = calloc((size_t)cap + 1, sizeof(char*));
    if (!files) return "Out of memory.";
    int count = 0;
    const char* bad = NULL;
    if (project[FLAT_MIX] != 0) {
        bad = flat_push_file(files, &count, cap, dir, pattern, NULL, -1, false);
        if (!bad && aspiration) bad = flat_push_file(files, &count, cap, dir, pattern, NULL, -1, true);
    }
    for (int32_t i = 0; !bad && i < track_count; i++) {
        uint8_t* track = (uint8_t*)tracks[i];
        if (!track || !sv_host_readable(track + FLAT_TRACK_FLAG, 1)
            || !sv_host_readable(track + 0x30, sizeof(char*))) {
            bad = "Could not read the project's tracks.";
            break;
        }
        if (track[FLAT_TRACK_FLAG] == 0) continue;
        char track_name[1024];
        const char* text = *(const char* const*)(track + 0x30);
        if (!text || !sv_flat_copy_text(text, track_name, sizeof(track_name))) {
            bad = "Could not read the track names.";
            break;
        }
        bad = flat_push_file(files, &count, cap, dir, pattern, track_name, (int)i, false);
        if (!bad && aspiration) {
            bad = flat_push_file(files, &count, cap, dir, pattern, track_name, (int)i, true);
        }
    }
    if (bad) {
        free_strings(files, count);
        return bad;
    }
    *out_files = files;
    *out_count = count;
    return NULL;
}

static int flat_output_exists(const char* utf8) {
    int size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8, -1, NULL, 0);
    wchar_t* wide = size > 0 ? malloc((size_t)size * sizeof(wchar_t)) : NULL;
    if (!wide) return -1;
    int exists = -1;
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, utf8, -1, wide, size)) {
        DWORD attributes = GetFileAttributesW(wide);
        if (attributes == INVALID_FILE_ATTRIBUTES) {
            DWORD error = GetLastError();
            if (error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND) exists = 0;
        } else {
            exists = (attributes & FILE_ATTRIBUTE_DIRECTORY) ? 0 : 1;
        }
    }
    free(wide);
    return exists;
}

/* Puts the project's own format back once an export started with an override is idle. 1.11 opens its output
   files when rendering starts, after synthesis, so the override has to outlive sv_render_start. */
static void flat_restore_override_when_idle(void) {
    if (!g_override.active) return;
    uint8_t* project = NULL;
    uint8_t* engine = flat_engine(&project);
    if (engine && flat_flag(engine, FLAT_BUSY_FLAG)) return;
    if (engine && project == g_override.project && sv_host_readable(project, FLAT_RATE + sizeof(int32_t))) {
        *(int32_t*)(project + FLAT_CHANNELS) = g_override.channels;
        *(int32_t*)(project + FLAT_DEPTH) = g_override.depth;
        *(int32_t*)(project + FLAT_RATE) = g_override.rate;
    }
    g_override.active = false;
}

static SvRenderResult flat_render_start(bool overwrite, const char* folder, const char* name, int mixdown,
                                        const char* const* tracks, int track_count, const double* range,
                                        SvRenderFormat format) {
    if (range) return render_error(FLAT_NO_RANGE);
    if (!flat_render_ready() || !sv_flat_strings_ready()) return render_error(FLAT_RENDER_BYTES);
    uint8_t* project = NULL;
    uint8_t* engine = flat_engine(&project);
    if (!engine) return render_error("No single open project is available.");
    if (flat_flag(engine, FLAT_BUSY_FLAG)) {
        return render_error("The host is already exporting; check it with action \"status\" or stop it with \"abort\".");
    }
    flat_restore_override_when_idle();
    const char* bad = flat_set_output(project, folder, name);
    if (bad) return render_error(bad);

    FlatSelection saved;
    char message[320];
    bad = flat_apply_selection(project, mixdown, tracks, track_count, &saved, message, sizeof(message));
    if (bad) return render_error(bad);
    if (!sv_host_readable(project + FLAT_CHANNELS, 12)) {
        flat_restore_selection(&saved);
        return render_error("Could not read the project's render settings.");
    }
    int32_t* channels = (int32_t*)(project + FLAT_CHANNELS);
    int32_t* depth = (int32_t*)(project + FLAT_DEPTH);
    int32_t* rate = (int32_t*)(project + FLAT_RATE);
    int32_t saved_channels = *channels, saved_depth = *depth, saved_rate = *rate;
    bool override_channels = format.channels && format.channels != saved_channels;
    bool override_depth = format.bit_depth && format.bit_depth != saved_depth;
    bool override_rate = format.sample_rate && format.sample_rate != saved_rate;
    if (override_channels) *channels = format.channels;
    if (override_depth) *depth = format.bit_depth;
    if (override_rate) *rate = format.sample_rate;

    char* dir = flat_destination(project);
    char** files = NULL;
    char** existing = NULL;
    int count = 0, existing_count = 0;
    SvRenderResult result = { NULL, false };
    bool armed = false;
    if (!dir) bad = "Could not read the project's render settings.";
    else if (!dir[0]) {
        bad = "The project has no export folder. Set the destination in the host's Render panel "
              "(it is saved with the project), then start again.";
    } else {
        bad = flat_collect_files(project, dir, &files, &count);
    }
    if (!bad && count == 0) {
        bad = "The render settings produce no files; check the Render panel (for example which tracks are exported).";
    } else if (!bad && (count < 0 || count > 8194)) {
        bad = "Could not read the planned output files from the host.";
    }
    for (int i = 0; !bad && i < count; i++) {
        for (int j = i + 1; j < count; j++) {
            if (_stricmp(files[i], files[j]) == 0) {
                bad = "Two exported tracks have the same name, so their files would collide; rename "
                      "one of them (the host refuses this too).";
            }
        }
    }
    if (!bad) {
        existing = calloc((size_t)count + 1, sizeof(char*));
        if (!existing) bad = "Out of memory.";
    }
    for (int i = 0; !bad && i < count; i++) {
        int exists = flat_output_exists(files[i]);
        if (exists < 0) bad = "Could not check the host for existing output files.";
        else if (exists == 1) {
            existing[existing_count] = _strdup(files[i]);
            if (!existing[existing_count]) bad = "Out of memory.";
            else existing_count++;
        }
    }
    if (!bad && existing_count > 0 && !overwrite) {
        size_t size = 128;
        for (int i = 0; i < existing_count; i++) size += strlen(existing[i]) + 4;
        char* text = malloc(size);
        if (!text) bad = "Out of memory.";
        else {
            strcpy(text, "Output files already exist; pass overwrite=true to replace them:");
            for (int i = 0; i < existing_count; i++) {
                strcat(text, i ? ", " : " ");
                strcat(text, existing[i]);
            }
            result = (SvRenderResult){ text, false };
            bad = text;
        }
    }
    if (!bad) {
        uint8_t prepared = ((FlatPrepareFn)(sv_host_base() + FLAT_RVA_PREPARE))(engine);
        if (!prepared) {
            if (override_channels) *channels = saved_channels;
            if (override_depth) *depth = saved_depth;
            if (override_rate) *rate = saved_rate;
            flat_clear_writers(engine);
            bad = "The host could not start the export; check the destination folder and file name in the Render panel.";
        } else {
            flat_xchg_one(engine, FLAT_PENDING_FLAG);
            flat_xchg_one(engine, FLAT_BUSY_FLAG);
            uint8_t* synth = *(uint8_t**)(engine + FLAT_SYNTH);
            memcpy(engine + FLAT_SAVED_RATE, synth + FLAT_SYNTH_RATE, sizeof(uint64_t));
            ((FlatSetRateFn)(sv_host_base() + FLAT_RVA_SET_RATE))(synth, 1.0);
            if (override_channels || override_depth || override_rate) {
                g_override.active = true;
                g_override.project = project;
                g_override.channels = saved_channels;
                g_override.depth = saved_depth;
                g_override.rate = saved_rate;
            }
            armed = true;
        }
    } else if (override_channels || override_depth || override_rate) {
        if (override_channels) *channels = saved_channels;
        if (override_depth) *depth = saved_depth;
        if (override_rate) *rate = saved_rate;
    }
    flat_restore_selection(&saved);
    free(dir);
    if (!armed) {
        free_strings(files, count);
        free_strings(existing, existing_count);
        if (result.text) return result;
        return render_error(bad ? bad : "The host could not start the export; check the destination folder and file name in the Render panel.");
    }
    if (g_last.files) free_strings(g_last.files, g_last.count);
    g_last.started = true;
    g_last.aborted = false;
    g_last.files = files;
    g_last.count = count;
    GetSystemTimeAsFileTime(&g_last.at);
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_val(out, root, "files", string_list(out, files, count));
    yyjson_mut_obj_add_val(out, root, "overwriting", string_list(out, existing, existing_count));
    free_strings(existing, existing_count);
    return render_json(out);
}

static SvRenderResult flat_render_status(void) {
    if (!flat_render_ready()) return render_error(FLAT_RENDER_BYTES);
    flat_restore_override_when_idle();
    uint8_t* engine = flat_engine(NULL);
    if (!engine) return render_error("No single open project is available.");
    bool busy = flat_flag(engine, FLAT_BUSY_FLAG);
    bool pending = flat_flag(engine, FLAT_PENDING_FLAG);
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_str(out, root, "state", !busy ? "idle" : pending ? "waiting" : "rendering");
    bool have_progress = false;
    uint8_t* source = *(uint8_t**)(engine + FLAT_SOURCE);
    void** vtable = source && sv_host_readable(source, sizeof(void*)) ? *(void***)source : NULL;
    if (busy && !pending && vtable && sv_host_readable(vtable, 0x38)
        && sv_flat_bytes(FLAT_RVA_PROGRESS, BYTES_FLAT_PROGRESS, sizeof(BYTES_FLAT_PROGRESS))) {
        double progress = ((FlatProgressFn)(sv_host_base() + FLAT_RVA_PROGRESS))(engine);
        if (isfinite(progress)) {
            yyjson_mut_obj_add_real(out, root, "progress", progress < 0 ? 0 : progress > 1 ? 1 : progress);
            have_progress = true;
        }
    }
    if (!have_progress) yyjson_mut_obj_add_null(out, root, "progress");
    int jobs = sv_render_synth_jobs();
    if (jobs >= 0) yyjson_mut_obj_add_int(out, root, "synthesisJobs", jobs);
    else yyjson_mut_obj_add_null(out, root, "synthesisJobs");
    if (g_last.started) {
        yyjson_mut_val* last = yyjson_mut_obj(out);
        yyjson_mut_val* files = yyjson_mut_arr(out);
        for (int i = 0; i < g_last.count; i++) {
            yyjson_mut_val* file = yyjson_mut_obj(out);
            yyjson_mut_obj_add_strcpy(out, file, "path", g_last.files[i]);
            yyjson_mut_obj_add_bool(out, file, "written", !busy && written_since(g_last.files[i], &g_last.at));
            yyjson_mut_arr_append(files, file);
        }
        yyjson_mut_obj_add_val(out, last, "files", files);
        yyjson_mut_obj_add_bool(out, last, "aborted", g_last.aborted);
        yyjson_mut_obj_add_val(out, root, "lastExport", last);
    } else {
        yyjson_mut_obj_add_null(out, root, "lastExport");
    }
    return render_json(out);
}

static SvRenderResult flat_render_abort(void) {
    if (!flat_render_ready()) return render_error(FLAT_RENDER_BYTES);
    uint8_t* engine = flat_engine(NULL);
    if (!engine) return render_error("No single open project is available.");
    bool busy = flat_flag(engine, FLAT_BUSY_FLAG);
    if (busy) {
        flat_xchg_one(engine, FLAT_ABORT_FLAG);
        ((FlatStopFn)(sv_host_base() + FLAT_RVA_STOP))(engine + FLAT_THREAD, 200);
        if (g_last.started) g_last.aborted = true;
    }
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_bool(out, root, "aborted", busy);
    return render_json(out);
}

/* Whether a file was written since the export started. */
static bool written_since(const char* path, const FILETIME* since) {
    wchar_t wide[PATH_MAX_UTF8 / 4];
    if (!MultiByteToWideChar(CP_UTF8, 0, path, -1, wide, (int)(sizeof(wide) / sizeof(wide[0])))) return false;
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (!GetFileAttributesExW(wide, GetFileExInfoStandard, &data)) return false;
    if (data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) return false;
    return CompareFileTime(&data.ftLastWriteTime, since) >= 0;
}


SvRenderResult sv_render_start(bool overwrite, const char* folder, const char* name, int mixdown,
                               const char* const* tracks, int track_count, const double* range,
                               SvRenderFormat format) {
    const char* problem = sv_host_verify();
    if (problem) return render_error(problem);
    return flat_render_start(overwrite, folder, name, mixdown, tracks, track_count, range, format);
}

const char* sv_render_synth_pending(int* jobs) {
    const char* problem = sv_host_verify();
    if (problem) {
        *jobs = -1;
        return problem;
    }
    *jobs = sv_render_synth_jobs();
    return *jobs < 0 ? "The synthesizer's job list could not be read." : NULL;
}

SvRenderResult sv_render_status(void) {
    const char* problem = sv_host_verify();
    if (problem) return render_error(problem);
    return flat_render_status();
}

SvRenderResult sv_render_abort(void) {
    const char* problem = sv_host_verify();
    if (problem) return render_error(problem);
    return flat_render_abort();
}

bool sv_render_busy(void) {
    if (sv_host_verify()) return false;
    flat_restore_override_when_idle();
    uint8_t* engine = flat_render_ready() ? flat_engine(NULL) : NULL;
    return engine && flat_flag(engine, FLAT_BUSY_FLAG);
}

/* Pairs of one group the way the host's unfinished count (RVA 0x4A6F00) reads them: the vector at +0x38,
   count at +0x44. A live object whose key byte +0x11 is 0 is unfinished. Read only; the host
   function also takes and drops refcounts. */
static int flat_unfinished_in(const uint8_t* group) {
    if (!group || !sv_host_readable(group + 0x38, sizeof(void*)) || !sv_host_readable(group + 0x44, sizeof(int32_t)))
        return -1;
    int32_t count = 0;
    memcpy(&count, group + 0x44, sizeof(count));
    if (count < 0 || count > 100000) return -1;
    if (count == 0) return 0;
    const uint8_t* items = NULL;
    memcpy(&items, group + 0x38, sizeof(items));
    if (!items || !sv_host_readable(items, (size_t)count * 16)) return -1;
    int unfinished = 0;
    for (int32_t i = 0; i < count; i++) {
        const uint8_t* key = NULL;
        const uint8_t* obj = NULL;
        memcpy(&key, items + (size_t)i * 16, sizeof(key));
        memcpy(&obj, items + (size_t)i * 16 + 8, sizeof(obj));
        if (!obj) continue;
        int32_t live = 0;
        if (!sv_host_readable(obj + 8, sizeof(live))) return -1;
        memcpy(&live, obj + 8, sizeof(live));
        if (live == 0 || !key || !sv_host_readable(key + 17, 1)) continue;
        if (key[17] == 0) unfinished++;
    }
    return unfinished;
}

/* The export worker's walk at RVA 0x4B65A0: synth+0x58 lists the tracks (count at +0x64); each track's
   group references are the array at +0x30 (count at +0x3C); every group's pairs are counted as 0x4A6F00
   does. Reading the tracks as groups missed every job and let exports arm while synthesis was open. */
int sv_render_synth_jobs(void) {
    if (sv_host_verify() || !flat_render_ready()) return -1;
    uint8_t* engine = flat_engine(NULL);
    if (!engine) return -1;
    const uint8_t* synth = NULL;
    memcpy(&synth, engine + FLAT_SYNTH, sizeof(synth));
    if (!synth || !sv_host_readable(synth + 0x58, sizeof(void*)) || !sv_host_readable(synth + 0x64, sizeof(int32_t)))
        return -1;
    int32_t count = 0;
    memcpy(&count, synth + 0x64, sizeof(count));
    if (count < 0 || count > 100000) return -1;
    if (count == 0) return 0;
    const uint8_t* list = NULL;
    memcpy(&list, synth + 0x58, sizeof(list));
    if (!list || !sv_host_readable(list, (size_t)count * sizeof(void*))) return -1;
    int total = 0;
    for (int32_t i = 0; i < count; i++) {
        const uint8_t* track = NULL;
        memcpy(&track, list + (size_t)i * sizeof(void*), sizeof(track));
        if (!track) continue;
        if (!sv_host_readable(track + FLAT_SYNTH_TRACK_GROUPS, FLAT_SYNTH_TRACK_GROUP_COUNT + sizeof(int32_t))) return -1;
        const uint8_t* const* groups = NULL;
        memcpy(&groups, track + FLAT_SYNTH_TRACK_GROUPS, sizeof(groups));
        int32_t groups_count = 0;
        memcpy(&groups_count, track + FLAT_SYNTH_TRACK_GROUP_COUNT, sizeof(groups_count));
        if (groups_count < 0 || groups_count > 100000) return -1;
        if (groups_count == 0) continue;
        if (!groups || !sv_host_readable(groups, (size_t)groups_count * sizeof(void*))) return -1;
        for (int32_t j = 0; j < groups_count; j++) {
            const uint8_t* group = NULL;
            memcpy(&group, groups + j, sizeof(group));
            int part = flat_unfinished_in(group);
            if (part < 0) return -1;
            total += part;
        }
    }
    return total;
}
