#ifndef AUDIO2SCORE_FLAT_H
#define AUDIO2SCORE_FLAT_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

// Only for the pinned 1.11.0b1 process. The two hosts do not share an ABI.
enum { HOP = 240, MAX_FRAMES = 1024, RATE = 48000, BINS = 513, BANDS = 72 };
#define FRAME_SECONDS 0.005

typedef struct { float *first, *last, *end; } FloatRow;
typedef struct { FloatRow *first, *last, *end; } FloatRows;

typedef struct {
    void **methods;
    uint64_t flags;
    double step;
    int32_t left, length, right;
    FloatRow gates[3];
    FloatRows languages, embeddings, pitch;
    FloatRow midi;
} Analysis;

typedef struct {
    void *engine;
    void **root;
} Model;

typedef struct {
    int32_t voiced;
    double midi, duration;
    int32_t frames;
    void *phones[2];
    const char *text;
} Segment;
typedef struct { Segment *data; int capacity, count; } Notes;
typedef float FilterBank[BANDS][BINS];

_Static_assert(sizeof(Analysis) == 208 && offsetof(Analysis, midi) == 184, "Flat frame analysis");
_Static_assert(sizeof(Segment) == 56 && offsetof(Segment, frames) == 24, "Flat segment");

// Replace the frame predictions in an analysis owned by this isolated run.
const char *predict(uintptr_t base, const Model *model, const float *pcm,
                    const FilterBank bank, Analysis *analysis);

#endif
