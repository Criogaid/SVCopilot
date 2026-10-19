/* STATIC build131585 automation-transient-v1/static-replay-v1. Native
 * stage/shift/commit only; all model changes run in one GUI callback.
 * Borrowed key storage stays alive through synchronous stage. */
_Static_assert(sizeof(SvHostBlickKeyArray)==2*sizeof(uintptr_t),"key header ABI");
_Static_assert(offsetof(SvHostBlickKeyArray,count)==sizeof(uintptr_t)+sizeof(int32_t),"key count ABI");
static bool transient_tree(Capture* c,uintptr_t curve,size_t offset,yyjson_mut_val* out,const char* key) {
    SvHostAutomationTree h;uintptr_t stack[1024],seen[1024],node=0;size_t sp=0,count=0;uint8_t nil=0;
    if(!read_host(curve+offset,&h,sizeof(h))||!h.head||h.count>1024||!read_host(h.head+SV_AUTO_NODE_NIL,&nil,1)||nil!=1||!read_host(h.head+SV_AUTO_NODE_PARENT,&node,sizeof(node)))return false;
    yyjson_mut_val* points=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,out,key,points);
    while(node!=h.head||sp) {
        while(node!=h.head) {
            if(!node||sp>=1024||!read_host(node+SV_AUTO_NODE_NIL,&nil,1)||nil)return false;
            stack[sp++]=node;if(!read_host(node+SV_AUTO_NODE_LEFT,&node,sizeof(node)))return false;
        }
        node=stack[--sp];if(count>=h.count)return false;
        for(size_t i=0;i<count;i++)if(seen[i]==node)return false;
        seen[count++]=node;int64_t blick=0;float value=0;
        if(!read_host(node+SV_AUTO_NODE_BLICK,&blick,sizeof(blick))||!read_host(node+SV_AUTO_NODE_VALUE,&value,sizeof(value))||!isfinite(value))return false;
        yyjson_mut_val* pair=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_sint(c->doc,pair,blick);yyjson_mut_arr_add_real(c->doc,pair,value);yyjson_mut_arr_add_val(points,pair);
        if(!read_host(node+SV_AUTO_NODE_RIGHT,&node,sizeof(node)))return false;
    }
    return count==h.count;
}
static bool transient_phase(Capture* c,uintptr_t curve,yyjson_mut_val* phases,const char* name) {
    yyjson_mut_val* phase=yyjson_mut_obj(c->doc),*trees=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(phases,phase);text(c->doc,phase,"phase",name);
    yyjson_mut_obj_add_uint(c->doc,phase,"gui",GetCurrentThreadId());yyjson_mut_obj_add_val(c->doc,phase,"trees",trees);
    return transient_tree(c,curve,SV_AUTO_FIELD_BASE_TREE,trees,"base")&&transient_tree(c,curve,SV_AUTO_FIELD_OVERLAY_TREE,trees,"selected")&&
        transient_tree(c,curve,SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE,trees,"original")&&transient_tree(c,curve,SV_AUTO_FIELD_WORKING_TREE,trees,"working")&&curve_snapshot(c,phase)&&history_read(c,phase);
}
typedef struct { Capture capture; yyjson_mut_val* out; int status; } TransientCall;
static void automation_transient_main(void* parameter) {
    TransientCall* call=parameter;Capture* c=&call->capture;yyjson_mut_val* out=call->out;call->status=SV_ERR_NOT_READY;
    yyjson_val* keys=yyjson_obj_get(c->automation_query,"selectedKeys"),*shifts=yyjson_obj_get(c->automation_query,"shifts");size_t nk=yyjson_arr_size(keys);
    if(!yyjson_is_arr(keys)||(nk!=2&&nk!=4)||!yyjson_is_arr(shifts)||yyjson_arr_size(shifts)!=2)return;
    int64_t data[4]={0},original[4]={0},dt[2]={0};float dv[2]={0};
    for(size_t i=0;i<nk;i++){yyjson_val* v=yyjson_arr_get(keys,i);if(!yyjson_is_int(v))return;data[i]=yyjson_get_sint(v);if(i&&data[i]<=data[i-1])return;}
    for(int i=0;i<2;i++) {
        yyjson_val* s=yyjson_arr_get(shifts,i),*t=yyjson_obj_get(s,"time"),*v=yyjson_obj_get(s,"value");
        if(!yyjson_is_int(t)||!yyjson_is_num(v))return;
        dt[i]=yyjson_get_sint(t);dv[i]=(float)yyjson_get_num(v);if(dt[i]<0||dt[i]>1024||!isfinite(dv[i])||fabsf(dv[i])>0.5f)return;
    }
    memcpy(original,data,sizeof(data));SvHostBlickKeyArray header={data,(int32_t)nk,(int32_t)nk},saved=header;
    CurveHandle handle={.project=c->project,.query=c->automation_query};curve_open_main(&handle);int status=handle.status;
    bool owned=!api_sv_session_is_active(),staged=false,applied=false;yyjson_mut_val* phases=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,out,"phases",phases);
    if(status==SV_OK&&owned)status=api_sv_session_begin();
    if(status==SV_OK)status=api_sv_session_wire();
    g_sessionEnv=api_sv_session_env();uintptr_t curve=(uintptr_t)handle.curve;
    if(status==SV_OK) {
        SvHostAutomationTree base,selected,old,working;
        if(!read_host(curve+SV_AUTO_FIELD_BASE_TREE,&base,sizeof(base))||!read_host(curve+SV_AUTO_FIELD_OVERLAY_TREE,&selected,sizeof(selected))||
           !read_host(curve+SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE,&old,sizeof(old))||!read_host(curve+SV_AUTO_FIELD_WORKING_TREE,&working,sizeof(working))||base.count!=4||selected.count||old.count||working.count)status=SV_ERR_NOT_READY;
        for(size_t i=0;status==SV_OK&&i<nk;i++) {
            bool found=false;for(int j=0;j<4;j++){sv_auto_point_t p;if(api_sv_automation_get_point(handle.curve,j,&p)!=SV_OK){status=SV_ERR_INTERNAL;break;}if(p.blick==data[i])found=true;}
            if(!found)status=SV_ERR_INVALID_ARG;
        }
    }
    c->automation_working_read=true;
    if(status==SV_OK&&!transient_phase(c,curve,phases,"before"))status=SV_ERR_INTERNAL;
    if(status==SV_OK)status=api_sv_project_new_undo_record(c->project);
    if(status==SV_OK) {
        ((SvHostAutomationStageFn)SV_VA_AUTO_STAGE_SELECTED)((void*)curve,&header);staged=true;
        if(!transient_phase(c,curve,phases,"staged"))status=SV_ERR_INTERNAL;
    }
    for(int i=0;status==SV_OK&&i<2;i++) {
        ((SvHostAutomationShiftFn)SV_VA_AUTO_SHIFT_SELECTED)((void*)curve,dt[i],dv[i]);
        if(!transient_phase(c,curve,phases,i?"shifted2":"shifted1"))status=SV_ERR_INTERNAL;
    }
    if(staged) {
        ((SvHostAutomationCommitFn)SV_VA_AUTO_COMMIT_SELECTED)((void*)curve);staged=false;applied=true;
        if(status==SV_OK&&!transient_phase(c,curve,phases,"committed"))status=SV_ERR_INTERNAL;
    }
    if(applied) {
        bool ok=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(c->doc,out,"undo1",ok);if(ok)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;
        if(status==SV_OK&&!transient_phase(c,curve,phases,"undo"))status=SV_ERR_INTERNAL;
    }
    if(status==SV_OK) {
        bool ok=api_sv_project_redo(c->project);yyjson_mut_obj_add_bool(c->doc,out,"redo",ok);if(ok)applied=true;else status=SV_ERR_INTERNAL;
        if(status==SV_OK&&!transient_phase(c,curve,phases,"redo"))status=SV_ERR_INTERNAL;
    }
    if(applied) {
        bool ok=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(c->doc,out,"undo2",ok);if(ok)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;
        if(status==SV_OK&&!transient_phase(c,curve,phases,"restored"))status=SV_ERR_INTERNAL;
    }
    yyjson_mut_obj_add_bool(c->doc,out,"appliedAfterCleanup",applied);
    yyjson_mut_obj_add_bool(c->doc,out,"borrowedKeysStable",!memcmp(data,original,sizeof(data))&&!memcmp(&header,&saved,sizeof(header)));
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}
    curve_close_main(&handle);if(status==SV_OK)status=handle.status;call->status=status;
}
static int automation_transient(Capture* before,yyjson_mut_val* root) {
    TransientCall call={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"transient",call.out);
    return api_sv_run_on_main_thread(automation_transient_main,&call)?call.status:SV_ERR_NOT_READY;
}
