/* build131585 automation-clone-v1/static-v2/static-replay-v2(77).
 * Actual zero-arg closure returns an owned detached Automation wrapper.
 * Hold both clone generations until all reads finish, release in reverse.
 * Never call owning cleanup on synthetic self or inspect released models. */
static bool clone_curve_state(Capture* c,sv_automation_t* curve,yyjson_mut_val* out) {
    uintptr_t raw=(uintptr_t)curve,vt=0,provider=0;int32_t mode=-1;uint32_t type=UINT32_MAX;
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(curve,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_AUTOMATION,0);
    if(typed!=curve||!read_host(raw,&vt,sizeof(vt))||!read_host(raw+SV_NESTED_FIELD_INDEX_PROVIDER,&provider,sizeof(provider))||!read_host(raw+SV_AUTO_FIELD_INTERPOLATION,&mode,sizeof(mode))||!read_host(raw+SV_AUTO_FIELD_TYPE_ID,&type,sizeof(type)))return false;
    yyjson_mut_obj_add_uint(c->doc,out,"raw",raw);yyjson_mut_obj_add_uint(c->doc,out,"typed",(uintptr_t)typed);yyjson_mut_obj_add_uint(c->doc,out,"vtable",vt);yyjson_mut_obj_add_uint(c->doc,out,"provider",provider);yyjson_mut_obj_add_int(c->doc,out,"canonicalMode",mode);yyjson_mut_obj_add_uint(c->doc,out,"canonicalTypeId",type);text(c->doc,out,"type",api_sv_automation_get_type(curve));
    yyjson_mut_val* trees=yyjson_mut_obj(c->doc),*heads=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,out,"trees",trees);yyjson_mut_obj_add_val(c->doc,out,"headers",heads);
    const size_t offsets[]={SV_AUTO_FIELD_BASE_TREE,SV_AUTO_FIELD_OVERLAY_TREE,SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE,SV_AUTO_FIELD_WORKING_TREE};const char* names[]={"base","selected","original","working"};
    for(int i=0;i<4;i++){SvHostAutomationTree h;uintptr_t root=0;if(!read_host(raw+offsets[i],&h,sizeof(h))||!read_host(h.head+SV_AUTO_NODE_PARENT,&root,sizeof(root))||!transient_tree(c,raw,offsets[i],trees,names[i]))return false;yyjson_mut_val* item=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(heads,item);yyjson_mut_obj_add_uint(c->doc,item,"head",h.head);yyjson_mut_obj_add_uint(c->doc,item,"root",root);yyjson_mut_obj_add_uint(c->doc,item,"count",h.count);}
    int count=api_sv_automation_get_points_count(curve);if(count<0||count>1024)return false;yyjson_mut_val* points=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,out,"sdkPoints",points);
    for(int i=0;i<count;i++){sv_auto_point_t value;if(api_sv_automation_get_point(curve,i,&value)!=SV_OK)return false;yyjson_mut_val* pair=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_val(points,pair);yyjson_mut_arr_add_sint(c->doc,pair,value.blick);yyjson_mut_arr_add_real(c->doc,pair,value.value);}
    const SvThunkTableEntry* entry=curve_eval_entry("Automation.getAllPoints",0);SvThunkVar self={0},result={0};int status=entry?sv_thunk_wrap_object(&self,curve):SV_ERR_UNSUPPORTED;
    if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&result);
    yyjson_mut_val* official=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,out,"official",official);yyjson_mut_obj_add_int(c->doc,official,"invokeStatus",status);yyjson_mut_obj_add_uint(c->doc,official,"tag",result.tag);if(status==SV_OK)status=curve_range_pairs(c,&result,official);yyjson_mut_obj_add_int(c->doc,official,"decodeStatus",status);int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,official,"releaseStatus",cleanup);
    return status==SV_OK&&cleanup==SV_OK&&curve_evaluation_snapshot(c,curve,out);
}
#include "probe_automation_clone_crud.h"
static bool curve_clone_snapshot(Capture* c,sv_automation_t* source,yyjson_mut_val* parent) {
    yyjson_val* request=yyjson_obj_get(c->automation_query,"cloneRead");if(!request)return true;if(!yyjson_is_bool(request)||!yyjson_get_bool(request))return false;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* out=yyjson_mut_obj(d),*before=yyjson_mut_obj(d),*after=yyjson_mut_obj(d),*copies=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,parent,"clone",out);yyjson_mut_obj_add_val(d,out,"sourceBefore",before);yyjson_mut_obj_add_val(d,out,"sourceAfter",after);yyjson_mut_obj_add_val(d,out,"copies",copies);yyjson_mut_obj_add_uint(d,out,"gui",GetCurrentThreadId());
    bool owned=!api_sv_session_is_active();int status=owned?api_sv_session_begin():SV_OK;SvThunkVar owner[2]={{0},{0}},self={0};yyjson_mut_val* records[2]={NULL,NULL};
    if(status==SV_OK)status=api_sv_session_wire();
    g_sessionEnv=api_sv_session_env();
    if(status==SV_OK&&!clone_curve_state(c,source,before))status=SV_ERR_INTERNAL;
    const SvThunkTableEntry* entry=curve_eval_entry("Automation.clone",0);if(status==SV_OK)status=entry?sv_thunk_wrap_object(&self,source):SV_ERR_UNSUPPORTED;
    for(int i=0;status==SV_OK&&i<2;i++) {
        yyjson_mut_val* row=yyjson_mut_obj(d);records[i]=row;yyjson_mut_arr_add_val(copies,row);yyjson_mut_obj_add_int(d,row,"generation",i+1);yyjson_mut_obj_add_uint(d,row,"table",entry->table);yyjson_mut_obj_add_uint(d,row,"gui",GetCurrentThreadId());
        status=sv_thunk_invoke((void*)entry->table,i?&owner[0]:&self,NULL,0,&owner[i]);yyjson_mut_obj_add_int(d,row,"invokeStatus",status);yyjson_mut_obj_add_uint(d,row,"tag",owner[i].tag);yyjson_mut_obj_add_uint(d,row,"wrapper",owner[i].value);
        sv_automation_t* clone=status==SV_OK&&owner[i].tag==SV_THUNK_TAG_OBJECT?sv_thunk_probe_wrapper((void*)owner[i].value):NULL;
        if(status==SV_OK&&(!clone||clone==source||!clone_curve_state(c,clone,row)))status=SV_ERR_INTERNAL;
    }
    if(status==SV_OK)status=clone_crud(c,source,owner,out);
    for(int i=1;i>=0;i--){int cleanup=sv_thunk_native_release(&owner[i]);if(records[i]){yyjson_mut_obj_add_int(d,records[i],"releaseStatus",cleanup);yyjson_mut_obj_add_uint(d,records[i],"releasedTag",owner[i].tag);yyjson_mut_obj_add_uint(d,records[i],"releasedValue",owner[i].value);}if(status==SV_OK)status=cleanup;}
    if(status==SV_OK&&!clone_curve_state(c,source,after))status=SV_ERR_INTERNAL;
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}yyjson_mut_obj_add_int(d,out,"status",status);return status==SV_OK;
}
