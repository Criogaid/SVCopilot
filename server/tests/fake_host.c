/* 离线测试用的假宿主：一个隐藏的顶层窗口加消息循环，按完整路径加载被测 DLL。
 * 可执行文件必须命名为 synthv-studio.exe，被测 DLL 只在这个进程名下启动服务器。 */
#include <windows.h>

int wmain(int argc, wchar_t** argv) {
    if (argc != 2) return 2;
    WNDCLASSW cls = { 0 };
    cls.lpfnWndProc = DefWindowProcW;
    cls.hInstance = GetModuleHandleW(NULL);
    cls.lpszClassName = L"SvMcpFakeHost";
    if (!RegisterClassW(&cls)) return 3;
    HWND window = CreateWindowW(cls.lpszClassName, L"fake host", WS_OVERLAPPEDWINDOW,
                                0, 0, 100, 100, NULL, NULL, cls.hInstance, NULL);
    if (!window) return 4;
    HMODULE dll = LoadLibraryW(argv[1]);
    if (!dll) return 5;
    typedef HRESULT (WINAPI *ExtendFrame)(HWND, const void*);
    ExtendFrame extend = (ExtendFrame)(void*)GetProcAddress(dll, "DwmExtendFrameIntoClientArea");
    if (!extend) return 6;
    int margins[4] = { 0 };
    extend(window, margins);   /* 与真实宿主一样，从界面线程经 DWM 入口挂接派发 */
    /* 模拟宿主仍在初始化。超过单次发送的 1 秒，但在派发的 30 秒预算内恢复。 */
    Sleep(1600);
    MSG message;
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}
