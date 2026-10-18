/* Synthetic VEH calls only; all log paths are redirected to the test directory. */
#include <windows.h>
#include <stdint.h>
#include <stdbool.h>
#include "sv_layout.h"
#include <stdio.h>
#include <string.h>

static LONG failures;
static LONG write_calls;
static LONG debug_calls;
static LONG fail_once;
static int mode;
static DWORD cpp_thread;
static HANDLE first_formatted, second_formatted, first_opened, second_opened;
enum { NORMAL, RACE, OPEN_FAILURE, WRITE_FAILURE, SHORT_WRITE };
#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); \
    InterlockedIncrement(&failures); \
} } while (0)

static void wait_event(HANDLE event) {
    CHECK(WaitForSingleObject(event, 5000) == WAIT_OBJECT_0);
}

static DWORD WINAPI test_expand(LPCSTR source, LPSTR target, DWORD size) {
    (void)source;
    if (size >= 2) { target[0] = '.'; target[1] = 0; }
    return 2;
}

static HANDLE WINAPI test_open(LPCSTR path, DWORD access, DWORD share,
                               LPSECURITY_ATTRIBUTES security, DWORD disposition,
                               DWORD flags, HANDLE template_file) {
    if (mode == OPEN_FAILURE && InterlockedExchange(&fail_once, 0)) {
        SetLastError(ERROR_ACCESS_DENIED);
        return INVALID_HANDLE_VALUE;
    }
    bool first = GetCurrentThreadId() == cpp_thread;
    if (mode == RACE) {
        if (first) {
            SetEvent(first_formatted);
            wait_event(second_formatted);
        } else {
            wait_event(first_formatted);
            SetEvent(second_formatted);
            wait_event(first_opened);
        }
    }
    HANDLE file = CreateFileA(path, access, share, security, disposition, flags, template_file);
    if (mode == RACE) SetEvent(first ? first_opened : second_opened);
    return file;
}

static BOOL WINAPI test_write(HANDLE file, LPCVOID data, DWORD length,
                              LPDWORD written, LPOVERLAPPED overlapped) {
    InterlockedIncrement(&write_calls);
    if (mode == RACE) wait_event(second_opened);
    if ((mode == WRITE_FAILURE || mode == SHORT_WRITE) && InterlockedExchange(&fail_once, 0)) {
        *written = mode == SHORT_WRITE ? length - 1 : 0;
        SetLastError(ERROR_DISK_FULL);
        return mode == SHORT_WRITE;
    }
    return WriteFile(file, data, length, written, overlapped);
}

VOID WINAPI test_debug(LPCSTR message) {
    CHECK(message && message[0]);
    InterlockedIncrement(&debug_calls);
}

#define ExpandEnvironmentStringsA test_expand
#define CreateFileA test_open
#define WriteFile test_write
#define OutputDebugStringA test_debug
#include "crash_handler_under_test.c"
#undef ExpandEnvironmentStringsA
#undef CreateFileA
#undef WriteFile
#undef OutputDebugStringA

static LONG observe_at(DWORD code, DWORD64 stack) {
    CONTEXT context = {0};
    EXCEPTION_RECORD record = {0};
    context.Rip = code;
    context.Rsp = stack;
    record.ExceptionCode = code;
    EXCEPTION_POINTERS pointers = {&record, &context};
    return SvCrashVeh(&pointers);
}

static LONG observe(DWORD code) {
    uint64_t stack[384] = {0};
    return observe_at(code, (DWORD64)stack);
}
static DWORD WINAPI run_cpp(void* argument) {
    (void)argument;
    cpp_thread = GetCurrentThreadId();
    CHECK(observe(0xE06D7363) == EXCEPTION_CONTINUE_SEARCH);
    return 0;
}

static DWORD WINAPI run_av(void* argument) {
    (void)argument;
    wait_event(first_formatted);
    CHECK(observe(EXCEPTION_ACCESS_VIOLATION) == EXCEPTION_CONTINUE_SEARCH);
    return 0;
}

static void failure_retry(int failure_mode, DWORD code) {
    mode = failure_mode;
    InterlockedExchange(&fail_once, 1);
    LONG previous_debug = debug_calls;
    CHECK(observe(code) == EXCEPTION_CONTINUE_SEARCH);
    CHECK(debug_calls > previous_debug);
    mode = NORMAL;
    LONG previous_writes = write_calls;
    CHECK(observe(code) == EXCEPTION_CONTINUE_SEARCH);
    CHECK(write_calls == previous_writes + 1);
    CHECK(observe(code) == EXCEPTION_CONTINUE_SEARCH);
    CHECK(write_calls == previous_writes + 1);
}

static int occurrences(const char* text, const char* needle) {
    int count = 0;
    while ((text = strstr(text, needle))) { count++; text += strlen(needle); }
    return count;
}

int main(void) {
    CHECK(SvCrashVeh(NULL) == EXCEPTION_CONTINUE_SEARCH);
    CHECK(observe(EXCEPTION_BREAKPOINT) == EXCEPTION_CONTINUE_SEARCH);
    first_formatted = CreateEventA(NULL, TRUE, FALSE, NULL);
    second_formatted = CreateEventA(NULL, TRUE, FALSE, NULL);
    first_opened = CreateEventA(NULL, TRUE, FALSE, NULL);
    second_opened = CreateEventA(NULL, TRUE, FALSE, NULL);
    CHECK(first_formatted && second_formatted && first_opened && second_opened);
    mode = RACE;
    HANDLE threads[] = {CreateThread(NULL, 0, run_cpp, NULL, 0, NULL),
                        CreateThread(NULL, 0, run_av, NULL, 0, NULL)};
    CHECK(WaitForMultipleObjects(2, threads, TRUE, 10000) == WAIT_OBJECT_0);
    for (int i = 0; i < 2; i++) CloseHandle(threads[i]);
    CloseHandle(first_formatted); CloseHandle(second_formatted);
    CloseHandle(first_opened); CloseHandle(second_opened);
    failure_retry(OPEN_FAILURE, 0xC0000409);
    failure_retry(WRITE_FAILURE, 0xC0000374);
    failure_retry(SHORT_WRITE, 0xC000041D);

    mode = OPEN_FAILURE;
    InterlockedExchange(&fail_once, 1);
    CHECK(observe_at(0x40000015, 0) == EXCEPTION_CONTINUE_SEARCH);
    mode = NORMAL;
    SYSTEM_INFO system; GetSystemInfo(&system);
    void* guarded = VirtualAlloc(NULL, system.dwPageSize, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE | PAGE_GUARD);
    CHECK(guarded != NULL);
    CHECK(observe_at(0x40000015, (DWORD64)guarded) == EXCEPTION_CONTINUE_SEARCH);
    if (guarded) VirtualFree(guarded, 0, MEM_RELEASE);
    FILE* file = fopen("crash.log", "rb");
    CHECK(file != NULL);
    if (file) {
        char text[16384];
        size_t length = fread(text, 1, sizeof(text) - 1, file);
        text[length] = 0;
        fclose(file);
        CHECK(occurrences(text, "code=0xe06d7363 rip=0x00000000e06d7363") == 1);
        CHECK(occurrences(text, "code=0xc0000005 rip=0x00000000c0000005") == 1);
        CHECK(occurrences(text, "code=0xc0000409") == 1);
        CHECK(occurrences(text, "code=0xc0000374") == 1);
        CHECK(occurrences(text, "code=0xc000041d") == 1);
        CHECK(occurrences(text, "code=0x40000015") == 1);
        CHECK(occurrences(text, "=== end VEH ===\n") == 6);
        CHECK(occurrences(text, " utc_filetime=0x") == 6);
        CHECK(occurrences(text, "handler_frame=0x") >= 6);
    }
    printf("VEH concurrency and failure retry: %ld failures\n", failures);
    return failures ? 1 : 0;
}
