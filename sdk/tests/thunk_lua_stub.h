/* Offline substitute for the Lua API boundary, shared by real invoker tests.
 * longjmp models a caught rejection only; it is not host unwinding evidence. */
#include <setjmp.h>
static struct {
    uint8_t bytes[16];
    struct { SvHostLuaCFunction function; void* userdata; } cells[64];
    int top, base, depth, protected_calls;
    bool refuse_stack, skip_callback;
    jmp_buf* boundary;
} thunk_lua_stub;
static void* thunk_lua_stub_env(void) {
    static uintptr_t env[(SV_LUA_ENV_SIZE + sizeof(uintptr_t) - 1) / sizeof(uintptr_t)];
    env[0] = SV_VA_LUA_ENV_VTABLE;
    env[SV_ENV_FIELD_LUA_STATE / sizeof(uintptr_t)] = (uintptr_t)&thunk_lua_stub;
    return env;
}
static int stub_lua_check_stack(void* state, int extra) {
    CHECK(state == &thunk_lua_stub && extra == 2);
    return !thunk_lua_stub.refuse_stack;
}
static int stub_lua_get_top(void* state) {
    CHECK(state == &thunk_lua_stub);
    return thunk_lua_stub.top - thunk_lua_stub.base;
}
static void stub_lua_set_top(void* state, int top) {
    CHECK(state == &thunk_lua_stub && top >= 0);
    thunk_lua_stub.top = thunk_lua_stub.base + top;
}
static void stub_lua_push_c_closure(void* state, SvHostLuaCFunction function, int upvalues) {
    CHECK(state == &thunk_lua_stub && !upvalues && thunk_lua_stub.top < 64);
    thunk_lua_stub.cells[thunk_lua_stub.top++].function = function;
}
static void stub_lua_push_light_userdata(void* state, void* value) {
    CHECK(state == &thunk_lua_stub && thunk_lua_stub.top < 64);
    thunk_lua_stub.cells[thunk_lua_stub.top++].userdata = value;
}
static void* stub_lua_to_userdata(void* state, int index) {
    CHECK(state == &thunk_lua_stub && index == 1);
    return thunk_lua_stub.cells[thunk_lua_stub.base].userdata;
}
static void stub_lua_call(void* state, int nargs, int nresults, intptr_t context, void* continuation) {
    CHECK(state == &thunk_lua_stub && nargs == 1 && !nresults && !context && !continuation);
    int function = thunk_lua_stub.top - nargs - 1, base = thunk_lua_stub.base;
    thunk_lua_stub.base = function + 1;
    thunk_lua_stub.depth++;
    CHECK(thunk_lua_stub.cells[function].function(state) == 0);
    thunk_lua_stub.depth--;
    thunk_lua_stub.base = base;
    thunk_lua_stub.top = function;
}
static int stub_lua_pcall(void* state, int nargs, int nresults, int error_function,
                          intptr_t context, void* continuation) {
    CHECK(!error_function);
    int base = thunk_lua_stub.base, top = thunk_lua_stub.top - nargs - 1;
    int depth = thunk_lua_stub.depth;
    jmp_buf caught;
    jmp_buf* previous = thunk_lua_stub.boundary;
    thunk_lua_stub.boundary = &caught;
    thunk_lua_stub.protected_calls++;
    int status = setjmp(caught);
    if (!status && !thunk_lua_stub.skip_callback)
        stub_lua_call(state, nargs, nresults, context, continuation);
    thunk_lua_stub.boundary = previous;
    thunk_lua_stub.base = base;
    thunk_lua_stub.depth = depth;
    thunk_lua_stub.top = top + (status != 0); /* pcall leaves its error object. */
    return status;
}
#undef SV_VA_LUA_CHECK_STACK
#undef SV_VA_LUA_GET_TOP
#undef SV_VA_LUA_SET_TOP
#undef SV_VA_LUA_PUSH_C_CLOSURE
#undef SV_VA_LUA_PUSH_LIGHT_USERDATA
#undef SV_VA_LUA_TO_USERDATA
#undef SV_VA_LUA_CALL_K
#undef SV_VA_LUA_PCALL_K
#define SV_VA_LUA_CHECK_STACK ((uintptr_t)stub_lua_check_stack)
#define SV_VA_LUA_GET_TOP ((uintptr_t)stub_lua_get_top)
#define SV_VA_LUA_SET_TOP ((uintptr_t)stub_lua_set_top)
#define SV_VA_LUA_PUSH_C_CLOSURE ((uintptr_t)stub_lua_push_c_closure)
#define SV_VA_LUA_PUSH_LIGHT_USERDATA ((uintptr_t)stub_lua_push_light_userdata)
#define SV_VA_LUA_TO_USERDATA ((uintptr_t)stub_lua_to_userdata)
#define SV_VA_LUA_CALL_K ((uintptr_t)stub_lua_call)
#define SV_VA_LUA_PCALL_K ((uintptr_t)stub_lua_pcall)
