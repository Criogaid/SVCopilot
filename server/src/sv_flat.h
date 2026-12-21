/** Shared 1.11.0b1 helpers. Callers still pin every host field they use. */
#ifndef SV_FLAT_H
#define SV_FLAT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/** Verified 1.11.0b1 host. False when sv_host_verify failed. */
bool sv_flat_active(void);

/** Disable the host's startup auto-recovery prompt and modal AlertWindow popups. Idempotent. */
void sv_flat_suppress_popups(void);

/** String allocator, empty sentinel and free thunk match the verified bytes. */
bool sv_flat_strings_ready(void);

const char* sv_flat_empty(void);
/** A host juce::String, or the empty sentinel for an empty input. NULL if allocation fails. */
const char* sv_flat_from_utf8(const char* text);
void sv_flat_release(const char* text);

/** The single open document, or NULL. */
void* sv_flat_document(void);
/** That document's project (document +0x2648), or NULL. */
uint8_t* sv_flat_project(void);

bool sv_flat_bytes(uint32_t rva, const uint8_t* expected, size_t size);

/**
 * Tracks at project +0xA8 / count +0xB4. The caller has to have matched those loads.
 * Names are juce::String at track +0x30.
 */
bool sv_flat_tracks(void*** tracks, int32_t* count);
bool sv_flat_copy_text(const char* src, char* dst, size_t cap);
/** 1-based index, 0 if none, -2 if several, -1 if the project cannot be read. */
int sv_flat_track_index(const char* name);
/**
 * Slot of the audio file name on a track's reference (1 = main group, 2.. = extra references): a host
 * juce::String, relative to the project folder when the host stored it that way. NULL for note groups and
 * unreadable references. The slot stays valid while the track is not edited.
 */
const char** sv_flat_audio_name_slot(uint8_t* track, int group_index);
/** 1 for the main group plus the extra references; 0 when the track cannot be read. */
int sv_flat_group_count(uint8_t* track);

#endif
