/* Host scalar setters: GUI dispatch, type checks, undo and session ownership. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <cstring>
#include <cmath>
#include <climits>
#include "../../core/sv_voice_contract.h"
#include "../../core/sv_database_contract.h"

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
    const SvThunkVar* const values;
    const int count;
    void* const required_parent;
    sv_error_t status;
    const sv_voice_info_t* voice = nullptr;
    uint32_t voice_mask = 0;
    const sv_database_desc_t* database = nullptr;
    int automation_index = -1;
    void* note_argument = nullptr;
    int note_index = -1;
    bool track_mixer = false;
    bool start_transaction = true; // Only host_add_notes suppresses later boundaries.
};

bool playback_virtual_method(void* object, size_t slot, uintptr_t& method) {
    if (!sv_memory_readable(object, sizeof(uintptr_t))) return false;
    auto table = *static_cast<const uintptr_t* const*>(object);
    if (!sv_memory_readable(table, (slot + 1) * sizeof(uintptr_t))) return false;
    method = table[slot];
    return sv_memory_executable(reinterpret_cast<const void*>(method));
}

bool playback_position_method(void* object, uintptr_t& method) {
    return playback_virtual_method(object, SV_PLAYBACK_SAMPLE_SLOT_SET_POSITION, method);
}

/* GUI-only, adjusted Playback. No host calls/session/history or model writes.
 * STATIC control-*-static-v1/v2 + read-only control-stream-live-v1 identities.
 * SCOPED LIVE seek-live-v2/replay-v1 covers actual C/GUI seeks, refusals,
 * explicit/cold sessions and transaction0 retained;32 loaded ranges checked.
 * Official closure owns mutations/notifications; actual callback entry/exit
 * and painting remain unobserved. No active audio/lifetime claim. */
sv_error_t playback_seek_ready(void* object, const SvThunkVar* values, int count) {
    if (!sv_memory_readable(object, SV_PLAYBACK_HEAD_ACCESS_BYTES)) return SV_ERR_INVALID_ARG;
    if (!values || count != 1 || values[0].tag != SV_THUNK_TAG_DOUBLE) return SV_ERR_INVALID_ARG;
    double seconds; std::memcpy(&seconds, &values[0].value, sizeof(seconds));
    if (!std::isfinite(seconds) || seconds < 0) return SV_ERR_INVALID_ARG;
    const auto bytes = static_cast<const char*>(object);
    void* stream = *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_STREAM);
    if (!sv_memory_readable(stream, SV_PLAYBACK_STREAM_ACCESS_BYTES)) return SV_ERR_NOT_READY;
    const int32_t rate = *reinterpret_cast<const int32_t*>(static_cast<const char*>(stream) + SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE);
    if (rate <= 0) return SV_ERR_NOT_READY;
    // CVTTSD2SI's positive int64 domain excludes exactly 2^63; INT64_MAX
    // rounds up when converted to double. Never clamp an invalid C input.
    if (!(seconds * static_cast<double>(rate) < 0x1p63)) return SV_ERR_INVALID_ARG;
    void* sample = *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_SAMPLE_INTERFACE);
    uintptr_t method = 0;
    if (!playback_position_method(sample, method)) return SV_ERR_NOT_READY;
    if (method == SV_VA_PLAYBACK_SAMPLE_SET_POSITION) {
        if (!sv_memory_readable(sample, SV_PLAYBACK_SAMPLE_FIELD_POSITION + sizeof(int64_t)) ||
            *reinterpret_cast<void* const*>(static_cast<const char*>(sample) + SV_PLAYBACK_SAMPLE_FIELD_SOURCE) != stream)
            return SV_ERR_NOT_READY;
        if (!playback_position_method(stream, method)) return SV_ERR_NOT_READY;
        if (method == SV_VA_PLAYBACK_STREAM_SET_POSITION) {
            if (!sv_memory_readable(stream, SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES) ||
                *reinterpret_cast<const int32_t*>(static_cast<const char*>(stream) + SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE) <= 0)
                return SV_ERR_NOT_READY;
            const size_t embedded[] = {SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET, SV_PLAYBACK_STREAM_FIELD_POSITION_RESET};
            for (size_t offset : embedded)
                if (!playback_position_method(static_cast<char*>(stream) + offset, method)) return SV_ERR_NOT_READY;
        }
    }
    return SV_OK;
}

/* Control admission is read-only GUI work. Evidence: playback-v1/static-v1,
 * static-v2, transport-dependencies-static-v1/v3 and
 * control-implementation-static-v1. SCOPED LIVE control-live-v1/replay-v1
 * verifies exported C new/reuse play, flag0 pause, session and seeded undo;
 * head-bracket-live-v1/replay-v1 verifies8 active C getter sample intervals.
 * No standalone audio setup calls, per-callback trace or waveform proof.
 * D9A920 has no cycle protection; Floyd validation imposes no depth limit.
 * No root lookup, control slot or constructor is called as a probe. */
bool playback_root_link(void* object, void*& next) {
    if (!sv_memory_readable(object, SV_NESTED_FIELD_INDEX_PROVIDER + sizeof(void*))) return false;
    next = *reinterpret_cast<void* const*>(static_cast<const char*>(object) + SV_NESTED_FIELD_INDEX_PROVIDER);
    return true;
}

bool playback_root(void* object, void*& root) {
    void* slow = object;
    void* fast = object;
    for (;;) {
        if (!playback_root_link(fast, fast)) return false;
        if (!fast) break;
        if (!playback_root_link(fast, fast)) return false;
        if (!fast) break;
        if (!playback_root_link(slow, slow)) return false;
        if (fast == slow) return false;
    }
    root = object;
    for (;;) {
        void* next;
        if (!playback_root_link(root, next)) return false;
        if (!next) return sv_is_host_object(root, sizeof(uintptr_t));
        root = next;
    }
}

bool playback_stream_control_ready(void* stream, size_t slot) {
    uintptr_t method;
    if (!playback_virtual_method(stream, slot, method)) return false;
    size_t span = SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE + sizeof(uint8_t);
    if (method == SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL) span = SV_PLAYBACK_STREAM_PREPARE_ACCESS_BYTES;
    if (method == SV_VA_PLAYBACK_STREAM_STOP_CONTROL) span = SV_PLAYBACK_STREAM_STOP_ACCESS_BYTES;
    if (method == SV_VA_PLAYBACK_STREAM_RESUME_CONTROL) span = SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES;
    return sv_memory_readable(stream, span);
}

bool playback_audio_init_ready(void* sample, void* stream) {
    uintptr_t method;
    if (!playback_virtual_method(sample, SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT, method)) return false;
    if (method != SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT) return true;
    if (!sv_memory_readable(sample, SV_PLAYBACK_SAMPLE_FIELD_SOURCE + sizeof(void*)) ||
        *reinterpret_cast<void* const*>(static_cast<const char*>(sample) + SV_PLAYBACK_SAMPLE_FIELD_SOURCE) != stream ||
        !playback_virtual_method(stream, SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT, method)) return false;
    if (method != SV_VA_PLAYBACK_STREAM_AUDIO_INIT) return true;
    if (!sv_memory_readable(stream, SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES) ||
        !playback_stream_control_ready(stream, SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL)) return false;
    void* context = *reinterpret_cast<void* const*>(static_cast<const char*>(stream) + SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT);
    if (!sv_memory_readable(context, SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE + sizeof(void*))) return false;
    const size_t embedded[] = {SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET, SV_PLAYBACK_STREAM_FIELD_POSITION_RESET};
    for (size_t offset : embedded)
        if (!playback_virtual_method(static_cast<char*>(stream) + offset, SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT, method)) return false;
    return true;
}

bool playback_sample_target_ready(void* object, double seconds) {
    // Reuse the seek dependency owner, but retain transport's signed native
    // position domain; do not apply seek's public nonnegative input policy.
    const auto bytes = static_cast<const char*>(object);
    void* stream = *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_STREAM);
    if (!sv_memory_readable(stream, SV_PLAYBACK_STREAM_ACCESS_BYTES)) return false;
    const int32_t rate = *reinterpret_cast<const int32_t*>(static_cast<const char*>(stream) + SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE);
    const double position = seconds * static_cast<double>(rate);
    if (rate <= 0 || !std::isfinite(seconds) || !(position >= -0x1p63 && position < 0x1p63)) return false;
    // A zero probe checks only dependency admission, never calls a setter.
    const SvThunkVar zero{SV_THUNK_TAG_DOUBLE, 0};
    return playback_seek_ready(object, &zero, 1) == SV_OK;
}

bool playback_loop_seconds(void* project, int64_t blick, double& seconds) {
    auto axis = static_cast<char*>(project) + SV_PROJECT_FIELD_TIMEAXIS;
    if (!sv_memory_readable(axis, SV_TIMEAXIS_MUTATION_ACCESS_BYTES)) return false;
    const int32_t count = *reinterpret_cast<const int32_t*>(axis + SV_TA_FIELD_TEMPO_COUNT);
    if (count < 0) return false;
    if (count) {
        auto marks = *reinterpret_cast<const SvHostTempoMark* const* const*>(axis + SV_TA_FIELD_TEMPO_ARRAY);
        if (!sv_memory_readable(marks, static_cast<size_t>(count) * sizeof(*marks))) return false;
        for (int32_t i = 0; i < count; ++i) {
            if (!sv_memory_readable(marks[i], sizeof(*marks[i])) || !std::isfinite(marks[i]->bpm) ||
                marks[i]->bpm <= 0 || !std::isfinite(marks[i]->position_seconds) ||
                (i && marks[i]->blick <= marks[i - 1]->blick)) return false;
        }
    }
    // This is the already verified pure conversion, also unconditionally
    // called by AB6F58 even when the loop flag later discards its result.
    seconds = reinterpret_cast<SvHostSecondsFromBlickFn>(SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE)(axis, blick);
    return std::isfinite(seconds);
}

bool playback_channels(void* document, void* project, int32_t& channels) {
    const int32_t selector = *reinterpret_cast<const int32_t*>(static_cast<const char*>(document) + SV_DOC_FIELD_AUDIO_LAYOUT);
    channels = *reinterpret_cast<const int32_t*>(static_cast<const char*>(project) + SV_PROJECT_FIELD_TRACK_COUNT);
    int32_t scale = 1;
    switch (selector) {
    case SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_A:
    case SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X2_B: scale = 2; break;
    case SV_AUDIO_LAYOUT_PROJECT_CHANNELS_X4: scale = 4; break;
    case SV_AUDIO_LAYOUT_PROJECT_CHANNELS: break;
    case SV_AUDIO_LAYOUT_ONE_CHANNEL: channels = 1; break;
    case SV_AUDIO_LAYOUT_TWO_CHANNELS_A:
    case SV_AUDIO_LAYOUT_TWO_CHANNELS_B: channels = 2; break;
    case SV_AUDIO_LAYOUT_FOUR_CHANNELS: channels = 4; break;
    default: channels = 32; break;
    }
    if (channels <= 0 || channels > INT32_MAX / scale) return false;
    channels *= scale;
    return true;
}

sv_error_t playback_control_ready(void* object, bool play, bool& no_op) {
    const size_t span = play ? SV_PLAYBACK_CONTROL_ACCESS_BYTES : SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR + sizeof(uint8_t);
    if (!sv_memory_readable(object, span)) return SV_ERR_INVALID_ARG;
    const auto bytes = static_cast<const char*>(object);
    const int32_t state = *reinterpret_cast<const int32_t*>(bytes + SV_PLAYBACK_FIELD_STATUS);
    if (!play && state == SV_PLAYBACK_STATE_NATIVE_PAUSED) { no_op = true; return SV_OK; }
    if (!sv_memory_readable(object, SV_PLAYBACK_HEAD_ACCESS_BYTES)) return SV_ERR_INVALID_ARG;
    void* stream = *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_STREAM);
    if (play && !stream) { no_op = true; return SV_OK; }
    if (play && !sv_memory_readable(stream, SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE + sizeof(uint8_t))) return SV_ERR_NOT_READY;
    void* root;
    if (!playback_root(object, root)) return SV_ERR_NOT_READY;
    if (!play) {
        if (stream && !playback_stream_control_ready(stream, SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL)) return SV_ERR_NOT_READY;
        const bool keep_head = *reinterpret_cast<const uint8_t*>(bytes + SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR) != 0;
        return (keep_head ? sv_playback_head_dependencies_readable(object) :
                playback_sample_target_ready(object, *reinterpret_cast<const double*>(bytes + SV_PLAYBACK_FIELD_START_HEAD)))
            ? SV_OK : SV_ERR_NOT_READY;
    }
    const auto cast = reinterpret_cast<SvHostDynamicCastFn>(SV_VA_DYNAMIC_CAST);
    void* document = cast(root, 0, reinterpret_cast<const void*>(SV_TD_PARENT_OBJECT),
                         reinterpret_cast<const void*>(SV_TD_DOCUMENT_ROOT), 0);
    if (!document || !sv_memory_readable(document, SV_DOC_FIELD_PROJECT + sizeof(void*))) return SV_ERR_NOT_READY;
    void* project = *reinterpret_cast<void* const*>(static_cast<const char*>(document) + SV_DOC_FIELD_PROJECT);
    if (!sv_is_host_object(project, SV_PROJECT_ACCESS_BYTES)) return SV_ERR_NOT_READY;
    double target;
    if (state != SV_PLAYBACK_STATE_NATIVE_PAUSED) {
        if (!playback_loop_seconds(project, *reinterpret_cast<const int64_t*>(bytes + SV_PLAYBACK_FIELD_LOOP_START), target)) return SV_ERR_NOT_READY;
        if (!*reinterpret_cast<const uint8_t*>(bytes + SV_PLAYBACK_FIELD_LOOP_ENABLED))
            target = *reinterpret_cast<const double*>(bytes + SV_PLAYBACK_FIELD_PAUSED_HEAD);
    } else {
        target = *reinterpret_cast<const double*>(bytes +
            (*reinterpret_cast<const uint8_t*>(bytes + SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR)
                ? SV_PLAYBACK_FIELD_PAUSED_HEAD : SV_PLAYBACK_FIELD_START_HEAD));
        if (!playback_stream_control_ready(stream, SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL)) return SV_ERR_NOT_READY;
        int32_t channels;
        if (!playback_channels(document, project, channels)) return SV_ERR_NOT_READY;
        const int32_t rate = *reinterpret_cast<const int32_t*>(bytes + SV_PLAYBACK_FIELD_OUTPUT_RATE);
        if (rate <= 0 || !sv_memory_readable(stream, SV_PLAYBACK_STREAM_ACCESS_BYTES)) return SV_ERR_NOT_READY;
        const int32_t source_rate = *reinterpret_cast<const int32_t*>(static_cast<const char*>(stream) + SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE);
        if (source_rate <= 0) return SV_ERR_NOT_READY;
        void* wrapper = *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_AUDIO_WRAPPER);
        // Ratio setter uses concrete wrapper fields/lock, not an interface.
        uintptr_t method;
        if (wrapper && (!sv_memory_readable(wrapper, SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES) ||
            *static_cast<const uintptr_t*>(wrapper) != SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE ||
            *reinterpret_cast<void* const*>(static_cast<const char*>(wrapper) + SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE) !=
                *reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_SAMPLE_INTERFACE))) return SV_ERR_NOT_READY;
        if (wrapper && channels == *reinterpret_cast<const int32_t*>(bytes + SV_PLAYBACK_FIELD_OUTPUT_CHANNELS)) {
            if (!playback_stream_control_ready(stream, SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL)) return SV_ERR_NOT_READY;
        } else {
            const int32_t frames = *reinterpret_cast<const int32_t*>(bytes + SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE);
            const double input_frames = static_cast<double>(frames) * source_rate / rate;
            // E5EE60 rounds then adds32/alignment; exclude signed overflow.
            const int padding = SV_PLAYBACK_AUDIO_INIT_PADDING_FRAMES + SV_PLAYBACK_AUDIO_INIT_ALIGNMENT_FRAMES - 1;
            if (frames <= 0 || !(input_frames < static_cast<double>(INT32_MAX - padding)) ||
                channels > INT32_MAX / SV_PLAYBACK_AUDIO_INIT_PADDING_FRAMES ||
                !playback_audio_init_ready(*reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_SAMPLE_INTERFACE), stream) ||
                (wrapper && !playback_virtual_method(wrapper, SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY, method))) return SV_ERR_NOT_READY;
        }
    }
    // AB6F58's active branch clears override before its final AB7910 call;
    // admitting the incoming override branch would skip a required getter.
    // State4's path does not clear it and retains the ordinary head guard.
    const bool head_ready = state == SV_PLAYBACK_STATE_NATIVE_PAUSED
        ? sv_playback_head_dependencies_readable(object)
        : sv_playback_sample_getter_readable(*reinterpret_cast<void* const*>(bytes + SV_PLAYBACK_FIELD_SAMPLE_INTERFACE));
    return playback_sample_target_ready(object, target) && head_ready ? SV_OK : SV_ERR_NOT_READY;
}

struct PlaybackControlCall { void* object; bool play; sv_error_t status; };
void playback_control_main(void* parameter) {
    auto& call = *static_cast<PlaybackControlCall*>(parameter);
    if (!sv_is_host_object(call.object, sizeof(uintptr_t))) { call.status = SV_ERR_NULL_PTR; return; }
    void* object = reinterpret_cast<SvHostDynamicCastFn>(SV_VA_DYNAMIC_CAST)(call.object, 0,
        reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT), reinterpret_cast<const void*>(SV_TD_PLAYBACK), 0);
    if (!object) { call.status = SV_ERR_INVALID_ARG; return; }
    bool no_op = false;
    call.status = playback_control_ready(object, call.play, no_op);
    if (call.status != SV_OK) return;
    if (no_op) {
        if (call.play) reinterpret_cast<SvHostPlaybackPlayFn>(SV_VA_PLAYBACK_PLAY_NATIVE)(object, 0);
        else reinterpret_cast<SvHostPlaybackPauseFn>(SV_VA_PLAYBACK_PAUSE_NATIVE)(object);
        return;
    }
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    const SessionFinish finish(own_session, call.status);
    if (!sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_DOCUMENT + sizeof(void*))) { call.status = SV_ERR_NOT_READY; return; }
    if (!*reinterpret_cast<void**>(static_cast<char*>(g_sessionEnv) + SV_ENV_FIELD_DOCUMENT)) {
        call.status = sv_session_wire();
        if (call.status != SV_OK) return;
    }
    // Official cores own the audio changes and synchronous events. No
    // Project.newUndoRecord, generic model setter or standalone audio calls.
    if (call.play) reinterpret_cast<SvHostPlaybackPlayFn>(SV_VA_PLAYBACK_PLAY_NATIVE)(object, 0);
    else reinterpret_cast<SvHostPlaybackPauseFn>(SV_VA_PLAYBACK_PAUSE_NATIVE)(object);
}

void set_main(void* param) {
    auto& call = *static_cast<HostSetter*>(param);
    if (!sv_is_host_object(call.object, sizeof(uintptr_t))) { call.status = SV_ERR_NULL_PTR; return; }
    const auto cast = reinterpret_cast<SvHostDynamicCastFn>(SV_VA_DYNAMIC_CAST);
    void* object = cast(call.object, 0, reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                       reinterpret_cast<const void*>(call.type), 0);
    if (!object) { call.status = SV_ERR_INVALID_ARG; return; }
    uintptr_t type=call.type;
    const bool playback_seek = type == SV_TD_PLAYBACK && call.method && !std::strcmp(call.method, "PlaybackControl.seek");
    if (playback_seek) {
        call.status = playback_seek_ready(object, call.values, call.count);
        if (call.status != SV_OK) return;
    }
    /* RV mixer-setters-v1/static-v1..v6: validate the adjusted Track, then
     * resolve its embedded Mixer in this same GUI callback. The original
     * caller pointer can designate a base subobject, not the complete model. */
    if (type == SV_TD_TRACK && !sv_memory_readable(object, SV_TRACK_ACCESS_BYTES)) {
        call.status = SV_ERR_INVALID_ARG; return;
    }
    // RV name-setters-v1: adjusted Group span precedes session/history;
    // guard-page and setup/first-error failures are isolated production tests.
    // Name metadata itself has no Note edit-snapshot precondition.
    if (type == SV_TD_NOTE_GROUP && !sv_memory_readable(object, SV_GROUP_ACCESS_BYTES)) {
        call.status = SV_ERR_INVALID_ARG; return;
    }
    if (call.track_mixer) {
        object = cast(static_cast<char*>(object) + SV_TRACK_FIELD_MIXER, 0,
                      reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                      reinterpret_cast<const void*>(SV_TD_MIXER), 0);
        type = SV_TD_MIXER;
    }
    if (type == SV_TD_MIXER) {
        if (!object || !sv_memory_readable(object, SV_MIXER_ACCESS_BYTES)) {
            call.status = SV_ERR_INVALID_ARG; return;
        }
        // C11CF0 would replace/delete an existing owned edit snapshot.
        if (*reinterpret_cast<void* const*>(static_cast<const char*>(object) + SV_MIXER_FIELD_UNDO_STATE)) {
            call.status = SV_ERR_NOT_READY; return;
        }
    }
    if((call.voice || call.database) && type==SV_TD_TRACK) {
        object=cast(static_cast<char*>(object)+SV_TRACK_FIELD_MAIN_REF,0,
                    reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),reinterpret_cast<const void*>(SV_TD_GROUP_REF),0);
        type=SV_TD_GROUP_REF;
    }
    if((call.voice || call.database) && (!object || !sv_memory_readable(object,SV_REF_ACCESS_BYTES))){call.status=SV_ERR_INVALID_ARG;return;}
    if(call.voice && call.voice->vdbUri[0]) {
        sv_database_desc_t database{};
        call.status=sv_group_ref_get_database(static_cast<sv_group_ref_t*>(object),&database);
        if(call.status!=SV_OK)return;
        if(std::strcmp(database.name,call.voice->vdbUri)){call.status=SV_ERR_INVALID_ARG;return;}
    }
    if (call.type == SV_TD_NOTE && !sv_memory_readable(object, SV_NOTE_ACCESS_BYTES)) {
        call.status = SV_ERR_INVALID_ARG; return;
    }
    /* RV timeaxis-crud-v1: model inspection belongs to this GUI owner.
     * Official tempo recomputation also reads origin beyond the getter span.
     * LIVE live-v2/extension-v1: all four actual C exports; cold wiring,
     * implicit finish/explicit retention, BOOL/VOID, real history/notify.
     * Two explicit setters each retain this existing per-call undo boundary;
     * sessions do not imply one combined undo transaction. */
    if (call.type == SV_TD_TIMEAXIS && !sv_memory_readable(object, SV_TIMEAXIS_MUTATION_ACCESS_BYTES)) {
        call.status = SV_ERR_INVALID_ARG; return;
    }
    if (type == SV_TD_TIMEAXIS && call.method &&
        (!std::strcmp(call.method, "TimeAxis.removeTempoMark") || !std::strcmp(call.method, "TimeAxis.removeMeasureMark"))) {
        /* Build131585 last-mark boundary: cores allow an empty list, while
         * official get*MarkAt -> descriptor builders dereference NULL then.
         * Preserve a complete axis before starting history/notifications.
         * Do not turn an absent-key no-op into a last-mark refusal.
         * Evidence: timeaxis-final/static; UI also disables origin deletion. */
        const bool meter = !std::strcmp(call.method, "TimeAxis.removeMeasureMark");
        if (!call.values || call.count != 1 || call.values[0].tag != (meter ? SV_THUNK_TAG_NUMBER : SV_THUNK_TAG_INT64)) {
            call.status = SV_ERR_INVALID_ARG; return;
        }
        const auto bytes = static_cast<const char*>(object);
        const int32_t marks = *reinterpret_cast<const int32_t*>(bytes + (meter ? SV_TA_FIELD_METER_COUNT : SV_TA_FIELD_TEMPO_COUNT));
        if (marks < 0) { call.status = SV_ERR_NOT_READY; return; }
        if (marks == 1) {
            auto array = *reinterpret_cast<void* const* const*>(bytes + (meter ? SV_TA_FIELD_METER_ARRAY : SV_TA_FIELD_TEMPO_ARRAY));
            if (!sv_memory_readable(array, sizeof(*array)) || !sv_memory_readable(array[0], meter ? sizeof(SvHostMeterMark) : sizeof(SvHostTempoMark))) {
                call.status = SV_ERR_NOT_READY; return;
            }
            const bool exists = meter
                ? static_cast<const SvHostMeterMark*>(array[0])->measure == sv_thunk_number_value(&call.values[0])
                : static_cast<const SvHostTempoMark*>(array[0])->blick == static_cast<int64_t>(call.values[0].value);
            if (exists) { call.status = SV_ERR_NOT_READY; return; }
        }
    }
    const bool automation = type == SV_TD_AUTOMATION;
    const bool note_collection = call.note_argument || call.note_index >= 0;
    void* note_argument = nullptr;
    int32_t note_count = 0;
    if (note_collection) {
        if (type != SV_TD_NOTE_GROUP || !sv_memory_readable(object, SV_GROUP_ACCESS_BYTES)) {
            call.status = SV_ERR_INVALID_ARG; return;
        }
        if (*reinterpret_cast<const int32_t*>(static_cast<const char*>(object) + SV_GROUP_FIELD_UNFINISHED_EDITS)) {
            call.status = SV_ERR_NOT_READY; return;
        }
        note_count = *reinterpret_cast<const int32_t*>(static_cast<const char*>(object) + SV_GROUP_FIELD_NOTE_COUNT);
        if (note_count < 0) { call.status = SV_ERR_NOT_READY; return; }
        if (call.note_argument) {
            if (!sv_is_host_object(call.note_argument, sizeof(uintptr_t))) { call.status = SV_ERR_NULL_PTR; return; }
            note_argument = cast(call.note_argument, 0, reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                                 reinterpret_cast<const void*>(SV_TD_NOTE), 0);
            if (!note_argument || !sv_memory_readable(note_argument, SV_NOTE_ACCESS_BYTES)) {
                call.status = SV_ERR_INVALID_ARG; return;
            }
            // BB0CE0 requires primary slot1 true. D9B110 tests this provider.
            if (*reinterpret_cast<void* const*>(static_cast<const char*>(note_argument) + SV_NESTED_FIELD_INDEX_PROVIDER)) {
                call.status = SV_ERR_INVALID_ARG; return;
            }
            if (note_count == INT32_MAX) { call.status = SV_ERR_NOT_READY; return; }
        } else if (call.note_index >= note_count) {
            call.status = SV_ERR_OUT_OF_RANGE; return;
        }
    }
    if (automation) {
        if (!sv_memory_readable(object, SV_AUTO_ACCESS_BYTES)) { call.status = SV_ERR_INVALID_ARG; return; }
        // Official add/remove edit BASE only. Refuse unfinished selections.
        const size_t counts[] = {SV_AUTO_FIELD_OVERLAY_COUNT, SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT, SV_AUTO_FIELD_WORKING_COUNT};
        for (size_t offset : counts) {
            if (*reinterpret_cast<const uint64_t*>(static_cast<const char*>(object)+offset)) {
                call.status = SV_ERR_NOT_READY; return;
            }
        }
    }
    if (type == SV_TD_GROUP_REF || type == SV_TD_NOTE || automation) {
        auto vtable = *static_cast<void***>(object);
        if (!sv_memory_readable(vtable, (SV_NESTED_SLOT_GET_PARENT + 1) * sizeof(void*)) ||
            !sv_memory_readable(vtable[SV_NESTED_SLOT_GET_PARENT], 1)) {
            call.status = SV_ERR_NOT_READY; return;
        }
        void* parent = reinterpret_cast<SvHostParentQueryFn>(vtable[SV_NESTED_SLOT_GET_PARENT])(object);
        const bool note = call.type == SV_TD_NOTE || automation;
        void* raw_parent = parent;
        parent = cast(parent, 0, reinterpret_cast<const void*>(SV_TD_PARENT_OBJECT),
                      reinterpret_cast<const void*>(note ? SV_TD_NOTE_GROUP : SV_TD_TRACK), 0);
        if (automation && raw_parent && !parent) { call.status = SV_ERR_INVALID_ARG; return; }
        if (call.required_parent) {
            if (!sv_is_host_object(call.required_parent, sizeof(uintptr_t))) { call.status = SV_ERR_NULL_PTR; return; }
            void* required = cast(call.required_parent, 0, reinterpret_cast<const void*>(SV_TD_NESTED_OBJECT),
                                  reinterpret_cast<const void*>(SV_TD_NOTE_GROUP), 0);
            if (!required || required != parent) { call.status = SV_ERR_INVALID_ARG; return; }
        }
        // These host error branches require a script context; reject before entering them.
        if (parent) {
            const size_t offset = note ? SV_GROUP_FIELD_UNFINISHED_EDITS : SV_TRACK_FIELD_UNFINISHED_EDITS;
            if (!sv_memory_readable(parent, offset + sizeof(int32_t)) ||
                *reinterpret_cast<const int32_t*>(static_cast<const char*>(parent) + offset)) {
                call.status = SV_ERR_NOT_READY; return;
            }
        }
    }
    const SvThunkTableEntry* entry = nullptr;
    if(!call.database) {
        for (int i = 0; i < sv_thunk_table_count; i++) {
            if (std::strcmp(sv_thunk_tables[i].name, call.method) == 0) { entry = &sv_thunk_tables[i]; break; }
        }
        if (!entry) { call.status = SV_ERR_UNSUPPORTED; return; }
        // Verified inclusive ranges also admit fixed C calls: Automation.remove
        // accepts1..2 while the public point-index API supplies one resolved key.
        if (!sv_thunk_arity_known_accepts(entry, call.count)) { call.status = SV_ERR_INVALID_ARG; return; }
    }
    const bool own_session = !sv_session_is_active();
    call.status = sv_session_begin();
    if (call.status != SV_OK) return;
    const SessionFinish finish(own_session, call.status);
    if (!sv_memory_readable(g_sessionEnv, SV_ENV_FIELD_DOCUMENT + sizeof(void*))) {
        call.status = SV_ERR_NOT_READY; return;
    }
    if (!*reinterpret_cast<void**>(static_cast<char*>(g_sessionEnv) + SV_ENV_FIELD_DOCUMENT)) {
        call.status = sv_session_wire();
        if (call.status != SV_OK) return;
    }
    SvThunkVar resolved_argument{};
    const SvThunkVar* values = call.values;
    if (call.note_index >= 0) {
        // sv_thunk_invoke admits only the verified Lua env (index base1).
        // Preserve C's zero-based index and avoid int32 overflow in +1.
        resolved_argument = {SV_THUNK_TAG_INT64, static_cast<uintptr_t>(static_cast<int64_t>(call.note_index) + 1)};
        values = &resolved_argument;
    }
    if (automation) {
        if (call.automation_index >= 0) {
            sv_auto_point_t point{};
            // Nested dispatch is inline on GUI: no interleaving between this
            // official sorted index lookup and the official removal.
            call.status = sv_automation_get_point(static_cast<sv_automation_t*>(object), call.automation_index, &point);
            resolved_argument = {SV_THUNK_TAG_INT64, static_cast<uintptr_t>(point.blick)};
            values = &resolved_argument;
        } else if (!std::strcmp(call.method, "Automation.add")) {
            double value;
            std::memcpy(&value, &values[1].value, sizeof(value));
            call.status = host_automation_validate_value(static_cast<sv_automation_t*>(object), value);
        }
        if (call.status != SV_OK) return;
    }
    // BA9210 only posts a changed-value notification; it owns no history
    // action. Do not alter the caller's next-action transaction boundary.
    const bool bounced = type == SV_TD_TRACK && call.method && !std::strcmp(call.method, "Track.setBounced");
    // Transport seek posts its own typed event; it is not a model undo action.
    // Preserve an explicit caller's next-action transaction boundary.
    sv_project_t* project = bounced || playback_seek ? nullptr : sv_get_current_project();
    if(call.database && !project){call.status=SV_ERR_NOT_READY;return;}
    if (project && call.start_transaction) call.status = sv_project_new_undo_record(project);
    if (call.status != SV_OK) return;
    if(call.database) {
        // All fallible SDK checks precede native ownership construction. C0F490
        // consumes every input even for equal values; do not release them again.
        const auto& desc=*call.database;
        const char* fields[SV_DB_FIELDS]={desc.name,desc.language,desc.phoneset,
            desc.language_override,desc.phoneset_override,desc.backend,desc.version};
        uintptr_t native[SV_DB_FIELDS]={};
        for(int i=0;i<SV_DB_FIELDS;i++)
            reinterpret_cast<SvHostUtf8StringCtorFn>(SV_VA_JUCE_STRING_FROM_UTF8)(&native[i],fields[i]);
        reinterpret_cast<SvHostDatabaseSetterFn>(SV_VA_REF_SET_DB_DESC)(object,native,1);
        call.status=SV_OK;
        return;
    }
    SvThunkVar self{}, result{};
    if (note_argument) {
        // Successful official add unwraps both objects without copying their
        // Vars; separate borrowed shells remain alive for this entire call.
        call.status = sv_thunk_invoke_object_method(reinterpret_cast<const void*>(entry->table), object, note_argument, &result);
    } else {
        call.status = sv_thunk_wrap_object(&self, object);
        if (call.status != SV_OK) return;
        call.status = call.voice
            ? sv_thunk_invoke_voice_fields(reinterpret_cast<const void*>(entry->table),&self,call.voice,call.voice_mask,&result)
            : sv_thunk_invoke(reinterpret_cast<const void*>(entry->table), &self, values, call.count, &result);
    }
    // Removal booleans describe whether a mark existed; the C API permits a no-op.
    // Automation.add false can describe a successful existing-key update.
    const bool boolean_result = std::strcmp(call.method, "TimeAxis.removeTempoMark") == 0
                             || std::strcmp(call.method, "TimeAxis.removeMeasureMark") == 0
                             || std::strcmp(call.method, "Automation.add") == 0
                             || std::strcmp(call.method, "Automation.remove") == 0;
    const uintptr_t expected = note_argument ? SV_THUNK_TAG_NUMBER : boolean_result ? SV_THUNK_TAG_BOOL : SV_THUNK_TAG_VOID;
    if (call.status == SV_OK && result.tag != expected) call.status = SV_ERR_INTERNAL;
    if (call.status == SV_OK && note_argument) {
        const int32_t index = sv_thunk_number_value(&result);
        if (index < 1 || index > note_count + 1) call.status = SV_ERR_INTERNAL;
        else call.status = host_created_note_discard(static_cast<sv_note_t*>(note_argument));
    }
    const sv_error_t cleanup = sv_thunk_native_release(&result);
    if (call.status == SV_OK) call.status = cleanup;
}
} // namespace

sv_error_t host_playback_control(sv_playback_t* playback, bool play) {
    if (!playback) return SV_ERR_NULL_PTR;
    PlaybackControlCall call{playback, play, SV_ERR_NOT_READY};
    return sv_run_on_main_thread(playback_control_main, &call) ? call.status : SV_ERR_NOT_READY;
}

static sv_error_t set_values(void* object, const char* method, uintptr_t type, const SvThunkVar* values, int count,
                             void* required_parent) {
    if (!object) return SV_ERR_NULL_PTR;
    if (!values || count <= 0) return SV_ERR_INVALID_ARG;
    for (int i = 0; i < count; i++) {
        if (values[i].tag == SV_THUNK_TAG_STRING &&
            (!values[i].value || !MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                reinterpret_cast<const char*>(values[i].value), -1, nullptr, 0))) return SV_ERR_INVALID_ARG;
    }
    HostSetter call{object, method, type, values, count, required_parent, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

sv_error_t host_set_values(void* object, const char* method, uintptr_t type, const SvThunkVar* values, int count) {
    return set_values(object, method, type, values, count, nullptr);
}

/* RV name-setters-v1/static-v1..v4: preserve NULL-as-empty and borrowed
 * caller UTF8 lifetime through synchronous GUI dispatch. The existing thunk
 * owner constructs native Strings; the official closure/core consumes its
 * own String conversion. Shared owner validates adjusted type/span before
 * session/history, requires VOID, and finishes only its implicit session.
 * INDIRECT LIVE name-setters-v1/live-v1,shared-live-v1 and independent raw
 * replays: actual worker C, Track/main/library/shared Groups, input poison/
 * free, cold/implicit/explicit retention, equal history and full restoration.
 * All11 colors preserved. No raw-core call or arbitrary lifetime proof. */
sv_error_t host_set_name(void* object, const char* name, uintptr_t type) {
    const char* method = type == SV_TD_TRACK ? "Track.setName" : type == SV_TD_NOTE_GROUP ? "NoteGroup.setName" : nullptr;
    if (!method) return SV_ERR_INVALID_ARG;
    const SvThunkVar value{SV_THUNK_TAG_STRING, reinterpret_cast<uintptr_t>(name ? name : "")};
    return host_set_values(object, method, type, &value, 1);
}

/* RV mixer-setters-v1: private entry for the two public Track boolean
 * setters. Static snapshot/history/VOID contract; production boundary tests
 * cover adjusted Track->Mixer, span/pending, one GUI dispatch and cleanup.
 * INDIRECT LIVE mixer-setters-v1/live-v1 + live-replay-v1: actual worker C
 * mute/solo, changed/equal history, undo/redo/undo and all26FX preservation.
 * boolean-live-v1/boolean-replay-v1 adds explicit forward/reverse mute/solo
 *4 C writes/12 history steps. Real pending/foreign/stale/lifetime unproved. */
sv_error_t host_set_track_mixer_value(sv_track_t* track, const char* method, const SvThunkVar* value) {
    if (!track) return SV_ERR_NULL_PTR;
    HostSetter call{track, method, SV_TD_TRACK, value, 1, nullptr, SV_ERR_NOT_READY};
    call.track_mixer = true;
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

/* RV note-collection-setters-v1/static-v1..v7: Group/Note adjustment,
 * detached/pending/bounds, owned result and factory transfer share set_main.
 * No direct core call or raw model write. INDIRECT LIVE live-v2/live-replay-v1:
 * 6 changes/16 history/8 refusals, existing/empty/sole-child cases, UTF8,
 * implicit/explicit session and full restored Note content pass. Real pending,
 * arbitrary stale/foreign, equal sort keys and atomic ownership not proved. */
sv_error_t host_add_note(sv_note_group_t* group, sv_note_t* note) {
    if (!group || !note) return SV_ERR_NULL_PTR;
    HostSetter call{group, "NoteGroup.addNote", SV_TD_NOTE_GROUP, nullptr, 1, nullptr, SV_ERR_NOT_READY};
    call.note_argument = note;
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

namespace {
struct AddNotes {
    sv_note_group_t* group;
    sv_note_t* const* notes;
    int count, added;
    sv_error_t status;
};
void add_notes_main(void* parameter) {
    auto& batch = *static_cast<AddNotes*>(parameter);
    if (!sv_session_is_active()) return;
    for (int i = 0; i < batch.count; ++i) {
        if (!batch.notes[i]) { batch.status = SV_ERR_NULL_PTR; return; }
        const int before = sv_note_group_get_num_notes_direct(batch.group);
        HostSetter call{batch.group, "NoteGroup.addNote", SV_TD_NOTE_GROUP, nullptr, 1, nullptr, SV_ERR_NOT_READY};
        call.note_argument = batch.notes[i];
        call.start_transaction = i == 0;
        set_main(&call);
        batch.status = call.status;
        if (call.status == SV_OK) { ++batch.added; continue; }
        // Result decoding / wrapper release can fail after the host inserted.
        // Inspect the count on GUI before reporting the actual prefix.
        const int after = sv_note_group_get_num_notes_direct(batch.group);
        if (before >= 0 && before < INT_MAX && after == before + 1) ++batch.added;
        return;
    }
}
}

sv_error_t host_add_notes(sv_note_group_t* group, sv_note_t* const* notes, int count, int* added) {
    if (!added) return SV_ERR_NULL_PTR;
    *added = 0;
    if (!group || !notes) return SV_ERR_NULL_PTR;
    if (count <= 0) return SV_ERR_INVALID_ARG;
    AddNotes batch{group, notes, count, 0, SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(add_notes_main, &batch)) return SV_ERR_NOT_READY;
    *added = batch.added;
    return batch.status;
}

sv_error_t host_remove_note(sv_note_group_t* group, int index) {
    if (!group) return SV_ERR_NULL_PTR;
    if (index < 0) return SV_ERR_INVALID_ARG;
    HostSetter call{group, "NoteGroup.removeNote", SV_TD_NOTE_GROUP, nullptr, 1, nullptr, SV_ERR_NOT_READY};
    call.note_index = index;
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

sv_error_t host_remove_automation_point(sv_automation_t* curve, int index) {
    /* RV LIVE automation-setters-v1/live-v1/sdk-replay-v1: worker calls,
     * GUI lookup+mutation,3 sorted deletion positions,typed bounds and
     * history; shared implicit/explicit owner verified by add/remove matrix.
     * Staging/pending/adjusted boundary cases here remain isolated evidence. */
    if (!curve) return SV_ERR_NULL_PTR;
    if (index < 0) return SV_ERR_INVALID_ARG;
    HostSetter call{curve, "Automation.remove", SV_TD_AUTOMATION, nullptr, 1, nullptr, SV_ERR_NOT_READY};
    call.automation_index = index;
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}

/* RV note-numeric-setters-v1: extend the existing scalar-call owner with an
 * optional explicit parent assertion. All raw-object reads and casts, parent
 * equality/pending guards and official invocation stay on the GUI thread.
 * LIVE live-v2/verification-live-v1:17 successful C writes,51 history steps,
 *44 rejections; cold env+8 wiring and explicit-session retention checked.
 * Existing shared self-wrapper remains non-reentrant; this is not generic
 * nested-callback/lifetime or other scalar method parity evidence.
 * RV note-text-setters-v1/live-v4/verification-live-v2 adds four text callers,
 *19 writes/24 rejects/51 history steps, UTF-8 ownership/caller-buffer clearing
 * and explicit actual-parent assertion through this same owner. */
sv_error_t host_set_note_value(sv_note_t* note, sv_note_group_t* group, const char* method, const SvThunkVar* value) {
    return set_values(note, method, SV_TD_NOTE, value, 1, group);
}

sv_error_t host_set_ref_offset(sv_group_ref_t* ref, int64_t value, bool pitch) {
    const SvThunkVar argument{SV_THUNK_TAG_INT64, static_cast<uintptr_t>(value)};
    return host_set_values(ref, pitch ? "NoteGroupReference.setPitchOffset" : "NoteGroupReference.setTimeOffset",
                           SV_TD_GROUP_REF, &argument, 1);
}

/* RV voice-setters-v1: replaces the disproved mainRef-only raw algorithm.
 * Actual Ref/Track RTTI, parent/pending, identity assertion, session ownership
 * and official setVoice closure all share set_main on GUI. LIVE build131585
 * voice-setters-v1/live-v2 + sdk-replay-v2: all four public APIs,14 writes,
 * 13 refusals,42 undo/redo steps and implicit/explicit sessions. Track maps to
 * mainRef within GUI; Ref includes extra indices. Real pending rejection is
 * isolated-test covered here; arbitrary stale/foreign receivers remain unproved. */
static sv_error_t set_voice(void* object,bool track,const sv_voice_info_t* voice,uint32_t mask) {
    if(!object||!voice)return SV_ERR_NULL_PTR;
    sv_error_t status=sv_voice_fields_validate(voice,mask);
    if(status!=SV_OK)return status;
    if(voice->vdbUri[0]&&!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,voice->vdbUri,-1,nullptr,0))return SV_ERR_INVALID_ARG;
    const sv_voice_info_t copy=*voice;
    HostSetter call{object,"NoteGroupReference.setVoice",track?SV_TD_TRACK:SV_TD_GROUP_REF,
                    nullptr,1,nullptr,SV_ERR_NOT_READY,&copy,mask};
    if(!sv_run_on_main_thread(set_main,&call))return SV_ERR_NOT_READY;
    return call.status;
}
sv_error_t host_set_voice_params(sv_group_ref_t* ref,const sv_voice_info_t* voice,uint32_t mask) {
    return set_voice(ref,false,voice,mask);
}
sv_error_t host_set_track_voice_params(sv_track_t* track,const sv_voice_info_t* voice,uint32_t mask) {
    return set_voice(track,true,voice,mask);
}

/* RV database-setters-v1/static-v1,v2: bounded caller copy; all receiver,
 * Track->mainRef, real parent/pending, session and native ownership operations
 * share set_main on GUI. Native core records its own action/event; do not add
 * a Note or acoustic bracket. LIVE live-v1/sdk-replay-v1:4 C binds via Track,
 * main/extra Ref,8 no-ops,12 history steps,20 refusals, caller overwrite and
 * explicit/implicit sessions. Pending rejection/dispatch/setup failures and
 * adjusted receivers are isolated-test covered, not arbitrary live lifetime. */
static sv_error_t bind_database(void* object,bool track,const sv_database_desc_t* desc) {
    if(!object||!desc)return SV_ERR_NULL_PTR;
    const sv_database_desc_t copy=*desc;
    sv_error_t status=sv_database_desc_validate(&copy);
    if(status!=SV_OK)return status;
    const char* fields[SV_DB_FIELDS]={copy.name,copy.language,copy.phoneset,copy.language_override,
                                    copy.phoneset_override,copy.backend,copy.version};
    for(int i=0;i<SV_DB_FIELDS;i++)
        if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,fields[i],-1,nullptr,0))return SV_ERR_INVALID_ARG;
    HostSetter call{object,nullptr,track?SV_TD_TRACK:SV_TD_GROUP_REF,nullptr,0,nullptr,SV_ERR_NOT_READY,
                    nullptr,0,&copy};
    if (!sv_run_on_main_thread(set_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}
sv_error_t host_bind_database(sv_group_ref_t* ref,const sv_database_desc_t* desc) {
    return bind_database(ref,false,desc);
}
sv_error_t host_bind_track_database(sv_track_t* track,const sv_database_desc_t* desc) {
    return bind_database(track,true,desc);
}
