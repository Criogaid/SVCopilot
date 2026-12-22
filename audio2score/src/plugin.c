#include "sv_plugin.h"
#include "flat.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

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
    char reserved[144];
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

static bool verified_engine(uintptr_t base) {
    // The runner also pins the complete on-disk image before starting the dedicated process.
    static const struct { uintptr_t rva; unsigned char code[8]; } sites[] = {
        {0x06dd70, {0x48,0x89,0x5c,0x24,0x18,0x57,0x48,0x83}},
        {0x4c8ed0, {0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x4c}},
        {0x4ce3b0, {0x48,0x8b,0xc4,0x48,0x89,0x50,0x10,0x48}},
        {0x01a9d0, {0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c}},
        {0x1d6140, {0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c}},
        {0x1e5ed0, {0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c}},
        {0x1b0550, {0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74}},
        {0x009ed0, {0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b}},
        {0x2a43d0, {0x48,0x89,0x5c,0x24,0x08,0x57,0x48,0x81}},
        {0x2aa870, {0x48,0x8b,0xc4,0x48,0x89,0x58,0x08,0x48}},
    };
    for (size_t i = 0; i < sizeof(sites) / sizeof(*sites); i++)
        if (memcmp((const void *)(base + sites[i].rva), sites[i].code, sizeof(sites[i].code))) return false;
    return true;
}

static bool valid_analysis(const Analysis *a, int frames, int languages) {
    if (!a || a->length != frames || a->step != FRAME_SECONDS ||
        a->pitch.last - a->pitch.first != frames || a->midi.last - a->midi.first != frames ||
        a->languages.last - a->languages.first != frames) return false;
    for (int j = 0; j < 3; ++j)
        if (a->gates[j].last - a->gates[j].first != frames) return false;
    for (int i = 0; i < frames; i++) {
        const FloatRow *lang = &a->languages.first[i], *pitch = &a->pitch.first[i];
        if (lang->last - lang->first != languages || pitch->last - pitch->first != 3 ||
            !isfinite(a->midi.first[i])) return false;
    }
    return true;
}

static const char *write_notes(const Notes *notes, int frames, int languages) {
    FILE *file = fopen("result.json", "wx");
    if (!file) return "Cannot create result.json in the experiment directory.";
    fprintf(file, "{\"pid\":%lu,\"frames\":%d,\"languages\":%d,\"notes\":[",
            GetCurrentProcessId(), frames, languages);
    int elapsed = 0;
    const char *separator = "";
    const char *error = NULL;
    for (int i = 0; i < notes->count; i++) {
        const Segment *s = &notes->data[i];
        if (s->frames < 0 || s->frames > frames - elapsed || !isfinite(s->duration) ||
            (s->voiced && (!isfinite(s->midi) || s->midi < 0 || s->midi > 127 || s->midi != floor(s->midi)))) {
            error = "Unexpected segment returned by Flat.";
            break;
        }
        if (s->voiced) {
            fprintf(file, "%s{\"start\":%.6f,\"duration\":%.6f,\"pitch\":%d}",
                    separator, elapsed * FRAME_SECONDS, s->duration, (int)s->midi);
            separator = ",";
        }
        elapsed += s->frames;
    }
    fputs("]}\n", file);
    int failed = ferror(file);
    if (fclose(file) || failed) return "Could not write the complete experiment result.";
    return error;
}

static const char *run(uintptr_t base, float *pcm, int frames, const FilterBank bank) {
    Service *service = ((GetService)(base + 0x06dd70))();
    Model *model = service ? service->model : NULL;
    if (!model || !model->root || (uintptr_t)model->root[0] != base + 0xb11b48)
        return "The Flat loader did not return the expected audio2score root.";

    // No file handles or JUCE allocations are transferred. The worker normalizes PCM in place.
    float *channels[] = {pcm, NULL};
    MonoBuffer audio = {.channels = 1, .samples = frames * HOP, .data = channels};
    // A borrowed, non-empty JUCE UTF-8 string, with the 16-byte header used by sv_flat.c.
    // The decoder copies the reference temporarily and releases that copy before returning.
    struct { LONG refs, padding; size_t capacity; char text[12]; } japanese = {0, 0, 12, "japanese"};
    AnalysisTask task = {
        .step = FRAME_SECONDS, .rate = RATE, .window = MAX_FRAMES, .before = 128, .after = 128,
        .end = frames * FRAME_SECONDS, .low = 60, .high = 1000, .threshold = 1.0 - 80.0 / 100,
        .minimum = 0.6, .count = 20, .round_pitch = true, .lyrics = false,
        .language = japanese.text
    };
    Analysis *a = NULL;
    ((Analyze)(base + 0x4c8ed0))(&task, &a, &audio, frames, 0, 0);
    int languages = bank ? 5 : 4;
    const char *error = NULL;
    if (!valid_analysis(a, frames, languages)) error = "Unexpected audio2score output dimensions or pitch.";
    if (!error && bank) error = predict(base, model, pcm, bank, a);
    if (!error) {
        Notes notes = {0};
        ((Decode)(base + 0x4ce3b0))(&task, &notes, a);
        error = write_notes(&notes, frames, languages);
        ((ReleaseNotes)(base + 0x01a9d0))(&notes);
    }
    if (a) ((Destroy)a->methods[0])(a, 1);
    return error;
}

__declspec(dllexport) const char *__cdecl sv_plugin_init(const SvPluginContext *ctx) {
    wchar_t expected[MAX_PATH], actual[MAX_PATH], mode[16];
    DWORD length = GetEnvironmentVariableW(L"SV_A2S_HOST", expected, MAX_PATH);
    if (!length || length >= MAX_PATH || GetModuleFileNameW(NULL, actual, MAX_PATH) != length ||
        _wcsicmp(actual, expected)) return "Only the isolated audio2score experiment may run this plugin.";
    if (!ctx || ctx->abi_version != SV_PLUGIN_ABI_VERSION || ctx->struct_size < sizeof(*ctx) ||
        !ctx->is_verified_flat_111 || !verified_engine(ctx->host_base))
        return "The experiment requires the verified Flat 1.11.0b1 engine.";
    length = GetEnvironmentVariableW(L"SV_A2S_MODE", mode, 16);
    if (!length || length >= 16 || (wcscmp(mode, L"sv1") && wcscmp(mode, L"prototype")))
        return "Expected SV_A2S_MODE=sv1 or prototype.";
    static FilterBank bank;
    bool prototype = !wcscmp(mode, L"prototype");
    if (prototype) {
        FILE *filters = fopen("filters.f32", "rb");
        if (!filters) return "Missing filters.f32.";
        bool ok = fread(bank, 1, sizeof(bank), filters) == sizeof(bank) && fgetc(filters) == EOF && !ferror(filters);
        fclose(filters);
        if (!ok) return "Expected a 72 by 513 float filter bank.";
    }
    FILE *input = fopen("input.f32", "rb");
    if (!input) return "Missing input.f32.";
    static float pcm[MAX_FRAMES * HOP + 16];
    size_t bytes = fread(pcm, 1, sizeof(pcm), input);
    bool ok = !ferror(input) && bytes <= MAX_FRAMES * HOP * sizeof(float) && bytes % (HOP * sizeof(float)) == 0;
    fclose(input);
    if (!ok || bytes < RATE * sizeof(float)) return "Expected 1 to 5.12 seconds in complete 5 ms frames.";
    return run(ctx->host_base, pcm, (int)(bytes / sizeof(float) / HOP), prototype ? bank : NULL);
}
