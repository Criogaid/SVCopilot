/** Singer inventory, database binding and vocal-mode inheritance for Synthesizer V Studio Pro 1.11.0b1. */
#ifndef SV_VOICE_H
#define SV_VOICE_H

#include <stdbool.h>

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

/** Read vocalModeInherited of one group: 1 or 0, or -1 when the host, track or group cannot be verified. UI thread. */
int sv_voice_read_inherited(int track_index, int group_index);

/** malloc-allocated "trackIndex groupIndex inherited(0/1)" lines for every group reference of every track,
    or NULL when the host cannot be read. UI thread only. */
char* sv_voice_inheritance_snapshot(void);

/** 1 when the group, or failing that its track, is bound to a voice database (non-empty name), 0 when
    neither is, -1 when the host cannot be read. UI thread only. */
int sv_voice_group_has_singer(int track_index, int group_index);

typedef struct {
    char name[256];
    float strength;
} SvVocalModeEntry;

/** Read native 1.11.0b1 vocalModeParams entries from a group reference.
    Returns number of entries stored (0..cap), or -1 if unreadable. UI thread only. */
int sv_voice_read_vocal_modes(int track_index, int group_index, SvVocalModeEntry* out, int cap);

typedef struct {
    int track_index;
    int group_index;
} SvTimingTarget;

/**
 * Phoneme timing for one target or an ordered batch (1-based track and group, 1 = main group).
 * Phoneme symbols come from note:getPhonemes() when set, otherwise the host's G2P synthesis result.
 * Durations weight phoneme slots by attributes.dur (default 1.0 per unset slot) across the note span.
 * Read-only. Must run on UI thread.
 */
SvVoiceResult sv_voice_phoneme_timing(const SvTimingTarget* targets, int count, bool batch);

#endif
