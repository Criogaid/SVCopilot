/** Native audio export (the Render panel's "Export to Files") for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_RENDER_H
#define SV_RENDER_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvRenderResult;

/**
 * Start exporting with the project's render settings (the Render panel: destination folder, file name, format and
 * the tracks marked for export), the way the panel's "Export to Files" button does. Existing output files are
 * replaced only when overwrite is true. Returns at once with {"files":[...],"overwriting":[...]}; the host renders
 * in the background. An aborted export leaves the partly written files behind.
 * Must run on UI thread.
 */
SvRenderResult sv_render_start(bool overwrite);

/**
 * {"state":"idle"|"waiting"|"rendering","progress":0..1|null,"lastExport":{...}|null}. "waiting" means the host
 * still synthesizes before it writes. lastExport describes the latest export started through sv_render_start:
 * its files, whether each was written since, and whether it was aborted. Must run on UI thread.
 */
SvRenderResult sv_render_status(void);

/** Ask a running export to stop, as the panel's "Abort" button does. {"aborted":bool}. Must run on UI thread. */
SvRenderResult sv_render_abort(void);

/** Whether an export is running (false when the host cannot be read). Must run on UI thread. */
bool sv_render_busy(void);

#endif
