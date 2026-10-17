#ifndef SV_LAYOUT_H
#define SV_LAYOUT_H
/* ============================================================================
 * Layer 0 - Verified memory layout truth (single source of offsets/VAs).
 * Base 0x140000000, non-ASLR. Evidence: docs/ARTIFACT_VERIFICATION.md
 * ============================================================================ */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <windows.h>
/* ============================================================================
 * Virtual Address Constants (Fixed Base 0x140000000, Non-ASLR)
 * ============================================================================ */
#define SV_HOST_IMAGE_BASE              0x140000000ULL /* fixed, non-ASLR (moved from sv_sdk.h: RE constant) */
#define SV_VA_NOTE_GET_PITCH            0x140bbee50ULL
#define SV_VA_NOTE_SET_PITCH            0x140bbc310ULL
#define SV_VA_NOTE_GET_ONSET            0x140bbe9f0ULL
#define SV_VA_NOTE_SET_ONSET            0x140bbce80ULL
#define SV_VA_NOTE_GET_DURATION         0x140bbe590ULL
#define SV_VA_NOTE_SET_DURATION         0x140bbcad0ULL
#define SV_VA_NOTE_GET_LYRICS           0x140bbfbd0ULL
#define SV_VA_NOTE_SET_LYRICS           0x140bbdff0ULL
#define SV_VA_NOTE_GET_PHONEMES         0x140bbf990ULL
#define SV_VA_NOTE_SET_PHONEMES         0x140bbd1b0ULL
#define SV_VA_NOTE_GET_ATTRIBUTES       0x140bbe350ULL
#define SV_VA_NOTE_SET_ATTRIBUTES       0x140bba3b0ULL

#define SV_VA_GROUP_GET_NAME            0x140bb26b0ULL
#define SV_VA_GROUP_SET_NAME            0x140bb1230ULL
#define SV_VA_GROUP_GET_NUM_NOTES       0x140bb1f80ULL
#define SV_VA_GROUP_GET_NOTE            0x140bb21b0ULL
#define SV_VA_GROUP_ADD_NOTE            0x140bb0ce0ULL
#define SV_VA_GROUP_REMOVE_NOTE         0x140bb0a40ULL
#define SV_VA_GROUP_SET_SCALE           0x140bb1460ULL
#define SV_VA_GROUP_GET_SCALE           0x140bb1a60ULL

#define SV_VA_TRACK_GET_NAME            0x140baa490ULL
#define SV_VA_TRACK_SET_NAME            0x140ba96f0ULL
#define SV_VA_TRACK_GET_NUM_GROUPS      0x140ba9b50ULL
#define SV_VA_TRACK_IS_BOUNCED          0x140ba9d80ULL
#define SV_VA_TRACK_SET_BOUNCED         0x140ba9210ULL

#define SV_VA_AUTO_GET_POINTS           0x140bb8110ULL
#define SV_VA_AUTO_ADD                  0x140bb7730ULL
#define SV_VA_AUTO_REMOVE               0x140bb7470ULL
#define SV_VA_AUTO_GET                  0x140bb89a0ULL
#define SV_VA_AUTO_CLONE                0x140bb9940ULL
#define SV_VA_AUTO_GET_TYPE             0x140bb9700ULL

#define SV_VA_PROJECT_GET_FILE_NAME     0x140ba0a80ULL
#define SV_VA_PROJECT_GET_DURATION      0x140ba0850ULL
#define SV_VA_PROJECT_GET_TIME_AXIS     0x140ba0cd0ULL
#define SV_VA_PROJECT_GET_TRACK         0x140ba0590ULL
#define SV_VA_PROJECT_ADD_TRACK         0x140b9f300ULL
#define SV_VA_PROJECT_REMOVE_TRACK      0x140b9f060ULL
#define SV_VA_PROJECT_NEW_UNDO_RECORD   0x140ba1370ULL
#define SV_VA_PROJECT_SET_CURRENT_TRACK 0x140a853b0ULL

#define SV_VA_EDITOR_SET_CURRENT_TRACK  0x140b964f0ULL
#define SV_VA_EDITOR_SET_CURRENT_GROUP  0x140b96010ULL
#define SV_VA_EDITOR_GET_CURRENT_TRACK  0x140b96e70ULL
#define SV_VA_EDITOR_GET_CURRENT_GROUP  0x140b96c20ULL
#define SV_VA_EDITOR_FOCUS_GROUP        0x140aa30d0ULL

#define SV_VA_MIXER_GET_GAIN_DB         0x140ba7bb0ULL
#define SV_VA_MIXER_SET_GAIN_DB         0x140ba7080ULL
#define SV_VA_MIXER_GET_PAN             0x140ba7980ULL
#define SV_VA_MIXER_SET_PAN             0x140ba6e10ULL
#define SV_VA_MIXER_GET_FX_PARAMS       0x140ba7750ULL
#define SV_VA_MIXER_SET_FX_PARAMS       0x140ba42a0ULL

#define SV_VA_PLAYBACK_PLAY             0x140b94d60ULL
#define SV_VA_PLAYBACK_PAUSE            0x140b94b30ULL
#define SV_VA_PLAYBACK_SEEK             0x140b94f90ULL
#define SV_VA_PLAYBACK_GET_STATUS       0x140b95260ULL
#define SV_VA_PLAYBACK_GET_PLAYHEAD     0x140b954d0ULL

#define SV_VA_PITCH_TO_FREQ             0x140b892d0ULL

/* Native C++ cores (unwrapped from Lua thunks 2026-10-16; trailing arg = undo flag,
 * host passes 1 -> Ctrl+Z parity. See docs/ARTIFACT_VERIFICATION.md section 12) */
#define SV_VA_NG_REMOVE_NOTE_NATIVE    0x140c12660ULL  /* (group, idx, undo) */
#define SV_VA_PROJ_REMOVE_TRACK_NATIVE 0x140bef3e0ULL  /* (project, trackIdx, undo) */
#define SV_VA_AUTO_ADD_NATIVE          0x140be40c0ULL  /* (auto, blick, float value, undo) */
#define SV_VA_TA_REMOVE_TEMPO_NATIVE   0x140c07380ULL  /* (timeaxis, blick, undo) */
#define SV_VA_TA_ADD_TEMPO_NATIVE      0x140c07610ULL  /* (timeaxis, &{blick,bpm}, undo) */
#define SV_VA_TIMEAXIS_ADD_TEMPO        0x140ba22d0ULL
#define SV_VA_TIMEAXIS_REMOVE_TEMPO     0x140ba2080ULL
#define SV_VA_DATABASE_MANAGER          0x1418ad770ULL

/* Verified Host Field Offsets & Real C++ Function VAs */
#define SV_TRACK_FIELD_REF_ARRAY        0x608
#define SV_TRACK_FIELD_REF_COUNT        0x614
#define SV_TRACK_FIELD_MAIN_REF         0x3F0
/* Official per-ref undo bracket (verified static+runtime 2026-10-17):
 * prepare 0x140C10350(track, idx) snapshots the ref onto its ref+0x210 undo
 * chain (idx 0 = inline mainRef at track+0x3F0); commit 0x140C0F780(track, idx,
 * -1, 1) finalizes. This is the bracket the official UI voice panel uses. */
#define SV_VA_TRACK_PREPARE_REF_UNDO    0x140C10350ULL
#define SV_VA_TRACK_COMMIT_REF_UNDO     0x140C0F780ULL
/* Acoustic block offsets in a group ref, from the official setVoice thunk
 * (0x140bab510): paramLoudness/Tension/Breathiness/Gender/ToneShift floats,
 * consonantStrength float, singers int, spacing float. NaN = host default. */
#define SV_REF_VOICE_LOUDNESS           0xF0
#define SV_REF_VOICE_TENSION            0xF4
#define SV_REF_VOICE_BREATHINESS        0xF8
#define SV_REF_VOICE_GENDER             0xFC
#define SV_REF_VOICE_TONE_SHIFT         0x100
#define SV_REF_VOICE_CONSONANT          0x10C
#define SV_REF_VOICE_SINGERS            0x170
#define SV_REF_VOICE_SPACING            0x18C
#define SV_REF_FIELD_GROUP              0x200
/* Reference offset ABI: host thunks 140BAD450 / 140BAD150 and their getters. */
#define SV_REF_FIELD_TIME_OFFSET        0x58
#define SV_REF_FIELD_PITCH_OFFSET       0x60
#define SV_TRACK_FIELD_UNFINISHED_EDITS 0x618
#define SV_VA_DYNAMIC_CAST              0x140A0B4F0ULL
#define SV_TD_NESTED_OBJECT             0x1418AE200ULL
#define SV_TD_GROUP_REF                 0x1418AE180ULL
#define SV_TD_PARENT_OBJECT             0x1418AE1D8ULL
#define SV_TD_TRACK                     0x1418AF0D8ULL
#define SV_TD_NOTE                      0x1418B0878ULL
#define SV_TD_NOTE_GROUP                0x1418AFDF0ULL
#define SV_TD_MIXER                     0x1418B6660ULL
/* Minimum readable spans used by the SDK; not allocation-size assertions. */
#define SV_NOTE_ACCESS_BYTES            0x138
#define SV_REF_ACCESS_BYTES             0x218
#define SV_TRACK_ACCESS_BYTES           0x61C
#define SV_GROUP_ACCESS_BYTES           0x2C4
#define SV_PROJECT_ACCESS_BYTES         0x180
#define SV_MIXER_ACCESS_BYTES           0xD0
#define SV_TRACK_FIELD_MIXER            0x50
#define SV_TRACK_FIELD_BOUNCED          0x48
#define SV_MIXER_FIELD_MUTED            0x48
#define SV_MIXER_FIELD_SOLO             0x49
#define SV_MIXER_FIELD_GAIN             0x38
#define SV_MIXER_FIELD_PAN              0x40
#define SV_NOTE_FIELD_LYRICS            0x48
#define SV_NOTE_FIELD_PHONEMES          0x50
#define SV_GROUP_FIELD_UNFINISHED_EDITS  0x2C0
#define SV_GROUP_FIELD_NOTE_ARRAY       0x88
#define SV_GROUP_FIELD_NOTE_COUNT       0x94
#define SV_DOC_FIELD_PROJECT            0x2718
#define SV_DOC_FIELD_PLAYBACK           0xE8
#define SV_WIN_FIELD_MAIN_EDITOR        0x168
#define SV_VA_GET_ACTIVE_WINDOW         0x140ac65c0ULL
#define SV_VA_PLAYBACK_PLAY_NATIVE      0x140ab6d20ULL
#define SV_VA_PLAYBACK_HEAD_NATIVE      0x140ab7910ULL
#define SV_VA_NOTE_MARK_DIRTY           0x140beab20ULL
#define SV_VA_NOTE_UNDO_PREPARE         0x140c109b0ULL
#define SV_VA_NOTE_UNDO_COMMIT          0x140c104f0ULL
#define SV_VA_PROJECT_NEW_UNDO_NATIVE   0x140d9a9f0ULL
#define SV_VA_UNDO_MANAGER_UNDO         0x140f4a640ULL
#define SV_VA_UNDO_MANAGER_REDO         0x140f4a4b0ULL
#define SV_PROJECT_FIELD_UNDO_MANAGER   0x38
#define SV_VA_MAIN_EDITOR_SET_TG        0x140aa2170ULL
#define SV_VA_HOST_OPEN_PROJECT_PATH    0x140A84EB0ULL /* (document, owned path String) */
#define SV_VA_JUCE_STRING_CTOR          0x140805450ULL /* narrow-byte constructor, not UTF-8 */
#define SV_VA_JUCE_STRING_FROM_UTF8     0x1408059A0ULL
#define SV_VA_JUCE_STRING_RELEASE       0x140709960ULL
#define SV_VA_REF_RESOLVE_DB_DESC       0x140C13070ULL /* (ref, out[7] String) resolved incl. inherit */
#define SV_VA_REF_SET_DB_DESC           0x140C0F490ULL /* (ref, in[7] String consumed, undoFlag) */
#define SV_VA_DESC_RELEASE_ALL          0x140709AF0ULL /* release all seven refs, no nulling */
#define SV_DB_FIELDS 7                   /* ref+0x80 descriptor string count */
#define SV_VA_TRACK_SET_NAME_CORE       0x140C0D960ULL
#define SV_VA_NG_SET_NAME_CORE          0x140C0E440ULL

/* Readability is a point-in-time check, not a lifetime/ownership guarantee. */
static inline bool sv_memory_readable(const void* ptr, size_t bytes) {
    uintptr_t current = (uintptr_t)ptr;
    if (!current || !bytes || bytes > UINTPTR_MAX - current) return false;
    uintptr_t end = current + bytes;
    while (current < end) {
        MEMORY_BASIC_INFORMATION region;
        if (VirtualQuery((const void*)current, &region, sizeof(region)) != sizeof(region) ||
            region.State != MEM_COMMIT || (region.Protect & (PAGE_GUARD | PAGE_NOACCESS))) return false;
        DWORD access = region.Protect & 0xff;
        if (access != PAGE_READONLY && access != PAGE_READWRITE && access != PAGE_WRITECOPY &&
            access != PAGE_EXECUTE_READ && access != PAGE_EXECUTE_READWRITE && access != PAGE_EXECUTE_WRITECOPY) return false;
        uintptr_t next = (uintptr_t)region.BaseAddress + region.RegionSize;
        if (next <= current) return false;
        current = next;
    }
    return true;
}

static inline bool sv_is_valid_ptr(const void* ptr) {
    return sv_memory_readable(ptr, sizeof(uintptr_t));
}

static inline bool sv_is_host_object(const void* ptr, size_t bytes) {
    if (!sv_memory_readable(ptr, bytes)) return false;
    uintptr_t table = *(const uintptr_t*)ptr;
    MEMORY_BASIC_INFORMATION region;
    return table >= SV_HOST_IMAGE_BASE && sv_is_valid_ptr((const void*)table) &&
        VirtualQuery((const void*)table, &region, sizeof(region)) == sizeof(region) &&
        region.Type == MEM_IMAGE && (uintptr_t)region.AllocationBase == SV_HOST_IMAGE_BASE;
}

/* ---- Generic thunk invoker (ledger SS18): host method-closure ABI ----
 * invoke = methodTable[2](&closure, &result, &ctx); both thunk forms (direct
 * or trampoline) read env from closure+8. ctx = { var* slots[1+argc]; int32
 * argc } (argc trails the slots); var/result = { typeTag, 8-byte value }. */
#define SV_THUNK_TBL_SV_GET_PROJECT            0x141599D78ULL
#define SV_THUNK_TBL_PROJECT_GET_TRACK         0x141598CC8ULL
#define SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE 0x14159B7E0ULL
#define SV_THUNK_TBL_SV_GET_COMPUTED_PITCH     0x14159BFC0ULL
#define SV_THUNK_TAG_NUMBER   0x1415C0F80ULL   /* +0x10 identity toInt: int32 value */
#define SV_THUNK_TAG_BOOL     0x1415C3930ULL   /* low-byte boolean; ledger §18.15 */
#define SV_THUNK_TAG_INT64    0x1415C39B0ULL   /* int64 value (slot4 toDouble) */
#define SV_THUNK_TAG_DOUBLE   0x1415C1000ULL   /* double value stored inline */
#define SV_THUNK_TAG_OBJECT   0x1415C38B0ULL   /* +0x38 identity getObject: wrapper* */
#define SV_THUNK_TAG_VOID     0x1415C0CC0ULL
#define SV_THUNK_TAG_STRING   0x1415C3A50ULL
#define SV_THUNK_TAG_ARRAY    0x1415C0E50ULL
#define SV_ENV_FIELD_DOCUMENT   0x08           /* document ptr in IScriptEnvironment (wired by 0x140bd0cd0) */
#define SV_ENV_FIELD_SV_WRAPPER 0x88           /* SV global wrapper (Register_SV_namespace) */

#endif /* SV_LAYOUT_H */
