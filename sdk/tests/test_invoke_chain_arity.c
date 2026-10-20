/* Actual legacy callback, stubbed native boundary; no real host calls. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../third_party/yyjson/yyjson.h"

void* g_sessionEnv;
static int calls, last_count, failed;
static bool null_result;
void* sv_thunk_env_sv_wrapper(void) { return (void*)0x123450; }
sv_error_t sv_thunk_wrap_object(SvThunkVar* v, void* raw) { *v=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)raw}; return SV_OK; }
void sv_thunk_var_object(SvThunkVar* v, void* raw) { *v=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)raw}; }
void sv_thunk_var_number(SvThunkVar* v, int32_t n) { *v=(SvThunkVar){SV_THUNK_TAG_NUMBER,(uint32_t)n}; }
void sv_thunk_var_double(SvThunkVar* v, double d, int slot) { (void)slot; v->tag=SV_THUNK_TAG_DOUBLE; memcpy(&v->value,&d,8); }
int32_t sv_thunk_number_value(const SvThunkVar* v) { return (int32_t)v->value; }
double sv_thunk_double_value(const SvThunkVar* v) { double d;memcpy(&d,&v->value,8);return d; }
bool sv_thunk_bool_value(const SvThunkVar* v) { return (v->value&255)!=0; }
SvThunkKind sv_thunk_result_kind(const SvThunkVar* v) { return v->tag == SV_THUNK_TAG_NULL ? SV_THUNK_NULL : SV_THUNK_VOID; }
sv_error_t sv_thunk_invoke(const void* table,const SvThunkVar* self,const SvThunkVar* args,int argc,SvThunkVar* result) {
    (void)table;(void)args;
    if(self->value!=0x123450) failed++;
    calls++;last_count=argc;*result=(SvThunkVar){null_result ? SV_THUNK_TAG_NULL : SV_THUNK_TAG_VOID,UINTPTR_MAX};return SV_OK;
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
int main(void) {
    for(int count=0;count<=4;count++)run("SV.create",count,count==1||count==2);
    run("Note.getPitch",0,1);run("Note.getPitch",1,0);
    for(int count=0;count<=3;count++)run("Automation.remove",count,count==1||count==2);
    run("TrackMixer.setFxParams",1,0);
    null_result=true;run("Project.getNoteGroup",1,1);
    printf("Legacy chain arity: %d failures\n",failed);return failed?1:0;
}
