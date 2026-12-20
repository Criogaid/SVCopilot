/** Audio export (the Render panel's "Export to Files") for Synthesizer V Studio Pro 1.11.0b1. */
#ifndef SV_RENDER_H
#define SV_RENDER_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvRenderResult;

/** A zero field uses the project's setting for that part of the format. */
typedef struct {
    int channels;
    int sample_rate;
    int bit_depth;
} SvRenderFormat;

/**
 * Start exporting with the project's render settings (the Render panel: destination folder, file name, format and
 * the tracks marked for export), the way the panel's "Export to Files" button does. Existing output files are
 * replaced only when overwrite is true. Returns at once with {"files":[...],"overwriting":[...]}; the host renders
 * in the background. An aborted export leaves the partly written files behind. folder (an existing absolute folder)
 * and name (the file name without extension), when not NULL, first replace the project's export folder and file
 * name as the Render panel would; they stay set and are saved with the project.
 * mixdown (0/1, or -1 for the project's setting) and tracks (track_count names, or track_count -1 for the project's
 * setting) choose for this export only whether the mix is written and which tracks get their own file; the
 * project's own settings are back in place when this returns.
 * range is rejected: this host has no time-range export. format overrides only this export. Channel, rate and
 * depth overrides stay in the project until the export is idle (this build opens its output files when rendering
 * starts); sv_save_project refuses meanwhile.
 * Must run on UI thread.
 */
SvRenderResult sv_render_start(bool overwrite, const char* folder, const char* name, int mixdown,
                               const char* const* tracks, int track_count, const double* range,
                               SvRenderFormat format);

/** True while an export started with a format override has not gone idle again. UI thread only. */
bool sv_render_channels_overridden(void);

/**
 * {"state":"idle"|"waiting"|"rendering","progress":0..1|null,"synthesisJobs":n|null,"lastExport":{...}|null}.
 * "waiting" means the host still synthesizes before it writes; synthesisJobs is the synthesizer's count of jobs not
 * yet done, export or not. On 1.11.0b1 that count is walked read-only from the synthesizer's job list the way
 * the export worker does, and is null when the list cannot be read; progress is the host's own position/length
 * ratio while bouncing, and null otherwise. lastExport describes the latest export
 * started through sv_render_start:
 * its files, whether each was written since, and whether it was aborted. Must run on UI thread.
 */
SvRenderResult sv_render_status(void);

/** Ask a running export to stop, as the panel's "Abort" button does. {"aborted":bool}. Must run on UI thread. */
SvRenderResult sv_render_abort(void);

/**
 * The synthesizer's count of synthesis jobs not yet done for the open project (the count the host's export waits
 * on). Returns NULL on success and an error if the count is unavailable. Must run on UI thread.
 */
const char* sv_render_synth_pending(int* jobs);

/** Whether an export is running (false when the host cannot be read). Must run on UI thread. */
bool sv_render_busy(void);

/**
 * Background synthesis jobs the 1.11 export worker waits on before it bounces.
 * 0 means it would start writing. Negative means the list could not be read. UI thread only.
 */
int sv_render_synth_jobs(void);

#endif
