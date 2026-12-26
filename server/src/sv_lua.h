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

/** Verify the running host matches the verified Synthesizer V Studio 2 Pro build. Returns NULL if ok. */
const char* sv_host_verify(void);
uintptr_t sv_host_base(void);
bool sv_host_readable(const void* address, size_t size);
void* sv_host_document(void);

/**
 * Create a fresh host Lua environment, run source (UTF-8, NUL-terminated), and destroy it.
 * args: NULL or the JSON text the script sees decoded as SVMCP.args.
 * inherited: NULL or "trackIndex groupIndex inherited(0/1)" lines, the vocalModeInherited flag of every group
 * reference read just before the run, which SVMCP.getVocalModeInherited answers from.
 * undo_state: the UI thread's JSON snapshot for SVMCP.undoState; NULL for internal calls or unavailable history.
 * tuning_only: show source only the tuning-related SV methods (see lua/eval_wrapper.lua); ignored, and the full
 * API shown, when the host process has SVMCP_FULL_API=1.
 * Must be called on the host UI thread.
 */
SvLuaResult sv_lua_run(const char* source, const char* args, const char* inherited,
                       const char* undo_state, bool tuning_only);

#endif
