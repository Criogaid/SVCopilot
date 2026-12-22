#ifndef AUDIO2SCORE_LOADER_H
#define AUDIO2SCORE_LOADER_H

#include "flat.h"

typedef struct {
    Model graph;
    FilterBank filters;
} Upgrade;

// Load a second graph with the host's allocator. Neither installed model is written.
const char *load_upgrade(uintptr_t base, Upgrade *upgrade);
void release_upgrade(Upgrade *upgrade);

#endif
