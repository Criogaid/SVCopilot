/* GUI-only diagnostic, build131585. Static evidence pitch-controls-v1/static-v2:
 * typed Group vector and complete Point/Curve fields; no setters/host ownership.
 * Snapshot lifetime is limited to the synchronous GUI callback. */
static void pitch_cache_clear_main(void* unused) {
    (void)unused;
    if(s_ptrId)((SvHostStringReleaseFn)SV_VA_JUCE_STRING_RELEASE)(&s_ptrId);
    s_ptrId=0;g_sessionEnv=NULL;
}
static bool pitch_official_points(Capture* c,void* nested,yyjson_mut_val* item) {
    SvThunkVar self={0},result={0};bool valid=false;
    g_sessionEnv=api_sv_session_env();
    int status=g_sessionEnv?sv_thunk_wrap_object(&self,nested):SV_ERR_NOT_READY;
    if(status==SV_OK)status=sv_thunk_invoke((void*)SV_VA_PITCH_CURVE_GET_POINTS_TABLE,&self,NULL,0,&result);
    yyjson_mut_obj_add_int(c->doc,item,"officialStatus",status);yyjson_mut_obj_add_uint(c->doc,item,"officialTag",result.tag);
    if(status==SV_OK&&result.tag==SV_THUNK_TAG_ARRAY&&sv_memory_readable((void*)result.value,SV_ARRAY_ACCESS_BYTES)) {
        const SvThunkBorrowedArray* outer=(const SvThunkBorrowedArray*)result.value;
        /* Factory-created Curve returns count0/dataNULL. Accept the empty
         * array without asking a pointer guard to admit NULL: verified in
         * pitch-control-mutations-v1/reads-live-v2, alongside the saved208. */
        if(outer->count>=0&&outer->count<=4096&&(!outer->count||sv_memory_readable((void*)outer->elements,(size_t)outer->count*sizeof(SvThunkVar)))) {
            yyjson_mut_val* points=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,item,"officialPoints",points);valid=true;
            for(int i=0;i<outer->count;i++) {
                const SvThunkVar* v=(const SvThunkVar*)outer->elements+i;
                if(v->tag!=SV_THUNK_TAG_ARRAY||!sv_memory_readable((void*)v->value,SV_ARRAY_ACCESS_BYTES)){valid=false;break;}
                const SvThunkBorrowedArray* pair=(const SvThunkBorrowedArray*)v->value;
                if(pair->count!=2||!sv_memory_readable((void*)pair->elements,2*sizeof(SvThunkVar))){valid=false;break;}
                const SvThunkVar* values=(const SvThunkVar*)pair->elements;
                if(values[0].tag!=SV_THUNK_TAG_INT64||values[1].tag!=SV_THUNK_TAG_DOUBLE){valid=false;break;}
                yyjson_mut_val* p=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_val(points,p);
                yyjson_mut_arr_add_sint(c->doc,p,(int64_t)values[0].value);
                yyjson_mut_arr_add_real(c->doc,p,sv_thunk_double_value(&values[1]));
            }
        }
    }
    int released=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,item,"officialReleaseStatus",released);
    return valid&&released==SV_OK;
}
static bool pitch_tree_read(Capture* c, yyjson_mut_val* points, uintptr_t node,
                            uintptr_t sentinel, uintptr_t* seen, size_t* count) {
    if(node==sentinel)return true;
    if(*count>=4096)return false;
    for(size_t i=0;i<*count;i++)if(seen[i]==node)return false;
    seen[(*count)++]=node;
    uintptr_t left=0,right=0;uint8_t nil=1;int64_t blick=0;float value=0;
    if(!read_host(node+SV_AUTO_NODE_LEFT,&left,sizeof(left))||
       !read_host(node+SV_AUTO_NODE_RIGHT,&right,sizeof(right))||
       !read_host(node+SV_AUTO_NODE_NIL,&nil,sizeof(nil))||nil||
       !read_host(node+SV_AUTO_NODE_BLICK,&blick,sizeof(blick))||
       !read_host(node+SV_AUTO_NODE_VALUE,&value,sizeof(value)))return false;
    if(!pitch_tree_read(c,points,left,sentinel,seen,count))return false;
    yyjson_mut_val* pair=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_val(points,pair);
    yyjson_mut_arr_add_sint(c->doc,pair,blick);yyjson_mut_arr_add_real(c->doc,pair,value);
    return pitch_tree_read(c,points,right,sentinel,seen,count);
}

static bool pitch_controls_read(Capture* c,sv_note_group_t* group,yyjson_mut_val* ref) {
    SvHostDynamicCastFn cast=(SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST;
    void* typed=cast(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    if(!typed)return false;
    uintptr_t data=0;int32_t count=0,capacity=0;
    if(!read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_DATA,&data,sizeof(data))||
       !read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_COUNT,&count,sizeof(count))||
       !read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY,&capacity,sizeof(capacity))||
       count<0||count>4096||capacity<count)return false;
    yyjson_mut_val* controls=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,ref,"pitchControlsRaw",controls);
    for(int32_t i=0;i<count;i++) {
        uintptr_t object=0;if(!read_host(data+(size_t)i*sizeof(uintptr_t),&object,sizeof(object))||!object)return false;
        void* nested=(void*)(object+SV_PITCH_CONTROL_NESTED_OFFSET);
        void* point=cast(nested,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_POINT,0);
        void* curve=cast(nested,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_PITCH_CONTROL_CURVE,0);
        if((point!=NULL)==(curve!=NULL)||(uintptr_t)(curve?curve:point)!=object)return false;
        int64_t pos=0;float pitch=0;
        if(!read_host(object+SV_PITCH_CONTROL_FIELD_POSITION,&pos,sizeof(pos))||
           !read_host(object+SV_PITCH_CONTROL_FIELD_PITCH,&pitch,sizeof(pitch)))return false;
        yyjson_mut_val* item=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(controls,item);
        text(c->doc,item,"type",curve?"curve":"point");yyjson_mut_obj_add_sint(c->doc,item,"pos",pos);
        yyjson_mut_obj_add_real(c->doc,item,"pitch",pitch);yyjson_mut_obj_add_uint(c->doc,item,"object",object);
        if(curve) {
            uintptr_t sentinel=0,root=0;uint64_t nodes=0;uint8_t nil=0;size_t seen_count=0;uintptr_t seen[4096];
            if(!read_host(object+SV_PITCH_CURVE_FIELD_TREE,&sentinel,sizeof(sentinel))||!sentinel||
               !read_host(object+SV_PITCH_CURVE_FIELD_COUNT,&nodes,sizeof(nodes))||nodes>4096||
               !read_host(sentinel+SV_AUTO_NODE_NIL,&nil,sizeof(nil))||!nil||
               !read_host(sentinel+SV_AUTO_NODE_PARENT,&root,sizeof(root)))return false;
            yyjson_mut_val* points=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,item,"points",points);
            if(!pitch_tree_read(c,points,root,sentinel,seen,&seen_count)||seen_count!=nodes)return false;
            if(!pitch_official_points(c,nested,item))return false;
        }
    }
    return true;
}
