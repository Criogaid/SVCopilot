#include "flat.h"
#include <windows.h>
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
    int frames = a->left + a->length + a->right;
    for (int t = 0; t < frames; t++) {
        for (int i = 0; i < 1024; i++) {
            int pos = HOP * t - 512 + i;
            x[i] = pos >= 0 && pos < frames * HOP ? pcm[pos] * window[i] : 0;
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

// The shared 256 values per frame feed both segmentation and phoneme prediction.
// Flat stitches these rows along with the gates, dropping window context once.
static bool lyric_features(void **root, Batch *features, Batch *languages, Analysis *a, int frames) {
    if (a->embeddings.last - a->embeddings.first != frames) return false;
    layer(root[24], languages, features);
    if (!shape(languages, frames, 5)) return false;
    for (int i = 0; i < frames; i++) {
        const FloatRow *row = &a->embeddings.first[i];
        if (row->last - row->first != 256) return false;
        Vector *v = languages->rows[i];
        ((Transform)v->methods[23])(v, v);
        for (int j = 0; j < 5; j++)
            if (!isfinite(v->data[j])) return false;
        for (int j = 0; j < 256; j++)
            if (!isfinite(features->rows[i]->data[j])) return false;
    }
    // SV1's auto detector scores only its four supported languages. The fifth
    // probability is Spanish, which has no dictionary in Flat.
    for (int i = 0; i < frames; i++) {
        memcpy(a->languages.first[i].first, languages->rows[i]->data, 4 * sizeof(float));
        memcpy(a->embeddings.first[i].first, features->rows[i]->data, 256 * sizeof(float));
    }
    return true;
}

static bool forward(uintptr_t base, const Model *model, const float *pcm, const FilterBank bank,
                    Analysis *a, bool lyrics, Batch batches[9]) {
    Batch *input = &batches[0], *normalized = &batches[1], *full = &batches[2], *half = &batches[3];
    Batch *work = &batches[4], *left = &batches[5], *right = &batches[6], *out = &batches[7];
    int frames = a->left + a->length + a->right, pairs = frames / 2;
    float gates[3][WINDOW_CAPACITY], energies[WINDOW_CAPACITY];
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
        energies[t] = energy / 70;
        if (!isfinite(energies[t])) return false;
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
    for (int head = 0; head < 3; head++) {
        layer(root[21 + head], out, full);
        if (!shape(out, frames, 1)) return false;
        for (int i = 0; i < frames; i++) {
            Vector *v = out->rows[i];
            ((Transform)v->methods[20])(v, v);
            if (!isfinite(v->data[0])) return false;
            gates[head][i] = v->data[0];
        }
    }
    // Once the last optional layer succeeds, all remaining writes are infallible.
    if (lyrics && !lyric_features(root, full, &batches[8], a, frames)) return false;
    for (int h = 0; h < 3; h++) memcpy(a->gates[h].first, gates[h], frames * sizeof(float));
    for (int i = 0; i < frames; i++) a->pitch.first[i].first[2] = energies[i];
    return true;
}

static void release_batch(uintptr_t base, Batch *batch) {
    // Destroy owned rows first, then release the empty vector storage with the host allocator.
    ((Release)(base + 0x1b0550))(batch);
    ((Release)(base + 0x009ed0))(batch);
}

const char *predict(uintptr_t base, const Model *model, const float *pcm,
                    const FilterBank bank, Analysis *analysis, bool lyrics) {
    int64_t frames = (int64_t)analysis->left + analysis->length + analysis->right;
    if (frames < 2 || frames > WINDOW_CAPACITY) return "Window length outside the Flat analysis range.";
    // Like the native analysis worker, keep the recurrent state local to one window.
    Model local = {.engine = model->engine};
    void **methods = model->root[0];
    ((Clone)methods[1])(model->root, &local.root, NULL);
    if (!local.root) return "Could not clone the Flat audio2score graph.";
    Batch batches[9] = {0};
    bool ok = forward(base, &local, pcm, bank, analysis, lyrics, batches);
    for (size_t i = 0; i < sizeof(batches) / sizeof(*batches); i++) release_batch(base, &batches[i]);
    ((Destroy)methods[0])(local.root, 1);
    return ok ? NULL : "Unexpected activation shape or non-finite prediction in the SV2 trunk.";
}

// Flat's decoder uses the shared model for the final pitch pass. The two versions
// feed the same correction layer different columns. Its companion weighting layer
// still needs voicing, so adapt only this one input during an upgraded decode.
static void *pitch_methods[11];
static DWORD decoder_thread;

static void correct_pitch(void *component, Batch *out, Batch *in) {
    uintptr_t base = (uintptr_t)GetModuleHandleW(NULL);
    RunLayer run = (RunLayer)(base + 0x1e6a80);
    if (GetCurrentThreadId() != decoder_thread || !in->rows || in->rows == in->last) {
        run(component, out, in);
        return;
    }
    int frames = (int)(in->last - in->rows);
    if (!shape(in, frames, 3)) {
        run(component, out, in);
        return;
    }
    Model *model = ((GetService)(base + 0x06dd70))()->model;
    Batch pair = {0};
    ((Allocate)(base + 0x1d6140))(&pair, model->engine, frames, 2);
    pair.active = true;
    if (shape(&pair, frames, 2)) {
        for (int i = 0; i < frames; i++) {
            const float *row = in->rows[i]->data;
            pair.rows[i]->data[0] = row[1];  // pitch relative to the voiced mean
            pair.rows[i]->data[1] = row[2];  // spectral energy
        }
        run(component, out, &pair);
    } else {
        run(component, out, in);
    }
    release_batch(base, &pair);
}

void decode_upgrade(uintptr_t base, AnalysisTask *task, Notes *notes, Analysis *analysis) {
    Model *model = ((GetService)(base + 0x06dd70))()->model;
    void **pitch = model->root[25];
    void *volatile *component = pitch[12];
    void **original = (void **)(base + 0xb4ec30);
    // Only the UI thread decodes. Publish an immutable table with the same RTTI,
    // clone and destructor. Other worker threads always see the native operation.
    if (!decoder_thread) {
        decoder_thread = GetCurrentThreadId();
        memcpy(pitch_methods, original - 1, sizeof(pitch_methods));
        pitch_methods[5] = (void *)correct_pitch;
    }
    void **adapted = pitch_methods + 1;
    bool active = GetCurrentThreadId() == decoder_thread && (uintptr_t)original[4] == base + 0x1e6a80 &&
                  InterlockedCompareExchangePointer(component, adapted, original) == original;
    ((Decode)(base + 0x4ce3b0))(task, notes, analysis);
    if (active) InterlockedCompareExchangePointer(component, original, adapted);
}
