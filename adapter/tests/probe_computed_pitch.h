/* Exported C sampler from the worker; resolve the live reference on GUI. */
typedef struct { Capture* capture; yyjson_mut_val* value; bool valid; } F0Readiness;
static bool f0_array(uintptr_t address,uintptr_t* data,int32_t* count) {
    return read_host(address+SV_COMPUTED_ARRAY_FIELD_DATA,data,sizeof(*data))&&
           read_host(address+SV_COMPUTED_ARRAY_FIELD_COUNT,count,sizeof(*count))&&
           *count>=0&&*count<=4096&&(!*count||*data);
}
static void f0_readiness_main(void* raw) {
    F0Readiness* q=raw;Capture* c=q->capture;
    uintptr_t document=(uintptr_t)api_sv_session_document(),tracks=0;int32_t count=0;
    if(!document||!f0_array(document+SV_DOC_FIELD_COMPUTED_PITCH_CACHE,&tracks,&count))return;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* rows=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,q->value,"references",rows);yyjson_mut_obj_add_int(d,q->value,"cachedTrackCount",count);
    int nt=api_sv_project_get_track_count(c->project);if(nt<0||nt>4096)return;
    for(int i=0;i<nt;i++) {
        sv_track_t* track=api_sv_project_get_track(c->project,i);if(!track||api_sv_track_get_index(track)!=i)return;
        int nr=api_sv_track_get_num_groups(track);if(nr<1||nr>4096)return;
        uintptr_t nested=0,refs=0;int32_t ref_count=0;
        if(i<count&&!read_host(tracks+(size_t)i*sizeof(uintptr_t),&nested,sizeof(nested)))return;
        if(nested&&!f0_array(nested,&refs,&ref_count))return;
        for(int j=0;j<nr;j++) {
            uintptr_t entry=0,phrases=0;int32_t phrase_count=0;
            if(j<ref_count&&!read_host(refs+(size_t)j*sizeof(uintptr_t),&entry,sizeof(entry)))return;
            yyjson_mut_val* row=yyjson_mut_obj(d),*states=yyjson_mut_arr(d),*prerequisites=yyjson_mut_arr(d);yyjson_mut_arr_add_val(rows,row);
            yyjson_mut_obj_add_int(d,row,"track",i);yyjson_mut_obj_add_int(d,row,"ref",j);
            yyjson_mut_obj_add_bool(d,row,"cachePresent",entry!=0);yyjson_mut_obj_add_val(d,row,"phraseStates",states);
            yyjson_mut_obj_add_val(d,row,"prerequisiteStates",prerequisites);
            if(entry) {
                if(!read_host(entry+SV_COMPUTED_REF_FIELD_PHRASES,&phrases,sizeof(phrases))||
                   !read_host(entry+SV_COMPUTED_REF_FIELD_PHRASE_COUNT,&phrase_count,sizeof(phrase_count))||
                   phrase_count<0||phrase_count>4096||(!phrases&&phrase_count))return;
                for(int k=0;k<phrase_count;k++) {
                    uintptr_t phrase=0;int32_t state=0,prerequisite=0;
                    if(!read_host(phrases+(size_t)k*sizeof(uintptr_t),&phrase,sizeof(phrase))||!phrase||
                       !read_host(phrase+SV_COMPUTED_PHRASE_FIELD_STATE,&state,sizeof(state))||
                       !read_host(phrase+SV_COMPUTED_PHRASE_FIELD_PREREQUISITE,&prerequisite,sizeof(prerequisite)))return;
                    yyjson_mut_arr_add_int(d,states,state);
                    yyjson_mut_arr_add_int(d,prerequisites,prerequisite);
                }
            }
        }
    }
    q->valid=true;
}
static int f0_readiness_request(Capture* before,yyjson_mut_val* root) {
    F0Readiness q={before,yyjson_mut_obj(before->doc),false};
    yyjson_mut_obj_add_val(before->doc,root,"f0Readiness",q.value);
    return api_sv_run_on_main_thread(f0_readiness_main,&q)&&q.valid?SV_OK:SV_ERR_NOT_READY;
}
typedef struct { Capture* capture; int track, ref; sv_group_ref_t* reference; } F0Target;
static void f0_target_main(void* raw) {
    F0Target* target=(F0Target*)raw;
    sv_track_t* track=api_sv_project_get_track(target->capture->project,target->track);
    if(track)target->reference=api_sv_track_get_group_ref(track,target->ref);
}
static int f0_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"f0");
    const char* keys[]={"track","ref","begin","end","step","capacity"};
    int64_t values[6];
    for(int i=0;i<6;i++){yyjson_val* v=yyjson_obj_get(query,keys[i]);if(!yyjson_is_int(v))return SV_ERR_INVALID_ARG;values[i]=yyjson_get_sint(v);}
    if(values[0]<0||values[0]>INT32_MAX||values[1]<0||values[1]>INT32_MAX||values[4]<INT32_MIN||values[4]>INT32_MAX||values[5]<0||values[5]>32)return SV_ERR_INVALID_ARG;
    F0Target target={before,(int)values[0],(int)values[1],NULL};
    if(!api_sv_run_on_main_thread(f0_target_main,&target)||!target.reference)return SV_ERR_NOT_READY;
    sv_project_t* project=before->project;sv_group_ref_t* reference=target.reference;
    const char* special=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(special&&!strcmp(special,"nullref"))reference=NULL;
    if(special&&!strcmp(special,"wrongref"))reference=(sv_group_ref_t*)project;
    sv_f0_sample_t samples[32],saved[32];memset(samples,0x5a,sizeof(samples));memcpy(saved,samples,sizeof(saved));size_t count=123456;
    int status=api_sv_acoustics_sample_f0(project,reference,values[2],values[3],(int32_t)values[4],samples,(size_t)values[5],&count);
    yyjson_mut_val* out=yyjson_mut_obj(before->doc),*points=yyjson_mut_arr(before->doc);yyjson_mut_obj_add_val(before->doc,root,"f0",out);yyjson_mut_obj_add_int(before->doc,out,"status",status);yyjson_mut_obj_add_uint(before->doc,out,"count",count);yyjson_mut_obj_add_bool(before->doc,out,"outputsUnchanged",count==123456&&!memcmp(samples,saved,sizeof(samples)));yyjson_mut_obj_add_val(before->doc,out,"samples",points);
    if(status==SV_OK){if(count>32)return SV_ERR_INTERNAL;for(size_t i=0;i<count;i++){yyjson_mut_val* row=yyjson_mut_obj(before->doc);yyjson_mut_arr_add_val(points,row);yyjson_mut_obj_add_sint(before->doc,row,"blick",samples[i].blick);yyjson_mut_obj_add_real(before->doc,row,"pitch",samples[i].pitch);yyjson_mut_obj_add_bool(before->doc,row,"hasVoice",samples[i].hasVoice);}}
    return SV_OK; /* the diagnostic completed; the C API status is recorded */
}
