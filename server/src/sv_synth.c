/* Fingerprints of the audio the host holds for each group reference. Reads host memory only. */
#include "sv_synth.h"

#include <windows.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_render.h"
#include "sv_voice.h"

/*
 * How the engine's own playback and export source assembles one block (the function around RVA_BLOCK_SCAN_SITE):
 * lock the synthesizer, take the track's entry and lock it, and for each unit (one per group reference, the main
 * group first) ask whether the block is ready and copy the shared pointer to the unit's block cache; after unlocking,
 * fetch the block from the cache. sv_synth_scan_read does the same. A block is half a second of the project timeline,
 * counted from its start. Vocal groups keep their blocks in the host's database, so a reopened project has them
 * without synthesizing again; the fetch goes through the cache's vtable and covers both kinds of cache.
 */
#define RVA_BLOCK_SCAN_SITE     0x0099afdbu
#define RVA_BLOCK_FETCH_SITE    0x0099b20fu
#define RVA_BLOCK_STATE_SITE    0x0098b14eu
#define RVA_CACHE_FORMAT_SITE   0x0098a723u
#define RVA_UNIT_REF_SITE       0x009a2b13u
#define RVA_BLOCK_READY         0x00982230u   /* uint8 (unit, int block): synthesized, or past the unit's last block */
#define RVA_BLOCK_FETCH         0x0098b050u   /* Block** (cache, Block** out, int block): out is owned by the caller */
#define RVA_BLOCK_FREE          0x00979670u   /* (Block*): destroys and frees */

#define SYNTH_FIELD_LOCK        0x0038        /* CRITICAL_SECTION */
#define SYNTH_FIELD_TRACKS      0x0068        /* pointer array of per-track entries, which start with their lock */
#define SYNTH_FIELD_TRACK_COUNT 0x0074
#define ENTRY_FIELD_UNITS       0x0030
#define ENTRY_FIELD_UNIT_COUNT  0x003c
#define UNIT_FIELD_REF          0x0280        /* NoteGroupReference* */
#define UNIT_FIELD_CACHE        0x02b0        /* std::shared_ptr<cache>: object, then control block */
#define UNIT_FIELD_CACHE_COUNTS 0x02b8
#define CONTROL_FIELD_USES      0x0008
#define CONTROL_FIELD_WEAKS     0x000c
#define CACHE_FIELD_LENGTH      0x0018        /* int: samples per block */
#define CACHE_FIELD_RATE        0x001c        /* int: samples per second */
#define CACHE_FIELD_LOCK        0x0060
#define CACHE_FIELD_STATES      0x0210        /* pointer array, one state per block */
#define CACHE_FIELD_STATE_COUNT 0x021c
#define STATE_FIELD_WRITING     0x0004
#define BLOCK_FIELD_CHANNELS    0x0000
#define BLOCK_FIELD_SAMPLES     0x0004
#define BLOCK_FIELD_DATA        0x0010        /* float** */
#define BLOCK_FIELD_CLEAR       0x0120
#define BLOCK_ACCESS_BYTES      0x01a8

/* Lock and arrays of the synthesizer and of a track entry, the ready check, the copy of the shared pointer. */
static const uint8_t BYTES_BLOCK_SCAN_SITE[] = {
    0x4c,0x8b,0x26,0x49,0x83,0xc4,0x38,0x49,0x8b,0xcc,0xff,0x15,0x4d,0xd5,0x80,0x00,0x48,0x8b,0x06,0x44,
    0x39,0x78,0x74,0x0f,0x8e,0x4a,0x01,0x00,0x00,0x76,0x0a,0x48,0x8b,0x40,0x68,0x4a,0x8b,0x34,0xf8,0xeb,
    0x03,0x48,0x8b,0xf3,0x48,0x8b,0xce,0xff,0x15,0x28,0xd5,0x80,0x00,0x8b,0xfb,0x83,0x7e,0x3c,0x00,0x0f,
    0x8e,0x1d,0x01,0x00,0x00,0x4c,0x8b,0xf3,0x90,0x3b,0x7e,0x3c,0x73,0x08,0x48,0x8b,0x46,0x30,0x49,0x8b,
    0x1c,0x06,0x8b,0x95,0xa0,0x01,0x00,0x00,0x48,0x8b,0xcb,0xe8,0xf5,0x71,0xfe,0xff,0x84,0xc0,0x0f,0x84,
    0x8b,0x00,0x00,0x00,0x48,0x8b,0x83,0xb8,0x02,0x00,0x00,0x48,0x85,0xc0,0x74,0x04,0xf0,0xff,0x40,0x08,
    0x48,0x8b,0x83,0xb0,0x02,0x00,0x00,0x48,0x89,0x44,0x24,0x68,0x48,0x8b,0x83,0xb8,0x02,0x00,0x00,
};
/* The fetch, the fields of the returned block, and its release. */
static const uint8_t BYTES_BLOCK_FETCH_SITE[] = {
    0x44,0x8b,0xc7,0x48,0x8d,0x54,0x24,0x28,0x48,0x8b,0x0e,0xe8,0x31,0xfe,0xfe,0xff,0x90,0x4c,0x8b,0x4c,
    0x24,0x28,0x41,0x8b,0x01,0x89,0x45,0x88,0x41,0x8b,0x41,0x04,0x89,0x45,0x8c,0x49,0x8b,0x41,0x08,0x48,
    0x89,0x45,0x90,0x48,0x8b,0x4d,0xa0,0x49,0x8b,0x41,0x18,0x48,0x89,0x45,0xa0,0x49,0x89,0x49,0x18,0x41,
    0x0f,0xb6,0x81,0x20,0x01,0x00,0x00,0x88,0x85,0xa8,0x00,0x00,0x00,0x8b,0x45,0x88,0x83,0xf8,0x20,0x7d,
    0x3c,0x48,0x8d,0x4d,0xa8,0x48,0x89,0x4d,0x98,0x44,0x8b,0xc3,0x85,0xc0,0x7e,0x35,0x48,0x8b,0xd3,0x0f,
    0x1f,0x40,0x00,0x66,0x66,0x0f,0x1f,0x84,0x00,0x00,0x00,0x00,0x00,0x49,0x8b,0x41,0x10,0x48,0x8b,0x0c,
    0x02,0x48,0x89,0x4c,0x15,0xa8,0x41,0xff,0xc0,0x48,0x8d,0x52,0x08,0x44,0x3b,0x45,0x88,0x7c,0xe6,0xeb,
    0x08,0x49,0x8b,0x41,0x10,0x48,0x89,0x45,0x98,0x49,0xc7,0x01,0x00,0x00,0x00,0x00,0x49,0x89,0x59,0x08,
    0x44,0x8b,0x45,0x8c,0x48,0x8d,0x4d,0x88,0xe8,0xa4,0x98,0xfd,0xff,0x0f,0x2f,0xf0,0x76,0x36,0x48,0x8b,
    0x4c,0x24,0x28,0x48,0x85,0xc9,0x74,0x06,0xe8,0xa0,0xe3,0xfd,0xff,
};
/* In RVA_BLOCK_FETCH: the cache's lock and the wait for a block that is being written. */
static const uint8_t BYTES_BLOCK_STATE_SITE[] = {
    0x49,0x8d,0x5f,0x58,0x48,0x89,0x5c,0x24,0x20,0x89,0x7c,0x24,0x28,0x48,0x8d,0x4b,0x08,0xff,0x15,0xd3,
    0xd3,0x81,0x00,0x3b,0xbb,0xc4,0x01,0x00,0x00,0x7d,0x7b,0x0f,0x1f,0x00,0x44,0x8b,0x83,0xc4,0x01,0x00,
    0x00,0x48,0x8b,0xcf,0x41,0x3b,0xf8,0x73,0x0d,0x48,0x8b,0x83,0xb8,0x01,0x00,0x00,0x48,0x8b,0x14,0xf8,
    0xeb,0x03,0x48,0x8b,0xd6,0x80,0x7a,0x04,0x00,0x74,0x32,0x48,0x8d,0x4b,0x08,0xff,0x15,0xa1,0xd3,0x81,
    0x00,0x48,0x8d,0x6b,0x68,
};
/* Constructors: samples per block and per second of a cache, and the cache and reference of a unit. */
static const uint8_t BYTES_CACHE_FORMAT_SITE[] = {
    0x48,0x89,0x01,0x45,0x33,0xf6,0x4c,0x89,0x71,0x08,0x4c,0x89,0x71,0x10,0x89,0x51,0x18,0x44,0x89,0x41,
    0x1c,
};
static const uint8_t BYTES_UNIT_REF_SITE[] = {
    0x4c,0x89,0xbe,0xb0,0x02,0x00,0x00,0x4c,0x89,0xbe,0xb8,0x02,0x00,0x00,0x4c,0x89,0xbe,0xc0,0x02,0x00,
    0x00,0x4c,0x89,0xbe,0xc8,0x02,0x00,0x00,0x4c,0x89,0xbe,0xd0,0x02,0x00,0x00,0x4c,0x89,0xbe,0xd8,0x02,
    0x00,0x00,0x48,0x89,0x9e,0x80,0x02,0x00,0x00,
};

#define UNITS_MAX 65536
#define BLOCKS_MAX 1048576
/* A group with choir stems (choirNumStems) has one stereo pair per stem. The host itself reads blocks of any channel
   count and keeps up to 32 channel pointers inline. */
#define CHANNELS_MAX 32
/* One UI dispatch copies at most this many sounding blocks and stops after this long. */
#define STEP_BLOCKS 16
#define STEP_MS 15
/* Channels one dispatch can hold: STEP_BLOCKS stereo blocks, or one block with CHANNELS_MAX channels. */
#define STEP_CHANNELS 32
/* A block splits into slots, so a change is located to 0.1 s. */
#define SLOTS_PER_BLOCK 5
#define FFT_SIZE 8192
#define BAND_COUNT 4
/* Changed slots at most this many slots apart form one segment (0.2 s). */
#define SEGMENT_GAP_SLOTS 2
/* Third-octave bands from 100 Hz to 10 kHz, for how far apart two slots' spectra are. */
#define THIRD_COUNT 21
#define THIRD_FIRST_HZ 100.0
/* Bands this far below the louder slot (40 dB) or this quiet (-90 dB) count as equal. */
#define THIRD_RELATIVE_FLOOR 1e-4
#define THIRD_POWER_FLOOR 1e-9
/* Slots whose spectra differ by at least this much are listed. The host's own renewed synthesis of an unchanged
   phrase stayed below 1 dB. */
#define SPECTRUM_LISTED_DB 3.0
/* -120 dB, the floor of tuning/tools/audio/common.py. */
#define POWER_FLOOR 1e-12

/* The bands of tuning/tools/audio/common.py. */
static const struct { const char* name; double low, high; } BANDS[BAND_COUNT] = {
    { "80-500", 80, 500 }, { "500-2k", 500, 2000 }, { "2k-5k", 2000, 5000 }, { "5k-12k", 5000, 12000 },
};

typedef uint8_t (*BlockReadyFn)(void* unit, int32_t block);
typedef void** (*BlockFetchFn)(void* cache, void** out, int32_t block);
typedef void* (*BlockFreeFn)(void* block);
typedef void (*ControlFn)(void* control);

/* One slot that is not digital silence. power is the mean square of an output channel: the
   average of a mono or stereo block, the sum of the stems' averages with choir stems. */
typedef struct {
    int32_t index;
    uint64_t hash;
    float power;
    float bands[BAND_COUNT];
    float thirds[THIRD_COUNT];
} Slot;

typedef struct {
    void* ref;
    void* unit;
    int track_index;
    int group_index;
    int32_t blocks;
    Slot* slots;
    int32_t slot_count, slot_capacity;
    uint8_t* missing;           /* per block: not synthesized when read */
    int32_t missing_count;
} Unit;

typedef struct { int32_t unit, block; int channels, first_channel; } CopiedBlock;

struct SvSynthScan {
    void* project;
    void* synth;
    Unit* units;
    int32_t unit_count;
    char** track_names;
    int track_count;
    int32_t length, rate;       /* of every cache */
    int32_t at_unit, at_block;  /* the next block to read */
    bool listed;
    float* samples;             /* STEP_CHANNELS * length */
    CopiedBlock copied[STEP_BLOCKS];
    int copied_count, copied_channels;
    char problem[256];          /* describes a block this server cannot read; lives as long as the scan */
    double* window;             /* one slot, and the sum of its squares */
    double window_power;
    double spectrum_scale;
    double* twiddles;           /* FFT_SIZE / 2 pairs */
    double* work;               /* FFT_SIZE pairs */
};

static SvSynthScan* g_mark;

static const char OUT_OF_MEMORY[] = "Out of memory while reading the synthesized audio.";
static const char CHANGED_MEANWHILE[] = "The project's tracks or groups changed while the synthesized audio was being "
                                        "read; call this again.";

static bool bytes_at(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* addr = (const void*)(sv_host_base() + rva);
    return sv_host_readable(addr, size) && memcmp(addr, expected, size) == 0;
}

static const char* verify_synth_host(void) {
    const char* problem = sv_host_verify();
    if (problem) return problem;
    static const char* synth_problem;
    static bool done;
    if (done) return synth_problem;
    if (!bytes_at(RVA_BLOCK_SCAN_SITE, BYTES_BLOCK_SCAN_SITE, sizeof(BYTES_BLOCK_SCAN_SITE))
        || !bytes_at(RVA_BLOCK_FETCH_SITE, BYTES_BLOCK_FETCH_SITE, sizeof(BYTES_BLOCK_FETCH_SITE))
        || !bytes_at(RVA_BLOCK_STATE_SITE, BYTES_BLOCK_STATE_SITE, sizeof(BYTES_BLOCK_STATE_SITE))
        || !bytes_at(RVA_CACHE_FORMAT_SITE, BYTES_CACHE_FORMAT_SITE, sizeof(BYTES_CACHE_FORMAT_SITE))
        || !bytes_at(RVA_UNIT_REF_SITE, BYTES_UNIT_REF_SITE, sizeof(BYTES_UNIT_REF_SITE))) {
        synth_problem = "Host code at a synthesized-audio location does not match verified 2.3.1.0 bytes.";
    }
    done = true;
    return synth_problem;
}

/* ---------------------------------------------------------------- reading */

static void* pointer_at(const void* object, size_t field) {
    return *(void* const*)((const uint8_t*)object + field);
}

static int32_t int_at(const void* object, size_t field) {
    return *(const int32_t*)((const uint8_t*)object + field);
}

/* The unit of a synthesizer track entry, or NULL. The caller holds both locks. */
static void* entry_unit(void* entry, int32_t index) {
    int32_t count = int_at(entry, ENTRY_FIELD_UNIT_COUNT);
    void** units = pointer_at(entry, ENTRY_FIELD_UNITS);
    if (index < 0 || index >= count || !units || !sv_host_readable(units, (size_t)count * sizeof(void*))) return NULL;
    void* unit = units[index];
    return unit && sv_host_readable(unit, UNIT_FIELD_CACHE_COUNTS + sizeof(void*)) ? unit : NULL;
}

static void* synth_entry(void* synth, int32_t index) {
    int32_t count = int_at(synth, SYNTH_FIELD_TRACK_COUNT);
    void** entries = pointer_at(synth, SYNTH_FIELD_TRACKS);
    if (index < 0 || index >= count || !entries || !sv_host_readable(entries, (size_t)count * sizeof(void*))) return NULL;
    void* entry = entries[index];
    return entry && sv_host_readable(entry, ENTRY_FIELD_UNIT_COUNT + sizeof(int32_t)) ? entry : NULL;
}

/* Finds the unit that plays a reference. Units follow the track's own order, but the host re-sorts references, so
   the expected position is only tried first. On success both locks are held and *entry_out is the locked entry.
   *busy means another thread holds a lock: try again later, because it may be waiting for this one. */
static void* lock_unit(void* synth, int track, int group, const void* ref, void** entry_out, bool* busy) {
    CRITICAL_SECTION* synth_lock = (CRITICAL_SECTION*)((uint8_t*)synth + SYNTH_FIELD_LOCK);
    *busy = !TryEnterCriticalSection(synth_lock);
    if (*busy) return NULL;
    int32_t tracks = int_at(synth, SYNTH_FIELD_TRACK_COUNT);
    for (int32_t i = -1; i < tracks; i++) {
        void* entry = synth_entry(synth, i < 0 ? track - 1 : i);
        if (!entry) continue;
        *busy = !TryEnterCriticalSection((CRITICAL_SECTION*)entry);
        if (*busy) break;
        int32_t units = int_at(entry, ENTRY_FIELD_UNIT_COUNT);
        for (int32_t u = -1; u < units; u++) {
            void* unit = entry_unit(entry, u < 0 ? group - 1 : u);
            if (unit && pointer_at(unit, UNIT_FIELD_REF) == ref) {
                *entry_out = entry;
                return unit;
            }
        }
        LeaveCriticalSection((CRITICAL_SECTION*)entry);
    }
    LeaveCriticalSection(synth_lock);
    return NULL;
}

static void unlock_unit(void* synth, void* entry) {
    LeaveCriticalSection((CRITICAL_SECTION*)entry);
    LeaveCriticalSection((CRITICAL_SECTION*)((uint8_t*)synth + SYNTH_FIELD_LOCK));
}

static void release_cache(void* control) {
    if (!control || InterlockedDecrement((volatile LONG*)((uint8_t*)control + CONTROL_FIELD_USES)) != 0) return;
    ControlFn* vtable = *(ControlFn**)control;
    vtable[0](control);
    if (InterlockedDecrement((volatile LONG*)((uint8_t*)control + CONTROL_FIELD_WEAKS)) == 0) vtable[1](control);
}

static void* open_project(void** synth) {
    *synth = sv_render_synthesizer();
    if (!*synth || !sv_host_readable(*synth, SYNTH_FIELD_TRACK_COUNT + sizeof(int32_t))) return NULL;
    return sv_render_project();
}

static const char NO_PROJECT[] = "No project window with a synthesizer is open in the host.";

/* Lists every group reference of the project that has a unit. */
static const char* list_units(SvSynthScan* scan, bool* busy) {
    int tracks = sv_voice_track_count();
    if (tracks < 0) return NO_PROJECT;
    scan->track_names = calloc((size_t)tracks + 1, sizeof(char*));
    if (!scan->track_names) return OUT_OF_MEMORY;
    scan->track_count = tracks;
    int32_t capacity = 0;
    for (int t = 1; t <= tracks; t++) {
        char name[512];
        if (!sv_voice_track_name(t, name, sizeof(name))) name[0] = '\0';
        if (!(scan->track_names[t - 1] = _strdup(name))) return OUT_OF_MEMORY;
        void* ref;
        for (int g = 1; (ref = sv_voice_group_ref(t, g)) != NULL; g++) {
            if (scan->unit_count == UNITS_MAX) return "The project has too many groups to compare.";
            void* entry = NULL;
            void* unit = lock_unit(scan->synth, t, g, ref, &entry, busy);
            if (*busy) return NULL;
            if (!unit) continue;
            void* cache = pointer_at(unit, UNIT_FIELD_CACHE);
            bool readable = cache && sv_host_readable(cache, CACHE_FIELD_STATE_COUNT + sizeof(int32_t));
            int32_t blocks = readable ? int_at(cache, CACHE_FIELD_STATE_COUNT) : 0;
            int32_t length = readable ? int_at(cache, CACHE_FIELD_LENGTH) : 0;
            int32_t rate = readable ? int_at(cache, CACHE_FIELD_RATE) : 0;
            unlock_unit(scan->synth, entry);
            if (!readable) continue;
            if (!scan->length) {
                scan->length = length;
                scan->rate = rate;
            }
            if (blocks < 0 || blocks > BLOCKS_MAX || length != scan->length || rate != scan->rate || rate < 8000
                || rate > 192000 || length < SLOTS_PER_BLOCK || length % SLOTS_PER_BLOCK
                || length / SLOTS_PER_BLOCK > FFT_SIZE) {
                return "The host's synthesized audio has a layout this server does not know.";
            }
            if (scan->unit_count == capacity) {
                capacity = capacity ? capacity * 2 : 64;
                Unit* grown = realloc(scan->units, (size_t)capacity * sizeof(Unit));
                if (!grown) return OUT_OF_MEMORY;
                scan->units = grown;
            }
            uint8_t* missing = calloc((size_t)blocks + 1, 1);
            if (!missing) return OUT_OF_MEMORY;
            scan->units[scan->unit_count++] = (Unit){ .ref = ref, .unit = unit, .track_index = t, .group_index = g,
                                                      .blocks = blocks, .missing = missing };
        }
    }
    scan->samples = malloc((size_t)STEP_CHANNELS * (size_t)(scan->length ? scan->length : 1) * sizeof(float));
    return scan->samples ? NULL : OUT_OF_MEMORY;
}

static void reset_units(SvSynthScan* scan) {
    for (int32_t i = 0; i < scan->unit_count; i++) {
        free(scan->units[i].slots);
        free(scan->units[i].missing);
    }
    for (int i = 0; i < scan->track_count; i++) free(scan->track_names[i]);
    free(scan->units);
    free(scan->track_names);
    free(scan->samples);
    scan->units = NULL;
    scan->track_names = NULL;
    scan->samples = NULL;
    scan->unit_count = scan->track_count = 0;
    scan->length = scan->rate = 0;
}

typedef enum { BLOCK_SILENT, BLOCK_COPIED, BLOCK_MISSING, BLOCK_BUSY, BLOCK_GONE, BLOCK_FULL, BLOCK_UNKNOWN } BlockOutcome;

static bool block_being_written(void* cache, int32_t block) {
    CRITICAL_SECTION* lock = (CRITICAL_SECTION*)((uint8_t*)cache + CACHE_FIELD_LOCK);
    if (!TryEnterCriticalSection(lock)) return true;
    void** states = pointer_at(cache, CACHE_FIELD_STATES);
    bool writing = false;
    if (block < int_at(cache, CACHE_FIELD_STATE_COUNT) && states && sv_host_readable(states + block, sizeof(void*))) {
        const uint8_t* state = states[block];
        writing = state && sv_host_readable(state, STATE_FIELD_WRITING + 1) && state[STATE_FIELD_WRITING] != 0;
    }
    LeaveCriticalSection(lock);
    return writing;
}

/* Copies a block behind those already copied. BLOCK_FULL: it does not fit until they are digested. */
static BlockOutcome copy_block(SvSynthScan* scan, const Unit* item, int32_t block, CopiedBlock* target) {
    uintptr_t base = sv_host_base();
    void* entry = NULL;
    bool busy;
    void* unit = lock_unit(scan->synth, item->track_index, item->group_index, item->ref, &entry, &busy);
    if (!unit) return busy ? BLOCK_BUSY : BLOCK_GONE;
    if (unit != item->unit) {
        unlock_unit(scan->synth, entry);
        return BLOCK_GONE;
    }
    bool ready = ((BlockReadyFn)(base + RVA_BLOCK_READY))(unit, block) != 0;
    void* cache = ready ? pointer_at(unit, UNIT_FIELD_CACHE) : NULL;
    void* control = ready ? pointer_at(unit, UNIT_FIELD_CACHE_COUNTS) : NULL;
    if (control) InterlockedIncrement((volatile LONG*)((uint8_t*)control + CONTROL_FIELD_USES));
    unlock_unit(scan->synth, entry);
    if (!ready || !cache) {
        release_cache(control);
        return BLOCK_MISSING;
    }
    if (block_being_written(cache, block)) {
        release_cache(control);
        return BLOCK_BUSY;
    }
    uint8_t* data = NULL;
    ((BlockFetchFn)(base + RVA_BLOCK_FETCH))(cache, (void**)&data, block);
    BlockOutcome outcome = BLOCK_UNKNOWN;
    if (data && sv_host_readable(data, BLOCK_ACCESS_BYTES)) {
        int32_t count = int_at(data, BLOCK_FIELD_CHANNELS);
        float* const* planes = pointer_at(data, BLOCK_FIELD_DATA);
        snprintf(scan->problem, sizeof(scan->problem), "A synthesized audio block has a layout this server does not "
                 "know: track %d, group %d, block %d of %d has %d channels of %d samples, expected %d.",
                 item->track_index, item->group_index, (int)block, (int)item->blocks, (int)count,
                 (int)int_at(data, BLOCK_FIELD_SAMPLES), (int)scan->length);
        if (data[BLOCK_FIELD_CLEAR] || count == 0) {
            outcome = BLOCK_SILENT;
        } else if (count >= 1 && count <= CHANNELS_MAX && int_at(data, BLOCK_FIELD_SAMPLES) == scan->length
                   && sv_host_readable(planes, (size_t)count * sizeof(float*))) {
            size_t bytes = (size_t)scan->length * sizeof(float);
            float* out = scan->samples + (size_t)scan->copied_channels * (size_t)scan->length;
            outcome = scan->copied_channels + count > STEP_CHANNELS ? BLOCK_FULL : BLOCK_COPIED;
            for (int32_t c = 0; c < count && outcome == BLOCK_COPIED; c++) {
                if (!sv_host_readable(planes[c], bytes)) outcome = BLOCK_UNKNOWN;
                else memcpy(out + (size_t)c * (size_t)scan->length, planes[c], bytes);
            }
            target->channels = count;
            target->first_channel = scan->copied_channels;
        }
    }
    if (data) ((BlockFreeFn)(base + RVA_BLOCK_FREE))(data);
    release_cache(control);
    return outcome;
}

const char* sv_synth_scan_read(SvSynthScan* scan, int* copied) {
    *copied = 0;
    const char* problem = verify_synth_host();
    if (problem) return problem;
    void* synth = NULL;
    void* project = open_project(&synth);
    if (!project) return NO_PROJECT;
    if (!scan->listed) {
        scan->project = project;
        scan->synth = synth;
        bool busy = false;
        problem = list_units(scan, &busy);
        if (problem) return problem;
        if (busy) {
            reset_units(scan);
            return NULL;
        }
        scan->listed = true;
        *copied = 1;
        return NULL;
    }
    if (project != scan->project || synth != scan->synth) return CHANGED_MEANWHILE;
    ULONGLONG started = GetTickCount64();
    while (scan->at_unit < scan->unit_count && scan->copied_count < STEP_BLOCKS && GetTickCount64() - started < STEP_MS) {
        Unit* item = &scan->units[scan->at_unit];
        if (scan->at_block >= item->blocks) {
            scan->at_unit++;
            scan->at_block = 0;
            ++*copied;
            continue;
        }
        CopiedBlock* target = &scan->copied[scan->copied_count];
        switch (copy_block(scan, item, scan->at_block, target)) {
        case BLOCK_COPIED:
            target->unit = scan->at_unit;
            target->block = scan->at_block;
            scan->copied_count++;
            scan->copied_channels += target->channels;
            break;
        case BLOCK_MISSING:
            item->missing[scan->at_block] = 1;
            item->missing_count++;
            break;
        case BLOCK_SILENT: break;
        case BLOCK_BUSY:
        case BLOCK_FULL: return NULL;
        case BLOCK_GONE: return CHANGED_MEANWHILE;
        case BLOCK_UNKNOWN: return scan->problem[0] ? scan->problem : "The host returned no synthesized audio block.";
        }
        scan->at_block++;
        ++*copied;
    }
    return NULL;
}

/* --------------------------------------------------------------- digesting */

/* In-place radix-2 transform of FFT_SIZE complex values. */
static void transform(double* data, const double* twiddles) {
    for (size_t i = 1, j = 0; i < FFT_SIZE; i++) {
        size_t bit = FFT_SIZE >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) {
            double re = data[2 * i], im = data[2 * i + 1];
            data[2 * i] = data[2 * j];
            data[2 * i + 1] = data[2 * j + 1];
            data[2 * j] = re;
            data[2 * j + 1] = im;
        }
    }
    for (size_t half = 1; half < FFT_SIZE; half <<= 1) {
        size_t step = FFT_SIZE / (2 * half);
        for (size_t start = 0; start < FFT_SIZE; start += 2 * half) {
            for (size_t k = 0; k < half; k++) {
                double* a = data + 2 * (start + k);
                double* b = a + 2 * half;
                double wr = twiddles[2 * k * step], wi = twiddles[2 * k * step + 1];
                double re = b[0] * wr - b[1] * wi, im = b[0] * wi + b[1] * wr;
                b[0] = a[0] - re;
                b[1] = a[1] - im;
                a[0] += re;
                a[1] += im;
            }
        }
    }
}

static bool prepare_transform(SvSynthScan* scan, int32_t slot_length) {
    if (scan->window) return true;
    scan->window = malloc((size_t)slot_length * sizeof(double));
    scan->twiddles = malloc(FFT_SIZE * sizeof(double));
    scan->work = malloc(2 * FFT_SIZE * sizeof(double));
    if (!scan->window || !scan->twiddles || !scan->work) return false;
    const double turn = 2 * acos(-1.0);
    scan->window_power = 0;
    for (int32_t i = 0; i < slot_length; i++) {
        scan->window[i] = 0.5 - 0.5 * cos(turn * (i + 0.5) / slot_length);
        scan->window_power += scan->window[i] * scan->window[i];
    }
    for (size_t k = 0; k < FFT_SIZE / 2; k++) {
        scan->twiddles[2 * k] = cos(turn * (double)k / FFT_SIZE);
        scan->twiddles[2 * k + 1] = -sin(turn * (double)k / FFT_SIZE);
    }
    return true;
}

/* Mean-square power from low up to high, averaged over its one or two channels, of the slot last given to load_spectrum. */
static float range_power(const SvSynthScan* scan, double low, double high) {
    double sum = 0;
    size_t last = (size_t)ceil(high * FFT_SIZE / scan->rate);
    for (size_t k = (size_t)ceil(low * FFT_SIZE / scan->rate); k < last && k < FFT_SIZE / 2; k++) {
        const double* a = scan->work + 2 * k;
        const double* b = scan->work + 2 * (FFT_SIZE - k);
        sum += a[0] * a[0] + a[1] * a[1] + b[0] * b[0] + b[1] * b[1];
    }
    return (float)(sum * scan->spectrum_scale);
}

/* The two channels go in as the real and the imaginary part; the powers of bins k and -k then add up to both
   channels' power at that frequency. */
static void load_spectrum(SvSynthScan* scan, const float* left, const float* right, int32_t length) {
    memset(scan->work, 0, 2 * FFT_SIZE * sizeof(double));
    for (int32_t i = 0; i < length; i++) {
        scan->work[2 * i] = left[i] * scan->window[i];
        if (right) scan->work[2 * i + 1] = right[i] * scan->window[i];
    }
    transform(scan->work, scan->twiddles);
    scan->spectrum_scale = 1.0 / ((double)FFT_SIZE * scan->window_power * (right ? 2 : 1));
}

/* Adds the spectrum of one channel or stereo pair to the slot. */
static void measure_slot(SvSynthScan* scan, const float* left, const float* right, int32_t length, Slot* slot) {
    load_spectrum(scan, left, right, length);
    for (int b = 0; b < BAND_COUNT; b++) slot->bands[b] += range_power(scan, BANDS[b].low, BANDS[b].high);
    for (int b = 0; b < THIRD_COUNT; b++) {
        slot->thirds[b] += range_power(scan, THIRD_FIRST_HZ * exp2((b - 0.5) / 3), THIRD_FIRST_HZ * exp2((b + 0.5) / 3));
    }
}

static bool add_slot(Unit* unit, const Slot* slot) {
    if (unit->slot_count == unit->slot_capacity) {
        int32_t capacity = unit->slot_capacity ? unit->slot_capacity * 2 : 128;
        Slot* grown = realloc(unit->slots, (size_t)capacity * sizeof(Slot));
        if (!grown) return false;
        unit->slots = grown;
        unit->slot_capacity = capacity;
    }
    unit->slots[unit->slot_count++] = *slot;
    return true;
}

const char* sv_synth_scan_digest(SvSynthScan* scan) {
    int32_t length = scan->length / SLOTS_PER_BLOCK;
    if (scan->copied_count && !prepare_transform(scan, length)) return OUT_OF_MEMORY;
    for (int i = 0; i < scan->copied_count; i++) {
        const CopiedBlock* block = &scan->copied[i];
        const float* planes = scan->samples + (size_t)block->first_channel * (size_t)scan->length;
        for (int s = 0; s < SLOTS_PER_BLOCK; s++) {
            const float* first = planes + (size_t)s * (size_t)length;
            /* FNV-1a over the sample bits, 32 at a time. */
            uint64_t hash = 14695981039346656037ull;
            double sum = 0;
            for (int c = 0; c < block->channels; c++) {
                const float* plane = first + (size_t)c * (size_t)scan->length;
                for (int32_t n = 0; n < length; n++) {
                    uint32_t bits;
                    memcpy(&bits, &plane[n], sizeof(bits));
                    hash = (hash ^ bits) * 1099511628211ull;
                    sum += (double)plane[n] * plane[n];
                }
            }
            if (sum == 0) continue;
            Slot slot = { .index = block->block * SLOTS_PER_BLOCK + s, .hash = hash,
                          .power = (float)(sum / ((double)length * (block->channels == 1 ? 1 : 2))) };
            for (int c = 0; c < block->channels; c += 2) {
                const float* left = first + (size_t)c * (size_t)scan->length;
                measure_slot(scan, left, c + 1 < block->channels ? left + scan->length : NULL, length, &slot);
            }
            if (!add_slot(&scan->units[block->unit], &slot)) return OUT_OF_MEMORY;
        }
    }
    scan->copied_count = scan->copied_channels = 0;
    return NULL;
}

bool sv_synth_scan_done(const SvSynthScan* scan) {
    return scan->listed && scan->at_unit >= scan->unit_count && !scan->copied_count;
}

SvSynthScan* sv_synth_scan_new(void) {
    return calloc(1, sizeof(SvSynthScan));
}

void sv_synth_scan_free(SvSynthScan* scan) {
    if (!scan) return;
    reset_units(scan);
    free(scan->window);
    free(scan->twiddles);
    free(scan->work);
    free(scan);
}

/* --------------------------------------------------------------- comparing */

static SvSynthResult synth_error(const char* message) {
    SvSynthResult result = { _strdup(message), false };
    return result;
}

static SvSynthResult synth_json(yyjson_mut_doc* doc) {
    char* text = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    return text ? (SvSynthResult){ text, true } : synth_error("Out of memory.");
}

static double slot_seconds(const SvSynthScan* scan, int64_t slot) {
    return round((double)slot * (scan->length / SLOTS_PER_BLOCK) / scan->rate * 1000) / 1000;
}

static double decibels(double power) {
    return 10 * log10(power > POWER_FLOOR ? power : POWER_FLOOR);
}

static void add_rounded(yyjson_mut_doc* doc, yyjson_mut_val* object, const char* key, double value) {
    value = round(value * 100) / 100;
    yyjson_mut_obj_add_real(doc, object, key, value == 0 ? 0 : value);   /* no -0.0 */
}

static void add_level(yyjson_mut_doc* doc, yyjson_mut_val* object, const char* key, double power) {
    if (power > POWER_FLOOR) add_rounded(doc, object, key, decibels(power));
    else yyjson_mut_obj_add_null(doc, object, key);
}

typedef struct {
    int32_t first, last;                        /* changed slots, inclusive */
    double power[2];
    double bands[2][BAND_COUNT];
    double spectrum_max;                        /* largest spectrum difference of one slot, and where */
    int32_t spectrum_at;
} Segment;

/* Root mean square over the third-octave bands of the level difference in dB. NULL is silence. */
static double spectrum_difference(const Slot* a, const Slot* b) {
    double totals[2] = { 0 }, squares = 0;
    for (int k = 0; k < THIRD_COUNT; k++) {
        totals[0] += a ? a->thirds[k] : 0;
        totals[1] += b ? b->thirds[k] : 0;
    }
    double level = fmax(fmax(totals[0], totals[1]) * THIRD_RELATIVE_FLOOR, THIRD_POWER_FLOOR);
    for (int k = 0; k < THIRD_COUNT; k++) {
        double difference = 10 * log10(((b ? b->thirds[k] : 0) + level) / ((a ? a->thirds[k] : 0) + level));
        squares += difference * difference;
    }
    return sqrt(squares / THIRD_COUNT);
}

/* One changed slot joins the ranges listed as clearly different. */
static void list_slot(yyjson_mut_doc* doc, yyjson_mut_val* ranges, const SvSynthScan* scan, int32_t index) {
    double start = slot_seconds(scan, index), end = slot_seconds(scan, (int64_t)index + 1);
    yyjson_mut_val* last = yyjson_mut_arr_get_last(ranges);
    if (last && fabs(yyjson_mut_get_real(yyjson_mut_arr_get_last(last)) - start) < 1e-6) {
        yyjson_mut_set_real(yyjson_mut_arr_get_last(last), end);
        return;
    }
    yyjson_mut_val* range = yyjson_mut_arr_add_arr(doc, ranges);
    yyjson_mut_arr_add_real(doc, range, start);
    yyjson_mut_arr_add_real(doc, range, end);
}

static void segment_take(Segment* segment, int side, const Slot* slot) {
    if (!slot) return;
    segment->power[side] += slot->power;
    for (int b = 0; b < BAND_COUNT; b++) segment->bands[side][b] += slot->bands[b];
}

static void add_segment(yyjson_mut_doc* doc, yyjson_mut_val* list, const SvSynthScan* scan, const Segment* segment,
                        yyjson_mut_val* ranges) {
    double slots = segment->last - segment->first + 1;
    yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, list);
    yyjson_mut_obj_add_real(doc, item, "start", slot_seconds(scan, segment->first));
    yyjson_mut_obj_add_real(doc, item, "end", slot_seconds(scan, (int64_t)segment->last + 1));
    yyjson_mut_val* spectrum = yyjson_mut_obj_add_obj(doc, item, "spectrumDeltaDb");
    add_rounded(doc, spectrum, "max", segment->spectrum_max);
    yyjson_mut_obj_add_real(doc, spectrum, "at", slot_seconds(scan, segment->spectrum_at));
    yyjson_mut_obj_add_val(doc, spectrum, "over3Db", ranges);
    yyjson_mut_val* level = yyjson_mut_obj_add_obj(doc, item, "levelDb");
    add_level(doc, level, "before", segment->power[0] / slots);
    add_level(doc, level, "after", segment->power[1] / slots);
    if (segment->power[0] / slots <= POWER_FLOOR || segment->power[1] / slots <= POWER_FLOOR) return;
    yyjson_mut_val* bands = yyjson_mut_obj_add_obj(doc, item, "bandsDeltaDb");
    for (int b = 0; b < BAND_COUNT; b++) {
        add_rounded(doc, bands, BANDS[b].name,
                    decibels(segment->bands[1][b] / slots) - decibels(segment->bands[0][b] / slots));
    }
}

static bool block_missing(const Unit* unit, int32_t block) {
    return unit && block < unit->blocks && unit->missing[block];
}

/* Walks both sides' slots in time order. Blocks not synthesized on either side are left out. */
static bool compare_units(const SvSynthScan* scan, const Unit* before, const Unit* after, yyjson_mut_doc* doc,
                          yyjson_mut_val* segments, int64_t* changed_slots) {
    int32_t i = 0, j = 0, counts[2] = { before ? before->slot_count : 0, after ? after->slot_count : 0 };
    Segment open = { 0 };
    Segment tail = { 0 };       /* unchanged slots since the last change, counted only if another change follows */
    yyjson_mut_val* ranges = NULL;
    bool any = false;
    while (i < counts[0] || j < counts[1]) {
        const Slot* a = i < counts[0] ? &before->slots[i] : NULL;
        const Slot* b = j < counts[1] ? &after->slots[j] : NULL;
        int32_t index = !b || (a && a->index < b->index) ? a->index : b->index;
        if (a && a->index != index) a = NULL;
        if (b && b->index != index) b = NULL;
        if (a) i++;
        if (b) j++;
        if (block_missing(before, index / SLOTS_PER_BLOCK) || block_missing(after, index / SLOTS_PER_BLOCK)) continue;
        bool same = a && b && a->hash == b->hash;
        if (!same && any && index - open.last - 1 > SEGMENT_GAP_SLOTS) {
            add_segment(doc, segments, scan, &open, ranges);
            any = false;
        }
        if (same) {
            segment_take(&tail, 0, a);
            segment_take(&tail, 1, b);
            continue;
        }
        if (!any) {
            open = (Segment){ .first = index, .spectrum_at = index };
            ranges = yyjson_mut_arr(doc);
        } else {
            for (int side = 0; side < 2; side++) {
                open.power[side] += tail.power[side];
                for (int k = 0; k < BAND_COUNT; k++) open.bands[side][k] += tail.bands[side][k];
            }
        }
        tail = (Segment){ 0 };
        any = true;
        open.last = index;
        segment_take(&open, 0, a);
        segment_take(&open, 1, b);
        double difference = spectrum_difference(a, b);
        if (difference > open.spectrum_max) {
            open.spectrum_max = difference;
            open.spectrum_at = index;
        }
        if (difference >= SPECTRUM_LISTED_DB) list_slot(doc, ranges, scan, index);
        ++*changed_slots;
    }
    if (any) add_segment(doc, segments, scan, &open, ranges);
    return any;
}

static const Unit* find_unit(const SvSynthScan* scan, const void* ref) {
    for (int32_t i = 0; i < scan->unit_count; i++) {
        if (scan->units[i].ref == ref) return &scan->units[i];
    }
    return NULL;
}

static void add_place(yyjson_mut_doc* doc, yyjson_mut_val* item, const SvSynthScan* scan, const Unit* unit) {
    yyjson_mut_obj_add_int(doc, item, "trackIndex", unit->track_index);
    yyjson_mut_obj_add_strcpy(doc, item, "trackName", scan->track_names[unit->track_index - 1]);
    yyjson_mut_obj_add_int(doc, item, "groupIndex", unit->group_index);
}

/* Groups with blocks the host has not synthesized, which are neither changed nor unchanged. */
static void add_not_ready(yyjson_mut_doc* doc, yyjson_mut_val* root, const SvSynthScan* scan) {
    yyjson_mut_val* list = yyjson_mut_obj_add_arr(doc, root, "notReady");
    for (int32_t i = 0; i < scan->unit_count; i++) {
        const Unit* unit = &scan->units[i];
        if (!unit->missing_count) continue;
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, list);
        add_place(doc, item, scan, unit);
        yyjson_mut_obj_add_real(doc, item, "seconds", slot_seconds(scan, (int64_t)unit->missing_count * SLOTS_PER_BLOCK));
    }
}

static void add_changed(yyjson_mut_doc* doc, yyjson_mut_val* list, const SvSynthScan* names, const Unit* before,
                        const Unit* after, const SvSynthScan* scan, int64_t* changed_slots) {
    yyjson_mut_val* segments = yyjson_mut_arr(doc);
    if (!compare_units(scan, before, after, doc, segments, changed_slots)) return;
    yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, list);
    add_place(doc, item, names, after ? after : before);
    yyjson_mut_obj_add_str(doc, item, "status", !before ? "added" : !after ? "removed" : "changed");
    yyjson_mut_obj_add_val(doc, item, "segments", segments);
}

SvSynthResult sv_synth_compare(const SvSynthScan* scan) {
    if (!g_mark) return synth_error("There is no mark to compare with. Call this with action \"mark\" before editing.");
    int32_t matched = 0;
    for (int32_t i = 0; i < scan->unit_count; i++) matched += find_unit(g_mark, scan->units[i].ref) != NULL;
    if (scan->project != g_mark->project || (!matched && g_mark->unit_count)
        || (scan->unit_count && g_mark->unit_count && (scan->length != g_mark->length || scan->rate != g_mark->rate))) {
        return synth_error("The mark belongs to a project that is no longer open. Call this with action \"mark\" again.");
    }
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_val* groups = yyjson_mut_arr(doc);
    int64_t changed_slots = 0;
    for (int32_t i = 0; i < scan->unit_count; i++) {
        const Unit* unit = &scan->units[i];
        add_changed(doc, groups, scan, find_unit(g_mark, unit->ref), unit, scan, &changed_slots);
    }
    for (int32_t i = 0; i < g_mark->unit_count; i++) {
        const Unit* unit = &g_mark->units[i];
        if (!find_unit(scan, unit->ref)) add_changed(doc, groups, g_mark, unit, NULL, g_mark, &changed_slots);
    }
    yyjson_mut_obj_add_bool(doc, root, "changed", yyjson_mut_arr_size(groups) > 0);
    yyjson_mut_obj_add_real(doc, root, "changedSeconds",
                            slot_seconds(scan->unit_count ? scan : g_mark, g_mark->unit_count || scan->unit_count ? changed_slots : 0));
    yyjson_mut_obj_add_val(doc, root, "groups", groups);
    add_not_ready(doc, root, scan);
    return synth_json(doc);
}

SvSynthResult sv_synth_mark(SvSynthScan* scan) {
    sv_synth_scan_free(g_mark);
    g_mark = scan;
    free(scan->samples);
    scan->samples = NULL;
    int32_t sounding = 0;
    int64_t slots = 0;
    for (int32_t i = 0; i < scan->unit_count; i++) {
        sounding += scan->units[i].slot_count > 0;
        slots += scan->units[i].slot_count;
    }
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_bool(doc, root, "marked", true);
    yyjson_mut_obj_add_int(doc, root, "groupsWithSound", sounding);
    yyjson_mut_obj_add_real(doc, root, "soundSeconds", slots ? slot_seconds(scan, slots) : 0);
    add_not_ready(doc, root, scan);
    return synth_json(doc);
}

bool sv_synth_marked(void) {
    return g_mark != NULL;
}

void sv_synth_forget(void) {
    sv_synth_scan_free(g_mark);
    g_mark = NULL;
}
