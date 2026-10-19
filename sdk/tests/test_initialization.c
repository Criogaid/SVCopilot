/* Production initialization with isolated WinAPI admission and dispatch gates.
 * Test-owned memory contains original PE bytes; no real host is touched. */
#include <windows.h>
#include "sv_sdk.h"
#include "sv_layout.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static bool module_matches, image_matches = true, dispatch_available;
static unsigned dispatches;
static HMODULE test_module(LPCWSTR name) {
    assert(!name);
    return module_matches ? (HMODULE)SV_HOST_IMAGE_BASE : NULL;
}
static SIZE_T test_query(LPCVOID pointer, PMEMORY_BASIC_INFORMATION region, SIZE_T size) {
    SIZE_T result = VirtualQuery(pointer, region, size);
    if (result && image_matches) {
        region->Type = MEM_IMAGE;
        region->AllocationBase = (void*)SV_HOST_IMAGE_BASE;
    }
    return result;
}
#define GetModuleHandleW test_module
#define VirtualQuery test_query
#include "init_under_test.c"
#undef VirtualQuery
#undef GetModuleHandleW

bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    dispatches++;
    if (!dispatch_available) return false;
    callback(parameter);
    return true;
}

int main(int argc, char** argv) {
    assert(argc == 2);
    assert(!sv_is_ready() && dispatches == 0);
    assert(sv_init() == SV_ERR_UNSUPPORTED && !sv_is_ready());
    module_matches = true;
    assert(sv_init() == SV_ERR_NOT_READY && !sv_is_ready());
    SYSTEM_INFO system; GetSystemInfo(&system);
    uintptr_t base = SV_VA_PLAYBACK_PLAY & ~((uintptr_t)system.dwAllocationGranularity - 1);
    void* allocation = VirtualAlloc((void*)base, system.dwAllocationGranularity,
                                    MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    assert(allocation == (void*)base);
    unsigned char* code = (void*)SV_VA_PLAYBACK_PLAY;
    FILE* input = fopen(argv[1], "rb"); assert(input);
    assert(!fseek(input, (long)(SV_VA_PLAYBACK_PLAY - SV_HOST_IMAGE_BASE), SEEK_SET));
    assert(fread(code, 1, SV_HOST_INIT_CODE_BYTES, input) == SV_HOST_INIT_CODE_BYTES);
    fclose(input);
    assert(sv_init() == SV_ERR_NOT_READY); /* readable is not executable */
    DWORD previous;
    assert(VirtualProtect(code, SV_HOST_INIT_CODE_BYTES, PAGE_EXECUTE_READWRITE | PAGE_GUARD, &previous));
    assert(sv_init() == SV_ERR_NOT_READY); /* must not touch guarded memory */
    assert(VirtualProtect(code, SV_HOST_INIT_CODE_BYTES, PAGE_EXECUTE_READWRITE, &previous));
    image_matches = false;
    assert(sv_init() == SV_ERR_UNSUPPORTED);
    image_matches = true;
    code[SV_HOST_INIT_CODE_BYTES - 1] ^= 1; /* nonzero prefix alone is insufficient */
    assert(sv_init() == SV_ERR_NOT_READY && !sv_is_ready());
    code[SV_HOST_INIT_CODE_BYTES - 1] ^= 1;
    assert(sv_init() == SV_OK && sv_init() == SV_OK);
    assert(!sv_is_ready() && dispatches == 1);
    dispatch_available = true;
    assert(sv_is_ready() && dispatches == 2);
    dispatch_available = false;
    assert(!sv_is_ready() && dispatches == 3); /* current GUI availability */
    assert(VirtualFree(allocation, 0, MEM_RELEASE));
    puts("Initialization admission/retry and current GUI readiness: passed");
    return 0;
}
