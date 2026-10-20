/* Production Var lifetime helpers with fixed-address host-table stubs.
 * Proves slot/argument use and caller ownership, not live host support. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../backend/live/sv_thunk.c"

void* g_sessionEnv;
static int failed, copies, cleanups, destroyed;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failed++; } } while (0)

typedef struct Object {
    uintptr_t vt;
    LONG refs;
    int dead;
    SvThunkVar child;
} Object;
typedef struct { LONG refs; int pad; size_t capacity; char text[32]; } Text;
static Text empty;

static void scalar_copy(uintptr_t* out, const uintptr_t* source) { copies++; *out = *source; }
static void scalar_cleanup(uintptr_t* value) { (void)value; cleanups++; }
static void object_copy(uintptr_t* out, const uintptr_t* source) {
    copies++; *out = *source;
    if (*source) {
        Object* object = (Object*)*source;
        CHECK(!object->dead);
        InterlockedIncrement(&object->refs);
    }
}
static void object_cleanup(uintptr_t* value) {
    cleanups++;
    Object* object = (Object*)*value;
    if (!object) return;
    CHECK(!object->dead);
    if (InterlockedDecrement(&object->refs) == 0) {
        object->dead = 1; destroyed++;
        CHECK(sv_thunk_native_release(&object->child) == SV_OK);
    }
}
static void text_copy(uintptr_t* out, const uintptr_t* source) {
    copies++; *out = *source;
    Text* text = (Text*)(*source - offsetof(Text, text));
    if (text != &empty) InterlockedIncrement(&text->refs);
}
static void text_cleanup(uintptr_t* value) {
    cleanups++;
    Text* text = (Text*)(*value - offsetof(Text, text));
    if (text != &empty && InterlockedDecrement(&text->refs) == -1) destroyed++;
}

static void set_table(uintptr_t tag, uintptr_t copy, uintptr_t cleanup) {
    *(uintptr_t*)(tag + SV_VAR_COPY_OFFSET) = copy;
    *(uintptr_t*)(tag + SV_VAR_CLEANUP_OFFSET) = cleanup;
}

int main(void) {
    void* tables = VirtualAlloc((void*)0x1415C0000ULL, 65536,
                               MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!tables) return 2;
    uintptr_t scalar_tags[] = {SV_THUNK_TAG_VOID, SV_THUNK_TAG_NULL, SV_THUNK_TAG_BOOL, SV_THUNK_TAG_NUMBER,
                              SV_THUNK_TAG_INT64, SV_THUNK_TAG_DOUBLE};
    for (size_t i = 0; i < sizeof(scalar_tags)/sizeof(*scalar_tags); i++) {
        set_table(scalar_tags[i], (uintptr_t)scalar_copy, (uintptr_t)scalar_cleanup);
        SvThunkVar source = {scalar_tags[i], UINT64_C(0x12345678abcdef01)}, copy = {0};
        CHECK(sv_thunk_native_copy(&copy, &source) == SV_OK);
        CHECK(copy.tag == source.tag && copy.value == source.value);
        CHECK(sv_thunk_native_release(&copy) == SV_OK);
        CHECK(copy.tag == 0 && copy.value == 0);
        CHECK(source.value == UINT64_C(0x12345678abcdef01));
    }
    SvThunkVar null_value = {SV_THUNK_TAG_NULL, UINT64_C(0x12345678abcdef01)};
    CHECK(sv_thunk_result_kind(&null_value) == SV_THUNK_NULL);
    set_table(SV_THUNK_TAG_OBJECT, (uintptr_t)object_copy, (uintptr_t)object_cleanup);
    set_table(SV_THUNK_TAG_ARRAY, (uintptr_t)object_copy, (uintptr_t)object_cleanup);
    set_table(SV_THUNK_TAG_STRING, (uintptr_t)text_copy, (uintptr_t)text_cleanup);

    Object child = {.refs = 1}, array = {.refs = 1};
    array.child = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)&child};
    SvThunkVar result = {SV_THUNK_TAG_ARRAY, (uintptr_t)&array}, retained = {0};
    CHECK(sv_thunk_native_copy(&retained, &array.child) == SV_OK);
    CHECK(child.refs == 2 && array.refs == 1);
    CHECK(sv_thunk_native_release(&result) == SV_OK);
    CHECK(array.dead && !child.dead && child.refs == 1);
    CHECK(sv_thunk_native_release(&retained) == SV_OK);
    CHECK(child.dead && destroyed == 2);
    int before = cleanups;
    CHECK(sv_thunk_native_release(&retained) == SV_OK);
    CHECK(cleanups == before);

    Object object = {.refs = 1};
    result = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)&object};
    CHECK(sv_thunk_native_copy(&retained, &result) == SV_OK);
    CHECK(sv_thunk_native_release(&retained) == SV_OK && object.refs == 1);
    CHECK(sv_thunk_native_release(&result) == SV_OK && object.dead);
    result = (SvThunkVar){SV_THUNK_TAG_OBJECT, 0};
    CHECK(sv_thunk_native_copy(&retained, &result) == SV_OK);
    CHECK(sv_thunk_native_release(&retained) == SV_OK);
    CHECK(sv_thunk_native_release(&result) == SV_OK);

    Text text = {.refs = 0, .text = "\xe4\xbd\xa0\xe5\xa5\xbd"};
    result = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)text.text};
    CHECK(sv_thunk_native_copy(&retained, &result) == SV_OK && text.refs == 1);
    CHECK(sv_thunk_native_release(&result) == SV_OK && text.refs == 0);
    CHECK(strcmp((const char*)retained.value, "\xe4\xbd\xa0\xe5\xa5\xbd") == 0);
    CHECK(sv_thunk_native_release(&retained) == SV_OK && text.refs == -1);
    result = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)empty.text};
    CHECK(sv_thunk_native_copy(&retained, &result) == SV_OK);
    CHECK(sv_thunk_native_release(&retained) == SV_OK);
    CHECK(sv_thunk_native_release(&result) == SV_OK && empty.refs == 0);

    SvThunkVar rejected[] = {{SV_THUNK_TAG_STRING, 0}, {0, 1},
        {SV_THUNK_TAG_OBJECT, (uintptr_t)&s_synthetic_wrapper}};
    before = copies + cleanups;
    for (size_t i = 0; i < sizeof(rejected)/sizeof(*rejected); i++) {
        SvThunkVar original = rejected[i];
        CHECK(sv_thunk_native_copy(&retained, &rejected[i]) == SV_ERR_INVALID_ARG);
        CHECK(sv_thunk_native_release(&rejected[i]) == SV_ERR_INVALID_ARG);
        CHECK(memcmp(&original, &rejected[i], sizeof(original)) == 0);
    }
    result = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
    CHECK(sv_thunk_native_copy(&result, &result) == SV_ERR_INVALID_ARG);
    CHECK(sv_thunk_native_copy(NULL, &result) == SV_ERR_INVALID_ARG);
    CHECK(sv_thunk_native_copy(&retained, NULL) == SV_ERR_INVALID_ARG);
    CHECK(sv_thunk_native_release(NULL) == SV_ERR_NULL_PTR);
    CHECK(copies + cleanups == before);
    VirtualFree(tables, 0, MEM_RELEASE);
    printf("Native Var ownership: %d failures\n", failed);
    return failed ? 1 : 0;
}
