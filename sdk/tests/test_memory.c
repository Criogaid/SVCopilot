/* Boundary memory checks never touch inaccessible pages or accept heap vtables. */
#include "sv_layout.h"
#include <assert.h>
#include <stdio.h>
#include "sv_sdk.h"

/* Pin the x64 host ABI independently of the derived layout expressions. */
_Static_assert(sizeof(SvThunkVar) == 16 && SV_THUNK_VAR_FIELD_VALUE == 8, "host var ABI");
_Static_assert(sizeof(SvThunkEntry) == 24 && SV_THUNK_ENTRY_FIELD_TAG == 8 &&
               SV_THUNK_ENTRY_FIELD_VALUE == 16 && SV_THUNK_ENTRY_VALUE_INDEX == 2, "host entry ABI");
_Static_assert(sizeof(SvThunkRawWrapper) == 32 && SV_WRAPPER_FIELD_ENTRIES == 16 &&
               SV_WRAPPER_FIELD_COUNT == 28, "host wrapper ABI");
_Static_assert(sizeof(SvThunkHandle) == 48 && SV_THUNK_HANDLE_FIELD_WORD8 == 8 &&
               SV_THUNK_HANDLE_FIELD_CELL == 16 && SV_THUNK_HANDLE_FIELD_TOKEN == 40, "host handle ABI");
_Static_assert(sizeof(SvThunkContext) == 24 && offsetof(SvThunkContext, args_p) == 8 &&
               offsetof(SvThunkContext, argc) == 16, "host call context ABI");
_Static_assert(sizeof(SvThunkClosure) == 16 && offsetof(SvThunkClosure, env) == 8, "host closure ABI");
_Static_assert(sizeof(sv_auto_point_t) == SV_AUTO_POINT_BYTES, "host point stride matches SDK copy");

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
