/* Read-only GUI, build131585. Scalar INT64 queries via maintained closures.
 * Raw mode/default fields use layout constants; result tags checked before
 * reading, real native results released once. No direct evaluation core call.
 * LIVE live-v2/replay-v1(10656):501source-defined positions,2004native
 * scalar values/1002bridge exact,216different cubic/linear, full restoration.
 * That batch covered cubic field2/forcedlinear0 only. Subsequent modes and
 * transient batches add field0/1 and working reads. automation_working_read
 * is enabled only on the private native transient callback's Capture copy;
 * ordinary snapshots continue to reject an unexpected nonempty working tree.
 * See automation-transient-v1/live-v1/replay-v1(4098),16 phases/1792 values. */
static const SvThunkTableEntry* curve_eval_entry(const char* name,int arity) {
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,name))return sv_thunk_arity_is_exact(&sv_thunk_tables[i],arity)?&sv_thunk_tables[i]:NULL;
    return NULL;
}
#include "probe_automation_vectors.h"
static bool curve_evaluation_snapshot(Capture* c,sv_automation_t* curve,yyjson_mut_val* parent) {
    yyjson_val* queries=yyjson_obj_get(c->automation_query,"evaluationQueries");if(!queries&&!yyjson_obj_get(c->automation_query,"vectorQueries"))return true;
    if(queries&&(!yyjson_is_arr(queries)||yyjson_arr_size(queries)>256))return false;
    const SvThunkTableEntry* get=curve_eval_entry("Automation.get",1),*linear=curve_eval_entry("Automation.getLinear",1),*method=curve_eval_entry("Automation.getInterpolationMethod",0);
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(curve,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_AUTOMATION,0);
    int32_t mode=-1;uint32_t type=UINT32_MAX;uint64_t base=0,working=0;
    if(!get||!linear||!method||!typed||!read_host((uintptr_t)typed+SV_AUTO_FIELD_INTERPOLATION,&mode,sizeof(mode))||mode<0||mode>2||!read_host((uintptr_t)typed+SV_AUTO_FIELD_TYPE_ID,&type,sizeof(type))||!read_host((uintptr_t)typed+SV_AUTO_FIELD_BASE_COUNT,&base,sizeof(base))||!read_host((uintptr_t)typed+SV_AUTO_FIELD_WORKING_COUNT,&working,sizeof(working))||(working&&!c->automation_working_read))return false;
    float default_value=0;bool found=false;
    for(int i=0;i<SV_AUTO_DEFINITION_COUNT;i++) {
        uintptr_t record=SV_VA_AUTO_DEFINITION_TABLE+(size_t)i*SV_AUTO_DEFINITION_BYTES;uint32_t key=UINT32_MAX;
        if(!read_host(record,&key,sizeof(key)))return false;
        if(key==type){if(!read_host(record+SV_AUTO_DEFINITION_DEFAULT,&default_value,sizeof(default_value)))return false;found=true;break;}
    }
    if(!found||!isfinite(default_value))return false;
    yyjson_mut_obj_add_int(c->doc,parent,"mode",mode);yyjson_mut_obj_add_uint(c->doc,parent,"typeId",type);yyjson_mut_obj_add_real(c->doc,parent,"definitionDefault",default_value);
    yyjson_mut_obj_add_uint(c->doc,parent,"baseCount",base);yyjson_mut_obj_add_uint(c->doc,parent,"workingCount",working);
    bool created=api_sv_session_env()==NULL;int status=created?api_sv_session_begin():SV_OK;
    if(status==SV_OK)status=api_sv_session_wire();
    g_sessionEnv=api_sv_session_env();SvThunkVar self={0},result={0};if(status==SV_OK)status=sv_thunk_wrap_object(&self,curve);
    if(status==SV_OK)status=sv_thunk_invoke((void*)method->table,&self,NULL,0,&result);
    yyjson_mut_obj_add_int(c->doc,parent,"methodInvokeStatus",status);yyjson_mut_obj_add_uint(c->doc,parent,"methodTag",result.tag);
    const char* names[]={"linear","cosine","cubic"};size_t size=strlen(names[mode])+1;
    if(status==SV_OK) {
        if(result.tag!=SV_THUNK_TAG_STRING||!sv_memory_readable((void*)result.value,size)||memcmp((void*)result.value,names[mode],size))status=SV_ERR_INTERNAL;
        else text(c->doc,parent,"interpolationMethod",(const char*)result.value);
    }
    int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,parent,"methodReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    yyjson_mut_val* records=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,parent,"evaluations",records);yyjson_mut_obj_add_uint(c->doc,parent,"evaluationGui",GetCurrentThreadId());
    size_t i,max;yyjson_val* q;
    yyjson_arr_foreach(queries,i,max,q) {
        if(status!=SV_OK)break;
        if(!yyjson_is_int(q)){status=SV_ERR_INVALID_ARG;break;}
        int64_t blick=yyjson_get_sint(q);SvThunkVar arg={SV_THUNK_TAG_INT64,(uint64_t)blick};yyjson_mut_val* row=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(records,row);yyjson_mut_obj_add_sint(c->doc,row,"blick",blick);
        for(int m=0;status==SV_OK&&m<2;m++) {
            const SvThunkTableEntry* entry=m?linear:get;SvThunkVar value={0};yyjson_mut_val* item=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,row,m?"linear":"get",item);
            status=sv_thunk_invoke((void*)entry->table,&self,&arg,1,&value);yyjson_mut_obj_add_int(c->doc,item,"invokeStatus",status);yyjson_mut_obj_add_uint(c->doc,item,"tag",value.tag);
            if(status==SV_OK) {
                if(value.tag!=SV_THUNK_TAG_DOUBLE)status=SV_ERR_INTERNAL;
                else {double actual=sv_thunk_double_value(&value);if(!isfinite(actual))status=SV_ERR_INTERNAL;else yyjson_mut_obj_add_real(c->doc,item,"value",actual);}
            }
            cleanup=sv_thunk_native_release(&value);yyjson_mut_obj_add_int(c->doc,item,"releaseStatus",cleanup);if(status==SV_OK)status=cleanup;
        }
    }
    if(status==SV_OK)status=curve_vector_reads(c,&self,parent);
    if(status==SV_OK)status=curve_vector_lua(c,parent);
    if(created){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;g_sessionEnv=NULL;}
    yyjson_mut_obj_add_int(c->doc,parent,"evaluationStatus",status);return status==SV_OK;
}
