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
static unsigned char lua_state[256];
static int lua_top,lua_set_top_calls;
static size_t expected_source_length;
static char order[256];
static int owner_clears;
static sv_error_t owner_clear_status = SV_OK;
static int namespace_clears;
static sv_error_t namespace_clear_status = SV_OK;
sv_error_t host_created_models_clear(void) { if (!on_gui) failures++; owner_clears++; strcat(order,"M"); return owner_clear_status; }
sv_error_t sv_thunk_env_sv_clear(void) { if (!on_gui) failures++; namespace_clears++; strcat(order,"N"); return namespace_clear_status; }
#define CHECK(c) do { if (!(c)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#c); failures++; } } while (0)
static int lua_get_top(void* state) {CHECK(on_gui&&state==lua_state);return lua_top;}
static void lua_set_top(void* state,int top) {CHECK(on_gui&&state==lua_state);lua_top=top;lua_set_top_calls++;}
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
    *(uintptr_t*)p = (uintptr_t)env_table;
    memset(lua_state,0,sizeof(lua_state));lua_top=0;
    *(void**)((char*)p+SV_ENV_FIELD_LUA_STATE)=lua_state;return p;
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
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    CHECK(on_gui);*value=(SvThunkVar){0};return SV_OK;
}
static SvThunkVar* evaluate_env(void* p,SvThunkVar* out,const char* const* source) {
    source_env(p,source);*out=(SvThunkVar){SV_THUNK_TAG_BOOL,1};
    if(!strcmp(*source,"consume"))lua_top--; /* slot10 pops after consuming conversion */
    if(!strcmp(*source,"runtime"))lua_state[SV_LUA_FIELD_STATUS]=2;
    return out;
}
#undef SV_VA_HOST_OPERATOR_NEW
#define SV_VA_HOST_OPERATOR_NEW ((uintptr_t)allocate_env)
#undef SV_VA_LUA_ENV_CTOR
#define SV_VA_LUA_ENV_CTOR ((uintptr_t)construct_env)
#undef SV_VA_LUA_ENV_VTABLE
#define SV_VA_LUA_ENV_VTABLE ((uintptr_t)env_table)
#undef SV_VA_DOC_TREE_ROOT
#define SV_VA_DOC_TREE_ROOT ((uintptr_t)&tree_root)
#undef SV_VA_LUA_GET_TOP
#define SV_VA_LUA_GET_TOP ((uintptr_t)lua_get_top)
#undef SV_VA_LUA_SET_TOP
#define SV_VA_LUA_SET_TOP ((uintptr_t)lua_set_top)
#include "session_under_test.c"
typedef struct {const char* source;SvThunkVar result;sv_error_t status;} ValueEval;
static void evaluate_main(void* p) {ValueEval* call=p;call->status=host_eval_value_gui(call->source,&call->result);}

int main(void) {
    tree_root=(uintptr_t)tree_header;tree_header[SV_DOC_TREE_FIELD_NODE/8]=(uintptr_t)tree_node;
    tree_node[SV_DOC_NODE_VALUE_OFF/8]=(uintptr_t)document;
    env_table[SV_ENV_SLOT_FINISH]=(uintptr_t)finish_env;
    env_table[SV_ENV_SLOT_RELEASE]=(uintptr_t)delete_env;
    env_table[SV_ENV_SLOT_RUN_SOURCE]=(uintptr_t)source_env;
    env_table[SV_ENV_SLOT_EVALUATE_VALUE]=(uintptr_t)evaluate_env;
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
    int prior_namespace_clears=namespace_clears;
    CHECK(sv_session_finish() == SV_OK && !g_sessionActive && finishes == 1 && g_sessionCommitCount == 1);
    CHECK(namespace_clears==prior_namespace_clears); /* finish preserves namespace owner */
    CHECK(sv_session_finish() == SV_ERR_NOT_INITIALIZED && finishes == 1);
    CHECK(sv_session_begin() == SV_OK && g_sessionEnv == first && allocations == 4);
    CHECK(sv_session_finish() == SV_OK && !g_sessionActive);
    CHECK(sv_session_eval("finish") == SV_OK && !g_sessionActive && finishes == 3);
    order[0]=0;CHECK(sv_session_end() == SV_OK && !g_sessionEnv && !strcmp(order,"MND"));
    CHECK(destructions == 4 && finishes == 3);
    CHECK(sv_session_begin() == SV_OK);first=g_sessionEnv;order[0]=0;
    dispatch_enabled=false;CHECK(sv_session_end() == SV_ERR_NOT_READY && g_sessionEnv == first && g_sessionActive);
    dispatch_enabled=true;env_table[SV_ENV_SLOT_FINISH]=0;
    CHECK(sv_session_finish() == SV_ERR_NOT_READY && g_sessionActive);
    CHECK(sv_session_end() == SV_ERR_NOT_READY && g_sessionEnv == first);
    env_table[SV_ENV_SLOT_FINISH]=(uintptr_t)finish_env;
    env_table[SV_ENV_SLOT_RUN_SOURCE]=0;CHECK(sv_session_eval("normal") == SV_ERR_NOT_READY);
    env_table[SV_ENV_SLOT_RUN_SOURCE]=(uintptr_t)source_env;
    CHECK(sv_session_end() == SV_OK && !g_sessionEnv && !g_sessionActive && !strcmp(order,"FMND"));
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
    CHECK(sv_session_begin()==SV_OK); first=g_sessionEnv; order[0]=0;
    prior_destructions=destructions; namespace_clear_status=SV_ERR_INTERNAL;
    CHECK(sv_session_end()==SV_ERR_INTERNAL && g_sessionEnv==first && !g_sessionActive);
    CHECK(destructions==prior_destructions && !strcmp(order,"FMN"));
    namespace_clear_status=SV_OK; order[0]=0;
    CHECK(sv_session_end()==SV_OK && !g_sessionEnv && !strcmp(order,"MND"));
    ValueEval value={.source="normal"};int before_finish=finishes;
    CHECK(sv_run_on_main_thread(evaluate_main,&value));
    CHECK(value.status==SV_OK&&value.result.tag==SV_THUNK_TAG_BOOL&&value.result.value==1);
    CHECK(!g_sessionActive&&finishes==before_finish+1); /* inactive bracket preserved */
    CHECK(sv_session_begin()==SV_OK);before_finish=finishes;uint64_t epoch=sv_session_callback_epoch();
    g_sessionCommitCount++; /* legacy C history boundary must not expire callbacks */
    CHECK(sv_session_callback_epoch()==epoch);
    CHECK(sv_run_on_main_thread(evaluate_main,&value));
    CHECK(value.status==SV_OK&&g_sessionActive&&finishes==before_finish&&sv_session_callback_epoch()==epoch); /* caller bracket preserved */
    lua_top=3;value.source="consume";int previous_sets=lua_set_top_calls;
    CHECK(sv_run_on_main_thread(evaluate_main,&value)&&value.status==SV_OK&&lua_top==3&&lua_set_top_calls==previous_sets+1);
    previous_sets=lua_set_top_calls;
    value.source="runtime";CHECK(sv_run_on_main_thread(evaluate_main,&value));
    CHECK(value.status==SV_ERR_INTERNAL&&!g_sessionEnv&&!g_sessionActive&&!value.result.tag);
    CHECK(host_session_script_error()&&!strcmp(host_session_script_error(),"error"));
    CHECK(lua_set_top_calls==previous_sets); /* never repair an errored coroutine by changing top */
    CHECK(sv_session_callback_epoch()!=epoch);
    CHECK(allocations==constructions&&constructions==destructions);
    printf("Session lifecycle boundaries: %d failures; %d/%d environments released; %d source calls\n",failures,destructions,allocations,runs);
    return failures ? 1 : 0;
}
