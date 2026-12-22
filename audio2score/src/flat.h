#ifndef AUDIO2SCORE_FLAT_H
#define AUDIO2SCORE_FLAT_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

// Only for the pinned 1.11.0b1 process. The two hosts do not share an ABI.
enum { HOP = 240, MAX_FRAMES = 1024, CONTEXT_FRAMES = 128, RATE = 48000, BINS = 513, BANDS = 72,
       WINDOW_CAPACITY = MAX_FRAMES + 2 * CONTEXT_FRAMES };
#define FRAME_SECONDS 0.005

// CPU tensors created by this Flat build. The host owns each row and its allocation.
typedef struct {
    void **methods;
    void *owner, *backend;
    float *data;
    int width;
} Vector;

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
    void *registry;
} Model;

typedef struct { const char **items; int capacity, count; } Phones;

typedef struct {
    int32_t voiced;
    double midi, duration;
    int32_t frames;
    Phones phones;
    const char *text;
} Segment;
typedef struct { Segment *data; int capacity, count; } Notes;
typedef float FilterBank[BANDS][BINS];

_Static_assert(sizeof(Analysis) == 208 && offsetof(Analysis, midi) == 184, "Flat frame analysis");
_Static_assert(sizeof(Segment) == 56 && offsetof(Segment, frames) == 24, "Flat segment");

typedef struct { void *vtable; Model *model; } Service;
typedef struct {
    int channels, samples;
    size_t capacity;
    float **data;
    void *allocation;
    char inline_storage[256];
    bool cleared;
} MonoBuffer;
typedef struct {
    void **methods;
    char reserved[128];
    void *reader;
    double step;
    int rate, window, before, after;
    double start, end;
    double low, high, threshold, minimum;
    int count;
    bool round_pitch, lyrics;
    uint16_t padding;
    const char *language;
} AnalysisTask;

_Static_assert(offsetof(MonoBuffer, cleared) == 288, "Flat audio buffer");
_Static_assert(offsetof(AnalysisTask, low) == 184 && sizeof(AnalysisTask) == 232, "Flat worker");

typedef Service *(*GetService)(void);
typedef Analysis **(*Analyze)(AnalysisTask *, Analysis **, MonoBuffer *, int, int, int);
typedef Notes *(*Decode)(AnalysisTask *, Notes *, Analysis *);
typedef void (*ReleaseNotes)(Notes *);
typedef void (*Destroy)(void *, int);

bool verified_engine(uintptr_t base);
bool valid_analysis(const Analysis *analysis, int frames, int languages);

const char *predict(uintptr_t base, const Model *model, const float *pcm,
                    const FilterBank bank, Analysis *analysis, bool lyrics);

void decode_upgrade(uintptr_t base, AnalysisTask *task, Notes *notes, Analysis *analysis);
bool recognize_lyrics(uintptr_t base, const Model *model, AnalysisTask *task, Notes *notes, Analysis *analysis);

#endif
