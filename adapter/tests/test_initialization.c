/* Production startup must not publish RPC after failed initialization. */
#include <windows.h>
#include "sv_sdk.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned attempts, delays, threads, handlers, failures_before_success;
static char last_log[160];
static void LogAdapterEvent(const char* text) { snprintf(last_log, sizeof(last_log), "%s", text); }
sv_error_t sv_init(void) { return ++attempts <= failures_before_success ? SV_ERR_NOT_READY : SV_OK; }
static void test_sleep(DWORD delay) { assert(delay == 100); delays++; }
static LONG CALLBACK SvCrashVeh(PEXCEPTION_POINTERS exception) { (void)exception; return 0; }
static PVOID test_handler(ULONG first, PVECTORED_EXCEPTION_HANDLER handler) {
    assert(first == 1 && handler == SvCrashVeh); handlers++; return (void*)1;
}
static DWORD WINAPI RpcServerThread(LPVOID parameter) { (void)parameter; assert(false); return 0; }
static HANDLE test_thread(LPSECURITY_ATTRIBUTES attributes, SIZE_T stack, LPTHREAD_START_ROUTINE entry,
                          LPVOID parameter, DWORD flags, LPDWORD id) {
    assert(!attributes && !stack && entry == RpcServerThread && !parameter && !flags && !id);
    threads++; return (HANDLE)1;
}
#define Sleep test_sleep
#define AddVectoredExceptionHandler test_handler
#define CreateThread test_thread
#include "adapter_init_under_test.c"
int main(void) {
    failures_before_success = 150;
    assert(AdapterInitThread(NULL) == 0);
    assert(attempts == 150 && delays == 150 && !threads && !handlers);
    assert(strstr(last_log, "RPC server not started"));
    attempts = delays = 0;
    failures_before_success = 2;
    assert(AdapterInitThread(NULL) == 0);
    assert(attempts == 3 && delays == 2 && threads == 1 && handlers == 1);
    puts("Adapter startup failure/refusal and successful retry: passed");
    return 0;
}
