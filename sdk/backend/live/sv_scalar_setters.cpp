/* Host scalar setters: GUI dispatch, type checks, undo and session ownership. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <cstring>

namespace {
class SessionFinish {
public:
    SessionFinish(bool owned, sv_error_t& status) : owned_(owned), status_(status) {}
    SessionFinish(const SessionFinish&) = delete;
    SessionFinish& operator=(const SessionFinish&) = delete;
    ~SessionFinish() {
        if (!owned_) return;
        const sv_error_t finish = sv_session_finish();
        if (status_ == SV_OK) status_ = finish;
    }
private:
    const bool owned_;
    sv_error_t& status_;
};

struct HostSetter {
    void* const object;
    const char* const method;
    const uintptr_t type;
    const SvThunkVar value;
    sv_error_t status;
};

void set_main(void* param) {
    auto& call = *static_cast<HostSetter*>(param);
    using Cast = void* (*)(void*, int, const void*, const void*, int);
    const auto cast = reinterpret_cast<Cast>(SV_VA_DYNAMIC_CAST);
    void* object = cast(call.object, 0, reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                       reinterpret_cast<const void*>(call.type), 0);
    if (!object) { call.status = SV_ERR_INVALID_ARG; return; }
    if (call.type == SV_TD_GROUP_REF || call.type == SV_TD_NOTE) {
        auto vtable = *static_cast<void***>(object);
        void* parent = reinterpret_cast<void* (*)(void*)>(vtable[SV_NESTED_SLOT_GET_PARENT])(object);
        const bool note = call.type == SV_TD_NOTE;
        parent = cast(parent, 0, reinterpret_cast<const void*>(SV_TD_PARENT_OBJECT),
                      reinterpret_cast<const void*>(note ? SV_TD_NOTE_GROUP : SV_TD_TRACK), 0);
        // These host error branches require a script context; reject before entering them.
        if (parent && *reinterpret_cast<const int32_t*>(static_cast<const char*>(parent) +
                       (note ? SV_GROUP_FIELD_UNFINISHED_EDITS : SV_TRACK_FIELD_UNFINISHED_EDITS))) {
            call.status = SV_ERR_NOT_READY;
            return;
        }
    }
    const SvThunkTableEntry* entry = nullptr;
    for (int i = 0; i < sv_thunk_table_count; i++) {
        if (std::strcmp(sv_thunk_tables[i].name, call.method) == 0) { entry = &sv_thunk_tables[i]; break; }
    }
    if (!entry) { call.status = SV_ERR_UNSUPPORTED; return; }
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    const SessionFinish finish(own_session, call.status);
    sv_project_t* project = sv_get_current_project();
    if (project) call.status = sv_project_new_undo_record(project);
    if (call.status != SV_OK) return;
    SvThunkVar self{}, result{};
    call.status = sv_thunk_wrap_object(&self, object);
    if (call.status != SV_OK) return;
    call.status = sv_thunk_invoke(reinterpret_cast<const void*>(entry->table), &self, &call.value, 1, &result);
    if (call.status == SV_OK && result.tag != SV_THUNK_TAG_VOID) call.status = SV_ERR_INTERNAL;
}
} // namespace

sv_error_t host_set_value(void* object, const char* method, uintptr_t type, SvThunkVar value) {
    if (!object || !sv_is_host_object(object, sizeof(uintptr_t))) return SV_ERR_NULL_PTR;
    if (value.tag == SV_THUNK_TAG_STRING &&
        (!value.value || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
            reinterpret_cast<const char*>(value.value), -1, nullptr, 0))) return SV_ERR_INVALID_ARG;
    HostSetter call{object, method, type, value, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

sv_error_t host_set_ref_offset(sv_group_ref_t* ref, int64_t value, bool pitch) {
    return host_set_value(ref, pitch ? "NoteGroupReference.setPitchOffset" : "NoteGroupReference.setTimeOffset",
                          SV_TD_GROUP_REF, {SV_THUNK_TAG_INT64, static_cast<uintptr_t>(value)});
}

namespace {
struct HostBind {
    void* ref;
    sv_database_desc_t desc;
    sv_error_t status;
};

void bind_main(void* param) {
    auto& call = *static_cast<HostBind*>(param);
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    const SessionFinish finish(own_session, call.status);
    sv_project_t* project = sv_get_current_project();
    if (project) call.status = sv_project_new_undo_record(project);
    if (call.status != SV_OK) return;
    // Build the seven +1 references only after every fallible step: the only
    // path from here hands them to the host setter, which consumes all seven
    // on every exit (assign increfs first, then releases the inputs).
    const char* fields[SV_DB_FIELDS] = { call.desc.name, call.desc.language, call.desc.phoneset,
        call.desc.language_override, call.desc.phoneset_override, call.desc.backend, call.desc.version };
    uintptr_t native[SV_DB_FIELDS] = {};
    for (int i = 0; i < SV_DB_FIELDS; i++)
        ((void (*)(uintptr_t*, const char*))SV_VA_JUCE_STRING_FROM_UTF8)(&native[i], fields[i]);
    ((void (*)(uintptr_t, uintptr_t*, uint8_t))SV_VA_REF_SET_DB_DESC)(
        reinterpret_cast<uintptr_t>(call.ref), native, 1);
    call.status = SV_OK;
}
} // namespace

namespace {
struct HostVoice {
    void* ref;
    sv_voice_info_t voice;
    uint32_t mask;
    sv_error_t status;
};

void voice_main(void* param) {
    auto& call = *static_cast<HostVoice*>(param);
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    const SessionFinish finish(own_session, call.status);
    // Official voice-panel bracket (see sv_layout.h): undo record, per-ref
    // prepare/write/commit on the track's inline mainRef, then dirty notify.
    sv_project_t* project = sv_get_current_project();
    if (project) call.status = sv_project_new_undo_record(project);
    if (call.status != SV_OK) return;
    uintptr_t track = reinterpret_cast<uintptr_t>(call.ref) - SV_TRACK_FIELD_MAIN_REF;
    ((void (*)(uintptr_t, int))SV_VA_TRACK_PREPARE_REF_UNDO)(track, 0);
    auto* r = reinterpret_cast<unsigned char*>(call.ref);
    const uint32_t m = call.mask;
    if (m & SV_VOICE_F_LOUDNESS)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_LOUDNESS)    = call.voice.loudnessDb;
    if (m & SV_VOICE_F_TENSION)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_TENSION)     = call.voice.tension;
    if (m & SV_VOICE_F_BREATHINESS)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_BREATHINESS) = call.voice.breathiness;
    if (m & SV_VOICE_F_GENDER)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_GENDER)      = call.voice.gender;
    if (m & SV_VOICE_F_TONE_SHIFT)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_TONE_SHIFT)  = call.voice.toneShift;
    if (m & SV_VOICE_F_CONSONANT)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_CONSONANT)   = call.voice.consonantStrength;
    if (m & SV_VOICE_F_SINGERS)
        *reinterpret_cast<int32_t*>(r + SV_REF_VOICE_SINGERS)   = call.voice.numSingers;
    if (m & SV_VOICE_F_SPACING)
        *reinterpret_cast<float*>(r + SV_REF_VOICE_SPACING)     = call.voice.stereoSpacing;
    ((void (*)(uintptr_t, int, int, int8_t))SV_VA_TRACK_COMMIT_REF_UNDO)(track, 0, -1, 1);
    sv_note_group_t* grp = sv_group_ref_get_target(
        reinterpret_cast<sv_group_ref_t*>(call.ref));
    if (grp && sv_is_host_object(grp, sizeof(uintptr_t)))
        ((void (*)(void*))SV_VA_NOTE_MARK_DIRTY)(grp);
    call.status = SV_OK;
}
} // namespace

sv_error_t host_set_voice_params(sv_group_ref_t* ref, const sv_voice_info_t* voice, uint32_t mask) {
    if (!ref || !sv_is_host_object(ref, sizeof(uintptr_t))) return SV_ERR_NULL_PTR;
    if (!mask || (mask & ~SV_VOICE_F_ALL)) return SV_ERR_INVALID_ARG;
    // The bracket targets the inline mainRef; refuse anything else.
    uintptr_t track = reinterpret_cast<uintptr_t>(ref) - SV_TRACK_FIELD_MAIN_REF;
    if (!sv_is_host_object(reinterpret_cast<void*>(track), SV_REF_ACCESS_BYTES + SV_TRACK_FIELD_MAIN_REF))
        return SV_ERR_INVALID_ARG;
    int count = *reinterpret_cast<int32_t*>(track + SV_TRACK_FIELD_REF_COUNT);
    if (count < 0 || count > 4096) return SV_ERR_INVALID_ARG;
    HostVoice call{ref, *voice, mask, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(voice_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

sv_error_t host_bind_database(sv_group_ref_t* ref, const sv_database_desc_t* desc) {
    if (!ref || !sv_is_host_object(ref, sizeof(uintptr_t))) return SV_ERR_NULL_PTR;
    HostBind call{ref, *desc, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(bind_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}
