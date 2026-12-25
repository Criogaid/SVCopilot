/** Which synthesized audio inside the host changed since a mark, for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_SYNTH_H
#define SV_SYNTH_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvSynthResult;

/**
 * One pass over the audio the host has synthesized for every group reference (what playback and export mix), kept as
 * fingerprints and levels, never as samples. Alternate sv_synth_scan_read on the UI thread, which copies blocks for
 * a few milliseconds, with sv_synth_scan_digest on the calling thread until the scan is done.
 */
typedef struct SvSynthScan SvSynthScan;

/** NULL when out of memory. */
SvSynthScan* sv_synth_scan_new(void);
void sv_synth_scan_free(SvSynthScan* scan);

/** Copies the next blocks; returns NULL or an error. *copied is how many blocks it passed. UI thread only. */
const char* sv_synth_scan_read(SvSynthScan* scan, int* copied);

/** Reduces the copied blocks to fingerprints; returns NULL or an error. Any thread. */
const char* sv_synth_scan_digest(SvSynthScan* scan);

/** Every block of every group was read and digested. */
bool sv_synth_scan_done(const SvSynthScan* scan);

/** Takes ownership of a finished scan as the audio later scans are compared with. */
SvSynthResult sv_synth_mark(SvSynthScan* scan);

/** The groups and time ranges whose audio differs from the mark. The mark stays. */
SvSynthResult sv_synth_compare(const SvSynthScan* scan);

/** Whether a mark exists. */
bool sv_synth_marked(void);

/** Drop the mark, because another project replaces the open one. */
void sv_synth_forget(void);

#endif
