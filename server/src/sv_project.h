/** Project saving, opening and audio import for Synthesizer V Studio Pro 1.11.0b1. */
#ifndef SV_PROJECT_H
#define SV_PROJECT_H

#include <stdbool.h>

/** Caller frees text with free(). ok=true yields JSON text; otherwise an error message. */
typedef struct {
    char* text;
    bool ok;
    bool lua_executed;   /* true when host Lua ran (the audio import opens its undo record through Lua) */
} SvProjectResult;

/** Snapshot on the UI thread. other_windows=-1 when no main window was found.
    file_name=NULL when the project cannot be verified or read; on 1.11.0b1 an empty string means the project
    has never been saved, and modified is the host's own unsaved check. Caller frees file_name. */
typedef struct {
    int other_windows;
    bool enabled;
    bool minimized;
    char* file_name;
    bool modified;
} SvProjectStatus;
SvProjectStatus sv_project_status(void);

/** Absolute audio file name of a track's main group on the UI thread: the host keeps names relative to the
 * project folder when it can, and this resolves them. malloc'd UTF-8, or NULL when the track has no audio.
 * Must run on UI thread. */
char* sv_project_audio_path(int track_index);

/** Check a copied UTF-8 path off the UI thread. 1=file, 0=missing or directory, -1=unknown. */
int sv_audio_file_exists(const char* path);

/**
 * Save the open project through the host's own File > Save routine. path=NULL saves to the project's
 * current file. Otherwise path must be an absolute .svp path in an existing folder outside the host's
 * recovery folder; the project then points at it, as after the host's Save As. An existing file other
 * than the current one is replaced only when overwrite is true. When the host writes nothing, the
 * project's previous path and audio file names are restored. A Save As to another folder re-stores every
 * reference's audio file name relative to that folder, or absolute when it is on another drive; the host
 * itself keeps the names relative to the old folder and would lose the audio after the move.
 */
SvProjectResult sv_project_save(const char* path, bool overwrite);

/**
 * Import an audio file as a new audio track appended to the open project, through the host's own
 * File > Import Audio routine, as one undo step. path must be an absolute path to an existing file in a
 * format the host can read. MP3 files are imported as they are; the host's own menu would first offer to
 * convert them to WAV. ok=true yields {"trackIndex":n,"trackName":...,"path":...}. Must run on UI thread.
 */
SvProjectResult sv_project_add_audio_track(const char* path);

/**
 * Queue Edit > Extract Pitch from Audio (command 0x3A0C) on Studio Pro 1.11.0b1.
 * Uses the note editor the host passes into command dispatch. ok=true yields {"started":true}.
 * UI thread.
 */
SvProjectResult sv_project_extract_pitch(void);

/**
 * Run Edit > Reset Pitch under Instant Mode (command 0x3A06) on Studio Pro 1.11.0b1,
 * on the note editor's current group. ok=true yields {"reset":true}. UI thread.
 */
SvProjectResult sv_project_reset_pitch(void);

/**
 * Open a .svp project in place of the open one, through the File > Open button's loader. path must be
 * an absolute path to an existing .svp JSON file. When the open project has unsaved changes (the host's own rule)
 * the call fails unless discard_changes is true. ok=true yields {"path":...,"discardedChanges":bool}.
 * The call fails while another titled window is showing, or while an export is running. Must run on UI thread.
 */
SvProjectResult sv_project_open(const char* path, bool discard_changes);

#endif
