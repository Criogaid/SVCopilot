/**
 * Project saving, opening and audio import for Synthesizer V Studio Pro 1.11.0b1.
 *
 * The official SV.* Lua API can neither save or open a project nor create audio tracks.
 * This module calls the host's own routines on the UI thread:
 *   - File > Save. Save As exchanges the project path and calls Document::save. It does not
 *     rewrite audio references.
 *   - File > Import Audio. An undo record is opened first through SV:getProject():newUndoRecord().
 *   - File > Open. The loader is the button's own function. noteCleanup is not answered here.
 * Extract Notes stays refused: the dialog that fills the converter's default numbers is obfuscated.
 * The audio-source field used to resolve an audio track's path is not pinned, so sv_project_audio_path
 * returns NULL.
 */
#include <windows.h>
#include <shlwapi.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <wctype.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_voice.h"
#include "sv_project.h"
#include "sv_render.h"
#include "sv_flat.h"

#define PATH_MAX_UTF8       32768
#define OPEN_MAX_FILE_BYTES (512u * 1024u * 1024u)
/* Older .svp files go through the host's own conversion. The tool only checks that the file is a project. */
#define OPEN_CURRENT_FORMAT_VERSION 180
#define WINDOW_TITLE_UTF8 384

static SvProjectResult project_error(const char* message) {
    SvProjectResult r = { _strdup(message), false, false };
    return r;
}

static bool host_string_to_wide(const char* text, wchar_t* out, int cap) {
    char* utf8 = malloc(PATH_MAX_UTF8);
    if (!utf8) return false;
    bool terminated = false;
    for (size_t n = 0; n < PATH_MAX_UTF8 && sv_host_readable(text + n, 1); n++) {
        utf8[n] = text[n];
        if (!text[n]) { terminated = true; break; }
    }
    bool ok = terminated && MultiByteToWideChar(CP_UTF8, 0, utf8, -1, out, cap) > 0;
    free(utf8);
    return ok;
}

static bool same_path(const wchar_t* a, const wchar_t* b) {
    return CompareStringOrdinal(a, -1, b, -1, TRUE) == CSTR_EQUAL;
}

static bool has_svp_extension(const wchar_t* path) {
    size_t n = wcslen(path);
    return n > 4 && CompareStringOrdinal(path + n - 4, 4, L".svp", 4, TRUE) == CSTR_EQUAL;
}

/* Resolve the caller's UTF-8 path, which must be absolute, into full; NULL on success, else the error. */
static const char* resolve_absolute(const char* requested, wchar_t* full, wchar_t* scratch, const char* not_absolute) {
    const int cap = PATH_MAX_UTF8;
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, requested, -1, scratch, cap)) {
        return "Invalid arguments: \"path\" is not valid UTF-8 or is too long.";
    }
    bool absolute = (iswalpha(scratch[0]) && scratch[1] == L':' && (scratch[2] == L'\\' || scratch[2] == L'/'))
                    || (scratch[0] == L'\\' && scratch[1] == L'\\') || (scratch[0] == L'/' && scratch[1] == L'/');
    if (!absolute) return not_absolute;
    DWORD n = GetFullPathNameW(scratch, (DWORD)cap, full, NULL);
    if (n == 0 || n >= (DWORD)cap) return "Invalid arguments: \"path\" could not be resolved to a full path.";
    return NULL;
}

static bool file_time(const wchar_t* path, bool* is_dir, FILETIME* written) {
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (!GetFileAttributesExW(path, GetFileExInfoStandard, &data)) return false;
    *is_dir = (data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
    *written = data.ftLastWriteTime;
    return true;
}

int sv_audio_file_exists(const char* path) {
    if (!path) return -1;
    int size = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, NULL, 0);
    wchar_t* wide = size ? malloc((size_t)size * sizeof(*wide)) : NULL;
    if (!wide) return -1;
    int exists = -1;
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, -1, wide, size)) {
        DWORD attributes = GetFileAttributesW(wide);
        if (attributes != INVALID_FILE_ATTRIBUTES) exists = !(attributes & FILE_ATTRIBUTE_DIRECTORY);
        else {
            DWORD error = GetLastError();
            if (error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND) exists = 0;
        }
    }
    free(wide);
    return exists;
}



void sv_host_string_release(const char* text) {
    if (!sv_host_verify()) sv_flat_release(text);
}

static char* wide_to_utf8(const wchar_t* text) {
    int size = WideCharToMultiByte(CP_UTF8, 0, text, -1, NULL, 0, NULL, NULL);
    char* out = size > 0 ? malloc((size_t)size) : NULL;
    if (out && !WideCharToMultiByte(CP_UTF8, 0, text, -1, out, size, NULL, NULL)) {
        free(out);
        out = NULL;
    }
    return out;
}

/* Run a short Lua snippet and parse its JSON result; NULL (with *ran set) on failure. */
static yyjson_doc* run_lua_json(const char* source, bool* ran) {
    SvLuaResult lua = sv_lua_run(source, NULL, NULL);
    *ran = *ran || lua.executed;
    free(lua.deferred);
    yyjson_doc* parsed = lua.ok && lua.text ? yyjson_read(lua.text, strlen(lua.text), 0) : NULL;
    free(lua.text);
    return parsed;
}

typedef struct {
    HWND windows[32];
    int count;
} WindowScan;

static BOOL CALLBACK collect_titled_window(HWND window, LPARAM param) {
    WindowScan* scan = (WindowScan*)param;
    if (IsWindowVisible(window) && GetWindowTextLengthW(window) > 0 && scan->count < 32) {
        scan->windows[scan->count++] = window;
    }
    return TRUE;
}

static long long window_area(HWND window) {
    WINDOWPLACEMENT placement = { .length = sizeof(placement) };
    if (!GetWindowPlacement(window, &placement)) return 0;
    const RECT* r = &placement.rcNormalPosition;
    return (long long)(r->right - r->left) * (r->bottom - r->top);
}

/* The main window is the largest titled top-level window of this UI thread. Skip untitled drop shadows. */
static int scan_windows(WindowScan* scan) {
    scan->count = 0;
    EnumThreadWindows(GetCurrentThreadId(), collect_titled_window, (LPARAM)scan);
    int main = 0;
    for (int i = 1; i < scan->count; i++) {
        if (window_area(scan->windows[i]) > window_area(scan->windows[main])) main = i;
    }
    return main;
}

static bool host_dialog_shown(char* title) {
    WindowScan scan;
    int main = scan_windows(&scan);
    if (scan.count < 2) return false;
    wchar_t wide[128];
    GetWindowTextW(scan.windows[main == 0 ? 1 : 0], wide, 128);
    if (!WideCharToMultiByte(CP_UTF8, 0, wide, -1, title, WINDOW_TITLE_UTF8, NULL, NULL)) title[0] = '\0';
    return true;
}

/* A version-1 project keeps voice settings (loudness, tension, ..., vocal mode) on each track's main reference,
   and the track's other groups use them for whatever they do not set. The host's conversion (with either answer to
   its question) copies them into those other groups, but resets the main reference and leaves them out of the
   groups it creates for the main group's notes, which it names after the track ("<track> 1", "<track> 2", ...).
   Lists them per track in the form NoteGroupReference:setVoice takes, or returns NULL when no track has any. */
static yyjson_mut_doc* legacy_track_voices(yyjson_val* tracks) {
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* list = yyjson_mut_arr(out);
    if (!list) {
        yyjson_mut_doc_free(out);
        return NULL;
    }
    yyjson_mut_doc_set_root(out, list);
    size_t i, count, k, keys;
    yyjson_val *track, *key, *val;
    yyjson_arr_foreach(tracks, i, count, track) {
        yyjson_val* voice = yyjson_obj_get(yyjson_obj_get(track, "mainRef"), "voice");
        yyjson_val* notes = yyjson_obj_get(yyjson_obj_get(track, "mainGroup"), "notes");
        if (!yyjson_is_obj(voice) || yyjson_arr_size(notes) == 0) continue;   /* no new groups to restore */
        yyjson_mut_val* settings = yyjson_mut_obj(out);
        yyjson_obj_foreach(voice, k, keys, key, val) {
            if (strncmp(yyjson_get_str(key), "param", 5) == 0 && yyjson_is_num(val)) {
                yyjson_mut_obj_add(settings, yyjson_val_mut_copy(out, key), yyjson_val_mut_copy(out, val));
            }
        }
        /* Version 1 stores one strength per mode; version 2 splits it into pitch, timbre and pronunciation, and the
           host's conversion of the other groups sets all three to it. Modes only apply when not inherited. */
        yyjson_val* modes = yyjson_obj_get(voice, "vocalModeParams");
        bool own_modes = yyjson_is_false(yyjson_obj_get(voice, "vocalModeInherited")) && yyjson_obj_size(modes) > 0;
        if (own_modes) {
            yyjson_mut_val* converted = yyjson_mut_obj_add_obj(out, settings, "vocalModeParams");
            yyjson_obj_foreach(modes, k, keys, key, val) {
                yyjson_mut_val* mode = yyjson_val_mut_copy(out, val);
                if (yyjson_is_num(val)) {
                    mode = yyjson_mut_obj(out);
                    yyjson_mut_obj_add_real(out, mode, "pitch", yyjson_get_num(val));
                    yyjson_mut_obj_add_real(out, mode, "timbre", yyjson_get_num(val));
                    yyjson_mut_obj_add_real(out, mode, "pronunciation", yyjson_get_num(val));
                }
                yyjson_mut_obj_add(converted, yyjson_val_mut_copy(out, key), mode);
            }
        }
        if (yyjson_mut_obj_size(settings) == 0) continue;
        yyjson_mut_val* entry = yyjson_mut_arr_add_obj(out, list);
        yyjson_mut_obj_add_uint(out, entry, "trackIndex", i + 1);
        yyjson_mut_obj_add_val(out, entry, "trackName", yyjson_val_mut_copy(out, yyjson_obj_get(track, "name")));
        yyjson_mut_obj_add_val(out, entry, "voice", settings);
        if (own_modes) yyjson_mut_obj_add_bool(out, entry, "vocalModeInherited", false);
    }
    if (yyjson_mut_arr_size(list) == 0) {
        yyjson_mut_doc_free(out);
        return NULL;
    }
    return out;
}

/* Whether the file holds a JSON object with a "tracks" array, as every .svp does; its integer "version" goes to
   *version (-1 when absent), and for a version-1 file the track voices the conversion drops go to *lost_voices
   (NULL when none). The host pads files with NULs. */
static const char* svp_problem(const wchar_t* path, int64_t* version, yyjson_mut_doc** lost_voices) {
    *version = -1;
    *lost_voices = NULL;
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING,
                              FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return "The project file cannot be read.";
    LARGE_INTEGER size;
    char* data = NULL;
    DWORD got = 0;
    bool read = GetFileSizeEx(file, &size) && size.QuadPart > 0 && size.QuadPart <= OPEN_MAX_FILE_BYTES
                && (data = malloc((size_t)size.QuadPart)) != NULL
                && ReadFile(file, data, (DWORD)size.QuadPart, &got, NULL) && got == (DWORD)size.QuadPart;
    CloseHandle(file);
    if (!read) {
        free(data);
        return "The project file is empty, too large or cannot be read.";
    }
    size_t n = got;
    while (n > 0 && data[n - 1] == '\0') n--;
    yyjson_doc* json = yyjson_read(data, n, 0);
    free(data);
    yyjson_val* root = yyjson_doc_get_root(json);
    bool ok = yyjson_is_obj(root) && yyjson_is_arr(yyjson_obj_get(root, "tracks"));
    yyjson_val* version_val = ok ? yyjson_obj_get(root, "version") : NULL;
    if (yyjson_is_int(version_val)) *version = yyjson_get_sint(version_val);
    if (*version >= 0 && *version < OPEN_CURRENT_FORMAT_VERSION) {
        *lost_voices = legacy_track_voices(yyjson_obj_get(root, "tracks"));
    }
    yyjson_doc_free(json);
    return ok ? NULL : "The file is not a Synthesizer V project (.svp JSON with a \"tracks\" list).";
}

/* ---- 1.11.0b1 save, open and audio import ---- */

#define FLAT_RVA_SAVE      0x003f4ca0u
#define FLAT_RVA_SETTINGS  0x003fcbf0u
#define FLAT_RVA_CHILD     0x007f14b0u
#define FLAT_RVA_COMPARE   0x007f3590u
#define FLAT_RVA_PROJECT   0x003f4cbcu
#define FLAT_RVA_FILE      0x003f4d4cu
#define FLAT_RVA_IMPORT    0x003f3700u
#define FLAT_PROJECT_FILE  0x0118u

#define FLAT_RVA_OPEN           0x003edef0u
#define FLAT_RVA_OPEN_SVP       0x003ee1a6u
#define FLAT_RVA_OPEN_RELEASE   0x003ee1cfu
#define FLAT_RVA_UNSAVED        0x003f6840u
#define FLAT_RVA_UNSAVED_MARK   0x003f6852u

static const char FLAT_PROJECT_BYTES[] =
    "Host code at a 1.11.0b1 project save or import location does not match the verified bytes.";
static const char FLAT_OPEN_BYTES[] =
    "Host code at a 1.11.0b1 project open location does not match the verified bytes.";
static const char FLAT_EXTRACT_UNVERIFIED[] =
    "sv_extract_notes is not verified on Synthesizer V Studio Pro 1.11.0b1.";

static const uint8_t BYTES_FLAT_SAVE[] = {
    0x40,0x55,0x53,0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57,0x48,0x8d,0x6c
};
static const uint8_t BYTES_FLAT_SETTINGS[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57,
    0x48,0x81,0xec,0x90,0x04,0x00,0x00
};
static const uint8_t BYTES_FLAT_CHILD[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x55,0x57,0x41,0x54,0x41,0x56,
    0x41,0x57,0x48,0x8b,0xec,0x48
};
static const uint8_t BYTES_FLAT_COMPARE[] = {
    0x48,0x83,0xec,0x28,0x4c,0x8b,0xd1,0x48,0x8b,0xc2,0x45,0x33,0xc9,0x0f,0x1f,0x00,
    0x44,0x0f,0xb6,0x00
};
static const uint8_t BYTES_FLAT_PROJECT[] = { 0x4c,0x8b,0xb9,0x48,0x26,0x00,0x00 };
static const uint8_t BYTES_FLAT_FILE[] = { 0x49,0x8d,0x8f,0x18,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_IMPORT[] = {
    0x48,0x89,0x54,0x24,0x10,0x53,0x56,0x57,0x48,0x83,0xec,0x20,0x48,0x8b,0xf2,0x48,
    0x8b,0xf9,0x48,0x8b,0x01,0x48,0x8b,0x98,0x48,0x26,0x00,0x00
};
/* Open loader through `mov r12, rcx` is later; this prefix has no RIP-relative displacement. */
static const uint8_t BYTES_FLAT_OPEN[] = {
    0x48,0x89,0x5c,0x24,0x18,0x55,0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57,
    0x48,0x8d,0x6c,0x24,0xd9,0x48,0x81,0xec,0xe0,0x00,0x00,0x00
};
/* .svp/.s5p arm: r8 = pair[1], rdx = path slot, rcx = pair[0] (the Document), call the loader. */
static const uint8_t BYTES_FLAT_OPEN_SVP[] = {
    0x4d,0x8b,0x44,0x24,0x08,0x48,0x8d,0x55,0xb7,0x49,0x8b,0x0c,0x24,0xe8,0x38,0x75,
    0x00,0x00
};
/* Releases the caller's path String. The loader must still consume it. */
static const uint8_t BYTES_FLAT_OPEN_RELEASE[] = { 0x49,0x8b,0x0e,0x48,0x83,0xe9,0x10 };
/* push rbx; sub rsp, 20h; mov rbx, rcx. The following call is the "should we ask?" helper. */
static const uint8_t BYTES_FLAT_UNSAVED[] = { 0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9 };
/* Current undo mark against Document+0x2660. Same offsets the New command compares. */
static const uint8_t BYTES_FLAT_UNSAVED_MARK[] = {
    0x48,0x63,0x8b,0xcc,0x00,0x00,0x00,0x8d,0x41,0xff,0x3b,0x83,0xa4,0x00,0x00,0x00,
    0x73,0x17,0x48,0x8b,0x83,0x98,0x00,0x00,0x00,0x48,0x8b,0x44,0xc8,0xf8,0x48,0x85,
    0xc0,0x74,0x06,0x48,0x8b,0x40,0x18,0xeb,0x02,0x33,0xc0,0x48,0x39,0x83,0x60,0x26,
    0x00,0x00
};

typedef void (*FlatSaveFn)(void* document);
typedef void (*FlatSettingsFn)(const char** out);
typedef void (*FlatChildFn)(const char** base, const char** out, const char* child);
typedef uint8_t (*FlatCompareFn)(const char** file, const char* other);
typedef void (*FlatImportFn)(void** document, const char** file);
typedef void (*FlatOpenFn)(void** document_and_unused, const char** file);
/* The host helper also takes a UI object in rdx and reads [rdx+0x208]. Calling it with rdx clear crashes.
   The mark compare below is the same one that helper returns into: current undo entry +0x18 vs Document+0x2660.
   Save writes that mark back to +0x2660. Open replaces the project and leaves the old mark, so a file just
   loaded compares as unsaved. flat_project_mark_saved does the store save does. */
static bool flat_undo_mark(const uint8_t* doc, uintptr_t* mark) {
    *mark = 0;
    if (!doc || !sv_host_readable(doc + 0x98, sizeof(void*))
        || !sv_host_readable(doc + 0xa4, sizeof(uint32_t))
        || !sv_host_readable(doc + 0xcc, sizeof(int32_t))
        || !sv_host_readable(doc + 0x2660, sizeof(uintptr_t))) return false;
    int32_t next = 0;
    uint32_t count = 0;
    memcpy(&next, doc + 0xcc, sizeof(next));
    memcpy(&count, doc + 0xa4, sizeof(count));
    if ((uint32_t)(next - 1) < count) {
        const uint8_t* items = NULL;
        memcpy(&items, doc + 0x98, sizeof(items));
        if (!items || !sv_host_readable(items + (size_t)(next - 1) * sizeof(void*), sizeof(void*))) return false;
        const uint8_t* entry = NULL;
        memcpy(&entry, items + (size_t)(next - 1) * sizeof(void*), sizeof(entry));
        if (entry) {
            if (!sv_host_readable(entry + 0x18, sizeof(*mark))) return false;
            memcpy(mark, entry + 0x18, sizeof(*mark));
        }
    }
    return true;
}

static bool flat_project_modified(const uint8_t* doc) {
    uintptr_t mark = 0;
    if (!flat_undo_mark(doc, &mark)) return false;
    uintptr_t saved = 0;
    memcpy(&saved, doc + 0x2660, sizeof(saved));
    return mark != saved;
}

static void flat_project_mark_saved(uint8_t* doc) {
    uintptr_t mark = 0;
    if (!flat_undo_mark(doc, &mark)) return;
    memcpy(doc + 0x2660, &mark, sizeof(mark));
}

static bool flat_project_ready(void) {
    if (!sv_flat_active() || !sv_flat_strings_ready()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_RVA_SAVE, BYTES_FLAT_SAVE, sizeof(BYTES_FLAT_SAVE))
        && sv_flat_bytes(FLAT_RVA_SETTINGS, BYTES_FLAT_SETTINGS, sizeof(BYTES_FLAT_SETTINGS))
        && sv_flat_bytes(FLAT_RVA_CHILD, BYTES_FLAT_CHILD, sizeof(BYTES_FLAT_CHILD))
        && sv_flat_bytes(FLAT_RVA_COMPARE, BYTES_FLAT_COMPARE, sizeof(BYTES_FLAT_COMPARE))
        && sv_flat_bytes(FLAT_RVA_PROJECT, BYTES_FLAT_PROJECT, sizeof(BYTES_FLAT_PROJECT))
        && sv_flat_bytes(FLAT_RVA_FILE, BYTES_FLAT_FILE, sizeof(BYTES_FLAT_FILE))
        && sv_flat_bytes(FLAT_RVA_IMPORT, BYTES_FLAT_IMPORT, sizeof(BYTES_FLAT_IMPORT));
    ready = ok ? 1 : -1;
    return ok;
}

static bool flat_open_ready(void) {
    if (!sv_flat_active() || !sv_flat_strings_ready()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_RVA_OPEN, BYTES_FLAT_OPEN, sizeof(BYTES_FLAT_OPEN))
        && sv_flat_bytes(FLAT_RVA_OPEN_SVP, BYTES_FLAT_OPEN_SVP, sizeof(BYTES_FLAT_OPEN_SVP))
        && sv_flat_bytes(FLAT_RVA_OPEN_RELEASE, BYTES_FLAT_OPEN_RELEASE, sizeof(BYTES_FLAT_OPEN_RELEASE))
        && sv_flat_bytes(FLAT_RVA_UNSAVED, BYTES_FLAT_UNSAVED, sizeof(BYTES_FLAT_UNSAVED))
        && sv_flat_bytes(FLAT_RVA_UNSAVED_MARK, BYTES_FLAT_UNSAVED_MARK, sizeof(BYTES_FLAT_UNSAVED_MARK))
        && sv_flat_bytes(FLAT_RVA_FILE, BYTES_FLAT_FILE, sizeof(BYTES_FLAT_FILE));
    ready = ok ? 1 : -1;
    return ok;
}

static void flat_slashes(wchar_t* path) {
    for (wchar_t* p = path; *p; ++p) if (*p == L'/') *p = L'\\';
}

static bool is_absolute_w(const wchar_t* path) {
    return (iswalpha(path[0]) && path[1] == L':' && (path[2] == L'\\' || path[2] == L'/'))
           || (path[0] == L'\\' && path[1] == L'\\') || (path[0] == L'/' && path[1] == L'/');
}

/* Folder of the project's file with a trailing backslash; false when the project has no file yet. */
static bool project_folder(uint8_t* project, wchar_t* folder) {
    if (!sv_host_readable(project + FLAT_PROJECT_FILE, sizeof(void*))) return false;
    const char* file = *(const char* const*)(project + FLAT_PROJECT_FILE);
    if (!file || !host_string_to_wide(file, folder, PATH_MAX_UTF8)) return false;
    wchar_t* slash = wcsrchr(folder, L'\\');
    if (!slash) return false;
    slash[1] = L'\0';
    return true;
}

/* Absolute path of a stored audio file name, which the host keeps relative to the project folder when it can.
   malloc'd UTF-8 with backslashes, or NULL. */
static char* absolute_audio_path(uint8_t* project, const wchar_t* name) {
    wchar_t full[PATH_MAX_UTF8];
    if (is_absolute_w(name)) {
        wcscpy(full, name);
    } else {
        wchar_t folder[PATH_MAX_UTF8];
        if (!project_folder(project, folder) || !PathCombineW(full, folder, name)) return NULL;
    }
    wchar_t normalized[PATH_MAX_UTF8];
    DWORD n = GetFullPathNameW(full, PATH_MAX_UTF8, normalized, NULL);
    if (n == 0 || n >= PATH_MAX_UTF8) return NULL;
    flat_slashes(normalized);
    return wide_to_utf8(normalized);
}

char* sv_project_audio_path(int track_index) {
    if (sv_host_verify()) return NULL;
    uint8_t* project = sv_flat_project();
    void** tracks;
    int32_t count;
    if (!project || !sv_flat_tracks(&tracks, &count) || track_index < 1 || track_index > count) return NULL;
    const char** slot = sv_flat_audio_name_slot((uint8_t*)tracks[track_index - 1], 1);
    if (!slot || !*slot) return NULL;
    char name[PATH_MAX_UTF8];
    wchar_t wide[PATH_MAX_UTF8];
    if (!sv_flat_copy_text(*slot, name, sizeof(name))
        || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, wide, PATH_MAX_UTF8)) return NULL;
    return absolute_audio_path(project, wide);
}

typedef struct { const char** slot; const char* previous; const char* assigned; } AudioName;

/* Store an audio file name for the Save As folder. The stored name is resolved against folder, the project's
   folder so far, and stored relative to target's folder when PathRelativePathToW reproduces the absolute path
   through PathCombineW; a different drive or a path beyond that API's MAX_PATH contract needs an absolute
   name. Exchanges the slot and records both strings for undo. */
static const char* relocate_audio_name(const wchar_t* folder, const wchar_t* target, AudioName* change) {
    char name[PATH_MAX_UTF8];
    wchar_t wide[PATH_MAX_UTF8], absolute[PATH_MAX_UTF8];
    if (!*change->slot || !sv_flat_copy_text(*change->slot, name, sizeof(name))
        || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, name, -1, wide, PATH_MAX_UTF8)) {
        return "Could not read an audio file name from the host.";
    }
    flat_slashes(wide);
    if (is_absolute_w(wide)) {
        wcscpy(absolute, wide);
    } else {
        if (!folder[0]) return "The project has no folder to resolve a relative audio file name against.";
        if (!PathCombineW(absolute, folder, wide)) return "Could not resolve a relative audio file name.";
    }
    wchar_t full[PATH_MAX_UTF8];
    DWORD n = GetFullPathNameW(absolute, PATH_MAX_UTF8, full, NULL);
    if (n == 0 || n >= PATH_MAX_UTF8) return "Could not resolve an audio file name to a full path.";
    const wchar_t* path = full;
    wchar_t relative[MAX_PATH];
    if (wcslen(target) < MAX_PATH && wcslen(full) < MAX_PATH
        && PathRelativePathToW(relative, target, FILE_ATTRIBUTE_NORMAL, full, FILE_ATTRIBUTE_NORMAL)) {
        /* PathRelativePathToW can truncate a long result even with two short inputs. */
        wchar_t sub_folder[MAX_PATH], check[MAX_PATH];
        wcscpy(sub_folder, target);
        if (PathRemoveFileSpecW(sub_folder) && PathCombineW(check, sub_folder, relative) && same_path(check, full)) {
            path = wcsncmp(relative, L".\\", 2) == 0 ? relative + 2 : relative;
        }
    }
    char* utf8 = wide_to_utf8(path);
    if (!utf8) return "Could not encode a relocated audio path.";
    for (char* c = utf8; *c; c++) if (*c == '\\') *c = '/';
    const char* value = sv_flat_from_utf8(utf8);
    free(utf8);
    if (!value || value == sv_flat_empty()) return "Cannot allocate the relocated audio path.";
    change->assigned = value;
    change->previous = InterlockedExchangePointer((void* volatile*)change->slot, (void*)value);
    return NULL;
}

/* Re-point the audio file name of every reference at the Save As folder; a name that stayed relative would
   resolve elsewhere after the move. Undoes its own exchanges when one name fails. */
static const char* rebase_audio_names(const wchar_t* folder, const wchar_t* target, AudioName** out, size_t* out_count) {
    *out = NULL;
    *out_count = 0;
    void** tracks;
    int32_t count;
    if (!sv_flat_tracks(&tracks, &count)) return "Could not read the project's tracks from the host.";
    size_t total = 0;
    for (int32_t i = 0; i < count; i++) {
        for (int g = 1, groups = sv_flat_group_count(tracks[i]); g <= groups; g++) {
            if (sv_flat_audio_name_slot(tracks[i], g)) total++;
        }
    }
    AudioName* changes = calloc(total + 1, sizeof(*changes));
    if (!changes) return "Out of memory.";
    const char* error = NULL;
    for (int32_t i = 0; i < count && !error; i++) {
        for (int g = 1, groups = sv_flat_group_count(tracks[i]); g <= groups && !error; g++) {
            AudioName change = { sv_flat_audio_name_slot(tracks[i], g), NULL, NULL };
            if (!change.slot) continue;
            error = relocate_audio_name(folder, target, &change);
            if (!error) changes[(*out_count)++] = change;
        }
    }
    if (error) {
        for (size_t i = 0; i < *out_count; i++) {
            if (*changes[i].slot == changes[i].assigned) {
                InterlockedExchangePointer((void* volatile*)changes[i].slot, (void*)changes[i].previous);
            }
            sv_flat_release(changes[i].assigned);
        }
        free(changes);
        return error;
    }
    *out = changes;
    return NULL;
}

/* 1 = the host would refuse, 0 = it would save, -1 = the recovery path could not be read.
   file_slot points at the juce::String* Document::save compares, which is the path it is about to write. */
static int flat_recovery_blocks(const char** file_slot) {
    uintptr_t base = sv_host_base();
    const char* settings = sv_flat_empty();
    ((FlatSettingsFn)(base + FLAT_RVA_SETTINGS))(&settings);
    const char* recovery = sv_flat_empty();
    ((FlatChildFn)(base + FLAT_RVA_CHILD))(&settings, &recovery, "recovery");
    sv_flat_release(settings);
    int blocked = 0;
    if (!recovery || !sv_host_readable(recovery, 1)) blocked = -1;
    else if (recovery[0]) {
        uint8_t inside = ((FlatCompareFn)(base + FLAT_RVA_COMPARE))(file_slot, recovery);
        blocked = inside ? 1 : 0;
    }
    sv_flat_release(recovery);
    return blocked;
}

static SvProjectResult flat_save_checked(void* doc, uint8_t* project, const char* requested, bool overwrite,
                                         wchar_t* current, wchar_t* target, wchar_t* scratch) {
    const char** file_field = (const char**)(project + FLAT_PROJECT_FILE);
    if (!*file_field || !host_string_to_wide(*file_field, current, PATH_MAX_UTF8)) {
        return project_error("Could not read the project's current file path from the host.");
    }
    if (!requested) {
        if (!current[0]) {
            return project_error("The project has never been saved, so it has no file yet; pass path (an absolute .svp path).");
        }
        wcscpy(target, current);
    } else {
        const char* bad = resolve_absolute(requested, target, scratch,
            "Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\song.svp.");
        if (bad) return project_error(bad);
    }
    if (!has_svp_extension(target)) {
        return project_error(requested ? "Invalid arguments: \"path\" must end in .svp."
            : "The project's current file is not a .svp file (the host would open a Save As dialog); pass path.");
    }

    wcscpy(scratch, target);
    wchar_t* slash = wcsrchr(scratch, L'\\');
    bool is_dir = false;
    FILETIME before = { 0, 0 };
    if (!slash) return project_error("The target path has no parent folder.");
    *slash = L'\0';
    if (!file_time(scratch, &is_dir, &before) || !is_dir) {
        return project_error("The target folder does not exist; create it first.");
    }

    wchar_t* norms = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!norms) return project_error("Out of memory.");
    wchar_t* norm_current = norms;
    wchar_t* norm_target = norms + PATH_MAX_UTF8;
    wcscpy(norm_current, current);
    wcscpy(norm_target, target);
    flat_slashes(norm_current);
    flat_slashes(norm_target);
    bool save_as = !norm_current[0] || !same_path(norm_target, norm_current);
    free(norms);
    if (!save_as) wcscpy(target, current);

    char* target_utf8 = wide_to_utf8(target);
    if (!target_utf8) return project_error("Out of memory.");

    const char* previous = NULL;
    const char* assigned = NULL;
    const char** recovery_slot = file_field;
    if (save_as) {
        assigned = sv_flat_from_utf8(target_utf8);
        if (!assigned || assigned == sv_flat_empty()) {
            free(target_utf8);
            return project_error("Could not create the host path string.");
        }
        recovery_slot = &assigned;
    }
    int recovery = flat_recovery_blocks(recovery_slot);
    if (recovery != 0) {
        if (assigned) sv_flat_release(assigned);
        free(target_utf8);
        return project_error(recovery < 0 ? "Could not read the host's recovery folder path."
            : "The host does not save projects inside its recovery folder; choose another folder.");
    }

    bool existed = file_time(target, &is_dir, &before);
    if (existed && is_dir) {
        if (assigned) sv_flat_release(assigned);
        free(target_utf8);
        return project_error("The target path is a folder.");
    }
    if (existed && save_as && !overwrite) {
        if (assigned) sv_flat_release(assigned);
        free(target_utf8);
        return project_error("A file already exists at that path; pass overwrite=true to replace it.");
    }
    AudioName* renamed = NULL;
    size_t renamed_count = 0;
    if (save_as) {
        wchar_t* folder = malloc(sizeof(wchar_t) * PATH_MAX_UTF8);
        const char* bad = folder ? NULL : "Out of memory.";
        if (!bad) {
            wcscpy(folder, current);
            wchar_t* slash = wcsrchr(folder, L'\\');
            if (slash) slash[1] = L'\0';
            bad = rebase_audio_names(folder, target, &renamed, &renamed_count);
        }
        free(folder);
        if (bad) {
            if (assigned) sv_flat_release(assigned);
            free(target_utf8);
            return project_error(bad);
        }
        previous = InterlockedExchangePointer((void* volatile*)file_field, (void*)assigned);
    }

    ((FlatSaveFn)(sv_host_base() + FLAT_RVA_SAVE))(doc);

    FILETIME after = { 0, 0 };
    bool written = file_time(target, &is_dir, &after) && !is_dir
                   && (!existed || CompareFileTime(&before, &after) != 0);
    if (!written && save_as && *file_field == assigned) {
        InterlockedExchangePointer((void* volatile*)file_field, (void*)previous);
        sv_flat_release(assigned);
    } else if (written && save_as) {
        sv_flat_release(previous);
    }
    for (size_t i = 0; i < renamed_count; i++) {
        AudioName* change = &renamed[i];
        if (!written && *change->slot == change->assigned) {
            InterlockedExchangePointer((void* volatile*)change->slot, (void*)change->previous);
            sv_flat_release(change->assigned);
        } else if (written) {
            sv_flat_release(change->previous);
        }
    }
    free(renamed);
    if (!written) {
        free(target_utf8);
        return project_error("The host did not write the file; it may show a \"Save Failed\" message with the reason. "
                             "The project keeps its previous file path.");
    }

    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_strcpy(out, root, "path", target_utf8);
    yyjson_mut_obj_add_bool(out, root, "savedAs", save_as);
    SvProjectResult r = { yyjson_mut_write(out, 0, NULL), true, false };
    yyjson_mut_doc_free(out);
    free(target_utf8);
    if (!r.text) return project_error("Out of memory.");
    return r;
}

static SvProjectResult flat_project_save(const char* path, bool overwrite) {
    if (!flat_project_ready()) return project_error(FLAT_PROJECT_BYTES);
    if (sv_render_channels_overridden()) {
        return project_error("The current export uses a temporary channel count. Wait for sv_render to finish before saving.");
    }
    uint8_t* doc = (uint8_t*)sv_flat_document();
    if (!doc) return project_error("No single open project is available.");
    uint8_t* project = sv_flat_project();
    if (!project || !sv_host_readable(project + FLAT_PROJECT_FILE, sizeof(void*))) {
        return project_error("Could not read the open project from the host.");
    }
    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 3);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = flat_save_checked(doc, project, path, overwrite,
                                          buffers, buffers + PATH_MAX_UTF8, buffers + 2 * PATH_MAX_UTF8);
    free(buffers);
    return r;
}

static bool flat_audio_extension(const wchar_t* dot) {
    static const wchar_t* const allowed[] = {
        L".wav", L".aac", L".mp3", L".flac", L".ogg", L".ape", L".aiff"
    };
    for (size_t i = 0; i < sizeof(allowed) / sizeof(allowed[0]); ++i) {
        if (CompareStringOrdinal(dot, -1, allowed[i], -1, TRUE) == CSTR_EQUAL) return true;
    }
    return false;
}

static SvProjectResult flat_add_audio(uint8_t* doc, const char* requested, wchar_t* full, wchar_t* scratch) {
    const char* bad = resolve_absolute(requested, full, scratch,
        "Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\bgm.wav.");
    if (bad) return project_error(bad);
    bool is_dir = false;
    FILETIME unused;
    if (!file_time(full, &is_dir, &unused)) return project_error("The audio file does not exist.");
    if (is_dir) return project_error("The path is a folder, not an audio file.");
    const wchar_t* slash = wcsrchr(full, L'\\');
    const wchar_t* dot = wcsrchr(full, L'.');
    if (!dot || (slash && dot < slash)) {
        return project_error("The audio file has no extension, so the host cannot pick a format.");
    }
    if (!flat_audio_extension(dot)) {
        return project_error("The host does not support this audio format (the same check as its Import Audio menu).");
    }
    bool mp3 = CompareStringOrdinal(dot, -1, L".mp3", -1, TRUE) == CSTR_EQUAL;
    char* path_utf8 = wide_to_utf8(full);
    if (!path_utf8) return project_error("Out of memory.");

    bool ran = false;
    yyjson_doc* before = run_lua_json("local p = SV:getProject() p:newUndoRecord() return p:getNumTracks()", &ran);
    int64_t count_before = before ? yyjson_get_sint(yyjson_doc_get_root(before)) : -1;
    bool counted = before && yyjson_is_int(yyjson_doc_get_root(before));
    yyjson_doc_free(before);
    if (!counted) {
        free(path_utf8);
        SvProjectResult r = project_error("Could not open an undo record through the host's Lua; nothing was imported.");
        r.lua_executed = ran;
        return r;
    }
    const char* file = sv_flat_from_utf8(path_utf8);
    if (!file || file == sv_flat_empty()) {
        free(path_utf8);
        SvProjectResult r = project_error("Could not create the host path string; nothing was imported.");
        r.lua_executed = ran;
        return r;
    }
    void* closure = doc;
    ((FlatImportFn)(sv_host_base() + FLAT_RVA_IMPORT))(&closure, &file);

    yyjson_doc* after = run_lua_json(
        "local p = SV:getProject() local n = p:getNumTracks() return {n, p:getTrack(n):getName()}", &ran);
    yyjson_val* row = after ? yyjson_doc_get_root(after) : NULL;
    int64_t count_after = yyjson_get_sint(yyjson_arr_get(row, 0));
    const char* name = yyjson_get_str(yyjson_arr_get(row, 1));
    if (!yyjson_is_int(yyjson_arr_get(row, 0)) || count_after != count_before + 1) {
        yyjson_doc_free(after);
        free(path_utf8);
        SvProjectResult r = project_error("The host did not add an audio track for this file.");
        r.lua_executed = ran;
        return r;
    }
    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_int(out, root, "trackIndex", count_after);
    yyjson_mut_obj_add_strcpy(out, root, "trackName", name ? name : "");
    yyjson_mut_obj_add_strcpy(out, root, "path", path_utf8);
    if (mp3) {
        yyjson_mut_obj_add_str(out, root, "note",
            "MP3 has no sample-exact seeking; the host's own import would offer converting it to WAV first. "
            "Import a WAV copy if the track must line up to the sample.");
    }
    SvProjectResult r = { yyjson_mut_write(out, 0, NULL), true, ran };
    yyjson_mut_doc_free(out);
    yyjson_doc_free(after);
    free(path_utf8);
    if (!r.text) {
        r = project_error("Out of memory.");
        r.lua_executed = ran;
    }
    return r;
}

static SvProjectResult flat_project_add_audio(const char* path) {
    if (!flat_project_ready()) return project_error(FLAT_PROJECT_BYTES);
    uint8_t* doc = (uint8_t*)sv_flat_document();
    if (!doc) return project_error("No single open project is available.");
    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = flat_add_audio(doc, path, buffers, buffers + PATH_MAX_UTF8);
    free(buffers);
    return r;
}

/* Path at project+0x118 and the host's unsaved check (current undo mark against Document+0x2660). */
static bool flat_status_ready(void) {
    if (!sv_flat_active()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_RVA_FILE, BYTES_FLAT_FILE, sizeof(BYTES_FLAT_FILE))
        && sv_flat_bytes(FLAT_RVA_UNSAVED, BYTES_FLAT_UNSAVED, sizeof(BYTES_FLAT_UNSAVED))
        && sv_flat_bytes(FLAT_RVA_UNSAVED_MARK, BYTES_FLAT_UNSAVED_MARK, sizeof(BYTES_FLAT_UNSAVED_MARK));
    ready = ok ? 1 : -1;
    return ok;
}

static void flat_fill_project_status(SvProjectStatus* status) {
    if (!flat_status_ready()) return;
    uint8_t* doc = (uint8_t*)sv_flat_document();
    uint8_t* project = sv_flat_project();
    if (!doc || !project || !sv_host_readable(project + FLAT_PROJECT_FILE, sizeof(const char*))) return;
    const char* file = *(const char* const*)(project + FLAT_PROJECT_FILE);
    wchar_t* path = malloc(PATH_MAX_UTF8 * sizeof(*path));
    if (!path || !file || !host_string_to_wide(file, path, PATH_MAX_UTF8)) {
        free(path);
        return;
    }
    status->file_name = wide_to_utf8(path);
    free(path);
    if (!status->file_name) return;
    status->modified = flat_project_modified(doc);
}

/* File > Open's OK closure calls this loader with {Document, unused} and a path String it then releases.
   note_cleanup is not applied: the host asks itself if it asks at all, inside the call. */
static SvProjectResult flat_project_open(const char* requested, bool discard_changes, SvNoteCleanup note_cleanup,
                                         wchar_t* full, wchar_t* scratch) {
    (void)note_cleanup;
    if (!flat_open_ready()) return project_error(FLAT_OPEN_BYTES);
    uint8_t* doc = (uint8_t*)sv_flat_document();
    if (!doc) return project_error("No single open project is available.");
    const char* bad = resolve_absolute(requested, full, scratch,
        "Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\song.svp.");
    if (bad) return project_error(bad);
    if (!has_svp_extension(full)) return project_error("Invalid arguments: \"path\" must end in .svp.");
    bool is_dir = false;
    FILETIME unused;
    if (!file_time(full, &is_dir, &unused)) return project_error("The project file does not exist.");
    if (is_dir) return project_error("The path is a folder, not a project file.");
    int64_t version = -1;
    yyjson_mut_doc* lost = NULL;
    const char* invalid = svp_problem(full, &version, &lost);
    yyjson_mut_doc_free(lost);
    (void)version;
    if (invalid) return project_error(invalid);
    if (sv_render_busy()) {
        return project_error("The host is exporting audio; wait for sv_render to finish or abort it first.");
    }
    char title[WINDOW_TITLE_UTF8];
    if (host_dialog_shown(title)) {
        char message[WINDOW_TITLE_UTF8 + 160];
        snprintf(message, sizeof(message), "The host shows another window (\"%s\"); answer or close it there first, "
                 "then call again. Nothing was opened.", title);
        return project_error(message);
    }
    bool unsaved = flat_project_modified(doc);
    if (unsaved && !discard_changes) {
        return project_error("The open project has unsaved changes. Save it first with sv_save_project, "
                             "or pass discardChanges=true to drop them.");
    }
    char* path_utf8 = wide_to_utf8(full);
    if (!path_utf8) return project_error("Out of memory.");
    const char* file = sv_flat_from_utf8(path_utf8);
    if (!file || file == sv_flat_empty()) {
        free(path_utf8);
        return project_error("Could not create the host path string; nothing was opened.");
    }
    void* before = sv_flat_project();
    void* pair[2] = { doc, NULL };
    ((FlatOpenFn)(sv_host_base() + FLAT_RVA_OPEN))(pair, &file);   /* consumes file */

    uint8_t* after = sv_flat_project();
    wchar_t* got = malloc(sizeof(wchar_t) * PATH_MAX_UTF8);
    bool same = got && after && after != before
        && sv_host_readable(after + FLAT_PROJECT_FILE, sizeof(void*))
        && host_string_to_wide(*(const char**)(after + FLAT_PROJECT_FILE), got, PATH_MAX_UTF8)
        && same_path(full, got);
    free(got);
    if (!same) {
        free(path_utf8);
        if (after && after != before) {
            return project_error("The host replaced the open project, but not with the requested file. "
                                 "Check it with sv_project_overview.");
        }
        return project_error("The host did not open the file. It may be showing a message. "
                             "The previous project is still open.");
    }
    flat_project_mark_saved(doc);

    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_strcpy(out, root, "path", path_utf8);
    yyjson_mut_obj_add_bool(out, root, "discardedChanges", unsaved);
    SvProjectResult r = { yyjson_mut_write(out, 0, NULL), true, false };
    yyjson_mut_doc_free(out);
    free(path_utf8);
    if (!r.text) return project_error("Out of memory.");
    return r;
}


SvProjectResult sv_project_save(const char* path, bool overwrite) {
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    return flat_project_save(path, overwrite);
}

SvProjectResult sv_project_add_audio_track(const char* path) {
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    return flat_project_add_audio(path);
}

SvProjectStatus sv_project_status(void) {
    WindowScan scan;
    int main_window = scan_windows(&scan);
    SvProjectStatus status = { .other_windows = scan.count - 1 };
    if (scan.count) {
        status.enabled = IsWindowEnabled(scan.windows[main_window]);
        status.minimized = IsIconic(scan.windows[main_window]);
    }
    flat_fill_project_status(&status);
    return status;
}

SvProjectResult sv_project_open(const char* path, bool discard_changes, SvNoteCleanup note_cleanup,
                                SvProjectOpenWait* wait) {
    memset(wait, 0, sizeof(*wait));
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = flat_project_open(path, discard_changes, note_cleanup, buffers, buffers + PATH_MAX_UTF8);
    free(buffers);
    return r;
}

SvProjectResult sv_project_open_poll(SvProjectOpenWait* wait, bool last) {
    (void)last;
    if (!wait || !wait->path_utf8) return project_error("No open is in progress.");
    return project_error("No open is in progress.");
}

void sv_project_open_abandon(SvProjectOpenWait* wait) {
    if (!wait) return;
    free(wait->path_utf8);
    yyjson_mut_doc_free(wait->lost_voices);
    memset(wait, 0, sizeof(*wait));
}

SvProjectResult sv_project_extract_notes(int track_index, const char* language, double sensitivity,
                                         bool round_pitch, bool lyrics, int* tracks_before) {
    (void)track_index;
    (void)language;
    (void)sensitivity;
    (void)round_pitch;
    (void)lyrics;
    (void)tracks_before;
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    return project_error(FLAT_EXTRACT_UNVERIFIED);
}

SvProjectResult sv_project_extract_notes_poll(int tracks_before, int source_track) {
    (void)tracks_before;
    (void)source_track;
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    return project_error(FLAT_EXTRACT_UNVERIFIED);
}

/* ---- 1.11.0b1 editor commands. The note editor is the object command dispatch receives as its third argument. ---- */

#define FLAT_RVA_EDITOR       0x00426c00u
#define FLAT_RVA_EDITOR_OBJ   0x00426c4bu
#define FLAT_RVA_EDITOR_PASS  0x003f2614u
#define FLAT_RVA_PITCH_ARG    0x003efd86u
#define FLAT_RVA_PITCH        0x003f1f00u
#define FLAT_RVA_RESET_ARG    0x003eeff0u
#define FLAT_RVA_RESET        0x0052e700u
#define FLAT_FN_REF_UNDO      0x006591c0u

static const char FLAT_CMD_BYTES[] =
    "Host code at a 1.11.0b1 editor command does not match the verified bytes.";

/* Returns the focused editor, or NULL. Loads qword_140D60E38 then qword_140D60E30. */
static const uint8_t BYTES_FLAT_EDITOR[] = {
    0x48,0x83,0xec,0x28,0x48,0x8b,0x15,0x2d,0xa2,0x93,0x00,0x48,0x85,0xd2,0x0f,0x84,
    0x97,0x00,0x00,0x00,0x83,0x7a,0x08,0x00
};
static const uint8_t BYTES_FLAT_EDITOR_OBJ[] = { 0x48,0x8b,0x35,0xde,0xa1,0x93,0x00 };
/* call editor getter; mov r8, rax; mov rdx, r14; lea rcx, [rdi-40h]; call perform. */
static const uint8_t BYTES_FLAT_EDITOR_PASS[] = {
    0xe8,0xe7,0x45,0x03,0x00,0x4c,0x8b,0xc0,0x49,0x8b,0xd6,0x48,0x8d,0x4f,0xc0,0xe8,
    0xf8,0xbb,0xff,0xff
};
/* mov rcx, [r8+200h]; add rcx, 138h; call Extract Pitch. */
static const uint8_t BYTES_FLAT_PITCH_ARG[] = {
    0x49,0x8b,0x88,0x00,0x02,0x00,0x00,0x48,0x81,0xc1,0x38,0x01,0x00,0x00,0xe8,0x67,
    0x21,0x00,0x00
};
static const uint8_t BYTES_FLAT_PITCH[] = { 0x48,0x83,0xec,0x48,0x48,0x8b,0xd1,0x48,0x8d,0x4c,0x24,0x20 };
/* mov rbx,[r8+208h]; mov rcx,[rbx+178h]; call [rax+40h]; lea rcx,[rbx+0A8h]; call reset. */
static const uint8_t BYTES_FLAT_RESET_ARG[] = {
    0x49,0x8b,0x98,0x08,0x02,0x00,0x00,0x48,0x8b,0x8b,0x78,0x01,0x00,0x00,0x48,0x8b,
    0x01,0xff,0x50,0x40,0x48,0x8d,0x8b,0xa8,0x00,0x00,0x00,0xe8,0xf0,0xf6,0x13,0x00
};
/* Through mov rsi,[rax+2A0h]. The argument's +0xD0 is the group reference. */
static const uint8_t BYTES_FLAT_RESET[] = {
    0x48,0x89,0x4c,0x24,0x08,0x55,0x53,0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,0x41,
    0x57,0x48,0x8d,0x6c,0x24,0xe1,0x48,0x81,0xec,0xa8,0x00,0x00,0x00,0x0f,0x29,0xb4,
    0x24,0x90,0x00,0x00,0x00,0x4c,0x8b,0xe1,0x48,0x8b,0x81,0xd0,0x00,0x00,0x00,0x48,
    0x8b,0xb0,0xa0,0x02,0x00,0x00
};
/* newUndo at 0x6591C0: mov rcx,[rcx+28h]; ... jmp [rax+40h]. Position-independent; the slot holds base+this RVA. */
static const uint8_t BYTES_FLAT_REF_UNDO[] = {
    0x48,0x8b,0x49,0x28,0x48,0x85,0xc9,0x74,0x07,0x48,0x8b,0x01,0x48,0xff,0x60,0x40,0xc3
};

typedef void* (*FlatEditorFn)(void);
typedef void (*FlatPitchFn)(void* source);
typedef void (*FlatResetFn)(void* editor_field);
typedef void (*FlatRefUndoFn)(void* ref);

static bool flat_editor_ready(void) {
    if (!sv_flat_active()) return false;
    static int ready;
    if (ready) return ready > 0;
    bool ok = sv_flat_bytes(FLAT_RVA_EDITOR, BYTES_FLAT_EDITOR, sizeof(BYTES_FLAT_EDITOR))
        && sv_flat_bytes(FLAT_RVA_EDITOR_OBJ, BYTES_FLAT_EDITOR_OBJ, sizeof(BYTES_FLAT_EDITOR_OBJ))
        && sv_flat_bytes(FLAT_RVA_EDITOR_PASS, BYTES_FLAT_EDITOR_PASS, sizeof(BYTES_FLAT_EDITOR_PASS));
    ready = ok ? 1 : -1;
    return ok;
}

static void* flat_editor(void) {
    return ((FlatEditorFn)(sv_host_base() + FLAT_RVA_EDITOR))();
}

static SvProjectResult project_flag(const char* key) {
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_bool(doc, root, key, true);
    SvProjectResult r = { yyjson_mut_write(doc, 0, NULL), true, false };
    yyjson_mut_doc_free(doc);
    if (!r.text) return project_error("Out of memory.");
    return r;
}

SvProjectResult sv_project_extract_pitch(void) {
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    if (!flat_editor_ready()
        || !sv_flat_bytes(FLAT_RVA_PITCH_ARG, BYTES_FLAT_PITCH_ARG, sizeof(BYTES_FLAT_PITCH_ARG))
        || !sv_flat_bytes(FLAT_RVA_PITCH, BYTES_FLAT_PITCH, sizeof(BYTES_FLAT_PITCH))) {
        return project_error(FLAT_CMD_BYTES);
    }
    uint8_t* editor = flat_editor();
    if (!editor || !sv_host_readable(editor + 0x200, sizeof(void*))) {
        return project_error("The note editor is not available.");
    }
    uint8_t* source = *(uint8_t**)(editor + 0x200);
    if (!source || !sv_host_readable(source + 0x138, 0x20)) {
        return project_error("The note editor has no Extract Pitch source.");
    }
    ((FlatPitchFn)(sv_host_base() + FLAT_RVA_PITCH))(source + 0x138);
    return project_flag("started");
}

SvProjectResult sv_project_reset_pitch(void) {
    const char* problem = sv_host_verify();
    if (problem) return project_error(problem);
    if (!flat_editor_ready()
        || !sv_flat_bytes(FLAT_RVA_RESET_ARG, BYTES_FLAT_RESET_ARG, sizeof(BYTES_FLAT_RESET_ARG))
        || !sv_flat_bytes(FLAT_RVA_RESET, BYTES_FLAT_RESET, sizeof(BYTES_FLAT_RESET))
        || !sv_flat_bytes(FLAT_FN_REF_UNDO, BYTES_FLAT_REF_UNDO, sizeof(BYTES_FLAT_REF_UNDO))) {
        return project_error(FLAT_CMD_BYTES);
    }
    uint8_t* editor_root = flat_editor();
    if (!editor_root || !sv_host_readable(editor_root + 0x208, sizeof(void*))) {
        return project_error("The note editor is not available.");
    }
    uint8_t* panel = *(uint8_t**)(editor_root + 0x208);
    if (!panel || !sv_host_readable(panel + 0x178, sizeof(void*))
        || !sv_host_readable(panel + 0xA8, 0xD8)) {
        return project_error("The note editor is not available.");
    }
    uint8_t* ref = *(uint8_t**)(panel + 0x178);
    void** vt = ref && sv_host_readable(ref, sizeof(void*)) ? *(void***)ref : NULL;
    if (!vt || !sv_host_readable(vt + 8, sizeof(void*))
        || (uintptr_t)vt[8] != sv_host_base() + FLAT_FN_REF_UNDO) {
        return project_error("The current group reference is not available.");
    }
    ((FlatRefUndoFn)vt[8])(ref);
    ((FlatResetFn)(sv_host_base() + FLAT_RVA_RESET))(panel + 0xA8);
    return project_flag("reset");
}
