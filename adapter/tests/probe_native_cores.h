/* Independent native cores on GUI. Audio uses a diagnostic source with the
 * exact verified AudioSource call ABI, never a live device or host stream. */
typedef struct {
    SvHostAudioDestroyFn destroy;
    SvHostPlaybackAudioInitFn initialize;
    SvHostAudioReleaseFn release;
} DiagnosticAudioVtable;
typedef struct {
    const DiagnosticAudioVtable* vtable;
    unsigned init_calls,release_calls,destroy_calls;
    int frames;double rate;DWORD thread;
} DiagnosticAudioSource;
static void diagnostic_audio_destroy(void* p,uint8_t flags) {
    (void)flags;((DiagnosticAudioSource*)p)->destroy_calls++;
}
static void diagnostic_audio_init(void* p,int frames,double rate) {
    DiagnosticAudioSource* s=p;s->init_calls++;s->frames=frames;s->rate=rate;s->thread=GetCurrentThreadId();
}
static void diagnostic_audio_release(void* p) {((DiagnosticAudioSource*)p)->release_calls++;}
typedef struct {Capture* capture;yyjson_mut_val* root;int status;} NativeCoreProbe;
static void native_cores_main(void* parameter) {
    NativeCoreProbe* p=parameter;Capture* c=p->capture;yyjson_mut_doc* d=c->doc;
    const DiagnosticAudioVtable table={diagnostic_audio_destroy,diagnostic_audio_init,diagnostic_audio_release};
    DiagnosticAudioSource source={.vtable=&table};
    yyjson_mut_val* result=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,p->root,"nativeCores",result);
    yyjson_mut_obj_add_uint(d,result,"gui",GetCurrentThreadId());
    void* wrapper=((SvHostAllocateFn)SV_VA_HOST_OPERATOR_NEW)(SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES);
    if(!wrapper){p->status=SV_ERR_INTERNAL;return;}
    void* constructed=((SvHostPlaybackAudioCtorFn)SV_VA_PLAYBACK_AUDIO_CTOR)(wrapper,&source,0,2);
    bool valid=constructed==wrapper&&*(uintptr_t*)wrapper==SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE;
    ((SvHostPlaybackAudioRatioFn)SV_VA_PLAYBACK_AUDIO_RATIO)(wrapper,-1.0);
    double ratio=*(double*)((char*)wrapper+SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO);
    yyjson_mut_obj_add_real(d,result,"negativeRatio",ratio);valid=valid&&ratio==0.0;
    ratio=48000.0/44100.0;
    ((SvHostPlaybackAudioRatioFn)SV_VA_PLAYBACK_AUDIO_RATIO)(wrapper,ratio);
    uintptr_t* vtable=*(uintptr_t**)wrapper;
    ((SvHostPlaybackAudioInitFn)vtable[SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT])(wrapper,441,44100.0);
    yyjson_mut_obj_add_uint(d,result,"initializeCalls",source.init_calls);
    yyjson_mut_obj_add_int(d,result,"sourceFrames",source.frames);
    yyjson_mut_obj_add_real(d,result,"sourceRate",source.rate);
    yyjson_mut_obj_add_uint(d,result,"sourceThread",source.thread);
    valid=valid&&source.init_calls==1&&source.frames==480&&source.rate==ratio*44100.0&&source.thread==GetCurrentThreadId();
    ((SvHostAudioReleaseFn)vtable[SV_PLAYBACK_AUDIO_WRAPPER_SLOT_RELEASE])(wrapper);
    ((SvHostAudioDestroyFn)vtable[SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY])(wrapper,1);
    yyjson_mut_obj_add_uint(d,result,"releaseCalls",source.release_calls);
    yyjson_mut_obj_add_uint(d,result,"sourceDestroyCalls",source.destroy_calls);
    valid=valid&&source.release_calls==1&&source.destroy_calls==0;
    /* Read-only raw cores use attached typed objects; their addresses and
     * ownership never escape the GUI callback. */
    sv_track_t* track=api_sv_project_get_track(c->project,6);
    sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,1):NULL;
    sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;
    if(!group){p->status=SV_ERR_NOT_READY;return;}
    void* root=((SvHostNestedRootLookupFn)SV_VA_NESTED_ROOT_LOOKUP)(group);
    yyjson_mut_obj_add_uint(d,result,"root",(uintptr_t)root);yyjson_mut_obj_add_uint(d,result,"project",(uintptr_t)c->project);
    valid=valid&&root==c->project;
    void* axis=(char*)c->project+SV_PROJECT_FIELD_TIMEAXIS;
    int64_t blick=((SvHostBlickFromSecondsFn)SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE)(axis,1.25);
    yyjson_mut_obj_add_sint(d,result,"blickAt1_25",blick);
    CurveHandle curve={.project=c->project,.query=c->automation_query};curve_open_main(&curve);
    int status=curve.status;SvThunkVar clone={0},ignored={0};
    const SvThunkTableEntry* clone_entry=curve_eval_entry("Automation.clone",0),*clear_entry=curve_eval_entry("Automation.removeAll",0);
    if(status==SV_OK&&(!clone_entry||!clear_entry))status=SV_ERR_INTERNAL;
    if(status==SV_OK)status=sv_thunk_invoke((void*)clone_entry->table,&curve.owned,NULL,0,&clone);
    if(status==SV_OK)status=sv_thunk_invoke((void*)clear_entry->table,&clone,NULL,0,&ignored);
    int cleanup=sv_thunk_native_release(&ignored);if(status==SV_OK)status=cleanup;
    sv_automation_t* raw=status==SV_OK?sv_thunk_probe_wrapper((void*)clone.value):NULL;
    if(status==SV_OK&&!raw)status=SV_ERR_INTERNAL;
    if(status==SV_OK) {
        uint8_t added=((SvHostAutomationAddFn)SV_VA_AUTO_ADD_NATIVE)(raw,123456789,0.25f,0);
        sv_auto_point_t point={0};int count=api_sv_automation_get_points_count(raw);
        status=api_sv_automation_get_point(raw,0,&point);
        yyjson_mut_obj_add_bool(d,result,"detachedAdd",added!=0);yyjson_mut_obj_add_int(d,result,"detachedCount",count);
        yyjson_mut_obj_add_sint(d,result,"detachedBlick",point.blick);yyjson_mut_obj_add_real(d,result,"detachedValue",point.value);
        valid=valid&&added&&count==1&&status==SV_OK&&point.blick==123456789&&point.value==0.25;
    }
    cleanup=sv_thunk_native_release(&clone);if(status==SV_OK)status=cleanup;
    curve_close_main(&curve);if(status==SV_OK)status=curve.status;
    yyjson_mut_obj_add_bool(d,result,"valid",valid);p->status=status==SV_OK?(valid?SV_OK:SV_ERR_INTERNAL):status;
}
static int native_cores_request(Capture* c,yyjson_mut_val* root) {
    NativeCoreProbe probe={c,root,SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(native_cores_main,&probe))return SV_ERR_NOT_READY;
    return probe.status;
}
