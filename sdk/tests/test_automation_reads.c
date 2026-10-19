/* Actual SDK curve read code with host-boundary stubs in a disposable process.
 * Tests result ownership/decoding and public errors; not host ABI proof. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static LONG copies, freed;
static void* text_allocate(size_t bytes) {
    void* p = malloc(bytes);
    if (p) InterlockedIncrement(&copies);
    return p;
}
static void text_free(void* p) {
    if (p) InterlockedIncrement(&freed);
    free(p);
}
#define malloc text_allocate
#define free text_free
#include "../backend/live/sv_automation.c"
#undef malloc
#undef free

static int failed, invocations, releases, begins, wires;
static _Thread_local bool on_main;
static bool dispatch_enabled = true, have_env = true, bad_result, fail_invoke, fail_cleanup;
static uintptr_t vtable[16], curve[32], wrong[32], environment[24];
static const char* type_text = "pitchDelta";
typedef struct { uintptr_t vt, refs; SvThunkVar* elements; int32_t capacity, count; } Array;
static Array outer;
static Array definition_range;
static SvThunkVar bounds[2];
static SvThunkEntry definition_entries[2];
static SvThunkRawWrapper definition;
static char* native_text;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failed++; } } while (0)

bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    if (!dispatch_enabled) return false;
    on_main = true; callback(parameter); on_main = false; return true;
}
void* sv_session_env(void) { CHECK(on_main); return have_env ? environment : NULL; }
sv_error_t sv_session_begin(void) { CHECK(on_main); begins++; have_env = true; return SV_OK; }
sv_error_t sv_session_wire(void) { CHECK(on_main); wires++; environment[SV_ENV_FIELD_DOCUMENT/8] = (uintptr_t)curve; return SV_OK; }
sv_error_t sv_thunk_wrap_object(SvThunkVar* out, void* raw) {
    CHECK(on_main && raw == curve);
    *out = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)curve}; return SV_OK;
}
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self,
                          const SvThunkVar* args, int count, SvThunkVar* out) {
    CHECK(on_main && self->value == (uintptr_t)curve && !args && !count);
    invocations++;
    if ((uintptr_t)table == 0x14159BAB8ULL) {
        native_text = strdup(type_text);
        CHECK(native_text != NULL);
        *out = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)native_text};
    } else if ((uintptr_t)table == 0x14159AC58ULL) {
        *out = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)&definition};
    } else {
        CHECK((uintptr_t)table == 0x14159A7E8ULL);
        *out = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&outer};
    }
    if (bad_result) out->tag = SV_THUNK_TAG_VOID;
    return fail_invoke ? SV_ERR_INTERNAL : SV_OK;
}
sv_error_t sv_thunk_native_release(SvThunkVar* out) {
    CHECK(on_main);
    releases++;
    /* Poison/free host text before the public getter returns. */
    if (native_text) { memset(native_text, '#', strlen(native_text)); free(native_text); native_text = NULL; }
    CHECK(out->value != (uintptr_t)curve); /* borrowed synthetic self never released */
    *out = (SvThunkVar){0};
    return fail_cleanup ? SV_ERR_INTERNAL : SV_OK;
}
static void* cast(void* object, int delta, const void* source, const void* target, int flags) {
    CHECK(on_main && !delta && !flags);
    CHECK((uintptr_t)source == 0x1418AE200ULL && (uintptr_t)target == 0x1418B5630ULL);
    return object == curve ? object : NULL;
}
static void map_cast(void) {
    const uintptr_t address = SV_VA_DYNAMIC_CAST, target = (uintptr_t)cast;
    void* page = (void*)(address & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(page, 65536, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == page);
    unsigned char jump[] = {0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
    memcpy(jump+2, &target, sizeof(target)); memcpy((void*)address, jump, sizeof(jump));
    DWORD old;
    CHECK(VirtualProtect(page, 65536, PAGE_EXECUTE_READ, &old));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}
static DWORD WINAPI thread_read(void* unused) {
    (void)unused;
    const char* text = sv_automation_get_type((sv_automation_t*)curve);
    CHECK(!strcmp(text, type_text));
    return 0;
}
static void rejected(sv_automation_t* object, int index, sv_error_t expected) {
    sv_auto_point_t point = {-17, 0.125}, before = point;
    CHECK(sv_automation_get_point(object, index, &point) == expected);
    CHECK(!memcmp(&point, &before, sizeof(point)));
}

int main(void) {
    map_cast();
    _Static_assert(offsetof(Array, elements) == 0x10 && offsetof(Array, count) == 0x1c, "fixture ABI");
    curve[0] = wrong[0] = (uintptr_t)vtable;
    sv_automation_t* object = (sv_automation_t*)curve;
    CHECK(!strcmp(sv_automation_get_type(NULL), ""));
    CHECK(sv_automation_get_points_count(NULL) == 0);
    rejected(NULL, 0, SV_ERR_INVALID_ARG);
    rejected(object, -1, SV_ERR_INVALID_ARG);
    CHECK(sv_automation_get_point(object, 0, NULL) == SV_ERR_INVALID_ARG);
    rejected((sv_automation_t*)wrong, 0, SV_ERR_INVALID_ARG);
    CHECK(invocations == 0);

    have_env = false;
    const char* copied = sv_automation_get_type(object);
    CHECK(!strcmp(copied, "pitchDelta") && !native_text);
    CHECK(begins == 1 && wires == 1);
    CHECK(sv_automation_get_points_count(object) == 0);
    rejected(object, 0, SV_ERR_OUT_OF_RANGE);
    CHECK(!strcmp(copied, "pitchDelta")); /* another getter does not replace text */

    char long_type[10000];
    memset(long_type, 'x', sizeof(long_type)-1); long_type[sizeof(long_type)-1] = 0;
    type_text = long_type;
    copied = sv_automation_get_type(object);
    CHECK(!strcmp(copied, long_type)); /* no bridge-sized truncation */
    type_text = "\xe4\xbd\xa0\xe5\xa5\xbd\xf0\x9f\x8e\xb5";
    LONG free_before = freed;
    HANDLE thread = CreateThread(NULL, 0, thread_read, NULL, 0, NULL);
    CHECK(thread != NULL);
    CHECK(WaitForSingleObject(thread, 5000) == WAIT_OBJECT_0);
    CloseHandle(thread);
    CHECK(freed == free_before+1); /* thread exit frees its last SDK copy */
    CHECK(!strcmp(copied, long_type)); /* different caller's storage */
    CHECK(!strcmp(sv_automation_get_type(object), type_text));
    type_text = "";
    CHECK(!strcmp(sv_automation_get_type(object), ""));

    Array pairs[600]; SvThunkVar elements[600], values[600][2];
    for (int i = 0; i < 600; i++) {
        values[i][0] = (SvThunkVar){SV_THUNK_TAG_INT64, (uintptr_t)(INT64_C(9007199254740993)+i)};
        double value = (double)i * 0.25;
        values[i][1].tag = SV_THUNK_TAG_DOUBLE;
        memcpy(&values[i][1].value, &value, sizeof(value));
        pairs[i] = (Array){0, 0, values[i], 2, 2};
        elements[i] = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&pairs[i]};
    }
    outer = (Array){0, 0, elements, 600, 600};
    CHECK(sv_automation_get_points_count(object) == 600);
    sv_auto_point_t point;
    CHECK(sv_automation_get_point(object, 599, &point) == SV_OK);
    CHECK(point.blick == INT64_C(9007199254741592) && point.value == 149.75);
    rejected(object, 600, SV_ERR_OUT_OF_RANGE);
    rejected(object, INT_MAX, SV_ERR_OUT_OF_RANGE);
    pairs[0].count = 1;
    rejected(object, 0, SV_ERR_INTERNAL);
    pairs[0].count = 2;
    values[0][0].tag = SV_THUNK_TAG_DOUBLE;
    rejected(object, 0, SV_ERR_INTERNAL);
    values[0][0].tag = SV_THUNK_TAG_INT64;
    outer.count = -1;
    rejected(object, 0, SV_ERR_INTERNAL);
    outer.count = 600;
    SvThunkVar* previous = outer.elements;
    outer.elements = NULL;
    rejected(object, 0, SV_ERR_INTERNAL);
    outer.elements = previous;
    fail_invoke = true;
    rejected(object, 0, SV_ERR_INTERNAL);
    fail_invoke = false;
    fail_cleanup = true;
    rejected(object, 0, SV_ERR_INTERNAL);
    CHECK(!strcmp(sv_automation_get_type(object), ""));
    fail_cleanup = false;
    bad_result = true;
    rejected(object, 0, SV_ERR_INTERNAL);
    bad_result = false;
    definition=(SvThunkRawWrapper){SV_VA_WRAPPER_VT,0,(uintptr_t)definition_entries,2,1};
    definition_entries[0]=(SvThunkEntry){(uintptr_t)"range",SV_THUNK_TAG_ARRAY,(uintptr_t)&definition_range};
    definition_range=(Array){0,0,bounds,2,2};
    double lower=-1,upper=1;
    bounds[0].tag=bounds[1].tag=SV_THUNK_TAG_DOUBLE;
    memcpy(&bounds[0].value,&lower,sizeof(lower));memcpy(&bounds[1].value,&upper,sizeof(upper));
    on_main=true;
    CHECK(host_automation_validate_value(object,-1)==SV_OK);
    CHECK(host_automation_validate_value(object,1)==SV_OK);
    CHECK(host_automation_validate_value(object,1.0000000000000002)==SV_ERR_INVALID_ARG);
    CHECK(host_automation_validate_value(object,-1.0000000000000002)==SV_ERR_INVALID_ARG);
    CHECK(host_automation_validate_value(object,NAN)==SV_ERR_INVALID_ARG);
    CHECK(host_automation_validate_value(object,INFINITY)==SV_ERR_INVALID_ARG);
    bounds[1].tag=SV_THUNK_TAG_INT64;
    CHECK(host_automation_validate_value(object,0)==SV_ERR_INTERNAL);bounds[1].tag=SV_THUNK_TAG_DOUBLE;
    definition.count=2;definition_entries[1]=definition_entries[0];
    CHECK(host_automation_validate_value(object,0)==SV_ERR_INTERNAL);definition.count=1;
    definition_range.count=1;CHECK(host_automation_validate_value(object,0)==SV_ERR_INTERNAL);definition_range.count=2;
    fail_cleanup=true;CHECK(host_automation_validate_value(object,0)==SV_ERR_INTERNAL);
    CHECK(host_automation_validate_value(object,2)==SV_ERR_INVALID_ARG);fail_cleanup=false;
    fail_invoke=true;CHECK(host_automation_validate_value(object,0)==SV_ERR_INTERNAL);fail_invoke=false;
    on_main=false;
    CHECK(releases == invocations);
    int before = invocations;
    dispatch_enabled = false;
    rejected(object, 0, SV_ERR_NOT_READY);
    CHECK(sv_automation_get_points_count(object) == 0);
    CHECK(!strcmp(sv_automation_get_type(object), ""));
    CHECK(invocations == before);
    CHECK(FlsFree(s_type_text.slot));
    CHECK(copies == freed);
    printf("SDK Automation reads: %d failures; owned text %ld/%ld freed\n", failed, freed, copies);
    return failed ? 1 : 0;
}
