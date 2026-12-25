/** WAV copies of audio files that Synthesizer V Studio 2 Pro 2.3.1.0 places wrongly, refuses or crashes on. */
#ifndef SV_AUDIO_H
#define SV_AUDIO_H

#include <stdbool.h>

/** Caller frees with sv_audio_release(). error set: import nothing. path set: import this WAV instead of the
    requested file. Neither: import the requested file as it is (its own errors included). */
typedef struct {
    char* path;          /* UTF-8 */
    const char* error;   /* static text */
    const char* note;    /* static text about the copy, or NULL */
    bool created;        /* false when an identical WAV was already there */
} SvAudioCopy;

/**
 * Decode the file to a 32-bit float WAV beside it when the host needs one:
 *   - MP3: the host keeps the encoder delay that the file's own tag says to skip, and starting in the middle
 *     lands up to a few hundred ms off;
 *   - Windows Media (.wma .wmv .asf .wm): importing one crashed the host;
 *   - .m4a .mp4 .aac .webm: the host has no reader for them.
 * An .ogg file that holds Opus is an error, because the host imports it as silence. Existing files are never
 * replaced: the copy is NAME.wav, or NAME (2).wav and so on when that name holds other content. Takes a while;
 * call it off the UI thread.
 */
SvAudioCopy sv_audio_copy(const char* path);

/** Free the copy's path; discard=true also deletes the WAV if this call created it. */
void sv_audio_release(SvAudioCopy* copy, bool discard);

#endif
