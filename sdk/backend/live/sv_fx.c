/* Full-fidelity public FX snapshot through the official owned result.
 * RV build131585 fx-sdk-v1/static-v1,static-v2: zero-arg official closure;
 * builder emits 4 dictionaries, exactly 3 filters, clean/hall/room strings.
 * Compose existing GUI/session/thunk ownership operations. No DSP offsets,
 * JSON bridge caps, model writes or legacy-struct projection. */
/* RV LIVE fx-sdk-v1/sdk-live-v4: 112 exported C worker calls, full sample and
 * FX-only variations; GUI14388/native result and26 public scalar fields match
 * file. Cold begin/wire, NULL/wrong-type, guards/retention pass. No setter,
 * audio, deletion or edit-overlay proof. verification-live-v1:6519 checks. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <string.h>
#include "../../core/sv_fx_contract.h"
#define FX_TREE_INTERN(name) sv_thunk_intern_id(name)
#define FX_TREE_RELEASE(key) ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(key)
#include "sv_fx_input.h"
#undef FX_TREE_INTERN
#undef FX_TREE_RELEASE

typedef struct {
    sv_mixer_t* mixer;
    sv_fx_params_v2_t value;
    sv_error_t status;
} FxRead;

/* This decoder is specific to the complete FX schema. All child values borrow
 * from the single outer owner; never release an entry/array element itself.
 * Reject missing/extra/duplicate keys so future schema drift cannot be silently
 * presented as a complete snapshot. Exact keys need only short ASCII reads. */
static bool fx_key(const char* actual, const char* expected) {
    for (size_t i = 0; i <= strlen(expected); i++) {
        if (!sv_memory_readable(actual + i, 1) || actual[i] != expected[i]) return false;
    }
    return true;
}

static bool fx_object(const SvThunkVar* value, const char* const* keys, int count, SvThunkVar* fields) {
    if (value->tag != SV_THUNK_TAG_OBJECT ||
        !sv_memory_readable((void*)value->value, SV_WRAPPER_ACCESS_BYTES)) return false;
    const SvThunkRawWrapper* object = (const SvThunkRawWrapper*)value->value;
    if (object->vt != SV_VA_WRAPPER_VT || object->count != count || object->capacity < count ||
        !sv_memory_readable((void*)object->entries, (size_t)count * sizeof(SvThunkEntry))) return false;
    const SvThunkEntry* entries = (const SvThunkEntry*)object->entries;
    for (int k = 0; k < count; k++) {
        int matches = 0;
        for (int i = 0; i < count; i++) {
            if (entries[i].id && fx_key((const char*)entries[i].id, keys[k])) {
                fields[k] = (SvThunkVar){entries[i].tag, entries[i].value};
                matches++;
            }
        }
        if (matches != 1) return false;
    }
    return true;
}

static bool fx_double(const SvThunkVar* value, double* out) {
    if (value->tag != SV_THUNK_TAG_DOUBLE) return false;
    memcpy(out, &value->value, sizeof(*out));
    return true;
}

static bool fx_enabled(const SvThunkVar* value, bool* out) {
    if (value->tag != SV_THUNK_TAG_BOOL) return false;
    *out = (uint8_t)value->value != 0;
    return true;
}

static bool fx_decode(const SvThunkVar* result, sv_fx_params_v2_t* out) {
    static const char* const root_keys[] = {"room", "postRoomEq", "compressor", "reverb"};
    static const char* const room_keys[] = {"enabled", "positionX", "positionY", "size", "reflectionGain"};
    static const char* const eq_keys[] = {"enabled", "filters", "lowShelf"};
    static const char* const filter_keys[] = {"freq", "gain", "q"};
    static const char* const shelf_keys[] = {"freq", "gain"};
    static const char* const comp_keys[] = {"enabled", "attack", "ratio", "threshold"};
    static const char* const reverb_keys[] = {"enabled", "type", "preDelay", "decay", "dryWetRatio"};
    SvThunkVar root[4], room[5], eq[3], shelf[2], comp[4], reverb[5];
    if (!fx_object(result, root_keys, 4, root) ||
        !fx_object(&root[0], room_keys, 5, room) ||
        !fx_object(&root[1], eq_keys, 3, eq) ||
        !fx_object(&root[2], comp_keys, 4, comp) ||
        !fx_object(&root[3], reverb_keys, 5, reverb) ||
        !fx_object(&eq[2], shelf_keys, 2, shelf) ||
        !fx_enabled(&room[0], &out->room.enabled) ||
        !fx_double(&room[1], &out->room.positionX) ||
        !fx_double(&room[2], &out->room.positionY) ||
        !fx_double(&room[3], &out->room.size) ||
        !fx_double(&room[4], &out->room.reflectionGain) ||
        !fx_enabled(&eq[0], &out->postRoomEq.enabled) ||
        !fx_double(&shelf[0], &out->postRoomEq.lowShelf.freq) ||
        !fx_double(&shelf[1], &out->postRoomEq.lowShelf.gain) ||
        !fx_enabled(&comp[0], &out->compressor.enabled) ||
        !fx_double(&comp[1], &out->compressor.attack) ||
        !fx_double(&comp[2], &out->compressor.ratio) ||
        !fx_double(&comp[3], &out->compressor.threshold) ||
        !fx_enabled(&reverb[0], &out->reverb.enabled) ||
        !fx_double(&reverb[2], &out->reverb.preDelay) ||
        !fx_double(&reverb[3], &out->reverb.decay) ||
        !fx_double(&reverb[4], &out->reverb.dryWetRatio)) return false;

    if (eq[1].tag != SV_THUNK_TAG_ARRAY ||
        !sv_memory_readable((void*)eq[1].value, SV_ARRAY_ACCESS_BYTES)) return false;
    const int32_t count = *(const int32_t*)(eq[1].value + SV_ARRAY_FIELD_COUNT);
    const SvThunkVar* filters = *(const SvThunkVar**)(eq[1].value + SV_ARRAY_FIELD_ELEMENTS);
    if (count != SV_FX_EQ_FILTER_COUNT ||
        !sv_memory_readable(filters, sizeof(SvThunkVar) * SV_FX_EQ_FILTER_COUNT)) return false;
    for (int i = 0; i < SV_FX_EQ_FILTER_COUNT; i++) {
        SvThunkVar filter[3];
        if (!fx_object(&filters[i], filter_keys, 3, filter) ||
            !fx_double(&filter[0], &out->postRoomEq.filters[i].freq) ||
            !fx_double(&filter[1], &out->postRoomEq.filters[i].gain) ||
            !fx_double(&filter[2], &out->postRoomEq.filters[i].q)) return false;
    }
    if (reverb[1].tag != SV_THUNK_TAG_STRING || !reverb[1].value) return false;
    const char* type = (const char*)reverb[1].value;
    if (fx_key(type, "clean")) out->reverb.type = SV_FX_REVERB_CLEAN;
    else if (fx_key(type, "hall")) out->reverb.type = SV_FX_REVERB_HALL;
    else if (fx_key(type, "room")) out->reverb.type = SV_FX_REVERB_ROOM;
    else return false;
    return true;
}

static void fx_read_main(void* parameter) {
    FxRead* call = (FxRead*)parameter;
    if (!sv_is_host_object(call->mixer, sizeof(uintptr_t))) { call->status = SV_ERR_INVALID_ARG; return; }
    void* mixer = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(call->mixer, 0,
                         (void*)SV_TD_NESTED_OBJECT, (void*)SV_TD_MIXER, 0);
    if (!mixer) { call->status = SV_ERR_INVALID_ARG; return; }
    const SvThunkTableEntry* entry = NULL;
    for (int i = 0; i < sv_thunk_table_count; i++)
        if (!strcmp(sv_thunk_tables[i].name, "TrackMixer.getFxParams")) { entry = &sv_thunk_tables[i]; break; }
    if (!sv_thunk_arity_is_exact(entry, 0)) { call->status = SV_ERR_UNSUPPORTED; return; }
    if (!sv_session_env()) {
        call->status = sv_session_begin();
        if (call->status != SV_OK) return;
    }
    void* env = sv_session_env();
    if (!sv_memory_readable(env, SV_ENV_FIELD_DOCUMENT + sizeof(uintptr_t))) {
        call->status = SV_ERR_NOT_READY; return;
    }
    if (!*(void**)((uintptr_t)env + SV_ENV_FIELD_DOCUMENT)) {
        call->status = sv_session_wire();
        if (call->status != SV_OK) return;
    }
    SvThunkVar self = {0}, result = {0};
    call->status = sv_thunk_wrap_object(&self, mixer);
    if (call->status != SV_OK) return;
    call->status = sv_thunk_invoke((void*)entry->table, &self, NULL, 0, &result);
    if (call->status == SV_OK && !fx_decode(&result, &call->value)) call->status = SV_ERR_INTERNAL;
    sv_error_t cleanup = sv_thunk_native_release(&result);
    if (call->status == SV_OK) call->status = cleanup;
}

sv_error_t sv_mixer_get_fx_params_v2(sv_mixer_t* mixer, sv_fx_params_v2_t* out_params) {
    if (!mixer || !out_params) return SV_ERR_NULL_PTR;
    FxRead call = {.mixer = mixer, .status = SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(fx_read_main, &call)) return SV_ERR_NOT_READY;
    if (call.status == SV_OK) *out_params = call.value;
    return call.status;
}

/* Only call-local DynamicObjects are built here. The shared setter owner
 * performs GUI type/pending checks, native undo, owned result cleanup and
 * implicit-session finish; the official closure owns prepare/commit/dirty.
 * Full tree borrow/copy semantics: fx-setters-v1/tree-setter-replay-v1.
 * Build131585 complete BODY/table byte recheck: fx-public/static.
 * SCOPED LIVE fx-public/live: exported worker C full/endpoint/equal writes,
 * official/C readback, history, refusals, session ownership and full restore.
 * No arbitrary stale/pending lifecycle or audible DSP proof. */
static void fx_write_main(void* parameter) {
    FxRead* call = parameter;
    const sv_fx_params_v2_t* p = &call->value;
    const double values[FX_TREE_FIELDS] = {
        p->room.enabled, p->room.positionX, p->room.positionY, p->room.size, p->room.reflectionGain,
        p->postRoomEq.enabled,
        p->postRoomEq.filters[0].freq, p->postRoomEq.filters[0].gain, p->postRoomEq.filters[0].q,
        p->postRoomEq.filters[1].freq, p->postRoomEq.filters[1].gain, p->postRoomEq.filters[1].q,
        p->postRoomEq.filters[2].freq, p->postRoomEq.filters[2].gain, p->postRoomEq.filters[2].q,
        p->postRoomEq.lowShelf.freq, p->postRoomEq.lowShelf.gain,
        p->compressor.enabled, p->compressor.attack, p->compressor.ratio, p->compressor.threshold,
        p->reverb.enabled, p->reverb.type, p->reverb.preDelay, p->reverb.decay, p->reverb.dryWetRatio
    };
    FxInputTree tree;
    if (fx_tree_build(&tree, values, FX_TREE_ALL_FIELDS)) {
        const SvThunkVar argument = {SV_THUNK_TAG_OBJECT, (uintptr_t)&tree.nodes[0]};
        call->status = host_set_values(call->mixer, "TrackMixer.setFxParams", SV_TD_MIXER, &argument, 1);
    } else call->status = SV_ERR_NOT_READY;
    fx_tree_clear(&tree);
}

sv_error_t sv_mixer_set_fx_params_v2(sv_mixer_t* mixer, const sv_fx_params_v2_t* in_params) {
    if (!mixer || !in_params) return SV_ERR_NULL_PTR;
    FxRead call = {.mixer = mixer, .value = *in_params, .status = SV_ERR_NOT_READY};
    const sv_error_t validation = sv_fx_validate(&call.value);
    if (validation != SV_OK) return validation;
    if (!sv_run_on_main_thread(fx_write_main, &call)) return SV_ERR_NOT_READY;
    return call.status;
}
