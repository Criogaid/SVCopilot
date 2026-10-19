/* Standalone ABI check. Only an owned, local CRITICAL_SECTION is touched.
 * No Synthesizer V process, SDK session or host memory is accessed. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>

typedef LONG (NTAPI *NativeCriticalSectionFn)(LPCRITICAL_SECTION section);

int main(void) {
    HMODULE module = GetModuleHandleW(L"ntdll.dll");
    if (!module) return 2;
    NativeCriticalSectionFn enter = (NativeCriticalSectionFn)GetProcAddress(module, "RtlEnterCriticalSection");
    NativeCriticalSectionFn leave = (NativeCriticalSectionFn)GetProcAddress(module, "RtlLeaveCriticalSection");
    if (!enter || !leave) return 3;
    CRITICAL_SECTION section;
    InitializeCriticalSection(&section);
    LONG status[4], recursion[4];
    status[0] = enter(&section); recursion[0] = section.RecursionCount;
    status[1] = enter(&section); recursion[1] = section.RecursionCount;
    int owned = (DWORD_PTR)section.OwningThread == GetCurrentThreadId();
    status[2] = leave(&section); recursion[2] = section.RecursionCount;
    status[3] = leave(&section); recursion[3] = section.RecursionCount;
    int released = section.OwningThread == NULL;
    DeleteCriticalSection(&section);
    int passed = sizeof(void*) == 8 && sizeof(LONG) == 4 && owned && released;
    const LONG expected[4] = {1, 2, 1, 0};
    for (int i = 0; i < 4; ++i)
        if (status[i] != 0 || recursion[i] != expected[i]) passed = 0;
    printf("{\"passed\":%s,\"pointer_bytes\":%u,\"long_bytes\":%u,"
           "\"section_bytes\":%u,\"owned\":%s,\"released\":%s,"
           "\"status\":[%ld,%ld,%ld,%ld],\"recursion\":[%ld,%ld,%ld,%ld]}\n",
           passed ? "true" : "false", (unsigned)sizeof(void*), (unsigned)sizeof(LONG), (unsigned)sizeof(section),
           owned ? "true" : "false", released ? "true" : "false",
           status[0], status[1], status[2], status[3],
           recursion[0], recursion[1], recursion[2], recursion[3]);
    return passed ? 0 : 1;
}
