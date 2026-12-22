// Exercise the same post-confirmation path as the menu, in a PID-bound test host.
#define sv_plugin_init init_plugin
#include "../src/plugin.c"
#undef sv_plugin_init
#include "sv_flat.h"
#include <stdio.h>

static const char *start_test(int count, bool lyrics, const char *language) {
    void **tracks;
    int n;
    if (!sv_flat_tracks(&tracks, &n) || count < 2 || count > 8 || n != count + 1)
        return "Invalid track range.";
    void *clips[8];
    for (int i = 0; i < count; i++) {
        uint8_t *track = tracks[i + 1];
        if (!sv_flat_audio_name_slot(track, 1)) return "Expected an audio track.";
        clips[i] = track + 0x228;
    }
    PointerArray refs = {clips, count, count};
    void *outer[10] = {(void *)(engine + 0xb19160)};
    void *handler[22] = {(void *)(engine + 0xb19318)};
    outer[8] = handler;
    Confirmation *call = (Confirmation *)(handler + 14);
    *call = (Confirmation){(void **)(engine + 0xb06d58), sv_flat_document(), &refs};
    if (observe_dialog(outer)) return "Accepted an incomplete settings handler.";
    handler[21] = call;
    if (!observe_dialog(outer) || observe_dialog(outer)) return "Expected exactly one attachment.";
    Settings settings = {60, 1000, 1.0 - 80.0 / 100, 0.6, 20, true, lyrics,
                         sv_flat_from_utf8(!strcmp(language, "auto") ? "" : language)};
    if (!settings.language) return "Could not allocate the language string.";
    ((void (*)(Confirmation *, Settings *))call->methods[2])(call, &settings);
    sv_flat_release(settings.language);
    return NULL;
}

static void CALLBACK run_test(HWND window, UINT message, UINT_PTR timer, DWORD now) {
    (void)window;
    (void)message;
    (void)now;
    static enum { WAIT_START, WAIT_UNDO, WAIT_REDO } stage;
    if (stage != WAIT_START) {
        bool undo = stage == WAIT_UNDO;
        if (GetFileAttributesW(undo ? L"a2s-undo" : L"a2s-redo") == INVALID_FILE_ATTRIBUTES) return;
        if (undo) stage = WAIT_REDO;
        else KillTimer(NULL, timer);
        // Edit > Undo / Redo on this fixture's own document (commands 0x1001 / 0x1002).
        uint8_t *document = sv_flat_document();
        typedef bool (*HistoryStep)(void *);
        HistoryStep step = (HistoryStep)(engine + (undo ? 0x7fc6f0 : 0x7fc560));
        bool ok = document && step(document + 0x58);
        FILE *file = fopen("counts.tmp", "w");
        if (!file) return;
        fprintf(file, "%d %lld %lld %lld\n", ok, sv_audio2score_windows,
                sv_audio2score_frames, sv_audio2score_fallbacks);
        if (!fclose(file)) rename("counts.tmp", undo ? "a2s-undone" : "a2s-redone");
        return;
    }
    FILE *signal = fopen("a2s-start", "r");
    if (!signal) return;
    unsigned long pid = 0;
    int count = 0, lyrics = 0;
    char language[16];
    int fields = fscanf(signal, "%lu %d %d %15s", &pid, &count, &lyrics, language);
    fclose(signal);
    if (fields != 4 || pid != GetCurrentProcessId()) return;
    stage = WAIT_UNDO;
    const char *error = start_test(count, lyrics != 0, language);
    if (error) {
        FILE *file = fopen("a2s-error", "w");
        if (file) {
            fputs(error, file);
            fclose(file);
        }
        KillTimer(NULL, timer);
    }
}

__declspec(dllexport) const char *__cdecl sv_plugin_init(const SvPluginContext *ctx) {
    wchar_t expected[MAX_PATH], current[MAX_PATH];
    DWORD n = GetEnvironmentVariableW(L"SV_A2S_HOST", expected, MAX_PATH);
    if (!n || n >= MAX_PATH || GetModuleFileNameW(NULL, current, MAX_PATH) != n || _wcsicmp(expected, current))
        return "Run this fixture in the isolated audio2score host only.";
    UINT_PTR timer = SetTimer(NULL, 0, 100, run_test);
    if (!timer) return "Cannot schedule the extraction fixture.";
    const char *error = init_plugin(ctx);
    if (error) KillTimer(NULL, timer);
    return error;
}
