/** Native audio export (the Render panel's "Export to Files") for Synthesizer V Studio 2 Pro 2.3.1.0. */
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
 * range (NULL, or {start, end} in seconds from the start of the timeline) exports only that part: every file
 * starts at range[0] and stops at range[1] (cut to the end of the project's content); the result then includes
 * "range" with the seconds actually used. format overrides only this export. The engine reads the
 * channel count on every block, so a temporary channel count stays in effect until the engine is idle.
 * Must run on UI thread.
 */
SvRenderResult sv_render_start(bool overwrite, const char* folder, const char* name, int mixdown,
                               const char* const* tracks, int track_count, const double* range,
                               SvRenderFormat format);

/** A save would persist a temporary channel count. UI thread only. */
bool sv_render_channels_overridden(void);

/**
 * {"state":"idle"|"waiting"|"rendering","progress":0..1|null,"synthesisJobs":n|null,"lastExport":{...}|null}.
 * "waiting" means the host still synthesizes before it writes; synthesisJobs is the synthesizer's count of jobs not
 * yet done, export or not. lastExport describes the latest export started through sv_render_start:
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

/** The open project window's synthesizer and its project, or NULL when the host cannot be read. UI thread only. */
void* sv_render_synthesizer(void);
void* sv_render_project(void);

/** Whether an export is running (false when the host cannot be read). Must run on UI thread. */
bool sv_render_busy(void);

#endif
