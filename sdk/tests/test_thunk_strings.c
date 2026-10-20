/* Run the production invoker in a disposable executable with host-call stubs.
 * Only this test process maps fixed addresses. String ownership follows the
 * verified retain/release instructions in captures/string-ownership-thunks.json. */
#include "sv_internal.h"
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
void* g_sessionEnv;
static int failed, calls, allocations, releases;
static bool invalid_result, reject_call;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failed++; } } while (0)
#include "thunk_lua_stub.h"
#include "../backend/live/sv_thunk.c"

typedef struct { LONG refs; DWORD padding; size_t capacity; char text[256]; } String;
_Static_assert(offsetof(String, text) == 16, "host string header size");
static String empty;
static String* owned[16];
static uintptr_t held[4];

static void release(uintptr_t* value) {
    String* string = (String*)(*value - offsetof(String, text));
    if (string == &empty) return;
    LONG remaining = InterlockedDecrement(&string->refs);
    for (size_t i = 0; i < sizeof(owned) / sizeof(*owned); i++) {
        if (owned[i] == string && remaining == -1) {
            free(string); owned[i] = NULL; releases++; return;
        }
    }
}

static uintptr_t* construct(uintptr_t* value, const char* utf8) {
    if (!utf8[0]) { *value = (uintptr_t)empty.text; return value; }
    for (size_t i = 0; i < sizeof(owned) / sizeof(*owned); i++) {
        if (!owned[i]) {
            owned[i] = calloc(1, sizeof(String));
            if (!owned[i]) abort();
            owned[i]->capacity = sizeof(owned[i]->text);
            strcpy(owned[i]->text, utf8);
            *value = (uintptr_t)owned[i]->text;
            allocations++;
            return value;
        }
    }
    abort();
}

static void clear_held(void) {
    for (int i = 0; i < 4; i++) if (held[i]) { release(&held[i]); held[i] = 0; }
}

static void invoke(void* closure, SvThunkVar* result, const void* context) {
    (void)closure;
    struct CallContext { const SvThunkVar* self; const SvThunkVar* args; int32_t argc, pad; };
    const struct CallContext* ctx = context;
    CHECK(thunk_lua_stub.depth >= 2 && thunk_lua_stub.boundary != NULL);
    calls++;
    clear_held();
    if (reject_call) longjmp(*thunk_lua_stub.boundary, 2);
    for (int i = 0; i < ctx->argc; i++) {
        if (ctx->args[i].tag != SV_THUNK_TAG_STRING) continue;
        held[i] = ctx->args[i].value;
        String* string = (String*)(held[i] - offsetof(String, text));
        if (string != &empty) InterlockedIncrement(&string->refs);
    }
    *result = (SvThunkVar){invalid_result ? 0 : SV_THUNK_TAG_VOID, 0};
}

static void map_function(uintptr_t address, uintptr_t target) {
    const size_t granularity = 65536;
    void* page = VirtualAlloc((void*)(address & ~(uintptr_t)(granularity - 1)), granularity,
                             MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!page) { fprintf(stderr, "VirtualAlloc failed: %lu\n", GetLastError()); exit(2); }
    unsigned char jump[] = {0x48, 0xB8, 0,0,0,0,0,0,0,0, 0xFF, 0xE0};
    memcpy(jump + 2, &target, sizeof(target));
    memcpy((void*)address, jump, sizeof(jump));
    DWORD old;
    CHECK(VirtualProtect(page, granularity, PAGE_EXECUTE_READ, &old));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}

int main(void) {
    g_sessionEnv = thunk_lua_stub_env();
    uintptr_t* table = VirtualAlloc((void*)0x141400000ULL, 4096, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!table) return 2;
    table[2] = (uintptr_t)invoke;
    map_function(SV_VA_JUCE_STRING_FROM_UTF8, (uintptr_t)construct);
    map_function(SV_VA_JUCE_STRING_RELEASE, (uintptr_t)release);
    SvThunkVar self = {SV_THUNK_TAG_OBJECT, 0}, result;
    const char* texts[] = {"ASCII", "\xe4\xbd\xa0\xe5\xa5\xbd", "\xf0\x9f\x8e\xb5", ""};
    for (size_t i = 0; i < sizeof(texts) / sizeof(*texts); i++) {
        String borrowed = {.refs = 1234};
        strcpy(borrowed.text, texts[i]);
        SvThunkVar args[] = {{SV_THUNK_TAG_STRING, (uintptr_t)borrowed.text}};
        CHECK(sv_thunk_invoke(table, &self, args, 1, &result) == SV_OK);
        CHECK(borrowed.refs == 1234);
        CHECK(held[0] != (uintptr_t)borrowed.text);
        CHECK(args[0].value == (uintptr_t)borrowed.text);
        borrowed.text[0] = 'X';
        CHECK(strcmp((const char*)held[0], texts[i]) == 0);
        clear_held();
    }
    CHECK(allocations == releases);
    String a = {.refs = 1234, .text = "one"}, b = {.refs = 1234, .text = "two"};
    SvThunkVar args[] = {{SV_THUNK_TAG_STRING, (uintptr_t)a.text}, {SV_THUNK_TAG_NUMBER, 42},
                        {SV_THUNK_TAG_STRING, (uintptr_t)b.text}, {SV_THUNK_TAG_OBJECT, 0}};
    invalid_result = true;
    CHECK(sv_thunk_invoke(table, &self, args, 4, &result) == SV_ERR_INTERNAL);
    CHECK(a.refs == 1234 && b.refs == 1234);
    CHECK(strcmp((const char*)held[0], "one") == 0 && strcmp((const char*)held[2], "two") == 0);
    clear_held();
    CHECK(allocations == releases);
    invalid_result = false;
    /* A caught host rejection must release both copied argument owners,
     * restore a pre-existing Lua stack, and allow a subsequent normal call. */
    thunk_lua_stub.top = 3;
    thunk_lua_stub.cells[0].userdata = &self;
    reject_call = true;
    CHECK(sv_thunk_invoke(table, &self, args, 4, &result) == SV_ERR_INTERNAL);
    CHECK(!result.tag && !result.value && allocations == releases);
    CHECK(thunk_lua_stub.top == 3 && !thunk_lua_stub.base && !thunk_lua_stub.depth);
    CHECK(thunk_lua_stub.cells[0].userdata == &self && !thunk_lua_stub.boundary);
    reject_call = false;
    int admitted = calls;
    thunk_lua_stub.refuse_stack = true;
    CHECK(sv_thunk_invoke(table, &self, args, 4, &result) == SV_ERR_NOT_READY);
    thunk_lua_stub.refuse_stack = false;
    thunk_lua_stub.bytes[SV_LUA_FIELD_STATUS] = 2;
    CHECK(sv_thunk_invoke(table, &self, args, 4, &result) == SV_ERR_NOT_READY);
    thunk_lua_stub.bytes[SV_LUA_FIELD_STATUS] = 0;
    CHECK(calls == admitted && allocations == releases && thunk_lua_stub.top == 3);
    thunk_lua_stub.skip_callback = true;
    CHECK(sv_thunk_invoke(table, &self, NULL, 0, &result) == SV_ERR_INTERNAL);
    thunk_lua_stub.skip_callback = false;
    CHECK(calls == admitted && thunk_lua_stub.top == 3);
    CHECK(sv_thunk_invoke(table, &self, args, 4, &result) == SV_OK);
    clear_held();
    CHECK(allocations == releases && thunk_lua_stub.top == 3);
    String invalid = {.refs = 1234, .text = "\xff"};
    args[1] = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)invalid.text};
    int before_calls = calls, before_allocations = allocations;
    CHECK(sv_thunk_invoke(table, &self, args, 2, &result) == SV_ERR_INVALID_ARG);
    CHECK(calls == before_calls && allocations == before_allocations);
    clear_held();
    CHECK(sv_thunk_invoke(table, &self, NULL, 0, &result) == SV_OK);
    CHECK(allocations > 0 && allocations == releases);
    printf("Thunk string ownership and protected rejection: %d failures\n", failed);
    return failed ? 1 : 0;
}
