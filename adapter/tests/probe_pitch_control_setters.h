/* Diagnostic only, build131585. Native setter/array copy bytes independently
 * captured in pitch-control-setters-v1/static-v1. Borrow only outer array;
 * its child Vars alias native-owned getPoints pairs retained by source owner.
 * Never native-copy/release the borrowed outer shell or raw-write models.
 * SCOPED LIVE reads-live-v1/replay271 then live-v1/replay731: six setters,
 *12undo/6redo, sorting/float32/empty+nonempty and full restoration pass.
 * Real pending, malformed exceptions, arbitrary child owners and native
 * per-free/observer/audio behavior remain unverified. */
typedef struct { SvThunkVar owner;SvThunkBorrowedArray outer;SvThunkVar selected[4]; } PcPointsInput;

static sv_note_group_t* pc_setter_group(PcWrite* c) {
    yyjson_val* ti=yyjson_obj_get(c->query,"track"),*ri=yyjson_obj_get(c->query,"ref");
    if(!yyjson_is_int(ti)||!yyjson_is_int(ri)||yyjson_get_sint(ti)<0||yyjson_get_sint(ti)>INT_MAX||yyjson_get_sint(ri)<0||yyjson_get_sint(ri)>INT_MAX)return NULL;
    sv_track_t* track=api_sv_project_get_track(c->cap->project,(int)yyjson_get_sint(ti));
    sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,(int)yyjson_get_sint(ri)):NULL;
    return ref?api_sv_group_ref_get_target(ref):NULL;
}
static int pc_get_owned(sv_note_group_t* group,int index,SvThunkVar* out,void** model,const char** type) {
    SvThunkVar self={0},arg={SV_THUNK_TAG_NUMBER,(uint32_t)(index+1)};
    int status=sv_thunk_wrap_object(&self,group);
    if(status==SV_OK)status=pc_invoke("NoteGroup.getPitchControl",&self,&arg,1,out);
    if(status!=SV_OK||out->tag!=SV_THUNK_TAG_OBJECT)return status==SV_OK?SV_ERR_INTERNAL:status;
    *model=sv_thunk_probe_wrapper((void*)out->value);if(!*model)return SV_ERR_INTERNAL;
    SvHostDynamicCastFn cast=(SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    void* point=cast(*model,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_POINT,0);
    void* curve=cast(*model,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_CURVE,0);
    if((point!=NULL)==(curve!=NULL))return SV_ERR_INVALID_ARG;
    *type=curve?"PitchControlCurve":"PitchControlPoint";return SV_OK;
}
static bool pc_group_pending(PcWrite* c,sv_note_group_t* group,const char* key) {
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    int32_t notes=0,children=0;uint8_t active=0;
    if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_UNFINISHED_EDITS,&notes,sizeof(notes))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOTS,&children,sizeof(children))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE,&active,sizeof(active)))return false;
    yyjson_mut_val* out=yyjson_mut_arr(c->cap->doc);yyjson_mut_obj_add_val(c->cap->doc,c->out,key,out);
    yyjson_mut_arr_add_int(c->cap->doc,out,notes);yyjson_mut_arr_add_int(c->cap->doc,out,children);yyjson_mut_arr_add_int(c->cap->doc,out,active);
    return notes==0&&children==0&&active==0;
}
static int pc_find_id(sv_note_group_t* group,uint64_t id) {
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    uintptr_t data=0;int32_t count=0;
    if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_DATA,&data,sizeof(data))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_COUNT,&count,sizeof(count))||count<0||count>4096)return -1;
    for(int i=0;i<count;i++) {
        uintptr_t object=0;uint64_t value=0;
        if(!read_host(data+(size_t)i*sizeof(uintptr_t),&object,sizeof(object))||!read_host(object+SV_PITCH_CONTROL_FIELD_ID,&value,sizeof(value)))return -1;
        if(value==id)return i;
    }
    return -1;
}
static int pc_points_input(PcWrite* c,const SvThunkVar* self,PcPointsInput* input) {
    yyjson_val* selected=yyjson_obj_get(c->query,"selection");size_t count=yyjson_arr_size(selected);
    if(!yyjson_is_arr(selected)||count>4)return SV_ERR_INVALID_ARG;
    int status=pc_invoke("PitchControlCurve.getPoints",self,NULL,0,&input->owner);
    if(status!=SV_OK||input->owner.tag!=SV_THUNK_TAG_ARRAY||!sv_memory_readable((void*)input->owner.value,sizeof(SvThunkBorrowedArray)))return SV_ERR_INTERNAL;
    const SvThunkBorrowedArray* source=(const SvThunkBorrowedArray*)input->owner.value;
    if(source->count<0||source->count>4096||(source->count&&!sv_memory_readable((void*)source->elements,(size_t)source->count*sizeof(SvThunkVar))))return SV_ERR_NOT_READY;
    yyjson_mut_doc* d=c->cap->doc;yyjson_mut_obj_add_int(d,c->out,"sourceCount",source->count);
    yyjson_mut_obj_add_uint(d,c->out,"sourceTag",input->owner.tag);
    yyjson_mut_val* pairs=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,c->out,"inputPairs",pairs);
    for(size_t i=0;i<count;i++) {
        yyjson_val* v=yyjson_arr_get(selected,i);if(!yyjson_is_int(v)||yyjson_get_sint(v)<0||yyjson_get_sint(v)>=source->count)return SV_ERR_INVALID_ARG;
        input->selected[i]=((const SvThunkVar*)source->elements)[yyjson_get_sint(v)];
        SvThunkVar* item=&input->selected[i];if(item->tag!=SV_THUNK_TAG_ARRAY||!sv_memory_readable((void*)item->value,sizeof(SvThunkBorrowedArray)))return SV_ERR_INTERNAL;
        const SvThunkBorrowedArray* pair=(const SvThunkBorrowedArray*)item->value;
        void* header=((SvHostVarArrayAccessFn)*(uintptr_t*)(item->tag+SV_VAR_TAG_TO_ARRAY_OFFSET))(&item->value);
        if(header!=&pair->elements||pair->count!=2||!sv_memory_readable((void*)pair->elements,2*sizeof(SvThunkVar)))return SV_ERR_INTERNAL;
        const SvThunkVar* values=(const SvThunkVar*)pair->elements;
        if(values[0].tag!=SV_THUNK_TAG_INT64||values[1].tag!=SV_THUNK_TAG_DOUBLE)return SV_ERR_INTERNAL;
        yyjson_mut_val* p=yyjson_mut_arr(d);yyjson_mut_arr_add_val(pairs,p);yyjson_mut_arr_add_sint(d,p,(int64_t)values[0].value);yyjson_mut_arr_add_real(d,p,sv_thunk_double_value(&values[1]));
    }
    input->outer=(SvThunkBorrowedArray){SV_VA_VAR_ARRAY_VTABLE,0,0,(uintptr_t)input->selected,(int32_t)count,(int32_t)count};
    SvThunkVar outer={SV_THUNK_TAG_ARRAY,(uintptr_t)&input->outer};
    void* header=((SvHostVarArrayAccessFn)*(uintptr_t*)(outer.tag+SV_VAR_TAG_TO_ARRAY_OFFSET))(&outer.value);
    yyjson_mut_obj_add_bool(d,c->out,"outerAdmission",header==&input->outer.elements);
    return header==&input->outer.elements?SV_OK:SV_ERR_INTERNAL;
}
static int pc_setter_run(PcWrite* c,const char* mode) {
    sv_note_group_t* group=pc_setter_group(c);yyjson_val* ci=yyjson_obj_get(c->query,"controlIndex");
    if(!group||!yyjson_is_int(ci)||yyjson_get_sint(ci)<0||yyjson_get_sint(ci)>=4096)return SV_ERR_INVALID_ARG;
    int index=(int)yyjson_get_sint(ci);void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);int32_t count=0;
    if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_COUNT,&count,sizeof(count))||index>=count||!pc_group_pending(c,group,"pendingBefore"))return SV_ERR_INVALID_ARG;
    SvThunkVar self={0},after={0},result={0},arg={0};void* model=NULL;const char* type=NULL;PcPointsInput input={0};uint64_t id=0;
    int status=pc_get_owned(group,index,&self,&model,&type);bool points=!strcmp(mode,"setter-points")||!strcmp(mode,"setter-admit");
    if(status==SV_OK)status=pc_record(c,model,type,c->out,"beforeControl");
    if(status==SV_OK)id=yyjson_mut_get_uint(yyjson_mut_obj_get(yyjson_mut_obj_get(c->out,"beforeControl"),"id"));
    if(status==SV_OK&&points) {
        if(strcmp(type,"PitchControlCurve"))status=SV_ERR_INVALID_ARG;
        else status=pc_points_input(c,&self,&input);
        arg=(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&input.outer};
    }
    yyjson_mut_doc* d=c->cap->doc;PcPointsInput borrowed_before=input;
    const char* field=NULL;yyjson_val* value=yyjson_obj_get(c->query,"value");
    if(!strcmp(mode,"setter-position")) {
        if(!yyjson_is_int(value))status=SV_ERR_INVALID_ARG;
        else {arg=(SvThunkVar){SV_THUNK_TAG_INT64,(uintptr_t)yyjson_get_sint(value)};field="setPosition";}
    } else if(!strcmp(mode,"setter-pitch")) {
        if(!yyjson_is_num(value)||!isfinite(yyjson_get_num(value)))status=SV_ERR_INVALID_ARG;
        else {sv_thunk_var_double(&arg,yyjson_get_num(value),0);field="setPitch";}
    } else if(!strcmp(mode,"setter-points"))field="setPoints";
    else if(strcmp(mode,"setter-read")&&strcmp(mode,"setter-admit"))status=SV_ERR_INVALID_ARG;
    if(status==SV_OK&&field) {
        status=api_sv_project_new_undo_record(c->cap->project);yyjson_mut_obj_add_int(d,c->out,"boundaryStatus",status);
        char method[80];snprintf(method,sizeof(method),"%s.%s",type,field);text(d,c->out,"method",method);
        if(status==SV_OK)status=pc_invoke(method,&self,&arg,1,&result);
        yyjson_mut_obj_add_uint(d,c->out,"resultTag",result.tag);
        if(status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)status=SV_ERR_INTERNAL;
    }
    if(points)yyjson_mut_obj_add_bool(d,c->out,"borrowedUnchanged",!memcmp(&input.outer,&borrowed_before.outer,sizeof(input.outer))&&!memcmp(input.selected,borrowed_before.selected,sizeof(input.selected)));
    if(status==SV_OK) {
        int fresh=pc_find_id(group,id);yyjson_mut_obj_add_int(d,c->out,"oldIndex",index);yyjson_mut_obj_add_int(d,c->out,"newIndex",fresh);
        void* raw=NULL;const char* actual=NULL;status=fresh<0?SV_ERR_INTERNAL:pc_get_owned(group,fresh,&after,&raw,&actual);
        if(status==SV_OK)status=pc_record(c,raw,actual,c->out,"afterControl");
        if(status==SV_OK&&!pc_group_pending(c,group,"pendingAfter"))status=SV_ERR_INTERNAL;
    }
    int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,c->out,"resultReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    cleanup=sv_thunk_native_release(&after);yyjson_mut_obj_add_int(d,c->out,"afterReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    cleanup=sv_thunk_native_release(&input.owner);yyjson_mut_obj_add_int(d,c->out,"sourceReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    cleanup=sv_thunk_native_release(&self);yyjson_mut_obj_add_int(d,c->out,"selfReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    return status;
}
