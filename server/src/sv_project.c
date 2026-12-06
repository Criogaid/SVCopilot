/**
 * Native project saving and audio import for Synthesizer V Studio 2 Pro 2.3.1.0.
 *
 * The official SV.* Lua API can neither save the project nor create audio tracks. This module calls the
 * host's own routines on the UI thread:
 *   - File > Save. To save under a new path it first points the project's file at that path, exactly as
 *     the host's Save As callback does, then calls the same routine.
 *   - File > Import Audio. The import worker creates an audio track, appends it and loads the file. Like
 *     the host's menu and drop handlers, an undo record is opened first (here through the official
 *     SV:getProject():newUndoRecord()), so the import is one undo step.
 */

#include <windows.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <wctype.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_voice.h"
#include "sv_project.h"

/* ---- Verified 2.3.1.0 RVAs ---- */
/* Document::save(Document*): the File > Save handler. It refuses files inside the recovery folder and opens a
   Save As dialog for files without the .svp extension; on a write failure it shows an asynchronous
   "Save Failed" box. Found by its reference to "Projects cannot be saved to the recovery folder...". */
#define RVA_DOCUMENT_SAVE          0x00885a40u
/* File* recoveryFolder(File* out): the first call in Document::save; references "recovery". */
#define RVA_RECOVERY_FOLDER        0x00899930u
/* operator delete: what Document::save calls when a juce::String reference count drops below zero. */
#define RVA_HOST_FREE              0x010cdff0u
/* void importAudio(Document** closure, String* file): the worker the Import Audio menu and the file-drop handler
   call once the format is accepted (MP3 only after its convert prompt). It consumes the String. Found as the
   non-MP3 branch of the function comparing the file against ".mp3". */
#define RVA_IMPORT_AUDIO           0x00887c80u
/* App* audioApp(void): lazily created singleton; the Import Audio format check reads its AudioFormatManager. */
#define RVA_AUDIO_APP              0x0087e780u
/* AudioFormat* AudioFormatManager::findFormatForFileExtension(const String&): NULL when the host cannot read it. */
#define RVA_FIND_FORMAT_FOR_EXT    0x00eb2f90u

/* ---- Verified 2.3.1.0 object offsets ---- */
#define DOCUMENT_FIELD_PROJECT     0x2ae8
/* juce::File (one juce::String fullPath) of the project; Save As swaps this pointer, then calls save. */
#define PROJECT_FIELD_FILE         0x0188
#define AUDIO_APP_FIELD_FORMATS    0x0008

/* Prologue through `mov r15, [rcx+DOCUMENT_FIELD_PROJECT]`. */
static const uint8_t BYTES_DOCUMENT_SAVE[] = {
    0x40,0x55,0x53,0x56,0x57,0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57,0x48,0x8d,0x6c,
    0x24,0xe1,0x48,0x81,0xec,0xe8,0x00,0x00,0x00,0x48,0x8b,0xf1,0x45,0x33,0xed,0x4c,
    0x8b,0xb9,0xe8,0x2a,0x00,0x00 };
static const uint8_t BYTES_RECOVERY_FOLDER[] = {
    0x48,0x89,0x4c,0x24,0x08,0x53,0x56,0x57,0x48,0x83,0xec,0x30,0x48,0x8b,0xd9,0xc7 };
/* A `jmp rel32` thunk; both ends are inside the image, so the bytes do not depend on the load address. */
static const uint8_t BYTES_HOST_FREE[] = { 0xe9,0x6b,0x83,0xd1,0xff };
/* Prologue through `mov rbx, [rax+DOCUMENT_FIELD_PROJECT]` (the closure's first field is the Document). */
static const uint8_t BYTES_IMPORT_AUDIO[] = {
    0x48,0x89,0x54,0x24,0x10,0x53,0x56,0x57,0x48,0x83,0xec,0x20,0x48,0x8b,0xf2,0x48,
    0x8b,0xf9,0x48,0x8b,0x01,0x48,0x8b,0x98,0xe8,0x2a,0x00,0x00 };
/* Prologue up to its first RIP-relative load of the singleton slot. */
static const uint8_t BYTES_AUDIO_APP[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57,0x48,0x83,0xec,0x30 };
static const uint8_t BYTES_FIND_FORMAT_FOR_EXT[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x20,0x57,0x41,0x56,0x41,0x57,0x48,
    0x83,0xec,0x30,0x4c,0x8b,0xfa,0x48,0x8b };

#define STRING_HEADER_BYTES 16      /* juce::String text points 16 bytes past {int refCount; size_t capacity} */
#define PATH_MAX_UTF8       32768

typedef void (*DocumentSaveFn)(void* document);
typedef const char** (*RecoveryFolderFn)(const char** out_file);
typedef void (*HostFreeFn)(void* block);
typedef void (*ImportAudioFn)(void** document_closure, const char** file);
typedef uint8_t* (*AudioAppFn)(void);
typedef void* (*FindFormatFn)(void* manager, const char** extension);

static SvProjectResult project_error(const char* message) {
    SvProjectResult r = { _strdup(message), false, false };
    return r;
}

static bool project_bytes_match(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* addr = (const void*)(sv_host_base() + rva);
    return sv_host_readable(addr, size) && memcmp(addr, expected, size) == 0;
}

static const char* verify_project_host(void) {
    const char* problem = sv_host_verify();
    if (problem) return problem;
    static const char* project_problem;
    static bool done;
    if (done) return project_problem;
    if (!project_bytes_match(RVA_DOCUMENT_SAVE, BYTES_DOCUMENT_SAVE, sizeof(BYTES_DOCUMENT_SAVE))
        || !project_bytes_match(RVA_RECOVERY_FOLDER, BYTES_RECOVERY_FOLDER, sizeof(BYTES_RECOVERY_FOLDER))
        || !project_bytes_match(RVA_HOST_FREE, BYTES_HOST_FREE, sizeof(BYTES_HOST_FREE))
        || !project_bytes_match(RVA_IMPORT_AUDIO, BYTES_IMPORT_AUDIO, sizeof(BYTES_IMPORT_AUDIO))
        || !project_bytes_match(RVA_AUDIO_APP, BYTES_AUDIO_APP, sizeof(BYTES_AUDIO_APP))
        || !project_bytes_match(RVA_FIND_FORMAT_FOR_EXT, BYTES_FIND_FORMAT_FOR_EXT, sizeof(BYTES_FIND_FORMAT_FOR_EXT))) {
        project_problem = "Host code at a project save or import location does not match verified 2.3.1.0 bytes.";
    } else if (!sv_host_empty_string()) {
        project_problem = "Host string helpers do not match verified 2.3.1.0 bytes.";
    }
    done = true;
    return project_problem;
}

/* Drop one reference to a host juce::String, the way the host's inlined String destructor does. */
static void host_string_release(const char* text) {
    if (!text || text == sv_host_empty_string()) return;
    volatile LONG* count = (volatile LONG*)(text - STRING_HEADER_BYTES);
    if (InterlockedDecrement(count) == -1) ((HostFreeFn)(sv_host_base() + RVA_HOST_FREE))((void*)count);
}

/* Copy a host string as wide text; false when unreadable or longer than cap. */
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

static bool path_inside(const wchar_t* path, const wchar_t* folder) {
    size_t n = wcslen(folder);
    while (n > 0 && (folder[n - 1] == L'\\' || folder[n - 1] == L'/')) n--;
    return n > 0 && wcslen(path) > n && path[n] == L'\\'
        && CompareStringOrdinal(path, (int)n, folder, (int)n, TRUE) == CSTR_EQUAL;
}

static bool has_svp_extension(const wchar_t* path) {
    size_t n = wcslen(path);
    return n > 4 && CompareStringOrdinal(path + n - 4, 4, L".svp", 4, TRUE) == CSTR_EQUAL;
}

static bool file_time(const wchar_t* path, bool* is_dir, FILETIME* written) {
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (!GetFileAttributesExW(path, GetFileExInfoStandard, &data)) return false;
    *is_dir = (data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
    *written = data.ftLastWriteTime;
    return true;
}

static SvProjectResult save_checked(void* doc, const char** file_field, const char* requested, bool overwrite,
                                    wchar_t* current, wchar_t* target, wchar_t* scratch) {
    const int cap = PATH_MAX_UTF8;
    if (!host_string_to_wide(*file_field, current, cap)) {
        return project_error("Could not read the project's current file path from the host.");
    }

    if (!requested) {
        if (!current[0]) {
            return project_error("The project has never been saved, so it has no file yet; pass path (an absolute .svp path).");
        }
        wcscpy(target, current);
    } else {
        if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, requested, -1, scratch, cap)) {
            return project_error("Invalid arguments: \"path\" is not valid UTF-8 or is too long.");
        }
        bool absolute = (iswalpha(scratch[0]) && scratch[1] == L':' && (scratch[2] == L'\\' || scratch[2] == L'/'))
                        || (scratch[0] == L'\\' && scratch[1] == L'\\') || (scratch[0] == L'/' && scratch[1] == L'/');
        if (!absolute) return project_error("Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\song.svp.");
        DWORD n = GetFullPathNameW(scratch, (DWORD)cap, target, NULL);
        if (n == 0 || n >= (DWORD)cap) return project_error("Invalid arguments: \"path\" could not be resolved to a full path.");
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

    const char* recovery = sv_host_empty_string();
    ((RecoveryFolderFn)(sv_host_base() + RVA_RECOVERY_FOLDER))(&recovery);
    bool recovery_read = host_string_to_wide(recovery, scratch, cap);
    host_string_release(recovery);
    if (!recovery_read) return project_error("Could not read the host's recovery folder path.");
    if (path_inside(target, scratch)) {
        return project_error("The host does not save projects inside its recovery folder; choose another folder.");
    }

    bool save_as = !current[0] || !same_path(target, current);
    bool existed = file_time(target, &is_dir, &before);
    if (existed && is_dir) return project_error("The target path is a folder.");
    if (existed && save_as && !overwrite) {
        return project_error("A file already exists at that path; pass overwrite=true to replace it.");
    }
    if (!save_as) wcscpy(target, current);   /* report the project's own spelling of the path */

    int utf8_size = WideCharToMultiByte(CP_UTF8, 0, target, -1, NULL, 0, NULL, NULL);
    char* target_utf8 = utf8_size > 0 ? malloc((size_t)utf8_size) : NULL;
    if (!target_utf8 || !WideCharToMultiByte(CP_UTF8, 0, target, -1, target_utf8, utf8_size, NULL, NULL)) {
        free(target_utf8);
        return project_error("Out of memory.");
    }

    const char* previous = NULL;
    const char* assigned = NULL;
    if (save_as) {
        assigned = sv_host_string_from_utf8(target_utf8);
        if (!assigned || assigned == sv_host_empty_string()) {
            free(target_utf8);
            return project_error("Could not create the host path string.");
        }
        previous = InterlockedExchangePointer((void* volatile*)file_field, (void*)assigned);
    }

    ((DocumentSaveFn)(sv_host_base() + RVA_DOCUMENT_SAVE))(doc);

    FILETIME after = { 0, 0 };
    bool written = file_time(target, &is_dir, &after) && !is_dir
                   && (!existed || CompareFileTime(&before, &after) != 0);
    if (!written) {
        if (save_as && *file_field == assigned) {
            InterlockedExchangePointer((void* volatile*)file_field, (void*)previous);
            host_string_release(assigned);
        }
        free(target_utf8);
        return project_error("The host did not write the file; it may show a \"Save Failed\" message with the reason. "
                             "The project keeps its previous file path.");
    }
    if (save_as) host_string_release(previous);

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

/* The open Document, or NULL when no project window is readable. */
static uint8_t* open_document(void) {
    uint8_t* doc = (uint8_t*)sv_host_document();
    return doc && sv_host_readable(doc, DOCUMENT_FIELD_PROJECT + sizeof(void*)) ? doc : NULL;
}

SvProjectResult sv_project_save(const char* path, bool overwrite) {
    const char* problem = verify_project_host();
    if (problem) return project_error(problem);

    uint8_t* doc = open_document();
    if (!doc) return project_error("No project window is open in the host.");
    uint8_t* project = *(uint8_t**)(doc + DOCUMENT_FIELD_PROJECT);
    if (!project || !sv_host_readable(project, PROJECT_FIELD_FILE + sizeof(void*))) {
        return project_error("Could not read the open project from the host.");
    }

    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 3);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = save_checked(doc, (const char**)(project + PROJECT_FIELD_FILE), path, overwrite,
                                     buffers, buffers + PATH_MAX_UTF8, buffers + 2 * PATH_MAX_UTF8);
    free(buffers);
    return r;
}

/* ---- Audio import ---- */

static char* wide_to_utf8(const wchar_t* text) {
    int size = WideCharToMultiByte(CP_UTF8, 0, text, -1, NULL, 0, NULL, NULL);
    char* out = size > 0 ? malloc((size_t)size) : NULL;
    if (out && !WideCharToMultiByte(CP_UTF8, 0, text, -1, out, size, NULL, NULL)) {
        free(out);
        out = NULL;
    }
    return out;
}

/* Ask the host's AudioFormatManager whether it reads this extension (UTF-8, with the dot). */
static bool host_reads_extension(const char* extension) {
    uint8_t* app = ((AudioAppFn)(sv_host_base() + RVA_AUDIO_APP))();
    if (!app || !sv_host_readable(app, AUDIO_APP_FIELD_FORMATS + sizeof(void*))) return false;
    const char* ext = sv_host_string_from_utf8(extension);
    if (!ext) return false;
    void* format = ((FindFormatFn)(sv_host_base() + RVA_FIND_FORMAT_FOR_EXT))(app + AUDIO_APP_FIELD_FORMATS, &ext);
    host_string_release(ext);
    return format != NULL;
}

/* Run a short Lua snippet and parse its JSON result; NULL (with *ran set) on failure. */
static yyjson_doc* run_lua_json(const char* source, bool* ran) {
    SvLuaResult lua = sv_lua_run(source);
    *ran = *ran || lua.executed;
    free(lua.deferred);
    yyjson_doc* parsed = lua.ok && lua.text ? yyjson_read(lua.text, strlen(lua.text), 0) : NULL;
    free(lua.text);
    return parsed;
}

static SvProjectResult add_audio_checked(uint8_t* doc, const char* requested, wchar_t* full, wchar_t* scratch) {
    const int cap = PATH_MAX_UTF8;
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, requested, -1, scratch, cap)) {
        return project_error("Invalid arguments: \"path\" is not valid UTF-8 or is too long.");
    }
    bool absolute = (iswalpha(scratch[0]) && scratch[1] == L':' && (scratch[2] == L'\\' || scratch[2] == L'/'))
                    || (scratch[0] == L'\\' && scratch[1] == L'\\') || (scratch[0] == L'/' && scratch[1] == L'/');
    if (!absolute) return project_error("Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\bgm.wav.");
    DWORD n = GetFullPathNameW(scratch, (DWORD)cap, full, NULL);
    if (n == 0 || n >= (DWORD)cap) return project_error("Invalid arguments: \"path\" could not be resolved to a full path.");

    bool is_dir = false;
    FILETIME unused;
    if (!file_time(full, &is_dir, &unused)) return project_error("The audio file does not exist.");
    if (is_dir) return project_error("The path is a folder, not an audio file.");

    const wchar_t* slash = wcsrchr(full, L'\\');
    const wchar_t* dot = wcsrchr(full, L'.');
    if (!dot || (slash && dot < slash)) return project_error("The audio file has no extension, so the host cannot pick a format.");
    char* extension = wide_to_utf8(dot);
    if (!extension) return project_error("Out of memory.");
    bool readable = host_reads_extension(extension);
    free(extension);
    if (!readable) {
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

    const char* file = sv_host_string_from_utf8(path_utf8);
    if (!file || file == sv_host_empty_string()) {
        free(path_utf8);
        SvProjectResult r = project_error("Could not create the host path string; nothing was imported.");
        r.lua_executed = ran;
        return r;
    }
    void* closure = doc;
    ((ImportAudioFn)(sv_host_base() + RVA_IMPORT_AUDIO))(&closure, &file);   /* consumes file */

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

SvProjectResult sv_project_add_audio_track(const char* path) {
    const char* problem = verify_project_host();
    if (problem) return project_error(problem);

    uint8_t* doc = open_document();
    if (!doc) return project_error("No project window is open in the host.");

    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = add_audio_checked(doc, path, buffers, buffers + PATH_MAX_UTF8);
    free(buffers);
    return r;
}
