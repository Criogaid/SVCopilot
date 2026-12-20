/**
 * Synthesizer V Studio Pro 1.11.0b1 进程内 MCP 服务器。
 * 监听在 Flat 的引擎进程（synthv-studio.mz）和启动器（synthv-flat.exe）里启动。
 * synthv-studio.exe 也会启动监听，离线假宿主用这个进程名；原生工具只接受 1.11.0b1。
 * 保存（含换文件夹的另存）、打开工程、音频导入，以及渲染的 start/status/abort，在各自的字节核对通过后启用。
 * 另存只换工程路径，不改写音频引用。打开不代答音符清理问题。
 * 这一版没有区间导出，也没有可查询的合成任务数，status 不返回 synthesisJobs。
 * 声线里，各组引用、vocalModeInherited，以及音轨上已保存的声库，在字节核对通过后启用。
 * 已安装声库和 vocalModes 走这一版自己的库对象和版本虚表。
 * 音素时值读音符的 attributes.dur（空则用 systemAttributes.dur），按权重摊在音符区间上。
 * sv_host_info 读工程路径（工程 +0x118，没保存过则为空）和宿主自己的未保存判断。
 * 提取音符还没有核对，调用会拒绝。提取音高（0x3A0C）和 Instant Mode 下重置音高（0x3A06）
 * 走命令分发里已核对的编辑器对象。
 *
 * 合规说明见仓库根目录 COMPLIANCE.md：本模块只做互操作，不含任何授权或 DRM 相关代码。
 *
 * 只有三部分：
 *   1. dwmapi.dll 导出转发，让宿主照常使用系统 DWM；
 *   2. 把回调送到宿主界面线程执行；
 *   3. 127.0.0.1 上的 MCP（Streamable HTTP，单次 JSON 响应）。
 * 本文件不包含任何宿主地址；依赖宿主版本的部分都在 sv_lua.c。
 */

#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <dbghelp.h>
#include <stdbool.h>
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "yyjson.h"
#include "sv_lua.h"
#include "sv_voice.h"
#include "sv_project.h"
#include "sv_render.h"
#include "sv_synth_wait.h"

/* 1.11 worktree. The SV2 tree keeps 28765. */
#define MCP_PORT 28761
#define MCP_PATH "/mcp"
#define MCP_MAX_REQUEST_BYTES (16 * 1024 * 1024)
#define MCP_SERVER_NAME "sv-mcp"
#define MCP_SERVER_VERSION "0.1.0"
/* 服务器只在这些进程里启动。引擎代码在 synthv-studio.mz 的主模块里，不在 synthv-flat.exe 里。
   synthv-studio.exe 是离线假宿主的进程名，不是另一套宿主实现。 */
#define HOST_EXE_SV2  L"synthv-studio.exe"
#define HOST_EXE_FLAT L"synthv-flat.exe"
#define HOST_EXE_MZ   L"synthv-studio.mz"

/* 等待界面线程开始执行回调的上限；回调一旦开始就必须等它结束。 */
#define UI_DISPATCH_SEND_TIMEOUT_MS 1000
#define UI_DISPATCH_START_TIMEOUT_MS 30000
/* 单次消息发送超时后，给排队中的回调留出启动时间。 */
#define UI_DISPATCH_CHECK_MS 100

/* 服务器接受的协议版本，第一项是客户端请求未知版本时的回答。 */
static const char* const MCP_PROTOCOL_VERSIONS[] = { "2025-06-18", "2025-03-26" };

/* ------------------------------------------------------------------------ */
/* 1. dwmapi 转发                                                            */
/* ------------------------------------------------------------------------ */

static HMODULE g_realDwmapi;

static FARPROC real_dwm(const char* name) {
    return g_realDwmapi ? GetProcAddress(g_realDwmapi, name) : NULL;
}

static void ui_latch_window(HWND window);

#define DWM_FORWARD(ret, name, proto, args) \
    __declspec(dllexport) ret WINAPI Proxy_##name proto { \
        static ret (WINAPI *fn) proto; \
        if (!fn) fn = (ret (WINAPI *) proto)real_dwm(#name); \
        return fn ? fn args : (ret)0; \
    }

/* 带窗口句柄且在界面线程上被调用的入口，顺带把派发挂到当前窗口上。 */
#define DWM_FORWARD_LATCH(ret, name, proto, args, window) \
    __declspec(dllexport) ret WINAPI Proxy_##name proto { \
        static ret (WINAPI *fn) proto; \
        ui_latch_window(window); \
        if (!fn) fn = (ret (WINAPI *) proto)real_dwm(#name); \
        return fn ? fn args : (ret)0; \
    }

#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wcast-function-type"
DWM_FORWARD_LATCH(HRESULT, DwmExtendFrameIntoClientArea, (HWND w, const void* m), (w, m), w)
DWM_FORWARD_LATCH(HRESULT, DwmSetWindowAttribute, (HWND w, DWORD a, const void* v, DWORD n), (w, a, v, n), w)
DWM_FORWARD_LATCH(BOOL, DwmDefWindowProc, (HWND w, UINT m, WPARAM wp, LPARAM lp, LRESULT* r), (w, m, wp, lp, r), w)
DWM_FORWARD(HRESULT, DwmGetWindowAttribute, (HWND w, DWORD a, void* v, DWORD n), (w, a, v, n))
DWM_FORWARD(HRESULT, DwmIsCompositionEnabled, (BOOL* e), (e))
DWM_FORWARD(HRESULT, DwmFlush, (void), ())
DWM_FORWARD(HRESULT, DwmEnableBlurBehindWindow, (HWND w, const void* b), (w, b))
DWM_FORWARD(HRESULT, DwmEnableComposition, (UINT a), (a))
DWM_FORWARD(HRESULT, DwmEnableMMCSS, (BOOL e), (e))
DWM_FORWARD(HRESULT, DwmGetColorizationColor, (DWORD* c, BOOL* o), (c, o))
DWM_FORWARD(HRESULT, DwmGetCompositionTimingInfo, (HWND w, void* t), (w, t))
DWM_FORWARD(HRESULT, DwmInvalidateIconicBitmaps, (HWND w), (w))
DWM_FORWARD(HRESULT, DwmRegisterThumbnail, (HWND d, HWND s, void* id), (d, s, id))
DWM_FORWARD(HRESULT, DwmUnregisterThumbnail, (void* id), (id))
DWM_FORWARD(HRESULT, DwmUpdateThumbnailProperties, (void* id, const void* p), (id, p))
#pragma GCC diagnostic pop

/* ------------------------------------------------------------------------ */
/* 2. 界面线程派发                                                           */
/* ------------------------------------------------------------------------ */

typedef void (*UiCallback)(void* param);

typedef struct UiDispatch {
    UiCallback callback;
    void* param;
    HANDLE completed;
    UINT_PTR token;
    bool running;
    struct UiDispatch* next;
} UiDispatch;

#define WM_SV_UI_DISPATCH (WM_USER + 0x2876)

/* 消息只携带 token，不携带调用者栈上的指针：超时后再送达的消息找不到条目，自然失效。 */
static SRWLOCK g_dispatchLock = SRWLOCK_INIT;
static UiDispatch* g_pendingDispatches;
static volatile LONG64 g_dispatchToken;

static HWND g_latchedWindow;
static WNDPROC g_originalWndProc;
static UINT g_hookMessage;
static HHOOK g_hook;
static DWORD g_hookThread;

static void ui_execute(UINT_PTR token) {
    AcquireSRWLockExclusive(&g_dispatchLock);
    UiDispatch* entry = g_pendingDispatches;
    while (entry && entry->token != token) entry = entry->next;
    if (!entry || entry->running) {
        ReleaseSRWLockExclusive(&g_dispatchLock);
        return;
    }
    entry->running = true;
    ReleaseSRWLockExclusive(&g_dispatchLock);
    entry->callback(entry->param);
    /* 最后一次访问 entry：等待方此后可以释放它的栈。 */
    SetEvent(entry->completed);
}

static LRESULT CALLBACK ui_window_proc(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
    if (message == WM_SV_UI_DISPATCH) {
        ui_execute((UINT_PTR)wparam);
        return 1;
    }
    return CallWindowProcW(g_originalWndProc, window, message, wparam, lparam);
}

static LRESULT CALLBACK ui_hook_proc(int code, WPARAM wparam, LPARAM lparam) {
    if (code == HC_ACTION) {
        const CWPSTRUCT* sent = (const CWPSTRUCT*)lparam;
        if (sent && sent->message == g_hookMessage) ui_execute((UINT_PTR)sent->wParam);
    }
    return CallNextHookEx(NULL, code, wparam, lparam);
}

static HWND ui_latched_window(void) {
    return (g_latchedWindow && IsWindow(g_latchedWindow)) ? g_latchedWindow : NULL;
}

/* 只能在窗口所属线程调用；DWM 转发入口满足这一点。启动画面销毁后会重新挂到主窗口。 */
static void ui_latch_window(HWND window) {
    if (!window || ui_latched_window()) return;
    if (GetAncestor(window, GA_ROOT) != window) return;
    WNDPROC previous = (WNDPROC)SetWindowLongPtrW(window, GWLP_WNDPROC, (LONG_PTR)ui_window_proc);
    if (previous) {
        g_originalWndProc = previous;
        g_latchedWindow = window;
    }
}

typedef struct { DWORD pid; HWND window; } FindWindowState;

static BOOL CALLBACK ui_find_window_cb(HWND window, LPARAM lparam) {
    FindWindowState* state = (FindWindowState*)lparam;
    DWORD pid = 0;
    GetWindowThreadProcessId(window, &pid);
    if (pid != state->pid || !IsWindowVisible(window)) return TRUE;
    if ((GetWindowLongW(window, GWL_STYLE) & WS_CAPTION) != WS_CAPTION) return TRUE;
    state->window = window;
    return FALSE;
}

/* 宿主不再调用 DWM 时没有已挂接窗口，改用界面线程上的 WH_CALLWNDPROC 钩子。 */
static HWND ui_hook_target(void) {
    FindWindowState state = { GetCurrentProcessId(), NULL };
    EnumWindows(ui_find_window_cb, (LPARAM)&state);
    if (!state.window) return NULL;
    DWORD thread = GetWindowThreadProcessId(state.window, NULL);
    if (!g_hook || thread != g_hookThread) {
        if (g_hook) UnhookWindowsHookEx(g_hook);
        g_hook = SetWindowsHookExW(WH_CALLWNDPROC, ui_hook_proc, NULL, thread);
        if (!g_hook) return NULL;
        g_hookThread = thread;
    }
    return state.window;
}

/* 派发目标：已挂接的窗口，否则界面线程钩子所在的窗口。 */
static HWND ui_dispatch_target(UINT* message) {
    if (!g_hookMessage) g_hookMessage = RegisterWindowMessageW(L"SvMcpUiDispatch");
    *message = WM_SV_UI_DISPATCH;
    HWND window = ui_latched_window();
    if (!window) {
        window = ui_hook_target();
        *message = g_hookMessage;
    }
    return window;
}

/**
 * 在宿主界面线程同步执行 callback。返回 false 表示回调没有执行。
 * 宿主暂时未泵消息时，SendMessageTimeout 可能在接收前撤销消息。启动画面销毁时消息也可能丢失。
 * 回调尚未开始就用同一个 token 重试。ui_execute 在锁内检查 running，迟到或重复的消息不会重做修改。
 */
static bool ui_run(UiCallback callback, void* param) {
    UINT message = 0;
    HWND window = ui_dispatch_target(&message);
    if (!window) return false;

    HANDLE completed = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (!completed) return false;
    UiDispatch entry = { callback, param, completed,
        (UINT_PTR)InterlockedIncrement64(&g_dispatchToken), false, NULL };
    AcquireSRWLockExclusive(&g_dispatchLock);
    entry.next = g_pendingDispatches;
    g_pendingDispatches = &entry;
    ReleaseSRWLockExclusive(&g_dispatchLock);

    DWORD_PTR ignored = 0;
    ULONGLONG started = GetTickCount64();
    DWORD wait = WAIT_TIMEOUT;
    while (window) {
        SendMessageTimeoutW(window, message, (WPARAM)entry.token, 0, SMTO_NORMAL,
                            UI_DISPATCH_SEND_TIMEOUT_MS, &ignored);
        wait = WaitForSingleObject(completed, UI_DISPATCH_CHECK_MS);
        if (wait == WAIT_OBJECT_0 || GetTickCount64() - started >= UI_DISPATCH_START_TIMEOUT_MS) break;
        AcquireSRWLockShared(&g_dispatchLock);
        bool running = entry.running;
        ReleaseSRWLockShared(&g_dispatchLock);
        if (running) break;   /* 回调正在使用 param，下面等它完成。 */
        window = ui_dispatch_target(&message);
    }
    AcquireSRWLockExclusive(&g_dispatchLock);
    if (wait != WAIT_OBJECT_0 && entry.running) {
        ReleaseSRWLockExclusive(&g_dispatchLock);
        /* 回调已在运行并持有 param，不能取消。 */
        wait = WaitForSingleObject(completed, INFINITE);
        AcquireSRWLockExclusive(&g_dispatchLock);
    }
    UiDispatch** link = &g_pendingDispatches;
    while (*link != &entry) link = &(*link)->next;
    *link = entry.next;
    ReleaseSRWLockExclusive(&g_dispatchLock);
    CloseHandle(completed);
    return wait == WAIT_OBJECT_0;
}

/* ------------------------------------------------------------------------ */
/* 3. 工具                                                                   */
/* ------------------------------------------------------------------------ */

/**
 * 工具结果：text 由 malloc 分配并交给调用者释放；is_error 对应 MCP 的 isError。
 * lua_executed 为假表示这次调用确定没有在宿主里执行任何 Lua，出错时调用方可以据此断定工程没有被改动。
 */
typedef struct {
    char* text;
    bool is_error;
    bool lua_executed;
} ToolResult;

/* tools/call 结果里 `_meta` 的键，值对应 ToolResult.lua_executed。 */
#define META_LUA_EXECUTED "sv-mcp/luaExecuted"

typedef ToolResult (*ToolHandler)(yyjson_val* arguments);

typedef struct {
    const char* name;
    const char* description;
    const char* input_schema_json;
    ToolHandler handler;
} Tool;

static ToolResult tool_error(const char* message) {
    ToolResult result = { _strdup(message), true, false };
    return result;
}

typedef struct {
    DWORD ui_thread;
    char exe_path[MAX_PATH * 3];
    char product_version[32];
    SvProjectStatus status;
} HostInfo;

static void host_info_on_ui(void* param) {
    HostInfo* info = (HostInfo*)param;
    info->ui_thread = GetCurrentThreadId();
    info->status = sv_project_status();

    wchar_t path[MAX_PATH];
    if (!GetModuleFileNameW(NULL, path, MAX_PATH)) return;
    WideCharToMultiByte(CP_UTF8, 0, path, -1, info->exe_path, sizeof(info->exe_path), NULL, NULL);

    DWORD handle = 0;
    DWORD size = GetFileVersionInfoSizeW(path, &handle);
    void* block = size ? malloc(size) : NULL;
    VS_FIXEDFILEINFO* fixed = NULL;
    UINT fixed_size = 0;
    if (block && GetFileVersionInfoW(path, 0, size, block)
        && VerQueryValueW(block, L"\\", (void**)&fixed, &fixed_size) && fixed) {
        snprintf(info->product_version, sizeof(info->product_version), "%u.%u.%u.%u",
                 HIWORD(fixed->dwProductVersionMS), LOWORD(fixed->dwProductVersionMS),
                 HIWORD(fixed->dwProductVersionLS), LOWORD(fixed->dwProductVersionLS));
    }
    free(block);
}

static ToolResult tool_host_info(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments))) {
        return tool_error("Invalid arguments: sv_host_info takes no parameters.");
    }
    HostInfo info = { 0 };
    if (!ui_run(host_info_on_ui, &info)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    char image_base[24];
    snprintf(image_base, sizeof(image_base), "0x%llx", (unsigned long long)(uintptr_t)GetModuleHandleW(NULL));

    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_uint(doc, root, "pid", GetCurrentProcessId());
    yyjson_mut_obj_add_uint(doc, root, "uiThreadId", info.ui_thread);
    yyjson_mut_obj_add_str(doc, root, "executable", info.exe_path);
    yyjson_mut_obj_add_str(doc, root, "productVersion", info.product_version);
    yyjson_mut_obj_add_str(doc, root, "imageBase", image_base);
    if (info.status.other_windows >= 0) {
        yyjson_mut_val* window = yyjson_mut_obj_add_obj(doc, root, "window");
        yyjson_mut_obj_add_bool(doc, window, "enabled", info.status.enabled);
        yyjson_mut_obj_add_bool(doc, window, "minimized", info.status.minimized);
        yyjson_mut_obj_add_int(doc, window, "otherWindows", info.status.other_windows);
    } else yyjson_mut_obj_add_null(doc, root, "window");
    if (info.status.file_name) {
        yyjson_mut_val* project = yyjson_mut_obj_add_obj(doc, root, "project");
        yyjson_mut_obj_add_strcpy(doc, project, "fileName", info.status.file_name);
        yyjson_mut_obj_add_bool(doc, project, "modified", info.status.modified);
        free(info.status.file_name);
    } else yyjson_mut_obj_add_null(doc, root, "project");
    ToolResult result = { yyjson_mut_write(doc, 0, NULL), false, false };
    yyjson_mut_doc_free(doc);
    return result;
}

/* ---- 经宿主 Lua 引擎实现的工具 ---- */

/* 构建时嵌入固定工具的 Lua 源码（路径相对 server/，即 build.bat 的工作目录）。 */
__asm__(".section .rdata,\"dr\"\n"
        "sv_lua_project_overview:\n"
        ".incbin \"lua/project_overview.lua\"\n"
        ".byte 0\n"
        ".text\n");
extern const char sv_lua_project_overview[];
__asm__(".section .rdata,\"dr\"\n"
        "sv_lua_check_project:\n"
        ".incbin \"lua/check_project.lua\"\n"
        ".byte 0\n"
        ".text\n");
extern const char sv_lua_check_project[];

typedef struct {
    const char* source;
    const char* args;     /* JSON text of "args", or NULL */
    SvLuaResult result;
} LuaCall;

static void lua_call_on_ui(void* param) {
    LuaCall* call = (LuaCall*)param;
    /* Read every group's vocalModeInherited in the same UI-thread turn, just before the script runs. */
    char* inherited = sv_voice_inheritance_snapshot();
    call->result = sv_lua_run(call->source, call->args, inherited);
    free(inherited);
    if (!call->result.deferred) return;
    /* SVMCP.setVocalModeInherited: applied right after the script, on the same UI-thread turn, so the
       changes join the script's undo record. */
    SvVoiceResult applied = sv_voice_apply_deferred_inheritance(call->result.deferred);
    free(call->result.deferred);
    call->result.deferred = NULL;
    if (!applied.ok) {
        const char* prefix = "The script ran and its own edits stay in the project, but its SVMCP.setVocalModeInherited "
                             "requests were not all applied: ";
        const char* reason = applied.text ? applied.text : "unknown error";
        char* text = malloc(strlen(prefix) + strlen(reason) + 1);
        if (text) {
            strcpy(text, prefix);
            strcat(text, reason);
            free(call->result.text);
            call->result.text = text;
            call->result.ok = false;
        }
    }
    free(applied.text);
}

static ToolResult run_lua_call(LuaCall* call) {
    if (!ui_run(lua_call_on_ui, call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call->result.text, !call->result.ok, call->result.executed };
    return result;
}

typedef struct {
    bool overview;
    SvLuaResult result;
    yyjson_mut_doc* doc;
} ProjectReport;

/* 同一次 UI 派发里取得轨道、组和宿主解析的路径，文件系统检查留给 HTTP 线程。 */
static void project_report_on_ui(void* param) {
    ProjectReport* call = param;
    call->result = sv_lua_run(call->overview ? sv_lua_project_overview : sv_lua_check_project, NULL, NULL);
    if (!call->result.ok) return;
    yyjson_doc* parsed = yyjson_read(call->result.text, strlen(call->result.text), 0);
    yyjson_mut_doc* doc = yyjson_doc_mut_copy(parsed, NULL);
    yyjson_doc_free(parsed);
    yyjson_mut_val* root = yyjson_mut_doc_get_root(doc);
    yyjson_mut_val* tracks = yyjson_mut_obj_get(root, call->overview ? "tracks" : "audioTracks");
    if (!yyjson_mut_is_arr(tracks)) {
        yyjson_mut_doc_free(doc);
        return;
    }
    size_t index, count;
    yyjson_mut_val* item;
    yyjson_mut_arr_foreach(tracks, index, count, item) {
        if (call->overview && !yyjson_mut_get_bool(yyjson_mut_obj_get(item, "instrumental"))) continue;
        int track = call->overview ? (int)index + 1 : (int)yyjson_mut_get_sint(yyjson_mut_obj_get(item, "track"));
        char* path = sv_project_audio_path(track);
        if (path) yyjson_mut_obj_add_strcpy(doc, item, "audioPath", path);
        else yyjson_mut_obj_add_null(doc, item, "audioPath");
        free(path);
    }
    if (call->overview) {
        call->doc = doc;
        return;
    }
    yyjson_mut_val* findings = yyjson_mut_obj_get(root, "findings");
    yyjson_mut_val* summary = yyjson_mut_obj_get(root, "summary");
    yyjson_mut_val* groups = yyjson_mut_obj_remove_key(root, "modeGroups");
    yyjson_mut_val* sung = yyjson_mut_obj_remove_key(root, "sungGroups");
    if (!findings || !summary || !yyjson_mut_is_arr(groups) || !yyjson_mut_is_arr(sung)) {
        yyjson_mut_doc_free(doc);
        return;
    }
    int64_t warnings = yyjson_mut_get_sint(yyjson_mut_obj_get(summary, "warnings"));
    bool unverified = false;
    yyjson_mut_arr_foreach(groups, index, count, item) {
        int track = (int)yyjson_mut_get_sint(yyjson_mut_obj_get(item, "track"));
        int group = (int)yyjson_mut_get_sint(yyjson_mut_obj_get(item, "group"));
        int inherited = sv_voice_read_inherited(track, group);
        if (inherited < 0) { unverified = true; continue; }
        if (!inherited) continue;
        yyjson_mut_val* f = yyjson_mut_arr_add_obj(doc, findings);
        yyjson_mut_obj_add_str(doc, f, "severity", "warning");
        yyjson_mut_obj_add_str(doc, f, "code", "inherited_modes_ignored");
        yyjson_mut_obj_add_int(doc, f, "track", track);
        yyjson_mut_obj_add_val(doc, f, "trackName", yyjson_mut_val_mut_copy(doc, yyjson_mut_obj_get(item, "trackName")));
        yyjson_mut_obj_add_int(doc, f, "group", group);
        yyjson_mut_obj_add_val(doc, f, "groupName", yyjson_mut_val_mut_copy(doc, yyjson_mut_obj_get(item, "groupName")));
        yyjson_mut_obj_add_str(doc, f, "message", "the group sets its own vocal modes but still inherits the track's, so they are ignored; "
                               "call SVMCP.setVocalModeInherited(ref, false) or sv_vocal_mode_inheritance");
        warnings++;
    }
    bool singers_unverified = false;
    yyjson_mut_arr_foreach(sung, index, count, item) {
        int track = (int)yyjson_mut_get_sint(yyjson_mut_obj_get(item, "track"));
        int group = (int)yyjson_mut_get_sint(yyjson_mut_obj_get(item, "group"));
        int bound = sv_voice_group_has_singer(track, group);
        if (bound < 0) { singers_unverified = true; continue; }
        if (bound) continue;
        yyjson_mut_val* f = yyjson_mut_arr_add_obj(doc, findings);
        yyjson_mut_obj_add_str(doc, f, "severity", "warning");
        yyjson_mut_obj_add_str(doc, f, "code", "no_singer");
        yyjson_mut_obj_add_int(doc, f, "track", track);
        yyjson_mut_obj_add_val(doc, f, "trackName", yyjson_mut_val_mut_copy(doc, yyjson_mut_obj_get(item, "trackName")));
        yyjson_mut_obj_add_int(doc, f, "group", group);
        yyjson_mut_obj_add_val(doc, f, "groupName", yyjson_mut_val_mut_copy(doc, yyjson_mut_obj_get(item, "groupName")));
        yyjson_mut_obj_add_str(doc, f, "message", "the group has notes but neither it nor its track has a singer, so the host "
                               "does not synthesize them; bind one with sv_set_singer (sv_list_singers lists installed singers)");
        warnings++;
    }
    yyjson_mut_obj_put(summary, yyjson_mut_str(doc, "warnings"), yyjson_mut_sint(doc, warnings));
    yyjson_mut_obj_add_bool(doc, summary, "inheritanceChecked", !unverified);
    yyjson_mut_obj_add_bool(doc, summary, "singersChecked", !singers_unverified);
    call->doc = doc;
}

static void check_audio_files(yyjson_mut_doc* doc, bool overview) {
    yyjson_mut_val* root = yyjson_mut_doc_get_root(doc);
    yyjson_mut_val* tracks = overview ? yyjson_mut_obj_get(root, "tracks") : yyjson_mut_obj_remove_key(root, "audioTracks");
    yyjson_mut_val* findings = yyjson_mut_obj_get(root, "findings");
    bool checked = true;
    int warnings = 0;
    size_t index, count;
    yyjson_mut_val* item;
    yyjson_mut_arr_foreach(tracks, index, count, item) {
        yyjson_mut_val* path = yyjson_mut_obj_get(item, "audioPath");
        if (!path) continue;
        int exists = sv_audio_file_exists(yyjson_mut_get_str(path));
        if (overview) {
            if (exists < 0) yyjson_mut_obj_add_null(doc, item, "audioExists");
            else yyjson_mut_obj_add_bool(doc, item, "audioExists", exists);
            continue;
        }
        if (exists == 1) continue;
        if (exists < 0) checked = false;
        yyjson_mut_val* f = yyjson_mut_arr_add_obj(doc, findings);
        yyjson_mut_obj_add_str(doc, f, "severity", "warning");
        yyjson_mut_obj_add_str(doc, f, "code", exists == 0 ? "missing_audio" : "audio_unverified");
        yyjson_mut_obj_add_int(doc, f, "track", yyjson_mut_get_sint(yyjson_mut_obj_get(item, "track")));
        yyjson_mut_obj_add_val(doc, f, "trackName", yyjson_mut_val_mut_copy(doc, yyjson_mut_obj_get(item, "trackName")));
        yyjson_mut_obj_add_val(doc, f, "audioPath", yyjson_mut_val_mut_copy(doc, path));
        yyjson_mut_obj_add_str(doc, f, "message", exists == 0 ? "the audio track's file is missing or is a directory"
                                                             : "could not resolve or check the audio track's file");
        warnings++;
    }
    if (!overview) {
        yyjson_mut_val* summary = yyjson_mut_obj_get(root, "summary");
        int64_t total = yyjson_mut_get_sint(yyjson_mut_obj_get(summary, "warnings")) + warnings;
        yyjson_mut_obj_put(summary, yyjson_mut_str(doc, "warnings"), yyjson_mut_sint(doc, total));
        yyjson_mut_obj_add_bool(doc, summary, "audioChecked", checked);
    }
}

static ToolResult project_report(bool overview) {
    ProjectReport call = { .overview = overview };
    if (!ui_run(project_report_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    if (!call.result.ok) return (ToolResult){ call.result.text, true, call.result.executed };
    free(call.result.text);
    if (call.doc) check_audio_files(call.doc, overview);
    char* text = call.doc ? yyjson_mut_write(call.doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL) : NULL;
    yyjson_mut_doc_free(call.doc);
    if (!text) return (ToolResult){ _strdup("Could not construct the project report."), true, true };
    return (ToolResult){ text, false, true };
}

static ToolResult tool_project_overview(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments))) {
        return tool_error("Invalid arguments: sv_project_overview takes no parameters.");
    }
    return project_report(true);
}

static ToolResult tool_check_project(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments))) {
        return tool_error("Invalid arguments: sv_check_project takes no parameters.");
    }
    return project_report(false);
}

/* "args" is handed to the script as JSON text and decoded there into SVMCP.args. */
#define EVAL_ARGS_MAX_BYTES (16u * 1024u * 1024u)

static ToolResult tool_eval(yyjson_val* arguments) {
    yyjson_val* source = yyjson_obj_get(arguments, "source");
    yyjson_val* args = yyjson_obj_get(arguments, "args");
    if (!yyjson_is_str(source) || yyjson_obj_size(arguments) != (args ? 2u : 1u)) {
        return tool_error("Invalid arguments: expected \"source\", a string of Lua source, and optionally \"args\", "
                          "an object the script reads as SVMCP.args.");
    }
    if (strlen(yyjson_get_str(source)) != yyjson_get_len(source)) {
        return tool_error("Invalid arguments: \"source\" must not contain NUL characters.");
    }
    if (args && !yyjson_is_obj(args)) {
        return tool_error("Invalid arguments: \"args\" must be an object; the script reads it as SVMCP.args.");
    }
    size_t args_length = 0;
    char* args_text = args ? yyjson_val_write(args, YYJSON_WRITE_ALLOW_INVALID_UNICODE, &args_length) : NULL;
    if (args && !args_text) return tool_error("Out of memory while preparing \"args\".");
    if (args_length > EVAL_ARGS_MAX_BYTES) {
        free(args_text);
        return tool_error("Invalid arguments: \"args\" must be under 16 MiB as JSON; "
                          "pass large data in a file read with SVMCP.readJson.");
    }
    LuaCall call = { .source = yyjson_get_str(source), .args = args_text };
    ToolResult result = run_lua_call(&call);
    free(args_text);
    return result;
}

/* ---- Native voice / singer tools ---- */

typedef enum { VOICE_LIST_SINGERS, VOICE_SET_SINGER, VOICE_MODE_INHERITANCE } VoiceOp;

typedef struct {
    VoiceOp op;
    int track_index;
    int group_index;
    const char* singer;
    bool has_language_override;
    const char* language_override;
    int inherited;
    SvVoiceResult result;
} VoiceCall;

static void voice_call_on_ui(void* param) {
    VoiceCall* call = (VoiceCall*)param;
    if (call->op == VOICE_MODE_INHERITANCE) {
        call->result = sv_voice_vocal_mode_inheritance(call->track_index, call->group_index, call->inherited);
    } else if (call->op == VOICE_SET_SINGER) {
        call->result = sv_voice_set_singer(call->track_index, call->group_index, call->singer,
                                           call->has_language_override, call->language_override);
    } else {
        call->result = sv_voice_list_singers();
    }
}

static ToolResult tool_list_singers(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments) != 0)) {
        return tool_error("Invalid arguments: sv_list_singers takes no parameters.");
    }
    VoiceCall call = { .op = VOICE_LIST_SINGERS };
    if (!ui_run(voice_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

static bool valid_json_cstr(yyjson_val* val) {
    return yyjson_is_str(val) && strlen(yyjson_get_str(val)) == yyjson_get_len(val);
}

static ToolResult tool_set_singer(yyjson_val* arguments) {
    if (!yyjson_is_obj(arguments)) {
        return tool_error("Invalid arguments: expected an object with \"trackIndex\" and \"singer\".");
    }
    yyjson_val* track_val = yyjson_obj_get(arguments, "trackIndex");
    yyjson_val* singer_val = yyjson_obj_get(arguments, "singer");
    yyjson_val* group_val = yyjson_obj_get(arguments, "groupIndex");
    yyjson_val* lang_val = yyjson_obj_get(arguments, "languageOverride");

    size_t expected = 2 + (group_val ? 1 : 0) + (lang_val ? 1 : 0);
    if (!yyjson_is_int(track_val) || !valid_json_cstr(singer_val) || yyjson_obj_size(arguments) != expected) {
        return tool_error("Invalid arguments: expected \"trackIndex\" (1-based integer), \"singer\" (string), and optional \"groupIndex\" / \"languageOverride\".");
    }
    int64_t track_index = yyjson_get_sint(track_val);
    int64_t group_index = 1;
    if (group_val) {
        if (!yyjson_is_int(group_val)) return tool_error("Invalid arguments: \"groupIndex\" must be a 1-based integer.");
        group_index = yyjson_get_sint(group_val);
    }
    if (track_index < 1 || track_index > 4096 || group_index < 1 || group_index > 65536) {
        return tool_error("Invalid arguments: trackIndex and groupIndex must be positive 1-based integers.");
    }
    if (lang_val && !valid_json_cstr(lang_val)) {
        return tool_error("Invalid arguments: \"languageOverride\" must be a string without NUL characters.");
    }

    VoiceCall call = {
        .op = VOICE_SET_SINGER,
        .track_index = (int)track_index,
        .group_index = (int)group_index,
        .singer = yyjson_get_str(singer_val),
        .has_language_override = lang_val != NULL,
        .language_override = lang_val ? yyjson_get_str(lang_val) : NULL,
    };
    if (!ui_run(voice_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

static ToolResult tool_vocal_mode_inheritance(yyjson_val* arguments) {
    if (!yyjson_is_obj(arguments)) {
        return tool_error("Invalid arguments: expected an object with \"trackIndex\".");
    }
    yyjson_val* track_val = yyjson_obj_get(arguments, "trackIndex");
    yyjson_val* group_val = yyjson_obj_get(arguments, "groupIndex");
    yyjson_val* inherited_val = yyjson_obj_get(arguments, "inherited");
    size_t expected = 1 + (group_val ? 1 : 0) + (inherited_val ? 1 : 0);
    if (!yyjson_is_int(track_val) || yyjson_obj_size(arguments) != expected) {
        return tool_error("Invalid arguments: expected \"trackIndex\" (1-based integer) and optional \"groupIndex\" / \"inherited\".");
    }
    if (group_val && !yyjson_is_int(group_val)) {
        return tool_error("Invalid arguments: \"groupIndex\" must be a 1-based integer.");
    }
    if (inherited_val && !yyjson_is_bool(inherited_val)) {
        return tool_error("Invalid arguments: \"inherited\" must be a boolean.");
    }
    if (inherited_val && !group_val) {
        return tool_error("Invalid arguments: \"inherited\" requires \"groupIndex\".");
    }
    int64_t track_index = yyjson_get_sint(track_val);
    int64_t group_index = group_val ? yyjson_get_sint(group_val) : 0;
    if (track_index < 1 || track_index > 4096 || (group_val && (group_index < 1 || group_index > 65536))) {
        return tool_error("Invalid arguments: trackIndex and groupIndex must be positive 1-based integers.");
    }

    VoiceCall call = {
        .op = VOICE_MODE_INHERITANCE,
        .track_index = (int)track_index,
        .group_index = (int)group_index,
        .inherited = inherited_val ? (yyjson_get_bool(inherited_val) ? 1 : 0) : -1,
    };
    if (!ui_run(voice_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

#define TIMING_GROUP_LIMIT 256

typedef struct {
    SvTimingTarget targets[TIMING_GROUP_LIMIT];
    int count;
    bool batch;
    SvVoiceResult result;
} TimingCall;

static void timing_on_ui(void* param) {
    TimingCall* call = param;
    call->result = sv_voice_phoneme_timing(call->targets, call->count, call->batch);
}

static const char* timing_target(yyjson_val* args, SvTimingTarget* target) {
    if (!yyjson_is_obj(args)) return "expected an object with \"trackIndex\".";
    yyjson_val* track = yyjson_obj_get(args, "trackIndex");
    yyjson_val* group = yyjson_obj_get(args, "groupIndex");
    if (!yyjson_is_int(track) || (group && !yyjson_is_int(group)) || yyjson_obj_size(args) != (group ? 2u : 1u)) {
        return "expected \"trackIndex\" (1-based integer) and optional \"groupIndex\" (1-based integer).";
    }
    int64_t ti = yyjson_get_sint(track), gi = group ? yyjson_get_sint(group) : 1;
    if (ti < 1 || ti > 4096 || gi < 1 || gi > 65536) {
        return "trackIndex and groupIndex must be positive 1-based integers. Maximums are 4096 and 65536.";
    }
    *target = (SvTimingTarget){ (int)ti, (int)gi };
    return NULL;
}

static ToolResult tool_phoneme_timing(yyjson_val* arguments) {
    yyjson_val* groups = yyjson_obj_get(arguments, "groups");
    if (groups && (yyjson_obj_size(arguments) != 1 || !yyjson_arr_size(groups) || yyjson_arr_size(groups) > TIMING_GROUP_LIMIT)) {
        return tool_error("Invalid arguments: pass groups alone as an array of 1 to 256 targets.");
    }
    TimingCall call = { .count = groups ? (int)yyjson_arr_size(groups) : 1, .batch = groups != NULL };
    for (int i = 0; i < call.count; ++i) {
        const char* problem = timing_target(groups ? yyjson_arr_get(groups, (size_t)i) : arguments, &call.targets[i]);
        if (problem) {
            char message[224];
            if (groups) snprintf(message, sizeof(message), "Invalid arguments: groups entry %d: %s", i + 1, problem);
            else snprintf(message, sizeof(message), "Invalid arguments: %s", problem);
            return tool_error(message);
        }
    }
    if (!ui_run(timing_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

typedef struct {
    const char* path;
    bool overwrite;
    SvProjectResult result;
} SaveCall;

static void save_call_on_ui(void* param) {
    SaveCall* call = (SaveCall*)param;
    call->result = sv_project_save(call->path, call->overwrite);
}

static ToolResult tool_save_project(yyjson_val* arguments) {
    if (arguments && !yyjson_is_obj(arguments)) {
        return tool_error("Invalid arguments: expected an object with optional \"path\" and \"overwrite\".");
    }
    yyjson_val* path_val = arguments ? yyjson_obj_get(arguments, "path") : NULL;
    yyjson_val* overwrite_val = arguments ? yyjson_obj_get(arguments, "overwrite") : NULL;
    size_t expected = (path_val ? 1 : 0) + (overwrite_val ? 1 : 0);
    if (arguments && yyjson_obj_size(arguments) != expected) {
        return tool_error("Invalid arguments: sv_save_project accepts only \"path\" and \"overwrite\".");
    }
    if (path_val && (!valid_json_cstr(path_val) || yyjson_get_len(path_val) == 0)) {
        return tool_error("Invalid arguments: \"path\" must be a non-empty string without NUL characters.");
    }
    if (overwrite_val && !yyjson_is_bool(overwrite_val)) {
        return tool_error("Invalid arguments: \"overwrite\" must be a boolean.");
    }
    if (overwrite_val && !path_val) {
        return tool_error("Invalid arguments: \"overwrite\" requires \"path\".");
    }

    SaveCall call = {
        .path = path_val ? yyjson_get_str(path_val) : NULL,
        .overwrite = overwrite_val && yyjson_get_bool(overwrite_val),
    };
    if (!ui_run(save_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

typedef struct {
    const char* path;
    SvProjectResult result;
} AudioImportCall;

static void audio_import_on_ui(void* param) {
    AudioImportCall* call = (AudioImportCall*)param;
    call->result = sv_project_add_audio_track(call->path);
}

static ToolResult tool_add_audio_track(yyjson_val* arguments) {
    yyjson_val* path_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "path") : NULL;
    if (!path_val || yyjson_obj_size(arguments) != 1) {
        return tool_error("Invalid arguments: expected an object with only \"path\".");
    }
    if (!valid_json_cstr(path_val) || yyjson_get_len(path_val) == 0) {
        return tool_error("Invalid arguments: \"path\" must be a non-empty string without NUL characters.");
    }

    AudioImportCall call = { .path = yyjson_get_str(path_val) };
    if (!ui_run(audio_import_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, call.result.lua_executed };
    return result;
}

typedef struct {
    int track_index;
    const char* language;
    double sensitivity;
    bool round_pitch;
    bool lyrics;
    int tracks_before;
    bool poll;
    SvProjectResult result;
} ExtractCall;

static void extract_on_ui(void* param) {
    ExtractCall* call = (ExtractCall*)param;
    call->result = call->poll ? sv_project_extract_notes_poll(call->tracks_before, call->track_index)
                              : sv_project_extract_notes(call->track_index, call->language, call->sensitivity,
                                                         call->round_pitch, call->lyrics, &call->tracks_before);
}

#define EXTRACT_POLL_MS 500

static ToolResult tool_extract_notes(yyjson_val* arguments) {
    if (!yyjson_is_obj(arguments)) {
        return tool_error("Invalid arguments: expected an object with \"trackIndex\".");
    }
    yyjson_val* track_val = yyjson_obj_get(arguments, "trackIndex");
    yyjson_val* language_val = yyjson_obj_get(arguments, "language");
    yyjson_val* sensitivity_val = yyjson_obj_get(arguments, "sensitivity");
    yyjson_val* round_val = yyjson_obj_get(arguments, "roundPitch");
    yyjson_val* lyrics_val = yyjson_obj_get(arguments, "lyrics");
    yyjson_val* timeout_val = yyjson_obj_get(arguments, "timeoutSeconds");
    size_t expected = 1 + (language_val ? 1 : 0) + (sensitivity_val ? 1 : 0) + (round_val ? 1 : 0)
                    + (lyrics_val ? 1 : 0) + (timeout_val ? 1 : 0);
    if (!yyjson_is_int(track_val) || yyjson_obj_size(arguments) != expected) {
        return tool_error("Invalid arguments: expected \"trackIndex\" (1-based integer) and optional \"language\", "
                          "\"sensitivity\", \"roundPitch\", \"lyrics\", \"timeoutSeconds\".");
    }
    int64_t track_index = yyjson_get_sint(track_val);
    if (track_index < 1 || track_index > 4096) {
        return tool_error("Invalid arguments: \"trackIndex\" must be a positive 1-based integer.");
    }
    const char* language = "";
    if (language_val) {
        const char* text = valid_json_cstr(language_val) ? yyjson_get_str(language_val) : NULL;
        if (text && strcmp(text, "auto") == 0) language = "";
        else if (text && (strcmp(text, "japanese") == 0 || strcmp(text, "english") == 0 || strcmp(text, "mandarin") == 0)) language = text;
        else return tool_error("Invalid arguments: \"language\" must be \"auto\", \"japanese\", \"english\" or \"mandarin\".");
    }
    double sensitivity = 80.0;
    if (sensitivity_val) {
        if (!yyjson_is_num(sensitivity_val)) return tool_error("Invalid arguments: \"sensitivity\" must be a number from 0 to 100.");
        sensitivity = yyjson_get_num(sensitivity_val);
        if (!(sensitivity >= 0.0 && sensitivity <= 100.0)) {
            return tool_error("Invalid arguments: \"sensitivity\" must be a number from 0 to 100.");
        }
    }
    if ((round_val && !yyjson_is_bool(round_val)) || (lyrics_val && !yyjson_is_bool(lyrics_val))) {
        return tool_error("Invalid arguments: \"roundPitch\" and \"lyrics\" must be booleans.");
    }
    int64_t timeout = 600;
    if (timeout_val) {
        if (!yyjson_is_int(timeout_val) || yyjson_get_sint(timeout_val) < 1 || yyjson_get_sint(timeout_val) > 3600) {
            return tool_error("Invalid arguments: \"timeoutSeconds\" must be an integer from 1 to 3600.");
        }
        timeout = yyjson_get_sint(timeout_val);
    }

    ExtractCall call = {
        .track_index = (int)track_index,
        .language = language,
        .sensitivity = sensitivity,
        .round_pitch = round_val && yyjson_get_bool(round_val),
        .lyrics = lyrics_val && yyjson_get_bool(lyrics_val),
    };
    if (!ui_run(extract_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    if (!call.result.ok) {
        ToolResult failed = { call.result.text, true, false };
        return failed;
    }
    ULONGLONG deadline = GetTickCount64() + (ULONGLONG)timeout * 1000;
    call.poll = true;
    for (;;) {
        Sleep(EXTRACT_POLL_MS);
        /* The host converts on its UI thread, which then stays busy for many seconds: a dispatch that does not start
           in time is retried while the host window exists. */
        bool polled = ui_run(extract_on_ui, &call);
        if (!polled) {
            UINT message = 0;
            if (!ui_dispatch_target(&message)) return tool_error("The host window went away while the conversion ran.");
        } else if (call.result.text) {
            break;
        }
        if (GetTickCount64() >= deadline) {
            return tool_error("The host has not added the converted track yet; it may still be working (check the "
                              "project with sv_project_overview later) or it may have shown an error in its window.");
        }
    }
    ToolResult result = { call.result.text, !call.result.ok, call.result.lua_executed };
    return result;
}

static void extract_pitch_on_ui(void* param) {
    SvProjectResult* result = param;
    *result = sv_project_extract_pitch();
}

static ToolResult tool_extract_pitch(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments))) {
        return tool_error("Invalid arguments: sv_extract_pitch takes no parameters.");
    }
    SvProjectResult result = { 0 };
    if (!ui_run(extract_pitch_on_ui, &result)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult out = { result.text, !result.ok, false };
    return out;
}

static void reset_pitch_on_ui(void* param) {
    SvProjectResult* result = param;
    *result = sv_project_reset_pitch();
}

static ToolResult tool_reset_pitch(yyjson_val* arguments) {
    if (arguments && (!yyjson_is_obj(arguments) || yyjson_obj_size(arguments))) {
        return tool_error("Invalid arguments: sv_reset_pitch takes no parameters.");
    }
    SvProjectResult result = { 0 };
    if (!ui_run(reset_pitch_on_ui, &result)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult out = { result.text, !result.ok, false };
    return out;
}

/* How long sv_open_project waits for the host to finish, for example while it asks the user a question. */
#define OPEN_WAIT_MS 60000
#define OPEN_POLL_MS 200
/*
 * How long sv_open_project first waits for the host to finish synthesizing the open project. Opening a project while
 * the host still synthesizes edited groups can leave those groups with their old audio in later exports of the
 * newly opened file, with no error (seen after an sv_eval edit, sv_save_project and an immediate open of the saved
 * file); the host's own export waits on the same count before it writes.
 */
#define SYNTH_WAIT_SECONDS 180

typedef struct {
    int jobs;
    const char* error;
} SynthPoll;

static void synth_pending_on_ui(void* param) {
    SynthPoll* poll = param;
    poll->error = sv_render_synth_pending(&poll->jobs);
}

/* Each dispatch just samples the host. Only the HTTP worker sleeps. */
static ToolResult wait_for_synthesis(int seconds, ULONGLONG* elapsed) {
    ULONGLONG started = GetTickCount64();
    SvSynthWindow window = { 0 };
    ULONGLONG limit = (ULONGLONG)seconds * 1000;
    SynthPoll poll = { 0 };
    for (;;) {
        if (!ui_run(synth_pending_on_ui, &poll)) {
            return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
        }
        if (poll.error) return tool_error(poll.error);
        ULONGLONG now = GetTickCount64();
        *elapsed = now - started;
        if (sv_synth_settled(&window, now, poll.jobs) && *elapsed <= limit) return (ToolResult){ 0 };
        if (*elapsed >= limit) {
            char message[224];
            snprintf(message, sizeof(message), "Synthesis did not stay idle for %d ms within %d s (%d jobs at last "
                     "check). No operation was started. Check sv_render status and retry.", SYNTH_SETTLE_MS, seconds, poll.jobs);
            return tool_error(message);
        }
        DWORD remaining = (DWORD)(limit - *elapsed);
        Sleep(remaining < SYNTH_POLL_MS ? remaining : SYNTH_POLL_MS);
    }
}

static ToolResult tool_wait_synthesis(yyjson_val* arguments) {
    yyjson_val* timeout = yyjson_obj_get(arguments, "timeoutSeconds");
    if (yyjson_obj_size(arguments) != (timeout ? 2u : 1u)) {
        return tool_error("Invalid arguments: waitSynthesis accepts only action and optional timeoutSeconds.");
    }
    if (timeout && (!yyjson_is_int(timeout) || yyjson_get_sint(timeout) < 1 || yyjson_get_sint(timeout) > 300)) {
        return tool_error("Invalid arguments: timeoutSeconds must be an integer from 1 to 300.");
    }
    ULONGLONG elapsed;
    ToolResult result = wait_for_synthesis(timeout ? (int)yyjson_get_sint(timeout) : SYNTH_WAIT_SECONDS, &elapsed);
    if (result.is_error) return result;
    char text[112];
    snprintf(text, sizeof(text), "{\"ready\":true,\"synthesisJobs\":0,\"waitedMs\":%llu}", (unsigned long long)elapsed);
    result.text = _strdup(text);
    return result;
}

typedef struct {
    const char* path;
    bool discard_changes;
    SvNoteCleanup note_cleanup;
    bool poll;
    bool last;
    SvProjectOpenWait wait;
    SvProjectResult result;
} OpenCall;

static void open_call_on_ui(void* param) {
    OpenCall* call = (OpenCall*)param;
    call->result = call->poll ? sv_project_open_poll(&call->wait, call->last)
                              : sv_project_open(call->path, call->discard_changes, call->note_cleanup, &call->wait);
}

static ToolResult tool_open_project(yyjson_val* arguments) {
    yyjson_val* path_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "path") : NULL;
    yyjson_val* discard_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "discardChanges") : NULL;
    yyjson_val* cleanup_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "noteCleanup") : NULL;
    if (!path_val || yyjson_obj_size(arguments) != 1 + (discard_val ? 1u : 0u) + (cleanup_val ? 1u : 0u)) {
        return tool_error("Invalid arguments: expected an object with \"path\" and optional \"discardChanges\" "
                          "and \"noteCleanup\".");
    }
    if (!valid_json_cstr(path_val) || yyjson_get_len(path_val) == 0) {
        return tool_error("Invalid arguments: \"path\" must be a non-empty string without NUL characters.");
    }
    if (discard_val && !yyjson_is_bool(discard_val)) {
        return tool_error("Invalid arguments: \"discardChanges\" must be a boolean.");
    }
    SvNoteCleanup note_cleanup = SV_NOTE_CLEANUP_KEEP;
    if (cleanup_val) {
        if (yyjson_equals_str(cleanup_val, "keep")) note_cleanup = SV_NOTE_CLEANUP_KEEP;
        else if (yyjson_equals_str(cleanup_val, "clean")) note_cleanup = SV_NOTE_CLEANUP_CLEAN;
        else if (yyjson_equals_str(cleanup_val, "ask")) note_cleanup = SV_NOTE_CLEANUP_ASK;
        else {
            return tool_error("Invalid arguments: \"noteCleanup\" must be \"keep\", \"clean\" or \"ask\".");
        }
    }

    OpenCall call = { .path = yyjson_get_str(path_val), .discard_changes = discard_val && yyjson_get_bool(discard_val),
                      .note_cleanup = note_cleanup };
    ULONGLONG elapsed;
    ToolResult settled = wait_for_synthesis(SYNTH_WAIT_SECONDS, &elapsed);
    if (settled.is_error) return settled;
    if (!ui_run(open_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ULONGLONG started = GetTickCount64();
    while (!call.result.ok && !call.result.text) {
        Sleep(OPEN_POLL_MS);
        call.poll = true;
        call.last = GetTickCount64() - started >= OPEN_WAIT_MS;
        if (!ui_run(open_call_on_ui, &call)) {
            sv_project_open_abandon(&call.wait);
            return tool_error("The host UI thread stopped answering while the project was opening.");
        }
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

/* How long action "wait" of sv_render waits for an export to finish. */
#define RENDER_WAIT_MS 300000
/* How long action "start" of sv_render waits for open synthesis jobs before it refuses. */
#define RENDER_SYNTH_WAIT_MS 60000
#define RENDER_DESTINATION_MAX 1024
#define RENDER_FILENAME_MAX 200
#define RENDER_POLL_MS 500
#define RENDER_TRACKS_MAX 256

static void synth_jobs_on_ui(void* param) {
    *(int*)param = sv_render_synth_jobs();
}

typedef enum { RENDER_START, RENDER_STATUS, RENDER_ABORT, RENDER_BUSY } RenderAction;

typedef struct {
    RenderAction action;
    bool overwrite;
    const char* destination;   /* NULL keeps the project's setting */
    const char* filename;
    int mixdown;                 /* -1 keeps the project's setting */
    const char* tracks[RENDER_TRACKS_MAX];
    int track_count;             /* -1 keeps the project's setting */
    bool has_range;
    double range[2];             /* seconds from the start of the timeline */
    SvRenderFormat format;
    bool busy;
    SvRenderResult result;
} RenderCall;


static void render_call_on_ui(void* param) {
    RenderCall* call = (RenderCall*)param;
    switch (call->action) {
    case RENDER_START:
        call->result = sv_render_start(call->overwrite, call->destination, call->filename, call->mixdown, call->tracks,
                                       call->track_count, call->has_range ? call->range : NULL, call->format);
        break;
    case RENDER_STATUS: call->result = sv_render_status(); break;
    case RENDER_ABORT: call->result = sv_render_abort(); break;
    case RENDER_BUSY: call->busy = sv_render_busy(); break;
    }
}

static ToolResult tool_render(yyjson_val* arguments) {
    yyjson_val* action_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "action") : NULL;
    if (yyjson_equals_str(action_val, "waitSynthesis")) return tool_wait_synthesis(arguments);
    yyjson_val* overwrite_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "overwrite") : NULL;
    yyjson_val* destination_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "destination") : NULL;
    yyjson_val* filename_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "filename") : NULL;
    yyjson_val* mixdown_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "mixdown") : NULL;
    yyjson_val* tracks_val = yyjson_is_obj(arguments) ? yyjson_obj_get(arguments, "tracks") : NULL;
    yyjson_val* range_val = yyjson_obj_get(arguments, "range");
    yyjson_val* channels_val = yyjson_obj_get(arguments, "channels");
    yyjson_val* rate_val = yyjson_obj_get(arguments, "sampleRate");
    yyjson_val* depth_val = yyjson_obj_get(arguments, "bitDepth");
    size_t known = 1u + (overwrite_val ? 1u : 0u) + (destination_val ? 1u : 0u) + (filename_val ? 1u : 0u)
                   + (mixdown_val ? 1u : 0u) + (tracks_val ? 1u : 0u) + (range_val ? 1u : 0u)
                   + (channels_val ? 1u : 0u) + (rate_val ? 1u : 0u) + (depth_val ? 1u : 0u);
    if (!action_val || yyjson_obj_size(arguments) != known) {
        return tool_error("Invalid arguments: expected an object with \"action\" and, for \"start\", optional "
                          "\"overwrite\", \"destination\", \"filename\", \"mixdown\", \"tracks\", \"range\", "
                          "\"channels\", \"sampleRate\" and \"bitDepth\".");
    }
    const char* action = valid_json_cstr(action_val) ? yyjson_get_str(action_val) : NULL;
    bool wait = action && strcmp(action, "wait") == 0;
    RenderCall call = { .action = RENDER_STATUS, .mixdown = -1, .track_count = -1 };
    if (!action) {
        return tool_error("Invalid arguments: \"action\" must be \"start\", \"status\", \"wait\", \"waitSynthesis\" or \"abort\".");
    } else if (strcmp(action, "start") == 0) {
        call.action = RENDER_START;
    } else if (strcmp(action, "abort") == 0) {
        call.action = RENDER_ABORT;
    } else if (strcmp(action, "status") != 0 && !wait) {
        return tool_error("Invalid arguments: \"action\" must be \"start\", \"status\", \"wait\", \"waitSynthesis\" or \"abort\".");
    }
    if (channels_val) {
        int64_t channels = yyjson_get_sint(channels_val);
        if (call.action != RENDER_START || !yyjson_is_int(channels_val) || (channels != 1 && channels != 2)) {
            return tool_error("Invalid arguments: \"channels\" must be 1 or 2 and only goes with action \"start\".");
        }
        call.format.channels = (int)channels;
    }
    if (rate_val) {
        int64_t rate = yyjson_get_sint(rate_val);
        if (call.action != RENDER_START || !yyjson_is_int(rate_val) || (rate != 44100 && rate != 48000 && rate != 96000)) {
            return tool_error("Invalid arguments: \"sampleRate\" must be 44100, 48000 or 96000 and only goes with action \"start\".");
        }
        call.format.sample_rate = (int)rate;
    }
    if (depth_val) {
        int64_t depth = yyjson_get_sint(depth_val);
        if (call.action != RENDER_START || !yyjson_is_int(depth_val) || (depth != 16 && depth != 24 && depth != 32)) {
            return tool_error("Invalid arguments: \"bitDepth\" must be 16, 24 or 32 and only goes with action \"start\".");
        }
        call.format.bit_depth = (int)depth;
    }
    if (overwrite_val && (call.action != RENDER_START || !yyjson_is_bool(overwrite_val))) {
        return tool_error("Invalid arguments: \"overwrite\" is a boolean and only goes with action \"start\".");
    }
    call.overwrite = overwrite_val && yyjson_get_bool(overwrite_val);
    if (destination_val) {
        if (call.action != RENDER_START || !valid_json_cstr(destination_val) || !yyjson_get_len(destination_val)
            || yyjson_get_len(destination_val) > RENDER_DESTINATION_MAX) {
            return tool_error("Invalid arguments: \"destination\" is a folder path (absolute, at most 1024 bytes) "
                              "and only goes with action \"start\".");
        }
        call.destination = yyjson_get_str(destination_val);
    }
    if (filename_val) {
        const char* name = valid_json_cstr(filename_val) ? yyjson_get_str(filename_val) : NULL;
        size_t length = name ? strlen(name) : 0;
        bool plain = call.action == RENDER_START && length > 0 && length <= RENDER_FILENAME_MAX
                     && name[length - 1] != '.' && name[length - 1] != ' ';
        for (size_t i = 0; plain && i < length; i++) {
            plain = (unsigned char)name[i] >= 0x20 && !strchr("<>:\"/\\|?*", name[i]);
        }
        if (!plain) {
            return tool_error("Invalid arguments: \"filename\" is a file name without folder or extension (at most "
                              "200 bytes, none of <>:\"/\\|?*) and only goes with action \"start\".");
        }
        call.filename = name;
    }
    if (mixdown_val) {
        if (call.action != RENDER_START || !yyjson_is_bool(mixdown_val)) {
            return tool_error("Invalid arguments: \"mixdown\" is a boolean and only goes with action \"start\".");
        }
        call.mixdown = yyjson_get_bool(mixdown_val) ? 1 : 0;
    }
    if (tracks_val) {
        if (call.action != RENDER_START || !yyjson_is_arr(tracks_val) || yyjson_arr_size(tracks_val) > RENDER_TRACKS_MAX) {
            return tool_error("Invalid arguments: \"tracks\" is a list of at most 256 track names and only goes with "
                              "action \"start\".");
        }
        size_t index, count;
        yyjson_val* item;
        call.track_count = 0;
        yyjson_arr_foreach(tracks_val, index, count, item) {
            if (!valid_json_cstr(item) || !yyjson_get_len(item)) {
                return tool_error("Invalid arguments: each entry of \"tracks\" must be a non-empty track name.");
            }
            for (int j = 0; j < call.track_count; j++) {
                if (strcmp(call.tracks[j], yyjson_get_str(item)) == 0) {
                    return tool_error("Invalid arguments: \"tracks\" names the same track twice.");
                }
            }
            call.tracks[call.track_count++] = yyjson_get_str(item);
        }
    }
    if (range_val) {
        yyjson_val* first = yyjson_arr_get(range_val, 0);
        yyjson_val* last = yyjson_arr_get(range_val, 1);
        bool ok = call.action == RENDER_START && yyjson_is_arr(range_val) && yyjson_arr_size(range_val) == 2
                  && yyjson_is_num(first) && yyjson_is_num(last);
        if (ok) {
            call.range[0] = yyjson_get_num(first);
            call.range[1] = yyjson_get_num(last);
            ok = isfinite(call.range[0]) && isfinite(call.range[1]) && call.range[0] >= 0
                 && call.range[1] > call.range[0] && call.range[1] <= 86400;
        }
        if (!ok) {
            return tool_error("Invalid arguments: \"range\" is [start, end] in seconds (0 <= start < end <= 86400) "
                              "and only goes with action \"start\".");
        }
        call.has_range = true;
    }

    if (call.action == RENDER_START) {
        /* Open jobs must drain before arming. A group whose voicebank cannot render its language keeps them
           open indefinitely (sv_set_singer refuses such overrides), so refuse and name the count instead of
           arming an export that would wait forever. */
        ULONGLONG started = GetTickCount64();
        for (;;) {
            int jobs = -1;
            if (!ui_run(synth_jobs_on_ui, &jobs)) {
                return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
            }
            if (jobs <= 0) break;
            if (GetTickCount64() - started >= RENDER_SYNTH_WAIT_MS) {
                char message[176];
                snprintf(message, sizeof(message), "Synthesis still has %d open job%s, so the export was not started; "
                         "check the singers' languages and retry.", jobs, jobs == 1 ? "" : "s");
                return tool_error(message);
            }
            Sleep(200);
        }
    }
    if (wait) {
        ULONGLONG started = GetTickCount64();
        RenderCall probe = { .action = RENDER_BUSY };
        while (ui_run(render_call_on_ui, &probe) && probe.busy && GetTickCount64() - started < RENDER_WAIT_MS) {
            Sleep(RENDER_POLL_MS);
        }
    }
    if (!ui_run(render_call_on_ui, &call)) {
        return tool_error("The host UI thread is not available yet; retry after the main window is shown.");
    }
    ToolResult result = { call.result.text, !call.result.ok, false };
    return result;
}

#define TIMING_FIELDS "\"trackIndex\":{\"type\":\"integer\",\"minimum\":1,\"maximum\":4096}," \
                      "\"groupIndex\":{\"type\":\"integer\",\"minimum\":1,\"maximum\":65536}"

static const Tool g_tools[] = {
    { "sv_host_info",
      "Report the Synthesizer V host process this server runs inside: pid, UI thread id, "
      "executable path, product version, image base, window {enabled,minimized,otherWindows (count)} and "
      "project {fileName,modified}. fileName is the project path, empty when it has never been saved. On 1.11.0b1 "
      "modified is that build's own unsaved check. Unknown window or project is null. Inline dialogs may not be "
      "detected. Read-only.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_host_info },
    { "sv_project_overview",
      "Read the project open in Synthesizer V: its file name and, for each track, the name and the "
      "number of groups and notes, displayOrder (1-based), instrumental and, for audio tracks, resolved "
      "audioPath and audioExists (null if unknown). Tracks stay in 1-based project index order. Read-only.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_project_overview },
    { "sv_check_project",
      "Check the open project against the tuning guide's self-check list and return findings (severity warning or info). "
      "Warnings: missing or unverified audio files, groups whose ranges overlap, notes outside their group's range (not sung), a range left at beat 0, and "
      "groups that set their own vocal modes but still inherit the track's, and groups with notes but no singer on the "
      "group or its track. Infos: several phrases in one group (with the notes they break after), notes in "
      "a track's main group, unequal or off-step vocal-mode values, more than 3 modes, non-zero pan, default group names, "
      "pitchDelta use. Read-only.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_check_project },
    { "sv_eval",
      "Run Lua source inside Synthesizer V's own script engine and return the value it returns as JSON. "
      "The official SV scripting API is available. The Lua is unrestricted: it can modify the project and "
      "read or write files on this computer. The script environment is destroyed when the call returns, "
      "so callbacks such as SV:setTimeout must not be used. Optional args (an object) reaches the script as SVMCP.args, "
      "so a saved script can be reused with different inputs. The script also gets an SVMCP table: "
      "setVocalModeInherited/getVocalModeInherited, readJson/writeJson (exchange data files with outside tools), "
      "track/group (find by name), refs/indexOf, pitchFrames (the host's computed pitch on a grid aligned to project "
      "time 0) and beats/toBeats/toSeconds/fromSeconds. Replace a tempo mark by removing it before adding "
      "at the same position, including beat 0. See docs/sv-lua-api.md.",
      "{\"type\":\"object\",\"properties\":{\"source\":{\"type\":\"string\"},\"args\":{\"type\":\"object\"}},"
      "\"required\":[\"source\"],\"additionalProperties\":false}",
      tool_eval },
    { "sv_list_singers",
      "List installed local Synthesizer V singers (voicebanks) with the vocal-mode names each one supports (the keys valid in setVoice vocalModeParams; null if unavailable) and each track's effective bound database. Read-only. "
      "catalog is \"ready\" when the host's voicebank list was read and at least one voicebank in it is ready. Right "
      "after the host starts it can be \"scanning\" (a voicebank scan is rebuilding the list), \"busy\" (another "
      "thread holds the list) or \"empty\" (no ready voicebank yet; the host fills the list a moment after start), "
      "and installed is then empty or incomplete, so retry for a few seconds until it is \"ready\". notReady counts "
      "installed voicebanks left out because their database is not ready yet; while it is above 0, a singer you "
      "expect may still appear, so poll until it is listed. On 1.11.0b1 installed and vocalModes come from "
      "that build's own voicebank library.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_list_singers },
    { "sv_set_singer",
      "Change the singer (voice database) on a 1-based trackIndex (and optional 1-based groupIndex, default 1 = main group) "
      "with undo support. Pass singer=\"\" on an extra group to clear its override and inherit the track's main singer. "
      "Optionally set languageOverride (\"mandarin\", \"english\", \"japanese\", or \"\"). 1.11.0b1 renders a voicebank "
      "only in its own language, so another value is refused; pick a voicebank recorded for that language instead.",
      "{\"type\":\"object\",\"properties\":{"
      "\"trackIndex\":{\"type\":\"integer\",\"minimum\":1},"
      "\"singer\":{\"type\":\"string\"},"
      "\"groupIndex\":{\"type\":\"integer\",\"minimum\":1},"
      "\"languageOverride\":{\"type\":\"string\"}"
      "},\"required\":[\"trackIndex\",\"singer\"],\"additionalProperties\":false}",
      tool_set_singer },
    { "sv_vocal_mode_inheritance",
      "Read or set whether groups inherit the track's vocal modes (the project file's vocalModeInherited). "
      "Lua getVoice/setVoice cannot see or clear this flag: a group whose own vocalModeParams were written by "
      "setVoice still inherits and its own modes are ignored until inherited=false. Pass trackIndex alone to "
      "list every group of the track (groupIndex is 1-based, 1 = main group, same order as Track:getGroupReference); "
      "add groupIndex to read one group; add inherited to set it as one undo step.",
      "{\"type\":\"object\",\"properties\":{"
      "\"trackIndex\":{\"type\":\"integer\",\"minimum\":1},"
      "\"groupIndex\":{\"type\":\"integer\",\"minimum\":1},"
      "\"inherited\":{\"type\":\"boolean\"}"
      "},\"required\":[\"trackIndex\"],\"additionalProperties\":false}",
      tool_vocal_mode_inheritance },
    { "sv_extract_notes",
      "Not available on Synthesizer V Studio Pro 1.11.0b1. Edit > Extract Notes from Audio fills its converter "
      "settings inside an obfuscated dialog, and those numbers are not pinned, so the call is refused.",
      "{\"type\":\"object\",\"properties\":{"
      "\"trackIndex\":{\"type\":\"integer\",\"minimum\":1},"
      "\"language\":{\"type\":\"string\",\"enum\":[\"auto\",\"japanese\",\"english\",\"mandarin\"]},"
      "\"sensitivity\":{\"type\":\"number\",\"minimum\":0,\"maximum\":100},"
      "\"roundPitch\":{\"type\":\"boolean\"},"
      "\"lyrics\":{\"type\":\"boolean\"},"
      "\"timeoutSeconds\":{\"type\":\"integer\",\"minimum\":1,\"maximum\":3600}"
      "},\"required\":[\"trackIndex\"],\"additionalProperties\":false}",
      tool_extract_notes },
    { "sv_extract_pitch",
      "Queue Synthesizer V's Edit > Extract Pitch from Audio (command 0x3A0C) on the note editor the host itself "
      "passes into command dispatch. Studio Pro 1.11.0b1 only. The host queues the job and this returns {started:true}; "
      "it does not wait for the pitch to appear. Fails when that editor is not available. No arguments.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_extract_pitch },
    { "sv_reset_pitch",
      "Run Edit > Reset Pitch under Instant Mode (command 0x3A06) on the note editor's current group, through the "
      "host's own undo and reset. Studio Pro 1.11.0b1 only. Returns {reset:true}. Fails when that editor or its "
      "group reference is not available. No arguments.",
      "{\"type\":\"object\",\"properties\":{},\"additionalProperties\":false}",
      tool_reset_pitch },
    { "sv_phoneme_timing",
      "Read each phoneme's start and end in a group. Read-only. groupIndex is 1-based, 1 = main group, same order as "
      "Track:getGroupReference. Returns notes in the group's order, each with onset and duration (group-local blicks), "
      "start and end (seconds on the project timeline) and phonemes [{symbol, start, end}] in seconds. Times are rounded "
      "to microseconds. phonemes is null while that note has no stored timing and pending counts those notes. computed "
      "is false when the group has no timing source yet (then notes is empty and pending is 0). Pass trackIndex and "
      "optional groupIndex (default 1), or groups alone (1..256 targets, at most 1048576 notes total). A batch returns "
      "{groups:[...]} in request order from one UI dispatch. An invalid target fails the batch. "
      "The source is the note. onset and duration are its blicks. start and end use the project's tempo map "
      "at the group's blickOffset. The phoneme text is the note's phonemes string, split on spaces. Durations are the "
      "relative weights in attributes.dur, or systemAttributes.dur when that array is empty: the numbers Lua "
      "getAttributes returns, shown in the note panel as a percent (1 = 100%). Each phoneme takes weight/sum of the "
      "note's own span, so a phoneme does not start before the note. phonemes is null when the text and the weight "
      "array disagree, or when the text is present and no weights are stored.",
      "{\"type\":\"object\",\"properties\":{" TIMING_FIELDS ","
      "\"groups\":{\"type\":\"array\",\"minItems\":1,\"maxItems\":256,\"items\":{"
      "\"type\":\"object\",\"properties\":{" TIMING_FIELDS "},\"required\":[\"trackIndex\"],\"additionalProperties\":false}}"
      "},\"if\":{\"required\":[\"groups\"]},\"then\":{\"maxProperties\":1},\"else\":{\"required\":[\"trackIndex\"]},"
      "\"additionalProperties\":false}",
      tool_phoneme_timing },
    { "sv_save_project",
      "Save the open project through Synthesizer V's own File > Save. Without path it saves to the project's current "
      "file (fails if the project was never saved). With path (absolute, ending in .svp, in an existing folder) it "
      "saves there and the project then points at that file, like Save As; an existing file other than the current "
      "one is replaced only with overwrite=true. Returns {path, savedAs}. If the host writes nothing it may show its "
      "own \"Save Failed\" message, and the project keeps its previous path. "
      "Save As only exchanges the project path and does not rewrite audio references. Saving is refused "
      "while a render uses a temporary channel count.",
      "{\"type\":\"object\",\"properties\":{"
      "\"path\":{\"type\":\"string\",\"minLength\":1},"
      "\"overwrite\":{\"type\":\"boolean\"}"
      "},\"additionalProperties\":false}",
      tool_save_project },
    { "sv_add_audio_track",
      "Import an audio file (for example a backing track) as a new audio track at the end of the open project, through "
      "Synthesizer V's own File > Import Audio, as one undo step. path is an absolute path to an existing file in a format "
      "the host reads (WAV, FLAC, OGG, AIFF, MP3, ...). The audio starts at the project start; move it afterwards with "
      "sv_eval (the track's main group reference, getGroupReference(1):setTimeOffset). Returns {trackIndex, trackName, "
      "path}, plus a note for MP3, which the host's menu would offer to convert to WAV for sample-exact alignment.",
      "{\"type\":\"object\",\"properties\":{"
      "\"path\":{\"type\":\"string\",\"minLength\":1}"
      "},\"required\":[\"path\"],\"additionalProperties\":false}",
      tool_add_audio_track },
    { "sv_open_project",
      "Open a .svp project file in place of the open project, through the File > Open button's loader "
      "(the file dialog is skipped). path is an absolute path to an existing .svp file. "
      "If the open project has unsaved changes the call fails unless discardChanges=true "
      "(save first with sv_save_project to keep them). noteCleanup is ignored: this host is not answered "
      "for you, and a question it shows blocks the call until it is dismissed in the window. "
      "The result has no noteCleanup or converted fields. Returns {path, discardedChanges}. "
      "Refused while another titled window is already showing, or while an export is running.",
      "{\"type\":\"object\",\"properties\":{"
      "\"path\":{\"type\":\"string\",\"minLength\":1},"
      "\"discardChanges\":{\"type\":\"boolean\"},"
      "\"noteCleanup\":{\"type\":\"string\",\"enum\":[\"keep\",\"clean\",\"ask\"]}"
      "},\"required\":[\"path\"],\"additionalProperties\":false}",
      tool_open_project },
    { "sv_render",
      "Export audio files with the project's render settings, as the Render panel's \"Export to Files\" does (Lua "
      "cannot render). The settings (destination folder, file name, format, sample rate, which tracks or the mix) "
      "come from the host's Render panel and are saved with the project. action \"start\" begins the export and "
      "returns {files, overwriting} at once; existing output files are replaced only with overwrite=true. With "
      "\"start\", destination (an existing absolute folder) and filename (no folder or extension) first replace the "
      "project's export folder and file name, as typing them into the panel does; they stay set. "
      "mixdown (boolean) and tracks (track names) choose for this export only whether the mix is written and which "
      "tracks get a file of their own (<filename>_<track>.wav; start returns the exact paths); all files come from "
      "the same synthesis. Optional channels (1 or 2), sampleRate (44100, 48000 or 96000 Hz) and bitDepth "
      "(16, 24 or 32) override only this export. Wait for idle before saving or changing settings, since the "
      "engine reads channels throughout the export. range is rejected: this host has no time-range export. "
      "\"status\" returns {state: idle|waiting|rendering, progress: 0..1|null, synthesisJobs, lastExport: {files: "
      "[{path, written}], aborted}|null} (\"waiting\" means the host still synthesizes before writing; "
      "synthesisJobs counts pending synthesis jobs, export or not, and is null when it cannot be read). "
      "\"start\" first waits up to 60 s for zero jobs and refuses while jobs stay open; call \"waitSynthesis\" first. "
      "\"waitSynthesis\" waits for 500 ms of zero jobs (optional timeoutSeconds 1..300, default 180) and returns "
      "{ready:true,synthesisJobs:0,waitedMs}; it errors on timeout or unknown count and does not render. "
      "\"wait\" blocks until the export ends (at most 300 s) and then returns the status; call it again while "
      "the export still waits on synthesis. "
      "\"abort\" stops a running export, as the panel's Abort button.",
      "{\"type\":\"object\",\"properties\":{"
      "\"action\":{\"type\":\"string\",\"enum\":[\"start\",\"status\",\"wait\",\"waitSynthesis\",\"abort\"]},"
      "\"timeoutSeconds\":{\"type\":\"integer\",\"minimum\":1,\"maximum\":300},"
      "\"channels\":{\"type\":\"integer\",\"enum\":[1,2]},"
      "\"sampleRate\":{\"type\":\"integer\",\"enum\":[44100,48000,96000]},"
      "\"bitDepth\":{\"type\":\"integer\",\"enum\":[16,24,32]},"
      "\"overwrite\":{\"type\":\"boolean\"},"
      "\"destination\":{\"type\":\"string\"},"
      "\"filename\":{\"type\":\"string\"},"
      "\"mixdown\":{\"type\":\"boolean\"},"
      "\"tracks\":{\"type\":\"array\",\"items\":{\"type\":\"string\"},\"maxItems\":256},"
      "\"range\":{\"type\":\"array\",\"items\":{\"type\":\"number\",\"minimum\":0},\"minItems\":2,\"maxItems\":2}"
      "},\"required\":[\"action\"],\"additionalProperties\":false}",
      tool_render },
};
#define TOOL_COUNT (sizeof(g_tools) / sizeof(g_tools[0]))

/* ------------------------------------------------------------------------ */
/* 4. MCP（JSON-RPC）                                                        */
/* ------------------------------------------------------------------------ */

enum { JSONRPC_PARSE_ERROR = -32700, JSONRPC_INVALID_REQUEST = -32600,
       JSONRPC_METHOD_NOT_FOUND = -32601, JSONRPC_INVALID_PARAMS = -32602 };

static yyjson_mut_val* rpc_envelope(yyjson_mut_doc* doc, yyjson_val* id) {
    yyjson_mut_val* root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);
    yyjson_mut_obj_add_str(doc, root, "jsonrpc", "2.0");
    yyjson_mut_obj_add_val(doc, root, "id", id ? yyjson_val_mut_copy(doc, id) : yyjson_mut_null(doc));
    return root;
}

static void rpc_set_error(yyjson_mut_doc* doc, yyjson_mut_val* root, int code, const char* message) {
    yyjson_mut_val* error = yyjson_mut_obj_add_obj(doc, root, "error");
    yyjson_mut_obj_add_int(doc, error, "code", code);
    yyjson_mut_obj_add_strcpy(doc, error, "message", message);
}

static void rpc_initialize(yyjson_mut_doc* doc, yyjson_mut_val* root, yyjson_val* params) {
    const char* requested = yyjson_get_str(yyjson_obj_get(params, "protocolVersion"));
    const char* version = MCP_PROTOCOL_VERSIONS[0];
    for (size_t i = 0; requested && i < sizeof(MCP_PROTOCOL_VERSIONS) / sizeof(MCP_PROTOCOL_VERSIONS[0]); i++) {
        if (strcmp(requested, MCP_PROTOCOL_VERSIONS[i]) == 0) version = MCP_PROTOCOL_VERSIONS[i];
    }
    yyjson_mut_val* result = yyjson_mut_obj_add_obj(doc, root, "result");
    yyjson_mut_obj_add_str(doc, result, "protocolVersion", version);
    yyjson_mut_val* capabilities = yyjson_mut_obj_add_obj(doc, result, "capabilities");
    yyjson_mut_obj_add_obj(doc, capabilities, "tools");
    yyjson_mut_val* server = yyjson_mut_obj_add_obj(doc, result, "serverInfo");
    yyjson_mut_obj_add_str(doc, server, "name", MCP_SERVER_NAME);
    yyjson_mut_obj_add_str(doc, server, "version", MCP_SERVER_VERSION);
}

static void rpc_tools_list(yyjson_mut_doc* doc, yyjson_mut_val* root) {
    yyjson_mut_val* result = yyjson_mut_obj_add_obj(doc, root, "result");
    yyjson_mut_val* tools = yyjson_mut_obj_add_arr(doc, result, "tools");
    for (size_t i = 0; i < TOOL_COUNT; i++) {
        yyjson_mut_val* tool = yyjson_mut_arr_add_obj(doc, tools);
        yyjson_mut_obj_add_str(doc, tool, "name", g_tools[i].name);
        yyjson_mut_obj_add_str(doc, tool, "description", g_tools[i].description);
        yyjson_doc* schema = yyjson_read(g_tools[i].input_schema_json, strlen(g_tools[i].input_schema_json), 0);
        yyjson_mut_obj_add_val(doc, tool, "inputSchema", yyjson_val_mut_copy(doc, yyjson_doc_get_root(schema)));
        yyjson_doc_free(schema);
    }
}

static void rpc_tools_call(yyjson_mut_doc* doc, yyjson_mut_val* root, yyjson_val* params) {
    const char* name = yyjson_get_str(yyjson_obj_get(params, "name"));
    const Tool* tool = NULL;
    for (size_t i = 0; name && i < TOOL_COUNT; i++) {
        if (strcmp(name, g_tools[i].name) == 0) tool = &g_tools[i];
    }
    if (!tool) {
        rpc_set_error(doc, root, JSONRPC_INVALID_PARAMS, "Unknown tool name.");
        return;
    }
    ToolResult outcome = tool->handler(yyjson_obj_get(params, "arguments"));
    yyjson_mut_val* result = yyjson_mut_obj_add_obj(doc, root, "result");
    yyjson_mut_val* content = yyjson_mut_obj_add_arr(doc, result, "content");
    yyjson_mut_val* item = yyjson_mut_arr_add_obj(doc, content);
    yyjson_mut_obj_add_str(doc, item, "type", "text");
    yyjson_mut_obj_add_strcpy(doc, item, "text", outcome.text ? outcome.text : "");
    yyjson_mut_obj_add_bool(doc, result, "isError", outcome.is_error);
    yyjson_mut_val* meta = yyjson_mut_obj_add_obj(doc, result, "_meta");
    yyjson_mut_obj_add_bool(doc, meta, META_LUA_EXECUTED, outcome.lua_executed);
    free(outcome.text);
}

/**
 * 处理一个 JSON-RPC 消息。返回 malloc 分配的响应正文；通知没有响应，返回 NULL。
 */
static char* rpc_handle(const char* body, size_t length) {
    yyjson_doc* request = yyjson_read(body, length, 0);
    yyjson_val* message = yyjson_doc_get_root(request);
    yyjson_val* id = yyjson_obj_get(message, "id");
    const char* method = yyjson_get_str(yyjson_obj_get(message, "method"));
    yyjson_val* params = yyjson_obj_get(message, "params");

    if (request && method && !id) {
        yyjson_doc_free(request);
        return NULL;
    }
    yyjson_mut_doc* doc = yyjson_mut_doc_new(NULL);
    yyjson_mut_val* root = rpc_envelope(doc, id);
    if (!request) rpc_set_error(doc, root, JSONRPC_PARSE_ERROR, "Request body is not valid JSON.");
    else if (!method) rpc_set_error(doc, root, JSONRPC_INVALID_REQUEST, "Expected one JSON-RPC request object with a string method.");
    else if (strcmp(method, "initialize") == 0) rpc_initialize(doc, root, params);
    else if (strcmp(method, "ping") == 0) yyjson_mut_obj_add_obj(doc, root, "result");
    else if (strcmp(method, "tools/list") == 0) rpc_tools_list(doc, root);
    else if (strcmp(method, "tools/call") == 0) rpc_tools_call(doc, root, params);
    else rpc_set_error(doc, root, JSONRPC_METHOD_NOT_FOUND, "Method not found.");

    /* 宿主的错误文本不保证是合法 UTF-8；照原样写出，不让整条响应失败。 */
    char* response = yyjson_mut_write(doc, YYJSON_WRITE_ALLOW_INVALID_UNICODE, NULL);
    yyjson_mut_doc_free(doc);
    yyjson_doc_free(request);
    return response;
}

/* ------------------------------------------------------------------------ */
/* 5. HTTP                                                                   */
/* ------------------------------------------------------------------------ */

static SOCKET g_listenSocket = INVALID_SOCKET;
static volatile LONG g_serverRunning = 1;

/* 在请求头中查找字段值（不区分大小写）；返回值指向 headers 内部，未以 NUL 结尾。 */
static const char* http_header(const char* headers, const char* name) {
    size_t name_length = strlen(name);
    for (const char* line = strstr(headers, "\r\n"); line; line = strstr(line, "\r\n")) {
        line += 2;
        if (_strnicmp(line, name, name_length) == 0 && line[name_length] == ':') {
            const char* value = line + name_length + 1;
            while (*value == ' ') value++;
            return value;
        }
    }
    return NULL;
}

static void http_send(SOCKET client, const char* status, const char* body) {
    char header[256];
    size_t body_length = body ? strlen(body) : 0;
    int header_length = snprintf(header, sizeof(header),
        "HTTP/1.1 %s\r\nContent-Type: application/json\r\nContent-Length: %llu\r\nConnection: close\r\n\r\n",
        status, (unsigned long long)body_length);
    send(client, header, header_length, 0);
    for (size_t sent = 0; sent < body_length; ) {
        int chunk = send(client, body + sent, (int)(body_length - sent), 0);
        if (chunk <= 0) return;
        sent += (size_t)chunk;
    }
}

/* 浏览器页面会带 Origin；只放行本机来源，避免网页借 DNS 重绑定调用本机工具。 */
static bool http_origin_allowed(const char* headers) {
    const char* origin = http_header(headers, "Origin");
    if (!origin) return true;
    return strncmp(origin, "http://localhost", 16) == 0 || strncmp(origin, "http://127.0.0.1", 16) == 0;
}

static void http_serve(SOCKET client) {
    char* request = malloc(MCP_MAX_REQUEST_BYTES + 1);
    if (!request) return;
    size_t total = 0, body_offset = 0, content_length = 0;
    bool complete = false, too_large = false;
    while (!complete && !too_large) {
        int received = recv(client, request + total, (int)(MCP_MAX_REQUEST_BYTES - total), 0);
        if (received <= 0) break;
        total += (size_t)received;
        request[total] = '\0';
        if (!body_offset) {
            const char* end = strstr(request, "\r\n\r\n");
            if (end) {
                body_offset = (size_t)(end - request) + 4;
                const char* length = http_header(request, "Content-Length");
                content_length = length ? strtoull(length, NULL, 10) : 0;
                too_large = content_length > MCP_MAX_REQUEST_BYTES - body_offset;
            }
        }
        if (body_offset) complete = total - body_offset >= content_length;
        else too_large = total >= MCP_MAX_REQUEST_BYTES;
    }

    if (too_large) {
        http_send(client, "413 Payload Too Large", NULL);
    } else if (!complete) {
        http_send(client, "400 Bad Request", NULL);
    } else if (strncmp(request, "POST " MCP_PATH " ", sizeof("POST " MCP_PATH " ") - 1) != 0) {
        /* 本服务器不提供 GET 事件流，也没有其它路径。 */
        http_send(client, strncmp(request, "POST ", 5) == 0 ? "404 Not Found" : "405 Method Not Allowed", NULL);
    } else if (!http_origin_allowed(request)) {
        http_send(client, "403 Forbidden", NULL);
    } else {
        char* response = rpc_handle(request + body_offset, content_length);
        if (response) http_send(client, "200 OK", response);
        else http_send(client, "202 Accepted", NULL);
        free(response);
    }
    free(request);
}

/* ------------------------------------------------------------------------ */
/* 5b. 专用宿主的崩溃记录（仅当环境变量 SVMCP_CRASH_DIR 指向一个文件夹时启用）    */
/* ------------------------------------------------------------------------ */

/* 本机可能关闭了 Windows 错误报告，宿主崩溃时不会留下任何记录。tools/host_session.py
   启动专用宿主时设置 SVMCP_CRASH_DIR，这里装一个顶层未处理异常过滤器：写一份文字摘要
   （异常码、出错地址与沿栈回溯的模块+偏移）和一份小型转储，再交回原来的过滤器。
   宿主自己或其运行库启动后可能替换过滤器，所以由后台线程每 10 秒检查一次并重新装上。
   写入放在另一个线程里做，这样栈溢出时也有可用的栈。只读本进程内存，不改宿主状态。 */

typedef BOOL (WINAPI* MiniDumpWriteDumpFn)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE,
    PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION);

static wchar_t g_crashDir[MAX_PATH];
static MiniDumpWriteDumpFn g_miniDumpWriteDump;
static LPTOP_LEVEL_EXCEPTION_FILTER g_previousFilter;
static volatile LONG g_crashWritten;

typedef struct CrashJob {
    EXCEPTION_POINTERS* info;
    DWORD threadId;
} CrashJob;

static void crash_describe(FILE* out, DWORD64 address) {
    HMODULE module = NULL;
    wchar_t path[MAX_PATH] = L"?";
    if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCWSTR)(uintptr_t)address, &module) && module) {
        GetModuleFileNameW(module, path, MAX_PATH);
        const wchar_t* name = wcsrchr(path, L'\\');
        fprintf(out, "%ls+0x%llx\n", name ? name + 1 : path, (unsigned long long)(address - (DWORD64)(uintptr_t)module));
    } else {
        fprintf(out, "0x%llx (no module)\n", (unsigned long long)address);
    }
}

static DWORD WINAPI crash_writer(LPVOID parameter) {
    CrashJob* job = (CrashJob*)parameter;
    EXCEPTION_RECORD* record = job->info->ExceptionRecord;
    SYSTEMTIME now;
    GetLocalTime(&now);
    wchar_t stem[MAX_PATH], path[MAX_PATH];
    swprintf(stem, MAX_PATH, L"%ls\\synthv-%lu-%04u%02u%02u-%02u%02u%02u", g_crashDir, GetCurrentProcessId(),
             now.wYear, now.wMonth, now.wDay, now.wHour, now.wMinute, now.wSecond);

    swprintf(path, MAX_PATH, L"%ls.txt", stem);
    FILE* out = _wfopen(path, L"w");
    if (out) {
        fprintf(out, "exception 0x%08lx flags 0x%lx thread %lu\naddress ", (unsigned long)record->ExceptionCode,
                (unsigned long)record->ExceptionFlags, (unsigned long)job->threadId);
        crash_describe(out, (DWORD64)(uintptr_t)record->ExceptionAddress);
        for (DWORD i = 0; i < record->NumberParameters && i < EXCEPTION_MAXIMUM_PARAMETERS; i++)
            fprintf(out, "parameter %lu 0x%llx\n", (unsigned long)i, (unsigned long long)record->ExceptionInformation[i]);
        /* 出错线程的起始地址：栈上找不到返回地址时，用它判断是谁的线程。 */
        typedef LONG (NTAPI* QueryThreadFn)(HANDLE, ULONG, PVOID, ULONG, PULONG);
        QueryThreadFn queryThread = (QueryThreadFn)(void*)GetProcAddress(GetModuleHandleW(L"ntdll.dll"),
                                                                          "NtQueryInformationThread");
        HANDLE thread = OpenThread(THREAD_QUERY_INFORMATION, FALSE, job->threadId);
        void* start = NULL;
        if (queryThread && thread && queryThread(thread, 9 /* ThreadQuerySetWin32StartAddress */, &start,
                                                 sizeof start, NULL) >= 0) {
            fprintf(out, "thread start ");
            crash_describe(out, (DWORD64)(uintptr_t)start);
        }
        if (thread) CloseHandle(thread);
        /* x64 沿栈回溯：按各模块的展开信息逐帧还原返回地址。 */
        CONTEXT context = *job->info->ContextRecord;
        fprintf(out, "stack\n");
        for (int frame = 0; frame < 48; frame++) {
            fprintf(out, "  ");
            crash_describe(out, context.Rip);
            DWORD64 imageBase = 0;
            /* 调用空指针或已卸载代码时 Rip 不在任何模块里，返回地址就在栈顶，照叶函数处理。 */
            PRUNTIME_FUNCTION function = context.Rip ? RtlLookupFunctionEntry(context.Rip, &imageBase, NULL) : NULL;
            if (function) {
                PVOID handlerData = NULL;
                DWORD64 establisher = 0;
                RtlVirtualUnwind(UNW_FLAG_NHANDLER, imageBase, context.Rip, function, &context, &handlerData,
                                 &establisher, NULL);
            } else {
                if (!sv_host_readable((const void*)(uintptr_t)context.Rsp, sizeof(DWORD64))) break;
                context.Rip = *(DWORD64*)(uintptr_t)context.Rsp;
                context.Rsp += sizeof(DWORD64);
            }
            if (!context.Rip) break;
            if (!sv_host_readable((const void*)(uintptr_t)context.Rsp, sizeof(DWORD64))) break;
        }
        fclose(out);
    }

    if (g_miniDumpWriteDump) {
        swprintf(path, MAX_PATH, L"%ls.dmp", stem);
        HANDLE file = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file != INVALID_HANDLE_VALUE) {
            MINIDUMP_EXCEPTION_INFORMATION exception = { job->threadId, job->info, FALSE };
            g_miniDumpWriteDump(GetCurrentProcess(), GetCurrentProcessId(), file,
                (MINIDUMP_TYPE)(MiniDumpWithIndirectlyReferencedMemory | MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules),
                &exception, NULL, NULL);
            CloseHandle(file);
        }
    }
    return 0;
}

static LONG WINAPI crash_filter(EXCEPTION_POINTERS* info) {
    if (InterlockedExchange(&g_crashWritten, 1) == 0) {
        /* Static, not on this stack: a writer still running after the wait below must not read a dead frame. */
        static CrashJob job;
        job.info = info;
        job.threadId = GetCurrentThreadId();
        HANDLE writer = CreateThread(NULL, 1 << 20, crash_writer, &job, 0, NULL);
        if (writer) {
            WaitForSingleObject(writer, 60000);
            CloseHandle(writer);
        }
    }
    return g_previousFilter ? g_previousFilter(info) : EXCEPTION_CONTINUE_SEARCH;
}

static DWORD WINAPI crash_guard_thread(LPVOID unused) {
    (void)unused;
    for (;;) {
        LPTOP_LEVEL_EXCEPTION_FILTER previous = SetUnhandledExceptionFilter(crash_filter);
        if (previous != crash_filter) g_previousFilter = previous;
        Sleep(10000);
    }
    return 0;
}

static void crash_guard_start(void) {
    DWORD length = GetEnvironmentVariableW(L"SVMCP_CRASH_DIR", g_crashDir, MAX_PATH);
    if (length == 0 || length >= MAX_PATH) return;
    DWORD attributes = GetFileAttributesW(g_crashDir);
    if (attributes == INVALID_FILE_ATTRIBUTES || !(attributes & FILE_ATTRIBUTE_DIRECTORY)) return;
    wchar_t path[MAX_PATH];
    GetSystemDirectoryW(path, MAX_PATH);
    wcscat_s(path, MAX_PATH, L"\\dbghelp.dll");
    HMODULE dbghelp = LoadLibraryW(path);
    if (dbghelp) g_miniDumpWriteDump = (MiniDumpWriteDumpFn)(void*)GetProcAddress(dbghelp, "MiniDumpWriteDump");
    HANDLE thread = CreateThread(NULL, 0, crash_guard_thread, NULL, 0, NULL);
    if (thread) CloseHandle(thread);
}

static DWORD WINAPI http_thread(LPVOID unused) {
    (void)unused;
    crash_guard_start();
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) return 1;
    SOCKET listener = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    struct sockaddr_in address = { 0 };
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    address.sin_port = htons(MCP_PORT);
    if (listener == INVALID_SOCKET
        || bind(listener, (struct sockaddr*)&address, sizeof(address)) == SOCKET_ERROR
        || listen(listener, 8) == SOCKET_ERROR) {
        OutputDebugStringA("sv-mcp: cannot listen on 127.0.0.1 MCP port\n");
        if (listener != INVALID_SOCKET) closesocket(listener);
        WSACleanup();
        return 1;
    }
    g_listenSocket = listener;
    while (g_serverRunning) {
        SOCKET client = accept(listener, NULL, NULL);
        if (client == INVALID_SOCKET) continue;
        http_serve(client);
        closesocket(client);
    }
    WSACleanup();
    return 0;
}

/* ------------------------------------------------------------------------ */
/* 6. 入口                                                                   */
/* ------------------------------------------------------------------------ */

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
        wchar_t path[MAX_PATH];
        GetSystemDirectoryW(path, MAX_PATH);
        wcscat_s(path, MAX_PATH, L"\\dwmapi.dll");
        g_realDwmapi = LoadLibraryW(path);

        /* 其它进程即使加载到这份 DLL，也只做转发。按可执行文件名判断，避免目录名里的子串误触发。 */
        GetModuleFileNameW(NULL, path, MAX_PATH);
        const wchar_t* base = wcsrchr(path, L'\\');
        base = base ? base + 1 : path;
        if (_wcsicmp(base, HOST_EXE_SV2) == 0 || _wcsicmp(base, HOST_EXE_FLAT) == 0
            || _wcsicmp(base, HOST_EXE_MZ) == 0) {
            CreateThread(NULL, 0, http_thread, NULL, 0, NULL);
        }
    } else if (reason == DLL_PROCESS_DETACH) {
        InterlockedExchange(&g_serverRunning, 0);
        if (g_listenSocket != INVALID_SOCKET) closesocket(g_listenSocket);
    }
    return TRUE;
}
