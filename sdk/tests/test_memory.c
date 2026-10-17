/* Boundary memory checks never touch inaccessible pages or accept heap vtables. */
#include "sv_layout.h"
#include <assert.h>
#include <stdio.h>

static void method(void) {}
static void (*table[])(void) = {method};

int main(void) {
    SYSTEM_INFO info; GetSystemInfo(&info);
    size_t page = info.dwPageSize;
    unsigned char* memory = VirtualAlloc(NULL, page * 2, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    assert(memory);
    assert(sv_memory_readable(memory, page * 2));
    assert(!sv_memory_readable(NULL, 8));
    assert(!sv_memory_readable(memory, 0));
    assert(!sv_memory_readable(memory, SIZE_MAX));
    DWORD previous;
    assert(VirtualProtect(memory + page, page, PAGE_NOACCESS, &previous));
    assert(sv_memory_readable(memory, page));
    assert(!sv_memory_readable(memory + page - 4, 8));
    assert(!sv_is_valid_ptr(memory + page - 4));
    assert(VirtualProtect(memory + page, page, PAGE_READWRITE | PAGE_GUARD, &previous));
    assert(!sv_memory_readable(memory + page, 1));
    assert(VirtualProtect(memory + page, page, PAGE_EXECUTE, &previous));
    assert(!sv_memory_readable(memory + page, 1));
    *(uintptr_t*)memory = (uintptr_t)table;
    assert(sv_is_host_object(memory, page));
    *(uintptr_t*)memory = (uintptr_t)(memory + 16);
    assert(!sv_is_host_object(memory, page));
    *(uintptr_t*)memory = 0x141599000ULL;
    assert(!sv_is_host_object(memory, page));
    assert(VirtualFree(memory, 0, MEM_RELEASE));
    assert(!sv_is_valid_ptr(memory));
    puts("Memory boundary guards: passed");
    return 0;
}
