/* Exercise production reference setters without loading the host. */
#include "sv_internal.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int failures, invocations, brackets, finishes;
static bool on_main, dispatch_enabled = true;
static uintptr_t reference[80], track[220], reference_vtable[16];
static unsigned char before[sizeof(reference)];
static int64_t expected;
static const char* expected_method;
static sv_error_t invoke_status = SV_OK, wrap_status = SV_OK;
static uintptr_t result_tag = SV_THUNK_TAG_VOID;
static bool lose_session;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failures++; } } while (0)

static unsigned char document[0x3000];
static uintptr_t env[24], env_vtable[16], project[16], project_vtable[16];
static void finish(void* self) { CHECK(on_main && self == env); finishes++; }
static void bracket(void* self) { CHECK(on_main && self == project); brackets++; }

bool sv_run_on_main_thread(void (*callback)(void*), void* param) {
    if (!dispatch_enabled) return false;
    on_main = true; callback(param); on_main = false;
    return true;
}
sv_error_t sv_thunk_wrap_object(SvThunkVar* self, void* raw) {
    CHECK(on_main && raw == reference);
    if (wrap_status != SV_OK) return wrap_status;
    self->tag = SV_THUNK_TAG_OBJECT; self->value = (uintptr_t)raw;
    return SV_OK;
}
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self,
                          const SvThunkVar* args, int argc, SvThunkVar* result) {
    CHECK(on_main && self->value == (uintptr_t)reference && argc == 1);
    CHECK(args->tag == SV_THUNK_TAG_INT64 && (int64_t)args->value == expected);
    CHECK((uintptr_t)table == (!strcmp(expected_method, "time") ? 0x1415995f0ULL : 0x14159b888ULL));
    CHECK(memcmp(reference, before, sizeof(reference)) == 0);
    invocations++;
    if (lose_session) g_sessionActive = false;
    if (invoke_status != SV_OK) return invoke_status;
    if (!strcmp(expected_method, "time")) memcpy((char*)reference + 0x58, &expected, sizeof(expected));
    else { int32_t pitch = (int32_t)expected; memcpy((char*)reference + 0x60, &pitch, sizeof(pitch)); }
    result->tag = result_tag; result->value = 0;
    return SV_OK;
}
static void* parent(void* object) { CHECK(on_main && object == reference); return track; }
static void* cast(void* object, int delta, const void* source, const void* target, int flags) {
    (void)delta; (void)source; (void)target; (void)flags; CHECK(on_main); return object;
}
static void map_cast(void) {
    const uintptr_t address = 0x140A0B4F0ULL;
    const size_t region_bytes = 65536;
    void* base = (void*)(address & ~(uintptr_t)(region_bytes - 1));
    CHECK(VirtualAlloc(base, region_bytes, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == base);
    unsigned char jump[] = {0x48,0xB8,0,0,0,0,0,0,0,0,0xFF,0xE0};
    uintptr_t target = (uintptr_t)cast;
    memcpy(jump + 2, &target, sizeof(target)); memcpy((void*)address, jump, sizeof(jump));
    DWORD previous;
    CHECK(VirtualProtect(base, region_bytes, PAGE_EXECUTE_READ, &previous));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}
int main(void) {
    map_cast();
    env_vtable[15] = (uintptr_t)finish;
    env[0] = (uintptr_t)env_vtable;
    env[1] = (uintptr_t)document;
    *(uintptr_t*)(document + SV_DOC_FIELD_PROJECT) = (uintptr_t)project;
    project_vtable[8] = (uintptr_t)bracket;
    project[0] = (uintptr_t)project_vtable;
    g_sessionEnv = env;
    reference_vtable[3] = (uintptr_t)parent;
    reference[0] = (uintptr_t)reference_vtable;
    reference[4] = reference[5] = 0x1122334455667788ULL;
    sv_group_ref_t* ref = (sv_group_ref_t*)reference;
    uintptr_t group[32] = {0};
    sv_track_t* trk = (sv_track_t*)track;
    sv_group_ref_t* main_ref = (sv_group_ref_t*)((char*)track + 0x3F0);
    *(uintptr_t*)main_ref = 0x14159CB38ULL;
    *(uintptr_t*)((char*)main_ref + 0x200) = (uintptr_t)group;
    CHECK(sv_track_get_group_ref(trk, 0) == main_ref);
    sv_group_ref_t* extra_refs[2] = {ref, NULL};
    *(uintptr_t*)((char*)track + 0x608) = (uintptr_t)extra_refs;
    *(int32_t*)((char*)track + 0x614) = 1;
    CHECK(sv_track_get_num_group_refs(trk) == 2);
    CHECK(sv_track_get_group_ref(trk, 0) == main_ref);
    CHECK(sv_track_get_group_ref(trk, 1) == ref);
    CHECK(sv_track_get_group_ref(trk, 2) == NULL);
    CHECK(sv_track_get_group_ref(trk, -1) == NULL);
    CHECK(sv_track_get_main_ref(trk) == main_ref);
    CHECK(sv_track_get_main_group(trk) == (sv_note_group_t*)group);
    const int64_t times[] = {INT64_C(4294967297), -705600000, 0};
    expected_method = "time";
    for (size_t i = 0; i < sizeof(times)/sizeof(*times); i++) {
        expected = times[i]; memcpy(before, reference, sizeof(reference));
        CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_OK);
        CHECK(sv_group_ref_get_time_offset(ref) == expected);
        CHECK(reference[4] == 0x1122334455667788ULL && reference[5] == 0x1122334455667788ULL);
    }
    const double pitches[] = {-12, 7, 2.75};
    expected_method = "pitch";
    for (size_t i = 0; i < sizeof(pitches)/sizeof(*pitches); i++) {
        expected = (int64_t)pitches[i]; memcpy(before, reference, sizeof(reference));
        CHECK(sv_group_ref_set_pitch_offset(ref, pitches[i]) == SV_OK);
        CHECK(sv_group_ref_get_pitch_offset(ref) == expected);
        CHECK(reference[4] == 0x1122334455667788ULL && reference[5] == 0x1122334455667788ULL);
    }
    int calls = invocations;
    const double invalid[] = {NAN, INFINITY, -INFINITY, (double)INT32_MAX + 1, (double)INT32_MIN - 1};
    for (size_t i = 0; i < sizeof(invalid)/sizeof(*invalid); i++)
        CHECK(sv_group_ref_set_pitch_offset(ref, invalid[i]) == SV_ERR_INVALID_ARG);
    CHECK(sv_group_ref_set_time_offset(NULL, 0) == SV_ERR_NULL_PTR);
    *(int32_t*)((char*)track + 0x618) = 1;
    CHECK(sv_group_ref_set_time_offset(ref, 0) == SV_ERR_NOT_READY);
    *(int32_t*)((char*)track + 0x618) = 0;
    dispatch_enabled = false;
    CHECK(sv_group_ref_set_time_offset(ref, 0) == SV_ERR_NOT_READY);
    CHECK(invocations == calls && finishes == calls && brackets == calls);
    dispatch_enabled = true;
    expected_method = "time"; expected = 0; invoke_status = SV_ERR_INTERNAL;
    memcpy(before, reference, sizeof(reference));
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_INTERNAL);
    CHECK(memcmp(reference, before, sizeof(reference)) == 0);
    CHECK(finishes == calls + 1 && !g_sessionActive);
    invoke_status = SV_OK; g_sessionActive = true;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_OK);
    CHECK(finishes == calls + 1 && g_sessionActive);
    invoke_status = SV_ERR_INTERNAL;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_INTERNAL);
    CHECK(finishes == calls + 1 && g_sessionActive);
    g_sessionActive = false; invoke_status = SV_OK;

    wrap_status = SV_ERR_UNSUPPORTED;
    calls = invocations;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_UNSUPPORTED);
    CHECK(invocations == calls && !g_sessionActive);
    int completed = finishes;
    wrap_status = SV_OK; result_tag = SV_THUNK_TAG_INT64;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_INTERNAL);
    CHECK(finishes == completed + 1 && !g_sessionActive);
    result_tag = SV_THUNK_TAG_VOID; lose_session = true;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_NOT_INITIALIZED);
    invoke_status = SV_ERR_UNSUPPORTED;
    CHECK(sv_group_ref_set_time_offset(ref, expected) == SV_ERR_UNSUPPORTED);
    CHECK(finishes == completed + 1 && !g_sessionActive);
    printf("Native reference offsets: %d failures\n", failures);
    return failures ? 1 : 0;
}
