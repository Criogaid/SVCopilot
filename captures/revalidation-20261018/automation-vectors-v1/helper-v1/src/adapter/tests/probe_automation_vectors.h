/* build131585 automation-vectors-v1/static-v1: borrowed real-layout ARRAY
 * with trivial INT64 children. Host733020 copies each child through tag60;
 * integer cleanup is a ret. Never release/copy borrowed outer as an owner. */
#include <stdarg.h>
static int curve_vector_reads(Capture* c,const SvThunkVar* self,yyjson_mut_val* parent) {
    yyjson_val* batches=yyjson_obj_get(c->automation_query,"vectorQueries");if(!batches)return SV_OK;
    if(!yyjson_is_arr(batches)||yyjson_arr_size(batches)>8)return SV_ERR_INVALID_ARG;
    yyjson_mut_val* records=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,parent,"vectors",records);
    size_t bi,nb;yyjson_val* batch;
    yyjson_arr_foreach(batches,bi,nb,batch) {
        yyjson_val* positions=yyjson_obj_get(batch,"positions");size_t count=yyjson_arr_size(positions);
        if(!yyjson_is_arr(positions)||count>513)return SV_ERR_INVALID_ARG;
        SvThunkVar elements[513]={0},original[513]={0};
        for(size_t i=0;i<count;i++){yyjson_val* v=yyjson_arr_get(positions,i);if(!yyjson_is_int(v))return SV_ERR_INVALID_ARG;elements[i]=(SvThunkVar){SV_THUNK_TAG_INT64,(uint64_t)yyjson_get_sint(v)};}
        memcpy(original,elements,sizeof(elements));SvThunkBorrowedArray input={SV_VA_VAR_ARRAY_VTABLE,0,0,count?(uintptr_t)elements:0,(int32_t)count,(int32_t)count},before=input;
        SvThunkVar argument={SV_THUNK_TAG_ARRAY,(uintptr_t)&input};void* access=((SvHostVarArrayAccessFn)*(uintptr_t*)(argument.tag+SV_VAR_TAG_TO_ARRAY_OFFSET))(&argument.value);
        if(access!=&input.elements)return SV_ERR_INTERNAL;
        yyjson_mut_val* record=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(records,record);yyjson_mut_obj_add_uint(c->doc,record,"batch",bi);yyjson_mut_obj_add_uint(c->doc,record,"count",count);yyjson_mut_obj_add_bool(c->doc,record,"arrayAdmission",true);
        for(int m=0;m<2;m++) {
            const SvThunkTableEntry* entry=curve_eval_entry(m?"Automation.getLinear":"Automation.get",1);if(!entry)return SV_ERR_UNSUPPORTED;
            SvThunkVar result={0};yyjson_mut_val* item=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,record,m?"linear":"get",item);
            int status=sv_thunk_invoke((void*)entry->table,self,&argument,1,&result);yyjson_mut_obj_add_int(c->doc,item,"invokeStatus",status);yyjson_mut_obj_add_uint(c->doc,item,"tag",result.tag);
            if(status==SV_OK) {
                if(result.tag!=SV_THUNK_TAG_ARRAY||result.value==(uintptr_t)&input||!sv_memory_readable((void*)result.value,sizeof(SvThunkBorrowedArray)))status=SV_ERR_INTERNAL;
                else {
                    const SvThunkBorrowedArray* output=(const SvThunkBorrowedArray*)result.value;
                    if(output->count!=(int32_t)count||(count&&(!sv_memory_readable((void*)output->elements,count*sizeof(SvThunkVar))||output->elements==(uintptr_t)elements)))status=SV_ERR_INTERNAL;
                    else {
                        yyjson_mut_val* values=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,item,"values",values);yyjson_mut_obj_add_bool(c->doc,item,"outputDistinct",true);
                        for(size_t i=0;i<count;i++){const SvThunkVar* v=(const SvThunkVar*)output->elements+i;if(v->tag!=SV_THUNK_TAG_DOUBLE){status=SV_ERR_INTERNAL;break;}double x=sv_thunk_double_value(v);if(!isfinite(x)){status=SV_ERR_INTERNAL;break;}yyjson_mut_arr_add_real(c->doc,values,x);}
                    }
                }
            }
            int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,item,"releaseStatus",cleanup);if(status==SV_OK)status=cleanup;
            bool stable=!memcmp(&input,&before,sizeof(input))&&!memcmp(elements,original,sizeof(elements));yyjson_mut_obj_add_bool(c->doc,item,"inputStable",stable);if(!stable&&status==SV_OK)status=SV_ERR_INTERNAL;
            yyjson_mut_obj_add_int(c->doc,item,"status",status);if(status!=SV_OK)return status;
        }
    }
    return SV_OK;
}
static bool curve_vector_append(char* source,size_t* used,const char* format,...) {
    va_list args;va_start(args,format);int n=vsnprintf(source+*used,65536-*used,format,args);va_end(args);
    if(n<0||(size_t)n>=65536-*used)return false;
    *used+=(size_t)n;return true;
}
static int curve_vector_lua(Capture* c,yyjson_mut_val* parent) {
    yyjson_val* batches=yyjson_obj_get(c->automation_query,"vectorQueries");if(!batches)return SV_OK;
    const char* prefix=yyjson_get_str(yyjson_obj_get(c->automation_query,"luaOutputPrefix"));const char* safe="E:/Github/SV2/captures/revalidation-20261018/automation-vectors-v1/";
    const char* uuid=yyjson_get_str(yyjson_obj_get(c->automation_query,"uuid")),*kind=yyjson_get_str(yyjson_obj_get(c->automation_query,"type"));
    if(!prefix||strncmp(prefix,safe,strlen(safe))||strstr(prefix,"..")||strlen(prefix)>1024||!uuid||strlen(uuid)!=36||!kind)return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)prefix;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')return SV_ERR_INVALID_ARG;
    for(const char* p=uuid;*p;p++)if(!((*p>='0'&&*p<='9')||(*p>='a'&&*p<='f')||*p=='-'))return SV_ERR_INVALID_ARG;
    for(const char* p=kind;*p;p++)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')))return SV_ERR_INVALID_ARG;
    static unsigned sequence=0;char path[1152];snprintf(path,sizeof(path),"%s-%u.tsv",prefix,sequence++);
    char* source=malloc(65536);if(!source)return SV_ERR_OUT_OF_MEMORY;size_t used=0;bool ok=curve_vector_append(source,&used,"local batches={");
    size_t bi,nb;yyjson_val* batch;
    yyjson_arr_foreach(batches,bi,nb,batch) {
        yyjson_val* positions=yyjson_obj_get(batch,"positions");ok=ok&&curve_vector_append(source,&used,"{");
        for(size_t i=0;ok&&i<yyjson_arr_size(positions);i++)ok=curve_vector_append(source,&used,"%s%lld",i?",":"",(long long)yyjson_get_sint(yyjson_arr_get(positions,i)));
        ok=ok&&curve_vector_append(source,&used,"},");
    }
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"ref"));
    ok=ok&&curve_vector_append(source,&used,"}\nlocal f=assert(io.open([[%s]],'wb'))\nlocal g=SV:getProject():getTrack(%d):getGroupReference(%d):getTarget()\nassert(g:getUUID()==[[%s]])\nlocal a=g:getParameter([[%s]])\n",path,ti+1,ri+1,uuid,kind);
    ok=ok&&curve_vector_append(source,&used,"local ok,e=pcall(function() for b,x in ipairs(batches) do for _,m in ipairs({'get','getLinear'}) do local y;if m=='get' then y=a:get(x) else y=a:getLinear(x) end;assert(type(y)=='table' and #y==#x);f:write('V\\t',b,'\\t',m,'\\t',#y,'\\n');for i,v in ipairs(y) do f:write(string.format('N\\t%%d\\t%%s\\t%%d\\t%%.0f\\t%%.17g\\n',b,m,i,x[i],v)) end end end end)\nassert(f:close());assert(ok,tostring(e))\n");
    if(!ok){free(source);return SV_ERR_INVALID_ARG;}
    text(c->doc,parent,"vectorLuaSource",source);text(c->doc,parent,"vectorLuaOutput",path);int status=api_sv_session_eval(source);free(source);g_sessionEnv=api_sv_session_env();yyjson_mut_obj_add_int(c->doc,parent,"vectorLuaStatus",status);return status;
}
