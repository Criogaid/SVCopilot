#ifndef AUDIO2SCORE_DIALOG_H
#define AUDIO2SCORE_DIALOG_H

#include "flat.h"
#include "sv_plugin.h"

// Flat's value passed by the original settings dialog. The caller releases its language.
typedef struct {
    double low, high, threshold, minimum;
    int count;
    bool round_pitch, lyrics;
    const char *language;
} Settings;
typedef struct { void **items; int capacity, count; } PointerArray;
typedef struct { void **methods; void *document; PointerArray *selection; } Confirmation;

_Static_assert(sizeof(Settings) == 48 && offsetof(Settings, language) == 40, "Flat audio settings");
_Static_assert(sizeof(PointerArray) == 16 && sizeof(Confirmation) == 24, "Flat selection callback");

typedef struct { Analyze analyze; Decode decode; } Worker;

const char *install_dialog(const SvPluginContext *ctx, Worker worker);
bool observe_dialog(void **callback);

#endif
