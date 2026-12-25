/**
 * Native project saving, opening and audio import for Synthesizer V Studio 2 Pro 2.3.1.0.
 *
 * The official SV.* Lua API can neither save or open a project nor create audio tracks. This module calls
 * the host's own routines on the UI thread:
 *   - File > Save. To save under a new path it first points the project's file at that path, exactly as
 *     the host's Save As callback does, then calls the same routine.
 *   - File > Import Audio. The import worker creates an audio track, appends it and loads the file. Like
 *     the host's menu and drop handlers, an undo record is opened first (here through the official
 *     SV:getProject():newUndoRecord()), so the import is one undo step.
 *   - File > Open Recent, after its unsaved-changes prompt. The prompt is replaced by the same check the
 *     host makes: an open project with unsaved changes is only replaced when the caller says to discard them.
 *     The loader's later question about short silences and overlapping notes can be answered by the caller:
 *     its call is redirected to a hook that hands the chosen answer to the host's own handler.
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
/* void openFile(Document*, String* file, void* unused, bool flag): what File > Open Recent runs once its
   unsaved-changes prompt is settled, with flag 0. It picks the importer by the file's extension, reads the file
   and replaces the Document's project; for an unreadable file it shows an asynchronous message box instead.
   It consumes the String. Found as the only function address stored by the function naming "Open Recent". */
#define RVA_DOCUMENT_OPEN_FILE     0x00886e70u
/* Inside Document::save, after the file is written: the current undo entry's mark (or 0) is stored as the
   saved mark. The host's unsaved-changes prompt compares the same two values. */
#define RVA_SAVED_MARK_SITE        0x00885d30u
/* App* audioApp(void): lazily created singleton; the Import Audio format check reads its AudioFormatManager. */
#define RVA_AUDIO_APP              0x0087e780u
/* AudioFormat* AudioFormatManager::findFormatForFileExtension(const String&): NULL when the host cannot read it. */
#define RVA_FIND_FORMAT_FOR_EXT    0x00eb2f90u
/* void askNoteCleanup(std::function<void(int)> answer): shows the "Import..." question "The imported project
   contains many short silences and/or overlapping notes." with "Clean it up automatically." (answer 1), "I will
   process it manually." (2) and Cancel (0), and calls answer once the user picks. It takes the function by value
   and destroys it, as MSVC does with by-value arguments. Found by its reference to that message. */
#define RVA_CLEANUP_QUESTION       0x00b2f300u
/* In the loader every opened project goes through (after a version-1 conversion), where it lists the groups in
   which more than 10% of the notes overlap the next note or end at most 1/32 note before it. When there are any it
   builds a closure {vtable, project, group list, group count at +0x1c, continuation} and calls askNoteCleanup at
   the end of this site (`lea rcx,[rsp+0x78]; call rel32`); otherwise it continues loading at once. */
#define RVA_CLEANUP_SITE           0x00886b0du
/* The closure's std::function vtable: slot 2 is _Do_call(this, int* answer), slot 4 _Delete_this(this, bool free). */
#define RVA_CLEANUP_CLOSURE_VTABLE 0x014cfce8u
/* _Do_call: `mov edx,[rdx]; add rcx,8; jmp answerCleanup`. */
#define RVA_CLEANUP_CLOSURE_CALL   0x00896b40u
#define RVA_CLEANUP_CLOSURE_DELETE 0x00896ac0u
/* answerCleanup(closure+8, int answer): 0 drops the project; 1 makes each listed group's notes end exactly at the
   next note where they overlap it or end at most 1/32 note before it, and removes a note starting together with
   the next one; any other answer keeps the notes. Then (unless 0) it continues loading the project. */
#define RVA_CLEANUP_ANSWER         0x00886c40u
/* The two places that ask "MP3 files do not support sample-exact seeking. Convert to WAV format?": the callback of
   the audio file chooser, and the function importing a file that was opened or dropped. Both run
   `lea rdx,".mp3"; ...; call <extension check>; test al,al; je importUnchanged` and ask when the check matches. */
#define RVA_MP3_CHOOSER_SITE       0x00b2e727u
#define RVA_MP3_OPEN_SITE          0x00887bcdu

/* void extractNotes(Document*, const juce::Array<GroupReference*>* refs, ExtractSettings* settings): what the
   "Voice-to-MIDI Conversion" dialog's OK button runs. The Extract Notes from Audio command (ID 0x3a08) hands the
   dialog a std::function whose _Do_call (RVA_EXTRACT_NOTES_CALL) passes the Document and the arrangement's selected
   group references. It copies the array and the settings into the host's own background job and returns; when the
   job finishes, the host adds a new track with the extracted notes, at the audio reference's time offset, in a group
   named after the audio file (or "Extracted From Audio"). It destroys the settings' language String, as MSVC does
   with a by-value argument. */
#define RVA_EXTRACT_NOTES          0x0088b390u
#define RVA_EXTRACT_NOTES_CALL     0x00894f10u
/* String audioFileName(GroupReference*): returns "" when the reference's audio source (+0x200) is NULL, that is
   for note group references. */
#define RVA_REF_AUDIO_FILE         0x00ae7a30u
/* The getter passes the project's parent folder to AudioSource's path resolver.
   Its prologue loads the owned juce::String also assigned by the importer at 0xaab31c. */
#define RVA_AUDIO_PATH_RESOLVER    0x00aab5b0u
#define AUDIO_SOURCE_FIELD_PATH    0x30
/* In the dialog's OK handler: the settings' first four doubles start from two 16-byte constants, the int from 20
   and the two flags from 1 and 0; then the third double becomes 1 - sensitivity / 100 (both constants read from
   RVA_EXTRACT_PERCENT and RVA_EXTRACT_ONE). */
#define RVA_EXTRACT_DEFAULTS_SITE  0x00b2c06cu
#define RVA_EXTRACT_SENSITIVITY_SITE 0x00b2c685u
#define RVA_EXTRACT_DEFAULTS_A     0x0152de10u
#define RVA_EXTRACT_DEFAULTS_B     0x0152dc50u
#define RVA_EXTRACT_PERCENT        0x0152c080u
#define RVA_EXTRACT_ONE            0x0152bc98u

/* ---- Verified 2.3.1.0 object offsets ---- */
#define DOCUMENT_FIELD_PROJECT     0x2ae8
/* juce::File (one juce::String fullPath) of the project; Save As swaps this pointer, then calls save. */
#define PROJECT_FIELD_FILE         0x0188
#define AUDIO_APP_FIELD_FORMATS    0x0008
/* The Document's undo history: entries (pointer array), their count, and the 1-based index of the current one. */
#define DOCUMENT_FIELD_UNDO_ITEMS  0x00a8
#define DOCUMENT_FIELD_UNDO_COUNT  0x00b4
#define DOCUMENT_FIELD_UNDO_NEXT   0x00dc
#define UNDO_ENTRY_FIELD_MARK      0x0018
#define DOCUMENT_FIELD_SAVED_MARK  0x2b40
/* MSVC std::function: inline storage for small callables, then the pointer to the callable (the storage itself
   when the callable fits there). */
#define STD_FUNCTION_FIELD_IMPL    0x38
#define REF_FIELD_AUDIO_SOURCE     0x0200   /* NULL for note group references (RVA_REF_AUDIO_FILE checks it) */
#define CLEANUP_CLOSURE_FIELD_GROUP_COUNT 0x1c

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
/* Prologue through `mov rax, [rdx]` (the String argument). */
static const uint8_t BYTES_DOCUMENT_OPEN_FILE[] = {
    0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x54,0x24,0x10,0x57,0x48,0x81,0xec,0x80,0x00,
    0x00,0x00,0x48,0x8b,0xda,0x48,0x89,0x4c,0x24,0x20,0x48,0x8b,0x02 };
/* movsxd rcx,[rsi+UNDO_NEXT]; lea eax,[rcx-1]; cmp eax,[rsi+UNDO_COUNT]; jae; mov rax,[rsi+UNDO_ITEMS];
   mov rdx,[rax+rcx*8-8]; test rdx,rdx; je; mov rax,[rdx+MARK]; jmp; mov rax,r13; mov [rsi+SAVED_MARK],rax.
   Every offset above is encoded here, so a layout change fails this check. */
static const uint8_t BYTES_SAVED_MARK_SITE[] = {
    0x48,0x63,0x8e,0xdc,0x00,0x00,0x00,0x8d,0x41,0xff,0x3b,0x86,0xb4,0x00,0x00,0x00,
    0x73,0x17,0x48,0x8b,0x86,0xa8,0x00,0x00,0x00,0x48,0x8b,0x54,0xc8,0xf8,0x48,0x85,
    0xd2,0x74,0x06,0x48,0x8b,0x42,0x18,0xeb,0x03,0x49,0x8b,0xc5,0x48,0x89,0x86,0x40,
    0x2b,0x00,0x00 };
static const uint8_t BYTES_FIND_FORMAT_FOR_EXT[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x20,0x57,0x41,0x56,0x41,0x57,0x48,
    0x83,0xec,0x30,0x4c,0x8b,0xfa,0x48,0x8b };
/* Prologue through `mov r14, rcx` (the function argument). */
static const uint8_t BYTES_CLEANUP_QUESTION[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x48,0x89,0x7c,0x24,0x20,0x55,
    0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57,0x48,0x8d,0x6c,0x24,0xb0,0x48,0x81,0xec,
    0x50,0x01,0x00,0x00,0x48,0x8b,0x05,0x95,0xbd,0xc6,0x00,0x48,0x33,0xc4,0x48,0x89,
    0x45,0x40,0x4c,0x8b,0xf1 };
/* The closure's allocation (0x60 bytes), vtable, fields (the group count stored at +0x1c), the continuation's move
   into +0x20, then `lea rcx,[rsp+0x78]` and the opcode of `call askNoteCleanup`, whose rel32 follows. */
static const uint8_t BYTES_CLEANUP_SITE[] = {
    0xb9,0x60,0x00,0x00,0x00,0xe8,0x0d,0x75,0x84,0x00,0x48,0x8b,0xd8,0x48,0x8d,0x05,
    0xc7,0x91,0xc4,0x00,0x48,0x89,0x03,0x48,0x8b,0x45,0xc0,0x48,0x89,0x43,0x08,0x48,
    0x8b,0x45,0xc8,0x48,0x89,0x43,0x10,0x4c,0x89,0x65,0xc8,0x8b,0x45,0xd0,0x89,0x43,
    0x18,0x8b,0x45,0xd4,0x89,0x43,0x1c,0x48,0xc7,0x45,0xd0,0x00,0x00,0x00,0x00,0x48,
    0x8d,0x4b,0x20,0x48,0x8d,0x55,0xd8,0xe8,0xd7,0xb2,0x00,0x00,0x48,0x89,0x5d,0xb0,
    0x48,0x8d,0x4c,0x24,0x78,0xe8 };
/* Both through the opcode of the `je rel8`. */
static const uint8_t BYTES_MP3_CHOOSER_SITE[] = {
    0x48,0x8d,0x15,0x7a,0xcf,0x9b,0x00,0x48,0x8d,0x4d,0x40,0xe8,0x79,0x4a,0x32,0x00,
    0x84,0xc0,0x74 };
static const uint8_t BYTES_MP3_OPEN_SITE[] = {
    0x48,0x8d,0x15,0xc8,0x71,0xc4,0x00,0x48,0x8b,0xcb,0xe8,0xf4,0x6f,0x5d,0x00,0x84,
    0xc0,0x74 };
static const uint8_t BYTES_CLEANUP_CLOSURE_CALL[] = {
    0x8b,0x12,0x48,0x83,0xc1,0x08,0xe9,0xf5,0x00,0xff,0xff };
static const uint8_t BYTES_CLEANUP_CLOSURE_DELETE[] = {
    0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x57,0x48,0x83,0xec,0x20,0x48,
    0x8d,0x79,0x20,0x48,0x8b,0xd9 };
/* Prologue, then `test edx,edx; jne; mov rcx,[rcx]; jmp drop; cmp edx,1; jne keep; mov rsi,[rcx+8];
   movsxd rax,[rcx+0x14]` (the group list and count: closure+8 is passed in). */
static const uint8_t BYTES_CLEANUP_ANSWER[] = {
    0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57,
    0x41,0x56,0x41,0x57,0x48,0x81,0xec,0x30,0x02,0x00,0x00,0x48,0x8b,0x05,0x5e,0x44,
    0xf1,0x00,0x48,0x33,0xc4,0x48,0x89,0x84,0x24,0x20,0x02,0x00,0x00,0x4c,0x8b,0xf1,
    0x45,0x33,0xff,0x85,0xd2,0x75,0x08,0x48,0x8b,0x09,0xe9,0x5a,0x01,0x00,0x00,0x83,
    0xfa,0x01,0x0f,0x85,0x25,0x01,0x00,0x00,0x48,0x8b,0x71,0x08,0x48,0x63,0x41,0x14 };

/* Prologue through `mov rbx,rcx; mov ecx,0x18` (the job's shared state allocation). */
static const uint8_t BYTES_EXTRACT_NOTES[] = {
    0x48,0x89,0x5c,0x24,0x10,0x4c,0x89,0x44,0x24,0x18,0x55,0x56,0x57,0x41,0x56,0x41,
    0x57,0x48,0x81,0xec,0xf0,0x00,0x00,0x00,0x49,0x8b,0xe8,0x48,0x8b,0xfa,0x48,0x8b,
    0xd9,0xb9,0x18,0x00,0x00,0x00 };
/* The dialog closure's _Do_call up to `call extractNotes`: it copies the settings (four doubles at +0, an int at
   +0x20, flags at +0x24 and +0x25, the language String at +0x28), then passes closure+8 (the Document) and the
   selection's reference array (+0x138) with the copy. Every settings offset is encoded here. */
static const uint8_t BYTES_EXTRACT_NOTES_CALL[] = {
    0x48,0x8b,0xc4,0x53,0x48,0x81,0xec,0x80,0x00,0x00,0x00,0x4c,0x8b,0xca,0x4c,0x8b,
    0xd1,0xf2,0x0f,0x10,0x1a,0xf2,0x0f,0x11,0x58,0x98,0xf2,0x0f,0x10,0x52,0x08,0xf2,
    0x0f,0x11,0x50,0xa0,0xf2,0x0f,0x10,0x4a,0x10,0xf2,0x0f,0x11,0x48,0xa8,0xf2,0x0f,
    0x10,0x42,0x18,0xf2,0x0f,0x11,0x40,0xb0,0x44,0x8b,0x42,0x20,0x44,0x89,0x40,0xb8,
    0x0f,0xb6,0x52,0x24,0x88,0x50,0xbc,0x41,0x0f,0xb6,0x49,0x25,0x88,0x48,0xbd,0x49,
    0x8b,0x41,0x28,0x48,0x89,0x44,0x24,0x48,0x4c,0x8d,0x1d,0x71,0xe5,0xf0,0x00,0x4d,
    0x89,0x59,0x28,0x4c,0x8d,0x4c,0x24,0x20,0x4c,0x89,0x8c,0x24,0x90,0x00,0x00,0x00,
    0xf2,0x0f,0x11,0x5c,0x24,0x50,0xf2,0x0f,0x11,0x54,0x24,0x58,0xf2,0x0f,0x11,0x4c,
    0x24,0x60,0xf2,0x0f,0x11,0x44,0x24,0x68,0x44,0x89,0x44,0x24,0x70,0x88,0x54,0x24,
    0x74,0x88,0x4c,0x24,0x75,0x48,0x89,0x44,0x24,0x78,0x48,0x83,0xc0,0xf0,0x48,0x8d,
    0x1d,0x1b,0xe5,0xf0,0x00,0x48,0x3b,0xc3,0x74,0x03,0xf0,0xff,0x00,0x49,0x8b,0x52,
    0x10,0x48,0x81,0xc2,0x38,0x01,0x00,0x00,0x4c,0x8d,0x44,0x24,0x50,0x49,0x8b,0x4a,
    0x08,0xe8,0xba,0x63,0xff,0xff };
static const uint8_t BYTES_AUDIO_PATH_RESOLVER[] = {
    0x48,0x89,0x74,0x24,0x10,0x4c,0x89,0x44,0x24,0x18,0x57,0x41,0x56,0x41,0x57,
    0x48,0x83,0xec,0x40,0x4d,0x8b,0xf8,0x4c,0x8b,0xf2,0x48,0x8b,0x41,0x30,0x80,0x38,0x00 };
/* Prologue through `cmp qword [rcx+REF_FIELD_AUDIO_SOURCE],0`. */
static const uint8_t BYTES_REF_AUDIO_FILE[] = {
    0x48,0x89,0x5c,0x24,0x10,0x57,0x48,0x83,0xec,0x40,0x48,0x8b,0xfa,0x48,0x8b,0xd9,
    0x48,0x83,0xb9,0x00,0x02,0x00,0x00,0x00 };
/* movdqa xmm0,[DEFAULTS_A]; movups; movdqa xmm1,[DEFAULTS_B]; movups; mov dword [rbp-0x80],20; mov word [rbp-0x7c],1 */
static const uint8_t BYTES_EXTRACT_DEFAULTS[] = {
    0x66,0x0f,0x6f,0x05,0x9c,0x1d,0xa0,0x00,0x0f,0x11,0x44,0x24,0x60,0x66,0x0f,0x6f,
    0x0d,0xcf,0x1b,0xa0,0x00,0x0f,0x11,0x4c,0x24,0x70,0xc7,0x45,0x80,0x14,0x00,0x00,
    0x00,0x66,0xc7,0x45,0x84,0x01,0x00 };
/* slider value; divsd by [PERCENT]; movsd xmm0,[ONE]; subsd; movsd [rsp+0x70] (the third double) */
static const uint8_t BYTES_EXTRACT_SENSITIVITY[] = {
    0x49,0x8b,0x45,0x10,0xf2,0x0f,0x10,0x88,0x80,0x01,0x00,0x00,0xf2,0x0f,0x5e,0x0d,
    0xe7,0xf9,0x9f,0x00,0xf2,0x0f,0x10,0x05,0xf7,0xf5,0x9f,0x00,0xf2,0x0f,0x5c,0xc1,
    0xf2,0x0f,0x11,0x44 };

#define STRING_HEADER_BYTES 16      /* juce::String text points 16 bytes past {int refCount; size_t capacity} */
#define PATH_MAX_UTF8       SV_PATH_CHARS

typedef void (*DocumentSaveFn)(void* document);
typedef const char** (*RecoveryFolderFn)(const char** out_file);
typedef void (*HostFreeFn)(void* block);
typedef void (*ImportAudioFn)(void** document_closure, const char** file);
typedef void (*OpenFileFn)(void* document, const char** file, void* unused, bool flag);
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
        || !project_bytes_match(RVA_FIND_FORMAT_FOR_EXT, BYTES_FIND_FORMAT_FOR_EXT, sizeof(BYTES_FIND_FORMAT_FOR_EXT))
        || !project_bytes_match(RVA_DOCUMENT_OPEN_FILE, BYTES_DOCUMENT_OPEN_FILE, sizeof(BYTES_DOCUMENT_OPEN_FILE))
        || !project_bytes_match(RVA_SAVED_MARK_SITE, BYTES_SAVED_MARK_SITE, sizeof(BYTES_SAVED_MARK_SITE))) {
        project_problem = "Host code at a project save, open or import location does not match verified 2.3.1.0 bytes.";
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

void sv_host_string_release(const char* text) {
    if (!verify_project_host()) host_string_release(text);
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

/* Resolve the caller's UTF-8 path, which must be absolute, into full; NULL on success, else the error. */
const char* sv_path_absolute(const char* requested, wchar_t* full, wchar_t* scratch, const char* not_absolute) {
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

/* Audio tracks own their media through the main reference. The getter returns an owned File,
   resolved against the CURRENT project directory, so read all paths before changing that directory. */
typedef const char** (*RefAudioFileFn)(void* ref, const char** out);

static bool audio_path(int index, const char*** field, wchar_t* absolute) {
    *field = NULL;
    uint8_t* ref = sv_voice_group_ref(index, 1);
    if (!ref || !sv_host_readable(ref, REF_FIELD_AUDIO_SOURCE + sizeof(void*))) return false;
    uint8_t* source = *(uint8_t**)(ref + REF_FIELD_AUDIO_SOURCE);
    if (!source) return true;
    if (!sv_host_readable(source, AUDIO_SOURCE_FIELD_PATH + sizeof(void*))) return false;
    *field = (const char**)(source + AUDIO_SOURCE_FIELD_PATH);
    if (!**field || !sv_host_readable(**field - STRING_HEADER_BYTES, STRING_HEADER_BYTES + 2)) return false;
    const char* file = NULL;
    ((RefAudioFileFn)(sv_host_base() + RVA_REF_AUDIO_FILE))(ref, &file);
    if (!file || !sv_host_readable(file - STRING_HEADER_BYTES, STRING_HEADER_BYTES + 1)) return false;
    bool ok = host_string_to_wide(file, absolute, PATH_MAX_UTF8);
    host_string_release(file);
    return ok;
}

static bool audio_layout_verified(void) {
    return project_bytes_match(RVA_REF_AUDIO_FILE, BYTES_REF_AUDIO_FILE, sizeof(BYTES_REF_AUDIO_FILE))
        && project_bytes_match(RVA_AUDIO_PATH_RESOLVER, BYTES_AUDIO_PATH_RESOLVER, sizeof(BYTES_AUDIO_PATH_RESOLVER));
}

typedef struct {
    const char** field;
    const char* value;
} AudioPathChange;

static void swap_audio_paths(AudioPathChange* changes, int count) {
    for (int i = 0; i < count; ++i) {
        changes[i].value = InterlockedExchangePointer((void* volatile*)changes[i].field, (void*)changes[i].value);
    }
}

static void free_audio_paths(AudioPathChange* changes, int count) {
    for (int i = 0; i < count; ++i) host_string_release(changes[i].value);
    free(changes);
}

static char* wide_to_utf8(const wchar_t* text);

char* sv_project_audio_path(int track_index) {
    if (verify_project_host() || !audio_layout_verified()) return NULL;
    const char** field;
    wchar_t* path = malloc(PATH_MAX_UTF8 * sizeof(*path));
    char* result = path && audio_path(track_index, &field, path) && field && path[0] ? wide_to_utf8(path) : NULL;
    free(path);
    return result;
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

/* Preserve relative paths when possible, including missing files. A different drive or a path
   beyond PathRelativePathToW's MAX_PATH contract requires an absolute name. */
static const char* plan_audio_paths(const wchar_t* target, wchar_t* absolute, AudioPathChange** out, int* count,
                                    int* track) {
    int tracks = sv_voice_track_count();
    if (tracks < 0 || !audio_layout_verified()) return "Cannot verify the project's audio references for Save As.";
    AudioPathChange* changes = calloc((size_t)tracks + 1, sizeof(*changes));
    if (!changes) return "Out of memory.";
    *out = changes;
    for (int i = 1; i <= tracks; ++i) {
        *track = i;
        const char** field;
        if (!audio_path(i, &field, absolute)) return "Cannot resolve an audio track's path for Save As.";
        if (!field) continue;
        const char* raw = *field;
        if (!raw[0] || raw[0] == '/' || raw[0] == '\\' || raw[1] == ':') continue;
        if (!absolute[0] || (absolute[1] != L':' && absolute[0] != L'\\')) return "The host did not resolve a relative audio path.";
        wchar_t relative[MAX_PATH];
        const wchar_t* path = absolute;
        if (wcslen(target) < MAX_PATH && wcslen(absolute) < MAX_PATH
            && PathRelativePathToW(relative, target, FILE_ATTRIBUTE_NORMAL, absolute, FILE_ATTRIBUTE_NORMAL)) {
            /* PathRelativePathToW can truncate a long result even with two short inputs. */
            wchar_t folder[MAX_PATH], check[MAX_PATH];
            wcscpy(folder, target);
            if (PathRemoveFileSpecW(folder) && PathCombineW(check, folder, relative) && same_path(check, absolute)) {
                path = wcsncmp(relative, L".\\", 2) == 0 ? relative + 2 : relative;
            }
        }
        char* utf8 = wide_to_utf8(path);
        if (!utf8) return "Could not encode a relocated audio path.";
        for (char* c = utf8; *c; c++) if (*c == '\\') *c = '/';
        const char* value = sv_host_string_from_utf8(utf8);
        free(utf8);
        if (!value || value == sv_host_empty_string()) return "Cannot allocate the relocated audio path.";
        changes[(*count)++] = (AudioPathChange){field, value};
    }
    return NULL;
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
        const char* bad = sv_path_absolute(requested, target, scratch,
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

    AudioPathChange* changes = NULL;
    int change_count = 0;
    const char* previous = NULL;
    const char* assigned = NULL;
    if (save_as) {
        assigned = sv_host_string_from_utf8(target_utf8);
        if (!assigned || assigned == sv_host_empty_string()) {
            free(target_utf8);
            return project_error("Could not create the host path string.");
        }
        wchar_t* old_name = wcsrchr(current, L'\\');
        const wchar_t* new_name = wcsrchr(target, L'\\');
        if (old_name && new_name) {
            size_t length = (size_t)(new_name - target);
            if ((size_t)(old_name - current) != length ||
                CompareStringOrdinal(current, (int)length, target, (int)length, TRUE) != CSTR_EQUAL) {
                int track = 0;
                const char* error = plan_audio_paths(target, scratch, &changes, &change_count, &track);
                if (error) {
                    free_audio_paths(changes, change_count);
                    host_string_release(assigned);
                    free(target_utf8);
                    if (!track) return project_error(error);
                    char message[256];
                    snprintf(message, sizeof(message), "Track %d: %s Nothing was saved.", track, error);
                    return project_error(message);
                }
                swap_audio_paths(changes, change_count);
            }
        }
        previous = InterlockedExchangePointer((void* volatile*)file_field, (void*)assigned);
    }

    ((DocumentSaveFn)(sv_host_base() + RVA_DOCUMENT_SAVE))(doc);

    FILETIME after = { 0, 0 };
    bool written = file_time(target, &is_dir, &after) && !is_dir
                   && (!existed || CompareFileTime(&before, &after) != 0);
    if (!written) swap_audio_paths(changes, change_count);
    free_audio_paths(changes, change_count);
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
    if (sv_render_channels_overridden()) {
        return project_error("The current export uses a temporary channel count. Wait for sv_render to finish before saving.");
    }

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
    SvLuaResult lua = sv_lua_run(source, NULL, NULL, false);
    *ran = *ran || lua.executed;
    free(lua.deferred);
    yyjson_doc* parsed = lua.ok && lua.text ? yyjson_read(lua.text, strlen(lua.text), 0) : NULL;
    free(lua.text);
    return parsed;
}

static SvProjectResult add_audio_checked(uint8_t* doc, const char* requested, const char* converted_from, const char* note,
                                         wchar_t* full, wchar_t* scratch) {
    const char* bad = sv_path_absolute(requested, full, scratch,
        "Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\bgm.wav.");
    if (bad) return project_error(bad);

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
    if (converted_from) yyjson_mut_obj_add_strcpy(out, root, "convertedFrom", converted_from);
    if (note) yyjson_mut_obj_add_strcpy(out, root, "note", note);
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

SvProjectResult sv_project_add_audio_track(const char* path, const char* converted_from, const char* note) {
    const char* problem = verify_project_host();
    if (problem) return project_error(problem);

    uint8_t* doc = open_document();
    if (!doc) return project_error("No project window is open in the host.");

    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = add_audio_checked(doc, path, converted_from, note, buffers, buffers + PATH_MAX_UTF8);
    free(buffers);
    return r;
}

/* ---- Opening ---- */

#define OPEN_MAX_FILE_BYTES (512u * 1024u * 1024u)
/* The file loader compares the project's "version" with this (`cmp eax, 0xb4`); older files go through the
   host's version-1 conversion, which asks the user first and opens the result as an untitled project. */
#define OPEN_CURRENT_FORMAT_VERSION 180
/* Polls (of the tool's 200 ms) with no host question shown and no new project before the open counts as dropped. */
#define OPEN_QUIET_POLLS 5
#define WINDOW_TITLE_UTF8 384

/* ---- Answering the host's note-cleanup question ----
   At startup the loader's call of askNoteCleanup is pointed at a trampoline near the image (a rel32 call reaches
   only +-2 GB) that jumps to cleanup_question_hook, and stays there. The hook answers instead of asking: it calls the
   closure with the answer and destroys it, as askNoteCleanup does once the user picks. The answer is KEEP however
   the project is opened (menu, double-click, drop), except while sv_project_open asks for another one; with ASK the
   hook passes the call on to askNoteCleanup and the host asks the user. The hook runs on the UI thread. */
#define TRAMPOLINE_BYTES 12          /* mov rax, imm64; jmp rax */
#define NEAR_RANGE       0x70000000u

typedef void (*CleanupQuestionFn)(void* answer_fn);
typedef void (*ClosureCallFn)(void* closure, int* answer);
typedef void (*ClosureDeleteFn)(void* closure, bool free_it);

static volatile LONG cleanup_answer = SV_NOTE_CLEANUP_KEEP;
static volatile LONG cleanup_groups;   /* groups listed by the questions the hook answered for the current open */
static uint8_t* cleanup_trampoline;

static void cleanup_question_hook(uint8_t* answer_fn) {
    uintptr_t base = sv_host_base();
    LONG answer = cleanup_answer;
    uint8_t* closure = sv_host_readable(answer_fn + STD_FUNCTION_FIELD_IMPL, sizeof(void*))
                     ? *(uint8_t**)(answer_fn + STD_FUNCTION_FIELD_IMPL) : NULL;
    if (answer == SV_NOTE_CLEANUP_ASK || !closure
        || !sv_host_readable(closure, CLEANUP_CLOSURE_FIELD_GROUP_COUNT + sizeof(int32_t))
        || *(const uintptr_t*)closure != base + RVA_CLEANUP_CLOSURE_VTABLE) {
        ((CleanupQuestionFn)(base + RVA_CLEANUP_QUESTION))(answer_fn);
        return;
    }
    InterlockedExchangeAdd(&cleanup_groups, *(const int32_t*)(closure + CLEANUP_CLOSURE_FIELD_GROUP_COUNT));
    int given = (int)answer;
    ((ClosureCallFn)(base + RVA_CLEANUP_CLOSURE_CALL))(closure, &given);
    ((ClosureDeleteFn)(base + RVA_CLEANUP_CLOSURE_DELETE))(closure, closure != answer_fn);
    *(uint8_t**)(answer_fn + STD_FUNCTION_FIELD_IMPL) = NULL;
}

/* Free memory within NEAR_RANGE of address, committed read-write, or NULL. */
static uint8_t* alloc_near(uintptr_t address, size_t size) {
    SYSTEM_INFO info;
    GetSystemInfo(&info);
    uintptr_t grain = info.dwAllocationGranularity;
    uintptr_t lo = address > NEAR_RANGE + grain ? address - NEAR_RANGE : grain;
    uintptr_t hi = address + NEAR_RANGE;
    MEMORY_BASIC_INFORMATION region;
    for (uintptr_t at = lo; at < hi && VirtualQuery((void*)at, &region, sizeof(region));
         at = (uintptr_t)region.BaseAddress + region.RegionSize) {
        if (region.State != MEM_FREE) continue;
        uintptr_t start = ((uintptr_t)region.BaseAddress + grain - 1) & ~(grain - 1);
        if (start < lo || start + size > (uintptr_t)region.BaseAddress + region.RegionSize || start + size > hi) continue;
        void* block = VirtualAlloc((void*)start, size, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (block) return block;
    }
    return NULL;
}

static bool cleanup_host_verified(void) {
    static bool done, ok;
    if (done) return ok;
    uintptr_t base = sv_host_base();
    const uintptr_t* vtable = (const uintptr_t*)(base + RVA_CLEANUP_CLOSURE_VTABLE);
    ok = project_bytes_match(RVA_CLEANUP_QUESTION, BYTES_CLEANUP_QUESTION, sizeof(BYTES_CLEANUP_QUESTION))
         && project_bytes_match(RVA_CLEANUP_SITE, BYTES_CLEANUP_SITE, sizeof(BYTES_CLEANUP_SITE))
         && project_bytes_match(RVA_CLEANUP_CLOSURE_CALL, BYTES_CLEANUP_CLOSURE_CALL, sizeof(BYTES_CLEANUP_CLOSURE_CALL))
         && project_bytes_match(RVA_CLEANUP_CLOSURE_DELETE, BYTES_CLEANUP_CLOSURE_DELETE, sizeof(BYTES_CLEANUP_CLOSURE_DELETE))
         && project_bytes_match(RVA_CLEANUP_ANSWER, BYTES_CLEANUP_ANSWER, sizeof(BYTES_CLEANUP_ANSWER))
         && sv_host_readable(vtable, 5 * sizeof(uintptr_t))
         && vtable[2] == base + RVA_CLEANUP_CLOSURE_CALL && vtable[4] == base + RVA_CLEANUP_CLOSURE_DELETE;
    done = true;
    return ok;
}

/* NULL once the loader's call of askNoteCleanup goes to the hook (pointing it there the first time), else why
   not. The call's target changes in one atomic write, so a load running meanwhile takes either the old or the new. */
static const char* cleanup_hook_ready(void) {
    if (!cleanup_host_verified()) {
        return "Host code around its question about short silences and overlapping notes does not match verified "
               "2.3.1.0 bytes, so it cannot be answered for you; pass noteCleanup=\"ask\" to answer it in the host.";
    }
    uint8_t* rel = (uint8_t*)(sv_host_base() + RVA_CLEANUP_SITE + sizeof(BYTES_CLEANUP_SITE));
    if (!sv_host_readable(rel, sizeof(int32_t))) return "The host's loader code cannot be read.";
    int32_t current;
    memcpy(&current, rel, sizeof(current));
    uintptr_t target = (uintptr_t)(rel + sizeof(int32_t)) + (intptr_t)current;
    if (cleanup_trampoline && target == (uintptr_t)cleanup_trampoline) return NULL;
    if (target != sv_host_base() + RVA_CLEANUP_QUESTION) {
        return "The host's loader calls something unexpected where it asks about short silences and overlapping "
               "notes; pass noteCleanup=\"ask\" to answer that question in the host.";
    }
    if (!cleanup_trampoline) {
        uint8_t* block = alloc_near((uintptr_t)rel, TRAMPOLINE_BYTES);
        if (!block) return "No memory near the host's code is free for the note-cleanup answer; pass noteCleanup=\"ask\".";
        uintptr_t hook = (uintptr_t)cleanup_question_hook;
        block[0] = 0x48;
        block[1] = 0xb8;
        memcpy(block + 2, &hook, sizeof(hook));
        block[10] = 0xff;
        block[11] = 0xe0;
        DWORD old;
        if (!VirtualProtect(block, TRAMPOLINE_BYTES, PAGE_EXECUTE_READ, &old)) {
            VirtualFree(block, 0, MEM_RELEASE);
            return "Could not make the note-cleanup trampoline executable; pass noteCleanup=\"ask\".";
        }
        FlushInstructionCache(GetCurrentProcess(), block, TRAMPOLINE_BYTES);
        cleanup_trampoline = block;
    }
    intptr_t distance = (intptr_t)cleanup_trampoline - (intptr_t)(rel + sizeof(int32_t));
    if (distance < INT32_MIN || distance > INT32_MAX) return "The note-cleanup trampoline is out of reach; pass noteCleanup=\"ask\".";
    int32_t patched = (int32_t)distance;
    DWORD old;
    if (!VirtualProtect(rel, sizeof(patched), PAGE_EXECUTE_READWRITE, &old)) {
        return "Could not redirect the host's note-cleanup question; pass noteCleanup=\"ask\".";
    }
    InterlockedExchange((volatile LONG*)rel, patched);
    VirtualProtect(rel, sizeof(patched), old, &old);
    FlushInstructionCache(GetCurrentProcess(), rel, sizeof(patched));
    return NULL;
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

/* The current undo entry's mark (its juce::UndoManager transaction time), or 0 when there is none; false when the
   undo history cannot be read. Document::save stores this value as the saved mark. */
static bool current_undo_mark(const uint8_t* doc, uintptr_t* mark) {
    if (!sv_host_readable(doc, DOCUMENT_FIELD_SAVED_MARK + sizeof(uintptr_t))) return false;
    int32_t next = *(const int32_t*)(doc + DOCUMENT_FIELD_UNDO_NEXT);
    uint32_t count = *(const uint32_t*)(doc + DOCUMENT_FIELD_UNDO_COUNT);
    *mark = 0;
    if ((uint32_t)(next - 1) < count) {
        const uint8_t* const* items = *(const uint8_t* const* const*)(doc + DOCUMENT_FIELD_UNDO_ITEMS);
        if (!sv_host_readable(items + (next - 1), sizeof(void*))) return false;
        const uint8_t* entry = items[next - 1];
        if (entry) {
            if (!sv_host_readable(entry + UNDO_ENTRY_FIELD_MARK, sizeof(uintptr_t))) return false;
            *mark = *(const uintptr_t*)(entry + UNDO_ENTRY_FIELD_MARK);
        }
    }
    return true;
}

static bool project_modified(const uint8_t* doc, bool* modified) {
    uintptr_t mark;
    if (!current_undo_mark(doc, &mark)) return false;
    *modified = mark != *(const uintptr_t*)(doc + DOCUMENT_FIELD_SAVED_MARK);
    return true;
}

SvProjectStatus sv_project_status(void) {
    WindowScan scan;
    int main = scan_windows(&scan);
    SvProjectStatus status = { .other_windows = scan.count - 1 };
    if (scan.count) {
        status.enabled = IsWindowEnabled(scan.windows[main]);
        status.minimized = IsIconic(scan.windows[main]);
    }
    if (verify_project_host()) return status;
    uint8_t* doc = open_document();
    if (!doc || !project_modified(doc, &status.modified)) return status;
    uint8_t* project = *(uint8_t**)(doc + DOCUMENT_FIELD_PROJECT);
    if (!project || !sv_host_readable(project, PROJECT_FIELD_FILE + sizeof(void*))) return status;
    wchar_t* path = malloc(PATH_MAX_UTF8 * sizeof(*path));
    if (path && host_string_to_wide(*(const char**)(project + PROJECT_FIELD_FILE), path, PATH_MAX_UTF8)) {
        status.file_name = wide_to_utf8(path);
    }
    free(path);
    return status;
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

static void open_wait_release(SvProjectOpenWait* wait) {
    InterlockedExchange(&cleanup_answer, SV_NOTE_CLEANUP_KEEP);
    free(wait->path_utf8);
    yyjson_mut_doc_free(wait->lost_voices);
    memset(wait, 0, sizeof(*wait));
}

/* Done when the Document holds a different project whose file is the requested one, or, for a version-1 file,
   an untitled one (the converted copy). The host builds the new project while the old one is still installed, so
   a changed pointer means it was replaced, even when the same file was opened again. A freshly read .svp matches
   its file, so the saved mark is set the way Document::save sets it; otherwise the cleared undo history would
   differ from a mark left by an earlier save. A converted project stays unsaved. */
static SvProjectResult open_finish(SvProjectOpenWait* wait, bool* done) {
    *done = false;
    SvProjectResult none = { NULL, false, false };
    uint8_t* doc = open_document();
    if (doc != wait->document) {
        open_wait_release(wait);
        *done = true;
        return project_error("The host's project window changed while opening; check the open project with sv_project_overview.");
    }
    uint8_t* project = *(uint8_t**)(doc + DOCUMENT_FIELD_PROJECT);
    if (project == wait->previous_project) {
        char title[WINDOW_TITLE_UTF8];
        if (host_dialog_shown(title)) {
            wait->quiet_polls = 0;
            return none;
        }
        if (++wait->quiet_polls < OPEN_QUIET_POLLS) return none;
        open_wait_release(wait);
        *done = true;
        return project_error("The host did not open the file: its question was cancelled, or it showed a message that "
                             "the file could not be loaded. The previous project is still open.");
    }
    *done = true;

    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    bool read = buffers && project && sv_host_readable(project, PROJECT_FIELD_FILE + sizeof(void*))
                && MultiByteToWideChar(CP_UTF8, 0, wait->path_utf8, -1, buffers, PATH_MAX_UTF8)
                && host_string_to_wide(*(const char**)(project + PROJECT_FIELD_FILE), buffers + PATH_MAX_UTF8, PATH_MAX_UTF8);
    bool same = read && same_path(buffers, buffers + PATH_MAX_UTF8);
    bool converted = read && wait->legacy_version >= 0 && buffers[PATH_MAX_UTF8] == L'\0';
    free(buffers);
    if (!same && !converted) {
        open_wait_release(wait);
        return project_error("A different project was opened in the host meanwhile; check it with sv_project_overview.");
    }
    /* The host's cleanup changes the notes, so the project then no longer matches its file. */
    LONG cleanup_listed = wait->note_cleanup == SV_NOTE_CLEANUP_ASK ? 0 : InterlockedCompareExchange(&cleanup_groups, 0, 0);
    bool cleaned = cleanup_listed > 0 && wait->note_cleanup == SV_NOTE_CLEANUP_CLEAN;
    uintptr_t mark;
    if (same && current_undo_mark(doc, &mark)) *(uintptr_t*)(doc + DOCUMENT_FIELD_SAVED_MARK) = cleaned ? ~mark : mark;

    yyjson_mut_doc* out = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(out);
    yyjson_mut_doc_set_root(out, root);
    yyjson_mut_obj_add_strcpy(out, root, "path", wait->path_utf8);
    yyjson_mut_obj_add_bool(out, root, "discardedChanges", wait->discarded_changes);
    if (cleanup_listed > 0) {
        yyjson_mut_val* cleanup = yyjson_mut_obj_add_obj(out, root, "noteCleanup");
        yyjson_mut_obj_add_str(out, cleanup, "answer", cleaned ? "clean" : "keep");
        yyjson_mut_obj_add_int(out, cleanup, "groups", cleanup_listed);
        yyjson_mut_obj_add_str(out, cleanup, "note", cleaned
            ? "The host found groups where more than 10% of the notes overlap the next note or end at most 1/32 "
              "note before it, and cleaned them up as its \"Clean it up automatically.\" answer does: each such "
              "note now ends exactly where the next one starts, and a note starting together with the next one "
              "was removed. The project no longer matches its file and counts as unsaved; save it with "
              "sv_save_project to keep the cleanup."
            : "The host found groups where more than 10% of the notes overlap the next note or end at most 1/32 "
              "note before it. They were kept as in the file, as the host's \"I will process it manually.\" "
              "answer does.");
    }
    if (converted) {
        yyjson_mut_obj_add_bool(out, root, "converted", true);
        yyjson_mut_val* lost = wait->lost_voices ? yyjson_mut_doc_get_root(wait->lost_voices) : NULL;
        yyjson_mut_obj_add_str(out, root, "note", lost
            ? "The file is in the Synthesizer V Studio 1 format. The host converted it with either answer to its "
              "question (\"Convert\" also turns the pitch deviation curve into pitch control points, \"Import\" keeps "
              "the curve) and opened the result as an untitled, unsaved project; save it with sv_save_project and a "
              "new path to keep it. The conversion moved each track's main-group notes into new groups named after "
              "the track (\"<track> 1\", \"<track> 2\", ...) without the track's voice settings, which lostTrackVoices "
              "lists: apply each \"voice\" with NoteGroupReference:setVoice to those groups of that track, and where "
              "\"vocalModeInherited\" is false also call SVMCP.setVocalModeInherited(ref, false) on them. The "
              "track's other groups already carry these settings."
            : "The file is in the Synthesizer V Studio 1 format. The host converted it with either answer to its "
              "question (\"Convert\" also turns the pitch deviation curve into pitch control points, \"Import\" keeps "
              "the curve) and opened the result as an untitled, unsaved project; save it with sv_save_project and a "
              "new path to keep it.");
        if (lost) yyjson_mut_obj_add_val(out, root, "lostTrackVoices", yyjson_mut_val_mut_copy(out, lost));
    }
    SvProjectResult r = { yyjson_mut_write(out, 0, NULL), true, false };
    yyjson_mut_doc_free(out);
    open_wait_release(wait);
    if (!r.text) return project_error("Out of memory.");
    return r;
}

static SvProjectResult open_checked(uint8_t* doc, const char* requested, bool discard_changes,
                                    SvNoteCleanup note_cleanup, wchar_t* full, wchar_t* scratch, SvProjectOpenWait* wait) {
    const char* bad = sv_path_absolute(requested, full, scratch,
        "Invalid arguments: \"path\" must be an absolute path such as C:\\songs\\song.svp.");
    if (bad) return project_error(bad);
    if (!has_svp_extension(full)) return project_error("Invalid arguments: \"path\" must end in .svp.");
    bool is_dir = false;
    FILETIME unused;
    if (!file_time(full, &is_dir, &unused)) return project_error("The project file does not exist.");
    if (is_dir) return project_error("The path is a folder, not a project file.");
    int64_t version;
    const char* invalid = svp_problem(full, &version, &wait->lost_voices);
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

    bool unsaved;
    if (!project_modified(doc, &unsaved)) return project_error("Could not read the open project's undo history from the host.");
    if (unsaved && !discard_changes) {
        return project_error("The open project has unsaved changes. Save it first with sv_save_project, "
                             "or pass discardChanges=true to drop them.");
    }
    if (note_cleanup != SV_NOTE_CLEANUP_ASK) {
        const char* hook_problem = cleanup_hook_ready();
        if (hook_problem) return project_error(hook_problem);
    }

    char* path_utf8 = wide_to_utf8(full);
    if (!path_utf8) return project_error("Out of memory.");
    const char* file = sv_host_string_from_utf8(path_utf8);
    if (!file || file == sv_host_empty_string()) {
        free(path_utf8);
        return project_error("Could not create the host path string; nothing was opened.");
    }

    wait->document = doc;
    wait->previous_project = *(void**)(doc + DOCUMENT_FIELD_PROJECT);
    wait->path_utf8 = path_utf8;
    wait->discarded_changes = unsaved;
    wait->legacy_version = version >= 0 && version < OPEN_CURRENT_FORMAT_VERSION ? version : -1;
    wait->note_cleanup = note_cleanup;
    InterlockedExchange(&cleanup_groups, 0);
    InterlockedExchange(&cleanup_answer, note_cleanup);
    ((OpenFileFn)(sv_host_base() + RVA_DOCUMENT_OPEN_FILE))(doc, &file, NULL, false);   /* consumes file */
    bool done;
    return open_finish(wait, &done);
}

/* Turn the `je rel8` whose opcode ends the verified bytes at rva into a `jmp rel8`. */
static bool always_jump(uint32_t rva, const uint8_t* expected, size_t size) {
    if (!project_bytes_match(rva, expected, size)) return false;
    uint8_t* opcode = (uint8_t*)(sv_host_base() + rva + size - 1);
    DWORD old;
    if (!VirtualProtect(opcode, 1, PAGE_EXECUTE_READWRITE, &old)) return false;
    *(volatile uint8_t*)opcode = 0xeb;
    VirtualProtect(opcode, 1, old, &old);
    FlushInstructionCache(GetCurrentProcess(), opcode, 1);
    return true;
}

const char* sv_project_import_unchanged(void) {
    const char* problem = verify_project_host();
    if (problem) return problem;
    problem = cleanup_hook_ready();
    bool chooser = always_jump(RVA_MP3_CHOOSER_SITE, BYTES_MP3_CHOOSER_SITE, sizeof(BYTES_MP3_CHOOSER_SITE));
    bool open = always_jump(RVA_MP3_OPEN_SITE, BYTES_MP3_OPEN_SITE, sizeof(BYTES_MP3_OPEN_SITE));
    if (!problem && !(chooser && open)) {
        problem = "Could not redirect the host's question about converting MP3 files, so the host still asks it.";
    }
    return problem;
}

SvProjectResult sv_project_open(const char* path, bool discard_changes, SvNoteCleanup note_cleanup,
                                SvProjectOpenWait* wait) {
    memset(wait, 0, sizeof(*wait));
    const char* problem = verify_project_host();
    if (problem) return project_error(problem);

    uint8_t* doc = open_document();
    if (!doc) return project_error("No project window is open in the host.");

    wchar_t* buffers = malloc(sizeof(wchar_t) * PATH_MAX_UTF8 * 2);
    if (!buffers) return project_error("Out of memory.");
    SvProjectResult r = open_checked(doc, path, discard_changes, note_cleanup, buffers, buffers + PATH_MAX_UTF8, wait);
    free(buffers);
    if (!wait->path_utf8) open_wait_release(wait);   /* refused before the host was called */
    return r;
}

SvProjectResult sv_project_open_poll(SvProjectOpenWait* wait, bool last) {
    if (!wait->path_utf8) return project_error("No open is in progress.");
    bool done;
    SvProjectResult r = open_finish(wait, &done);
    if (done || !last) return r;
    bool legacy = wait->legacy_version >= 0;
    char* lost = wait->lost_voices ? yyjson_mut_write(wait->lost_voices, 0, NULL) : NULL;
    open_wait_release(wait);
    char title[WINDOW_TITLE_UTF8 + 4] = "";
    char found[WINDOW_TITLE_UTF8];
    if (host_dialog_shown(found)) snprintf(title, sizeof(title), " \"%s\"", found);
    size_t size = WINDOW_TITLE_UTF8 + 800 + (lost ? strlen(lost) : 0);
    char* message = malloc(size);
    if (!message) {
        free(lost);
        return project_error("Out of memory.");
    }
    snprintf(message, size, "The host is still waiting for an answer in its window%s. Once answered it opens the "
             "file; check the result with sv_project_overview. sv_open_project is refused while that window is "
             "shown.%s%s%s", title,
             legacy ? " The file is in the Synthesizer V Studio 1 format, and the host asks how to convert it; with "
                      "either answer the converted copy opens as an untitled, unsaved project." : "",
             lost ? " The conversion moves each track's main-group notes into new groups named after the track "
                    "(\"<track> 1\", \"<track> 2\", ...) without the track's voice settings; apply each \"voice\" "
                    "below with NoteGroupReference:setVoice to those groups, and where \"vocalModeInherited\" is "
                    "false also call SVMCP.setVocalModeInherited(ref, false) on them: " : "",
             lost ? lost : "");
    free(lost);
    SvProjectResult error = project_error(message);
    free(message);
    return error;
}

void sv_project_open_abandon(SvProjectOpenWait* wait) {
    open_wait_release(wait);
}

/* ---- Voice-to-MIDI (Extract Notes from Audio) ---- */

typedef struct {
    double values[4];        /* the third is 1 - sensitivity / 100; the others are the dialog's fixed constants */
    int32_t count;           /* the dialog's fixed 20 */
    uint8_t round_pitch;     /* "Round pitch to the nearest semitone" */
    uint8_t lyrics;          /* "Phonetic lyrics transcription" */
    uint8_t padding[2];
    const char* language;    /* juce::String: "" (Auto), "english", "mandarin" or "japanese" */
} ExtractSettings;
_Static_assert(offsetof(ExtractSettings, count) == 0x20, "settings layout");
_Static_assert(offsetof(ExtractSettings, round_pitch) == 0x24, "settings layout");
_Static_assert(offsetof(ExtractSettings, lyrics) == 0x25, "settings layout");
_Static_assert(offsetof(ExtractSettings, language) == 0x28, "settings layout");

typedef struct {
    void** data;
    int32_t allocated;
    int32_t size;
} HostPointerArray;   /* juce::Array<T*> */

typedef void (*ExtractNotesFn)(void* document, const HostPointerArray* refs, ExtractSettings* settings);

static const char* verify_extract_host(void) {
    const char* problem = verify_project_host();
    if (problem) return problem;
    static const char* extract_problem;
    static bool done;
    if (done) return extract_problem;
    if (!project_bytes_match(RVA_EXTRACT_NOTES, BYTES_EXTRACT_NOTES, sizeof(BYTES_EXTRACT_NOTES))
        || !project_bytes_match(RVA_EXTRACT_NOTES_CALL, BYTES_EXTRACT_NOTES_CALL, sizeof(BYTES_EXTRACT_NOTES_CALL))
        || !project_bytes_match(RVA_REF_AUDIO_FILE, BYTES_REF_AUDIO_FILE, sizeof(BYTES_REF_AUDIO_FILE))
        || !project_bytes_match(RVA_EXTRACT_DEFAULTS_SITE, BYTES_EXTRACT_DEFAULTS, sizeof(BYTES_EXTRACT_DEFAULTS))
        || !project_bytes_match(RVA_EXTRACT_SENSITIVITY_SITE, BYTES_EXTRACT_SENSITIVITY, sizeof(BYTES_EXTRACT_SENSITIVITY))) {
        extract_problem = "Host code at the Voice-to-MIDI location does not match verified 2.3.1.0 bytes.";
    } else {
        const double* a = (const double*)(sv_host_base() + RVA_EXTRACT_DEFAULTS_A);
        const double* b = (const double*)(sv_host_base() + RVA_EXTRACT_DEFAULTS_B);
        const double* percent = (const double*)(sv_host_base() + RVA_EXTRACT_PERCENT);
        const double* one = (const double*)(sv_host_base() + RVA_EXTRACT_ONE);
        if (!sv_host_readable(a, 16) || !sv_host_readable(b, 16) || !sv_host_readable(percent, 8)
            || !sv_host_readable(one, 8) || *percent != 100.0 || *one != 1.0) {
            extract_problem = "Host Voice-to-MIDI constants do not match verified 2.3.1.0 values.";
        }
    }
    done = true;
    return extract_problem;
}

SvProjectResult sv_project_extract_notes(int track_index, const char* language, double sensitivity,
                                         bool round_pitch, bool lyrics, int* tracks_before) {
    const char* problem = verify_extract_host();
    if (problem) return project_error(problem);
    void* doc = sv_host_document();
    int count = sv_voice_track_count();
    if (!doc || count < 0) return project_error("The open project could not be read.");
    if (track_index < 1 || track_index > count) return project_error("No track has this trackIndex.");
    uint8_t* ref = (uint8_t*)sv_voice_group_ref(track_index, 1);
    if (!ref || !sv_host_readable(ref, REF_FIELD_AUDIO_SOURCE + sizeof(void*))) {
        return project_error("The track's main group could not be read.");
    }
    if (!*(void**)(ref + REF_FIELD_AUDIO_SOURCE)) {
        return project_error("This track is not an audio track; give the trackIndex of an audio track.");
    }

    const char* host_language = language[0] ? sv_host_string_from_utf8(language) : sv_host_empty_string();
    if (!host_language) return project_error("Could not create the host language string.");
    const double* a = (const double*)(sv_host_base() + RVA_EXTRACT_DEFAULTS_A);
    const double* b = (const double*)(sv_host_base() + RVA_EXTRACT_DEFAULTS_B);
    ExtractSettings settings = {
        .values = { a[0], a[1], 1.0 - sensitivity / 100.0, b[1] },
        .count = 20,
        .round_pitch = round_pitch ? 1 : 0,
        .lyrics = lyrics ? 1 : 0,
        .language = host_language,
    };
    void* slot = ref;
    HostPointerArray refs = { &slot, 1, 1 };
    ((ExtractNotesFn)(sv_host_base() + RVA_EXTRACT_NOTES))(doc, &refs, &settings);   /* destroys settings.language */
    *tracks_before = count;
    SvProjectResult r = { NULL, true, false };
    return r;
}

SvProjectResult sv_project_extract_notes_poll(int tracks_before, int source_track) {
    int count = sv_voice_track_count();
    if (count < 0) return project_error("The open project could not be read.");
    if (count <= tracks_before) {
        SvProjectResult pending = { NULL, false, false };
        return pending;
    }
    /* The host places the notes as if the audio started at the project start: measured on 2.3.1.0 with the audio
       reference moved to 1.1892 s, every extracted note came out exactly that much early. So the new groups are
       moved later by the audio reference's offset, as one more undo step. */
    char source[1536];
    snprintf(source, sizeof(source),
        "local p = SV:getProject() local axis = p:getTimeAxis() local out = {} "
        "local shift = p:getTrack(%d):getGroupReference(1):getTimeOffset() "
        "if shift ~= 0 then p:newUndoRecord() end "
        "for i = %d, p:getNumTracks() do local t = p:getTrack(i) local groups = {} "
        "for j = 1, t:getNumGroups() do local r = t:getGroupReference(j) local g = r:getTarget() "
        "if j > 1 and shift ~= 0 then r:setTimeOffset(r:getTimeOffset() + shift) end "
        "groups[#groups + 1] = {name = g:getName(), notes = g:getNumNotes(), "
        "offsetSeconds = axis:getSecondsFromBlick(r:getTimeOffset())} end "
        "out[#out + 1] = {trackIndex = i, trackName = t:getName(), groups = groups} end "
        "return {tracks = out, audioOffsetSeconds = axis:getSecondsFromBlick(shift)}", source_track, tracks_before + 1);
    SvLuaResult lua = sv_lua_run(source, NULL, NULL, false);
    free(lua.deferred);
    SvProjectResult r = { lua.text, lua.ok, lua.executed };
    if (!lua.ok && !lua.text) r.text = _strdup("The host added a track, but it could not be described through Lua.");
    return r;
}
