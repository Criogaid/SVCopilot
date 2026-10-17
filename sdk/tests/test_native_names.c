/* Exercise production SDK name setters against consuming native-core stubs. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures, constructors, consumed, cores, brackets;
static bool on_main, dispatch_enabled = true;
static unsigned char document[0x3000];
static uintptr_t project[16], project_vtable[16], env[24];
static uintptr_t track[16], group[16];
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failures++; } } while (0)

bool sv_run_on_main_thread(void (*callback)(void*), void* param) {
    if (!dispatch_enabled) return false;
    on_main = true;
    callback(param);
    on_main = false;
    return true;
}
static void bracket(void* self) { CHECK(on_main && self == project); brackets++; }
static void construct(uintptr_t* value, const char* text) {
    CHECK(on_main);
    *value = (uintptr_t)strdup(text);
    CHECK(*value != 0);
    constructors++;
}
static void unexpected_release(uintptr_t* value) {
    (void)value;
    CHECK(false); /* The core already consumed this parameter. */
}
static void core(void* object, uintptr_t* value, uint8_t undo) {
    CHECK(on_main && undo == 1);
    uintptr_t* fields = object;
    free((void*)fields[7]);
    fields[7] = (uintptr_t)strdup((const char*)*value);
    free((void*)*value);
    *value = 0;
    consumed++;
    cores++;
}
static void map_function(uintptr_t address, uintptr_t target) {
    const size_t region_bytes = 65536;
    void* base = (void*)(address & ~(uintptr_t)(region_bytes - 1));
    MEMORY_BASIC_INFORMATION region;
    CHECK(VirtualQuery(base, &region, sizeof(region)) != 0);
    if (region.State == MEM_FREE)
        CHECK(VirtualAlloc(base, region_bytes, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == base);
    DWORD previous;
    CHECK(VirtualProtect(base, region_bytes, PAGE_READWRITE, &previous));
    unsigned char jump[] = {0x48,0xB8,0,0,0,0,0,0,0,0,0xFF,0xE0};
    memcpy(jump + 2, &target, sizeof(target));
    memcpy((void*)address, jump, sizeof(jump));
    CHECK(VirtualProtect(base, region_bytes, PAGE_EXECUTE_READ, &previous));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}
int main(void) {
    map_function(SV_VA_JUCE_STRING_CTOR, (uintptr_t)construct);
    map_function(SV_VA_JUCE_STRING_FROM_UTF8, (uintptr_t)construct);
    map_function(SV_VA_JUCE_STRING_RELEASE, (uintptr_t)unexpected_release);
    map_function(0x140C0D960ULL, (uintptr_t)core);
    map_function(0x140C0E440ULL, (uintptr_t)core);
    project_vtable[8] = (uintptr_t)bracket;
    project[0] = (uintptr_t)project_vtable;
    *(uintptr_t*)(document + SV_DOC_FIELD_PROJECT) = (uintptr_t)project;
    env[1] = (uintptr_t)document;
    g_sessionEnv = env;
    g_sessionActive = true;
    track[0] = group[0] = (uintptr_t)project_vtable;
    track[3] = group[3] = 0x11223344;
    track[7] = (uintptr_t)strdup("track");
    group[7] = (uintptr_t)strdup("group");
    const char* texts[] = {"quoted \"name\" \\ line\n", "\xe4\xbd\xa0\xe5\xa5\xbd \xf0\x9f\x8e\xb5", "", NULL};
    for (size_t i = 0; i < sizeof(texts)/sizeof(*texts); i++) {
        CHECK(sv_track_set_name((sv_track_t*)track, texts[i]) == SV_OK);
        CHECK(strcmp(sv_track_get_name((sv_track_t*)track), texts[i] ? texts[i] : "") == 0);
        CHECK(sv_note_group_set_name((sv_note_group_t*)group, texts[i]) == SV_OK);
        CHECK(strcmp(sv_note_group_get_name((sv_note_group_t*)group), texts[i] ? texts[i] : "") == 0);
        CHECK(track[3] == 0x11223344 && group[3] == 0x11223344);
    }
    int before = constructors;
    CHECK(sv_track_set_name((sv_track_t*)track, "\xff") == SV_ERR_INVALID_ARG);
    CHECK(sv_note_group_set_name((sv_note_group_t*)group, "\xc0\x80") == SV_ERR_INVALID_ARG);
    CHECK(sv_track_set_name(NULL, "x") == SV_ERR_NULL_PTR);
    dispatch_enabled = false;
    CHECK(sv_track_set_name((sv_track_t*)track, "x") == SV_ERR_NOT_READY);
    CHECK(constructors == before);
    CHECK(constructors == consumed && consumed == 8 && cores == brackets);
    free((void*)track[7]); free((void*)group[7]);
    printf("Native name cores: %d failures\n", failures);
    return failures ? 1 : 0;
}
