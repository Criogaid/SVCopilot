#include "flat.h"
#include <math.h>
#include <string.h>

// CPU tensors created by this Flat build. The host owns each row and its allocation.
typedef struct {
    void **methods;
    void *owner, *backend;
    float *data;
    int width;
} Vector;
typedef struct {
    Vector **rows, **last, **capacity;
    bool active;
} Batch;
typedef void (*Fft)(int, float *);
typedef void (*RunLayer)(void *, Batch *, Batch *);
typedef void (*Allocate)(Batch *, void *, int, int);
typedef void (*Normalize)(void *, Batch *, Batch *, bool);
typedef void (*Transform)(Vector *, Vector *);
typedef void (*Release)(Batch *);
typedef void ***(*Clone)(void **, void ***, void *);
typedef void (*Destroy)(void *, int);

static void layer(void *component, Batch *out, Batch *in) {
    ((RunLayer)(*(void ***)component)[4])(component, out, in);
}

static bool shape(const Batch *batch, int rows, int width) {
    if (!batch->rows || batch->last - batch->rows != rows) return false;
    for (int i = 0; i < rows; i++) {
        const Vector *v = batch->rows[i];
        if (!v || !v->data || v->width != width) return false;
    }
    return true;
}

static void spectrum(uintptr_t base, float *x, float *power) {
    // Flat's real FFT packs DC and Nyquist into the first complex pair.
    ((Fft)(base + 0x2a43d0))(1024, x);
    ((Fft)(base + 0x2aa870))(1024, x);
    float dc = x[0] + x[1], nyquist = x[0] - x[1];
    power[0] = dc * dc;
    power[BINS - 1] = nyquist * nyquist;
    for (int k = 1; k < BINS - 1; k++) {
        float magnitude = sqrtf(x[2*k] * x[2*k] + x[2*k+1] * x[2*k+1]);
        power[k] = magnitude * magnitude;
    }
}

static void features(uintptr_t base, Batch *input, const float *pcm, const FilterBank bank, const Analysis *a) {
    _Alignas(32) float x[1024], window[1024], power[BINS];
    for (int i = 0; i < 1024; i++)
        window[i] = 0.5f - 0.5f * cosf(6.283185307179586f * i / 1024);
    for (int t = 0; t < a->length; t++) {
        for (int i = 0; i < 1024; i++) {
            int pos = HOP * t - 512 + i;
            x[i] = pos >= 0 && pos < a->length * HOP ? pcm[pos] * window[i] : 0;
        }
        spectrum(base, x, power);
        float *row = input->rows[t]->data;
        // The last projected band is replaced by the continuous MIDI pitch before normalization.
        for (int j = 0; j < BANDS - 1; j++) {
            float sum = 0;
            for (int k = 0; k < BINS; k++) sum += bank[j][k] * power[k];
            row[j] = (float)log((double)sum + 1.e-5);
        }
        row[BANDS - 1] = a->midi.first[t];
    }
}

static void add(float *dest, const float *source) {
    for (int j = 0; j < 256; j++) dest[j] += source[j];
}

static bool forward(uintptr_t base, const Model *model, const float *pcm, const FilterBank bank,
                    Analysis *a, Batch batches[8]) {
    Batch *input = &batches[0], *normalized = &batches[1], *full = &batches[2], *half = &batches[3];
    Batch *work = &batches[4], *left = &batches[5], *right = &batches[6], *out = &batches[7];
    int frames = a->length, pairs = frames / 2;
    void **root = model->root;
    Allocate allocate = (Allocate)(base + 0x1d6140);
    allocate(input, model->engine, frames, BANDS);
    input->active = true;
    if (!shape(input, frames, BANDS)) return false;
    features(base, input, pcm, bank, a);
    ((Normalize)(base + 0x1e5ed0))(((void **)root[10])[18], normalized, input, true);
    if (!shape(normalized, frames, BANDS)) return false;
    for (int t = 0; t < frames; t++) {
        float energy = 0;
        for (int j = 0; j < 70; j++) energy += normalized->rows[t]->data[j];
        a->pitch.first[t].first[2] = energy / 70;
    }
    layer(root[11], full, normalized);
    if (!shape(full, frames, 256)) return false;
    allocate(half, model->engine, pairs, 256);
    half->active = true;
    if (!shape(half, pairs, 256)) return false;
    for (int i = 0; i < pairs; i++) {
        const float *even = full->rows[2*i]->data, *odd = full->rows[2*i+1]->data;
        for (int j = 0; j < 256; j++) half->rows[i]->data[j] = 0.5f * (even[j] + odd[j]);
    }
    layer(root[12], work, half);
    layer(root[14], left, work);
    if (!shape(left, pairs, 256)) return false;
    for (int i = 0; i < pairs; i++) add(half->rows[i]->data, left->rows[i]->data);
    layer(root[13], work, half);
    layer(root[15], right, work);
    if (!shape(right, pairs, 256)) return false;
    // A trailing odd frame keeps its original representation, as in the SV2 worker.
    for (int i = 0; i < pairs; i++) {
        float *residual = right->rows[i]->data;
        add(residual, left->rows[i]->data);
        add(full->rows[2*i]->data, residual);
        add(full->rows[2*i+1]->data, residual);
    }
    for (int head = 0; head < 4; head++) {
        layer(root[21 + head], out, full);
        if (!shape(out, frames, head < 3 ? 1 : 5)) return false;
        for (int i = 0; i < frames; i++) {
            Vector *v = out->rows[i];
            ((Transform)v->methods[head == 3 ? 23 : 20])(v, v);
            for (int j = 0; j < v->width; j++) if (!isfinite(v->data[j])) return false;
            if (head < 3) a->gates[head].first[i] = v->data[0];
            else memcpy(a->languages.first[i].first, v->data, 5 * sizeof(float));
        }
    }
    return true;
}

const char *predict(uintptr_t base, const Model *model, const float *pcm,
                    const FilterBank bank, Analysis *analysis) {
    // Like the native analysis worker, keep the recurrent state local to one window.
    Model local = {.engine = model->engine};
    void **methods = model->root[0];
    ((Clone)methods[1])(model->root, &local.root, NULL);
    if (!local.root) return "Could not clone the Flat audio2score graph.";
    Batch batches[8] = {0};
    bool ok = forward(base, &local, pcm, bank, analysis, batches);
    for (size_t i = 0; i < sizeof(batches) / sizeof(*batches); i++) {
        // Destroy owned rows first, then release the empty vector storage with the host allocator.
        ((Release)(base + 0x1b0550))(&batches[i]);
        ((Release)(base + 0x009ed0))(&batches[i]);
    }
    ((Destroy)methods[0])(local.root, 1);
    return ok ? NULL : "Unexpected activation shape or non-finite prediction in the SV2 trunk.";
}
