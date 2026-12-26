/** Native project saving, opening and audio import for Synthesizer V Studio 2 Pro 2.3.1.0. */
#ifndef SV_PROJECT_H
#define SV_PROJECT_H

#include <stdbool.h>
#include <wchar.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
    bool lua_executed;   /* true when host Lua ran (the audio import opens its undo record through Lua) */
} SvProjectResult;

/** Resolve an absolute UTF-8 path into full. NULL on success, else an error message (not_absolute for a relative
    path). full and scratch hold SV_PATH_CHARS each. */
#define SV_PATH_CHARS 32768
const char* sv_path_absolute(const char* requested, wchar_t* full, wchar_t* scratch, const char* not_absolute);

/** Snapshot on the UI thread. other_windows=-1 when no main window was found.
    file_name=NULL when the project cannot be verified or read. Caller frees file_name. */
typedef struct {
    int other_windows;
    bool enabled;
    bool minimized;
    char* file_name;
    bool modified;
} SvProjectStatus;
SvProjectStatus sv_project_status(void);

/** UI thread: write the current undo position and transaction mark as JSON.
    Returns out on success, NULL if the document or history cannot be verified. */
const char* sv_project_undo_state(char* out, size_t capacity);

/** Resolved audio file name on the UI thread, or NULL if unknown. Caller frees the result. */
char* sv_project_audio_path(int track_index);

/** Check a copied UTF-8 path off the UI thread. 1=file, 0=missing or directory, -1=unknown. */
int sv_audio_file_exists(const char* path);

/**
 * Save the open project through the host's own File > Save routine. path=NULL saves to the project's
 * current file. Otherwise path must be an absolute .svp path in an existing folder outside the host's
 * recovery folder; the project then points at it, as after the host's Save As. An existing file other
 * than the current one is replaced only when overwrite is true. When the host writes nothing, the
 * project's previous path and any rebased audio references are restored. ok=true yields {"path":...,"savedAs":bool}. Must run on UI thread.
 */
SvProjectResult sv_project_save(const char* path, bool overwrite);

/**
 * Import an audio file as a new audio track appended to the open project, through the host's own
 * File > Import Audio routine, as one undo step. path must be an absolute path to an existing file in a
 * format the host can read; formats it handles badly go through sv_audio_copy() first. ok=true yields
 * {"trackIndex":n,"trackName":...,"path":...}, plus "convertedFrom" and "note" when those are not NULL.
 * Must run on UI thread.
 */
SvProjectResult sv_project_add_audio_track(const char* path, const char* converted_from, const char* note);

/**
 * Start the host's own Voice-to-MIDI conversion (Extract Notes from Audio) on the audio of one audio track, with the
 * settings of the host's "Voice-to-MIDI Conversion" dialog: language "" (Auto), "english", "mandarin" or "japanese";
 * sensitivity 0..100 (the dialog's Note Detection Sensitivity); round_pitch and lyrics (its two switches). "Transfer
 * pitch onto converted notes" and "Multi-threaded analysis" follow the dialog's saved settings. The host works in
 * the background and then appends a new track; *tracks_before receives the track count to poll against. ok=true with
 * text=NULL once started. Must run on UI thread.
 */
SvProjectResult sv_project_extract_notes(int track_index, const char* language, double sensitivity,
                                         bool round_pitch, bool lyrics, int* tracks_before);

/** ok=false with text=NULL while the host has not appended a track yet; otherwise JSON {"tracks":[...]} describing
    the appended tracks (or an error). The host places the notes as if the audio started at the project start, so the
    new groups are moved later by source_track's audio offset (one more undo step). Must run on UI thread. */
SvProjectResult sv_project_extract_notes_poll(int tracks_before, int source_track);

/** How to answer the host's question about groups with many short silences or overlapping notes, which it asks
    while loading a file. The values are the host's own answer codes. */
typedef enum {
    SV_NOTE_CLEANUP_ASK = 0,     /* let the host ask the user ("Cancel" is the host's own answer 0) */
    SV_NOTE_CLEANUP_CLEAN = 1,   /* "Clean it up automatically." */
    SV_NOTE_CLEANUP_KEEP = 2     /* "I will process it manually.": the notes stay as in the file */
} SvNoteCleanup;

/**
 * From now on, files the user opens or imports in the host stay as they are instead of the host asking: the question
 * above is answered with SV_NOTE_CLEANUP_KEEP however a project is opened (sv_project_open overrides it for its own
 * open), and an MP3 is imported without offering to convert it to WAV. Returns NULL, or why the host still asks one
 * of them. Call it once, from any thread, when the host's own code runs but before it loads a project.
 */
const char* sv_project_import_unchanged(void);

/** State of an open the host has not finished yet (owned by the caller, released by poll or abandon). */
typedef struct {
    void* document;
    void* previous_project;
    char* path_utf8;
    bool discarded_changes;
    long long legacy_version;   /* the file's version when the host converts it (older format), else -1 */
    int quiet_polls;            /* checks in a row with neither a host question shown nor a new project */
    SvNoteCleanup note_cleanup;
    struct yyjson_mut_doc* lost_voices;   /* version-1 track voices the conversion drops (an array), or NULL */
} SvProjectOpenWait;

/**
 * Open a .svp project in place of the open one, through the host's own File > Open Recent routine. path must be
 * an absolute path to an existing .svp JSON file. When the open project has unsaved changes (the host's own rule)
 * the call fails unless discard_changes is true. ok=true yields {"path":...,"discardedChanges":bool}, and the new
 * project counts as saved. A Synthesizer V Studio 1 file is converted by the host after it asks the user, and
 * opens untitled and unsaved: the result then adds "converted":true and a note, and "lostTrackVoices" when the
 * conversion dropped track voice settings (see the note for where they belong). When loading finds groups where
 * more than 10% of the notes overlap the next note or end at most 1/32 note before it, the host asks how to handle
 * them; unless note_cleanup is SV_NOTE_CLEANUP_ASK that question is answered with note_cleanup and the result adds
 * "noteCleanup":{"answer","groups","note"}. A cleaned project counts as unsaved. The call fails while the host shows
 * a window besides its main one. ok=false with text=NULL means the host is still busy with the file, typically
 * waiting for an answer in its window: call sv_project_open_poll on the UI thread until it returns text, or
 * sv_project_open_abandon. Must run on UI thread.
 */
SvProjectResult sv_project_open(const char* path, bool discard_changes, SvNoteCleanup note_cleanup,
                                SvProjectOpenWait* wait);

/** Check an unfinished open again; with last=true an unfinished open becomes an error. Must run on UI thread. */
SvProjectResult sv_project_open_poll(SvProjectOpenWait* wait, bool last);

/** Release an unfinished open without checking it again (any thread). */
void sv_project_open_abandon(SvProjectOpenWait* wait);

#endif
