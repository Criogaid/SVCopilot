/** Native singer inventory, database binding and vocal-mode inheritance for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_VOICE_H
#define SV_VOICE_H

#include <stdbool.h>
#include <stddef.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
} SvVoiceResult;

/** List installed local singers (with their vocal-mode names) and each track's effective bound database. Must run on UI thread. */
SvVoiceResult sv_voice_list_singers(void);

/**
 * Bind a singer database onto a 1-based trackIndex and 1-based groupIndex (1 = track main reference)
 * with undo support. Pass has_language_override=true to override languageOverride. Must run on UI thread.
 */
SvVoiceResult sv_voice_set_singer(int track_index, int group_index, const char* singer_name,
                                  bool has_language_override, const char* language_override);

/**
 * Read or set NoteGroupReference vocalModeInherited on a 1-based trackIndex. group_index=0 lists every
 * group of the track; otherwise it addresses one group (1 = main). inherited=-1 only reads; 0/1 sets the
 * flag as one undo step and broadcasts the change. Must run on UI thread.
 */
SvVoiceResult sv_voice_vocal_mode_inheritance(int track_index, int group_index, int inherited);

/**
 * Apply the vocal-mode inheritance changes an sv_eval script requested through SVMCP.setVocalModeInherited.
 * lines holds one "trackIndex groupIndex inherited(0/1)" request per line, resolved by the script wrapper
 * right after the script returned. Every request is validated before the first write; the writes join the
 * undo record that is currently open instead of starting a new one. ok=true yields {"requested":n,"changed":m}.
 * Must run on UI thread, right after the script.
 */
SvVoiceResult sv_voice_apply_deferred_inheritance(const char* lines);

/** 1-based index of the one track with exactly this name; 0 when none has it, -2 when several do, -1 when the
    host cannot be read. UI thread only. */
int sv_voice_track_index(const char* name);

/** Copies the name of a 1-based track as UTF-8; false when there is no such track. UI thread only. */
bool sv_voice_track_name(int track_index, char* out, size_t capacity);

/** Number of tracks in the open project, or -1 when the host is not verified or unreadable. UI thread. */
int sv_voice_track_count(void);

/** The host's group reference object of a 1-based track and group (1 = the track's main group), or NULL. UI thread. */
void* sv_voice_group_ref(int track_index, int group_index);

/** malloc-allocated "trackIndex groupIndex inherited(0/1)" lines for every group reference of every track,
    or NULL when the host cannot be read. UI thread only. */
char* sv_voice_inheritance_snapshot(void);

typedef struct {
    int track_index;
    int group_index;
} SvTimingTarget;

/** Project seconds; only notes sounding inside are returned. */
typedef struct {
    double start;
    double end;
} SvTimingRange;

/**
 * Synthesized phoneme timing for one target or an ordered batch (1-based track and group, 1 = main group), read
 * from the host's synthesis results: per note its group-local onset/duration in blicks, its start/end on the
 * project timeline in seconds and each phoneme's start/end in seconds (null while the note is not computed).
 * With range (or NULL for everything), only notes whose span or phonemes overlap it, each with its 1-based index
 * in the group, plus the group's noteCount; pending then counts the returned notes only. Read-only. Must run on UI thread.
 */
SvVoiceResult sv_voice_phoneme_timing(const SvTimingTarget* targets, int count, bool batch,
                                      const SvTimingRange* range);

/** The host's shared empty juce::String text, or NULL when the host string helpers are not verified. */
const char* sv_host_empty_string(void);

/**
 * New host juce::String text holding a copy of the UTF-8 text (the shared empty text for ""), owned by the
 * caller as one reference, or NULL when the host string helpers are not verified. UI thread.
 */
const char* sv_host_string_from_utf8(const char* text);

#endif
