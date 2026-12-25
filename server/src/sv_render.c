/*
 * Native audio export for Synthesizer V Studio 2 Pro 2.3.1.0, mirroring the Render panel's "Export to Files".
 *
 * - The panel's button handler reaches the render engine as Document -> audio object (+0x2a68) -> engine (+0x1c8),
 *   refuses while the engine is busy, and asks for a folder when the project's render destination is empty.
 * - Its start routine calls the engine's prepare (which builds the output writers from the project's render
 *   settings), sets the engine's "pending" and "busy" flags, stores the synthesizer's rate and sets it to 1.0. The
 *   engine's own time-slice callback then waits for synthesis, writes the files and clears the flags; no panel is
 *   involved, so this module performs the same steps without one. When prepare fails, the routine clears the
 *   engine's writer arrays; this module does the same.
 * - That callback waits while the synthesizer still has jobs: it calls the synthesizer's pending count (which
 *   locks each synthesis unit's critical section in turn) and writes only once the count is zero. This module reads
 *   the same count, so that sv_open_project can wait for the open project's synthesis to finish.
 * - Which files an export writes comes from two project settings that the output listing and prepare read, and
 *   nothing after: the render config's "export mix" flag (project +0xd0 config, +0x50 in it) adds the mix, and each
 *   track's "render enabled" flag adds that track's own file. Prepare builds one writer per file, keyed by track
 *   index (-1 for the mix), from one synthesis pass. A start that names the mix or the tracks sets these flags,
 *   lets the host list and prepare, and puts the project's own values back before returning.
 * - "Abort" sets the engine's abort flag and wakes its bounce thread; progress is the engine source's read
 *   position over its total length, as the panel shows it.
 * - The engine source (engine +0x18) is a juce PositionableAudioSource: +0x20 sets the read position (and seeks
 *   the inner audio-track source), +0x28 returns it (a field, +0x38), +0x30 computes the total length from the
 *   project. Each export block advances the position; the callback finishes the export once the position reaches
 *   the total length, and releasing the source afterwards resets the position to 0. A start with a time range
 *   seeks the source to the range start after prepare, and for that one source object swaps in a copy of its
 *   vtable whose total length returns the range end while the engine is busy (and defers to the host otherwise).
 *   No host code changes. The copy's releaseResources slot, which the engine calls when the export ends or is
 *   aborted, calls the host's own and then puts the original vtable pointer back.
 *
 * Every step is the host's own code, checked byte for byte at the panel's call sites before use.
 */
#include <windows.h>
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

/* Panel call sites whose bytes pin every offset and callee below. */
#define RVA_DOC_PROJECT_SITE      0x00bdcc42u
#define RVA_ENGINE_SITE           0x00bdce70u
#define RVA_START_SITE            0x00bdd72bu
#define RVA_FAIL_SITE             0x00bdd7bfu
#define RVA_ABORT_SITE            0x00bdd667u
#define RVA_PROGRESS_SITE         0x00bd8deeu
#define RVA_SYNTH_WAIT_SITE       0x0099f306u   /* the engine's time-slice callback: busy, pending, count jobs */
#define RVA_OUTPUTS_MIX_SITE      0x0099e46du   /* output listing: synth -> project, test the "export mix" flag */
#define RVA_OUTPUTS_TRACK_SITE    0x0099e5a1u   /* output listing: for each track, test its "render enabled" flag */
#define RVA_PREPARE_HEAD_SITE     0x0099e882u   /* prepare: synth -> project */
#define RVA_PREPARE_MIX_SITE      0x0099e9d6u
#define RVA_PREPARE_TRACK_SITE    0x0099ea2cu
#define RVA_PREPARE_RATE_SITE     0x0099e89du
#define RVA_WRITER_FORMAT_SITE    0x0099ec19u
#define RVA_BLOCK_CHANNELS_SITE   0x0099f4b9u
#define RVA_EXISTING_HEAD         0x0099e710u
#define RVA_EXISTING_TAIL         0x0099e845u

/* Callees, as the sites above call them. */
#define RVA_RENDER_PREPARE        0x0099e870u   /* bool (engine) */
#define RVA_SYNTH_SET_RATE        0x009a5a60u   /* void (synth, double) */
#define RVA_SYNTH_PENDING         0x009a5ad0u   /* int (synth): synthesis jobs not yet done */
#define RVA_RENDER_LIST_EXISTING  0x0099e710u   /* void (engine, StringArray* existing output files) */
#define RVA_RENDER_LIST_OUTPUTS   0x0099e460u   /* void (engine, StringArray* all output files) */
#define RVA_STRING_ARRAY_CLEAR    0x00867b60u   /* void (StringArray*): releases the elements */
#define RVA_WRITER_ARRAY_CLEAR    0x00893b50u   /* void (Array*): releases the writers */
#define RVA_HEAP_FREE             0x010d4d80u   /* void (void*): juce HeapBlock free */
#define RVA_BOUNCE_THREAD_STOP    0x00e7da20u   /* (thread, double ms) */

#define DOCUMENT_FIELD_PROJECT    0x2ae8
#define DOCUMENT_FIELD_AUDIO      0x2a68
#define AUDIO_FIELD_ENGINE        0x01c8
#define PROJECT_FIELD_RENDER_DIR  0x0100
#define PROJECT_FIELD_RENDER_NAME 0x0108      /* juce::String; the .svp loader and writer keep it next to the folder */
#define ENGINE_FIELD_SYNTH        0x0010
#define ENGINE_FIELD_SOURCE       0x0018
#define ENGINE_FIELD_SAVED_RATE   0x2e418
#define ENGINE_FIELD_THREAD       0x2e428
#define ENGINE_FIELD_BUSY         0x2e4d0
#define ENGINE_FIELD_PENDING      0x2e4d1
#define ENGINE_FIELD_ABORT        0x2e4d2
#define ENGINE_FIELD_WRITERS      0x2e4e8      /* {data, int allocated, int used} */
#define ENGINE_FIELD_BUFFERS      0x2e4f8
#define ENGINE_FIELD_END          0x2e508
#define SYNTH_FIELD_RATE          0x01f8
#define SYNTH_FIELD_PROJECT       0x01d8      /* the project the output listing and prepare read */
#define PROJECT_FIELD_TRACK_ARRAY 0x00c0
#define PROJECT_FIELD_TRACK_COUNT 0x00cc
#define PROJECT_FIELD_CHANNELS    0x0110      /* int: channels per stream, before any separate aspiration */
#define PROJECT_FIELD_BIT_DEPTH   0x0118
#define PROJECT_FIELD_SAMPLE_RATE 0x011c
#define PROJECT_FIELD_EXPORT_MIX  0x0120      /* bool: render config (+0xd0) exportMixDown */
#define TRACK_FIELD_RENDER        0x0048      /* bool: the track's renderEnabled */
#define SOURCE_SLOT_POSITION      0x28
#define SOURCE_SLOT_LENGTH        0x30
#define START_RATE                1.0           /* movsd xmm1, [1.0] in the start site */
#define ABORT_WAIT_MS             200.0         /* movsd xmm1, [200.0] in the abort site */
#define PATH_MAX_UTF8             32768
#define RVA_SOURCE_VTABLE         0x014d8db8u   /* engine source vtable, stored by the engine constructor at 0x99e13c */
#define RVA_SOURCE_SET_POSITION   0x0099cb10u   /* void (source, int64 sample) */
#define RVA_SOURCE_GET_POSITION   0x0099ace0u   /* int64 (source): [source+0x38] */
#define RVA_SOURCE_TOTAL_LENGTH   0x0099cb90u   /* int64 (source): blocks of project content * block size */
#define RVA_SOURCE_VTABLE_SITE    0x0099e13cu   /* lea rax, [vtable] in the engine constructor */
#define RVA_SOURCE_RELEASE        0x0099cc80u   /* void (source): releaseResources, called when an export ends */
#define SOURCE_SLOT_RELEASE       0x10
#define SOURCE_VTABLE_SLOTS       13            /* slots before the next vtable's type information */
#define SOURCE_SLOT_SET_POSITION  0x20
#define SOURCE_FIELD_RATE         0x14          /* int: the source's sample rate (synthesizer +0x1a8) */

static const uint8_t BYTES_DOC_PROJECT_SITE[] = {
    0x48,0x8b,0x81,0x30,0xfb,0xff,0xff,0x48,0x8b,0xb8,0xe8,0x2a,0x00,0x00,
};
static const uint8_t BYTES_ENGINE_SITE[] = {
    0x49,0x8b,0x85,0x30,0xfb,0xff,0xff,0x48,0x8b,0x98,0x68,0x2a,0x00,0x00,0x48,0x89,
    0x5c,0x24,0x78,0x48,0x8b,0x8b,0xc8,0x01,0x00,0x00,0x0f,0xb6,0x81,0xd0,0xe4,0x02,
    0x00,0x84,0xc0,0x0f,0x85,0xce,0x07,0x00,0x00,0x48,0x8b,0x87,0x00,0x01,0x00,0x00,
    0x80,0x38,0x00,
};
static const uint8_t BYTES_START_SITE[] = {
    0x48,0x8b,0x47,0x08,0x48,0x8b,0x98,0xc8,0x01,0x00,0x00,0x0f,0xb6,0x83,0xd0,0xe4,
    0x02,0x00,0x84,0xc0,0x0f,0x85,0xd3,0x00,0x00,0x00,0x48,0x8b,0xcb,0xe8,0x23,0x11,
    0xdc,0xff,0x84,0xc0,0x74,0x6e,0xb9,0x01,0x00,0x00,0x00,0x8b,0xc1,0x86,0x83,0xd1,
    0xe4,0x02,0x00,0x86,0x8b,0xd0,0xe4,0x02,0x00,0x48,0x8b,0x4b,0x10,0x48,0x8b,0x81,
    0xf8,0x01,0x00,0x00,0x48,0x89,0x83,0x18,0xe4,0x02,0x00,0xf2,0x0f,0x10,0x0d,0x1a,
    0xe5,0x94,0x00,0xe8,0xdd,0x82,0xdc,0xff,
};
static const uint8_t BYTES_FAIL_SITE[] = {
    0x44,0x89,0xb3,0x04,0xe5,0x02,0x00,0x83,0xbb,0x00,0xe5,0x02,0x00,0x00,0x74,0x13,
    0x48,0x8b,0x8b,0xf8,0xe4,0x02,0x00,0xe8,0xa5,0x75,0x4f,0x00,0x4c,0x89,0xb3,0xf8,
    0xe4,0x02,0x00,0x44,0x89,0xb3,0x00,0xe5,0x02,0x00,0x48,0x8d,0x8b,0xe8,0xe4,0x02,
    0x00,0xe8,0x5b,0x63,0xcb,0xff,0x83,0xbb,0xf0,0xe4,0x02,0x00,0x00,0x74,0x13,0x48,
    0x8b,0x8b,0xe8,0xe4,0x02,0x00,0xe8,0x76,0x75,0x4f,0x00,0x4c,0x89,0xb3,0xe8,0xe4,
    0x02,0x00,0x44,0x89,0xb3,0xf0,0xe4,0x02,0x00,
};
static const uint8_t BYTES_ABORT_SITE[] = {
    0x0f,0xb6,0x81,0xd0,0xe4,0x02,0x00,0x84,0xc0,0x74,0x21,0x41,0xbc,0x01,0x00,0x00,
    0x00,0x44,0x86,0xa1,0xd2,0xe4,0x02,0x00,0x48,0x81,0xc1,0x28,0xe4,0x02,0x00,0xf2,
    0x0f,0x10,0x0d,0x82,0xea,0x94,0x00,0xe8,0x8d,0x03,0x2a,0x00,
};
static const uint8_t BYTES_PROGRESS_SITE[] = {
    0x0f,0xb6,0x83,0xd0,0xe4,0x02,0x00,0x84,0xc0,0x74,0x3a,0x0f,0xb6,0x83,0xd1,0xe4,
    0x02,0x00,0x84,0xc0,0x75,0x2f,0x48,0x8b,0x43,0x18,0x48,0x8d,0x4b,0x18,0xff,0x50,
    0x28,0x0f,0x57,0xf6,0xf2,0x48,0x0f,0x2a,0xf0,0x48,0x8b,0x43,0x18,0x48,0x8d,0x4b,
    0x18,0xff,0x50,0x30,0x0f,0x57,0xc9,0xf2,0x48,0x0f,0x2a,0xc8,
};
static const uint8_t BYTES_SYNTH_WAIT_SITE[] = {
    0x0f,0xb6,0x81,0xd0,0xe4,0x02,0x00,0x84,0xc0,0x74,0xc5,0x0f,0xb6,0x81,0xd1,0xe4,
    0x02,0x00,0x45,0x33,0xed,0x84,0xc0,0x74,0x17,0x48,0x8b,0x49,0x10,0xe8,0xa8,0x67,
    0x00,0x00,0x85,0xc0,0x7f,0xaa,
};
static const uint8_t BYTES_OUTPUTS_MIX_SITE[] = {
    0x48,0x8b,0x41,0x10,0x4c,0x8d,0x25,0x68,0x50,0xe0,0x00,0x48,0x8b,0xda,0x4c,0x8d,0x2d,0x4e,0x50,0xe0,
    0x00,0x48,0x8b,0xe9,0x48,0x8b,0xb0,0xd8,0x01,0x00,0x00,0x80,0xbe,0x20,0x01,0x00,0x00,0x00,
};
static const uint8_t BYTES_OUTPUTS_TRACK_SITE[] = {
    0x39,0xbe,0xcc,0x00,0x00,0x00,0x0f,0x8e,0x55,0x01,0x00,0x00,0x4c,0x89,0x74,0x24,0x68,0x45,0x33,0xf6,
    0x3b,0xbe,0xcc,0x00,0x00,0x00,0x4c,0x89,0x7c,0x24,0x20,0x73,0x0d,0x48,0x8b,0x86,0xc0,0x00,0x00,0x00,
    0x49,0x8b,0x0c,0x06,0xeb,0x02,0x33,0xc9,0x80,0x79,0x48,0x00,0x0f,0x84,0x0b,0x01,
};
static const uint8_t BYTES_PREPARE_HEAD_SITE[] = {
    0x48,0x8b,0xf9,0x48,0x8b,0x41,0x10,0x48,0x8b,0xb0,0xd8,0x01,0x00,0x00,
};
static const uint8_t BYTES_PREPARE_MIX_SITE[] = {
    0x80,0xbe,0x20,0x01,0x00,0x00,0x00,0x74,0x4b,
};
static const uint8_t BYTES_PREPARE_TRACK_SITE[] = {
    0x39,0x9e,0xcc,0x00,0x00,0x00,0x7e,0x6b,0x45,0x33,0xf6,0x3b,0x9e,0xcc,0x00,0x00,0x00,0x73,0x0d,0x48,
    0x8b,0x86,0xc0,0x00,0x00,0x00,0x49,0x8b,0x0c,0x06,0xeb,0x02,0x33,0xc9,0x80,0x79,0x48,0x00,0x74,0x3d,
};
static const uint8_t BYTES_PREPARE_RATE_SITE[] = {
    0x8b,0x86,0x1c,0x01,0x00,0x00,0x89,0x81,0x24,0xe4,0x02,0x00,
};
static const uint8_t BYTES_WRITER_FORMAT_SITE[] = {
    0x41,0x8b,0x96,0x18,0x01,0x00,0x00,0x48,0x8b,0x47,0x10,0x48,0x8b,0x88,0xd8,0x01,0x00,0x00,
    0x8b,0x81,0x14,0x01,0x00,0x00,0x83,0xf8,0x01,0x74,0x0b,0x83,0xf8,0x03,0x41,0xb9,0x01,0x00,
    0x00,0x00,0x75,0x06,0x41,0xb9,0x02,0x00,0x00,0x00,0x44,0x0f,0xaf,0x89,0x10,0x01,0x00,0x00,
    0x66,0x41,0x0f,0x6e,0x96,0x1c,0x01,0x00,0x00,
};
static const uint8_t BYTES_BLOCK_CHANNELS_SITE[] = {
    0x49,0x8b,0x46,0x10,0x48,0x8b,0x88,0xd8,0x01,0x00,0x00,0x44,0x8b,0x99,0x10,0x01,0x00,0x00,
};
static const uint8_t BYTES_EXISTING_HEAD[] = {
    0x48,0x89,0x5c,0x24,0x08,0x55,0x56,0x57,0x41,0x56,0x41,0x57,0x48,0x83,0xec,0x40,
    0x4c,0x8b,0xf2,0x33,0xc0,0x48,0x89,0x44,0x24,0x28,0x48,0x89,0x44,0x24,0x30,0x48,
    0x8d,0x54,0x24,0x28,0xe8,0x27,0xfd,0xff,0xff,
};
static const uint8_t BYTES_SOURCE_SET_POSITION[] = {
    0x48,0x89,0x5c,0x24,0x10,0x56,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9,0x48,0x8b,0xf2,
    0x48,0x81,0xc1,0xc8,0x70,0x01,0x00,0x48,0x8b,0x01,0xff,0x50,0x20,0x48,0x3b,0x73,
    0x38,0x74,0x49,
};
static const uint8_t BYTES_SOURCE_GET_POSITION[] = { 0x48,0x8b,0x41,0x38,0xc3 };
static const uint8_t BYTES_SOURCE_RELEASE[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x20,0x48,
    0x8b,0xb9,0xe8,0xe3,0x02,0x00,0x33,0xf6,0x48,0x89,0x71,0x38,0x48,0x8b,0xd9,0x89,
    0x71,0x40,0x48,
};
static const uint8_t BYTES_SOURCE_TOTAL_LENGTH[] = {
    0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9,0x48,0x83,0xc1,0x08,0xe8,0x5e,0xe1,
    0xff,0xff,0x48,0x63,0xd0,0x48,0x63,0x43,0x10,0x48,0x0f,0xaf,0xc2,0x48,0x83,0xc4,
    0x20,0x5b,0xc3,
};
static const uint8_t BYTES_SOURCE_VTABLE_SITE[] = { 0x48,0x8d,0x05,0x75,0xac,0xb3,0x00 };
static const uint8_t BYTES_EXISTING_TAIL[] = {
    0x48,0x8d,0x4c,0x24,0x28,0xe8,0x11,0x93,0xec,0xff,0x48,0x8b,0x4c,0x24,0x28,0x48,
    0x8b,0x5c,0x24,0x70,0x48,0x83,0xc4,0x40,0x41,0x5f,0x41,0x5e,0x5f,0x5e,0x5d,0xe9,
    0x17,0x65,0x73,0x00,
};

typedef struct {
    const char** data;
    int32_t allocated;
    int32_t used;
} HostStringArray;

typedef bool (*PrepareFn)(void* engine);
typedef void (*SetRateFn)(void* synth, double rate);
typedef void (*ListFilesFn)(void* engine, HostStringArray* out);
typedef void (*ArrayClearFn)(void* array);
typedef void (*HeapFreeFn)(void* block);
typedef void (*ThreadStopFn)(void* thread, double milliseconds);
typedef int64_t (*SourceIntFn)(void* source);
typedef int (*SynthPendingFn)(void* synth);
typedef void (*SourceSeekFn)(void* source, int64_t position);
typedef void (*SourceVoidFn)(void* source);

/* The time range of the latest export started here. The swapped vtable reads source and end from any thread. */
static struct {
    void* volatile source;         /* the engine source whose vtable is swapped, or NULL */
    void** original;               /* its own vtable */
    volatile int64_t end;          /* range end in source samples */
    int64_t start;
    int rate;
    void* vtable[1 + SOURCE_VTABLE_SLOTS];   /* type information, then the slots */
} g_range;

/* The latest export started here, for sv_render_status. Touched on the UI thread only. */
static struct {
    bool started;
    bool aborted;
    FILETIME at;
    char** files;
    int count;
} g_last;

static SvRenderResult render_error(const char* message) {
    SvRenderResult r = { _strdup(message), false };
    return r;
}

static SvRenderResult render_json(yyjson_mut_doc* out) {
    SvRenderResult r = { yyjson_mut_write(out, 0, NULL), true };
    yyjson_mut_doc_free(out);
    if (!r.text) return render_error("Out of memory.");
    return r;
}

static bool site_matches(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* addr = (const void*)(sv_host_base() + rva);
    return sv_host_readable(addr, size) && memcmp(addr, expected, size) == 0;
}

static const char* verify_render_host(void) {
    const char* problem = sv_host_verify();
    if (problem) return problem;
    static const char* render_problem;
    static bool done;
    if (done) return render_problem;
    if (!site_matches(RVA_DOC_PROJECT_SITE, BYTES_DOC_PROJECT_SITE, sizeof(BYTES_DOC_PROJECT_SITE))
        || !site_matches(RVA_ENGINE_SITE, BYTES_ENGINE_SITE, sizeof(BYTES_ENGINE_SITE))
        || !site_matches(RVA_START_SITE, BYTES_START_SITE, sizeof(BYTES_START_SITE))
        || !site_matches(RVA_FAIL_SITE, BYTES_FAIL_SITE, sizeof(BYTES_FAIL_SITE))
        || !site_matches(RVA_ABORT_SITE, BYTES_ABORT_SITE, sizeof(BYTES_ABORT_SITE))
        || !site_matches(RVA_PROGRESS_SITE, BYTES_PROGRESS_SITE, sizeof(BYTES_PROGRESS_SITE))
        || !site_matches(RVA_SYNTH_WAIT_SITE, BYTES_SYNTH_WAIT_SITE, sizeof(BYTES_SYNTH_WAIT_SITE))
        || !site_matches(RVA_OUTPUTS_MIX_SITE, BYTES_OUTPUTS_MIX_SITE, sizeof(BYTES_OUTPUTS_MIX_SITE))
        || !site_matches(RVA_OUTPUTS_TRACK_SITE, BYTES_OUTPUTS_TRACK_SITE, sizeof(BYTES_OUTPUTS_TRACK_SITE))
        || !site_matches(RVA_PREPARE_HEAD_SITE, BYTES_PREPARE_HEAD_SITE, sizeof(BYTES_PREPARE_HEAD_SITE))
        || !site_matches(RVA_PREPARE_MIX_SITE, BYTES_PREPARE_MIX_SITE, sizeof(BYTES_PREPARE_MIX_SITE))
        || !site_matches(RVA_PREPARE_TRACK_SITE, BYTES_PREPARE_TRACK_SITE, sizeof(BYTES_PREPARE_TRACK_SITE))
        || !site_matches(RVA_PREPARE_RATE_SITE, BYTES_PREPARE_RATE_SITE, sizeof(BYTES_PREPARE_RATE_SITE))
        || !site_matches(RVA_WRITER_FORMAT_SITE, BYTES_WRITER_FORMAT_SITE, sizeof(BYTES_WRITER_FORMAT_SITE))
        || !site_matches(RVA_BLOCK_CHANNELS_SITE, BYTES_BLOCK_CHANNELS_SITE, sizeof(BYTES_BLOCK_CHANNELS_SITE))
        || !site_matches(RVA_EXISTING_HEAD, BYTES_EXISTING_HEAD, sizeof(BYTES_EXISTING_HEAD))
        || !site_matches(RVA_EXISTING_TAIL, BYTES_EXISTING_TAIL, sizeof(BYTES_EXISTING_TAIL))
        || !site_matches(RVA_SOURCE_SET_POSITION, BYTES_SOURCE_SET_POSITION, sizeof(BYTES_SOURCE_SET_POSITION))
        || !site_matches(RVA_SOURCE_GET_POSITION, BYTES_SOURCE_GET_POSITION, sizeof(BYTES_SOURCE_GET_POSITION))
        || !site_matches(RVA_SOURCE_TOTAL_LENGTH, BYTES_SOURCE_TOTAL_LENGTH, sizeof(BYTES_SOURCE_TOTAL_LENGTH))
        || !site_matches(RVA_SOURCE_RELEASE, BYTES_SOURCE_RELEASE, sizeof(BYTES_SOURCE_RELEASE))
        || !site_matches(RVA_SOURCE_VTABLE_SITE, BYTES_SOURCE_VTABLE_SITE, sizeof(BYTES_SOURCE_VTABLE_SITE))) {
        render_problem = "Host code at a render export location does not match verified 2.3.1.0 bytes.";
    }
    done = true;
    return render_problem;
}

static void* host_fn(uint32_t rva) {
    return (void*)(sv_host_base() + rva);
}

/* The render engine of the open project window, or NULL. *project_out gets the open project. */
static uint8_t* render_engine(uint8_t** project_out) {
    uint8_t* doc = (uint8_t*)sv_host_document();
    if (!doc || !sv_host_readable(doc, DOCUMENT_FIELD_PROJECT + sizeof(void*))) return NULL;
    uint8_t* audio = *(uint8_t**)(doc + DOCUMENT_FIELD_AUDIO);
    if (!audio || !sv_host_readable(audio, AUDIO_FIELD_ENGINE + sizeof(void*))) return NULL;
    uint8_t* engine = *(uint8_t**)(audio + AUDIO_FIELD_ENGINE);
    if (!engine || !sv_host_readable(engine, ENGINE_FIELD_END)) return NULL;
    if (project_out) *project_out = *(uint8_t**)(doc + DOCUMENT_FIELD_PROJECT);
    return engine;
}

static bool engine_flag(const uint8_t* engine, size_t field) {
    return *(volatile const uint8_t*)(engine + field) != 0;
}

static void set_engine_flag(uint8_t* engine, size_t field) {
    __atomic_store_n((volatile uint8_t*)(engine + field), (uint8_t)1, __ATOMIC_SEQ_CST);   /* the host uses xchg */
}

/* The swapped total length: the range end while this engine exports, the host's own length otherwise. */
static int64_t range_total_length(void* source) {
    if (source == g_range.source && engine_flag((const uint8_t*)source - ENGINE_FIELD_SOURCE, ENGINE_FIELD_BUSY)) {
        return g_range.end;
    }
    return ((SourceIntFn)host_fn(RVA_SOURCE_TOTAL_LENGTH))(source);
}

/* Puts the source's own vtable back once its engine is idle (or always, with force). UI thread. */
/* The swapped releaseResources slot: the engine calls it on the source when an export ends (finished or aborted).
   Putting the original vtable back here means a later export started from the host's own Render panel, before any
   other sv_render call, is not cut to this range. range_release then only forgets the range. */
static void range_release_resources(void* source) {
    ((SourceVoidFn)host_fn(RVA_SOURCE_RELEASE))(source);
    if (source == g_range.source && *(void***)source == &g_range.vtable[1]) *(void***)source = g_range.original;
}

static void range_release(bool force) {
    uint8_t* source = g_range.source;
    if (!source) return;
    if (!force && engine_flag(source - ENGINE_FIELD_SOURCE, ENGINE_FIELD_BUSY)) return;
    if (sv_host_readable(source, sizeof(void*)) && *(void***)source == &g_range.vtable[1]) {
        *(void***)source = g_range.original;
    }
    g_range.source = NULL;
}

/* Seeks the engine source to start and makes its total length end (both in seconds). After prepare, before the
   busy flag. Returns NULL or a message; *start_out and *end_out get the seconds actually used. */
static const char* range_apply(uint8_t* engine, double start, double end, double* start_out, double* end_out) {
    uint8_t* source = engine + ENGINE_FIELD_SOURCE;
    void** vtable = sv_host_readable(source, SOURCE_FIELD_RATE + sizeof(int)) ? *(void***)source : NULL;
    if (vtable != (void**)host_fn(RVA_SOURCE_VTABLE) || !sv_host_readable(vtable - 1, sizeof(g_range.vtable))
        || vtable[SOURCE_SLOT_SET_POSITION / sizeof(void*)] != host_fn(RVA_SOURCE_SET_POSITION)
        || vtable[SOURCE_SLOT_POSITION / sizeof(void*)] != host_fn(RVA_SOURCE_GET_POSITION)
        || vtable[SOURCE_SLOT_LENGTH / sizeof(void*)] != host_fn(RVA_SOURCE_TOTAL_LENGTH)
        || vtable[SOURCE_SLOT_RELEASE / sizeof(void*)] != host_fn(RVA_SOURCE_RELEASE)) {
        return "Could not read the host's render source, so a time range is not available.";
    }
    int rate = *(const int*)(source + SOURCE_FIELD_RATE);
    if (rate < 8000 || rate > 768000) return "Could not read the host's render sample rate.";
    int64_t length = ((SourceIntFn)host_fn(RVA_SOURCE_TOTAL_LENGTH))(source);
    int64_t first = (int64_t)(start * rate + 0.5);
    int64_t last = (int64_t)(end * rate + 0.5);
    if (last > length) last = length;
    if (first >= last) {
        return "The time range starts at or after the end of the project's content; nothing would be exported.";
    }
    memcpy(g_range.vtable, vtable - 1, sizeof(g_range.vtable));
    g_range.vtable[1 + SOURCE_SLOT_LENGTH / sizeof(void*)] = (void*)range_total_length;
    g_range.vtable[1 + SOURCE_SLOT_RELEASE / sizeof(void*)] = (void*)range_release_resources;
    g_range.original = vtable;
    g_range.start = first;
    g_range.end = last;
    g_range.rate = rate;
    ((SourceSeekFn)host_fn(RVA_SOURCE_SET_POSITION))(source, first);
    g_range.source = source;
    *(void***)source = &g_range.vtable[1];
    *start_out = (double)first / rate;
    *end_out = (double)last / rate;
    return NULL;
}

static char* host_text_copy(const char* text) {
    if (!text) return NULL;
    size_t n = 0;
    while (n < PATH_MAX_UTF8 && sv_host_readable(text + n, 1) && text[n]) n++;
    if (n == PATH_MAX_UTF8 || !sv_host_readable(text + n, 1)) return NULL;
    char* copy = malloc(n + 1);
    if (copy) memcpy(copy, text, n + 1);
    return copy;
}

static void free_strings(char** items, int count) {
    for (int i = 0; i < count; i++) free(items[i]);
    free(items);
}

/* Run a host file lister and copy its result; false when the result cannot be read. */
static bool list_files(uint8_t* engine, uint32_t lister, char*** items, int* count) {
    HostStringArray array = { NULL, 0, 0 };
    ((ListFilesFn)host_fn(lister))(engine, &array);
    bool ok = array.used >= 0 && (array.used == 0 || sv_host_readable(array.data, sizeof(char*) * (size_t)array.used));
    *items = ok ? calloc((size_t)array.used + 1, sizeof(char*)) : NULL;
    *count = 0;
    if (*items) {
        for (int i = 0; i < array.used; i++) {
            (*items)[i] = host_text_copy(array.data[i]);
            if (!(*items)[i]) {
                ok = false;
                break;
            }
            (*count)++;
        }
    }
    ((ArrayClearFn)host_fn(RVA_STRING_ARRAY_CLEAR))(&array);
    ((HeapFreeFn)host_fn(RVA_HEAP_FREE))(array.data);
    if (!ok || !*items) {
        if (*items) free_strings(*items, *count);
        *items = NULL;
        *count = 0;
        return false;
    }
    return true;
}

/* The start routine's cleanup after prepare fails. */
static void clear_writers(uint8_t* engine) {
    HeapFreeFn heap_free = (HeapFreeFn)host_fn(RVA_HEAP_FREE);
    int32_t* buffers_meta = (int32_t*)(engine + ENGINE_FIELD_BUFFERS + 8);
    void** buffers = (void**)(engine + ENGINE_FIELD_BUFFERS);
    buffers_meta[1] = 0;
    if (buffers_meta[0]) {
        heap_free(*buffers);
        *buffers = NULL;
    }
    buffers_meta[0] = 0;
    ((ArrayClearFn)host_fn(RVA_WRITER_ARRAY_CLEAR))(engine + ENGINE_FIELD_WRITERS);
    int32_t* writers_meta = (int32_t*)(engine + ENGINE_FIELD_WRITERS + 8);
    void** writers = (void**)(engine + ENGINE_FIELD_WRITERS);
    if (writers_meta[0]) {
        heap_free(*writers);
        *writers = NULL;
    }
    writers_meta[0] = 0;
}

static yyjson_mut_val* string_list(yyjson_mut_doc* out, char** items, int count) {
    yyjson_mut_val* list = yyjson_mut_arr(out);
    for (int i = 0; i < count; i++) yyjson_mut_arr_add_strcpy(out, list, items[i]);
    return list;
}

/* Replace one of the project's render settings (a juce::String field) with a copy of text. */
static bool set_project_string(uint8_t* project, size_t field, const char* text) {
    const char* assigned = sv_host_string_from_utf8(text);
    if (!assigned || assigned == sv_host_empty_string()) return false;
    const char* previous = InterlockedExchangePointer((void* volatile*)(project + field), (void*)assigned);
    sv_host_string_release(previous);
    return true;
}

/* Store a new export folder and/or file name in the project, as typing them into the Render panel does (they are
   saved with the project). The folder must be an existing absolute folder. NULL keeps a setting. */
static const char* set_render_output(uint8_t* project, const char* folder, const char* name) {
    if (!sv_host_readable(project + PROJECT_FIELD_RENDER_DIR,
                          PROJECT_FIELD_RENDER_NAME + sizeof(char*) - PROJECT_FIELD_RENDER_DIR)) {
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
        if (!set_project_string(project, PROJECT_FIELD_RENDER_DIR, folder)) return "Could not set the export folder.";
    }
    if (name && !set_project_string(project, PROJECT_FIELD_RENDER_NAME, name)) return "Could not set the file name.";
    return NULL;
}

static void* engine_synth(const uint8_t* engine);

static uint8_t* render_project(const uint8_t* engine) {
    uint8_t* synth = engine_synth(engine);
    return synth && sv_host_readable(synth + SYNTH_FIELD_PROJECT, sizeof(void*))
           ? *(uint8_t**)(synth + SYNTH_FIELD_PROJECT) : NULL;
}

/* The writer fixes rate and depth during prepare. The bounce thread also reads the project's channel
   count for the buffer layout of every block. Restore it on the UI thread even if the client disconnects. */
static struct {
    UINT_PTR timer;
    uint8_t* engine;
    uint8_t* project;
    int original;
    int temporary;
} g_channels;

bool sv_render_channels_overridden(void) {
    return g_channels.timer != 0;
}

static void restore_channels_if_idle(void) {
    if (!g_channels.timer || verify_render_host()) return;
    uint8_t* project = NULL;
    uint8_t* engine = render_engine(&project);
    if (!engine) return;
    if (engine == g_channels.engine && project == g_channels.project) {
        if (engine_flag(engine, ENGINE_FIELD_BUSY)) return;
        if (!sv_host_readable(project + PROJECT_FIELD_CHANNELS, sizeof(int))) return;
        int* channels = (int*)(project + PROJECT_FIELD_CHANNELS);
        if (*channels == g_channels.temporary) *channels = g_channels.original;
    }
    KillTimer(NULL, g_channels.timer);
    g_channels.timer = 0;
}

static void CALLBACK on_channel_timer(HWND window, UINT message, UINT_PTR id, DWORD time) {
    (void)window;
    (void)message;
    (void)time;
    if (id == g_channels.timer) restore_channels_if_idle();
}

static const char* prepare_export(uint8_t* engine, uint8_t* project, SvRenderFormat format) {
    if (project != render_project(engine) || !sv_host_readable(project, PROJECT_FIELD_SAMPLE_RATE + sizeof(int))) {
        return "Could not verify the active project's export settings.";
    }
    int* channels = (int*)(project + PROJECT_FIELD_CHANNELS);
    int* rate = (int*)(project + PROJECT_FIELD_SAMPLE_RATE);
    int* depth = (int*)(project + PROJECT_FIELD_BIT_DEPTH);
    int saved_rate = *rate, saved_depth = *depth;
    if (format.channels && format.channels != *channels) {
        g_channels.timer = SetTimer(NULL, 0, 50, on_channel_timer);
        if (!g_channels.timer) return "Could not schedule restoration of the project's channel count.";
        g_channels.engine = engine;
        g_channels.project = project;
        g_channels.original = *channels;
        g_channels.temporary = format.channels;
        *channels = format.channels;
    }
    if (format.sample_rate) *rate = format.sample_rate;
    if (format.bit_depth) *depth = format.bit_depth;
    bool prepared = ((PrepareFn)host_fn(RVA_RENDER_PREPARE))(engine);
    if (format.sample_rate) *rate = saved_rate;
    if (format.bit_depth) *depth = saved_depth;
    if (prepared) return NULL;
    clear_writers(engine);
    return "The host could not start the export; check the destination folder and file name in the Render panel.";
}

static SvRenderResult start_checked(uint8_t* engine, uint8_t* project, bool overwrite, const char* folder_setting,
                                    const char* name_setting, const double* range, SvRenderFormat format) {
    if (engine_flag(engine, ENGINE_FIELD_BUSY)) {
        return render_error("The host is already exporting; check it with action \"status\" or stop it with \"abort\".");
    }
    if (folder_setting || name_setting) {
        const char* bad = project ? set_render_output(project, folder_setting, name_setting)
                                  : "Could not read the project's render settings.";
        if (bad) return render_error(bad);
    }
    const char* folder = project && sv_host_readable(project + PROJECT_FIELD_RENDER_DIR, sizeof(char*))
                         ? *(const char* const*)(project + PROJECT_FIELD_RENDER_DIR) : NULL;
    if (!folder || !sv_host_readable(folder, 1)) return render_error("Could not read the project's render settings.");
    if (!folder[0]) {
        return render_error("The project has no export folder. Set the destination in the host's Render panel "
                            "(it is saved with the project), then start again.");
    }

    char** files;
    int count;
    if (!list_files(engine, RVA_RENDER_LIST_OUTPUTS, &files, &count)) {
        return render_error("Could not read the planned output files from the host.");
    }
    if (count == 0) {
        free_strings(files, count);
        return render_error("The render settings produce no files; check the Render panel (for example which "
                            "tracks are exported).");
    }
    for (int i = 0; i < count; i++) {
        for (int j = i + 1; j < count; j++) {
            if (_stricmp(files[i], files[j]) == 0) {
                free_strings(files, count);
                return render_error("Two exported tracks have the same name, so their files would collide; rename "
                                    "one of them (the host refuses this too).");
            }
        }
    }
    char** existing;
    int existing_count;
    if (!list_files(engine, RVA_RENDER_LIST_EXISTING, &existing, &existing_count)) {
        free_strings(files, count);
        return render_error("Could not check the host for existing output files.");
    }
    if (existing_count > 0 && !overwrite) {
        size_t size = 128;
        for (int i = 0; i < existing_count; i++) size += strlen(existing[i]) + 4;
        char* message = malloc(size);
        if (message) {
            strcpy(message, "Output files already exist; pass overwrite=true to replace them:");
            for (int i = 0; i < existing_count; i++) {
                strcat(message, i ? ", " : " ");
                strcat(message, existing[i]);
            }
        }
        free_strings(files, count);
        free_strings(existing, existing_count);
        if (!message) return render_error("Out of memory.");
        SvRenderResult r = { message, false };
        return r;
    }

    const char* prepare_error = prepare_export(engine, project, format);
    if (prepare_error) {
        free_strings(files, count);
        free_strings(existing, existing_count);
        return render_error(prepare_error);
    }
    double range_used[2] = { 0, 0 };
    if (range) {
        const char* bad = range_apply(engine, range[0], range[1], &range_used[0], &range_used[1]);
        if (bad) {
            clear_writers(engine);
            free_strings(files, count);
            free_strings(existing, existing_count);
            return render_error(bad);
        }
    }
    set_engine_flag(engine, ENGINE_FIELD_PENDING);
    set_engine_flag(engine, ENGINE_FIELD_BUSY);
    uint8_t* synth = *(uint8_t**)(engine + ENGINE_FIELD_SYNTH);
    *(uint64_t*)(engine + ENGINE_FIELD_SAVED_RATE) = *(const uint64_t*)(synth + SYNTH_FIELD_RATE);
    ((SetRateFn)host_fn(RVA_SYNTH_SET_RATE))(synth, START_RATE);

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
    if (range) {
        yyjson_mut_val* used = yyjson_mut_obj(out);
        yyjson_mut_obj_add_real(out, used, "start", range_used[0]);
        yyjson_mut_obj_add_real(out, used, "end", range_used[1]);
        yyjson_mut_obj_add_val(out, root, "range", used);
    }
    free_strings(existing, existing_count);
    return render_json(out);
}

/* The project's own "export mix" and per-track "render enabled" flags, saved while one start overrides them. */
typedef struct {
    uint8_t* project;
    uint8_t** tracks;
    int32_t count;
    uint8_t mix;
    uint8_t* enabled;   /* malloc'd, one per track */
} RenderSelection;

static void restore_selection(RenderSelection* saved) {
    if (!saved->project) return;
    saved->project[PROJECT_FIELD_EXPORT_MIX] = saved->mix;
    for (int32_t i = 0; i < saved->count; i++) saved->tracks[i][TRACK_FIELD_RENDER] = saved->enabled[i];
    free(saved->enabled);
    saved->project = NULL;
}

/* Sets the flags the output listing and prepare read: mixdown (-1 keeps the project's) and, when track_count >= 0,
   render enabled on exactly the named tracks. Returns an error message, or NULL with *saved holding the old values. */
static const char* apply_selection(uint8_t* engine, int mixdown, const char* const* names, int track_count,
                                   RenderSelection* saved, char* message, size_t message_size) {
    memset(saved, 0, sizeof(*saved));
    if (mixdown < 0 && track_count < 0) return NULL;
    uint8_t* project = render_project(engine);
    if (!project || !sv_host_readable(project, PROJECT_FIELD_EXPORT_MIX + 1)) return "Could not read the project's render settings.";
    int32_t count = *(const int32_t*)(project + PROJECT_FIELD_TRACK_COUNT);
    uint8_t** tracks = *(uint8_t***)(project + PROJECT_FIELD_TRACK_ARRAY);
    if (count < 0 || count > 4096 || (count > 0 && (!tracks || !sv_host_readable(tracks, (size_t)count * sizeof(void*))))) {
        return "Could not read the project's tracks.";
    }
    for (int32_t i = 0; i < count; i++) {
        if (!tracks[i] || !sv_host_readable(tracks[i], TRACK_FIELD_RENDER + 1)) return "Could not read the project's tracks.";
    }
    uint8_t* selected = calloc((size_t)count + 1, 1);
    uint8_t* enabled = malloc((size_t)count + 1);
    if (!selected || !enabled) {
        free(selected);
        free(enabled);
        return "Out of memory.";
    }
    for (int i = 0; i < track_count; i++) {
        int index = sv_voice_track_index(names[i]);
        if (index <= 0 || index > count) {
            free(selected);
            free(enabled);
            snprintf(message, message_size, index == -2 ? "Several tracks are named \"%.200s\"; rename one first."
                     : index == 0 ? "No track is named \"%.200s\"." : "Could not read the track names (\"%.200s\").", names[i]);
            return message;
        }
        selected[index - 1] = 1;
    }
    for (int32_t i = 0; i < count; i++) enabled[i] = tracks[i][TRACK_FIELD_RENDER];
    *saved = (RenderSelection){ project, tracks, count, project[PROJECT_FIELD_EXPORT_MIX], enabled };
    if (mixdown >= 0) project[PROJECT_FIELD_EXPORT_MIX] = mixdown ? 1 : 0;
    if (track_count >= 0) {
        for (int32_t i = 0; i < count; i++) tracks[i][TRACK_FIELD_RENDER] = selected[i];
    }
    free(selected);
    return NULL;
}

SvRenderResult sv_render_start(bool overwrite, const char* folder, const char* name, int mixdown,
                               const char* const* tracks, int track_count, const double* range,
                               SvRenderFormat format) {
    const char* problem = verify_render_host();
    if (problem) return render_error(problem);
    uint8_t* project = NULL;
    uint8_t* engine = render_engine(&project);
    if (!engine) return render_error("No project window with a render engine is open in the host.");
    if (engine_flag(engine, ENGINE_FIELD_BUSY)) {
        return render_error("The host is already exporting; check it with action \"status\" or stop it with \"abort\".");
    }
    restore_channels_if_idle();
    if (g_channels.timer) return render_error("The previous export's channel count could not be restored.");
    range_release(false);
    RenderSelection saved;
    char message[320];
    const char* bad = apply_selection(engine, mixdown, tracks, track_count, &saved, message, sizeof(message));
    if (bad) return render_error(bad);
    /* The flags only matter to the listing and prepare inside start_checked; the writers it leaves behind keep
       their track indices, so the project's own settings can come back right away. */
    SvRenderResult result = start_checked(engine, project, overwrite, folder, name, range, format);
    restore_selection(&saved);
    if (!result.ok) restore_channels_if_idle();
    return result;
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

/* The engine's synthesizer, or NULL. */
static void* engine_synth(const uint8_t* engine) {
    uint8_t* synth = *(uint8_t* const*)(engine + ENGINE_FIELD_SYNTH);
    return synth && sv_host_readable(synth, SYNTH_FIELD_RATE + sizeof(double)) ? synth : NULL;
}

static int synthesis_jobs(const uint8_t* engine) {
    void* synth = engine ? engine_synth(engine) : NULL;
    return synth ? ((SynthPendingFn)host_fn(RVA_SYNTH_PENDING))(synth) : -1;
}

const char* sv_render_synth_pending(int* jobs) {
    const char* problem = verify_render_host();
    if (problem) return problem;
    *jobs = synthesis_jobs(render_engine(NULL));
    return *jobs < 0 ? "Could not read the open project's synthesis job count." : NULL;
}

void* sv_render_synthesizer(void) {
    const uint8_t* engine = verify_render_host() ? NULL : render_engine(NULL);
    return engine ? engine_synth(engine) : NULL;
}

void* sv_render_project(void) {
    uint8_t* project = NULL;
    return !verify_render_host() && render_engine(&project) ? project : NULL;
}

SvRenderResult sv_render_status(void) {
    const char* problem = verify_render_host();
    if (problem) return render_error(problem);
    uint8_t* engine = render_engine(NULL);
    if (!engine) return render_error("No project window with a render engine is open in the host.");

    bool busy = engine_flag(engine, ENGINE_FIELD_BUSY);
    bool pending = engine_flag(engine, ENGINE_FIELD_PENDING);
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_str(out, root, "state", !busy ? "idle" : pending ? "waiting" : "rendering");
    bool have_progress = false;
    if (busy && !pending) {
        uint8_t* source = engine + ENGINE_FIELD_SOURCE;
        void** vtable = *(void***)source;
        if (vtable && sv_host_readable(vtable, SOURCE_SLOT_LENGTH + sizeof(void*))) {
            int64_t position = ((SourceIntFn)vtable[SOURCE_SLOT_POSITION / sizeof(void*)])(source);
            int64_t length = ((SourceIntFn)vtable[SOURCE_SLOT_LENGTH / sizeof(void*)])(source);
            if (source == g_range.source) {
                position -= g_range.start;
                length -= g_range.start;
            }
            if (length > 0) {
                double progress = (double)position / (double)length;
                yyjson_mut_obj_add_real(out, root, "progress", progress < 0 ? 0 : progress > 1 ? 1 : progress);
                have_progress = true;
            }
        }
    }
    if (!have_progress) yyjson_mut_obj_add_null(out, root, "progress");
    if (!busy) {
        restore_channels_if_idle();
        range_release(false);
    }
    int jobs = synthesis_jobs(engine);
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

SvRenderResult sv_render_abort(void) {
    const char* problem = verify_render_host();
    if (problem) return render_error(problem);
    uint8_t* engine = render_engine(NULL);
    if (!engine) return render_error("No project window with a render engine is open in the host.");
    bool busy = engine_flag(engine, ENGINE_FIELD_BUSY);
    if (busy) {
        set_engine_flag(engine, ENGINE_FIELD_ABORT);
        ((ThreadStopFn)host_fn(RVA_BOUNCE_THREAD_STOP))(engine + ENGINE_FIELD_THREAD, ABORT_WAIT_MS);
        if (g_last.started) g_last.aborted = true;
    }
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_bool(out, root, "aborted", busy);
    return render_json(out);
}

bool sv_render_busy(void) {
    if (verify_render_host()) return false;
    restore_channels_if_idle();
    uint8_t* engine = render_engine(NULL);
    return engine && engine_flag(engine, ENGINE_FIELD_BUSY);
}
