/* Verified juce::String ABI, Synthesizer V Studio 2 Pro 2.3.1.0.
 * Check construction and destruction together before handing out any reference. */
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include "sv_lua.h"
#include "sv_host_string.h"

#define RVA_EMPTY_STRING_TEXT       0x017a34e0u
#define RVA_STRING_FROM_UTF8        0x00e5c100u
/* operator delete: what Document::save calls when a juce::String reference count drops below zero. */
#define RVA_HOST_FREE              0x010cdff0u
#define STRING_HEADER_BYTES 16      /* juce::String text points 16 bytes past {int refCount; size_t capacity} */

static const uint8_t BYTES_STRING_UTF8[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x41 };
/* A `jmp rel32` thunk; both ends are inside the image, so the bytes do not depend on the load address. */
static const uint8_t BYTES_HOST_FREE[] = { 0xe9,0x6b,0x83,0xd1,0xff };

typedef void (*StringFromUtf8Fn)(const char** out, const char* utf8, size_t length);
typedef void (*HostFreeFn)(void* block);

static bool matches(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* addr = (const void*)(sv_host_base() + rva);
    return sv_host_readable(addr, size) && memcmp(addr, expected, size) == 0;
}

const char* sv_host_empty_string(void) {
    if (sv_host_verify()) return NULL;
    const char* empty = (const char*)(sv_host_base() + RVA_EMPTY_STRING_TEXT);
    static bool checked, valid;
    if (!checked) {
        valid = sv_host_readable(empty, 1) && !*empty
            && matches(RVA_STRING_FROM_UTF8, BYTES_STRING_UTF8, sizeof(BYTES_STRING_UTF8))
            && matches(RVA_HOST_FREE, BYTES_HOST_FREE, sizeof(BYTES_HOST_FREE));
        checked = true;
    }
    return valid ? empty : NULL;
}

const char* sv_host_string_from_utf8(const char* text) {
    const char* out = sv_host_empty_string();
    if (!out || !text || !*text) return out;
    ((StringFromUtf8Fn)(sv_host_base() + RVA_STRING_FROM_UTF8))(&out, text, strlen(text));
    return out;
}

bool sv_host_string_readable(const char* text, size_t bytes) {
    return (uintptr_t)text >= STRING_HEADER_BYTES && bytes <= SIZE_MAX - STRING_HEADER_BYTES
        && sv_host_readable((const void*)((uintptr_t)text - STRING_HEADER_BYTES), STRING_HEADER_BYTES + bytes);
}

void sv_host_string_release(const char* text) {
    const char* empty = sv_host_empty_string();
    if (!empty || text == empty || !sv_host_string_readable(text, 1)) return;
    volatile LONG* count = (volatile LONG*)(text - STRING_HEADER_BYTES);
    if (InterlockedDecrement(count) == -1) ((HostFreeFn)(sv_host_base() + RVA_HOST_FREE))((void*)count);
}
