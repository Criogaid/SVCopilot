#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <stdio.h>
#include <string.h>

static int failures,count,scan_error,calls,scan_count,installed_count,installed_scan_error;
static int installed_calls,dispatches,finishes;
static bool enabled,on_main,active,cold,installed_activates;
static sv_error_t finish_error;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
void bridge_dispatch_parsed(const char* op,yyjson_val* params,char* out,size_t capacity,const char* id){
    (void)op;(void)params;(void)out;(void)capacity;(void)id;CHECK(false);
}
bool sv_run_on_main_thread(void(*callback)(void*),void* parameter){dispatches++;if(!enabled)return false;CHECK(!on_main);on_main=true;callback(parameter);on_main=false;return true;}
bool sv_session_is_active(void){CHECK(on_main);return active;}
sv_error_t sv_session_finish(void){CHECK(on_main&&active);finishes++;if(finish_error==SV_OK)active=false;return finish_error;}
int sv_singers_get_project_count(void){CHECK(on_main);calls++;if(cold)active=true;return count;}
int sv_singers_scan_project(sv_singer_info_t* out,int capacity){
    CHECK(on_main&&capacity==count);calls++;if(scan_error)return scan_error;
    int result=scan_count<0?count:scan_count;
    if(result>capacity)return result; /* Bad C result, without overrunning the stub's output. */
    for(int i=0;i<result;i++){memset(out+i,0,sizeof(*out));snprintf(out[i].name,sizeof(out[i].name),"Voice \"%d\" \\ 中文",i);strcpy(out[i].vdbUri,out[i].name);}
    return result;
}
int sv_singers_get_installed_count(void){CHECK(on_main);installed_calls++;if(installed_activates)active=true;return installed_count;}
int sv_singers_scan_installed(sv_singer_info_t* out,int capacity){
    CHECK(on_main&&capacity==installed_count);installed_calls++;if(installed_scan_error)return installed_scan_error;
    for(int i=0;i<installed_count;i++){memset(out+i,0,sizeof(*out));snprintf(out[i].name,sizeof(out[i].name),"Installed %d",i);}
    return installed_count;
}
static void reset(void){
    count=20;installed_count=3;scan_count=-1;
    scan_error=installed_scan_error=calls=installed_calls=dispatches=finishes=0;
    enabled=cold=true;on_main=active=installed_activates=false;finish_error=SV_OK;
}
static yyjson_doc* invoke(const char* input,const char* method,size_t capacity){
    unsigned char output[32769];memset(output,0xA5,sizeof(output));
    CHECK(capacity<sizeof(output));CHECK(sv_rpc_singers(input,method,(char*)output,capacity));
    for(size_t i=capacity;i<sizeof(output);++i)CHECK(output[i]==0xA5);
    if(!capacity)return NULL;
    CHECK(memchr(output,0,capacity)!=NULL);
    if(!output[0])return NULL;
    yyjson_doc* doc=yyjson_read((char*)output,strlen((char*)output),0);CHECK(doc!=NULL);
    if(doc){
        yyjson_val* root=yyjson_doc_get_root(doc),*e=yyjson_obj_get(root,"error");
        CHECK(yyjson_equals_str(yyjson_obj_get(root,"jsonrpc"),"2.0"));
        CHECK(!!yyjson_obj_get(root,"result")!=!!e);
        if(e)CHECK(yyjson_is_int(yyjson_obj_get(e,"code"))&&yyjson_is_str(yyjson_obj_get(e,"message")));
    }
    return doc;
}
static yyjson_doc* request(const char* method,const char* params){
    char input[512];
    snprintf(input,sizeof(input),"{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\"id\",\"method\":\"%s\",\"params\":%s}",method,params);
    yyjson_doc* doc=invoke(input,method,32768);CHECK(doc!=NULL);
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc),"id"),"quoted\"id"));return doc;
}
static void error(const char* method,const char* params,int code,int sdk,int cleanup){
    yyjson_doc* doc=request(method,params);yyjson_val* root=yyjson_doc_get_root(doc),*e=yyjson_obj_get(root,"error");
    CHECK(yyjson_get_int(yyjson_obj_get(e,"code"))==code);
    if(sdk)CHECK(yyjson_get_int(yyjson_obj_get(e,"sdkCode"))==sdk&&yyjson_get_int(yyjson_obj_get(e,"cleanupCode"))==cleanup);
    yyjson_doc_free(doc);
}
int main(void){
    reset();
    yyjson_doc* doc=request("sv_list_singers","{}");yyjson_val* root=yyjson_doc_get_root(doc),*result=yyjson_obj_get(root,"result");
    CHECK(yyjson_equals_str(yyjson_obj_get(root,"id"),"quoted\"id"));
    CHECK(yyjson_get_int(yyjson_obj_get(result,"count"))==20&&yyjson_arr_size(yyjson_obj_get(result,"singers"))==20);
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_arr_get(yyjson_obj_get(result,"singers"),19),"name"),"Voice \"19\" \\ 中文"));yyjson_doc_free(doc);
    CHECK(!active&&finishes==1&&calls==2&&dispatches==1);
    reset();doc=request("sv_list_installed_singers","{}");
    result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    CHECK(yyjson_get_int(yyjson_obj_get(result,"count"))==3&&yyjson_arr_size(yyjson_obj_get(result,"singers"))==3);
    CHECK(!calls&&installed_calls==2&&!active&&!finishes);yyjson_doc_free(doc);
    reset();count=0;doc=request("sv_list_singers","{}");result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");CHECK(!yyjson_get_int(yyjson_obj_get(result,"count")));yyjson_doc_free(doc);
    CHECK(calls==1&&finishes==1&&!active);
    reset();scan_count=0;doc=request("sv_list_singers","{}");result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");CHECK(!yyjson_get_int(yyjson_obj_get(result,"count")));yyjson_doc_free(doc);
    CHECK(calls==2&&finishes==1&&!active);
    reset();scan_count=2;doc=request("sv_list_singers","{}");result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    CHECK(yyjson_get_int(yyjson_obj_get(result,"count"))==2&&yyjson_arr_size(yyjson_obj_get(result,"singers"))==2);yyjson_doc_free(doc);
    reset();count=SV_ERR_UNSUPPORTED;error("sv_list_singers","{}",-32006,SV_ERR_UNSUPPORTED,SV_OK);CHECK(finishes==1&&!active&&calls==1);
    reset();scan_error=SV_ERR_OUT_OF_RANGE;error("sv_list_singers","{}",-32007,SV_ERR_OUT_OF_RANGE,SV_OK);CHECK(finishes==1&&!active&&calls==2);
    reset();scan_count=21;error("sv_list_singers","{}",-32000,SV_ERR_INTERNAL,SV_OK);CHECK(finishes==1&&!active);
    reset();finish_error=SV_ERR_INTERNAL;error("sv_list_singers","{}",-32000,SV_ERR_INTERNAL,SV_ERR_INTERNAL);CHECK(active&&finishes==1);
    reset();count=0;finish_error=SV_ERR_INTERNAL;error("sv_list_singers","{}",-32000,SV_ERR_INTERNAL,SV_ERR_INTERNAL);CHECK(active&&finishes==1&&calls==1);
    reset();count=SV_ERR_NOT_READY;finish_error=SV_ERR_INTERNAL;
    error("sv_list_singers","{}",-32000,SV_ERR_NOT_READY,SV_ERR_INTERNAL);CHECK(active&&finishes==1&&calls==1);
    reset();scan_error=SV_ERR_UNSUPPORTED;finish_error=SV_ERR_INTERNAL;
    error("sv_list_singers","{}",-32006,SV_ERR_UNSUPPORTED,SV_ERR_INTERNAL);CHECK(active&&finishes==1&&calls==2);
    reset();installed_count=SV_ERR_NOT_READY;error("sv_list_installed_singers","{}",-32000,SV_ERR_NOT_READY,SV_OK);CHECK(!active&&!finishes&&!calls&&installed_calls==1);
    reset();installed_scan_error=SV_ERR_UNSUPPORTED;error("sv_list_installed_singers","{}",-32006,SV_ERR_UNSUPPORTED,SV_OK);CHECK(!active&&!finishes&&!calls&&installed_calls==2);
    reset();installed_activates=true;doc=request("sv_list_installed_singers","{}");yyjson_doc_free(doc);CHECK(finishes==1&&!active&&!calls);
    reset();cold=false;doc=request("sv_list_singers","{}");yyjson_doc_free(doc);CHECK(!active&&!finishes);
    const char* methods[]={"sv_list_singers","sv_list_installed_singers"};
    for(size_t i=0;i<2;++i){
        reset();active=true;doc=request(methods[i],"{}");yyjson_doc_free(doc);CHECK(active&&!finishes);
        reset();active=true;count=installed_count=SV_ERR_NOT_READY;
        error(methods[i],"{}",-32000,SV_ERR_NOT_READY,SV_OK);CHECK(active&&!finishes);
        reset();active=true;count=installed_count=0;
        doc=request(methods[i],"{}");yyjson_doc_free(doc);CHECK(active&&!finishes);
        reset();enabled=false;error(methods[i],"{}",-32000,SV_ERR_NOT_READY,SV_OK);CHECK(!calls&&!installed_calls&&!finishes);
        reset();error(methods[i],"[]",-32602,0,0);error(methods[i],"null",-32602,0,0);CHECK(!dispatches&&!finishes);
        reset();doc=request(methods[i],"{\"extra\":1,\"extra\":2,\"nested\":{\"trackIndex\":9}}");yyjson_doc_free(doc);CHECK(dispatches==1);
        /* Encoding happens after the read; failure must still leave the
         * original caller bracket or finish the session owned by this query. */
        for(size_t capacity=0;capacity<=200;capacity+=10){
            reset();char input[512];
            snprintf(input,sizeof(input),"{\"id\":\"long\\\"🎵0123456789012345678901234567890123456789\",\"method\":\"%s\"}",methods[i]);
            doc=invoke(input,methods[i],capacity);
            CHECK(!active&&finishes==(int)(i==0&&capacity>=64));
            if(doc){
                root=yyjson_doc_get_root(doc);
                CHECK(yyjson_equals_str(yyjson_obj_get(root,"id"),"long\"🎵0123456789012345678901234567890123456789"));
                CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(root,"error"),"code"))==-32006);
                yyjson_doc_free(doc);
            }
        }
    }
    reset();doc=invoke("{bad","sv_list_singers",512);CHECK(doc!=NULL);CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32700);yyjson_doc_free(doc);CHECK(!dispatches);
    reset();doc=invoke("{\"method\":\"sv_list_singers\",\"id\":1,\"id\":2}","sv_list_singers",512);CHECK(doc!=NULL);CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32600);yyjson_doc_free(doc);CHECK(!dispatches);
    reset();doc=invoke("{\"method\":\"sv_list_installed_singers\",\"id\":9007199254740993}","sv_list_singers",512);CHECK(doc!=NULL);
    root=yyjson_doc_get_root(doc);CHECK(yyjson_get_uint(yyjson_obj_get(root,"id"))==UINT64_C(9007199254740993));
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(root,"error"),"sdkCode"))==SV_ERR_INVALID_ARG);yyjson_doc_free(doc);CHECK(!dispatches);
    char output[512];memset(output,'x',sizeof(output));
    CHECK(!sv_rpc_singers("{}","other",output,sizeof(output))&&output[0]=='x');
    CHECK(!sv_rpc_singers("{}",NULL,output,sizeof(output))&&output[0]=='x');
    printf("Singer list JSON/session/encoding boundaries: %d failures\n",failures);return failures?1:0;
}
