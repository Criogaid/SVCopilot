/* 离线测试用的假宿主：一个顶层窗口加消息循环，按完整路径加载被测 DLL。
 * 可执行文件必须命名为 synthv-studio.exe，被测 DLL 只在这个进程名下启动服务器。 */
#include <windows.h>
#include <stdio.h>

static UINT dispatch_message;

/* 钩子模式在独立的临时目录运行。sv_eval 先读脚本再派发，收到派发消息才让下一次读取成功。 */
static LRESULT CALLBACK hook_window_proc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    static const wchar_t* const scripts[] = { L"first.lua", L"second.lua", L"third.lua" };
    static size_t next = 1;
    if (message == dispatch_message && next < ARRAYSIZE(scripts)) {
        /* 若移动失败，下一个 sv_eval 会报告对应的脚本打不开。 */
        if (MoveFileW(scripts[next - 1], scripts[next])) ++next;
    }
    return DefWindowProcW(window, message, wp, lp);
}

int wmain(int argc, wchar_t** argv) {
    int hook = argc == 3 && wcscmp(argv[2], L"--hook") == 0;
    if (argc != 2 && !hook) return 2;
    if (hook) {
        dispatch_message = RegisterWindowMessageW(L"SvMcpUiDispatch");
        if (!dispatch_message) return 7;
    }
    WNDCLASSW cls = { 0 };
    cls.lpfnWndProc = hook ? hook_window_proc : DefWindowProcW;
    cls.hInstance = GetModuleHandleW(NULL);
    cls.lpszClassName = L"SvMcpFakeHost";
    if (!RegisterClassW(&cls)) return 3;
    /* ui_main_window 只枚举可见且有标题栏的窗口。把测试窗口放到屏幕外，不抢焦点。 */
    HWND window = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, cls.lpszClassName, L"fake host",
                                  WS_OVERLAPPEDWINDOW, -32000, -32000, 100, 100, NULL, NULL, cls.hInstance, NULL);
    if (!window) return 4;
    if (hook) ShowWindow(window, SW_SHOWNOACTIVATE);
    HMODULE dll = LoadLibraryW(argv[1]);
    if (!dll) return 5;
    if (hook) {
        /* 不调用 DWM。等测试发完并发请求并关闭管道后才处理消息。 */
        getchar();
    } else {
        typedef HRESULT (WINAPI *ExtendFrame)(HWND, const void*);
        ExtendFrame extend = (ExtendFrame)(void*)GetProcAddress(dll, "DwmExtendFrameIntoClientArea");
        if (!extend) return 6;
        int margins[4] = { 0 };
        extend(window, margins);
        /* 模拟宿主仍在初始化。超过单次发送的 1 秒，但在派发的 30 秒预算内恢复。 */
        Sleep(1600);
    }
    MSG message;
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}
