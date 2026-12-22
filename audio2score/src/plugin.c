#include "sv_plugin.h"
#include "loader.h"
#include "job.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

// The loader retains successful plugins until the process exits. The second graph belongs
// to this instance alone. It never replaces the host singleton or its phoneme tables.
static uintptr_t engine;
static Upgrade upgrade;
static Analyze native_analyze;
static SRWLOCK prediction_lock = SRWLOCK_INIT;

// Local diagnostics for support and the live check. No project data or audio is retained.
__declspec(dllexport) volatile LONG64 sv_audio2score_windows;
__declspec(dllexport) volatile LONG64 sv_audio2score_fallbacks;
__declspec(dllexport) volatile LONG64 sv_audio2score_frames;

typedef float (*RmsLevel)(const MonoBuffer *, int, int, int);

static float *normalized_pcm(const AnalysisTask *task, const MonoBuffer *audio, int frames) {
    if (task->rate != RATE || task->step != FRAME_SECONDS || frames < 2 || frames > WINDOW_CAPACITY ||
        audio->samples != frames * HOP || audio->channels < 1 || !audio->data || !audio->data[0]) return NULL;
    // The native worker normalizes channel zero in place and frees its audio buffer on return.
    // Copy the same channel before handing ownership to it. The RMS helper only reads the view.
    MonoBuffer view = *audio;
    view.cleared = false;
    float rms = ((RmsLevel)(engine + 0x077e30))(&view, 0, 0, view.samples);
    if (!isfinite(rms) || rms < 0) return NULL;
    float scale = (float)(0.1 / (rms + 0.005));
    float *pcm = malloc((size_t)view.samples * sizeof(float));
    if (pcm) {
        for (int i = 0; i < view.samples; i++) pcm[i] = view.data[0][i] * scale;
    }
    return pcm;
}

static Analysis **analyze(AnalysisTask *task, Analysis **out, MonoBuffer *audio, int length, int left, int right) {
    int64_t total = (int64_t)length + left + right;
    int frames = total > 0 && total <= WINDOW_CAPACITY ? (int)total : 0;
    float *pcm = normalized_pcm(task, audio, frames);
    Analysis **result = native_analyze(task, out, audio, length, left, right);
    bool applied = false;
    if (pcm && result && valid_analysis(*result, frames, 4)) {
        AcquireSRWLockExclusive(&prediction_lock);
        const char *error = predict(engine, &upgrade.graph, pcm, upgrade.filters, *result, task->lyrics);
        ReleaseSRWLockExclusive(&prediction_lock);
        if (error) OutputDebugStringA(error);
        applied = !error;
    }
    free(pcm);
    if (applied) {
        InterlockedAdd64(&sv_audio2score_frames, length);
        InterlockedIncrement64(&sv_audio2score_windows);
    } else {
        if (task->lyrics) request_native_retry(task);
        InterlockedIncrement64(&sv_audio2score_fallbacks);
    }
    return result;
}

static Notes *decode(AnalysisTask *task, Notes *notes, Analysis *analysis) {
    // Run segmentation and pitch once. Flat's built-in lyric wrapper would
    // select the SV1 network even when fed SV2 features.
    AnalysisTask segmentation = *task;
    segmentation.lyrics = false;
    decode_upgrade(engine, &segmentation, notes, analysis);
    if (task->lyrics && !recognize_lyrics(engine, &upgrade.graph, task, notes, analysis)) {
        InterlockedIncrement64(&sv_audio2score_fallbacks);
        return NULL;
    }
    return notes;
}

__declspec(dllexport) const char *__cdecl sv_plugin_init(const SvPluginContext *ctx) {
    if (!ctx || ctx->abi_version != SV_PLUGIN_ABI_VERSION || ctx->struct_size < sizeof(*ctx) ||
        !ctx->is_verified_flat_111 || !verified_engine(ctx->host_base))
        return "Audio2score requires Synthesizer V Studio Flat 1.11.0b1.";
    engine = ctx->host_base;
    const char *error = load_upgrade(engine, &upgrade);
    if (error) return error;
    native_analyze = (Analyze)(engine + 0x4c8ed0);
    error = install_dialog(ctx, (Worker){analyze, decode});
    if (error) release_upgrade(&upgrade);
    return error;
}
