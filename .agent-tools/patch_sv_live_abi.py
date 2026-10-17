#!/usr/bin/env python3
"""Patch sv_live.c: route 5 SDK ops to unwrapped native cores (undo flag=1),
fail-fast 3 ops whose thunks need host-built command objects, pure-C pitch2Freq.
Basis: docs/ARTIFACT_VERIFICATION.md section 12 (2026-10-16)."""
import re

p = 'sdk/src/sv_live.c'
src = open(p, encoding='utf8').read()

anchor = '#define SV_VA_PITCH_TO_FREQ             0x140b892d0ULL'
NEW_DEFS = anchor + '''

/* Native C++ cores (unwrapped from Lua thunks 2026-10-16; trailing arg = undo flag,
 * host passes 1 -> Ctrl+Z parity. See docs/ARTIFACT_VERIFICATION.md section 12) */
#define SV_VA_NG_REMOVE_NOTE_NATIVE    0x140c12660ULL  /* (group, idx, undo) */
#define SV_VA_PROJ_REMOVE_TRACK_NATIVE 0x140bef3e0ULL  /* (project, trackIdx, undo) */
#define SV_VA_AUTO_ADD_NATIVE          0x140be40c0ULL  /* (auto, blick, float value, undo) */
#define SV_VA_TA_REMOVE_TEMPO_NATIVE   0x140c07380ULL  /* (timeaxis, blick, undo) */
#define SV_VA_TA_ADD_TEMPO_NATIVE      0x140c07610ULL  /* (timeaxis, &{blick,bpm}, undo) */'''
assert anchor in src
src = src.replace(anchor, NEW_DEFS, 1)

REPL = [
("""sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !is_valid_ptr(group)) return SV_ERR_INVALID_ARG;
    typedef void (*fn_Group_removeNote_t)(void* pGroup, int idx);
    fn_Group_removeNote_t fnRemove = (fn_Group_removeNote_t)SV_VA_GROUP_REMOVE_NOTE;
    fnRemove(group, index);
    return SV_OK;
}""",
"""sv_error_t sv_note_group_remove_note(sv_note_group_t* group, int index) {
    if (!group || index < 0 || !is_valid_ptr(group)) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140bb0a40: (group, idx, undoFlag) */
    typedef void (*fn_NG_removeNote_t)(void* pGroup, int idx, uint8_t undo);
    ((fn_NG_removeNote_t)SV_VA_NG_REMOVE_NOTE_NATIVE)(group, index, 1);
    return SV_OK;
}"""),

("""sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !is_valid_ptr(project)) return SV_ERR_INVALID_ARG;
    typedef void (*fn_Project_removeTrack_t)(void* pProj, int idx);
    fn_Project_removeTrack_t fnRemove = (fn_Project_removeTrack_t)SV_VA_PROJECT_REMOVE_TRACK;
    fnRemove(project, track_index);
    return SV_OK;
}""",
"""sv_error_t sv_project_remove_track(sv_project_t* project, int track_index) {
    if (!project || track_index < 0 || !is_valid_ptr(project)) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140b9f060: (project, idx, undoFlag) */
    typedef void (*fn_Proj_removeTrack_t)(void* pProj, int idx, uint8_t undo);
    ((fn_Proj_removeTrack_t)SV_VA_PROJ_REMOVE_TRACK_NATIVE)(project, track_index, 1);
    return SV_OK;
}"""),

("""sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve || !is_valid_ptr(auto_curve)) return SV_ERR_NULL_PTR;
    typedef void (*fn_Auto_add_t)(void* pA, int64_t b, double v);
    fn_Auto_add_t fnAdd = (fn_Auto_add_t)SV_VA_AUTO_ADD;
    fnAdd(auto_curve, blick, value);
    return SV_OK;
}""",
"""sv_error_t sv_automation_add_point(sv_automation_t* auto_curve, int64_t blick, double value) {
    if (!auto_curve || !is_valid_ptr(auto_curve)) return SV_ERR_NULL_PTR;
    /* native core unwrapped from Lua thunk 0x140bb7730: (auto, blick u64, float value, undoFlag) */
    typedef void (*fn_Auto_add_t)(void* pA, uint64_t b, float v, uint8_t undo);
    ((fn_Auto_add_t)SV_VA_AUTO_ADD_NATIVE)(auto_curve, (uint64_t)blick, (float)value, 1);
    return SV_OK;
}"""),

("""sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    if (bpm <= 0.0) return SV_ERR_INVALID_ARG;
    typedef void (*fn_TimeAxis_addTempo_t)(void* pTA, int64_t b, double bpm);
    fn_TimeAxis_addTempo_t fnAdd = (fn_TimeAxis_addTempo_t)SV_VA_TIMEAXIS_ADD_TEMPO;
    fnAdd(timeaxis, blick, bpm);
    return SV_OK;
}""",
"""sv_error_t sv_timeaxis_add_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick, double bpm) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    if (bpm <= 0.0) return SV_ERR_INVALID_ARG;
    /* native core unwrapped from Lua thunk 0x140ba22d0: (ta, &{blick,bpm}, undoFlag) */
    struct { int64_t blick; double bpm; } mark = { blick, bpm };
    typedef int (*fn_TA_addTempo_t)(void* pTA, void* pMark, uint8_t undo);
    ((fn_TA_addTempo_t)SV_VA_TA_ADD_TEMPO_NATIVE)(timeaxis, &mark, 1);
    return SV_OK;
}"""),

("""sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    typedef void (*fn_TimeAxis_removeTempo_t)(void* pTA, int64_t b);
    fn_TimeAxis_removeTempo_t fnRemove = (fn_TimeAxis_removeTempo_t)SV_VA_TIMEAXIS_REMOVE_TEMPO;
    fnRemove(timeaxis, blick);
    return SV_OK;
}""",
"""sv_error_t sv_timeaxis_remove_tempo_mark(sv_timeaxis_t* timeaxis, int64_t blick) {
    if (!timeaxis || !is_valid_ptr(timeaxis)) return SV_ERR_NULL_PTR;
    /* native core unwrapped from Lua thunk 0x140ba2080: (ta, blick, undoFlag) */
    typedef char (*fn_TA_removeTempo_t)(void* pTA, int64_t b, uint8_t undo);
    ((fn_TA_removeTempo_t)SV_VA_TA_REMOVE_TEMPO_NATIVE)(timeaxis, blick, 1);
    return SV_OK;
}"""),

("""sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    if (!playback || !is_valid_ptr(playback)) return SV_ERR_NULL_PTR;
    if (seconds < 0.0) seconds = 0.0;
    typedef void (*fn_PlaybackControl_seek_t)(void* pPlayback, double seconds);
    fn_PlaybackControl_seek_t fnSeek = (fn_PlaybackControl_seek_t)SV_VA_PLAYBACK_SEEK;
    fnSeek(playback, seconds);
    return SV_OK;
}""",
"""sv_error_t sv_playback_seek(sv_playback_t* playback, double seconds) {
    (void)playback; (void)seconds;
    /* Lua thunk 0x140b94f90 is CallContext-style; its core sub_140D9B120 needs a host-built
     * transaction descriptor (op tag 256 + double at +24). Not callable with plain ABI. */
    return SV_ERR_UNSUPPORTED;
}"""),

("""sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    if (!project || !track || !is_valid_ptr(project) || !is_valid_ptr(track)) return SV_ERR_NULL_PTR;
    typedef void (*fn_Project_addTrack_t)(void* pProj, void* pTrk);
    fn_Project_addTrack_t fnAdd = (fn_Project_addTrack_t)SV_VA_PROJECT_ADD_TRACK;
    fnAdd(project, track);
    return SV_OK;
}""",
"""sv_error_t sv_project_add_track(sv_project_t* project, sv_track_t* track) {
    (void)project; (void)track;
    /* Lua thunk 0x140b9f300 builds a host command object (juce String "addTrack" + closure
     * payload) then dispatches virtually; not callable with plain ABI. */
    return SV_ERR_UNSUPPORTED;
}"""),

("""sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    if (!auto_curve || index < 0 || !is_valid_ptr(auto_curve)) return SV_ERR_INVALID_ARG;
    typedef void (*fn_Auto_remove_t)(void* pA, int idx);
    fn_Auto_remove_t fnRemove = (fn_Auto_remove_t)SV_VA_AUTO_REMOVE;
    fnRemove(auto_curve, index);
    return SV_OK;
}""",
"""sv_error_t sv_automation_remove_point(sv_automation_t* auto_curve, int index) {
    (void)auto_curve; (void)index;
    /* Lua thunk 0x140bb7470 removes by point object via two-stage core
     * (sub_140BE2F30 + sub_140BE3D80), not by index; index-to-point resolution
     * not yet reversed. */
    return SV_ERR_UNSUPPORTED;
}"""),
]

for old, new in REPL:
    assert old in src, 'MISSING: ' + old[:60]
    src = src.replace(old, new, 1)

pat = re.compile(r'double sv_pitch_to_freq\(double pitch\) \{.*?\n\}', re.S)
m = pat.search(src)
assert m, 'pitch_to_freq not found'
new = """double sv_pitch_to_freq(double pitch) {
    /* host thunk 0x140b892d0 is CallContext-style (not double(double)); its pure core
     * sub_140A33F10 returns 2^((p-69)/12), identical to this formula. */
    return 440.0 * pow(2.0, (pitch - 69.0) / 12.0);
}"""
src = src[:m.start()] + new + src[m.end():]

open(p, 'w', encoding='utf8', newline='').write(src)
print('sv_live.c patched: 5 native cores + 3 fail-fast + 1 pure formula')

h = 'sdk/include/sv_sdk.h'
hs = open(h, encoding='utf8').read()
old = '    SV_ERR_NOT_READY       = -5,'
assert old in hs
hs = hs.replace(old, old + '\n    SV_ERR_UNSUPPORTED    = -6,', 1)
open(h, 'w', encoding='utf8', newline='').write(hs)
print('sv_sdk.h: SV_ERR_UNSUPPORTED = -6 added')
