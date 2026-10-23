/* Production namespace owner with native-table stubs. Offline lifetime proof
 * only: no engine, timer dispatch, HTTP transport or live ABI verification. */
#include "sv_internal.h"
#include <stdio.h>
#include <string.h>
void* g_sessionEnv;
static int failures, creates, copies, cleanups;
static bool factory_fails;
typedef struct { uintptr_t vtable; LONG refs; bool dead; } Namespace;
static Namespace objects[16];
static unsigned char environment[SV_LUA_ENV_SIZE], other_environment[SV_LUA_ENV_SIZE];
#define CHECK(c) do { if (!(c)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#c); failures++; } } while (0)
static void* create_namespace(void* env) {
    CHECK(env == g_sessionEnv); creates++;
    if (factory_fails) return NULL;
    Namespace* value = &objects[creates-1];
    CHECK(!value->refs); value->dead = false; return value;
}
static void object_copy(uintptr_t* out,const uintptr_t* source) {
    Namespace* value = (void*)*source; CHECK(value && !value->dead);
    copies++; value->refs++; *out = *source;
}
static void object_cleanup(uintptr_t* source) {
    Namespace* value = (void*)*source; CHECK(value && !value->dead && value->refs > 0);
    cleanups++; if (!--value->refs) value->dead = true;
}
#undef SV_VA_SV_NAMESPACE_CREATE
#define SV_VA_SV_NAMESPACE_CREATE ((uintptr_t)create_namespace)
#include "../backend/live/sv_thunk.c"
static void set_operations(uintptr_t copy,uintptr_t cleanup) {
    *(uintptr_t*)(SV_THUNK_TAG_OBJECT+SV_VAR_COPY_OFFSET)=copy;
    *(uintptr_t*)(SV_THUNK_TAG_OBJECT+SV_VAR_CLEANUP_OFFSET)=cleanup;
}
int main(void) {
    void* tables=VirtualAlloc((void*)0x1415C0000ULL,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    if (!tables) return 2;
    CHECK(!sv_thunk_env_sv_wrapper()); CHECK(sv_thunk_env_sv_clear()==SV_OK);
    /* Historical ctor field +0x88 remains readable after Lua conversion has
     * destroyed its namespace. Readability cannot establish its lifetime. */
    Namespace stale={.dead=true};
    *(void**)(environment+0x88)=&stale; g_sessionEnv=environment;
    set_operations(0,(uintptr_t)object_cleanup);
    CHECK(!sv_thunk_env_sv_wrapper() && !creates);
    set_operations((uintptr_t)object_copy,0);
    CHECK(!sv_thunk_env_sv_wrapper() && !creates);
    set_operations((uintptr_t)object_copy,(uintptr_t)object_cleanup);
    factory_fails=true; CHECK(!sv_thunk_env_sv_wrapper() && creates==1 && !copies);
    factory_fails=false;
    Namespace* first=sv_thunk_env_sv_wrapper();
    CHECK(first && first!=&stale && first->refs==1 && creates==2 && copies==1);
    CHECK(sv_thunk_env_sv_wrapper()==first && creates==2 && copies==1);
    g_sessionEnv=other_environment;
    CHECK(!sv_thunk_env_sv_wrapper() && creates==2);
    g_sessionEnv=environment;
    SvThunkVar self={SV_THUNK_TAG_OBJECT,(uintptr_t)first}, timer={0};
    CHECK(sv_thunk_native_copy(&timer,&self)==SV_OK && first->refs==2);
    /* Model the native timer retaining selfVar before SDK session teardown. */
    set_operations((uintptr_t)object_copy,0);
    CHECK(sv_thunk_env_sv_clear()!=SV_OK && first->refs==2);
    set_operations((uintptr_t)object_copy,(uintptr_t)object_cleanup);
    CHECK(sv_thunk_env_sv_wrapper()==first && creates==2);
    CHECK(sv_thunk_env_sv_clear()==SV_OK && first->refs==1 && !first->dead);
    CHECK(sv_thunk_env_sv_clear()==SV_OK && cleanups==1);
    CHECK(sv_thunk_native_release(&timer)==SV_OK && first->dead);
    /* Same environment address reused after teardown must create a new owner. */
    Namespace* second=sv_thunk_env_sv_wrapper();
    CHECK(second && second!=first && second!=&stale && second->refs==1 && creates==3);
    CHECK(sv_thunk_env_sv_clear()==SV_OK && second->dead);
    g_sessionEnv=NULL; CHECK(!sv_thunk_env_sv_wrapper());
    CHECK(copies==3 && cleanups==3);
    VirtualFree(tables,0,MEM_RELEASE);
    printf("SV namespace lifetime (offline): %d failures\n",failures);
    return failures?1:0;
}
