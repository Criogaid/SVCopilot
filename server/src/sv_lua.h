/** Execute Lua source in the host script engine and share verified host identity/document helpers. */
#ifndef SV_LUA_H
#define SV_LUA_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/**
 * text is malloc-allocated and owned by the caller. ok=true means JSON result text;
 * otherwise error message text. executed=false guarantees no Lua ran in the host.
 */
typedef struct {
    char* text;
    bool ok;
    bool executed;
    /* malloc-allocated or NULL: SVMCP.setVocalModeInherited requests of a successful script,
       one "trackIndex groupIndex inherited(0/1)" line each, for the caller to apply on the UI thread. */
    char* deferred;
} SvLuaResult;

/** Verify the running host matches a verified build. Returns NULL if ok. */
const char* sv_host_verify(void);
uintptr_t sv_host_base(void);
bool sv_host_readable(const void* address, size_t size);
void* sv_host_document(void);

/** True only after verification, and only for Studio Pro 1.11.0b1. */
bool sv_host_is_flat(void);
/** The one open 1.11 document, or NULL when there is not exactly one. */
void* sv_host_flat_document(void);

/**
 * Create a fresh host Lua environment, run source (UTF-8, NUL-terminated), and destroy it.
 * args: NULL or the JSON text the script sees decoded as SVMCP.args.
 * inherited: NULL or "trackIndex groupIndex inherited(0/1)" lines, the vocalModeInherited flag of every group
 * reference read just before the run, which SVMCP.getVocalModeInherited answers from.
 * Must be called on the host UI thread.
 */
SvLuaResult sv_lua_run(const char* source, const char* args, const char* inherited);

#endif
