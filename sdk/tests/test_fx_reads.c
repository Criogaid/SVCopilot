/* Compile the actual complete FX reader. These disposable host-boundary stubs
 * prove decoding/errors/ownership sequencing; real-host evidence is separate. */
#include "sv_internal.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "../backend/live/sv_fx.c"

static int failed, invocations, releases, begins, wires, wraps;
static bool on_main, dispatch_enabled = true, have_env, adjusted;
static sv_error_t begin_status, wire_status, invoke_status, cleanup_status, wrap_status;
static uintptr_t object[16], wrong[16], vtable[16], environment[24];
static SvThunkRawWrapper objects[10];
static SvThunkEntry entries[10][5];
static struct { uintptr_t vt, refs; SvThunkVar* values; int32_t capacity, count; } filters;
static SvThunkVar filter_values[SV_FX_EQ_FILTER_COUNT];
static SvThunkVar native_root;
static int malformed;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failed++; } } while (0)

static SvThunkVar num(double value) {
    SvThunkVar result = {SV_THUNK_TAG_DOUBLE, 0};
    memcpy(&result.value, &value, sizeof(value)); return result;
}
static SvThunkVar flag(bool value) { return (SvThunkVar){SV_THUNK_TAG_BOOL, value}; }
static SvThunkVar dictionary(int index, int count, const char* const* keys, SvThunkVar* values) {
    objects[index] = (SvThunkRawWrapper){SV_VA_WRAPPER_VT, 1, (uintptr_t)entries[index], count, count};
    /* Reverse insertion order to exercise key lookup, not index-based decode. */
    for (int k = 0; k < count; k++)
        entries[index][count-1-k] = (SvThunkEntry){(uintptr_t)keys[k], values[k].tag, values[k].value};
    return (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)&objects[index]};
}
static void make_result(void) {
    const char* room[] = {"enabled", "positionX", "positionY", "size", "reflectionGain"};
    SvThunkVar rv[] = {flag(true), num(0.125), num(-0.5), num(23), num(-4.25)};
    SvThunkVar room_value = dictionary(0, 5, room, rv);
    const char* filter[] = {"freq", "gain", "q"};
    for (int i = 0; i < SV_FX_EQ_FILTER_COUNT; i++) {
        SvThunkVar v[] = {num(125*(i+1)), num(-0.25+i), num(0.5+0.125*i)};
        filter_values[i] = dictionary(1+i, 3, filter, v);
    }
    filters.values = filter_values; filters.capacity = filters.count = SV_FX_EQ_FILTER_COUNT;
    const char* shelf[] = {"freq", "gain"};
    SvThunkVar sv[] = {num(35), num(-1.5)};
    const char* eq[] = {"enabled", "filters", "lowShelf"};
    SvThunkVar ev[] = {flag(false), {SV_THUNK_TAG_ARRAY, (uintptr_t)&filters}, dictionary(4, 2, shelf, sv)};
    SvThunkVar eq_value = dictionary(5, 3, eq, ev);
    const char* comp[] = {"enabled", "attack", "ratio", "threshold"};
    SvThunkVar cv[] = {flag(true), num(0.2), num(3.5), num(-11)};
    SvThunkVar comp_value = dictionary(6, 4, comp, cv);
    const char* reverb[] = {"enabled", "type", "preDelay", "decay", "dryWetRatio"};
    const char* names[] = {"clean", "hall", "room"};
    SvThunkVar vv[] = {flag(false), {SV_THUNK_TAG_STRING, (uintptr_t)names[malformed < 0 ? -malformed : 0]},
                      num(0.015), num(2.5), num(0.75)};
    SvThunkVar reverb_value = dictionary(7, 5, reverb, vv);
    const char* root[] = {"room", "postRoomEq", "compressor", "reverb"};
    SvThunkVar ov[] = {room_value, eq_value, comp_value, reverb_value};
    native_root = dictionary(8, 4, root, ov);
    switch (malformed) {
    case 1: native_root.tag = SV_THUNK_TAG_VOID; break;
    case 2: objects[8].count = 3; break;
    case 3: entries[0][0].id = entries[0][1].id; break;
    case 4: entries[0][0].id = (uintptr_t)"newProperty"; break;
    case 5: entries[0][0].id = 1; break;
    case 6: filters.count = 2; break;
    case 7: filters.count = 4; break;
    case 8: filter_values[2].tag = SV_THUNK_TAG_ARRAY; break;
    case 9: entries[1][0].tag = SV_THUNK_TAG_NUMBER; break;
    case 10: objects[7].vt = 0; break;
    case 11: entries[7][3].value = (uintptr_t)"bogus"; break;
    case 12: entries[7][3].value = 0; break;
    case 13: entries[6][3].tag = SV_THUNK_TAG_NUMBER; break;
    case 14: objects[8].capacity = 3; break;
    case 15: objects[8].entries = 1; break;
    case 16: filters.values = (SvThunkVar*)1; break;
    case 17: entries[4][0].tag = SV_THUNK_TAG_BOOL; break;
    default: break;
    }
}

bool sv_run_on_main_thread(void (*cb)(void*), void* arg) {
    if (!dispatch_enabled) return false;
    CHECK(!on_main); on_main = true; cb(arg); on_main = false; return true;
}
void* sv_session_env(void) { CHECK(on_main); return have_env ? environment : NULL; }
sv_error_t sv_session_begin(void) {
    CHECK(on_main); begins++; have_env = begin_status == SV_OK; return begin_status;
}
sv_error_t sv_session_wire(void) {
    CHECK(on_main); wires++; environment[SV_ENV_FIELD_DOCUMENT/8] = (uintptr_t)object; return wire_status;
}
sv_error_t sv_thunk_wrap_object(SvThunkVar* out, void* raw) {
    CHECK(on_main && raw == (void*)(adjusted ? object+1 : object)); wraps++;
    *out = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)raw}; return wrap_status;
}
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self,
                          const SvThunkVar* args, int count, SvThunkVar* out) {
    CHECK(on_main && (uintptr_t)table == 0x141599090ULL && !args && !count);
    CHECK(self->value == (uintptr_t)(adjusted ? object+1 : object));
    invocations++; make_result(); *out = native_root; return invoke_status;
}
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    CHECK(on_main && value->value == (uintptr_t)&objects[8]); releases++;
    /* Host storage dies before caller receives its copy. */
    memset(entries, 0xcc, sizeof(entries)); memset(objects, 0xcc, sizeof(objects));
    *value = (SvThunkVar){0}; return cleanup_status;
}
static void* cast(void* raw, int delta, const void* source, const void* target, int flags) {
    CHECK(on_main && !delta && !flags && (uintptr_t)source == SV_TD_NESTED_OBJECT &&
          (uintptr_t)target == SV_TD_MIXER);
    return raw == object ? (adjusted ? object+1 : object) : NULL;
}
static void map_cast(void) {
    uintptr_t address = SV_VA_DYNAMIC_CAST, target = (uintptr_t)cast;
    void* page = (void*)(address & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(page, 65536, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == page);
    unsigned char jump[] = {0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
    memcpy(jump+2, &target, sizeof(target)); memcpy((void*)address, jump, sizeof(jump));
    DWORD old;
    CHECK(VirtualProtect(page, 65536, PAGE_EXECUTE_READ, &old));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}
static void rejected(sv_mixer_t* input, sv_error_t expected) {
    sv_fx_params_v2_t output, before;
    memset(&output, 0x5a, sizeof(output)); memcpy(&before, &output, sizeof(before));
    CHECK(sv_mixer_get_fx_params_v2(input, &output) == expected);
    CHECK(!memcmp(&output, &before, sizeof(output)));
}

int main(void) {
    _Static_assert(sizeof(sv_fx_params_v2_t) == 200, "public x64 C snapshot size");
    _Static_assert(offsetof(sv_fx_params_v2_t, postRoomEq) == 40 &&
                   offsetof(sv_fx_params_v2_t, compressor) == 136 &&
                   offsetof(sv_fx_params_v2_t, reverb) == 168, "public x64 C member alignment");
    _Static_assert(offsetof(SvThunkRawWrapper, entries) == 16 && sizeof(SvThunkRawWrapper) == 32,
                   "test native dictionary fixture");
    map_cast(); object[0] = wrong[0] = (uintptr_t)vtable;
    sv_mixer_t* mixer = (sv_mixer_t*)object;
    rejected(NULL, SV_ERR_NULL_PTR);
    CHECK(sv_mixer_get_fx_params_v2(mixer, NULL) == SV_ERR_NULL_PTR);
    rejected((sv_mixer_t*)wrong, SV_ERR_INVALID_ARG);
    rejected((sv_mixer_t*)1, SV_ERR_INVALID_ARG);
    CHECK(!invocations);
    dispatch_enabled = false; rejected(mixer, SV_ERR_NOT_READY); dispatch_enabled = true;
    begin_status = SV_ERR_NOT_READY; rejected(mixer, SV_ERR_NOT_READY); begin_status = SV_OK;
    wire_status = SV_ERR_INTERNAL; rejected(mixer, SV_ERR_INTERNAL); wire_status = SV_OK;
    environment[SV_ENV_FIELD_DOCUMENT/8] = 0;
    sv_fx_params_v2_t out;
    CHECK(sv_mixer_get_fx_params_v2(mixer, &out) == SV_OK);
    CHECK(begins == 2 && wires == 2 && invocations == 1 && releases == 1);
    CHECK(out.room.enabled && out.room.positionX == 0.125 && out.room.positionY == -0.5 &&
          out.room.size == 23 && out.room.reflectionGain == -4.25);
    CHECK(!out.postRoomEq.enabled && out.postRoomEq.lowShelf.freq == 35 && out.postRoomEq.lowShelf.gain == -1.5);
    for (int i = 0; i < SV_FX_EQ_FILTER_COUNT; i++)
        CHECK(out.postRoomEq.filters[i].freq == 125*(i+1) && out.postRoomEq.filters[i].gain == -0.25+i &&
              out.postRoomEq.filters[i].q == 0.5+0.125*i);
    CHECK(out.compressor.enabled && out.compressor.attack == 0.2 && out.compressor.ratio == 3.5 &&
          out.compressor.threshold == -11);
    CHECK(!out.reverb.enabled && out.reverb.type == SV_FX_REVERB_CLEAN &&
          out.reverb.preDelay == 0.015 && out.reverb.decay == 2.5 && out.reverb.dryWetRatio == 0.75);
    for (int i = 1; i <= 17; i++) { malformed = i; rejected(mixer, SV_ERR_INTERNAL); }
    for (int i = 1; i <= 2; i++) {
        malformed = -i;
        CHECK(sv_mixer_get_fx_params_v2(mixer, &out) == SV_OK && out.reverb.type == (sv_fx_reverb_type_t)i);
    }
    malformed = 0;
    invoke_status = SV_ERR_INTERNAL; rejected(mixer, SV_ERR_INTERNAL); invoke_status = SV_OK;
    cleanup_status = SV_ERR_INTERNAL; rejected(mixer, SV_ERR_INTERNAL); cleanup_status = SV_OK;
    int prior = invocations;
    wrap_status = SV_ERR_NOT_READY; rejected(mixer, SV_ERR_NOT_READY); wrap_status = SV_OK;
    CHECK(prior == invocations);
    adjusted = true;
    CHECK(sv_mixer_get_fx_params_v2(mixer, &out) == SV_OK);
    CHECK(invocations == releases && wraps == invocations+1);
    printf("FX reader: %d failures; %d invocations/%d owned releases\n", failed, invocations, releases);
    return failed != 0;
}
