/**
 * 宿主 Lua 脚本环境的构造、执行和销毁。本模块核对 Synthesizer V Studio Pro 1.11.0b1
 * （Flat 的 synthv-studio.mz）。
 *
 * 这一版分配 0x78 字节，构造函数只收 env。宿主先把当前文档写入一个全局，构造函数再抄到
 * env+8；getProject 读的就是这里，然后取文档 +0x2648 的工程。观察者在 env+0x38，执行入口
 * 是虚表槽 8。只在这个全局为空、旁边的标志为负、且文档表里恰好有一个文档时调用，调用后把
 * 全局写回去。
 *
 * 这里把 runner 换成本模块的观察者，用它接收编译和运行错误。
 * 每个位置都是相对主模块基址的 RVA（启用了 ASLR）。sv_host_verify() 核对主模块时间戳、
 * 大小、字节和虚表；任何一项不符就拒绝执行。
 */

#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sv_lua.h"

/* 方法调用错误对象里的消息 String。两个已核对版本都用这个偏移。 */
#define ERROR_FIELD_MESSAGE 0x10
#define ENV_SLOT_DTOR 0
#define LEA_RIP_LENGTH 7

/* 1.11 文档表节点。字节核对钉住：头指针、+8 双亲、+0x19 空标记、+0x20 键、左右孩子。 */
#define FLAT_NODE_RIGHT  0x10u
#define FLAT_NODE_PARENT 0x08u
#define FLAT_NODE_ISNIL  0x19u
#define FLAT_NODE_KEY    0x20u
#define FLAT_NODE_VALUE  0x28u
/* 1.11 文档：+0x2B0 是表键，+0x2648 是 getProject 读取的工程指针。 */
#define FLAT_DOC_ID      0x2b0u
#define FLAT_DOC_PROJECT 0x2648u

typedef struct HostProfile {
    uint32_t timestamp;
    uint32_t size_of_image;
    uint32_t ctor;
    uint32_t ctor_lea;       /* 构造函数内 lea rax, [rip+vtable] 的偏移 */
    uint32_t vtable;
    uint32_t dtor;
    uint32_t run;
    uint32_t env_size;
    uint32_t observer;       /* 借用的观察者；析构不释放它 */
    uint32_t slot_run;
    uint32_t script_document; /* 构造函数抄进 env+8 的全局 */
    uint32_t script_flag;     /* 与 script_document 配套的 int；空闲时为负 */
    uint32_t doc_map_head;    /* 1.11：打开文档的 std::map 头节点指针 */
    const uint8_t *ctor_bytes;
    const uint8_t *run_bytes;
    const uint8_t *dtor_bytes;
    uint8_t ctor_len, run_len, dtor_len;
    bool (*layout_ok)(void);  /* 版本专有的布局字节；没有则为 NULL */
} HostProfile;

/* 1.11.0b1。run 含一条相对调用，dtor 的最后一字节是下一条 mov 的前缀。 */
static const uint8_t BYTES_CTOR_FLAT[] = {
    0x48,0x89,0x5c,0x24,0x10, 0x48,0x89,0x6c,0x24,0x18, 0x48,0x89,0x74,0x24,0x20, 0x57, 0x41,0x56, 0x41,0x57 };
static const uint8_t BYTES_RUN_FLAT[] = {
    0x40,0x53, 0x48,0x83,0xec,0x20, 0x4c,0x8d,0x44,0x24,0x30, 0xc6,0x41,0x50,0x00, 0x48,0x8b,0xd9, 0xe8,0x29,0xfa,0xff,0xff,
    0x8b,0x44,0x24,0x30, 0x85,0xc0, 0x7e };
static const uint8_t BYTES_DTOR_FLAT[] = {
    0x48,0x89,0x5c,0x24,0x08, 0x57, 0x48,0x83,0xec,0x20, 0x8b,0xfa, 0x48,0x8b,0xd9, 0x48 };
/* 派生构造函数调用基类构造函数。基类在文档全局为空且标志为负时把 env+8 写成 0，否则抄入该全局。 */
static const uint8_t BYTES_FLAT_CALL[] = { 0xe8,0x7c,0xff,0xb9,0xff };
static const uint8_t BYTES_FLAT_IDLE[] = {
    0x48,0x8b,0x05,0x01,0xda,0xcc,0x00, 0x48,0x85,0xc0, 0x75,0x14, 0x8b,0x0d,0x1e,0x53,0xc6,0x00, 0x85,0xc9, 0x78,0x07,
    0xe8,0x95,0xea,0x37,0x00, 0xeb,0x03, 0x48,0x8b,0xc5, 0x48,0x89,0x46,0x08 };
/* 按键查找文档的循环，以及把键写进文档 +0x2B0。 */
static const uint8_t BYTES_FLAT_MAP[] = {
    0x48,0x8b,0x0d,0xe8,0x43,0x95,0x00, 0x48,0x8b,0x41,0x08, 0x48,0x8b,0xd1, 0x80,0x78,0x19,0x00, 0x75,0x17,
    0x39,0x58,0x20, 0x7d,0x06, 0x48,0x8b,0x40,0x10, 0xeb,0x06, 0x48,0x8b,0xd0, 0x48,0x8b,0x00, 0x80,0x78,0x19,0x00, 0x74,0xe9 };
static const uint8_t BYTES_FLAT_DOC_ID[] = { 0x89,0x98,0xb0,0x02,0x00,0x00 };
/* getProject：工程指针在文档 +0x2648。 */
static const uint8_t BYTES_FLAT_PROJECT[] = { 0x48,0x8b,0x90,0x48,0x26,0x00,0x00 };

static bool flat_layout_ok(void);

static const HostProfile PROFILES[] = {
    {
        .timestamp = 0x65616d4bu, .size_of_image = 0x02c5f000u,
        .ctor = 0x004dba50u, .ctor_lea = 0x35, .vtable = 0x00b120a0u,
        .dtor = 0x0007c8a0u, .run = 0x004db8a0u,
        .env_size = 0x78, .observer = 0x38, .slot_run = 8,
        .script_document = 0x00d49428u, .script_flag = 0x00ce0d50u, .doc_map_head = 0x00d4e8d0u,
        .ctor_bytes = BYTES_CTOR_FLAT, .run_bytes = BYTES_RUN_FLAT, .dtor_bytes = BYTES_DTOR_FLAT,
        .ctor_len = sizeof(BYTES_CTOR_FLAT), .run_len = sizeof(BYTES_RUN_FLAT), .dtor_len = sizeof(BYTES_DTOR_FLAT),
        .layout_ok = flat_layout_ok,
    },
};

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
static const HostProfile* g_profile;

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

static bool flat_layout_ok(void) {
    return bytes_match(0x004dba7fu, BYTES_FLAT_CALL, sizeof(BYTES_FLAT_CALL))
        && bytes_match(0x0007ba20u, BYTES_FLAT_IDLE, sizeof(BYTES_FLAT_IDLE))
        && bytes_match(0x003fa4e1u, BYTES_FLAT_MAP, sizeof(BYTES_FLAT_MAP))
        && bytes_match(0x003fa546u, BYTES_FLAT_DOC_ID, sizeof(BYTES_FLAT_DOC_ID))
        && bytes_match(0x004dc7b7u, BYTES_FLAT_PROJECT, sizeof(BYTES_FLAT_PROJECT));
}

static bool vtable_matches(const HostProfile* profile) {
    const uint8_t* lea = (const uint8_t*)(g_base + profile->ctor + profile->ctor_lea);
    const uintptr_t* vtable = (const uintptr_t*)(g_base + profile->vtable);
    if (!readable(lea, LEA_RIP_LENGTH) || lea[0] != 0x48 || lea[1] != 0x8d || lea[2] != 0x05) return false;
    int32_t displacement;
    memcpy(&displacement, lea + 3, sizeof(displacement));
    if ((uintptr_t)lea + LEA_RIP_LENGTH + displacement != (uintptr_t)vtable) return false;
    if (!readable(vtable, (profile->slot_run + 1) * sizeof(uintptr_t))) return false;
    return vtable[ENV_SLOT_DTOR] == g_base + profile->dtor && vtable[profile->slot_run] == g_base + profile->run;
}

/** 返回 NULL 表示宿主与某个核对过的版本一致；否则返回说明不一致之处的静态文本。 */
const char* sv_host_verify(void) {
    static const char* problem;
    static bool done;
    if (done) return problem;

    g_base = (uintptr_t)GetModuleHandleW(NULL);
    const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)g_base;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(g_base + (uint32_t)dos->e_lfanew);
    const HostProfile* matched = NULL;
    for (size_t i = 0; i < sizeof(PROFILES) / sizeof(PROFILES[0]); i++) {
        if (nt->FileHeader.TimeDateStamp == PROFILES[i].timestamp
            && nt->OptionalHeader.SizeOfImage == PROFILES[i].size_of_image) {
            matched = &PROFILES[i];
            break;
        }
    }
    if (!matched) {
        problem = "This host build is not the verified Synthesizer V Studio Pro 1.11.0b1 build; native host tools are disabled.";
    } else if (!bytes_match(matched->ctor, matched->ctor_bytes, matched->ctor_len)
               || !bytes_match(matched->run, matched->run_bytes, matched->run_len)
               || !bytes_match(matched->dtor, matched->dtor_bytes, matched->dtor_len)
               || (matched->layout_ok && !matched->layout_ok())) {
        problem = "Host code at a script-environment location does not match the verified bytes; native host tools are disabled.";
    } else if (!vtable_matches(matched)) {
        problem = "The host script-environment vtable does not match the verified layout; native host tools are disabled.";
    } else {
        g_profile = matched;
    }
    done = true;
    return problem;
}

uintptr_t sv_host_base(void) {
    return g_base;
}

bool sv_host_is_flat(void) {
    return !sv_host_verify() && g_profile;
}

static void* flat_only_document(const HostProfile* profile);

void* sv_host_flat_document(void) {
    if (!sv_host_is_flat()) return NULL;
    return flat_only_document(g_profile);
}

static const char* verify_host(void) {
    return sv_host_verify();
}

static bool has_vtable(const void* object, uint32_t vtable_rva) {
    return readable(object, sizeof(uintptr_t)) && *(const uintptr_t*)object == g_base + vtable_rva;
}

/** 打开的那一个文档；没有恰好一个时返回 NULL。 */
void* sv_host_document(void) {
    return sv_host_flat_document();
}

static bool flat_node_ok(uintptr_t node) {
    return node && readable((const void*)node, FLAT_NODE_VALUE + sizeof(uintptr_t));
}

/** 1.11 的脚本全局为空且标志为负时，构造函数不会另外分配文档。 */
static bool flat_script_idle(const HostProfile* profile) {
    const void* doc = (const void*)(g_base + profile->script_document);
    const void* flag = (const void*)(g_base + profile->script_flag);
    if (!readable(doc, sizeof(uintptr_t)) || !readable(flag, sizeof(int32_t))) return false;
    return *(const uintptr_t*)doc == 0 && *(const int32_t*)flag < 0;
}

/** 中序遍历宿主的文档表。恰好一个、且键与文档 +0x2B0 一致时返回它。 */
static void* flat_only_document(const HostProfile* profile) {
    const uintptr_t* head_slot = (const uintptr_t*)(g_base + profile->doc_map_head);
    if (!readable(head_slot, sizeof(uintptr_t))) return NULL;
    uintptr_t head = *head_slot;
    if (!flat_node_ok(head) || *(const uint8_t*)(head + FLAT_NODE_ISNIL) == 0) return NULL;

    uintptr_t node = *(const uintptr_t*)head;
    void* found = NULL;
    int count = 0;
    int steps = 0;
    while (node != head && steps++ < 64) {
        if (!flat_node_ok(node) || *(const uint8_t*)(node + FLAT_NODE_ISNIL) != 0) return NULL;
        int32_t key = *(const int32_t*)(node + FLAT_NODE_KEY);
        uintptr_t value = *(const uintptr_t*)(node + FLAT_NODE_VALUE);
        const uint8_t* doc = (const uint8_t*)value;
        if (!value || !readable(doc + FLAT_DOC_ID, sizeof(int32_t)) || *(const int32_t*)(doc + FLAT_DOC_ID) != key
            || !readable(doc + FLAT_DOC_PROJECT, sizeof(uintptr_t))) return NULL;
        if (++count > 1) return NULL;
        found = (void*)doc;

        uintptr_t right = *(const uintptr_t*)(node + FLAT_NODE_RIGHT);
        if (!flat_node_ok(right)) return NULL;
        if (*(const uint8_t*)(right + FLAT_NODE_ISNIL) == 0) {
            node = right;
            for (int guard = 0; guard < 64; guard++) {
                uintptr_t left = *(const uintptr_t*)node;
                if (!flat_node_ok(left) || *(const uint8_t*)(left + FLAT_NODE_ISNIL) != 0) break;
                node = left;
            }
        } else {
            uintptr_t parent = *(const uintptr_t*)(node + FLAT_NODE_PARENT);
            if (!flat_node_ok(parent)) return NULL;
            int guard = 0;
            while (node != head && guard++ < 64 && node == *(const uintptr_t*)(parent + FLAT_NODE_RIGHT)) {
                node = parent;
                if (node == head) break;
                parent = *(const uintptr_t*)(node + FLAT_NODE_PARENT);
                if (!flat_node_ok(parent)) return NULL;
            }
            if (node != head) node = parent;
        }
    }
    /* 步数用尽说明树没有走回哨兵，不能把先看见的那一个当成唯一文档。 */
    if (node != head) return NULL;
    return count == 1 ? found : NULL;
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

/* 1.11.0b1 在编译失败时调用槽 3，运行失败时调用槽 2，接着用槽 1 通知结束。槽 0 是释放。 */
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

SvLuaResult sv_lua_run(const char* source, const char* args, const char* inherited) {
    const char* problem = verify_host();
    if (problem) return failure(problem);
    const HostProfile* profile = g_profile;
    if (!flat_script_idle(profile)) {
        return failure("The host script context is not idle; native eval was not run.");
    }
    void* document = flat_only_document(profile);
    if (!document) return failure("No single open project is available; native eval was not run.");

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
    if (buffer_append_text(&script, "local SOURCE, OUT, ARGS, INHERITED = ") && buffer_append_lua_string(&script, source)
        && buffer_append_text(&script, ", ") && buffer_append_lua_string(&script, path_ansi)
        && buffer_append_text(&script, ", ") && append_optional_string(&script, args)
        && buffer_append_text(&script, ", ") && append_optional_string(&script, inherited)
        && buffer_append_text(&script, "\n") && buffer_append_text(&script, sv_lua_wrapper_body)) {
        holder = malloc(sizeof(HostStringHolder) + script.length + 1);
        env = calloc(1, profile->env_size);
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

    /* 环境用自己的内存，析构时传 flags=0，宿主只析构不释放，所以不需要宿主的 operator new/delete。
       1.11 的构造函数不收文档，它从脚本全局抄 env+8；调用期间写入，返回前恢复。 */
    uintptr_t* script_slot = NULL;
    uintptr_t saved_script = 0;
    if (profile->script_document) {
        script_slot = (uintptr_t*)(g_base + profile->script_document);
        saved_script = *script_slot;
        *script_slot = (uintptr_t)document;
    }
    void* constructed = ((LuaEnvCtor)(g_base + profile->ctor))(env, NULL);
    if (script_slot) *script_slot = saved_script;
    if (constructed != env || !has_vtable(env, profile->vtable)) {
        /* 构造结果不符合预期：不再对它调用任何宿主函数，这块内存也不回收。 */
        free(holder);
        return failure("The host did not construct the expected script environment.");
    }
    *(void**)(env + profile->observer) = &g_observer;
    g_reported_error = NULL;
    const char* text = holder->text;
    ((LuaEnvRun)(g_base + profile->run))(env, &text);
    ((LuaEnvDtor)(g_base + profile->dtor))(env, 0);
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
