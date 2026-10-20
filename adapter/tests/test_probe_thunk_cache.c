/* Isolated actual-header regression; no host or Windows dependency. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>

static uintptr_t s_ptrId;
static void* g_sessionEnv;
static unsigned releases, failures;
static uintptr_t expected_owner;
#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); \
    ++failures; \
} } while (0)

static void release_without_clearing(uintptr_t* slot) {
    CHECK(s_ptrId == 0);
    CHECK(g_sessionEnv == NULL);
    CHECK(slot != &s_ptrId);
    CHECK(*slot == expected_owner);
    ++releases;
    /* Match native709960: deliberately leave the input slot unchanged. */
}
typedef void (*SvHostStringReleaseFn)(uintptr_t* slot);
#define SV_VA_JUCE_STRING_RELEASE ((uintptr_t)&release_without_clearing)
#include "probe_thunk_cache.h"

int main(void) {
    g_sessionEnv = &releases;
    probe_thunk_cache_clear_main(NULL);
    CHECK(releases == 0 && s_ptrId == 0 && g_sessionEnv == NULL);

    expected_owner = 0x1234;
    s_ptrId = expected_owner;
    g_sessionEnv = &releases;
    probe_thunk_cache_clear_main(NULL);
    CHECK(releases == 1 && s_ptrId == 0 && g_sessionEnv == NULL);
    probe_thunk_cache_clear_main(NULL);
    CHECK(releases == 1);

    expected_owner = 0x5678;
    s_ptrId = expected_owner;
    g_sessionEnv = &failures;
    probe_thunk_cache_clear_main(NULL);
    CHECK(releases == 2 && s_ptrId == 0 && g_sessionEnv == NULL);
    probe_thunk_cache_clear_main(NULL);
    CHECK(releases == 2);
    if (failures) return 1;
    puts("probe thunk cache ownership passed");
    return 0;
}
