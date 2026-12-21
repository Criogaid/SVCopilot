/**
 * Singer listing, undoable database binding, vocal-mode inheritance and phoneme timing
 * for Synthesizer V Studio Pro 1.11.0b1.
 *
 * Group references, the vocalModeInherited byte, the seven-string database on a reference,
 * and the installed-voicebank library are this build's own objects. Vocal-mode names come
 * from the version object's vtable slot +0x38. Phoneme timing reads the note's phonemes
 * string and the relative weights in attributes.dur (systemAttributes.dur when that array
 * is empty), then places them across the note with the project's tempo map.
 *
 * Official SV.* Lua does not expose singer enumeration, a voicebank's vocal-mode names,
 * or the per-group vocalModeInherited flag.
 */
#include <windows.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_flat.h"
#include "sv_voice.h"

typedef struct {
    const char* name;
    const char* language;
    const char* language_override;
    const char* backend_type;
    const char* version;
} HostDbInfo;

static SvVoiceResult voice_error(const char* message) {
    SvVoiceResult r = { _strdup(message), false };
    return r;
}

static yyjson_mut_val* add_db_json(yyjson_mut_doc* doc, yyjson_mut_val* parent, const char* key, const HostDbInfo* info) {
    char buf[512];
    yyjson_mut_val* obj = key ? yyjson_mut_obj_add_obj(doc, parent, key) : yyjson_mut_arr_add_obj(doc, parent);
    const char* fields[5] = { info->name, info->language, info->language_override, info->backend_type, info->version };
    const char* names[5] = { "name", "language", "languageOverride", "backendType", "version" };
    for (int i = 0; i < 5; i++) {
        if (!sv_flat_copy_text(fields[i], buf, sizeof(buf))) buf[0] = '\0';
        yyjson_mut_obj_add_strcpy(doc, obj, names[i], buf);
    }
    return obj;
}

static SvVoiceResult finish_json(yyjson_mut_doc* doc) {
    char* text = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    SvVoiceResult result = { text, text != NULL };
    return result;
}

/* 1.11.0b1 group references, vocal-mode inheritance and saved databases. */

#define FLAT_TRACK_NAME         0x030u
#define FLAT_TRACK_MAIN_REF     0x228u
#define FLAT_TRACK_EXTRAS       0x4e0u
#define FLAT_TRACK_EXTRA_COUNT  0x4ecu
#define FLAT_TRACK_EDIT_DEPTH   0x4f0u
#define FLAT_REF_PARENT         0x028u
#define FLAT_REF_IS_MAIN        0x040u
#define FLAT_REF_DB             0x0f0u
#define FLAT_REF_DB_SLOTS       7
#define FLAT_REF_VOICE          0x130u
#define FLAT_VOICE_INHERITED    0x084u
#define FLAT_REF_INHERITED      (FLAT_REF_VOICE + FLAT_VOICE_INHERITED)
#define FLAT_REF_SNAPSHOT       0x2b0u
#define FLAT_REF_BYTES          0x2b8u
#define FLAT_REF_VTABLE         0x00b15d50u
#define FLAT_DB_NAME            0
#define FLAT_DB_LANGUAGE        1
#define FLAT_DB_OVERRIDE        3
#define FLAT_DB_PHONESET_OVER   4
#define FLAT_DB_BACKEND         5
#define FLAT_DB_VERSION         6

#define FLAT_RVA_UNDO           0x006591c0u
#define FLAT_RVA_BEGIN          0x0053bcc0u
#define FLAT_RVA_BEGIN_DEPTH    0x0053bcd5u
#define FLAT_RVA_END            0x0053b8d0u
#define FLAT_RVA_END_DEPTH      0x0053bc81u
#define FLAT_RVA_SET_DB         0x0053de40u
#define FLAT_RVA_SET_DB_FIELD   0x0053de80u
#define FLAT_RVA_TRACK_COUNT    0x004b6f05u
#define FLAT_RVA_TRACK_ARRAY    0x004b6f11u
#define FLAT_RVA_TRACK_NAME     0x004b6f1cu
#define FLAT_RVA_GROUP_COUNT    0x004f58f7u
#define FLAT_RVA_GROUP_MAIN     0x004f5930u
#define FLAT_RVA_GROUP_EXTRAS   0x004f5951u
#define FLAT_RVA_IS_MAIN        0x0049bb07u
#define FLAT_RVA_REF_VT         0x0054fcacu
#define FLAT_RVA_VOICE          0x0054ebfdu
#define FLAT_RVA_INHERITED      0x0055c5a4u
#define FLAT_RVA_DB             0x0054eaebu
/* Installed voicebanks: a 96-byte library at this global. */
#define FLAT_RVA_LIBRARY        0x00d4e948u
#define FLAT_RVA_LIBRARY_LOAD   0x0001544fu
#define FLAT_RVA_LIBRARY_VT     0x000154eau
#define FLAT_LIBRARY_VTABLE     0x00b08dc0u
#define FLAT_RVA_LIBRARY_DATA   0x0041adffu
#define FLAT_RVA_LIBRARY_COUNT  0x0041ae0au
#define FLAT_RVA_LIB_KEY        0x0064b3dcu
#define FLAT_RVA_LIB_MINOR      0x0064b3e7u
#define FLAT_RVA_LIB_VER_BEGIN  0x0064b3eeu
#define FLAT_RVA_LIB_VER_END    0x0064b3f2u
#define FLAT_RVA_LIB_VER_KEY    0x0064b413u
#define FLAT_RVA_LIB_VER_MINOR  0x0064b41du
#define FLAT_RVA_FILL_DB        0x0041a560u
#define FLAT_RVA_FILL_DB_NAME   0x0041a56fu
#define FLAT_LIBRARY_LOCK       0x018u
#define FLAT_ENTRY_NAME         0x000u
#define FLAT_ENTRY_KEY          0x020u
#define FLAT_ENTRY_MINOR        0x028u
#define FLAT_ENTRY_VERS         0x038u
#define FLAT_ENTRY_VERS_END     0x040u
#define FLAT_VER_KEY            0x028u
#define FLAT_VER_MINOR          0x030u

static const char FLAT_GROUP_BYTES[] =
    "Host code at a 1.11.0b1 group-reference location does not match the verified bytes.";
static const char FLAT_DB_BYTES[] =
    "Host code at a 1.11.0b1 voice-database location does not match the verified bytes.";
static const char FLAT_EDIT_BYTES[] =
    "Host code at a 1.11.0b1 group-reference edit location does not match the verified bytes.";

static const uint8_t BYTES_FLAT_TRACK_COUNT[] = { 0x41,0x3b,0xb6,0xb4,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_TRACK_ARRAY[] = { 0x49,0x8b,0x86,0xa8,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_TRACK_NAME[] = { 0x4d,0x8b,0x4d,0x30 };
static const uint8_t BYTES_FLAT_GROUP_COUNT[] = { 0x44,0x8b,0xa8,0xec,0x04,0x00,0x00 };
static const uint8_t BYTES_FLAT_GROUP_MAIN[] = { 0x48,0x8d,0x96,0x28,0x02,0x00,0x00 };
static const uint8_t BYTES_FLAT_GROUP_EXTRAS[] = { 0x48,0x8b,0x86,0xe0,0x04,0x00,0x00 };
static const uint8_t BYTES_FLAT_IS_MAIN[] = { 0x38,0x5a,0x40,0x74,0x04,0x8b };
static const uint8_t BYTES_FLAT_REF_VT[] = { 0x48,0x8d,0x05,0x9d,0x60,0x5c,0x00,0x48,0x89,0x03 };
static const uint8_t BYTES_FLAT_VOICE[] = { 0x4c,0x8d,0x86,0x30,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_INHERITED[] = { 0x41,0x88,0x86,0x84,0x00,0x00 };
static const uint8_t BYTES_FLAT_DB_LEA[] = { 0x4c,0x8d,0x86,0xf0,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_UNDO[] = {
    0x48,0x8b,0x49,0x28,0x48,0x85,0xc9,0x74,0x07,0x48,0x8b,0x01,0x48,0xff,0x60,0x40,0xc3 };
static const uint8_t BYTES_FLAT_BEGIN_DEPTH[] = { 0xff,0x81,0xf0,0x04,0x00,0x00 };
static const uint8_t BYTES_FLAT_END_DEPTH[] = { 0x83,0xae,0xf0,0x04,0x00,0x00,0x01 };
static const uint8_t BYTES_FLAT_SET_DB_FIELD[] = { 0x48,0x81,0xc1,0xf0,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_LIBRARY_LOAD[] = { 0x48,0x8b,0x05,0xf2,0x94,0xd3,0x00 };
static const uint8_t BYTES_FLAT_LIBRARY_VT[] = { 0x48,0x8d,0x05,0xcf,0x38,0xaf,0x00,0x48,0x89,0x03 };
static const uint8_t BYTES_FLAT_LIBRARY_DATA[] = { 0x48,0x8b,0x7b,0x08 };
static const uint8_t BYTES_FLAT_LIBRARY_COUNT[] = { 0x48,0x63,0x43,0x14 };
static const uint8_t BYTES_FLAT_LIB_KEY[] = { 0xf2,0x0f,0x10,0x41,0x20 };
static const uint8_t BYTES_FLAT_LIB_MINOR[] = { 0x8b,0x41,0x28 };
static const uint8_t BYTES_FLAT_LIB_VER_BEGIN[] = { 0x48,0x8b,0x79,0x38 };
static const uint8_t BYTES_FLAT_LIB_VER_END[] = { 0x4c,0x8b,0x61,0x40 };
static const uint8_t BYTES_FLAT_LIB_VER_KEY[] = { 0xf2,0x0f,0x10,0x41,0x28 };
static const uint8_t BYTES_FLAT_LIB_VER_MINOR[] = { 0x8b,0x51,0x30 };
static const uint8_t BYTES_FLAT_FILL_DB_NAME[] = { 0x48,0x8b,0x49,0x18 };
static const uint8_t BYTES_FLAT_MODES_CALL[] = { 0xff,0x50,0x38 };
static const uint8_t BYTES_FLAT_MODE_DTOR[] = { 0x39,0x59,0x0c };
static const uint8_t BYTES_FLAT_NOTE_GROUP[] = { 0x48,0x8b,0xb8,0xa0,0x02,0x00,0x00 };
static const uint8_t BYTES_FLAT_NOTE_COUNT[] = { 0x83,0xb9,0x8c,0x00,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_NOTE_DATA[] = { 0x48,0x8b,0x8d,0x80,0x00,0x00,0x00 };
static const uint8_t BYTES_FLAT_NOTE_INDEX[] = { 0x4a,0x8b,0x3c,0xf9 };
static const uint8_t BYTES_FLAT_BLICK_OFF[] = { 0x48,0x89,0x46,0x48 };
static const uint8_t BYTES_FLAT_PHONEMES[] = { 0x49,0x89,0x4e,0x40 };
static const uint8_t BYTES_FLAT_ONSET[] = { 0x49,0x89,0x46,0x60 };
static const uint8_t BYTES_FLAT_DURATION[] = { 0x49,0x89,0x46,0x68 };
static const uint8_t BYTES_FLAT_ATTR[] = { 0x49,0x8d,0x56,0x78 };
static const uint8_t BYTES_FLAT_SYSATTR[] = { 0x49,0x8d,0x96,0x08,0x01,0x00,0x00 };
static const uint8_t BYTES_FLAT_DUR_COUNT[] = { 0x45,0x89,0x77,0x4c };
static const uint8_t BYTES_FLAT_DUR_CAP[] = { 0x41,0x3b,0x4f,0x48 };
static const uint8_t BYTES_FLAT_DUR_DATA[] = { 0x49,0x8b,0x47,0x40 };
/* lea time vtable; mov [rcx+30h], rax. The getter offsets are relative to note+0x30. */
static const uint8_t BYTES_FLAT_TIME_VT[] = { 0x48,0x8d,0x05,0xad,0x66,0x5f,0x00,0x48,0x89,0x41,0x30 };
static const uint8_t BYTES_FLAT_TIME_SLOTS[] = {
    0x70,0xdc,0x51,0x40,0x01,0x00,0x00,0x00, 0x50,0xdc,0x51,0x40,0x01,0x00,0x00,0x00 };
/* cmp byte [rcx+1F8h],0; jnz use [rcx+200h]; else [rcx+30h]. On the note that is +0x228 / +0x230 / +0x60. */
static const uint8_t BYTES_FLAT_TIME_ONSET[] = {
    0x80,0xb9,0xf8,0x01,0x00,0x00,0x00,0x74,0x08,0x48,0x8b,0x81,0x00,0x02,0x00,0x00,0xc3,0x48,0x8b,0x41,0x30,0xc3 };
/* Same shape: flag +0x228, alternate duration +0x238, duration +0x68. */
static const uint8_t BYTES_FLAT_TIME_DUR[] = {
    0x80,0xb9,0xf8,0x01,0x00,0x00,0x00,0x74,0x08,0x48,0x8b,0x81,0x08,0x02,0x00,0x00,0xc3,0x48,0x8b,0x41,0x38,0xc3 };
/* mov rcx, [rax+2648h]; add rcx, 40h. */
static const uint8_t BYTES_FLAT_TIME_AXIS[] = { 0x48,0x8b,0x88,0x48,0x26,0x00,0x00,0x48,0x83,0xc1,0x40 };
/* sub_140535DB0: blicks to seconds through the tempo marks at axis+0x40 / count +0x4C. */
static const uint8_t BYTES_FLAT_SECONDS[] = {
    0x48,0x83,0xec,0x28,0x83,0x79,0x4c,0x00,0x4c,0x8b,0xca,0x4c,0x8b,0xd9,0x75,0x25,
    0x0f,0x57,0xc0,0xf2,0x48,0x0f,0x2a,0xc2,0xf2,0x0f,0x59,0x05,0x08,0xdc,0x61,0x00,
    0xf2,0x0f,0x5e,0x05,0x48,0xdc,0x61,0x00,0xf2,0x0f,0x5e,0x05,0x90,0xde,0x61,0x00,
    0x48,0x83,0xc4,0x28,0xc3,0x48,0x63,0x51,0x4c,0x45,0x33,0xd2,0x85,0xd2,0x7e,0x09,
    0x48,0x8b,0x41,0x40,0x48,0x8b,0x08,0xeb,0x03,0x49,0x8b,0xca,0x4c,0x3b,0x09,0x7d,
    0x2e,0x85,0xd2,0x7e,0x07,0x49,0x8b,0x43,0x40,0x4c,0x8b,0x10,0x0f,0x57,0xc0,0xf2,
    0x49,0x0f,0x2a,0xc1,0xf2,0x0f,0x59,0x05,0xbc,0xdb,0x61,0x00,0xf2,0x41,0x0f,0x5e,
    0x42,0x08,0xf2,0x0f,0x5e,0x05,0x46,0xde,0x61,0x00,0x48,0x83,0xc4,0x28,0xc3,0x49,
    0x8b,0x4b,0x40,0x4c,0x8b,0xc2,0x85,0xd2,0x7e,0x05,0x4c,0x8b,0x54,0xd1,0xf8,0x4d,
    0x39,0x0a,0x7f,0x06,0x4e,0x8d,0x14,0xc1,0xeb,0x3e,0x4c,0x8b,0xd1,0x85,0xd2,0x7e,
    0x37,0x49,0x8b,0xc0,0x48,0x99,0x48,0x2b,0xc2,0x48,0xd1,0xf8,0x49,0x8b,0x0c,0xc2,
    0x49,0x8d,0x14,0xc2,0x4c,0x39,0x09,0x7d,0x13,0x48,0xc7,0xc1,0xff,0xff,0xff,0xff,
    0x4c,0x8d,0x52,0x08,0x48,0x2b,0xc8,0x4c,0x03,0xc1,0xeb,0x03,0x4c,0x8b,0xc0,0x4d,
    0x85,0xc0,0x7f,0xcd,0x49,0x8b,0x4b,0x40,0x0f,0x57,0xc0,0x49,0x8d,0x42,0xf8,0x48,
    0x3b,0xc1,0x48,0x0f,0x43,0xc8,0x48,0x8b,0x01,0x4c,0x2b,0x08,0xf2,0x49,0x0f,0x2a,
    0xc1,0xf2,0x0f,0x59,0x05,0x2f,0xdb,0x61,0x00,0xf2,0x0f,0x5e,0x40,0x08,0xf2,0x0f,
    0x5e,0x05,0xba,0xdd,0x61,0x00,0xf2,0x0f,0x58,0x40,0x10,0x48,0x83,0xc4,0x28,0xc3
};

#define FLAT_RVA_MODES_CALL  0x006467f2u
#define FLAT_RVA_MODE_DTOR   0x0000c55fu
#define FLAT_FN_MODE_DTOR    0x0000c550u

/* Note group lives at the reference +0x2A0: pointer array +0x80, count +0x8C. */
#define FLAT_RVA_NOTE_GROUP  0x005e5bfau
#define FLAT_RVA_NOTE_COUNT  0x0053ff64u
#define FLAT_RVA_NOTE_DATA   0x0053ffb1u
#define FLAT_RVA_NOTE_INDEX  0x0053ffb8u
/* Reference blickOffset, the group's origin on the project timeline. */
#define FLAT_RVA_BLICK_OFF   0x0054e9d3u
/* Note JSON loader: phonemes, onset, duration, attributes, systemAttributes, dur array. */
#define FLAT_RVA_PHONEMES    0x0054d888u
#define FLAT_RVA_ONSET       0x0054d7e7u
#define FLAT_RVA_DURATION    0x0054d812u
#define FLAT_RVA_ATTR        0x0054d9adu
#define FLAT_RVA_SYSATTR     0x0054d9d5u
#define FLAT_RVA_DUR_COUNT   0x0054d170u
#define FLAT_RVA_DUR_CAP     0x0054d1abu
#define FLAT_RVA_DUR_DATA    0x0054d1dbu
/* Time object embedded at note+0x30. Its getters read the note fields below. */
#define FLAT_RVA_TIME_VT     0x0051f87cu
#define FLAT_RVA_TIME_SLOTS  0x00b15f30u
#define FLAT_RVA_TIME_ONSET  0x0051dc70u
#define FLAT_RVA_TIME_DUR    0x0051dc50u
/* Project at document+0x2648, tempo map embedded at project+0x40. Whole converter is pinned. */
#define FLAT_RVA_TIME_AXIS   0x003ea010u
#define FLAT_RVA_SECONDS     0x00535db0u
#define FLAT_NOTE_BYTES      0x240u
#define FLAT_ATTR_USER       0x078u
#define FLAT_ATTR_SYSTEM     0x108u

typedef void (*FlatNewUndoFn)(void* ref);
typedef void (*FlatBeginEditFn)(void* track, int32_t host_index);
typedef int32_t (*FlatEndEditFn)(void* track, int32_t host_index, int32_t reorder, uint8_t undoable);
typedef void (*FlatSetDbFn)(void* ref, const char** info, uint8_t undo);
typedef void (*FlatFillDbFn)(void* version, const char** info);
typedef struct { const char** data; int32_t capacity; int32_t count; } FlatModeArray;
typedef FlatModeArray* (*FlatModesFn)(void* version, FlatModeArray* scratch);
typedef void (*FlatModeDtor)(FlatModeArray* array);

static bool flat_groups_ready(void) {
    if (!sv_flat_active()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_TRACK_COUNT, BYTES_FLAT_TRACK_COUNT, sizeof(BYTES_FLAT_TRACK_COUNT))
            && sv_flat_bytes(FLAT_RVA_TRACK_ARRAY, BYTES_FLAT_TRACK_ARRAY, sizeof(BYTES_FLAT_TRACK_ARRAY))
            && sv_flat_bytes(FLAT_RVA_TRACK_NAME, BYTES_FLAT_TRACK_NAME, sizeof(BYTES_FLAT_TRACK_NAME))
            && sv_flat_bytes(FLAT_RVA_GROUP_COUNT, BYTES_FLAT_GROUP_COUNT, sizeof(BYTES_FLAT_GROUP_COUNT))
            && sv_flat_bytes(FLAT_RVA_GROUP_MAIN, BYTES_FLAT_GROUP_MAIN, sizeof(BYTES_FLAT_GROUP_MAIN))
            && sv_flat_bytes(FLAT_RVA_GROUP_EXTRAS, BYTES_FLAT_GROUP_EXTRAS, sizeof(BYTES_FLAT_GROUP_EXTRAS))
            && sv_flat_bytes(FLAT_RVA_IS_MAIN, BYTES_FLAT_IS_MAIN, sizeof(BYTES_FLAT_IS_MAIN))
            && sv_flat_bytes(FLAT_RVA_REF_VT, BYTES_FLAT_REF_VT, sizeof(BYTES_FLAT_REF_VT))
            ? 1 : -1;
    }
    return ready > 0;
}

static bool flat_inherit_ready(void) {
    if (!flat_groups_ready()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_UNDO, BYTES_FLAT_UNDO, sizeof(BYTES_FLAT_UNDO))
            && sv_flat_bytes(FLAT_RVA_BEGIN_DEPTH, BYTES_FLAT_BEGIN_DEPTH, sizeof(BYTES_FLAT_BEGIN_DEPTH))
            && sv_flat_bytes(FLAT_RVA_END_DEPTH, BYTES_FLAT_END_DEPTH, sizeof(BYTES_FLAT_END_DEPTH))
            && sv_flat_bytes(FLAT_RVA_VOICE, BYTES_FLAT_VOICE, sizeof(BYTES_FLAT_VOICE))
            && sv_flat_bytes(FLAT_RVA_INHERITED, BYTES_FLAT_INHERITED, sizeof(BYTES_FLAT_INHERITED))
            ? 1 : -1;
    }
    return ready > 0;
}

static bool flat_db_ready(void) {
    if (!flat_groups_ready() || !sv_flat_strings_ready()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_DB, BYTES_FLAT_DB_LEA, sizeof(BYTES_FLAT_DB_LEA))
            && sv_flat_bytes(FLAT_RVA_SET_DB_FIELD, BYTES_FLAT_SET_DB_FIELD, sizeof(BYTES_FLAT_SET_DB_FIELD))
            ? 1 : -1;
    }
    return ready > 0;
}

static bool flat_ref_ok(const uint8_t* ref) {
    return ref && sv_host_readable(ref, FLAT_REF_BYTES)
        && *(const uintptr_t*)ref == sv_host_base() + FLAT_REF_VTABLE;
}

static uint8_t* flat_group_ref(uint8_t* track, int group_index) {
    if (!track || !sv_host_readable(track, FLAT_TRACK_EDIT_DEPTH + sizeof(int32_t))) return NULL;
    if (group_index == 1) {
        uint8_t* ref = track + FLAT_TRACK_MAIN_REF;
        return flat_ref_ok(ref) ? ref : NULL;
    }
    int32_t extra = *(const int32_t*)(track + FLAT_TRACK_EXTRA_COUNT);
    if (extra < 0 || extra > 65535 || group_index < 2 || group_index - 2 >= extra) return NULL;
    void** extras = *(void***)(track + FLAT_TRACK_EXTRAS);
    if (!extras || !sv_host_readable(extras, (size_t)extra * sizeof(void*))) return NULL;
    return flat_ref_ok((const uint8_t*)extras[group_index - 2]) ? (uint8_t*)extras[group_index - 2] : NULL;
}

static int32_t flat_extra_count(const uint8_t* track) {
    return *(const int32_t*)(track + FLAT_TRACK_EXTRA_COUNT);
}

static void flat_add_track_name(yyjson_mut_doc* doc, yyjson_mut_val* obj, const uint8_t* track) {
    char name[512];
    const char* raw = NULL;
    if (sv_host_readable(track + FLAT_TRACK_NAME, sizeof(char*))) raw = *(const char* const*)(track + FLAT_TRACK_NAME);
    if (!raw || !sv_flat_copy_text(raw, name, sizeof(name))) name[0] = '\0';
    yyjson_mut_obj_add_strcpy(doc, obj, "trackName", name);
}

/* Native 1.11.0b1 vocalModeParams list walk in voice serializer (0x55dcfe..0x55dd3c). */
#define FLAT_VOICE_MODES_HEAD   0x098u
#define FLAT_RVA_MODE_MAP_WALK  0x0055dcfeu
#define FLAT_RVA_MODE_NAME      0x0055dd20u
#define FLAT_RVA_MODE_VAL       0x0055dd37u
static const uint8_t BYTES_FLAT_MODE_MAP_WALK[] = {
    0x49,0x8b,0xb5,0x98,0x00,0x00,0x00, 0x48,0x8b,0x1e, 0x48,0x3b,0xde
};
static const uint8_t BYTES_FLAT_MODE_NAME[] = { 0x48,0x8b,0x43,0x10 };
static const uint8_t BYTES_FLAT_MODE_VAL[] = { 0xf3,0x0f,0x10,0x43,0x18 };

/* G2P synthesis result lookup used by SV:getPhonemesForGroup (0x50b7cc -> 0x49bae0). */
#define FLAT_DOC_SYNTH_RESULTS    0x27b8u
#define FLAT_RVA_PHONEME_SITE     0x0050b7ccu
#define FLAT_RVA_GROUP_RESULT     0x0049bae0u
#define FLAT_RVA_NOTE_RESULT_READ 0x0050b820u
static const uint8_t BYTES_FLAT_PHONEME_SITE[] = {
    0x48,0x8b,0x4b,0x08, 0x48,0x81,0xc1,0xb8,0x27,0x00,0x00, 0x48,0x8b,0xd0, 0xe8,0x01,0x03,0xf9,0xff
};
static const uint8_t BYTES_FLAT_GROUP_RESULT[] = {
    0x48,0x89,0x5c,0x24,0x10, 0x48,0x89,0x74,0x24,0x18, 0x48,0x89,0x7c,0x24,0x20, 0x41
};
static const uint8_t BYTES_FLAT_NOTE_RESULT_READ[] = {
    0x48,0x8b,0x07, 0x80,0x78,0x48,0x00, 0x0f,0x85,0xb9,0x01,0x00,0x00, 0x48,0x89,0x4d,0x0f, 0x48,0x8b,0x40,0x20
};

static bool flat_slot(const uint8_t* ref, int slot, const char** out) {
    if (slot < 0 || slot >= FLAT_REF_DB_SLOTS) return false;
    if (!sv_host_readable(ref + FLAT_REF_DB + (size_t)slot * sizeof(char*), sizeof(char*))) return false;
    *out = *(const char* const*)(ref + FLAT_REF_DB + (size_t)slot * sizeof(char*));
    return *out && sv_host_readable(*out, 1);
}

static bool flat_slot_empty(const uint8_t* ref, int slot, bool* empty) {
    const char* text = NULL;
    if (!flat_slot(ref, slot, &text)) return false;
    *empty = text[0] == '\0';
    return true;
}

/* The reference whose database name is in effect. An extra group with an empty name uses the main group. */
static uint8_t* flat_db_owner(uint8_t* ref) {
    for (int depth = 0; ref && depth < 8; depth++) {
        bool empty = true;
        bool main = sv_host_readable(ref + FLAT_REF_IS_MAIN, 1) && ref[FLAT_REF_IS_MAIN] != 0;
        if (!flat_slot_empty(ref, FLAT_DB_NAME, &empty)) return NULL;
        if (main || !empty) return ref;
        if (!sv_host_readable(ref + FLAT_REF_PARENT, sizeof(void*))) return NULL;
        uint8_t* parent = *(uint8_t**)(ref + FLAT_REF_PARENT);
        if (!parent) return ref;
        uint8_t* main_ref = parent + FLAT_TRACK_MAIN_REF;
        if (!flat_ref_ok(main_ref) || main_ref == ref) return ref;
        ref = main_ref;
    }
    return ref;
}

static bool flat_fill_db(uint8_t* ref, HostDbInfo* info) {
    uint8_t* owner = flat_db_owner(ref);
    const char* slots[FLAT_REF_DB_SLOTS];
    if (!owner) return false;
    for (int i = 0; i < FLAT_REF_DB_SLOTS; i++) {
        if (!flat_slot(owner, i, &slots[i])) return false;
    }
    if (ref != owner) {
        bool empty = true;
        const char* over = NULL;
        if (!flat_slot_empty(ref, FLAT_DB_OVERRIDE, &empty) || !flat_slot(ref, FLAT_DB_OVERRIDE, &over)) return false;
        if (!empty) slots[FLAT_DB_OVERRIDE] = over;
        char version[8];
        const char* own_version = NULL;
        if (!flat_slot(ref, FLAT_DB_VERSION, &own_version) || !sv_flat_copy_text(own_version, version, sizeof(version))) {
            return false;
        }
        if (strcmp(version, "-2") != 0) slots[FLAT_DB_VERSION] = own_version;
    }
    info->name = slots[FLAT_DB_NAME];
    info->language = slots[FLAT_DB_LANGUAGE];
    info->language_override = slots[FLAT_DB_OVERRIDE];
    info->backend_type = slots[FLAT_DB_BACKEND];
    info->version = slots[FLAT_DB_VERSION];
    return true;
}

static void flat_string_retain(const char* text) {
    if (!text || text == sv_flat_empty()) return;
    InterlockedIncrement((volatile LONG*)(text - 16));
}

static void flat_db_release(const char** info) {
    for (int i = 0; i < FLAT_REF_DB_SLOTS; i++) sv_flat_release(info[i]);
}

/* Seven addref'd strings. The host setter consumes them. */
static bool flat_retain_db(uint8_t* ref, const char** out) {
    uint8_t* owner = flat_db_owner(ref);
    if (!owner) return false;
    for (int i = 0; i < FLAT_REF_DB_SLOTS; i++) {
        if (!flat_slot(owner, i, &out[i])) {
            for (int j = 0; j < i; j++) sv_flat_release(out[j]);
            return false;
        }
        flat_string_retain(out[i]);
    }
    if (ref == owner) return true;
    bool empty = true;
    const char* over = NULL;
    if (!flat_slot_empty(ref, FLAT_DB_OVERRIDE, &empty) || !flat_slot(ref, FLAT_DB_OVERRIDE, &over)) {
        flat_db_release(out);
        return false;
    }
    if (!empty) {
        sv_flat_release(out[FLAT_DB_OVERRIDE]);
        flat_string_retain(over);
        out[FLAT_DB_OVERRIDE] = over;
    }
    const char* phones = NULL;
    if (!flat_slot_empty(ref, FLAT_DB_PHONESET_OVER, &empty) || !flat_slot(ref, FLAT_DB_PHONESET_OVER, &phones)) {
        flat_db_release(out);
        return false;
    }
    if (!empty) {
        sv_flat_release(out[FLAT_DB_PHONESET_OVER]);
        flat_string_retain(phones);
        out[FLAT_DB_PHONESET_OVER] = phones;
    }
    char version[8];
    const char* own_version = NULL;
    if (!flat_slot(ref, FLAT_DB_VERSION, &own_version) || !sv_flat_copy_text(own_version, version, sizeof(version))) {
        flat_db_release(out);
        return false;
    }
    if (strcmp(version, "-2") != 0) {
        sv_flat_release(out[FLAT_DB_VERSION]);
        flat_string_retain(own_version);
        out[FLAT_DB_VERSION] = own_version;
    }
    return true;
}

static bool flat_edit_idle(const uint8_t* track, const uint8_t* ref) {
    return *(const int32_t*)(track + FLAT_TRACK_EDIT_DEPTH) == 0
        && *(const void* const*)(ref + FLAT_REF_SNAPSHOT) == NULL;
}

static void flat_write_inherited(uint8_t* track, uint8_t* ref, int group_index, bool inherited, bool new_record) {
    uintptr_t base = sv_host_base();
    int32_t host_index = group_index - 1;
    if (new_record) ((FlatNewUndoFn)(base + FLAT_RVA_UNDO))(ref);
    ((FlatBeginEditFn)(base + FLAT_RVA_BEGIN))(track, host_index);
    ref[FLAT_REF_INHERITED] = inherited ? 1 : 0;
    ((FlatEndEditFn)(base + FLAT_RVA_END))(track, host_index, -1, 1);
}

static int flat_find_group_index(uint8_t* track, const uint8_t* ref) {
    int32_t extra = flat_extra_count(track);
    if (extra < 0 || extra > 65535) return 0;
    for (int g = 1; g <= extra + 1; g++) {
        if (flat_group_ref(track, g) == ref) return g;
    }
    return 0;
}

static bool flat_library_ready(void) {
    if (!sv_flat_strings_ready()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_LIBRARY_LOAD, BYTES_FLAT_LIBRARY_LOAD, sizeof(BYTES_FLAT_LIBRARY_LOAD))
            && sv_flat_bytes(FLAT_RVA_LIBRARY_VT, BYTES_FLAT_LIBRARY_VT, sizeof(BYTES_FLAT_LIBRARY_VT))
            && sv_flat_bytes(FLAT_RVA_LIBRARY_DATA, BYTES_FLAT_LIBRARY_DATA, sizeof(BYTES_FLAT_LIBRARY_DATA))
            && sv_flat_bytes(FLAT_RVA_LIBRARY_COUNT, BYTES_FLAT_LIBRARY_COUNT, sizeof(BYTES_FLAT_LIBRARY_COUNT))
            && sv_flat_bytes(FLAT_RVA_LIB_KEY, BYTES_FLAT_LIB_KEY, sizeof(BYTES_FLAT_LIB_KEY))
            && sv_flat_bytes(FLAT_RVA_LIB_MINOR, BYTES_FLAT_LIB_MINOR, sizeof(BYTES_FLAT_LIB_MINOR))
            && sv_flat_bytes(FLAT_RVA_LIB_VER_BEGIN, BYTES_FLAT_LIB_VER_BEGIN, sizeof(BYTES_FLAT_LIB_VER_BEGIN))
            && sv_flat_bytes(FLAT_RVA_LIB_VER_END, BYTES_FLAT_LIB_VER_END, sizeof(BYTES_FLAT_LIB_VER_END))
            && sv_flat_bytes(FLAT_RVA_LIB_VER_KEY, BYTES_FLAT_LIB_VER_KEY, sizeof(BYTES_FLAT_LIB_VER_KEY))
            && sv_flat_bytes(FLAT_RVA_LIB_VER_MINOR, BYTES_FLAT_LIB_VER_MINOR, sizeof(BYTES_FLAT_LIB_VER_MINOR))
            && sv_flat_bytes(FLAT_RVA_FILL_DB_NAME, BYTES_FLAT_FILL_DB_NAME, sizeof(BYTES_FLAT_FILL_DB_NAME))
            && sv_flat_bytes(FLAT_RVA_MODES_CALL, BYTES_FLAT_MODES_CALL, sizeof(BYTES_FLAT_MODES_CALL))
            && sv_flat_bytes(FLAT_RVA_MODE_DTOR, BYTES_FLAT_MODE_DTOR, sizeof(BYTES_FLAT_MODE_DTOR))
            ? 1 : -1;
    }
    return ready > 0;
}

static void flat_info_empty(const char** info) {
    for (int i = 0; i < FLAT_REF_DB_SLOTS; i++) info[i] = sv_flat_empty();
}

/* The host's own filler. The seven slots must already be the empty sentinel; it exchanges them. */
static void flat_fill_version(void* version, const char** info) {
    ((FlatFillDbFn)(sv_host_base() + FLAT_RVA_FILL_DB))(version, info);
}

static bool flat_keys_match(const uint8_t* entry, const uint8_t* version) {
    uint64_t want, got;
    uint32_t want_minor, got_minor;
    if (!sv_host_readable(entry + FLAT_ENTRY_KEY, 12) || !sv_host_readable(version + FLAT_VER_KEY, 12)) return false;
    memcpy(&want, entry + FLAT_ENTRY_KEY, sizeof(want));
    memcpy(&got, version + FLAT_VER_KEY, sizeof(got));
    memcpy(&want_minor, entry + FLAT_ENTRY_MINOR, sizeof(want_minor));
    memcpy(&got_minor, version + FLAT_VER_MINOR, sizeof(got_minor));
    return want == got && want_minor == got_minor;
}

/* Preferred version of one library entry, or the first version. NULL when the entry has none. */
static void* flat_preferred_version(const uint8_t* entry) {
    if (!sv_host_readable(entry + FLAT_ENTRY_VERS_END, sizeof(void*))) return NULL;
    uint8_t* begin = *(uint8_t**)(entry + FLAT_ENTRY_VERS);
    uint8_t* end = *(uint8_t**)(entry + FLAT_ENTRY_VERS_END);
    if (!begin || end < begin || ((size_t)(end - begin) % 16) != 0) return NULL;
    size_t count = (size_t)(end - begin) / 16;
    if (count == 0 || count > 64 || !sv_host_readable(begin, count * 16)) return NULL;
    void* first = NULL;
    for (size_t i = 0; i < count; i++) {
        void* version = *(void**)(begin + i * 16);
        if (!version || !sv_host_readable(version, FLAT_VER_MINOR + sizeof(uint32_t))) continue;
        if (!first) first = version;
        if (flat_keys_match(entry, (const uint8_t*)version)) return version;
    }
    return first;
}

/* Fills info with owned strings. false leaves nothing owned. */
static bool flat_library_info(const uint8_t* entry, const char** info) {
    void* version = flat_preferred_version(entry);
    if (!version) return false;
    flat_info_empty(info);
    flat_fill_version(version, info);
    return true;
}

static void flat_release_control(void* control) {
    if (!control || !sv_host_readable(control, 16)) return;
    if (InterlockedExchangeAdd((volatile LONG*)((uint8_t*)control + 8), -1) != 1) return;
    void** vt = *(void***)control;
    if (!vt || !sv_host_readable(vt, 2 * sizeof(void*))) return;
    ((void (*)(void*))vt[0])(control);
    if (InterlockedExchangeAdd((volatile LONG*)((uint8_t*)control + 12), -1) == 1)
        ((void (*)(void*))vt[1])(control);
}

/* Version vtable slot +0x38, the list the Vocal Mode panel builds. Null when the slot cannot be called. */
static yyjson_mut_val* flat_mode_names(yyjson_mut_doc* doc, void* version) {
    if (!version || !sv_host_readable(version, sizeof(void*))) return yyjson_mut_null(doc);
    void** vt = *(void***)version;
    if (!vt || !sv_host_readable(vt, 8 * sizeof(void*)) || !vt[7] || !sv_host_readable(vt[7], 1)) {
        return yyjson_mut_null(doc);
    }
    FlatModeArray scratch = { 0 };
    FlatModeArray* got = ((FlatModesFn)vt[7])(version, &scratch);
    if (!got || !sv_host_readable(got, sizeof(*got))) {
        if (scratch.count > 0) ((FlatModeDtor)(sv_host_base() + FLAT_FN_MODE_DTOR))(&scratch);
        return yyjson_mut_null(doc);
    }
    int32_t count = got->count;
    bool ok = count >= 0 && count <= 256
        && (count == 0 || (got->data && sv_host_readable(got->data, (size_t)count * sizeof(char*))));
    yyjson_mut_val* arr = ok ? yyjson_mut_arr(doc) : yyjson_mut_null(doc);
    if (ok) {
        for (int32_t i = 0; i < count; i++) {
            char name[256];
            if (sv_flat_copy_text(got->data[i], name, sizeof(name)) && name[0])
                yyjson_mut_arr_add_strcpy(doc, arr, name);
        }
    }
    ((FlatModeDtor)(sv_host_base() + FLAT_FN_MODE_DTOR))(got);
    if (got != &scratch && scratch.count > 0)
        ((FlatModeDtor)(sv_host_base() + FLAT_FN_MODE_DTOR))(&scratch);
    return arr;
}

static SvVoiceResult flat_list_singers(void) {
    if (!flat_groups_ready()) return voice_error(FLAT_GROUP_BYTES);
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return voice_error("No open Synthesizer V project is available.");

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_val* installed = yyjson_mut_obj_add_arr(doc, root, "installed");
    const char* catalog = "unreadable";
    int not_ready = 0;
    if (!flat_library_ready()) catalog = "unreadable";
    else {
        uint8_t* library = *(uint8_t**)(sv_host_base() + FLAT_RVA_LIBRARY);
        if (!library) catalog = "scanning";
        else if (!sv_host_readable(library, FLAT_LIBRARY_LOCK + sizeof(CRITICAL_SECTION))
                 || *(const uintptr_t*)library != sv_host_base() + FLAT_LIBRARY_VTABLE) {
            catalog = "unreadable";
        } else if (!TryEnterCriticalSection((LPCRITICAL_SECTION)(library + FLAT_LIBRARY_LOCK))) {
            catalog = "busy";
        } else {
            int32_t count = 0;
            void** data = NULL;
            bool readable = sv_host_readable(library + 0x14, sizeof(int32_t))
                && sv_host_readable(library + 8, sizeof(void*));
            if (readable) {
                count = *(const int32_t*)(library + 0x14);
                data = *(void***)(library + 8);
                readable = count >= 0 && count <= 4096
                    && (count == 0 || (data && sv_host_readable(data, (size_t)count * 16)));
            }
            typedef struct { void* version; void* control; } HeldVersion;
            HeldVersion held[256];
            int held_count = 0;
            int usable = 0;
            if (!readable) catalog = "unreadable";
            else {
                for (int32_t i = 0; i < count; i++) {
                    const uint8_t* entry = (const uint8_t*)data[i * 2];
                    void* version = entry && sv_host_readable(entry, FLAT_ENTRY_VERS_END + sizeof(void*))
                        ? flat_preferred_version(entry) : NULL;
                    if (!version) { not_ready++; continue; }
                    void* control = data[i * 2 + 1];
                    if (held_count == 256) { not_ready++; continue; }
                    if (control && sv_host_readable(control, 16))
                        InterlockedIncrement((volatile LONG*)((uint8_t*)control + 8));
                    else control = NULL;
                    held[held_count++] = (HeldVersion){ version, control };
                }
            }
            LeaveCriticalSection((LPCRITICAL_SECTION)(library + FLAT_LIBRARY_LOCK));
            if (readable) {
                for (int i = 0; i < held_count; i++) {
                    const char* info[FLAT_REF_DB_SLOTS];
                    HostDbInfo db;
                    flat_info_empty(info);
                    flat_fill_version(held[i].version, info);
                    db.name = info[FLAT_DB_NAME];
                    db.language = info[FLAT_DB_LANGUAGE];
                    db.language_override = info[FLAT_DB_OVERRIDE];
                    db.backend_type = info[FLAT_DB_BACKEND];
                    db.version = info[FLAT_DB_VERSION];
                    yyjson_mut_val* item = add_db_json(doc, installed, NULL, &db);
                    yyjson_mut_obj_add_val(doc, item, "vocalModes", flat_mode_names(doc, held[i].version));
                    flat_db_release(info);
                    flat_release_control(held[i].control);
                    usable++;
                }
                catalog = usable == 0 ? "empty" : "ready";
            }
        }
    }
    yyjson_mut_obj_add_str(doc, root, "catalog", catalog);
    yyjson_mut_obj_add_int(doc, root, "notReady", not_ready);
    yyjson_mut_val* tracks_json = yyjson_mut_obj_add_arr(doc, root, "tracks");
    for (int32_t i = 0; i < track_count; i++) {
        uint8_t* track = (uint8_t*)tracks[i];
        uint8_t* ref = flat_group_ref(track, 1);
        if (!ref) {
            yyjson_mut_doc_free(doc);
            return voice_error("A group reference does not match the verified 1.11.0b1 layout.");
        }
        HostDbInfo db;
        if (!flat_fill_db(ref, &db)) {
            yyjson_mut_doc_free(doc);
            return voice_error("The track database is not readable.");
        }
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, tracks_json);
        yyjson_mut_obj_add_int(doc, item, "trackIndex", i + 1);
        flat_add_track_name(doc, item, track);
        add_db_json(doc, item, "database", &db);
    }
    return finish_json(doc);
}

static SvVoiceResult flat_set_singer(int track_index, int group_index, const char* singer_name,
                                     bool has_language_override, const char* language_override) {
    if (!flat_db_ready()) return voice_error(FLAT_DB_BYTES);
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return voice_error("No open Synthesizer V project is available.");
    if (track_index < 1 || track_index > track_count) return voice_error("trackIndex is out of range (1-based).");
    uint8_t* track = (uint8_t*)tracks[track_index - 1];
    uint8_t* target = flat_group_ref(track, group_index);
    if (!target) return voice_error("groupIndex is out of range (1-based; 1 is the track main group).");

    const char* info[FLAT_REF_DB_SLOTS];
    bool found = false;
    bool library_loading = false;
    if (!singer_name || !singer_name[0]) {
        flat_info_empty(info);
        found = true;
    } else if (flat_library_ready()) {
        uint8_t* library = *(uint8_t**)(sv_host_base() + FLAT_RVA_LIBRARY);
        if (!library) library_loading = true;
        else if (sv_host_readable(library, FLAT_LIBRARY_LOCK + sizeof(CRITICAL_SECTION))
                 && *(const uintptr_t*)library == sv_host_base() + FLAT_LIBRARY_VTABLE
                 && TryEnterCriticalSection((LPCRITICAL_SECTION)(library + FLAT_LIBRARY_LOCK))) {
            int32_t count = sv_host_readable(library + 0x14, sizeof(int32_t)) ? *(const int32_t*)(library + 0x14) : -1;
            void** data = sv_host_readable(library + 8, sizeof(void*)) ? *(void***)(library + 8) : NULL;
            if (count == 0) library_loading = true;
            if (count > 0 && count <= 4096 && data && sv_host_readable(data, (size_t)count * 16)) {
                for (int32_t i = 0; i < count && !found; i++) {
                    const uint8_t* entry = (const uint8_t*)data[i * 2];
                    const char* name_ptr = NULL;
                    char name[512];
                    if (!entry || !sv_host_readable(entry, sizeof(char*))) continue;
                    name_ptr = *(const char* const*)entry;
                    if (!sv_flat_copy_text(name_ptr, name, sizeof(name)) || strcmp(name, singer_name) != 0) continue;
                    if (!flat_library_info(entry, info)) continue;
                    found = true;
                }
            }
            LeaveCriticalSection((LPCRITICAL_SECTION)(library + FLAT_LIBRARY_LOCK));
        } else if (library) library_loading = true;
    }
    if (!found) {
        for (int32_t t = 0; t < track_count && !found; t++) {
            uint8_t* donor_track = (uint8_t*)tracks[t];
            int32_t extra = flat_extra_count(donor_track);
            if (extra < 0 || extra > 65535) continue;
            for (int g = 1; g <= extra + 1 && !found; g++) {
                uint8_t* donor = flat_group_ref(donor_track, g);
                HostDbInfo db;
                char name[512];
                if (!donor || !flat_fill_db(donor, &db)) continue;
                if (!sv_flat_copy_text(db.name, name, sizeof(name)) || strcmp(name, singer_name) != 0) continue;
                if (!flat_retain_db(donor, info)) return voice_error("The track database is not readable.");
                found = true;
            }
        }
    }
    if (!found && library_loading) {
        return voice_error("The host is still loading its voicebank list; retry in a moment (sv_list_singers reports "
                           "catalog \"ready\" once it can be read).");
    }
    if (!found) {
        return voice_error("Singer not found among installed voicebanks or current project tracks. "
                           "Call sv_list_singers to inspect available names.");
    }
    if (has_language_override) {
        /* 1.11 renders a voicebank only in its own language: another override leaves the group's synthesis jobs
           open indefinitely and the host reports no error, so every later export waits forever. */
        if (language_override && language_override[0] && strcmp(language_override, info[FLAT_DB_LANGUAGE]) != 0) {
            char message[360];
            snprintf(message, sizeof(message), "Synthesizer V Studio Pro 1.11.0b1 renders a voicebank only in its "
                     "own language (\"%s\"): languageOverride \"%s\" would leave its synthesis jobs open "
                     "indefinitely. Use \"\" or \"%s\", or pick a voicebank recorded for that language.",
                     info[FLAT_DB_LANGUAGE], language_override, info[FLAT_DB_LANGUAGE]);
            flat_db_release(info);
            return voice_error(message);
        }
        const char* replaced = sv_flat_from_utf8(language_override ? language_override : "");
        if (!replaced) {
            flat_db_release(info);
            return voice_error("Could not set the language override.");
        }
        sv_flat_release(info[FLAT_DB_OVERRIDE]);
        info[FLAT_DB_OVERRIDE] = replaced;
    }

    uintptr_t base = sv_host_base();
    ((FlatNewUndoFn)(base + FLAT_RVA_UNDO))(target);
    ((FlatSetDbFn)(base + FLAT_RVA_SET_DB))(target, info, 1);

    HostDbInfo after;
    if (!flat_fill_db(target, &after)) return voice_error("The track database is not readable.");
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    flat_add_track_name(doc, root, track);
    add_db_json(doc, root, "database", &after);
    return finish_json(doc);
}

static int flat_read_inherited(int track_index, int group_index) {
    if (!flat_inherit_ready()) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count) || track_index < 1 || track_index > track_count) return -1;
    uint8_t* ref = flat_group_ref((uint8_t*)tracks[track_index - 1], group_index);
    return ref ? (ref[FLAT_REF_INHERITED] != 0) : -1;
}

#define DEFERRED_MAX 65536

static const char* flat_edit_problem(void) {
    if (!flat_groups_ready()) return FLAT_GROUP_BYTES;
    if (!flat_inherit_ready()) return FLAT_EDIT_BYTES;
    return NULL;
}

static SvVoiceResult flat_apply_deferred(const char* lines) {
    const char* problem = flat_edit_problem();
    if (problem) return voice_error(problem);
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return voice_error("No open Synthesizer V project is available.");

    typedef struct { uint8_t* track; uint8_t* ref; bool inherited; } Request;
    size_t capacity = 1;
    for (const char* p = lines; *p; p++) capacity += *p == '\n';
    if (capacity > DEFERRED_MAX) return voice_error("Too many SVMCP.setVocalModeInherited requests in one script.");
    Request* requests = calloc(capacity, sizeof(Request));
    if (!requests) return voice_error("Out of memory while applying vocal-mode inheritance.");

    size_t count = 0;
    char message[160];
    for (const char* p = lines; *p; ) {
        int track_index = 0, group_index = 0, inherited = -1, used = 0;
        if (sscanf(p, "%d %d %d%n", &track_index, &group_index, &inherited, &used) != 3
            || (inherited != 0 && inherited != 1)) {
            free(requests);
            return voice_error("Internal error: malformed SVMCP.setVocalModeInherited request list.");
        }
        p += used;
        while (*p == '\n' || *p == '\r' || *p == ' ') p++;
        if (track_index < 1 || track_index > track_count) {
            free(requests);
            snprintf(message, sizeof(message), "SVMCP.setVocalModeInherited: track %d no longer exists.", track_index);
            return voice_error(message);
        }
        uint8_t* track = (uint8_t*)tracks[track_index - 1];
        uint8_t* ref = flat_group_ref(track, group_index);
        if (!ref) {
            free(requests);
            snprintf(message, sizeof(message),
                     "SVMCP.setVocalModeInherited: group %d of track %d does not match the verified layout.",
                     group_index, track_index);
            return voice_error(message);
        }
        if (count < capacity) requests[count++] = (Request){ track, ref, inherited != 0 };
    }

    int changed = 0;
    for (size_t i = 0; i < count; i++) {
        Request* r = &requests[i];
        if ((r->ref[FLAT_REF_INHERITED] != 0) == r->inherited) continue;
        int group_index = flat_find_group_index(r->track, r->ref);
        if (!group_index || !flat_edit_idle(r->track, r->ref)) {
            free(requests);
            snprintf(message, sizeof(message),
                     "SVMCP.setVocalModeInherited: %d of %d changes were applied before a group edit got in the way.",
                     changed, (int)count);
            return voice_error(message);
        }
        flat_write_inherited(r->track, r->ref, group_index, r->inherited, false);
        changed++;
    }
    free(requests);
    snprintf(message, sizeof(message), "{\"requested\":%d,\"changed\":%d}", (int)count, changed);
    SvVoiceResult result = { _strdup(message), true };
    return result;
}

static SvVoiceResult flat_vocal_mode(int track_index, int group_index, int inherited) {
    const char* problem = flat_edit_problem();
    if (problem) return voice_error(problem);
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return voice_error("No open Synthesizer V project is available.");
    if (track_index < 1 || track_index > track_count) return voice_error("trackIndex is out of range (1-based).");
    uint8_t* track = (uint8_t*)tracks[track_index - 1];
    if (!track || !sv_host_readable(track, FLAT_TRACK_EDIT_DEPTH + sizeof(int32_t))) {
        return voice_error("The track object is not readable.");
    }

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    flat_add_track_name(doc, root, track);

    if (group_index == 0) {
        int32_t extra = flat_extra_count(track);
        if (extra < 0 || extra > 65535) {
            yyjson_mut_doc_free(doc);
            return voice_error("The track group list is not readable.");
        }
        yyjson_mut_val* groups = yyjson_mut_obj_add_arr(doc, root, "groups");
        for (int g = 1; g <= extra + 1; g++) {
            uint8_t* ref = flat_group_ref(track, g);
            if (!ref) {
                yyjson_mut_doc_free(doc);
                return voice_error("A group reference does not match the verified 1.11.0b1 layout.");
            }
            yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, groups);
            yyjson_mut_obj_add_int(doc, item, "groupIndex", g);
            yyjson_mut_obj_add_bool(doc, item, "isMain", ref[FLAT_REF_IS_MAIN] != 0);
            yyjson_mut_obj_add_bool(doc, item, "vocalModeInherited", ref[FLAT_REF_INHERITED] != 0);
        }
        return finish_json(doc);
    }

    uint8_t* ref = flat_group_ref(track, group_index);
    if (!ref) {
        yyjson_mut_doc_free(doc);
        return voice_error("groupIndex is out of range (1-based; 1 is the track main group) or the reference does not match the verified layout.");
    }
    bool before = ref[FLAT_REF_INHERITED] != 0;
    bool changed = false;
    if (inherited >= 0 && (inherited != 0) != before) {
        if (!flat_edit_idle(track, ref)) {
            yyjson_mut_doc_free(doc);
            return voice_error("The track has a group edit in progress; retry after the current edit finishes.");
        }
        flat_write_inherited(track, ref, group_index, inherited != 0, true);
        changed = true;
    }
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    yyjson_mut_obj_add_bool(doc, root, "isMain", ref[FLAT_REF_IS_MAIN] != 0);
    yyjson_mut_obj_add_bool(doc, root, "vocalModeInherited", ref[FLAT_REF_INHERITED] != 0);
    yyjson_mut_obj_add_bool(doc, root, "changed", changed);
    return finish_json(doc);
}

static char* flat_inheritance_snapshot(void) {
    if (!flat_inherit_ready()) return NULL;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count)) return NULL;
    size_t capacity = 256, length = 0;
    char* text = malloc(capacity);
    if (!text) return NULL;
    text[0] = '\0';
    for (int32_t t = 0; t < track_count; t++) {
        uint8_t* track = (uint8_t*)tracks[t];
        if (!track || !sv_host_readable(track, FLAT_TRACK_EDIT_DEPTH + sizeof(int32_t))) continue;
        int32_t extra = flat_extra_count(track);
        if (extra < 0 || extra > 65535) continue;
        for (int g = 1; g <= extra + 1; g++) {
            uint8_t* ref = flat_group_ref(track, g);
            if (!ref) continue;
            if (capacity - length < 32) {
                char* grown = realloc(text, capacity * 2);
                if (!grown) { free(text); return NULL; }
                text = grown;
                capacity *= 2;
            }
            length += (size_t)snprintf(text + length, capacity - length, "%d %d %d\n", (int)t + 1, g,
                                       ref[FLAT_REF_INHERITED] != 0);
        }
    }
    return text;
}

static int flat_group_has_singer(int track_index, int group_index) {
    if (!flat_groups_ready()) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count) || track_index < 1 || track_index > track_count) return -1;
    uint8_t* ref = flat_group_ref((uint8_t*)tracks[track_index - 1], group_index);
    HostDbInfo db;
    if (!ref || !flat_fill_db(ref, &db) || !db.name || !sv_host_readable(db.name, 1)) return -1;
    return db.name[0] != '\0';
}

static bool flat_mode_map_ready(void) {
    if (!flat_groups_ready()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_VOICE, BYTES_FLAT_VOICE, sizeof(BYTES_FLAT_VOICE))
            && sv_flat_bytes(FLAT_RVA_MODE_MAP_WALK, BYTES_FLAT_MODE_MAP_WALK, sizeof(BYTES_FLAT_MODE_MAP_WALK))
            && sv_flat_bytes(FLAT_RVA_MODE_NAME, BYTES_FLAT_MODE_NAME, sizeof(BYTES_FLAT_MODE_NAME))
            && sv_flat_bytes(FLAT_RVA_MODE_VAL, BYTES_FLAT_MODE_VAL, sizeof(BYTES_FLAT_MODE_VAL))
            ? 1 : -1;
    }
    return ready > 0;
}

int sv_voice_read_vocal_modes(int track_index, int group_index, SvVocalModeEntry* out, int cap) {
    if (sv_host_verify() || !flat_mode_map_ready() || !out || cap <= 0) return -1;
    void** tracks = NULL;
    int32_t track_count = 0;
    if (!sv_flat_tracks(&tracks, &track_count) || track_index < 1 || track_index > track_count) return -1;
    uint8_t* ref = flat_group_ref((uint8_t*)tracks[track_index - 1], group_index);
    if (!ref || !sv_host_readable(ref + FLAT_REF_VOICE + FLAT_VOICE_MODES_HEAD, sizeof(void*))) return -1;
    const uint8_t* head = *(const uint8_t* const*)(ref + FLAT_REF_VOICE + FLAT_VOICE_MODES_HEAD);
    if (!head || !sv_host_readable(head, sizeof(void*))) return 0;
    const uint8_t* node = *(const uint8_t* const*)head;
    int count = 0;
    for (int steps = 0; node && node != head && steps < 64; steps++) {
        if (!sv_host_readable(node, 0x1c)) return -1;
        const char* name_ptr = *(const char* const*)(node + 0x10);
        float strength = 0.0f;
        memcpy(&strength, node + 0x18, sizeof(strength));
        if (count < cap && name_ptr && sv_flat_copy_text(name_ptr, out[count].name, sizeof(out[count].name))
            && out[count].name[0] && isfinite(strength)) {
            out[count].strength = strength;
            count++;
        }
        node = *(const uint8_t* const*)node;
    }
    return node == head ? count : -1;
}

SvVoiceResult sv_voice_list_singers(void) {
    const char* problem = sv_host_verify();
    if (problem) return voice_error(problem);
    return flat_list_singers();
}

SvVoiceResult sv_voice_set_singer(int track_index, int group_index, const char* singer_name,
                                  bool has_language_override, const char* language_override) {
    const char* problem = sv_host_verify();
    if (problem) return voice_error(problem);
    return flat_set_singer(track_index, group_index, singer_name, has_language_override, language_override);
}

SvVoiceResult sv_voice_apply_deferred_inheritance(const char* lines) {
    const char* problem = sv_host_verify();
    if (problem) return voice_error(problem);
    return flat_apply_deferred(lines);
}

int sv_voice_read_inherited(int track_index, int group_index) {
    if (sv_host_verify()) return -1;
    return flat_read_inherited(track_index, group_index);
}

char* sv_voice_inheritance_snapshot(void) {
    if (sv_host_verify()) return NULL;
    return flat_inheritance_snapshot();
}

int sv_voice_group_has_singer(int track_index, int group_index) {
    if (sv_host_verify()) return -1;
    return flat_group_has_singer(track_index, group_index);
}

SvVoiceResult sv_voice_vocal_mode_inheritance(int track_index, int group_index, int inherited) {
    const char* problem = sv_host_verify();
    if (problem) return voice_error(problem);
    return flat_vocal_mode(track_index, group_index, inherited);
}

static bool plausible_seconds(double value) { return value == value && value > -1e6 && value < 1e6; }

/* Microsecond precision: the host's sums of float durations otherwise print as 6.000000000000001. */
static double round_us(double seconds) { return floor(seconds * 1e6 + 0.5) / 1e6; }

#define TIMING_NOTE_LIMIT (1 << 20)

/* ---- 1.11.0b1 phoneme timing: note weights on the note itself ---- */

static const char FLAT_TIMING_BYTES[] =
    "Host code at a 1.11.0b1 phoneme-timing location does not match the verified bytes.";
static const char FLAT_TIMING_LAYOUT[] =
    "A note does not have the verified 1.11.0b1 phoneme-timing layout.";

typedef double (*FlatBlickSecondsFn)(void* axis, int64_t blick);

static bool flat_timing_ready(void) {
    if (!flat_groups_ready()) return false;
    static int ready;
    if (!ready) {
        ready = sv_flat_bytes(FLAT_RVA_NOTE_GROUP, BYTES_FLAT_NOTE_GROUP, sizeof(BYTES_FLAT_NOTE_GROUP))
            && sv_flat_bytes(FLAT_RVA_NOTE_COUNT, BYTES_FLAT_NOTE_COUNT, sizeof(BYTES_FLAT_NOTE_COUNT))
            && sv_flat_bytes(FLAT_RVA_NOTE_DATA, BYTES_FLAT_NOTE_DATA, sizeof(BYTES_FLAT_NOTE_DATA))
            && sv_flat_bytes(FLAT_RVA_NOTE_INDEX, BYTES_FLAT_NOTE_INDEX, sizeof(BYTES_FLAT_NOTE_INDEX))
            && sv_flat_bytes(FLAT_RVA_BLICK_OFF, BYTES_FLAT_BLICK_OFF, sizeof(BYTES_FLAT_BLICK_OFF))
            && sv_flat_bytes(FLAT_RVA_PHONEMES, BYTES_FLAT_PHONEMES, sizeof(BYTES_FLAT_PHONEMES))
            && sv_flat_bytes(FLAT_RVA_ONSET, BYTES_FLAT_ONSET, sizeof(BYTES_FLAT_ONSET))
            && sv_flat_bytes(FLAT_RVA_DURATION, BYTES_FLAT_DURATION, sizeof(BYTES_FLAT_DURATION))
            && sv_flat_bytes(FLAT_RVA_ATTR, BYTES_FLAT_ATTR, sizeof(BYTES_FLAT_ATTR))
            && sv_flat_bytes(FLAT_RVA_SYSATTR, BYTES_FLAT_SYSATTR, sizeof(BYTES_FLAT_SYSATTR))
            && sv_flat_bytes(FLAT_RVA_DUR_COUNT, BYTES_FLAT_DUR_COUNT, sizeof(BYTES_FLAT_DUR_COUNT))
            && sv_flat_bytes(FLAT_RVA_DUR_CAP, BYTES_FLAT_DUR_CAP, sizeof(BYTES_FLAT_DUR_CAP))
            && sv_flat_bytes(FLAT_RVA_DUR_DATA, BYTES_FLAT_DUR_DATA, sizeof(BYTES_FLAT_DUR_DATA))
            && sv_flat_bytes(FLAT_RVA_TIME_VT, BYTES_FLAT_TIME_VT, sizeof(BYTES_FLAT_TIME_VT))
            && sv_flat_bytes(FLAT_RVA_TIME_SLOTS, BYTES_FLAT_TIME_SLOTS, sizeof(BYTES_FLAT_TIME_SLOTS))
            && sv_flat_bytes(FLAT_RVA_TIME_ONSET, BYTES_FLAT_TIME_ONSET, sizeof(BYTES_FLAT_TIME_ONSET))
            && sv_flat_bytes(FLAT_RVA_TIME_DUR, BYTES_FLAT_TIME_DUR, sizeof(BYTES_FLAT_TIME_DUR))
            && sv_flat_bytes(FLAT_RVA_TIME_AXIS, BYTES_FLAT_TIME_AXIS, sizeof(BYTES_FLAT_TIME_AXIS))
            && sv_flat_bytes(FLAT_RVA_SECONDS, BYTES_FLAT_SECONDS, sizeof(BYTES_FLAT_SECONDS))
            && sv_flat_bytes(FLAT_RVA_PHONEME_SITE, BYTES_FLAT_PHONEME_SITE, sizeof(BYTES_FLAT_PHONEME_SITE))
            && sv_flat_bytes(FLAT_RVA_GROUP_RESULT, BYTES_FLAT_GROUP_RESULT, sizeof(BYTES_FLAT_GROUP_RESULT))
            && sv_flat_bytes(FLAT_RVA_NOTE_RESULT_READ, BYTES_FLAT_NOTE_RESULT_READ, sizeof(BYTES_FLAT_NOTE_RESULT_READ))
            ? 1 : -1;
    }
    return ready > 0;
}

static bool flat_copy_exact(const char* src, char* dst, size_t cap) {
    if (!src || cap < 2) return false;
    for (size_t i = 0; i + 1 < cap; i++) {
        if (!sv_host_readable(src + i, 1)) return false;
        dst[i] = src[i];
        if (!src[i]) return true;
    }
    return false;
}

static bool flat_add_blick(int64_t origin, int64_t delta, int64_t* out) {
    if ((delta > 0 && origin > INT64_MAX - delta) || (delta < 0 && origin < INT64_MIN - delta)) return false;
    *out = origin + delta;
    return true;
}

static bool flat_blick_from_double(double value, int64_t* out) {
    if (!(value >= (double)INT64_MIN && value <= (double)INT64_MAX)) return false;
    *out = (int64_t)llround(value);
    return true;
}

/* The time object is embedded at note+0x30, so its getter offsets land on the note. */
static bool flat_note_span(const uint8_t* note, int64_t* onset, int64_t* duration) {
    if (!sv_host_readable(note, FLAT_NOTE_BYTES)) return false;
    int alternate = note[0x228] != 0;
    int64_t start, length;
    memcpy(&start, note + (alternate ? 0x230 : 0x60), sizeof(start));
    memcpy(&length, note + (alternate ? 0x238 : 0x68), sizeof(length));
    if (length < 0 || (length > 0 && start > INT64_MAX - length)) return false;
    *onset = start;
    *duration = length;
    return true;
}

/* attributes.dur, or systemAttributes.dur when the user array is empty. count 0 is empty, not an error. */
static bool flat_weight_view(const uint8_t* attr, const float** data, int32_t* count) {
    int32_t capacity = 0, n = 0;
    memcpy(&capacity, attr + 0x48, sizeof(capacity));
    memcpy(&n, attr + 0x4C, sizeof(n));
    if (n == 0) {
        *data = NULL;
        *count = 0;
        return true;
    }
    if (n < 0 || n > 256 || capacity < n) return false;
    const float* pointer = NULL;
    memcpy(&pointer, attr + 0x40, sizeof(pointer));
    if (!pointer || !sv_host_readable(pointer, (size_t)n * sizeof(float))) return false;
    *data = pointer;
    *count = n;
    return true;
}

static int flat_split_phonemes(char* text, const char** out, int cap) {
    int n = 0;
    for (char* p = text; *p;) {
        while (*p == ' ') p++;
        if (!*p) break;
        if (n >= cap) return -1;
        out[n++] = p;
        while (*p && *p != ' ') p++;
        if (*p) *p++ = '\0';
    }
    return n;
}

static bool flat_project_seconds(void* axis, int64_t blick, double* out) {
    double seconds = ((FlatBlickSecondsFn)(sv_host_base() + FLAT_RVA_SECONDS))(axis, blick);
    if (!plausible_seconds(seconds)) return false;
    *out = seconds;
    return true;
}

typedef const uint8_t* (*FlatGroupResultFn)(void* table, const void* ref);

static const char* flat_add_phonemes(yyjson_mut_doc* doc, yyjson_mut_val* note_obj, const uint8_t* note,
                                     const uint8_t* const* res_notes, int32_t res_count, int32_t note_index,
                                     void* axis, int64_t offset, int64_t onset, int64_t duration, int* pending) {
    const float* user = NULL;
    const float* system = NULL;
    int32_t user_count = 0, system_count = 0;
    if (!flat_weight_view(note + FLAT_ATTR_USER, &user, &user_count)
        || !flat_weight_view(note + FLAT_ATTR_SYSTEM, &system, &system_count)) {
        return FLAT_TIMING_LAYOUT;
    }

    char text[8192];
    const char* raw = NULL;
    memcpy(&raw, note + 0x40, sizeof(raw));
    if (!flat_copy_exact(raw, text, sizeof(text))) return FLAT_TIMING_LAYOUT;
    if (text[0] == '\0') {
        /* Fall back to the host's G2P synthesis result (same table SV:getPhonemesForGroup reads). */
        if (!res_notes || note_index >= res_count || !res_notes[note_index]
            || !sv_host_readable(res_notes[note_index], 0x49)
            || res_notes[note_index][0x48] != 0) {
            yyjson_mut_obj_add_null(doc, note_obj, "phonemes");
            (*pending)++;
            return NULL;
        }
        const char* g2p = *(const char* const*)(res_notes[note_index] + 0x20);
        if (!flat_copy_exact(g2p, text, sizeof(text))) {
            yyjson_mut_obj_add_null(doc, note_obj, "phonemes");
            (*pending)++;
            return NULL;
        }
    }
    const char* symbols[256];
    int symbol_count = flat_split_phonemes(text, symbols, 256);
    if (symbol_count < 0) return FLAT_TIMING_LAYOUT;

    if (symbol_count == 0) {
        if (system_count == 0 && user_count == 0) {
            yyjson_mut_obj_add_arr(doc, note_obj, "phonemes");
        } else {
            yyjson_mut_obj_add_null(doc, note_obj, "phonemes");
            (*pending)++;
        }
        return NULL;
    }

    float stored[256];
    double sum = 0.0;
    if (system_count == symbol_count && user_count <= symbol_count) {
        for (int i = 0; i < symbol_count; i++) {
            float base_w = 0.0f, mul_w = 1.0f;
            memcpy(&base_w, (const char*)system + (size_t)i * sizeof(float), sizeof(float));
            if (i < user_count) memcpy(&mul_w, (const char*)user + (size_t)i * sizeof(float), sizeof(float));
            if (!(base_w >= 0.0f && base_w < 1.0e6f) || !(mul_w >= 0.0f && mul_w < 1.0e6f)) {
                return FLAT_TIMING_LAYOUT;
            }
            stored[i] = base_w * mul_w;
            sum += stored[i];
        }
    } else if (system_count == 0 && user_count == symbol_count) {
        for (int i = 0; i < symbol_count; i++) {
            memcpy(&stored[i], (const char*)user + (size_t)i * sizeof(float), sizeof(float));
            if (!(stored[i] >= 0.0f && stored[i] < 1.0e6f)) return FLAT_TIMING_LAYOUT;
            sum += stored[i];
        }
    } else {
        yyjson_mut_obj_add_null(doc, note_obj, "phonemes");
        (*pending)++;
        return NULL;
    }
    if (!(sum > 0.0)) {
        yyjson_mut_obj_add_null(doc, note_obj, "phonemes");
        (*pending)++;
        return NULL;
    }

    yyjson_mut_val* phonemes = yyjson_mut_obj_add_arr(doc, note_obj, "phonemes");
    double cursor = (double)onset;
    double note_end = (double)onset + (double)duration;
    for (int i = 0; i < symbol_count; i++) {
        double next = (i + 1 == symbol_count) ? note_end : cursor + (double)duration * ((double)stored[i] / sum);
        int64_t local_start = 0, local_end = 0, project_start = 0, project_end = 0;
        double start_sec = 0.0, end_sec = 0.0;
        if (!flat_blick_from_double(cursor, &local_start) || !flat_blick_from_double(next, &local_end)
            || !flat_add_blick(offset, local_start, &project_start)
            || !flat_add_blick(offset, local_end, &project_end)
            || !flat_project_seconds(axis, project_start, &start_sec)
            || !flat_project_seconds(axis, project_end, &end_sec)
            || end_sec < start_sec) {
            return FLAT_TIMING_LAYOUT;
        }
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, phonemes);
        yyjson_mut_obj_add_strcpy(doc, item, "symbol", symbols[i]);
        yyjson_mut_obj_add_real(doc, item, "start", round_us(start_sec));
        yyjson_mut_obj_add_real(doc, item, "end", round_us(end_sec));
        cursor = next;
    }
    return NULL;
}

static const char* flat_add_group_timing(yyjson_mut_doc* doc, yyjson_mut_val* root, uint8_t* doc_obj,
                                         const uint8_t* ref, void* axis, int track_index, int group_index,
                                         int* remaining) {
    yyjson_mut_obj_add_int(doc, root, "trackIndex", track_index);
    yyjson_mut_obj_add_int(doc, root, "groupIndex", group_index);
    yyjson_mut_val* notes = yyjson_mut_obj_add_arr(doc, root, "notes");
    const uint8_t* container = NULL;
    memcpy(&container, ref + 0x2A0, sizeof(container));
    int pending = 0;
    if (!container) {
        yyjson_mut_obj_add_bool(doc, root, "computed", false);
        yyjson_mut_obj_add_int(doc, root, "pending", 0);
        return NULL;
    }
    if (!sv_host_readable(container, 0x90)) return "The group's notes are not readable.";
    int32_t count = 0;
    memcpy(&count, container + 0x8C, sizeof(count));
    if (count < 0) return FLAT_TIMING_LAYOUT;
    if (count > *remaining) return "Too many notes in this batch. Request fewer groups.";
    *remaining -= count;
    const uint8_t* const* data = NULL;
    if (count > 0) {
        memcpy(&data, container + 0x80, sizeof(data));
        if (!data || !sv_host_readable(data, (size_t)count * sizeof(void*))) return "The group's notes are not readable.";
    }
    const uint8_t* const* res_notes = NULL;
    int32_t res_count = 0;
    if (doc_obj && sv_host_readable(doc_obj + FLAT_DOC_SYNTH_RESULTS, sizeof(void*))) {
        const uint8_t* group_res = ((FlatGroupResultFn)(sv_host_base() + FLAT_RVA_GROUP_RESULT))(
            doc_obj + FLAT_DOC_SYNTH_RESULTS, ref);
        if (group_res && sv_host_readable(group_res, 0x28)) {
            int32_t rc = *(const int32_t*)(group_res + 0x24);
            const uint8_t* const* rn = *(const uint8_t* const* const*)(group_res + 0x18);
            if (rc > 0 && rc <= TIMING_NOTE_LIMIT && rn && sv_host_readable(rn, (size_t)rc * sizeof(void*))) {
                res_notes = rn;
                res_count = rc;
            }
        }
    }
    int64_t offset = 0;
    memcpy(&offset, ref + 0x48, sizeof(offset));
    for (int32_t i = 0; i < count; i++) {
        const uint8_t* note = data[i];
        int64_t onset = 0, duration = 0, project_start = 0, project_end = 0;
        double start_sec = 0.0, end_sec = 0.0;
        if (!note || !flat_note_span(note, &onset, &duration)
            || !flat_add_blick(offset, onset, &project_start)
            || !flat_add_blick(project_start, duration, &project_end)
            || !flat_project_seconds(axis, project_start, &start_sec)
            || !flat_project_seconds(axis, project_end, &end_sec)
            || end_sec < start_sec) {
            return FLAT_TIMING_LAYOUT;
        }
        yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, notes);
        yyjson_mut_obj_add_int(doc, item, "onset", onset);
        yyjson_mut_obj_add_int(doc, item, "duration", duration);
        yyjson_mut_obj_add_real(doc, item, "start", round_us(start_sec));
        yyjson_mut_obj_add_real(doc, item, "end", round_us(end_sec));
        const char* problem = flat_add_phonemes(doc, item, note, res_notes, res_count, i,
                                                axis, offset, onset, duration, &pending);
        if (problem) return problem;
    }
    yyjson_mut_obj_add_bool(doc, root, "computed", true);
    yyjson_mut_obj_add_int(doc, root, "pending", pending);
    return NULL;
}

static SvVoiceResult flat_phoneme_timing(const SvTimingTarget* targets, int count, bool batch) {
    if (!flat_timing_ready()) return voice_error(FLAT_TIMING_BYTES);
    void** tracks = NULL;
    int32_t track_count = 0;
    uint8_t* doc_obj = (uint8_t*)sv_flat_document();
    uint8_t* project = sv_flat_project();
    if (!flat_groups_ready() || !sv_flat_tracks(&tracks, &track_count) || !project
        || !sv_host_readable(project, 0x90)) {
        return voice_error("No open Synthesizer V project is available.");
    }
    void* axis = project + 0x40;

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_val* groups = batch ? yyjson_mut_obj_add_arr(doc, root, "groups") : NULL;
    int remaining = TIMING_NOTE_LIMIT;
    const char* problem = NULL;
    for (int i = 0; i < count; ++i) {
        int track = targets[i].track_index, group = targets[i].group_index;
        if (track < 1 || track > track_count) {
            problem = "trackIndex is out of range (1-based).";
        } else {
            uint8_t* ref = flat_group_ref((uint8_t*)tracks[track - 1], group);
            if (!ref) {
                problem = "groupIndex is out of range (1-based; 1 is the track main group) or the reference layout is unknown.";
            } else {
                yyjson_mut_val* item = batch ? yyjson_mut_arr_add_obj(doc, groups) : root;
                problem = flat_add_group_timing(doc, item, doc_obj, ref, axis, track, group, &remaining);
            }
        }
        if (problem) {
            yyjson_mut_doc_free(doc);
            if (!batch) return voice_error(problem);
            char message[320];
            snprintf(message, sizeof(message), "groups entry %d (track %d, group %d): %s", i + 1, track, group, problem);
            return voice_error(message);
        }
    }
    return finish_json(doc);
}

SvVoiceResult sv_voice_phoneme_timing(const SvTimingTarget* targets, int count, bool batch) {
    const char* problem = sv_host_verify();
    if (problem) return voice_error(problem);
    return flat_phoneme_timing(targets, count, batch);
}
