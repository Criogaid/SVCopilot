/* Actual legacy endpoint code with controlled C SDK results. Wire/dispatch
 * coverage only; live descriptor binding/history is tested in the host. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static sv_database_desc_t databases[2];
static int dispatches, writes, reads, finishes;
static bool dispatch_enabled=true, active, cold_getter, project_ready=true;
static sv_error_t write_status, readback_status, finish_status;
static sv_track_t* track(int i) { return (sv_track_t*)(uintptr_t)(i+1); }
sv_project_t* sv_get_current_project(void) {
    if(cold_getter)active=true;
    return project_ready?(sv_project_t*)(uintptr_t)10:NULL;
}
int sv_project_get_track_count(sv_project_t* p) { assert(p);return 2; }
sv_track_t* sv_project_get_track(sv_project_t* p,int i) { assert(p);return i>=0 && i<2?track(i):NULL; }
sv_error_t sv_track_get_database(sv_track_t* t,sv_database_desc_t* d) {
    reads++;active=true;
    if(writes && readback_status)return readback_status;
    *d=databases[(uintptr_t)t-1];return SV_OK;
}
sv_error_t sv_track_set_database(sv_track_t* t,const sv_database_desc_t* d) {
    writes++;assert(!active);
    if(write_status)return write_status;
    databases[(uintptr_t)t-1]=*d;return SV_OK;
}
bool sv_session_is_active(void) { return active; }
sv_error_t sv_session_finish(void) { finishes++;if(finish_status)return finish_status;active=false;return SV_OK; }
bool sv_run_on_main_thread(void (*cb)(void*),void* arg) { dispatches++;if(!dispatch_enabled)return false;cb(arg);return true; }
void bridge_dispatch_parsed(const char* op,yyjson_val* p,char* out,size_t n,const char* id) {
    (void)op;(void)p;(void)out;(void)n;(void)id;assert(false);
}
#include "bind_database_under_test.c"
static void reset(void) {
    memset(databases,0,sizeof(databases));strcpy(databases[0].name,"target");strcpy(databases[1].name,"plain");
    strcpy(databases[1].language,"ja\"\n");strcpy(databases[1].phoneset,"phone\\x");
    strcpy(databases[1].version,"v2");strcpy(databases[1].backend,"backend");
    strcpy(databases[1].language_override,"override");strcpy(databases[1].phoneset_override,"override2");
    dispatches=writes=reads=finishes=0;active=cold_getter=false;write_status=readback_status=finish_status=SV_OK;
    dispatch_enabled=project_ready=true;
}
static yyjson_doc* request_field(const char* params,int expected_error,const char* name_key) {
    char input[2048];unsigned char out[4097];memset(out,0x5a,sizeof(out));
    snprintf(input,sizeof(input),"{\"method\":\"sv_bind_singer\",\"params\":%s,\"id\":\"wire\\\"\"}",params);
    assert(bind_database_rpc(input,(char*)out,4096,"\"wire\\\"\"",name_key)==0);
    assert(out[4096]==0x5a && memchr(out,0,4096));
    yyjson_doc* doc=yyjson_read((char*)out,strlen((char*)out),0);assert(doc);
    yyjson_val* root=yyjson_doc_get_root(doc),*error=yyjson_obj_get(root,"error");
    assert(yyjson_equals_str(yyjson_obj_get(root,"id"),"wire\""));
    if(expected_error)assert(error && yyjson_get_int(yyjson_obj_get(error,"code"))==expected_error);
    else assert(!error && yyjson_obj_get(root,"result"));
    return doc;
}
static yyjson_doc* request(const char* params,int expected_error) { return request_field(params,expected_error,"name"); }
static void error(const char* params,int code) { yyjson_doc_free(request(params,code)); }
static void singer_error(const char* params,int code) { yyjson_doc_free(request_field(params,code,"singer")); }
int main(void) {
    reset();yyjson_doc* doc=request("{\"name\":\"plain\"}",0);yyjson_doc_free(doc);
    assert(writes==1 && dispatches==1 && !active && finishes==2 && !memcmp(&databases[0],&databases[1],sizeof(databases[0])));
    reset();strcpy(databases[1].name,"歌\"\\\n🎵");
    doc=request("{\"trackIndex\":0,\"name\":\"\\u6b4c\\\"\\\\\\n\\ud83c\\udfb5\"}",0);
    yyjson_val* result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    assert(yyjson_equals_str(yyjson_obj_get(result,"name"),databases[1].name));
    assert(yyjson_equals_str(yyjson_obj_get(result,"language"),databases[1].language));
    assert(yyjson_equals_str(yyjson_obj_get(result,"phoneset"),databases[1].phoneset));
    yyjson_doc_free(doc);assert(!active && writes==1);
    const char* bad[]={"null","{}","{\"name\":false}","{\"name\":\"\"}","{\"name\":\"plain\\u0000x\"}",
        "{\"name\":\"plain\",\"trackIndex\":-1}","{\"name\":\"plain\",\"trackIndex\":0.5}",
        "{\"name\":\"plain\",\"trackIndex\":4294967296}","{\"name\":\"plain\",\"trackIndex\":\"0\"}",
        "{\"name\":\"plain\",\"trackIndex\":true}","{\"name\":\"plain\",\"name\":\"other\"}",
        "{\"name\":\"plain\",\"trackIndex\":0,\"trackIndex\":1}"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++){reset();error(bad[i],-32602);assert(!dispatches && !writes && !reads);}
    reset();char long_name[65],params[128];memset(long_name,'x',64);long_name[64]=0;
    snprintf(params,sizeof(params),"{\"name\":\"%s\"}",long_name);error(params,-32602);assert(!dispatches && !writes && !reads);
    reset();error("{\"shadow\":{\"name\":\"plain\"},\"name\":\"missing\"}",-32602);assert(!writes && !active);
    reset();active=true;error("{\"name\":\"missing\"}",-32602);assert(!writes && active && !finishes);
    reset();error("{\"name\":\"plain\",\"trackIndex\":2}",-32002);assert(!writes && !reads);
    reset();dispatch_enabled=false;error("{\"name\":\"plain\"}",-32000);assert(!writes && !reads);
    reset();write_status=SV_ERR_INTERNAL;error("{\"name\":\"plain\"}",-32000);assert(writes==1 && !active);
    reset();readback_status=SV_ERR_INTERNAL;error("{\"name\":\"plain\"}",-32000);assert(writes==1 && !active);
    reset();finish_status=SV_ERR_INTERNAL;error("{\"name\":\"plain\"}",-32000);assert(!writes);
    /* The compatibility singer field must reach the same actual setter and
     * retain only its original response fields, using the host readback. */
    reset();strcpy(databases[1].name,"歌\"\\\n🎵");
    doc=request_field("{\"singer\":\"\\u6b4c\\\"\\\\\\n\\ud83c\\udfb5\"}",0,"singer");
    result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    assert(yyjson_obj_size(result)==3);
    assert(yyjson_equals_str(yyjson_obj_get(result,"status"),"ok"));
    assert(yyjson_get_int(yyjson_obj_get(result,"trackIndex"))==0);
    assert(yyjson_equals_str(yyjson_obj_get(result,"singer"),databases[1].name));
    yyjson_doc_free(doc);
    assert(writes==1 && dispatches==1 && finishes==2 && !active && !memcmp(&databases[0],&databases[1],sizeof(databases[0])));
    const char* bad_singers[]={"null","{}","{\"name\":\"plain\"}","{\"singer\":false}",
        "{\"singer\":\"\"}","{\"singer\":\"plain\\u0000x\"}",
        "{\"singer\":\"plain\",\"trackIndex\":-1}","{\"singer\":\"plain\",\"trackIndex\":0.5}",
        "{\"singer\":\"plain\",\"trackIndex\":4294967296}","{\"singer\":\"plain\",\"trackIndex\":\"0\"}",
        "{\"singer\":\"plain\",\"trackIndex\":true}","{\"singer\":\"plain\",\"singer\":\"other\"}",
        "{\"singer\":\"plain\",\"trackIndex\":0,\"trackIndex\":1}","{\"shadow\":{\"singer\":\"plain\"}}"};
    for(size_t i=0;i<sizeof(bad_singers)/sizeof(*bad_singers);i++){
        reset();singer_error(bad_singers[i],-32602);assert(!dispatches && !writes && !reads);
    }
    reset();snprintf(params,sizeof(params),"{\"singer\":\"%s\"}",long_name);
    singer_error(params,-32602);assert(!dispatches && !writes && !reads);
    reset();singer_error("{\"shadow\":{\"singer\":\"plain\"},\"singer\":\"missing\"}",-32602);assert(!writes && !active);
    reset();singer_error("{\"singer\":\"plain\",\"trackIndex\":2}",-32002);assert(!writes && !reads);
    reset();dispatch_enabled=false;singer_error("{\"singer\":\"plain\"}",-32000);assert(!writes && !reads);
    reset();write_status=SV_ERR_INTERNAL;singer_error("{\"singer\":\"plain\"}",-32000);assert(writes==1 && !active);
    reset();readback_status=SV_ERR_INTERNAL;singer_error("{\"singer\":\"plain\"}",-32000);assert(writes==1 && !active);
    reset();finish_status=SV_ERR_INTERNAL;singer_error("{\"singer\":\"plain\"}",-32000);assert(!writes);
    /* Failed lookup must finish only the session opened by cold navigation. */
    reset();cold_getter=true;error("{\"name\":\"missing\"}",-32602);assert(!writes && finishes==1 && !active);
    reset();cold_getter=true;error("{\"name\":\"plain\",\"trackIndex\":2}",-32002);assert(!writes && !reads && finishes==1 && !active);
    reset();cold_getter=true;project_ready=false;error("{\"name\":\"plain\"}",-32000);assert(!writes && !reads && finishes==1 && !active);
    reset();cold_getter=true;finish_status=SV_ERR_INTERNAL;error("{\"name\":\"missing\"}",-32000);assert(!writes && finishes==1 && active);
    reset();active=cold_getter=true;error("{\"name\":\"missing\"}",-32602);assert(!writes && !finishes && active);
    reset();active=cold_getter=true;error("{\"name\":\"plain\",\"trackIndex\":2}",-32002);assert(!writes && !reads && !finishes && active);
    /* A successful bind deliberately remains a separate committed operation,
     * including when a caller already has a session. */
    reset();active=cold_getter=true;doc=request("{\"name\":\"plain\"}",0);yyjson_doc_free(doc);
    assert(writes==1 && finishes==2 && !active && !memcmp(&databases[0],&databases[1],sizeof(databases[0])));
    puts("Database bind JSON/GUI/error contract: passed");return 0;
}
