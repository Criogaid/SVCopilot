/** Native singer inventory and database binding for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_VOICE_H
#define SV_VOICE_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvVoiceResult;

/** List installed local singers and each track's effective bound database. Must run on UI thread. */
SvVoiceResult sv_voice_list_singers(void);

/**
 * Bind a singer database onto a 1-based trackIndex and 1-based groupIndex (1 = track main reference)
 * with undo support. Pass has_language_override=true to override languageOverride. Must run on UI thread.
 */
SvVoiceResult sv_voice_set_singer(int track_index, int group_index, const char* singer_name,
                                  bool has_language_override, const char* language_override);

#endif
