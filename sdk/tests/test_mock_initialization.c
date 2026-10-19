/* Exercise actual mock allocation failure, retry, lazy roots and reset. */
#include "sv_sdk.h"
#include "sv_mock.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
static bool fail_allocation;
static unsigned allocations;
static void* allocate_mock(size_t count, size_t size) {
    allocations++;
    return fail_allocation ? NULL : calloc(count, size);
}
#define calloc allocate_mock
#include "../backend/mock/sv_mock.c"
#undef calloc
int main(void) {
    assert(!sv_is_ready() && allocations == 0);
    fail_allocation = true;
    assert(sv_init() == SV_ERR_INTERNAL && !sv_is_ready());
    assert(!sv_get_current_project() && !sv_get_main_editor() && !sv_get_playback_control());
    assert(sv_session_begin() == SV_ERR_INTERNAL && !sv_session_is_active());
    fail_allocation = false;
    assert(sv_init() == SV_OK && sv_is_ready());
    sv_project_t* project = sv_get_current_project();
    assert(project && sv_init() == SV_OK && sv_get_current_project() == project);
    assert(sv_get_main_editor() && sv_get_playback_control());
    fail_allocation = true;
    sv_mock_reset();
    assert(!sv_is_ready());
    fail_allocation = false;
    sv_mock_reset();
    assert(sv_is_ready());
    puts("Mock initialization allocation failure/retry/reset: passed");
    return 0;
}
