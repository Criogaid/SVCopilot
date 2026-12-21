#ifndef SV_PLUGIN_H
#define SV_PLUGIN_H

#include <windows.h>
#include <stdbool.h>
#include <stdint.h>

#define SV_PLUGIN_ABI_VERSION 1u
#define SV_PLUGIN_INIT_SYMBOL "sv_plugin_init"

typedef struct SvPluginContext {
    uint32_t abi_version;      /* SV_PLUGIN_ABI_VERSION (1) */
    uint32_t struct_size;      /* sizeof(SvPluginContext) */
    uintptr_t host_base;       /* (uintptr_t)GetModuleHandleW(NULL) */
    uint32_t ui_thread_id;     /* GetCurrentThreadId() on the host UI thread */
    bool is_verified_flat_111; /* sv_flat_active() - true on unpacked 1.11.0b1 */
} SvPluginContext;

/**
 * Optional entry point exported by `<dwmapi_dir>\plugins\*.dll`.
 * Invoked synchronously once on the host UI thread after the host image is ready.
 * Return NULL on success, or a static UTF-8 error message on failure (unloads DLL).
 */
typedef const char* (__cdecl *SvPluginInitFn)(const SvPluginContext* ctx);

#endif
