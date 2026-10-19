/* Actual production dispatcher, message-only window; no Synthesizer V or input.
 * Exercises completion, reentrancy, late/duplicate tokens, hook receiver and
 * cancellation before start. Running past the deadline and cancellation take
 * about61s together, using the production timeout values. */
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <shlobj.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
static void LogAdapterEvent(const char* message) { (void)message; }
#include "dispatch_under_test.c"

static HANDLE ready, block_entered, unblock;
static DWORD ui_tid;
static volatile LONG calls;
static DWORD callback_tid;
static bool inner_result;
static int failures;
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL line%d: %s\n", __LINE__, #x); failures++; } } while (0)

static LRESULT CALLBACK test_window(HWND window, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_APP + 1) {
        SetEvent(block_entered);
        WaitForSingleObject(unblock, 45000);
        return 0;
    }
    return SvHostWindowProc(window, msg, wp, lp);
}

static DWORD WINAPI message_thread(void* unused) {
    (void)unused;
    WNDCLASSW cls = {0};
    cls.lpfnWndProc = test_window;
    cls.hInstance = GetModuleHandleW(NULL);
    cls.lpszClassName = L"SV2DispatchCompletionRegression";
    if (!RegisterClassW(&cls)) return 1;
    g_pfnOrigWndProc = DefWindowProcW;
    g_hMainWindow = CreateWindowExW(0, cls.lpszClassName, L"", 0,
        0, 0, 0, 0, HWND_MESSAGE, NULL, cls.hInstance, NULL);
    if (!g_hMainWindow) return 2;
    SetEvent(ready);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) DispatchMessageW(&msg);
    DestroyWindow(g_hMainWindow);
    return 0;
}

static void count_callback(void* parameter) {
    callback_tid = GetCurrentThreadId();
    InterlockedIncrement(&calls);
    if (parameter) *(int*)parameter = 42;
}

static void slow_callback(void* parameter) {
    Sleep(1500); /* Longer than SendMessageTimeoutW, but within total deadline. */
    count_callback(parameter);
}

static void reentrant_callback(void* unused) {
    (void)unused;
    inner_result = sv_run_on_main_thread(count_callback, NULL);
}

static void deadline_callback(void* parameter) {
    Sleep(SV_MT_DISPATCH_TOTAL_MS + 250);
    count_callback(parameter);
}

static DWORD WINAPI pending_request(void* parameter) {
    bool* reported = parameter;
    *reported = sv_run_on_main_thread(count_callback, NULL);
    return 0;
}

int main(void) {
    ready = CreateEventW(NULL, TRUE, FALSE, NULL);
    block_entered = CreateEventW(NULL, TRUE, FALSE, NULL);
    unblock = CreateEventW(NULL, TRUE, FALSE, NULL);
    HANDLE ui = CreateThread(NULL, 0, message_thread, NULL, 0, &ui_tid);
    if (!ui || WaitForSingleObject(ready, 5000) != WAIT_OBJECT_0) return 2;

    int output = 0;
    ULONGLONG start = GetTickCount64();
    CHECK(sv_run_on_main_thread(slow_callback, &output));
    CHECK(GetTickCount64() - start >= 1500);
    CHECK(output == 42 && calls == 1 && callback_tid == ui_tid);
    UINT_PTR stale = (UINT_PTR)g_svDispatchToken;
    SendMessageW(g_hMainWindow, WM_SV_MAIN_THREAD_DISPATCH, stale, 0);
    CHECK(calls == 1); /* Token removed before return: no stack access. */
    CHECK(sv_run_on_main_thread(reentrant_callback, NULL));
    CHECK(inner_result && calls == 2);
    CHECK(!sv_run_on_main_thread(NULL, NULL));

    /* Same token delivered twice through the WH_CALLWNDPROC receiver. */
    HANDLE event = CreateEventW(NULL, TRUE, FALSE, NULL);
    SvMtDispatchCtx ctx = {count_callback, NULL, event,
        (UINT_PTR)InterlockedIncrement64(&g_svDispatchToken), false, NULL};
    AcquireSRWLockExclusive(&g_svDispatchLock);
    ctx.next = g_svPendingDispatches;
    g_svPendingDispatches = &ctx;
    ReleaseSRWLockExclusive(&g_svDispatchLock);
    HHOOK hook = SetWindowsHookExW(WH_CALLWNDPROC, SvCwpHook, NULL, ui_tid);
    CHECK(hook != NULL);
    SendMessageW(g_hMainWindow, g_svDispatchMsg, ctx.token, 0);
    SendMessageW(g_hMainWindow, g_svDispatchMsg, ctx.token, 0);
    CHECK(WaitForSingleObject(event, 0) == WAIT_OBJECT_0 && calls == 3);
    AcquireSRWLockExclusive(&g_svDispatchLock);
    g_svPendingDispatches = ctx.next;
    ReleaseSRWLockExclusive(&g_svDispatchLock);
    if (hook) UnhookWindowsHookEx(hook);
    CloseHandle(event);

    start = GetTickCount64();
    output = 0;
    CHECK(sv_run_on_main_thread(deadline_callback, &output));
    CHECK(GetTickCount64() - start >= SV_MT_DISPATCH_TOTAL_MS);
    CHECK(output == 42 && calls == 4);
    puts("Running callback completed after deadline; caller output retained.");
    fflush(stdout);

    /* Keep UI busy until the request has cancelled and its caller returned. */
    PostMessageW(g_hMainWindow, WM_APP + 1, 0, 0);
    CHECK(WaitForSingleObject(block_entered, 5000) == WAIT_OBJECT_0);
    bool reported = true;
    HANDLE worker = CreateThread(NULL, 0, pending_request, &reported, 0, NULL);
    CHECK(worker != NULL);
    CHECK(WaitForSingleObject(worker, SV_MT_DISPATCH_TOTAL_MS + 5000) == WAIT_OBJECT_0);
    CHECK(!reported && calls == 4);
    stale = (UINT_PTR)g_svDispatchToken;
    SetEvent(unblock);
    SendMessageW(g_hMainWindow, WM_SV_MAIN_THREAD_DISPATCH, stale, 0);
    CHECK(calls == 4);
    CHECK(g_svPendingDispatches == NULL);
    PostThreadMessageW(ui_tid, WM_QUIT, 0, 0);
    CHECK(WaitForSingleObject(ui, 5000) == WAIT_OBJECT_0);
    CloseHandle(worker);
    CloseHandle(ui);
    CloseHandle(ready);
    CloseHandle(block_entered);
    CloseHandle(unblock);
    printf("Dispatch completion/cancellation: %d failures\n", failures);
    return failures ? 1 : 0;
}
