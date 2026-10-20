/* Project-binding list wire contract, shared by live and mock dispatchers. */
#include "sv_bridge_json.h"
#include "sv_sdk.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { sv_singer_info_t* items;int count;sv_error_t status,cleanup;bool installed; } SingersCall;
static void singers_main(void* parameter) {
    SingersCall* call=parameter;
    /* Project count/scan can lazily activate a session through root reads.
     * Installed inventory normally does not; close only an actually active
     * session that was not present before either query. */
    const bool own_session=!sv_session_is_active();
    int count=call->installed?sv_singers_get_installed_count():sv_singers_get_project_count();
    if(count<0){call->status=(sv_error_t)count;goto finish;}
    if(!count){call->status=SV_OK;goto finish;}
    if((size_t)count>SIZE_MAX/sizeof(*call->items)){call->status=SV_ERR_OUT_OF_RANGE;goto finish;}
    call->items=malloc((size_t)count*sizeof(*call->items));
    if(!call->items){call->status=SV_ERR_INTERNAL;goto finish;}
    int result=call->installed?sv_singers_scan_installed(call->items,count):sv_singers_scan_project(call->items,count);
    if(result<0){call->status=(sv_error_t)result;goto finish;}
    if(result>count){call->status=SV_ERR_INTERNAL;goto finish;}
    call->count=result;call->status=SV_OK;
finish:
    if(own_session&&sv_session_is_active()) {
        call->cleanup=sv_session_finish();
        if(call->status==SV_OK)call->status=call->cleanup;
    }
}

bool sv_rpc_singers(const char* request,const char* method,char* out,size_t capacity) {
    if(!method||(strcmp(method,"sv_list_singers")&&strcmp(method,"sv_list_installed_singers")))return false;
    if(!request||!out||capacity<64){if(out&&capacity)out[0]=0;return true;}
    SvRpcEnvelope envelope;
    if(!sv_rpc_request_begin(&envelope,request,out,capacity)) {
        sv_rpc_response_end(&envelope,out,capacity);return true;
    }
    const char* id=envelope.encoded_id?envelope.encoded_id:"null";
    bool installed=!strcmp(method,"sv_list_installed_singers");
    int code=0;const char* message=installed?"installed voice inventory query failed":"project binding query failed";
    SingersCall call={.status=SV_ERR_NOT_READY,.installed=installed};
    if(strcmp(envelope.method,method)) {
        code=-32600;message="invalid request method";call.status=SV_ERR_INVALID_ARG;
    }
    else {
        if(!sv_run_on_main_thread(singers_main,&call))call.status=SV_ERR_NOT_READY;
        if(call.status!=SV_OK)code=call.status==SV_ERR_UNSUPPORTED?-32006:call.status==SV_ERR_OUT_OF_RANGE?-32007:-32000;
    }
    yyjson_mut_doc* output=yyjson_mut_doc_new(NULL);
    size_t written=BRIDGE_ENCODING_ERROR;
    if(output) {
        yyjson_mut_val* response=yyjson_mut_obj(output),*payload=yyjson_mut_obj(output);
        bool ok=response&&payload&&yyjson_mut_obj_add_str(output,response,"jsonrpc","2.0")&&
            yyjson_mut_obj_add_val(output,response,"id",yyjson_mut_raw(output,id));
        if(code) {
            ok=ok&&yyjson_mut_obj_add_int(output,payload,"code",code)&&yyjson_mut_obj_add_str(output,payload,"message",message)&&
                yyjson_mut_obj_add_int(output,payload,"sdkCode",call.status)&&
                yyjson_mut_obj_add_int(output,payload,"cleanupCode",call.cleanup)&&yyjson_mut_obj_add_val(output,response,"error",payload);
        } else {
            yyjson_mut_val* list=yyjson_mut_arr(output);
            ok=ok&&list&&yyjson_mut_obj_add_int(output,payload,"count",call.count)&&yyjson_mut_obj_add_val(output,payload,"singers",list);
            for(int i=0;i<call.count&&ok;i++) {
                const sv_singer_info_t* singer=&call.items[i];yyjson_mut_val* row=yyjson_mut_obj(output);
                ok=row&&yyjson_mut_arr_add_val(list,row)&&yyjson_mut_obj_add_strcpy(output,row,"name",singer->name)&&
                    yyjson_mut_obj_add_strcpy(output,row,"vendor",singer->vendor)&&yyjson_mut_obj_add_strcpy(output,row,"version",singer->version)&&
                    yyjson_mut_obj_add_strcpy(output,row,"lang",singer->language)&&yyjson_mut_obj_add_strcpy(output,row,"pitchRange",singer->pitchRange)&&
                    yyjson_mut_obj_add_strcpy(output,row,"vdbUri",singer->vdbUri);
            }
            ok=ok&&yyjson_mut_obj_add_val(output,response,"result",payload);
        }
        if(ok)written=bridge_write_json(out,capacity,response);
        yyjson_mut_doc_free(output);
    }
    if(written==BRIDGE_OVERFLOW)bridge_err(out,capacity,id,-32006,"resultTooLarge");
    else if(written==BRIDGE_ENCODING_ERROR)bridge_err(out,capacity,id,-32603,"singer list encoding failed");
    free(call.items);
    sv_rpc_response_end(&envelope,out,capacity);return true;
}
