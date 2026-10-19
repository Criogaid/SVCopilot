/* Owned SDK factory Note; no raw writes or private destructor calls. All raw
 * model/getter work is synchronous GUI work, with no Note held across undo. */
typedef struct { Capture* capture;yyjson_mut_val* out;const char* mode;DWORD gui;int status,end; } AttrDetached;
static int attr_detached_record(AttrDetached* c,sv_note_t* note,const char* key) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,c->out,key,out);
    note_values(d,out,note);uintptr_t provider=0;
    if(!read_host((uintptr_t)note+SV_NESTED_FIELD_INDEX_PROVIDER,&provider,sizeof(provider))||!attr_state_note(c->capture,out,note,"raw"))return SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,out,"provider",provider);
    int status=attr_official_result(c->capture,note,out);yyjson_mut_obj_add_int(d,out,"getterStatus",status);
    if(status==SV_OK&&!history_read(c->capture,out))status=SV_ERR_NOT_READY;
    return status;
}
static int attr_detached_set(AttrDetached* c,sv_note_t* note) {
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"Note.setAttributes")){entry=&sv_thunk_tables[i];break;}
    if(!sv_thunk_arity_is_exact(entry,1))return SV_ERR_UNSUPPORTED;
    AttributeInput input;bool built=attr_input_build(&input,"full");int status=built?SV_OK:SV_ERR_NOT_READY;
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* info=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,c->out,"setter",info);
    if(built) {
        AttributeInput retained=input;SvThunkVar self={0},argument={SV_THUNK_TAG_OBJECT,(uintptr_t)&input.nodes[0]},result={0};
        g_sessionEnv=api_sv_session_env();status=sv_thunk_wrap_object(&self,note);
        if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,&argument,1,&result);
        yyjson_mut_obj_add_uint(d,info,"resultTag",result.tag);if(status==SV_OK&&result.tag!=SV_THUNK_TAG_VOID)status=SV_ERR_INTERNAL;
        int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(d,info,"resultCleanupStatus",cleanup);if(status==SV_OK)status=cleanup;
        yyjson_mut_obj_add_bool(d,info,"inputUnchanged",!memcmp(&retained,&input,sizeof(input)));
    }
    attr_input_clear(&input);yyjson_mut_obj_add_uint(d,info,"keysCreated",input.keys_created);yyjson_mut_obj_add_uint(d,info,"keysReleased",input.keys_released);
    yyjson_mut_obj_add_uint(d,info,"stringsCreated",input.strings_created);yyjson_mut_obj_add_uint(d,info,"stringsReleased",input.strings_released);
    memset(&input,0xa5,sizeof(input));yyjson_mut_obj_add_bool(d,info,"inputPoisoned",true);yyjson_mut_obj_add_int(d,info,"status",status);return status;
}
static void attr_detached_main(void* parameter) {
    AttrDetached* c=parameter;Capture* cap=c->capture;yyjson_mut_doc* d=cap->doc;yyjson_mut_val* out=c->out;
    c->gui=GetCurrentThreadId();c->status=SV_ERR_NOT_READY;c->end=SV_OK;
    if(api_sv_session_is_active())return;
    c->status=api_sv_session_end();yyjson_mut_obj_add_int(d,out,"resetStatus",c->status);
    yyjson_mut_obj_add_uint(d,out,"envAfterReset",(uintptr_t)api_sv_session_env());
    if(c->status!=SV_OK)return;
    c->status=api_sv_session_begin();if(c->status==SV_OK)c->status=api_sv_session_wire();
    bool inspect=!strcmp(c->mode,"inspect"),attach=!strcmp(c->mode,"attach"),write=attach||!strcmp(c->mode,"discard");
    sv_note_t* note=NULL;sv_note_group_t* group=NULL;
    if(c->status==SV_OK) {
        sv_track_t* track=api_sv_project_get_track(cap->project,0);sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,0):NULL;
        group=ref?api_sv_group_ref_get_target(ref):NULL;if(!group)c->status=SV_ERR_NOT_READY;
    }
    int count=group?api_sv_note_group_get_num_notes(group):-1;yyjson_mut_obj_add_int(d,out,"mainCountBefore",count);
    if(c->status==SV_OK) {
        if(inspect) {
            if(count<0||count>1)c->status=SV_ERR_NOT_READY;
            else if(count) {note=api_sv_note_group_get_note(group,0);c->status=note?attr_detached_record(c,note,"observed"):SV_ERR_NOT_READY;}
        } else {
            if(count!=0)c->status=SV_ERR_NOT_READY;
            else {
                note=api_sv_note_create();yyjson_mut_obj_add_uint(d,out,"factoryNote",(uintptr_t)note);
                c->status=note?attr_detached_record(c,note,"default"):SV_ERR_NOT_READY;
            }
            if(write&&c->status==SV_OK) {
                c->status=api_sv_note_set_pitch(note,64.);
                if(c->status==SV_OK)c->status=api_sv_note_set_onset(note,0);
                if(c->status==SV_OK)c->status=api_sv_note_set_duration(note,705600000);
                if(c->status==SV_OK)c->status=api_sv_note_set_lyrics(note,"detached-ABI");
                if(c->status==SV_OK)c->status=api_sv_note_set_phonemes(note,"a");
                if(c->status==SV_OK)c->status=attr_detached_set(c,note);
                if(c->status==SV_OK)c->status=attr_detached_record(c,note,"configured");
            }
            if(attach&&c->status==SV_OK) {
                c->status=api_sv_note_group_add_note(group,note);yyjson_mut_obj_add_int(d,out,"addStatus",c->status);
                if(c->status==SV_OK)c->status=attr_detached_record(c,note,"attached");
            }
        }
    }
    yyjson_mut_obj_add_int(d,out,"mainCountAfter",group?api_sv_note_group_get_num_notes(group):-1);
    c->end=api_sv_session_end();yyjson_mut_obj_add_uint(d,out,"envAfterEnd",(uintptr_t)api_sv_session_env());
    yyjson_mut_obj_add_bool(d,out,"activeAfterEnd",api_sv_session_is_active());g_sessionEnv=NULL;
}
static int attr_detached(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    const char* mode=yyjson_get_str(yyjson_obj_get(request,"detachedMode"));
    if(!mode||(strcmp(mode,"read")&&strcmp(mode,"discard")&&strcmp(mode,"attach")&&strcmp(mode,"inspect")))return SV_ERR_INVALID_ARG;
    yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"attributeDetached",out);text(d,out,"mode",mode);
    yyjson_mut_obj_add_int(d,out,"commitsBefore",api_sv_session_commit_count());
    AttrDetached c={.capture=capture,.out=out,.mode=mode,.status=SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(attr_detached_main,&c))c.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_int(d,out,"status",c.status);yyjson_mut_obj_add_int(d,out,"endStatus",c.end);yyjson_mut_obj_add_uint(d,out,"gui",c.gui);
    yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());return c.status==SV_OK?c.end:c.status;
}
