/**
 * Strings and the open document for Synthesizer V Studio Pro 1.11.0b1.
 *
 * juce::String is the text pointer. The header sits 16 bytes before it: a 32-bit
 * reference count, padding, then the allocated size. The immortal empty text is
 * unk_140CE1960 and its header is unk_140CE1950. Dropping the last reference
 * (the count goes from 0 to -1) frees the header through the thunk at 0x38737C.
 * New text uses the same allocator and size rounding as the host constructor at
 * 0x1044B0: capacity (strlen+4) aligned down to 4, allocation capacity+23,
 * text at header+16. The constructor re-encodes bytes at or above 0x80, so paths
 * are copied here as UTF-8 instead of calling it.
 */

#include <windows.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "sv_lua.h"
#include "sv_flat.h"

#define FLAT_EMPTY_TEXT    0x00ce1960u
#define FLAT_STRING_ALLOC  0x00387c18u
#define FLAT_STRING_FREE   0x0038737cu
#define FLAT_STRING_LAYOUT 0x00104536u
#define FLAT_DOC_PROJECT   0x2648u
#define FLAT_TRACK_ARRAY   0x00a8u
#define FLAT_TRACK_COUNT   0x00b4u
#define FLAT_TRACK_NAME    0x0030u
#define FLAT_STRING_HEADER 16u

/* Header (refcount 0, allocated 1) and the terminating NUL of the empty text. */
static const uint8_t BYTES_FLAT_EMPTY[] = {
    0x00,0x00,0x00,0x00, 0x00,0x00,0x00,0x00, 0x01,0x00,0x00,0x00, 0x00,0x00,0x00,0x00, 0x00
};
static const uint8_t BYTES_FLAT_FREE[] = { 0xe9,0x0f,0x65,0xef,0xff };
static const uint8_t BYTES_FLAT_ALLOC[] = { 0xe9,0x23,0xf7,0xff,0xff };
/* add rsi,4; and rsi,-4; lea rcx,[rsi+17h]; call alloc; xchg [rax],ebp; ... lea rdx,[rax+10h]; mov [rax+8],rsi */
static const uint8_t BYTES_FLAT_LAYOUT[] = {
    0x48,0x83,0xc6,0x04, 0x48,0x83,0xe6,0xfc, 0x48,0x8d,0x4e,0x17, 0xe8,0xd1,0x36,0x28,0x00,
    0x87,0x28, 0x48,0x8b,0x6c,0x24,0x38, 0x48,0x8d,0x50,0x10, 0x48,0x89,0x70,0x08
};

typedef void* (*FlatAllocFn)(size_t bytes);
typedef void (*FlatFreeFn)(void* header);

bool sv_flat_active(void) {
    return sv_host_is_flat();
}

bool sv_flat_bytes(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* address = (const void*)(sv_host_base() + rva);
    return sv_host_readable(address, size) && memcmp(address, expected, size) == 0;
}

bool sv_flat_strings_ready(void) {
    if (!sv_flat_active()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_EMPTY_TEXT - FLAT_STRING_HEADER, BYTES_FLAT_EMPTY, sizeof(BYTES_FLAT_EMPTY))
        && sv_flat_bytes(FLAT_STRING_FREE, BYTES_FLAT_FREE, sizeof(BYTES_FLAT_FREE))
        && sv_flat_bytes(FLAT_STRING_ALLOC, BYTES_FLAT_ALLOC, sizeof(BYTES_FLAT_ALLOC))
        && sv_flat_bytes(FLAT_STRING_LAYOUT, BYTES_FLAT_LAYOUT, sizeof(BYTES_FLAT_LAYOUT));
    ready = ok ? 1 : -1;
    return ok;
}

const char* sv_flat_empty(void) {
    return (const char*)(sv_host_base() + FLAT_EMPTY_TEXT);
}

const char* sv_flat_from_utf8(const char* text) {
    if (!sv_flat_strings_ready()) return NULL;
    if (!text || !text[0]) return sv_flat_empty();
    size_t length = strlen(text);
    if (length > (1u << 20)) return NULL;
    size_t capacity = (length + 4u) & ~(size_t)3u;
    uint8_t* header = ((FlatAllocFn)(sv_host_base() + FLAT_STRING_ALLOC))(capacity + 23u);
    if (!header) return NULL;
    memset(header, 0, FLAT_STRING_HEADER);
    *(volatile LONG*)header = 0;
    *(size_t*)(header + 8) = capacity;
    memcpy(header + FLAT_STRING_HEADER, text, length + 1u);
    return (const char*)(header + FLAT_STRING_HEADER);
}

void sv_flat_release(const char* text) {
    if (!text || !sv_flat_strings_ready() || text == sv_flat_empty()) return;
    volatile LONG* count = (volatile LONG*)(text - FLAT_STRING_HEADER);
    if (InterlockedDecrement(count) == -1) {
        ((FlatFreeFn)(sv_host_base() + FLAT_STRING_FREE))((void*)count);
    }
}

void* sv_flat_document(void) {
    return sv_host_flat_document();
}

uint8_t* sv_flat_project(void) {
    uint8_t* doc = (uint8_t*)sv_flat_document();
    if (!doc || !sv_host_readable(doc + FLAT_DOC_PROJECT, sizeof(void*))) return NULL;
    uint8_t* project = *(uint8_t**)(doc + FLAT_DOC_PROJECT);
    return project && sv_host_readable(project, sizeof(void*)) ? project : NULL;
}

bool sv_flat_copy_text(const char* src, char* dst, size_t cap) {
    if (!src || !dst || !cap) return false;
    for (size_t i = 0; i < cap; i++) {
        if (!sv_host_readable(src + i, 1)) return false;
        dst[i] = src[i];
        if (!src[i]) return true;
    }
    dst[cap - 1] = '\0';
    return false;
}

bool sv_flat_tracks(void*** tracks, int32_t* count) {
    uint8_t* project = sv_flat_project();
    if (!project || !sv_host_readable(project + FLAT_TRACK_COUNT, sizeof(int32_t))) return false;
    int32_t n = *(const int32_t*)(project + FLAT_TRACK_COUNT);
    void** data = *(void***)(project + FLAT_TRACK_ARRAY);
    if (n < 0 || n > 4096) return false;
    if (n > 0 && (!data || !sv_host_readable(data, (size_t)n * sizeof(void*)))) return false;
    *tracks = data;
    *count = n;
    return true;
}

int sv_flat_track_index(const char* name) {
    void** tracks = NULL;
    int32_t count = 0;
    if (!name || !sv_flat_tracks(&tracks, &count)) return -1;
    int found = 0;
    for (int32_t i = 0; i < count; i++) {
        const uint8_t* track = (const uint8_t*)tracks[i];
        if (!track || !sv_host_readable(track + FLAT_TRACK_NAME, sizeof(char*))) return -1;
        char text[1024];
        if (!sv_flat_copy_text(*(const char* const*)(track + FLAT_TRACK_NAME), text, sizeof(text))) return -1;
        if (strcmp(text, name) != 0) continue;
        if (found) return -2;
        found = (int)i + 1;
    }
    return found;
}

/* Audio file name of a reference: reference +0x90 -> target group, group +0x2a8 -> audio source object
   (vtable 0xb15e30, NULL for note groups), +0x30 -> juce::String. */
#define FLAT_TRACK_MAIN_REF     0x0228u
#define FLAT_TRACK_EXTRAS       0x04e0u
#define FLAT_TRACK_EXTRA_COUNT 0x04ecu
#define FLAT_REF_TARGET         0x0090u
#define FLAT_GROUP_AUDIO        0x02a8u
#define FLAT_AUDIO_VTABLE       0x00b15e30u
#define FLAT_AUDIO_NAME         0x0030u
/* mov rax,[rcx+2a8h]; test rax,rax; je; mov rax,[rax+30h]  (copies the audio file name) */
#define FLAT_RVA_AUDIO_COPY     0x0053d91fu
static const uint8_t BYTES_FLAT_AUDIO_COPY[] = { 0x48, 0x8b, 0x81, 0xa8, 0x02, 0x00, 0x00, 0x48, 0x85, 0xc0, 0x74, 0x23, 0x48, 0x8b, 0x40, 0x30 };
/* mov rax,[rbx+2a8h]; lea rcx,[rip+..]; mov [rbp+1d8h],rcx; mov rax,[rax+30h]  (serializes the audio file name) */
#define FLAT_RVA_AUDIO_SERIAL   0x005572c9u
static const uint8_t BYTES_FLAT_AUDIO_SERIAL[] = { 0x48, 0x8b, 0x83, 0xa8, 0x02, 0x00, 0x00, 0x48, 0x8d, 0x0d, 0x79, 0xcc, 0x5d, 0x00 };

static bool flat_audio_layout_ok(void) {
    static int ok;
    if (!ok) {
        ok = sv_flat_bytes(FLAT_RVA_AUDIO_COPY, BYTES_FLAT_AUDIO_COPY, sizeof(BYTES_FLAT_AUDIO_COPY))
             && sv_flat_bytes(FLAT_RVA_AUDIO_SERIAL, BYTES_FLAT_AUDIO_SERIAL, sizeof(BYTES_FLAT_AUDIO_SERIAL)) ? 1 : -1;
    }
    return ok > 0;
}

static uint8_t* flat_reference(uint8_t* track, int group_index) {
    if (!sv_host_readable(track, FLAT_TRACK_EXTRA_COUNT + sizeof(int32_t))) return NULL;
    if (group_index == 1) return track + FLAT_TRACK_MAIN_REF;
    int32_t extra = *(const int32_t*)(track + FLAT_TRACK_EXTRA_COUNT);
    if (extra < 0 || extra > 65535 || group_index < 2 || group_index - 2 >= extra) return NULL;
    void** extras = *(void***)(track + FLAT_TRACK_EXTRAS);
    if (!extras || !sv_host_readable(extras, (size_t)extra * sizeof(void*))) return NULL;
    return (uint8_t*)extras[group_index - 2];
}

const char** sv_flat_audio_name_slot(uint8_t* track, int group_index) {
    if (!track || group_index < 1 || !flat_audio_layout_ok()) return NULL;
    uint8_t* ref = flat_reference(track, group_index);
    if (!ref || !sv_host_readable(ref, FLAT_REF_TARGET + sizeof(void*))) return NULL;
    uint8_t* group = *(uint8_t**)(ref + FLAT_REF_TARGET);
    if (!group || !sv_host_readable(group, FLAT_GROUP_AUDIO + sizeof(void*))) return NULL;
    uint8_t* audio = *(uint8_t**)(group + FLAT_GROUP_AUDIO);
    if (!audio) return NULL;
    if (!sv_host_readable(audio, FLAT_AUDIO_NAME + sizeof(void*))) return NULL;
    /* Only the audio source class carries the file name; anything else is a layout mismatch. */
    if (*(const uintptr_t*)audio != sv_host_base() + FLAT_AUDIO_VTABLE) return NULL;
    return (const char**)(audio + FLAT_AUDIO_NAME);
}

int sv_flat_group_count(uint8_t* track) {
    if (!track || !sv_host_readable(track, FLAT_TRACK_EXTRA_COUNT + sizeof(int32_t))) return 0;
    int32_t extra = *(const int32_t*)(track + FLAT_TRACK_EXTRA_COUNT);
    if (extra <= 0) return 1;
    if (extra > 65535) return 0;
    void** extras = *(void***)(track + FLAT_TRACK_EXTRAS);
    if (!extras || !sv_host_readable(extras, (size_t)extra * sizeof(void*))) return 1;
    return 1 + (int)extra;
}
