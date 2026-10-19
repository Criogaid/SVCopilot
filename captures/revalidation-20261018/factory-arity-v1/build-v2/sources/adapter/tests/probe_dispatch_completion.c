/* Diagnostic only: actual adapter dispatch in an isolated message-only window.
 * No Synthesizer V process, desktop input, foreground activation or DLL load.
 * The sibling script extracts unchanged production code before compilation.
 */
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <shlobj.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

static void LogAdapterEvent(const char* message) { (void)message; }
#include "dispatch_under_test.c"

static HANDLE ready_event, callback_started, allow_finish, callback_finished;
static volatile LONG callback_count;
static DWORD ui_thread_id, callback_thread_id;

static DWORD WINAPI message_thread(void* unused) {
    (void)unused;
    WNDCLASSW cls = {0};
    cls.lpfnWndProc = SvHostWindowProc;
    cls.hInstance = GetModuleHandleW(NULL);
    cls.lpszClassName = L"SV2IsolatedDispatchProbe";
    if (!RegisterClassW(&cls)) return 1;
    g_pfnOrigWndProc = DefWindowProcW;
    g_hMainWindow = CreateWindowExW(0, cls.lpszClassName, L"", 0,
                                  0, 0, 0, 0, HWND_MESSAGE, NULL, cls.hInstance, NULL);
    if (!g_hMainWindow) return 2;
    SetEvent(ready_event);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) DispatchMessageW(&msg);
    DestroyWindow(g_hMainWindow);
    return 0;
}

static void held_callback(void* parameter) {
    (void)parameter;
    callback_thread_id = GetCurrentThreadId();
    InterlockedIncrement(&callback_count);
    SetEvent(callback_started);
    /* Parent releases this only AFTER sv_run_on_main_thread returns. The wait
     * is bounded to avoid hanging if the implementation actually waits. */
    WaitForSingleObject(allow_finish, 3500);
    SetEvent(callback_finished);
}

int main(void) {
    ready_event = CreateEventW(NULL, TRUE, FALSE, NULL);
    callback_started = CreateEventW(NULL, TRUE, FALSE, NULL);
    allow_finish = CreateEventW(NULL, TRUE, FALSE, NULL);
    callback_finished = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE thread = CreateThread(NULL, 0, message_thread, NULL, 0, &ui_thread_id);
    if (!thread || WaitForSingleObject(ready_event, 5000) != WAIT_OBJECT_0) return 2;
    const ULONGLONG start = GetTickCount64();
    const bool reported = sv_run_on_main_thread(held_callback, NULL);
    const ULONGLONG elapsed = GetTickCount64() - start;
    const bool started = WaitForSingleObject(callback_started, 0) == WAIT_OBJECT_0;
    const bool finished_at_return = WaitForSingleObject(callback_finished, 0) == WAIT_OBJECT_0;
    SetEvent(allow_finish);
    const bool drained = WaitForSingleObject(callback_finished, 5000) == WAIT_OBJECT_0;
    PostThreadMessageW(ui_thread_id, WM_QUIT, 0, 0);
    const bool joined = WaitForSingleObject(thread, 5000) == WAIT_OBJECT_0;
    printf("{\"reported_success\":%s,\"elapsed_ms\":%llu,"
           "\"callback_started\":%s,\"callback_finished_at_return\":%s,"
           "\"callback_count\":%ld,\"callback_on_window_thread\":%s,"
           "\"callback_drained\":%s,\"thread_joined\":%s}\n",
           reported ? "true" : "false", (unsigned long long)elapsed,
           started ? "true" : "false", finished_at_return ? "true" : "false",
           callback_count, callback_thread_id == ui_thread_id ? "true" : "false",
           drained ? "true" : "false", joined ? "true" : "false");
    CloseHandle(thread);
    CloseHandle(ready_event);
    CloseHandle(callback_started);
    CloseHandle(allow_finish);
    CloseHandle(callback_finished);
    if (!drained || !joined || !started) return 2;
    /* Zero means the suspected defect was reproduced, not contract acceptance. */
    return reported && !finished_at_return ? 0 : 1;
}
