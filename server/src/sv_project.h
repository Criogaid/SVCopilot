/** Native project saving and audio import for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_PROJECT_H
#define SV_PROJECT_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
    bool lua_executed;   /* true when host Lua ran (the audio import opens its undo record through Lua) */
} SvProjectResult;

/**
 * Save the open project through the host's own File > Save routine. path=NULL saves to the project's
 * current file. Otherwise path must be an absolute .svp path in an existing folder outside the host's
 * recovery folder; the project then points at it, as after the host's Save As. An existing file other
 * than the current one is replaced only when overwrite is true. When the host writes nothing, the
 * project's previous path is restored. ok=true yields {"path":...,"savedAs":bool}. Must run on UI thread.
 */
SvProjectResult sv_project_save(const char* path, bool overwrite);

/**
 * Import an audio file as a new audio track appended to the open project, through the host's own
 * File > Import Audio routine, as one undo step. path must be an absolute path to an existing file in a
 * format the host can read. MP3 files are imported as they are; the host's own menu would first offer to
 * convert them to WAV. ok=true yields {"trackIndex":n,"trackName":...,"path":...}. Must run on UI thread.
 */
SvProjectResult sv_project_add_audio_track(const char* path);

#endif
