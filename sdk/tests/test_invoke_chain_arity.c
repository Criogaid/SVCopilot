/* Actual legacy callback, stubbed native boundary; no real host calls. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../third_party/yyjson/yyjson.h"
#include "../core/sv_bridge_json.h"

void* g_sessionEnv;
static int calls, last_count, failed;
static bool null_result;
static int mode, owners, releases;
static SvThunkRawWrapper wrapper;
static SvThunkHandle weak;
static SvThunkEntry property;
static uintptr_t cell, token[2], environment[SV_LUA_ENV_SIZE / sizeof(uintptr_t)];
static unsigned char document[SV_DOC_FIELD_PROJECT + sizeof(uintptr_t)];
static char text[4096];
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op;(void)params;(void)out;(void)capacity;(void)id;
}
void* sv_thunk_env_sv_wrapper(void) { return mode == 5 ? &wrapper : (void*)0x123450; }
sv_error_t sv_thunk_wrap_object(SvThunkVar* v, void* raw) { *v=(SvThunkVar){SV_THUNK_TAG_OBJECT,mode == 5 ? (uintptr_t)&wrapper : (uintptr_t)raw}; return SV_OK; }
void* sv_thunk_probe_wrapper(void* raw) { return raw == &wrapper ? (void*)cell : NULL; }
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    if (value->tag == SV_THUNK_TAG_OBJECT || value->tag == SV_THUNK_TAG_STRING || value->tag == SV_THUNK_TAG_ARRAY) {
        owners--; releases++; if (owners < 0) failed++;
        if (value->tag == SV_THUNK_TAG_STRING) memset(text, '!', sizeof(text)-1);
    }
    *value=(SvThunkVar){0};return SV_OK;
}
void sv_thunk_var_object(SvThunkVar* v, void* raw) { *v=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)raw}; }
void sv_thunk_var_number(SvThunkVar* v, int32_t n) { *v=(SvThunkVar){SV_THUNK_TAG_NUMBER,(uint32_t)n}; }
void sv_thunk_var_double(SvThunkVar* v, double d, int slot) { (void)slot; v->tag=SV_THUNK_TAG_DOUBLE; memcpy(&v->value,&d,8); }
int32_t sv_thunk_number_value(const SvThunkVar* v) { return (int32_t)v->value; }
double sv_thunk_double_value(const SvThunkVar* v) { double d;memcpy(&d,&v->value,8);return d; }
bool sv_thunk_bool_value(const SvThunkVar* v) { return (v->value&255)!=0; }
SvThunkKind sv_thunk_result_kind(const SvThunkVar* v) {
    if (v->tag == SV_THUNK_TAG_OBJECT) return SV_THUNK_OBJECT;
    if (v->tag == SV_THUNK_TAG_STRING) return SV_THUNK_STRING;
    if (v->tag == SV_THUNK_TAG_ARRAY) return SV_THUNK_ARRAY;
    if (v->tag == SV_THUNK_TAG_INT64) return SV_THUNK_NUMBER;
    return v->tag == SV_THUNK_TAG_NULL ? SV_THUNK_NULL : SV_THUNK_VOID;
}
sv_error_t sv_thunk_invoke(const void* table,const SvThunkVar* self,const SvThunkVar* args,int argc,SvThunkVar* result) {
    (void)table;(void)args;
    if(self->value!=0x123450 && !(owners && self->value==(uintptr_t)&wrapper)) failed++;
    calls++;last_count=argc;
    if (mode >= 1 && mode <= 3) {
        if (calls == 1 || mode == 3) *result=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&wrapper};
        else *result=(SvThunkVar){SV_THUNK_TAG_STRING,(uintptr_t)text};
        owners++;return mode == 2 && calls == 2 ? SV_ERR_INVALID_ARG : SV_OK;
    }
    if (mode == 4) { *result=(SvThunkVar){SV_THUNK_TAG_INT64,INT64_C(9007199254740993)}; return SV_OK; }
    *result=(SvThunkVar){null_result ? SV_THUNK_TAG_NULL : SV_THUNK_TAG_VOID,UINTPTR_MAX};return SV_OK;
}
/* The extracted historical diagnostic has two unused probe-only locals. */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-variable"
#include "invoke_chain_under_test.c"
#pragma GCC diagnostic pop
#define CHECK(c) do { if(!(c)) {fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failed++;} } while(0)
static void run(const char* method,int count,int want) {
    InvokeChainCtx ctx={0};ctx.ok=true;
    size_t n=(size_t)snprintf(ctx.steps,sizeof(ctx.steps),"%s",method);
    for(int i=0;i<count;i++) n+=(size_t)snprintf(ctx.steps+n,sizeof(ctx.steps)-n,"%ss=PitchControlPoint",i?",":":");
    calls=0;last_count=-1;invoke_chain_main_cb(&ctx);
    CHECK(ctx.ok==(want!=0) && calls==want);
    if(want) {
        CHECK(last_count==count);
        yyjson_doc* d=yyjson_read(ctx.out,ctx.len,0);CHECK(d!=NULL);
        if (null_result && d) {
            yyjson_val* step=yyjson_arr_get(yyjson_obj_get(yyjson_doc_get_root(d),"steps"),0);
            const char* kind=yyjson_get_str(yyjson_obj_get(step,"kind"));
            CHECK(kind && !strcmp(kind,"null"));
            CHECK(yyjson_is_null(yyjson_obj_get(step,"value")));
        }
        yyjson_doc_free(d);
    } else if (!strcmp(method,"TrackMixer.setFxParams")) {
        CHECK(strstr(ctx.err,"requires typed FX parameters") != NULL && !strchr(ctx.err,'"'));
    } else CHECK(strstr(ctx.err,(!strcmp(method,"SV.create") || !strcmp(method,"Automation.remove"))?"wants 1..2 args":"wants 0 args")!=NULL);
}
static void ownership(const char* chain, int selected, bool want, int freed) {
    mode=selected;owners=releases=calls=0;
    strcpy(text,"quote \" slash \\ newline\n中文");
    InvokeChainCtx ctx={0};ctx.ok=true;strcpy(ctx.steps,chain);invoke_chain_main_cb(&ctx);
    CHECK(ctx.ok==want && owners==0 && releases==freed);
    if (ctx.ok) {
        yyjson_doc* json=yyjson_read(ctx.out,ctx.len,0);CHECK(json!=NULL);
        if (json && selected==1) {
            yyjson_val* step=yyjson_arr_get(yyjson_obj_get(yyjson_doc_get_root(json),"steps"),1);
            CHECK(!strcmp(yyjson_get_str(yyjson_obj_get(step,"value")),"quote \" slash \\ newline\n中文"));
        }
        if (json && selected==4) {
            yyjson_val* step=yyjson_arr_get(yyjson_obj_get(yyjson_doc_get_root(json),"steps"),0);
            CHECK(yyjson_get_sint(yyjson_obj_get(step,"value"))==INT64_C(9007199254740993));
        }
        yyjson_doc_free(json);
    }
}
static void probes(void) {
    mode=5;cell=0x567890;token[0]=0;token[1]=1;
    weak=(SvThunkHandle){0};weak.vt=SV_VA_HANDLE_VTABLE;weak.cell=(uintptr_t)&cell;weak.token=(uintptr_t)token;
    property=(SvThunkEntry){(uintptr_t)"__ptr__",SV_THUNK_TAG_OBJECT,(uintptr_t)&weak};
    wrapper=(SvThunkRawWrapper){SV_VA_WRAPPER_VT,0,(uintptr_t)&property,1,1};
    g_sessionEnv=environment;environment[SV_ENV_FIELD_DOCUMENT / sizeof(uintptr_t)]=(uintptr_t)document;
    uintptr_t project=0x6789a0;memcpy(document+SV_DOC_FIELD_PROJECT,&project,sizeof(project));
    InvokeChainCtx ctx={0};ctx.ok=true;strcpy(ctx.steps,"probe;cast.self=@raw=567890");invoke_chain_main_cb(&ctx);
    CHECK(ctx.ok);yyjson_doc* json=yyjson_read(ctx.out,ctx.len,0);CHECK(json!=NULL);
    if(json) {
        yyjson_val* steps=yyjson_obj_get(yyjson_doc_get_root(json),"steps");
        yyjson_val* p=yyjson_arr_get(steps,0);yyjson_val* c=yyjson_arr_get(steps,1);
        CHECK(strtoull(yyjson_get_str(yyjson_obj_get(p,"p2718")),NULL,16)==project);
        CHECK(strtoull(yyjson_get_str(yyjson_obj_get(p,"raw")),NULL,16)==cell);
        CHECK(strtoull(yyjson_get_str(yyjson_obj_get(c,"value")),NULL,16)==cell);
        yyjson_doc_free(json);
    }
    property.value=1; /* No unguarded handle dereference for a non-pointer. */
    memset(&ctx,0,sizeof(ctx));ctx.ok=true;strcpy(ctx.steps,"probe");invoke_chain_main_cb(&ctx);CHECK(ctx.ok);
    wrapper.count=2;wrapper.capacity=1;
    memset(&ctx,0,sizeof(ctx));ctx.ok=true;strcpy(ctx.steps,"probe");invoke_chain_main_cb(&ctx);CHECK(!ctx.ok);
    mode=0;
}
int main(void) {
    for(int count=0;count<=4;count++)run("SV.create",count,count==1||count==2);
    run("Note.getPitch",0,1);run("Note.getPitch",1,0);
    for(int count=0;count<=3;count++)run("Automation.remove",count,count==1||count==2);
    run("TrackMixer.setFxParams",1,0);
    null_result=true;run("Project.getNoteGroup",1,1);
    null_result=false;
    ownership("SV.getProject;Project.getFileName",1,true,2);
    ownership("SV.getProject;Project.getFileName",2,false,2);
    ownership("SV.getProject;SV.getProject:self=@sv",3,true,2);
    ownership("SV.getProject;missing",1,false,1);
    ownership("Project.getDuration",4,true,0);
    mode=3;owners=releases=calls=0;
    InvokeChainCtx large={0};large.ok=true;
    for(int i=0;i<35;i++) strcat(large.steps,i?";SV.getProject:self=@sv":"SV.getProject");
    invoke_chain_main_cb(&large);CHECK(!large.ok && large.len==0 && owners==0 && releases==35);
    probes();
    printf("Legacy chain arity: %d failures\n",failed);return failed?1:0;
}
