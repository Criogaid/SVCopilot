/* 离线测试用的假宿主。--no-dwm 模拟 RDP 下延迟显示窗口且没有 DWM 回调的启动。
 * 可执行文件必须命名为 synthv-flat.exe，被测 DLL 只在这个进程名下启动服务器。 */
#include <windows.h>

int wmain(int argc, wchar_t** argv) {
    BOOL no_dwm = argc == 3 && wcscmp(argv[2], L"--no-dwm") == 0;
    if (argc != 2 && !no_dwm) return 2;
    WNDCLASSW cls = { 0 };
    cls.lpfnWndProc = DefWindowProcW;
    cls.hInstance = GetModuleHandleW(NULL);
    cls.lpszClassName = L"SvMcpFakeHost";
    if (!RegisterClassW(&cls)) return 3;
    HWND window = CreateWindowExW(WS_EX_TOOLWINDOW, cls.lpszClassName, L"fake host", WS_OVERLAPPEDWINDOW,
                                  -32000, -32000, 100, 100, NULL, NULL, cls.hInstance, NULL);
    if (!window) return 4;
    HMODULE dll = LoadLibraryW(argv[1]);
    if (!dll) return 5;
    if (no_dwm) {
        Sleep(300);
        ShowWindow(window, SW_SHOWNOACTIVATE);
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
    BOOL result;
    while ((result = GetMessageW(&message, NULL, 0, 0)) > 0) DispatchMessageW(&message);
    return result == -1 ? 7 : (int)message.wParam;
}
