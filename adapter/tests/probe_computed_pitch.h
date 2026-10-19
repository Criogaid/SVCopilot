/* Exported C sampler from the worker; resolve the live reference on GUI. */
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
