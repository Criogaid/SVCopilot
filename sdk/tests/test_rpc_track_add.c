/* Production JSON boundary: typed failures, rollback, IDs and UTF-8 decoding. */
#include "sv_internal.h"
#include "../core/sv_bridge_json.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int failures, creates, adds, discards, finishes, dispatches, navigation, mode;
static bool active, dispatch_ok=true, gui;
static char supplied[4096];
#define CHECK(c) do { if(!(c)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failures++;} } while(0)
bool sv_run_on_main_thread(void(*cb)(void*),void* data){dispatches++;if(!dispatch_ok)return false;gui=true;cb(data);gui=false;return true;}
bool sv_session_is_active(void){CHECK(gui);return active;}
sv_project_t* sv_get_current_project(void){CHECK(gui);navigation++;active=true;return mode==1?NULL:(void*)1;}
sv_track_t* sv_track_create(const char* name){CHECK(gui);creates++;snprintf(supplied,sizeof(supplied),"%s",name);return mode==2?NULL:(void*)2;}
sv_error_t sv_project_add_track(sv_project_t* p,sv_track_t* t){CHECK(gui&&p==(void*)1&&t==(void*)2);adds++;return mode==3?SV_ERR_INVALID_ARG:SV_OK;}
int sv_track_get_index(sv_track_t* t){CHECK(gui&&t==(void*)2);return 11;}
sv_error_t host_created_track_discard(sv_track_t* t){CHECK(gui&&t==(void*)2);discards++;return SV_OK;}
sv_error_t sv_session_finish(void){CHECK(gui);finishes++;active=false;return SV_OK;}
void bridge_dispatch_parsed(const char* op,yyjson_val* params,char* out,size_t capacity,const char* id){(void)op;(void)params;(void)out;(void)capacity;(void)id;CHECK(false);}
#include "track_add_under_test.c"
static void request(const char* params,const char* wanted,int code,int entered){
    char input[8192],out[8192];int before_create=creates;
    int before_dispatch=dispatches,before_navigation=navigation,before_add=adds,before_discard=discards,before_finish=finishes;
    bool was_active=active;
    snprintf(input,sizeof(input),"{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\" 🎵\",\"method\":\"sv_add_track\",\"params\":%s}",params);
    add_track_rpc(input,out,sizeof(out));
    yyjson_doc* doc=yyjson_read(out,strlen(out),0);CHECK(doc);yyjson_val* root=yyjson_doc_get_root(doc);
    CHECK(code==-32700 ? yyjson_is_null(yyjson_obj_get(root,"id")) : yyjson_equals_str(yyjson_obj_get(root,"id"),"quoted\" 🎵"));
    yyjson_val* error=yyjson_obj_get(root,"error"),*result=yyjson_obj_get(root,"result");
    if(code)CHECK(error&&!result&&yyjson_get_int(yyjson_obj_get(error,"code"))==code);
    else CHECK(!error&&yyjson_equals_str(yyjson_obj_get(result,"trackName"),wanted)&&yyjson_get_int(yyjson_obj_get(result,"trackIndex"))==11);
    if(wanted&&entered) { CHECK(!strcmp(supplied,wanted)); }
    CHECK(creates-before_create==entered);
    if(code==-32602||code==-32700)CHECK(dispatches==before_dispatch&&navigation==before_navigation&&adds==before_add&&
                                     discards==before_discard&&finishes==before_finish&&active==was_active);
    yyjson_doc_free(doc);
}
int main(void){
    request("{}","Track 1",0,1);
    request("{\"name\":\"\\u4e2d\\u6587 \\ud83c\\udfb5 \\\" \\n\\t\\\\\"}","中文 🎵 \" \n\t\\",0,1);
    request("{\"name\":\"\",\"singer\":\"\"}","",0,1);
    /* Unknown direct fields remain compatible; nested names never supply or
     * replace these optional direct parameters. */
    request("{\"shadow\":{\"name\":\"nested\",\"singer\":\"nested singer\"}}","Track 1",0,1);
    request("{\"name\":\"direct\",\"shadow\":{\"name\":\"nested\",\"singer\":\"nested singer\"},\"extra\":1,\"extra\":2}","direct",0,1);
    const char* invalid[]={"null","[]","{\"name\":null}","{\"name\":12}","{\"name\":{}}","{\"name\":\"a\\u0000b\"}","{\"singer\":12}","{\"singer\":\"a\\u0000b\"}"};
    for(size_t i=0;i<sizeof(invalid)/sizeof(*invalid);i++)request(invalid[i],NULL,-32602,0);
    const char* duplicate[]={
        "{\"name\":\"first\",\"name\":\"second\"}",
        "{\"name\":\"same\",\"name\":\"same\"}",
        "{\"name\":\"first\",\"\\u006eame\":\"escaped\"}",
        "{\"name\":\"first\",\"name\":null}",
        "{\"singer\":\"\",\"singer\":\"\"}",
        "{\"singer\":\"\",\"singer\":\"unexpected binding\"}",
        "{\"singer\":\"\",\"\\u0073inger\":\"escaped binding\"}",
        "{\"name\":\"valid\",\"singer\":\"unsupported\",\"singer\":\"\"}"
    };
    for(size_t i=0;i<sizeof(duplicate)/sizeof(*duplicate);i++)request(duplicate[i],NULL,-32602,0);
    request("{\"singer\":\"catalog singer\"}",NULL,-32000,0);
    request("{\"name\":\"\\ud800\"}",NULL,-32700,0); /* Invalid JSON has null reply ID. */
    mode=1;request("{}",NULL,-32000,0);mode=2;request("{}",NULL,-32000,1);mode=3;
    int previous=discards;request("{}",NULL,-32000,1);CHECK(discards==previous+1);mode=0;
    dispatch_ok=false;request("{}",NULL,-32000,0);dispatch_ok=true;
    gui=true;active=true;gui=false;
    request(duplicate[2],NULL,-32602,0);
    int old_finishes=finishes;request("{}","Track 1",0,1);CHECK(active&&finishes==old_finishes);
    printf("Track-add JSON: %d failures; %d creations/%d adds/%d discarded\n",failures,creates,adds,discards);
    return failures?1:0;
}
