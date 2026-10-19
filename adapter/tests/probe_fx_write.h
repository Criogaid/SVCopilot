/* Valid fixed-tree native FX closure probe; no arbitrary dictionaries or VAs.
 * All model changes are owned by the official BODY/transaction pipeline.
 * C snapshots continue to use the exported full v2 getter.
 * SCOPED LIVE build131585 fx-setters-v1/tree-setter-live-v2/replay-v1:
 *6 normal arity1/VOID calls plus18 C history steps; fixed schema only.
 * Source is diagnostic and not linked into the production adapter. */
#define FX_TREE_INTERN(name) sv_thunk_intern_id(name)
#define FX_TREE_RELEASE(key) ((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(key)
#include "fx_input_tree.h"
#include <float.h>

typedef struct {
    Capture* capture;yyjson_val* query;yyjson_mut_val* output;
    DWORD gui;int status,finish_status;bool called;
} FxWriteCall;
static void fx_cache_clear_main(void* unused) {
    (void)unused;
    if(s_ptrId)((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&s_ptrId);
}
static bool fx_validate_values(yyjson_val* array,double values[FX_TREE_FIELDS],uint32_t mask) {
    static const double lower[FX_TREE_FIELDS]={
        0,0,0,5,-15,0,25,-24,.1,25,-24,.1,25,-24,.1,20,-24,0,0,1,-70,0,0,0,.1,0};
    static const double upper[FX_TREE_FIELDS]={
        1,0,0,30,15,1,19500,24,18,19500,24,18,19500,24,18,20000,24,1,.5,40,12,1,2,.2,10,1};
    if(!yyjson_is_arr(array)||yyjson_arr_size(array)!=FX_TREE_FIELDS)return false;
    for(int i=0;i<FX_TREE_FIELDS;i++) {
        yyjson_val* value=yyjson_arr_get(array,(size_t)i);
        if(!yyjson_is_num(value)&&!yyjson_is_bool(value))return false;
        values[i]=yyjson_is_bool(value)?(yyjson_get_bool(value)?1.:0.):yyjson_get_num(value);
        if(!isfinite(values[i]))return false;
        /* Finite float position is a diagnostic serialization limit, not a
         * native X/Y clamp or a public SDK validation contract. */
        if((mask&(UINT32_C(1)<<i)) && ((i==1||i==2) ? fabs(values[i])>FLT_MAX : (values[i]<lower[i]||values[i]>upper[i])))return false;
        if((i==0||i==5||i==17||i==21) && values[i]!=0 && values[i]!=1)return false;
        if(i==22 && (values[i]<0||values[i]>2||floor(values[i])!=values[i]))return false;
    }
    return true;
}
static void fx_write_main(void* parameter) {
    FxWriteCall* call=parameter;Capture* capture=call->capture;
    yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=call->output;yyjson_val* q=call->query;
    call->gui=GetCurrentThreadId();call->status=SV_ERR_INVALID_ARG;call->finish_status=SV_OK;
    const char* mode=yyjson_get_str(yyjson_obj_get(q,"mode"));
    const char* target=yyjson_get_str(yyjson_obj_get(q,"target"));
    yyjson_val* track_value=yyjson_obj_get(q,"track"),*mask_value=yyjson_obj_get(q,"mask");
    if(!mode||!target||!yyjson_is_int(track_value)||yyjson_get_sint(track_value)<0||yyjson_get_sint(track_value)>INT32_MAX||
       !yyjson_is_uint(mask_value)||yyjson_get_uint(mask_value)>FX_TREE_ALL_FIELDS||
       (strcmp(mode,"admit")&&strcmp(mode,"invoke")&&strcmp(mode,"legacy"))||
       (strcmp(target,"valid")&&strcmp(target,"null")&&strcmp(target,"wrong")))return;
    uint32_t mask=(uint32_t)yyjson_get_uint(mask_value);double values[FX_TREE_FIELDS];
    if(!fx_validate_values(yyjson_obj_get(q,"values"),values,mask))return;
    sv_track_t* track=api_sv_project_get_track(capture->project,(int)yyjson_get_sint(track_value));
    void* mixer=track?api_sv_track_get_mixer(track):NULL;
    if(!strcmp(target,"null"))mixer=NULL;
    else if(!strcmp(target,"wrong"))mixer=capture->project;
    if(!mixer){call->status=SV_ERR_NULL_PTR;return;}
    const SvHostDynamicCastFn cast=(SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    mixer=cast(mixer,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_MIXER,0);
    if(!mixer||!sv_memory_readable(mixer,SV_MIXER_ACCESS_BYTES))return;
    uintptr_t pending=*(uintptr_t*)((char*)mixer+SV_MIXER_FIELD_UNDO_STATE);
    yyjson_mut_obj_add_uint(d,out,"mixer",(uintptr_t)mixer);yyjson_mut_obj_add_uint(d,out,"pendingBefore",pending);
    if(pending){call->status=SV_ERR_NOT_READY;return;}
    if(!strcmp(mode,"legacy")) {
        sv_fx_params_t legacy={0};call->called=true;
        call->status=api_sv_mixer_set_fx_params(mixer,&legacy);return;
    }
    FxInputTree tree;bool built=fx_tree_build(&tree,values,mask);
    call->status=built?SV_OK:SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,out,"keysCreated",tree.created);
    yyjson_mut_val* nodes=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"nodes",nodes);
    unsigned typed_count=0;
    if(built)for(int n=0;n<FX_TREE_NODES;n++) {
        if(n && !tree.nodes[n].count)continue;
        void* typed=cast(&tree.nodes[n],0,(void*)SV_TD_JEFUHNTJ,(void*)SV_TD_MIDUYS,0);
        if(typed!=&tree.nodes[n]){call->status=SV_ERR_INTERNAL;break;}
        typed_count++;
        yyjson_mut_val* node=yyjson_mut_obj(d),*entries=yyjson_mut_arr(d);yyjson_mut_arr_add_val(nodes,node);
        yyjson_mut_obj_add_int(d,node,"index",n);yyjson_mut_obj_add_uint(d,node,"address",(uintptr_t)&tree.nodes[n]);
        yyjson_mut_obj_add_uint(d,node,"castResult",(uintptr_t)typed);
        hex_value(d,node,"headerHex",&tree.nodes[n],sizeof(tree.nodes[n]));
        yyjson_mut_obj_add_int(d,node,"count",tree.nodes[n].count);yyjson_mut_obj_add_val(d,node,"entries",entries);
        for(int i=0;i<tree.nodes[n].count;i++) {
            const SvThunkEntry* entry=&tree.entries[n][i];yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_arr_add_val(entries,value);
            text(d,value,"key",(const char*)entry->id);yyjson_mut_obj_add_uint(d,value,"identifier",entry->id);
            yyjson_mut_obj_add_uint(d,value,"tag",entry->tag);yyjson_mut_obj_add_uint(d,value,"value",entry->value);
        }
    }
    yyjson_mut_obj_add_uint(d,out,"typedNodes",typed_count);
    bool owned=false;
    if(call->status==SV_OK&&!strcmp(mode,"invoke")) {
        owned=!api_sv_session_is_active();
        if(owned)call->status=api_sv_session_begin();
        if(call->status==SV_OK)call->status=api_sv_session_wire();
        g_sessionEnv=api_sv_session_env();
        if(call->status==SV_OK)call->status=api_sv_project_new_undo_record(capture->project);
        if(call->status==SV_OK) {
            FxInputTree retained=tree;SvThunkVar self={0},argument={SV_THUNK_TAG_OBJECT,(uintptr_t)&tree.nodes[0]},result={0};
            call->status=sv_thunk_wrap_object(&self,mixer);
            if(call->status==SV_OK) {
                call->called=true;
                call->status=sv_thunk_invoke((void*)SV_DIAG_FX_SETTER_CLOSURE_TABLE,&self,&argument,1,&result);
            }
            yyjson_mut_obj_add_uint(d,out,"resultTag",result.tag);
            if(call->status==SV_OK && result.tag!=SV_THUNK_TAG_VOID)call->status=SV_ERR_INTERNAL;
            int cleanup=sv_thunk_native_release(&result);if(call->status==SV_OK)call->status=cleanup;
            yyjson_mut_obj_add_bool(d,out,"treeUnchangedAcrossCall",!memcmp(&retained,&tree,sizeof(tree)));
        }
        if(owned) {
            call->finish_status=api_sv_session_finish();
            if(call->status==SV_OK)call->status=call->finish_status;
        }
    }
    yyjson_mut_obj_add_bool(d,out,"implicitSessionOwned",owned);
    yyjson_mut_obj_add_bool(d,out,"activeAfterCall",api_sv_session_is_active());
    yyjson_mut_obj_add_uint(d,out,"pendingAfter",*(uintptr_t*)((char*)mixer+SV_MIXER_FIELD_UNDO_STATE));
    fx_tree_clear(&tree);
    yyjson_mut_obj_add_uint(d,out,"keysReleased",tree.released);
    memset(&tree,0xa5,sizeof(tree));yyjson_mut_obj_add_bool(d,out,"callerTreePoisonedAfterRelease",true);
}
static int fx_write(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    yyjson_mut_val* result=yyjson_mut_obj(capture->doc);yyjson_mut_obj_add_val(capture->doc,root,"fxWrite",result);
    FxWriteCall call={.capture=capture,.query=yyjson_obj_get(request,"fxWrite"),.output=result,.status=SV_ERR_NOT_READY};
    yyjson_mut_obj_add_uint(capture->doc,result,"worker",GetCurrentThreadId());
    yyjson_mut_obj_add_bool(capture->doc,result,"activeBefore",api_sv_session_is_active());
    yyjson_mut_obj_add_int(capture->doc,result,"commitsBefore",api_sv_session_commit_count());
    if(!api_sv_run_on_main_thread(fx_write_main,&call))call.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(capture->doc,result,"gui",call.gui);
    yyjson_mut_obj_add_bool(capture->doc,result,"called",call.called);
    yyjson_mut_obj_add_int(capture->doc,result,"status",call.status);
    yyjson_mut_obj_add_int(capture->doc,result,"finishStatus",call.finish_status);
    yyjson_mut_obj_add_int(capture->doc,result,"commitsAfter",api_sv_session_commit_count());
    return call.status;
}

typedef struct { Capture* capture; int track; sv_mixer_t* mixer; } FxTarget;
static void fx_target_main(void* raw) {
    FxTarget* target=raw;
    sv_track_t* track=api_sv_project_get_track(target->capture->project,target->track);
    if(track)target->mixer=api_sv_track_get_mixer(track);
}
/* Resolve on GUI, invoke the deployed exported C setter from the worker.
 * Input validation intentionally belongs to the C API, not this diagnostic. */
static int fx_public_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"fxWrite"),*array=yyjson_obj_get(query,"values");
    if(!yyjson_is_arr(array)||yyjson_arr_size(array)!=FX_TREE_FIELDS)return SV_ERR_INVALID_ARG;
    double v[FX_TREE_FIELDS];
    for(int i=0;i<FX_TREE_FIELDS;i++) {
        yyjson_val* x=yyjson_arr_get(array,(size_t)i);
        if(!yyjson_is_num(x)&&!yyjson_is_bool(x))return SV_ERR_INVALID_ARG;
        v[i]=yyjson_is_bool(x)?yyjson_get_bool(x):yyjson_get_num(x);
    }
    if(v[22]<INT32_MIN||v[22]>INT32_MAX||!isfinite(v[22]))return SV_ERR_INVALID_ARG;
    sv_fx_params_v2_t value={0};
    value.room.enabled=v[0]!=0;value.room.positionX=v[1];value.room.positionY=v[2];value.room.size=v[3];value.room.reflectionGain=v[4];
    value.postRoomEq.enabled=v[5]!=0;
    for(int i=0;i<SV_FX_EQ_FILTER_COUNT;i++)value.postRoomEq.filters[i]=(sv_fx_filter_t){v[6+3*i],v[7+3*i],v[8+3*i]};
    value.postRoomEq.lowShelf=(sv_fx_shelf_t){v[15],v[16]};
    value.compressor.enabled=v[17]!=0;value.compressor.attack=v[18];value.compressor.ratio=v[19];value.compressor.threshold=v[20];
    value.reverb.enabled=v[21]!=0;value.reverb.type=(sv_fx_reverb_type_t)(int)v[22];value.reverb.preDelay=v[23];value.reverb.decay=v[24];value.reverb.dryWetRatio=v[25];
    const char* invalid=yyjson_get_str(yyjson_obj_get(query,"invalid"));
    if(invalid&&!strcmp(invalid,"nan"))value.compressor.attack=NAN;
    FxTarget target={before,0,NULL};
    if(!api_sv_run_on_main_thread(fx_target_main,&target)||!target.mixer)return SV_ERR_NOT_READY;
    const char* special=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(special&&!strcmp(special,"null"))target.mixer=NULL;
    if(special&&!strcmp(special,"wrong"))target.mixer=(sv_mixer_t*)before->project;
    sv_fx_params_v2_t saved=value;
    bool active=api_sv_session_is_active();int commits=api_sv_session_commit_count();
    int status=api_sv_mixer_set_fx_params_v2(target.mixer,special&&!strcmp(special,"nullparams")?NULL:&value);
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"fxPublic",out);
    yyjson_mut_obj_add_int(d,out,"status",status);yyjson_mut_obj_add_bool(d,out,"inputUnchanged",!memcmp(&saved,&value,sizeof(value)));
    yyjson_mut_obj_add_bool(d,out,"activeBefore",active);yyjson_mut_obj_add_bool(d,out,"activeAfter",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,out,"commitsBefore",commits);yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());
    memset(&value,0xa5,sizeof(value));return SV_OK;
}
