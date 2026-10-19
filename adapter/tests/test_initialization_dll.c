/* Actual exported C initialization in a foreign process, without host calls. */
#include <windows.h>
#include <stdio.h>
#include "sv_sdk.h"
int wmain(int argc, wchar_t** argv) {
    if (argc != 2) return 10;
    HMODULE module = LoadLibraryW(argv[1]);
    if (!module) return 11;
    sv_error_t (*initialize)(void) = (void*)(uintptr_t)GetProcAddress(module, "sv_init");
    bool (*ready)(void) = (void*)(uintptr_t)GetProcAddress(module, "sv_is_ready");
    if (!initialize || !ready) return 12;
    bool before = ready();
    sv_error_t status = initialize();
    bool after = ready();
    printf("{\"readyBefore\":%s,\"status\":%d,\"readyAfter\":%s}\n",
           before ? "true" : "false", status, after ? "true" : "false");
    return FreeLibrary(module) ? 0 : 13;
}
