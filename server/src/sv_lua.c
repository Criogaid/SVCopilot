/**
 * 宿主 Lua 脚本环境的构造、执行和销毁。本模块是唯一接触宿主内部位置的代码。
 *
 * 做法与宿主自己运行脚本文件时相同（2.3.0 的脚本运行器 RVA 0x9e8080）：
 *   env = new(0xB8); LuaEnv::ctor(env, document); env->observer = runner;
 *   env->vtable[9](env, &source); 出错则 env->vtable[0](env, 1)。
 * 这里把 runner 换成本模块的观察者，用它接收编译和运行错误。
 *
 * 下面每个位置都是相对主模块基址的 RVA（启用了 ASLR），在 Synthesizer V Studio 2 Pro
 * 2.3.1.0 上核对过；sv_host_verify() 在第一次调用前逐项比对，任何一项不符就拒绝执行。
 * 核对过的宿主版本见 server/README.md。
 */

#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sv_lua.h"

/* ---- 版本身份：内存中 PE 头的两个字段（2.3.1.0） ---- */
#define HOST_PE_TIMESTAMP   0x6b0ee1b8u
#define HOST_SIZE_OF_IMAGE  0x02d74000u

/* ---- 宿主位置（RVA） ---- */
/* Lua 脚本环境构造函数 env*(env*, document*)。由引用字符串 "SV" 的函数定位。 */
#define RVA_LUA_ENV_CTOR      0x009f4f50u
/* Lua 脚本环境虚表。构造函数在 +0x33 处的 lea 指向它。 */
#define RVA_LUA_ENV_VTABLE    0x014dc888u
/* 虚表槽 0：析构 void*(env*, flags)，flags 第 0 位为 0 时只析构不释放内存。 */
#define RVA_LUA_ENV_DTOR      0x009f51e0u
/* 虚表槽 9：编译并执行源码 void(env*, const String* source)。 */
#define RVA_LUA_ENV_RUN       0x009f5420u
/* 应用程序单例指针（全局变量）及其虚表。 */
#define RVA_APP_INSTANCE      0x01804440u
#define RVA_APP_VTABLE        0x01503330u
/* 工程文档对象（脚本环境构造函数的第二个参数）的虚表。 */
#define RVA_DOCUMENT_VTABLE   0x014cffd0u

#define ENV_SLOT_DTOR 0
#define ENV_SLOT_RUN  9

/* ---- 对象内偏移 ---- */
#define ENV_SIZE               0xb8    /* 宿主为脚本环境分配的字节数 */
#define ENV_FIELD_OBSERVER     0x78    /* 借用的观察者指针，环境析构时不释放它 */
#define APP_FIELD_WINDOWS      0xe8    /* 窗口持有者指针数组的首地址 */
#define APP_FIELD_WINDOW_COUNT 0xf4    /* 数组元素个数（int） */
#define HOLDER_FIELD_WINDOW    0x10    /* 持有者 -> 工程窗口 */
#define WINDOW_FIELD_DOCUMENT  0x1c8   /* 工程窗口 -> 工程文档 */
#define ERROR_FIELD_MESSAGE    0x10    /* 方法调用错误对象里的消息 String */

/* 核对用的函数起始字节（不含重定位）。 */
static const uint8_t BYTES_CTOR[] = {
    0x48,0x89,0x5c,0x24,0x10, 0x48,0x89,0x6c,0x24,0x18, 0x48,0x89,0x74,0x24,0x20, 0x57, 0x48,0x83,0xec,0x50 };
static const uint8_t BYTES_RUN[] = {
    0x40,0x53, 0x48,0x83,0xec,0x20, 0x4c,0x8d,0x44,0x24,0x30, 0xc6,0x81,0x90,0x00,0x00,0x00,0x00,
    0x48,0x8b,0xd9, 0xc7,0x44,0x24,0x30,0x00,0x00,0x00,0x00, 0xe8 };
static const uint8_t BYTES_DTOR[] = {
    0x48,0x89,0x5c,0x24,0x08, 0x57, 0x48,0x83,0xec,0x20, 0x8b,0xda, 0x48,0x8b,0xf9, 0xe8 };
/* 构造函数内 `lea rax, [rip+vtable]`（48 8D 05 rel32）的位置。 */
#define CTOR_VTABLE_LEA_OFFSET 0x33
#define LEA_RIP_LENGTH 7

typedef void* (*LuaEnvCtor)(void* env, void* document);
typedef void* (*LuaEnvDtor)(void* env, uint32_t flags);
typedef void (*LuaEnvRun)(void* env, const char* const* source);

/* JUCE String 的文本前面有 16 字节的头（引用计数、分配大小）。宿主拿到 String 指针后可能增减引用计数，
 * 所以传给宿主的源码要带上这个头；引用计数取一个大值，宿主不会去释放它。 */
typedef struct {
    int32_t ref_count;
    int32_t padding;
    size_t allocated_bytes;
    char text[];
} HostStringHolder;
#define HOLDER_PINNED_REF_COUNT 0x3fffffff

static uintptr_t g_base;

bool sv_host_readable(const void* address, size_t size) {
    MEMORY_BASIC_INFORMATION info;
    if (!address || !VirtualQuery(address, &info, sizeof(info))) return false;
    if (info.State != MEM_COMMIT || (info.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return false;
    return (uintptr_t)address + size <= (uintptr_t)info.BaseAddress + info.RegionSize;
}

static bool readable(const void* address, size_t size) {
    return sv_host_readable(address, size);
}

static bool bytes_match(uint32_t rva, const uint8_t* expected, size_t size) {
    const void* address = (const void*)(g_base + rva);
    return readable(address, size) && memcmp(address, expected, size) == 0;
}

static bool vtable_matches(void) {
    const uint8_t* lea = (const uint8_t*)(g_base + RVA_LUA_ENV_CTOR + CTOR_VTABLE_LEA_OFFSET);
    const uintptr_t* vtable = (const uintptr_t*)(g_base + RVA_LUA_ENV_VTABLE);
    if (!readable(lea, LEA_RIP_LENGTH) || lea[0] != 0x48 || lea[1] != 0x8d || lea[2] != 0x05) return false;
    int32_t displacement;
    memcpy(&displacement, lea + 3, sizeof(displacement));
    if ((uintptr_t)lea + LEA_RIP_LENGTH + displacement != (uintptr_t)vtable) return false;
    if (!readable(vtable, (ENV_SLOT_RUN + 1) * sizeof(uintptr_t))) return false;
    return vtable[ENV_SLOT_DTOR] == g_base + RVA_LUA_ENV_DTOR && vtable[ENV_SLOT_RUN] == g_base + RVA_LUA_ENV_RUN;
}

/** 返回 NULL 表示宿主与核对过的版本一致；否则返回说明不一致之处的静态文本。 */
const char* sv_host_verify(void) {
    static const char* problem;
    static bool done;
    if (done) return problem;

    g_base = (uintptr_t)GetModuleHandleW(NULL);
    const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)g_base;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(g_base + (uint32_t)dos->e_lfanew);
    if (nt->FileHeader.TimeDateStamp != HOST_PE_TIMESTAMP || nt->OptionalHeader.SizeOfImage != HOST_SIZE_OF_IMAGE) {
        problem = "This host build is not the verified Synthesizer V Studio 2 Pro 2.3.1.0 build; native host tools are disabled.";
    } else if (!bytes_match(RVA_LUA_ENV_CTOR, BYTES_CTOR, sizeof(BYTES_CTOR))
               || !bytes_match(RVA_LUA_ENV_RUN, BYTES_RUN, sizeof(BYTES_RUN))
               || !bytes_match(RVA_LUA_ENV_DTOR, BYTES_DTOR, sizeof(BYTES_DTOR))) {
        problem = "Host code at a script-environment location does not match the verified bytes; native host tools are disabled.";
    } else if (!vtable_matches()) {
        problem = "The host script-environment vtable does not match the verified layout; native host tools are disabled.";
    }
    done = true;
    return problem;
}

uintptr_t sv_host_base(void) {
    return g_base;
}

static const char* verify_host(void) {
    return sv_host_verify();
}

static bool has_vtable(const void* object, uint32_t vtable_rva) {
    return readable(object, sizeof(uintptr_t)) && *(const uintptr_t*)object == g_base + vtable_rva;
}

/** 最近创建的工程窗口的文档；没有可用文档时返回 NULL。多个窗口时不区分哪个在前台。 */
void* sv_host_document(void) {
    const uint8_t* app = *(const uint8_t* const*)(g_base + RVA_APP_INSTANCE);
    if (!has_vtable(app, RVA_APP_VTABLE) || !readable(app, APP_FIELD_WINDOW_COUNT + sizeof(int32_t))) return NULL;
    void* const* holders = *(void* const* const*)(app + APP_FIELD_WINDOWS);
    int32_t count = *(const int32_t*)(app + APP_FIELD_WINDOW_COUNT);
    if (count <= 0 || !readable(holders, (size_t)count * sizeof(void*))) return NULL;
    const uint8_t* holder = holders[count - 1];
    if (!readable(holder, HOLDER_FIELD_WINDOW + sizeof(void*))) return NULL;
    const uint8_t* window = *(const uint8_t* const*)(holder + HOLDER_FIELD_WINDOW);
    if (!readable(window, WINDOW_FIELD_DOCUMENT + sizeof(void*))) return NULL;
    void* document = *(void* const*)(window + WINDOW_FIELD_DOCUMENT);
    return has_vtable(document, RVA_DOCUMENT_VTABLE) ? document : NULL;
}

static void* current_document(void) {
    return sv_host_document();
}

/* ---- 观察者：接收宿主报告的脚本错误（只在界面线程、sv_lua_run 调用期间使用） ---- */

static char* g_reported_error;

static void record_error(const char* const* message) {
    if (g_reported_error) return;   /* 保留第一条 */
    const char* text = (message && readable(message, sizeof(*message)) && *message) ? *message : "script error";
    g_reported_error = _strdup(text);
}

static void observer_release(void* self, uint32_t flags) { (void)self; (void)flags; }
static void observer_finish(void* self, void* env) { (void)self; (void)env; }
static void observer_runtime_error(void* self, void* env, const char* const* message, const void* location) {
    (void)self; (void)env; (void)location;
    record_error(message);
}
static void observer_compile_error(void* self, void* env, const char* const* message) {
    (void)self; (void)env;
    record_error(message);
}
static void observer_invocation_error(void* self, void* env, const uint8_t* error, const void* location) {
    (void)self; (void)env; (void)location;
    record_error(error ? (const char* const*)(error + ERROR_FIELD_MESSAGE) : NULL);
}

/* 槽位顺序与宿主运行器的观察者虚表（RVA 0x14c9980）一致：释放、完成、运行错误、编译错误、调用错误。 */
typedef void (*ObserverSlot)(void);
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wcast-function-type"
static const ObserverSlot g_observer_vtable[] = {
    (ObserverSlot)observer_release, (ObserverSlot)observer_finish, (ObserverSlot)observer_runtime_error,
    (ObserverSlot)observer_compile_error, (ObserverSlot)observer_invocation_error,
};
#pragma GCC diagnostic pop
static struct { const ObserverSlot* vtable; } g_observer = { g_observer_vtable };

/* ---- 源码拼装 ---- */

/* 构建时把 lua/eval_wrapper.lua 原样嵌入（路径相对 server/，即 build.bat 的工作目录）。 */
__asm__(".section .rdata,\"dr\"\n"
        "sv_lua_wrapper_body:\n"
        ".incbin \"lua/eval_wrapper.lua\"\n"
        ".byte 0\n"
        ".text\n");
extern const char sv_lua_wrapper_body[];

typedef struct { char* data; size_t length, capacity; } Buffer;

static bool buffer_append(Buffer* buffer, const char* text, size_t length) {
    if (buffer->length + length + 1 > buffer->capacity) {
        size_t capacity = (buffer->length + length + 1) * 2;
        char* grown = realloc(buffer->data, capacity);
        if (!grown) return false;
        buffer->data = grown;
        buffer->capacity = capacity;
    }
    memcpy(buffer->data + buffer->length, text, length);
    buffer->length += length;
    buffer->data[buffer->length] = '\0';
    return true;
}

static bool buffer_append_text(Buffer* buffer, const char* text) {
    return buffer_append(buffer, text, strlen(text));
}

/* 追加一个 Lua 字符串字面量；除字母数字和空格外都写成 \ddd，不依赖内容。 */
static bool buffer_append_lua_string(Buffer* buffer, const char* text) {
    if (!buffer_append_text(buffer, "\"")) return false;
    for (const unsigned char* p = (const unsigned char*)text; *p; p++) {
        char escaped[8];
        bool plain = (*p >= '0' && *p <= '9') || (*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z') || *p == ' ';
        if (plain) snprintf(escaped, sizeof(escaped), "%c", *p);
        else snprintf(escaped, sizeof(escaped), "\\%03u", (unsigned)*p);
        if (!buffer_append_text(buffer, escaped)) return false;
    }
    return buffer_append_text(buffer, "\"");
}

static SvLuaResult failure(const char* message) {
    SvLuaResult result = { _strdup(message), false, false, NULL };
    return result;
}

/* 结果文件路径。Lua 的 io.open 走 ANSI 代码页，所以要求路径能无损转换。 */
static bool result_path(wchar_t* wide, char* ansi, int ansi_size) {
    static unsigned counter;
    wchar_t directory[MAX_PATH];
    DWORD length = GetTempPathW(MAX_PATH, directory);
    if (!length || length >= MAX_PATH) return false;
    _snwprintf(wide, MAX_PATH, L"%lssv-mcp-%lu-%u.result", directory, GetCurrentProcessId(), ++counter);
    wide[MAX_PATH - 1] = L'\0';
    BOOL lossy = FALSE;
    int written = WideCharToMultiByte(CP_ACP, WC_NO_BEST_FIT_CHARS, wide, -1, ansi, ansi_size, NULL, &lossy);
    return written > 0 && !lossy;
}

static char* read_file(const wchar_t* path, size_t* size) {
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (file == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER length;
    char* data = NULL;
    if (GetFileSizeEx(file, &length) && length.QuadPart < 0x7fffffff) data = malloc((size_t)length.QuadPart + 1);
    if (data) {
        DWORD done = 0;
        if (ReadFile(file, data, (DWORD)length.QuadPart, &done, NULL) && done == (DWORD)length.QuadPart) {
            data[done] = '\0';
            *size = done;
        } else {
            free(data);
            data = NULL;
        }
    }
    CloseHandle(file);
    return data;
}

static bool append_optional_string(Buffer* buffer, const char* text) {
    return text ? buffer_append_lua_string(buffer, text) : buffer_append_text(buffer, "nil");
}

/* 专用试验宿主（tools.probe）设置 SVMCP_FULL_API=1，用完整 API 核对未验证的接口与效果参数。 */
static bool full_api_requested(void) {
    char value[4];
    DWORD length = GetEnvironmentVariableA("SVMCP_FULL_API", value, sizeof(value));
    return length == 1 && value[0] == '1';
}

SvLuaResult sv_lua_run(const char* source, const char* args, const char* inherited,
                       const char* undo_state, bool tuning_only) {
    const char* problem = verify_host();
    if (problem) return failure(problem);
    void* document = current_document();
    if (!document) return failure("No project window is available in the host yet.");

    wchar_t path[MAX_PATH];
    wchar_t deferred_path[MAX_PATH + 8];
    char path_ansi[MAX_PATH * 2];
    if (!result_path(path, path_ansi, (int)sizeof(path_ansi))) {
        return failure("The temporary directory path cannot be used from the host script engine.");
    }
    /* The wrapper writes SVMCP requests next to the result file, at OUT .. ".act". */
    _snwprintf(deferred_path, MAX_PATH + 8, L"%ls.act", path);
    deferred_path[MAX_PATH + 7] = L'\0';

    Buffer script = { 0 };
    HostStringHolder* holder = NULL;
    uint8_t* env = NULL;
    const char* filter = tuning_only && !full_api_requested() ? "true" : "false";
    if (buffer_append_text(&script, "local SOURCE, OUT, ARGS, INHERITED, UNDO_STATE, FILTER = ") && buffer_append_lua_string(&script, source)
        && buffer_append_text(&script, ", ") && buffer_append_lua_string(&script, path_ansi)
        && buffer_append_text(&script, ", ") && append_optional_string(&script, args)
        && buffer_append_text(&script, ", ") && append_optional_string(&script, inherited)
        && buffer_append_text(&script, ", ") && append_optional_string(&script, undo_state)
        && buffer_append_text(&script, ", ") && buffer_append_text(&script, filter)
        && buffer_append_text(&script, "\n") && buffer_append_text(&script, sv_lua_wrapper_body)) {
        holder = malloc(sizeof(HostStringHolder) + script.length + 1);
        env = calloc(1, ENV_SIZE);
    }
    if (!holder || !env) {
        free(script.data);
        free(holder);
        free(env);
        return failure("Out of memory while preparing the script.");
    }
    holder->ref_count = HOLDER_PINNED_REF_COUNT;
    holder->padding = 0;
    holder->allocated_bytes = script.length + 1;
    memcpy(holder->text, script.data, script.length + 1);
    free(script.data);

    /* 环境用自己的内存，析构时传 flags=0，宿主只析构不释放，所以不需要宿主的 operator new/delete。 */
    void* constructed = ((LuaEnvCtor)(g_base + RVA_LUA_ENV_CTOR))(env, document);
    if (constructed != env || !has_vtable(env, RVA_LUA_ENV_VTABLE)) {
        /* 构造结果不符合预期：不再对它调用任何宿主函数，这块内存也不回收。 */
        free(holder);
        return failure("The host did not construct the expected script environment.");
    }
    *(void**)(env + ENV_FIELD_OBSERVER) = &g_observer;
    g_reported_error = NULL;
    const char* text = holder->text;
    ((LuaEnvRun)(g_base + RVA_LUA_ENV_RUN))(env, &text);
    ((LuaEnvDtor)(g_base + RVA_LUA_ENV_DTOR))(env, 0);
    free(env);
    free(holder);

    size_t size = 0, deferred_size = 0;
    char* output = read_file(path, &size);
    DeleteFileW(path);
    char* deferred = read_file(deferred_path, &deferred_size);
    DeleteFileW(deferred_path);
    SvLuaResult result = { NULL, false, false, NULL };
    if (g_reported_error) {
        /* 包装脚本自身没能跑完（例如宿主拒绝了某个调用）；以宿主报告的错误为准。 */
        result.text = g_reported_error;
        result.ok = false;
        g_reported_error = NULL;
        free(output);
    } else if (!output || size < 1) {
        free(output);
        result = failure("The script produced no result.");
    } else {
        result.ok = output[0] == '1';
        memmove(output, output + 1, size);   /* 含结尾的 NUL */
        result.text = output;
    }
    /* 只有脚本成功时才交出 SVMCP 请求；失败的脚本不再追加任何改动。 */
    if (result.ok && deferred && deferred_size > 0) {
        result.deferred = deferred;
        deferred = NULL;
    }
    free(deferred);
    result.executed = true;
    return result;
}
