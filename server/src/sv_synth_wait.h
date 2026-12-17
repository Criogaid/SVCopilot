/* The host queues synthesis about 90 ms after an edit. Require sustained zero counts. */
#ifndef SV_SYNTH_WAIT_H
#define SV_SYNTH_WAIT_H

#include <stdbool.h>
#include <stdint.h>

#define SYNTH_SETTLE_MS 500
#define SYNTH_POLL_MS 100

typedef struct {
    uint64_t idle_since;
    uint64_t last_sample;
    bool idle;
} SvSynthWindow;

static inline bool sv_synth_settled(SvSynthWindow* window, uint64_t now, int jobs) {
    /* If the UI missed a whole sampling interval, the gap is not evidence of idle time. */
    if (!window->idle || now - window->last_sample >= 2 * SYNTH_POLL_MS) window->idle_since = now;
    window->last_sample = now;
    window->idle = jobs == 0;
    return window->idle && now - window->idle_since >= SYNTH_SETTLE_MS;
}

#endif
