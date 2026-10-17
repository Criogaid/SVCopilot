/* Layer 2 - host reference-offset transactions behind the C ABI. */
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

struct HostRefOffset {
    sv_group_ref_t* const ref;
    const int64_t value;
    const bool pitch;
    sv_error_t status;
};

void host_set_ref_offset_main(void* param) {
    auto& call = *static_cast<HostRefOffset*>(param);
    using Cast = void* (*)(void*, int, const void*, const void*, int);
    const auto cast = reinterpret_cast<Cast>(SV_VA_DYNAMIC_CAST);
    void* ref = cast(call.ref, 0, reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                     reinterpret_cast<const void*>(SV_TD_GROUP_REF), 0);
    if (!ref) { call.status = SV_ERR_INVALID_ARG; return; }
    auto vtable = *static_cast<void***>(ref);
    void* parent = reinterpret_cast<void* (*)(void*)>(vtable[3])(ref);
    void* track = cast(parent, 0, reinterpret_cast<const void*>(SV_TD_PARENT_OBJECT),
                       reinterpret_cast<const void*>(SV_TD_TRACK), 0);
    // The host error branch needs a real script context; reject unfinished edits first.
    if (track && *reinterpret_cast<const int32_t*>(static_cast<const char*>(track) + SV_TRACK_FIELD_UNFINISHED_EDITS)) {
        call.status = SV_ERR_NOT_READY;
        return;
    }
    const char* name = call.pitch ? "NoteGroupReference.setPitchOffset" : "NoteGroupReference.setTimeOffset";
    const SvThunkTableEntry* entry = nullptr;
    for (int i = 0; i < sv_thunk_table_count; i++) {
        if (std::strcmp(sv_thunk_tables[i].name, name) == 0) { entry = &sv_thunk_tables[i]; break; }
    }
    if (!entry) { call.status = SV_ERR_UNSUPPORTED; return; }
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    // Report cleanup failure through the callback result, without replacing the first error.
    const SessionFinish finish(own_session, call.status);
    sv_project_t* project = sv_get_current_project();
    if (project) call.status = sv_project_new_undo_record(project);
    if (call.status != SV_OK) return;
    SvThunkVar self{}, result{};
    const SvThunkVar value{SV_THUNK_TAG_INT64, static_cast<uintptr_t>(call.value)};
    call.status = sv_thunk_wrap_object(&self, ref);
    if (call.status != SV_OK) return;
    call.status = sv_thunk_invoke(reinterpret_cast<const void*>(entry->table), &self, &value, 1, &result);
    if (call.status == SV_OK && result.tag != SV_THUNK_TAG_VOID) call.status = SV_ERR_INTERNAL;
}

} // namespace

sv_error_t host_set_ref_offset(sv_group_ref_t* ref, int64_t value, bool pitch) {
    HostRefOffset call{ref, value, pitch, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(host_set_ref_offset_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}
