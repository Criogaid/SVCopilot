/* Scoped native factory/add/remove diagnostic. No model writes, hooks or
 * borrowed-input releases. Runtime ABIs/ownership in sv_layout.h; direct
 * native calls use verified closures, including argc1 for SV.create. */
typedef struct { Capture* cap;yyjson_val* query;yyjson_mut_val* out;int status;DWORD gui; } PcWrite;
static const SvThunkTableEntry* pc_method(const char* name) {
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(name,sv_thunk_tables[i].name))return &sv_thunk_tables[i];
    return NULL;
}
static int pc_invoke(const char* name,const SvThunkVar* self,const SvThunkVar* args,int argc,SvThunkVar* result) {
    const SvThunkTableEntry* e=pc_method(name);
    return sv_thunk_arity_known_accepts(e,argc)?sv_thunk_invoke((void*)e->table,self,args,argc,result):SV_ERR_UNSUPPORTED;
}
static int pc_scalar(PcWrite* c,void* model,const char* name,yyjson_mut_val* out,const char* key,uintptr_t tag) {
    SvThunkVar self={0},result={0};int status=sv_thunk_wrap_object(&self,model);
    if(status==SV_OK)status=pc_invoke(name,&self,NULL,0,&result);
    if(status==SV_OK&&result.tag!=tag)status=SV_ERR_INTERNAL;
    if(status==SV_OK) {
        if(tag==SV_THUNK_TAG_DOUBLE)yyjson_mut_obj_add_real(c->cap->doc,out,key,sv_thunk_double_value(&result));
        else yyjson_mut_obj_add_sint(c->cap->doc,out,key,(int64_t)result.value);
    }
    int cleanup=sv_thunk_native_release(&result);return status==SV_OK?cleanup:status;
}
static int pc_record(PcWrite* c,void* model,const char* type,yyjson_mut_val* parent,const char* key) {
    SvHostDynamicCastFn cast=(SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    void* point=cast(model,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_POINT,0);
    void* curve=cast(model,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_CURVE,0);
    if((point!=NULL)==(curve!=NULL)||strcmp(type,curve?"PitchControlCurve":"PitchControlPoint"))return SV_ERR_INVALID_ARG;
    uintptr_t object=(uintptr_t)(point?point:curve),provider=0,clone=0;int64_t pos=0;float pitch=0;uint64_t id=0;uint8_t transient=0;
    if(!read_host(object+SV_PITCH_CONTROL_FIELD_POSITION,&pos,sizeof(pos))||
       !read_host(object+SV_PITCH_CONTROL_FIELD_PITCH,&pitch,sizeof(pitch))||
       !read_host(object+SV_PITCH_CONTROL_FIELD_ID,&id,sizeof(id))||
       !read_host(object+SV_PITCH_CONTROL_FIELD_TRANSIENT,&transient,sizeof(transient))||
       !read_host(object+SV_PITCH_CONTROL_FIELD_UNDO_CLONE,&clone,sizeof(clone))||
       !read_host((uintptr_t)model+SV_NESTED_FIELD_INDEX_PROVIDER,&provider,sizeof(provider)))return SV_ERR_NOT_READY;
    yyjson_mut_doc* d=c->cap->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,parent,key,out);
    text(d,out,"type",type);yyjson_mut_obj_add_uint(d,out,"model",(uintptr_t)model);yyjson_mut_obj_add_uint(d,out,"object",object);
    yyjson_mut_obj_add_sint(d,out,"position",pos);yyjson_mut_obj_add_real(d,out,"pitch",pitch);
    yyjson_mut_obj_add_uint(d,out,"id",id);yyjson_mut_obj_add_uint(d,out,"provider",provider);
    yyjson_mut_obj_add_uint(d,out,"clone",clone);yyjson_mut_obj_add_uint(d,out,"transient",transient);
    char method[64];snprintf(method,sizeof(method),"%s.getPosition",type);
    int status=pc_scalar(c,model,method,out,"officialPosition",SV_THUNK_TAG_INT64);
    snprintf(method,sizeof(method),"%s.getPitch",type);
    if(status==SV_OK)status=pc_scalar(c,model,method,out,"officialPitch",SV_THUNK_TAG_DOUBLE);
    if(status==SV_OK&&curve&&!pitch_official_points(c->cap,model,out))status=SV_ERR_INTERNAL;
    return status;
}
static int pc_factory(PcWrite* c,const char* type,SvThunkVar* result,yyjson_mut_val* item) {
    void* wrapper=sv_thunk_env_sv_wrapper();if(!wrapper)return SV_ERR_NOT_READY;
    SvThunkVar self={SV_THUNK_TAG_OBJECT,(uintptr_t)wrapper},arg={SV_THUNK_TAG_STRING,(uintptr_t)type};
    // Factory BODY independently accepts1..2. Its second argument is owning-
    // copied when present; do not pass a borrowed synthetic object as that arg.
    int status=pc_invoke("SV.create",&self,&arg,1,result);
    /* This helper links its own thunk cache but borrows the adapter's env.
     * SV.create is synchronous. Release our namespace before any later SDK
     * end/eval can dispose that env, including the factory diagnostic below. */
    int namespace_cleanup=sv_thunk_env_sv_clear();
    if(status==SV_OK)status=namespace_cleanup;
    yyjson_mut_obj_add_uint(c->cap->doc,item,"factoryTag",result->tag);
    void* model=status==SV_OK&&result->tag==SV_THUNK_TAG_OBJECT?sv_thunk_probe_wrapper((void*)result->value):NULL;
    if(status==SV_OK)status=model?pc_record(c,model,type,item,"created"):SV_ERR_INTERNAL;
    return status;
}
#ifdef SV_PROBE_PITCH_SETTERS
#include "probe_pitch_control_setters.h"
#endif
#ifdef SV_PROBE_PITCH_PENDING
#include "probe_pitch_control_pending.h"
#endif
static void pc_write_main(void* parameter) {
    PcWrite* c=parameter;yyjson_mut_doc* d=c->cap->doc;c->gui=GetCurrentThreadId();c->status=SV_ERR_NOT_READY;
    const char* mode=yyjson_get_str(yyjson_obj_get(c->query,"mode"));if(!mode||api_sv_session_is_active())return;
    int status=api_sv_session_begin();if(status==SV_OK)status=api_sv_session_wire();g_sessionEnv=api_sv_session_env();
    yyjson_mut_obj_add_uint(d,c->out,"env",(uintptr_t)g_sessionEnv);yyjson_mut_obj_add_int(d,c->out,"beginStatus",status);
    if(status!=SV_OK){c->status=status;return;}
    if(!strcmp(mode,"factory")) {
        const char* types[]={"PitchControlPoint","PitchControlCurve"};yyjson_mut_val* factories=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,c->out,"factories",factories);
        for(size_t i=0;i<2&&status==SV_OK;i++) {
            yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_arr_add_val(factories,item);SvThunkVar result={0};
            status=pc_factory(c,types[i],&result,item);yyjson_mut_obj_add_int(d,item,"factoryStatus",status);
            int released=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,item,"releaseStatus",released);
            if(status==SV_OK)status=released;
        }
    }
#ifdef SV_PROBE_PITCH_SETTERS
    else if(!strncmp(mode,"setter-",7))status=pc_setter_run(c,mode);
#endif
#ifdef SV_PROBE_PITCH_PENDING
    else if(!strncmp(mode,"pending-",8))status=pc_pending_run(c,mode);
#endif
    else {
        int ti=(int)yyjson_get_sint(yyjson_obj_get(c->query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->query,"ref"));
        sv_track_t* track=api_sv_project_get_track(c->cap->project,ti);
        sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,ri):NULL;
        sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;
        if(!group)status=SV_ERR_INVALID_ARG;
        SvThunkVar created={0},self={0},result={0};
        if(status==SV_OK&&!strcmp(mode,"add-point"))status=pc_factory(c,"PitchControlPoint",&created,c->out);
        else if(status==SV_OK&&!strcmp(mode,"add-curve"))status=pc_factory(c,"PitchControlCurve",&created,c->out);
        else if(strcmp(mode,"remove"))status=SV_ERR_INVALID_ARG;
        if(status==SV_OK)status=api_sv_project_new_undo_record(c->cap->project);
        yyjson_mut_obj_add_int(d,c->out,"boundaryStatus",status);
        if(status==SV_OK)status=sv_thunk_wrap_object(&self,group);
        if(status==SV_OK) {
            SvThunkVar arg=created;const char* method="NoteGroup.addPitchControl";
            if(!strcmp(mode,"remove")) {
                int64_t index=yyjson_get_sint(yyjson_obj_get(c->query,"controlIndex"));
                if(index<0||index>=INT32_MAX)status=SV_ERR_INVALID_ARG;
                arg=(SvThunkVar){SV_THUNK_TAG_NUMBER,(uintptr_t)(uint32_t)(index+1)};method="NoteGroup.removePitchControl";
            }
            if(status==SV_OK)status=pc_invoke(method,&self,&arg,1,&result);
            yyjson_mut_obj_add_uint(d,c->out,"resultTag",result.tag);
            if(!strcmp(mode,"remove")){if(status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)status=SV_ERR_INTERNAL;}
            else {if(status==SV_OK&&result.tag!=SV_THUNK_TAG_NUMBER)status=SV_ERR_INTERNAL;yyjson_mut_obj_add_int(d,c->out,"returnedIndex",sv_thunk_number_value(&result));}
            if(status==SV_OK&&strcmp(mode,"remove")) {
                void* attached=sv_thunk_probe_wrapper((void*)created.value);
                status=attached?pc_record(c,attached,!strcmp(mode,"add-point")?"PitchControlPoint":"PitchControlCurve",c->out,"attached"):SV_ERR_INTERNAL;
            }
        }
        int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,c->out,"resultReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
        cleanup=sv_thunk_native_release(&created);yyjson_mut_obj_add_int(d,c->out,"createdReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
        if(status==SV_OK&&!pitch_controls_read(c->cap,group,c->out))status=SV_ERR_INTERNAL;
        if(status==SV_OK) {
            void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
            int32_t notes=0,children=0;uint8_t active=0;
            if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_UNFINISHED_EDITS,&notes,sizeof(notes))||
               !read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOTS,&children,sizeof(children))||
               !read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE,&active,sizeof(active)))status=SV_ERR_NOT_READY;
            yyjson_mut_obj_add_int(d,c->out,"pendingNotes",notes);yyjson_mut_obj_add_int(d,c->out,"pendingControls",children);yyjson_mut_obj_add_uint(d,c->out,"childActive",active);
        }
    }
    int finish=api_sv_session_finish();yyjson_mut_obj_add_int(d,c->out,"finishStatus",finish);if(status==SV_OK)status=finish;
    if(!strcmp(mode,"factory")) {
        int end=api_sv_session_end();yyjson_mut_obj_add_int(d,c->out,"endStatus",end);
        yyjson_mut_obj_add_uint(d,c->out,"envAfterEnd",(uintptr_t)api_sv_session_env());if(status==SV_OK)status=end;
    }
    yyjson_mut_obj_add_bool(d,c->out,"activeAfter",api_sv_session_is_active());c->status=status;
}
static int pc_write_request(yyjson_val* query,Capture* cap,yyjson_mut_val* root) {
    yyjson_mut_val* out=yyjson_mut_obj(cap->doc);yyjson_mut_obj_add_val(cap->doc,root,"pitchWrite",out);
    PcWrite c={.cap=cap,.query=yyjson_obj_get(query,"pitchWrite"),.out=out,.status=SV_ERR_NOT_READY};
    if(!c.query||!api_sv_run_on_main_thread(pc_write_main,&c))return SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(cap->doc,out,"gui",c.gui);yyjson_mut_obj_add_int(cap->doc,out,"status",c.status);return c.status;
}
