/* Project-binding list wire contract, shared by live and mock dispatchers. */
#include "sv_bridge_json.h"
#include "sv_sdk.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { sv_singer_info_t* items;int count;sv_error_t status;bool installed; } SingersCall;
static void singers_main(void* parameter) {
    SingersCall* call=parameter;
    int count=call->installed?sv_singers_get_installed_count():sv_singers_get_project_count();
    if(count<0){call->status=(sv_error_t)count;return;}
    if(!count){call->status=SV_OK;return;}
    if((size_t)count>SIZE_MAX/sizeof(*call->items)){call->status=SV_ERR_OUT_OF_RANGE;return;}
    call->items=malloc((size_t)count*sizeof(*call->items));
    if(!call->items){call->status=SV_ERR_INTERNAL;return;}
    int result=call->installed?sv_singers_scan_installed(call->items,count):sv_singers_scan_project(call->items,count);
    if(result<0){call->status=(sv_error_t)result;return;}
    if(result>count){call->status=SV_ERR_INTERNAL;return;}
    call->count=result;call->status=SV_OK;
}

bool sv_rpc_singers(const char* request,const char* method,char* out,size_t capacity) {
    if(strcmp(method,"sv_list_singers")&&strcmp(method,"sv_list_installed_singers"))return false;
    const char fallback[]="{\"jsonrpc\":\"2.0\",\"id\":null,\"error\":{\"code\":-32603}}";
    if(capacity<sizeof(fallback))return true;
    memcpy(out,fallback,sizeof(fallback));
    yyjson_doc* input=yyjson_read(request,strlen(request),0);
    yyjson_val* root=yyjson_doc_get_root(input),*id=yyjson_obj_get(root,"id"),*params=yyjson_obj_get(root,"params");
    bool valid_id=!id||yyjson_is_str(id)||yyjson_is_num(id)||yyjson_is_null(id);
    bool installed=!strcmp(method,"sv_list_installed_singers");
    int code=0;const char* message=installed?"installed voice inventory query failed":"project binding query failed";
    SingersCall call={.status=SV_ERR_NOT_READY,.installed=installed};
    if(!input){code=-32700;message="invalid JSON";}
    else if(!yyjson_is_obj(root)||!valid_id||!yyjson_equals_str(yyjson_obj_get(root,"method"),method)) {
        code=-32600;message="invalid request method or id";
    } else if(params&&!yyjson_is_obj(params)) {code=-32602;message="params must be an object";call.status=SV_ERR_INVALID_ARG;}
    else {
        if(!sv_run_on_main_thread(singers_main,&call))call.status=SV_ERR_NOT_READY;
        if(call.status!=SV_OK)code=call.status==SV_ERR_UNSUPPORTED?-32006:call.status==SV_ERR_OUT_OF_RANGE?-32007:-32000;
    }
    yyjson_mut_doc* output=yyjson_mut_doc_new(NULL);
    if(output) {
        yyjson_mut_val* response=yyjson_mut_obj(output),*payload=yyjson_mut_obj(output);
        bool ok=yyjson_mut_obj_add_str(output,response,"jsonrpc","2.0")&&
            yyjson_mut_obj_add_val(output,response,"id",id&&valid_id?yyjson_val_mut_copy(output,id):yyjson_mut_null(output));
        if(code) {
            ok=ok&&yyjson_mut_obj_add_int(output,payload,"code",code)&&yyjson_mut_obj_add_str(output,payload,"message",message)&&
                yyjson_mut_obj_add_int(output,payload,"sdkCode",call.status)&&yyjson_mut_obj_add_val(output,response,"error",payload);
        } else {
            yyjson_mut_val* list=yyjson_mut_arr(output);
            ok=ok&&yyjson_mut_obj_add_int(output,payload,"count",call.count)&&yyjson_mut_obj_add_val(output,payload,"singers",list);
            for(int i=0;i<call.count&&ok;i++) {
                const sv_singer_info_t* singer=&call.items[i];yyjson_mut_val* row=yyjson_mut_obj(output);
                ok=yyjson_mut_arr_add_val(list,row)&&yyjson_mut_obj_add_strcpy(output,row,"name",singer->name)&&
                    yyjson_mut_obj_add_strcpy(output,row,"vendor",singer->vendor)&&yyjson_mut_obj_add_strcpy(output,row,"version",singer->version)&&
                    yyjson_mut_obj_add_strcpy(output,row,"lang",singer->language)&&yyjson_mut_obj_add_strcpy(output,row,"pitchRange",singer->pitchRange)&&
                    yyjson_mut_obj_add_strcpy(output,row,"vdbUri",singer->vdbUri);
            }
            ok=ok&&yyjson_mut_obj_add_val(output,response,"result",payload);
        }
        if(ok)bridge_write_json(out,capacity,response);
        yyjson_mut_doc_free(output);
    }
    free(call.items);yyjson_doc_free(input);return true;
}
