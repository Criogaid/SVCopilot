/** Native project saving for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_PROJECT_H
#define SV_PROJECT_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvProjectResult;

/**
 * Save the open project through the host's own File > Save routine. path=NULL saves to the project's
 * current file. Otherwise path must be an absolute .svp path in an existing folder outside the host's
 * recovery folder; the project then points at it, as after the host's Save As. An existing file other
 * than the current one is replaced only when overwrite is true. When the host writes nothing, the
 * project's previous path is restored. ok=true yields {"path":...,"savedAs":bool}. Must run on UI thread.
 */
SvProjectResult sv_project_save(const char* path, bool overwrite);

#endif
