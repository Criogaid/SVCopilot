/* Actual shared wire owner against mock data plus controlled SDK failures. */
#include "sv_mock.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static int dispatches,voice_calls,db_calls;
static bool dispatch_enabled=true;
static sv_error_t voice_status,db_status;
static bool escaped;
static const char escaped_name[]="\xe6\xad\x8c\"\xe6\x89\x8b\\x";
static sv_error_t read_voice(sv_track_t* t,sv_voice_info_t* v) {
    voice_calls++;sv_error_t status=voice_status!=SV_OK?voice_status:sv_track_get_voice(t,v);
    if(status==SV_OK && escaped)strcpy(v->vdbUri,escaped_name);
    return status;
}
static sv_error_t read_db(sv_track_t* t,sv_database_desc_t* v) {
    db_calls++;sv_error_t status=db_status!=SV_OK?db_status:sv_track_get_database(t,v);
    if(status==SV_OK && escaped){strcpy(v->name,escaped_name);strcpy(v->language_override,"override");}
    return status;
}
static bool dispatch(void (*cb)(void*),void* arg) { dispatches++;if(!dispatch_enabled)return false;cb(arg);return true; }
#define sv_track_get_voice read_voice
#define sv_track_get_database read_db
#define sv_run_on_main_thread dispatch
#include "../core/sv_rpc_scalar.c"
void bridge_dispatch_parsed(const char* op, yyjson_val* params, char* out, size_t capacity, const char* id) {
    (void)op; (void)params; (void)out; (void)capacity; (void)id; assert(false);
}

static yyjson_doc* request(const char* params) {
    char input[512],output[4096];
    snprintf(input,sizeof(input),"{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\"id\",\"method\":\"sv_get_voice\",\"params\":%s}",params);
    assert(sv_rpc_scalar(input,"sv_get_voice",output,sizeof(output)));
    yyjson_doc* doc=yyjson_read(output,strlen(output),0);assert(doc);
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc),"id"),"quoted\"id"));return doc;
}
static void error(const char* params,int code,int sdk) {
    yyjson_doc* doc=request(params);yyjson_val* root=yyjson_doc_get_root(doc);assert(!yyjson_obj_get(root,"result"));
    yyjson_val* e=yyjson_obj_get(root,"error");assert(yyjson_get_int(yyjson_obj_get(e,"code"))==code);
    if(sdk)assert(yyjson_get_int(yyjson_obj_get(e,"sdkCode"))==sdk);
    yyjson_doc_free(doc);
}
int main(void) {
    sv_mock_reset();sv_track_t* t=sv_mock_create_track("voice");assert(sv_project_add_track(sv_get_current_project(),t)==SV_OK);
    assert(sv_track_add_main_group_ref(t)==0);sv_group_ref_t* ref=sv_track_get_group_ref(t,0);
    yyjson_doc* doc=request("{\"trackIndex\":0}");yyjson_val* v=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    const char* optional[]={"loudness","tension","breathiness","gender","toneShift","consonantStrength"};
    for(size_t i=0;i<6;i++)assert(!yyjson_obj_get(v,optional[i]));
    assert(yyjson_equals_str(yyjson_obj_get(v,"vocalMode"),""));assert(yyjson_get_int(yyjson_obj_get(v,"singers"))==1);yyjson_doc_free(doc);
    sv_voice_info_t input={0};input.tension=0.0f;assert(sv_group_ref_set_voice_fields(ref,&input,SV_VOICE_F_TENSION)==SV_OK);
    doc=request("{\"trackIndex\":0}");v=yyjson_obj_get(yyjson_doc_get_root(doc),"result");assert(yyjson_is_num(yyjson_obj_get(v,"tension")) && yyjson_get_num(yyjson_obj_get(v,"tension"))==0);assert(!yyjson_obj_get(v,"consonantStrength"));yyjson_doc_free(doc);
    /* Serializer fixture only: override returned SDK copies, never bind an
     * unknown mock singer to manufacture host inventory/identity evidence. */
    escaped=true;
    doc=request("{\"trackIndex\":0}");v=yyjson_obj_get(yyjson_doc_get_root(doc),"result");assert(yyjson_equals_str(yyjson_obj_get(v,"vdbUri"),escaped_name));assert(yyjson_equals_str(yyjson_obj_get(yyjson_obj_get(v,"database"),"languageOverride"),"override"));yyjson_doc_free(doc);escaped=false;
    const char* invalid[]={"null","{}","{\"trackIndex\":true}","{\"trackIndex\":-1}","{\"trackIndex\":0.5}","{\"trackIndex\":2147483648}","{\"trackIndex\":\"0\"}",
        "{\"trackIndex\":0,\"trackIndex\":1}","{\"trackIndex\":0,\"track\\u0049ndex\":1}"};
    int old=dispatches;for(size_t i=0;i<sizeof(invalid)/sizeof(*invalid);i++)error(invalid[i],-32602,0);assert(dispatches==old);
    error("{\"trackIndex\":1}",-32004,SV_ERR_OUT_OF_PROJECT);
    voice_status=SV_ERR_UNSUPPORTED;old=db_calls;error("{\"trackIndex\":0}",-32006,SV_ERR_UNSUPPORTED);assert(db_calls==old);voice_status=SV_OK;
    db_status=SV_ERR_INTERNAL;error("{\"trackIndex\":0}",-32000,SV_ERR_INTERNAL);db_status=SV_OK;
    dispatch_enabled=false;old=voice_calls;error("{\"trackIndex\":0}",-32000,SV_ERR_NOT_READY);assert(voice_calls==old);dispatch_enabled=true;
    input.loudnessDb=INFINITY;assert(sv_group_ref_set_voice_fields(ref,&input,SV_VOICE_F_LOUDNESS)==SV_OK);error("{\"trackIndex\":0}",-32006,SV_ERR_UNSUPPORTED);
    char tiny[20];memset(tiny,0xA5,sizeof(tiny));assert(sv_rpc_scalar("{}","sv_get_voice",tiny,sizeof(tiny)) && !tiny[0]);
    for(size_t i=1;i<sizeof(tiny);++i)assert((unsigned char)tiny[i]==0xA5);
    char out[512];assert(sv_rpc_scalar("{bad","sv_get_voice",out,sizeof(out)));doc=yyjson_read(out,strlen(out),0);assert(doc && yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32700);yyjson_doc_free(doc);
    assert(!sv_rpc_scalar("{}","unknown",out,sizeof(out)));sv_mock_reset();puts("Canonical voice JSON: passed");return 0;
}
