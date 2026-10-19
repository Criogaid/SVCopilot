/* GUI-only diagnostic, build131585. Static evidence pitch-controls-v1/static-v2:
 * typed Group vector and complete Point/Curve fields; no setters/host ownership.
 * Snapshot lifetime is limited to the synchronous GUI callback. */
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
        }
    }
    return true;
}
