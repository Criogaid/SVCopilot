#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <stdio.h>
#include <string.h>

static int failures,count=20,scan_error,calls;
static int installed_calls;
static bool enabled=true,on_main;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
void bridge_dispatch_parsed(const char* op,yyjson_val* params,char* out,size_t capacity,const char* id){
    (void)op;(void)params;(void)out;(void)capacity;(void)id;CHECK(false);
}
bool sv_run_on_main_thread(void(*callback)(void*),void* parameter){if(!enabled)return false;CHECK(!on_main);on_main=true;callback(parameter);on_main=false;return true;}
int sv_singers_get_project_count(void){CHECK(on_main);calls++;return count;}
int sv_singers_scan_project(sv_singer_info_t* out,int capacity){
    CHECK(on_main&&capacity==count);calls++;if(scan_error)return scan_error;
    for(int i=0;i<count;i++){memset(out+i,0,sizeof(*out));snprintf(out[i].name,sizeof(out[i].name),"Voice \"%d\" \\ 中文",i);strcpy(out[i].vdbUri,out[i].name);}
    return count;
}
int sv_singers_get_installed_count(void){CHECK(on_main);installed_calls++;return 3;}
int sv_singers_scan_installed(sv_singer_info_t* out,int capacity){
    CHECK(on_main&&capacity==3);installed_calls++;
    for(int i=0;i<3;i++){memset(out+i,0,sizeof(*out));snprintf(out[i].name,sizeof(out[i].name),"Installed %d",i);}
    return 3;
}
static yyjson_doc* request(const char* method,const char* params){
    char input[512],output[32768];snprintf(input,sizeof(input),"{\"jsonrpc\":\"2.0\",\"id\":\"quoted\\\"id\",\"method\":\"%s\",\"params\":%s}",method,params);
    CHECK(sv_rpc_singers(input,method,output,sizeof(output)));yyjson_doc* doc=yyjson_read(output,strlen(output),0);CHECK(doc!=NULL);return doc;
}
static void error(const char* method,const char* params,int code,int sdk){
    yyjson_doc* doc=request(method,params);yyjson_val* root=yyjson_doc_get_root(doc),*e=yyjson_obj_get(root,"error");
    CHECK(yyjson_get_int(yyjson_obj_get(e,"code"))==code&&yyjson_get_int(yyjson_obj_get(e,"sdkCode"))==sdk);yyjson_doc_free(doc);
}
int main(void){
    yyjson_doc* doc=request("sv_list_singers","{}");yyjson_val* root=yyjson_doc_get_root(doc),*result=yyjson_obj_get(root,"result");
    CHECK(yyjson_equals_str(yyjson_obj_get(root,"id"),"quoted\"id"));
    CHECK(yyjson_get_int(yyjson_obj_get(result,"count"))==20&&yyjson_arr_size(yyjson_obj_get(result,"singers"))==20);
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_arr_get(yyjson_obj_get(result,"singers"),19),"name"),"Voice \"19\" \\ 中文"));yyjson_doc_free(doc);
    calls=0;doc=request("sv_list_installed_singers","{}");
    result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    CHECK(yyjson_get_int(yyjson_obj_get(result,"count"))==3&&yyjson_arr_size(yyjson_obj_get(result,"singers"))==3);
    CHECK(!calls&&installed_calls==2);yyjson_doc_free(doc);
    error("sv_list_singers","[]",-32602,SV_ERR_INVALID_ARG);
    count=SV_ERR_UNSUPPORTED;error("sv_list_singers","{}",-32006,SV_ERR_UNSUPPORTED);
    count=20;scan_error=SV_ERR_OUT_OF_RANGE;error("sv_list_singers","{}",-32007,SV_ERR_OUT_OF_RANGE);scan_error=0;
    enabled=false;error("sv_list_singers","{}",-32000,SV_ERR_NOT_READY);enabled=true;
    count=0;doc=request("sv_list_singers","{}");result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");CHECK(!yyjson_get_int(yyjson_obj_get(result,"count")));yyjson_doc_free(doc);
    char tiny[20],old[20];memset(tiny,0xA5,sizeof(tiny));memcpy(old,tiny,sizeof(tiny));
    CHECK(sv_rpc_singers("{}","sv_list_singers",tiny,sizeof(tiny))&&!memcmp(tiny,old,sizeof(tiny)));
    char output[512];CHECK(sv_rpc_singers("{bad","sv_list_singers",output,sizeof(output)));doc=yyjson_read(output,strlen(output),0);CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32700);yyjson_doc_free(doc);
    CHECK(!sv_rpc_singers("{}","other",output,sizeof(output)));
    printf("Project binding JSON: %d failures\n",failures);return failures?1:0;
}
