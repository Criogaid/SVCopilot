/* Actual session production slice with GUI/native stubs; no real engine. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
void* g_sessionEnv;
int g_sessionCommitCount;
bool g_sessionActive;
static int failures, allocations, constructions, destructions, finishes, runs, dispatches;
static bool on_gui, dispatch_enabled = true, allocation_failed;
static uintptr_t env_table[16], tree_node[8], tree_header[4], tree_root;
static unsigned char document[64];
static size_t expected_source_length;
static char order[32];
static int owner_clears;
static sv_error_t owner_clear_status = SV_OK;
sv_error_t host_created_models_clear(void) { if (!on_gui) failures++; owner_clears++; return owner_clear_status; }
#define CHECK(c) do { if (!(c)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#c); failures++; } } while (0)
bool sv_run_on_main_thread(void (*callback)(void*), void* argument) {
    if (!dispatch_enabled) return false;
    bool previous = on_gui; dispatches++; on_gui = true; callback(argument); on_gui = previous; return true;
}
static void* allocate_env(size_t bytes) {
    CHECK(on_gui && bytes == SV_LUA_ENV_SIZE);
    if (allocation_failed) return NULL;
    allocations++; void* p = malloc(bytes); memset(p, 0xa5, bytes); return p;
}
static void* construct_env(void* p) {
    CHECK(on_gui); constructions++; memset(p, 0, SV_LUA_ENV_SIZE);
    *(uintptr_t*)p = (uintptr_t)env_table; return p;
}
static void finish_env(void* p) {
    CHECK(on_gui && p == g_sessionEnv); finishes++; strcat(order, "F");
    const SvHostScriptObserverVtable* table = **(const SvHostScriptObserverVtable***)((char*)p + SV_ENV_FIELD_OBSERVER);
    table->finish(*(void**)((char*)p + SV_ENV_FIELD_OBSERVER), p);
}
static void* delete_env(void* p, uint32_t flags) {
    CHECK(on_gui && p == g_sessionEnv && flags == 1); destructions++; strcat(order,"D"); free(p); return NULL;
}
static void source_env(void* p, const char* const* source) {
    CHECK(on_gui && p == g_sessionEnv && source && *source); runs++;
    CHECK(*(void**)((char*)p + SV_ENV_FIELD_DOCUMENT) == document);
    void* observer = *(void**)((char*)p + SV_ENV_FIELD_OBSERVER);
    const SvHostScriptObserverVtable* table = *(const SvHostScriptObserverVtable**)observer;
    uintptr_t message = (uintptr_t)"error";
    if (!strcmp(*source,"compile")) table->compile_error(observer,p,&message);
    else if (!strcmp(*source,"runtime")) table->runtime_error(observer,p,&message,NULL);
    else if (!strcmp(*source,"invocation")) table->invocation_error(observer,p,&message,NULL);
    else if (!strcmp(*source,"finish")) finish_env(p);
    else if (expected_source_length) CHECK(strlen(*source) == expected_source_length);
}
#undef SV_VA_HOST_OPERATOR_NEW
#define SV_VA_HOST_OPERATOR_NEW ((uintptr_t)allocate_env)
#undef SV_VA_LUA_ENV_CTOR
#define SV_VA_LUA_ENV_CTOR ((uintptr_t)construct_env)
#undef SV_VA_LUA_ENV_VTABLE
#define SV_VA_LUA_ENV_VTABLE ((uintptr_t)env_table)
#undef SV_VA_DOC_TREE_ROOT
#define SV_VA_DOC_TREE_ROOT ((uintptr_t)&tree_root)
#include "session_under_test.c"

int main(void) {
    tree_root=(uintptr_t)tree_header;tree_header[SV_DOC_TREE_FIELD_NODE/8]=(uintptr_t)tree_node;
    tree_node[SV_DOC_NODE_VALUE_OFF/8]=(uintptr_t)document;
    env_table[SV_ENV_SLOT_FINISH]=(uintptr_t)finish_env;
    env_table[SV_ENV_SLOT_RELEASE]=(uintptr_t)delete_env;
    env_table[SV_ENV_SLOT_RUN_SOURCE]=(uintptr_t)source_env;
    CHECK(sizeof(SvHostScriptObserverVtable) == SV_OBSERVER_VTABLE_SLOTS*sizeof(void*));
    CHECK(sv_session_document() == document && !g_sessionEnv);
    CHECK(sv_session_finish() == SV_ERR_NOT_INITIALIZED);
    CHECK(sv_session_wire() == SV_ERR_NOT_INITIALIZED);
    CHECK(sv_session_end() == SV_OK);
    int old_dispatches=dispatches;
    CHECK(sv_session_eval(NULL) == SV_ERR_INVALID_ARG);
    CHECK(sv_session_eval("") == SV_ERR_INVALID_ARG);
    CHECK(sv_session_eval("\xc0\xaf") == SV_ERR_INVALID_ARG);
    CHECK(dispatches == old_dispatches && !allocations);
    dispatch_enabled=false;
    CHECK(sv_session_begin() == SV_ERR_NOT_READY);
    CHECK(sv_session_finish() == SV_ERR_NOT_READY);
    CHECK(sv_session_end() == SV_ERR_NOT_READY);
    CHECK(sv_session_wire() == SV_ERR_NOT_READY);
    CHECK(sv_session_document() == NULL);
    CHECK(sv_session_eval("normal") == SV_ERR_NOT_READY);
    CHECK(!g_sessionActive && !g_sessionEnv && !allocations && !runs);
    dispatch_enabled=true;allocation_failed=true;
    CHECK(sv_session_begin() == SV_ERR_INTERNAL && !g_sessionEnv && !g_sessionActive);
    allocation_failed=false;
    CHECK(sv_session_begin() == SV_OK && g_sessionActive && allocations == 1 && constructions == 1);
    void* first=g_sessionEnv;
    CHECK(sv_session_begin() == SV_OK && g_sessionEnv == first && allocations == 1);
    /* document() falls back to tree; eval must still wire the actual env slot. */
    CHECK(*(void**)((char*)first+SV_ENV_FIELD_DOCUMENT) == NULL);
    CHECK(sv_session_document() == document);
    CHECK(sv_session_eval("normal") == SV_OK);
    CHECK(*(void**)((char*)first+SV_ENV_FIELD_DOCUMENT) == document);
    CHECK(sv_session_eval("compile") == SV_ERR_INTERNAL);
    CHECK(!g_sessionEnv && !g_sessionActive && finishes == 0 && destructions == 1);
    CHECK(sv_session_eval("normal") == SV_OK);
    CHECK(sv_session_eval("runtime") == SV_ERR_INTERNAL);
    CHECK(!g_sessionEnv && !g_sessionActive && finishes == 0 && destructions == 2);
    CHECK(sv_session_eval("normal") == SV_OK);
    CHECK(sv_session_eval("invocation") == SV_ERR_INTERNAL);
    CHECK(!g_sessionEnv && !g_sessionActive && finishes == 0 && destructions == 3);
    CHECK(sv_session_eval("normal") == SV_OK); /* Clear prior callback error. */
    first = g_sessionEnv;
    char* long_source=malloc(20001);memset(long_source,' ',20000);long_source[20000]=0;
    expected_source_length=20000;CHECK(sv_session_eval(long_source) == SV_OK);free(long_source);expected_source_length=0;
    CHECK(sv_session_finish() == SV_OK && !g_sessionActive && finishes == 1 && g_sessionCommitCount == 1);
    CHECK(sv_session_finish() == SV_ERR_NOT_INITIALIZED && finishes == 1);
    CHECK(sv_session_begin() == SV_OK && g_sessionEnv == first && allocations == 4);
    CHECK(sv_session_finish() == SV_OK && !g_sessionActive);
    CHECK(sv_session_eval("finish") == SV_OK && !g_sessionActive && finishes == 3);
    order[0]=0;CHECK(sv_session_end() == SV_OK && !g_sessionEnv && !strcmp(order,"D"));
    CHECK(destructions == 4 && finishes == 3);
    CHECK(sv_session_begin() == SV_OK);first=g_sessionEnv;order[0]=0;
    dispatch_enabled=false;CHECK(sv_session_end() == SV_ERR_NOT_READY && g_sessionEnv == first && g_sessionActive);
    dispatch_enabled=true;env_table[SV_ENV_SLOT_FINISH]=0;
    CHECK(sv_session_finish() == SV_ERR_NOT_READY && g_sessionActive);
    CHECK(sv_session_end() == SV_ERR_NOT_READY && g_sessionEnv == first);
    env_table[SV_ENV_SLOT_FINISH]=(uintptr_t)finish_env;
    env_table[SV_ENV_SLOT_RUN_SOURCE]=0;CHECK(sv_session_eval("normal") == SV_ERR_NOT_READY);
    env_table[SV_ENV_SLOT_RUN_SOURCE]=(uintptr_t)source_env;
    CHECK(sv_session_end() == SV_OK && !g_sessionEnv && !g_sessionActive && !strcmp(order,"FD"));
    CHECK(sv_session_begin() == SV_OK);
    env_table[SV_ENV_SLOT_RELEASE]=0;
    int old_runs=runs, old_finishes=finishes;
    CHECK(sv_session_eval("runtime") == SV_ERR_NOT_READY && g_sessionEnv && !g_sessionActive);
    CHECK(sv_session_begin() == SV_ERR_NOT_READY);
    CHECK(sv_session_eval("normal") == SV_ERR_NOT_READY && runs == old_runs+1);
    CHECK(sv_session_finish() == SV_ERR_NOT_INITIALIZED && finishes == old_finishes);
    env_table[SV_ENV_SLOT_RELEASE]=(uintptr_t)delete_env;
    CHECK(sv_session_eval("normal") == SV_OK && finishes == old_finishes);
    CHECK(sv_session_end() == SV_OK && !g_sessionEnv && !g_sessionActive);
    CHECK(sv_session_begin() == SV_OK);first=g_sessionEnv;
    int prior_clears=owner_clears, prior_destructions=destructions;
    owner_clear_status=SV_ERR_INTERNAL;
    CHECK(sv_session_end() == SV_ERR_INTERNAL && g_sessionEnv==first && !g_sessionActive);
    CHECK(owner_clears==prior_clears+1 && destructions==prior_destructions);
    owner_clear_status=SV_OK;
    CHECK(sv_session_end() == SV_OK && !g_sessionEnv && destructions==prior_destructions+1);
    CHECK(allocations == constructions && constructions == destructions);
    printf("Session lifecycle boundaries: %d failures; %d/%d environments released; %d source calls\n",failures,destructions,allocations,runs);
    return failures ? 1 : 0;
}
