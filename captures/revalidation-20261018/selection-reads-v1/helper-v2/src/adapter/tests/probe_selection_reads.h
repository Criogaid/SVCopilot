/* build131585 selection-reads-v1/static-replay-v1: official closures only for
 * selection operations. Borrowed INT64 input lives through synchronous call;
 * native ARRAY/OBJECT results stay owned until their children are inspected.
 * No raw selection/model writes. Optional core-only no-shift stage is closed
 * before clear/navigation; this is not the full GUI edit controller. */
typedef struct {
    Capture capture; yyjson_mut_val* out; yyjson_mut_val* calls;
    SvThunkVar selection; uintptr_t raw; sv_note_group_t* group; sv_group_ref_t* ref;
    int status;
} SelectionRead;
static int selection_invoke(SelectionRead* s,const char* method,const SvThunkVar* args,int count,SvThunkVar* result,yyjson_mut_val** record) {
    char name[128];snprintf(name,sizeof(name),"TrackInnerSelectionState.%s",method);
    const SvThunkTableEntry* entry=curve_eval_entry(name,count);yyjson_mut_doc* d=s->capture.doc;
    *record=yyjson_mut_obj(d);yyjson_mut_arr_add_val(s->calls,*record);text(d,*record,"method",name);
    yyjson_mut_obj_add_uint(d,*record,"gui",GetCurrentThreadId());
    int status=entry?sv_thunk_invoke((void*)entry->table,&s->selection,args,count,result):SV_ERR_UNSUPPORTED;
    yyjson_mut_obj_add_int(d,*record,"invokeStatus",status);yyjson_mut_obj_add_uint(d,*record,"tag",result->tag);return status;
}
static int selection_release(SelectionRead* s,SvThunkVar* value,yyjson_mut_val* record,int status) {
    int cleanup=sv_thunk_native_release(value);yyjson_mut_obj_add_int(s->capture.doc,record,"releaseStatus",cleanup);
    return status==SV_OK?cleanup:status;
}
static int selection_bool(SelectionRead* s,const char* method,bool* value) {
    SvThunkVar result={0};yyjson_mut_val* record;int status=selection_invoke(s,method,NULL,0,&result,&record);
    if(status==SV_OK){if(result.tag!=SV_THUNK_TAG_BOOL)status=SV_ERR_INTERNAL;else{*value=sv_thunk_bool_value(&result);yyjson_mut_obj_add_bool(s->capture.doc,record,"value",*value);}}
    return selection_release(s,&result,record,status);
}
static int selection_note(SelectionRead* s,const char* method,int index,bool boolean) {
    sv_note_t* note=api_sv_note_group_get_note(s->group,index);if(!note)return SV_ERR_NOT_READY;
    SvThunkVar arg={0},result={0};int status=sv_thunk_wrap_object(&arg,note);if(status!=SV_OK)return status;
    yyjson_mut_val* record;status=selection_invoke(s,method,&arg,1,&result,&record);
    yyjson_mut_obj_add_int(s->capture.doc,record,"noteIndex",index);
    if(status==SV_OK){if(result.tag!=(boolean?SV_THUNK_TAG_BOOL:SV_THUNK_TAG_VOID))status=SV_ERR_INTERNAL;else if(boolean)yyjson_mut_obj_add_bool(s->capture.doc,record,"value",sv_thunk_bool_value(&result));}
    return selection_release(s,&result,record,status);
}
static int selection_points(SelectionRead* s,const char* method,const int64_t* keys,int count) {
    if(count<0||count>4)return SV_ERR_INVALID_ARG;
    SvThunkVar children[4]={0},saved[4]={0};for(int i=0;i<count;i++)children[i]=(SvThunkVar){SV_THUNK_TAG_INT64,(uint64_t)keys[i]};memcpy(saved,children,sizeof(children));
    SvThunkBorrowedArray input={SV_VA_VAR_ARRAY_VTABLE,0,0,count?(uintptr_t)children:0,count,count},before=input;
    const char* type=yyjson_get_str(yyjson_obj_get(s->capture.automation_query,"type"));
    SvThunkVar args[2]={{SV_THUNK_TAG_STRING,(uintptr_t)type},{SV_THUNK_TAG_ARRAY,(uintptr_t)&input}},result={0};
    void* access=((SvHostVarArrayAccessFn)*(uintptr_t*)(args[1].tag+SV_VAR_TAG_TO_ARRAY_OFFSET))(&args[1].value);
    if(access!=&input.elements)return SV_ERR_INTERNAL;
    yyjson_mut_val* record;int status=selection_invoke(s,method,args,2,&result,&record);
    yyjson_mut_obj_add_bool(s->capture.doc,record,"arrayAdmission",true);
    yyjson_mut_val* values=yyjson_mut_arr(s->capture.doc);yyjson_mut_obj_add_val(s->capture.doc,record,"inputKeys",values);for(int i=0;i<count;i++)yyjson_mut_arr_add_sint(s->capture.doc,values,keys[i]);
    bool stable=!memcmp(&input,&before,sizeof(input))&&!memcmp(children,saved,sizeof(children));yyjson_mut_obj_add_bool(s->capture.doc,record,"inputStable",stable);
    if(status==SV_OK&&(result.tag!=SV_THUNK_TAG_VOID||!stable))status=SV_ERR_INTERNAL;
    return selection_release(s,&result,record,status);
}
static bool selection_sets(SelectionRead* s,yyjson_mut_val* phase,const char* key) {
    uintptr_t data=0;int32_t count=0;yyjson_mut_doc* d=s->capture.doc;
    if(!read_host(s->raw+SV_SELECTION_FIELD_POINT_SETS,&data,sizeof(data))||!read_host(s->raw+SV_SELECTION_FIELD_SET_COUNT,&count,sizeof(count))||count<0||count>128)return false;
    yyjson_mut_val* sets=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,phase,key,sets);
    for(int i=0;i<count;i++) {
        uintptr_t set=0,suffix=0;uint32_t type=0;SvHostBlickKeyArray keys={0};char text_value[256];size_t n=0;
        if(!read_host(data+(size_t)i*sizeof(uintptr_t),&set,sizeof(set))||!set||!read_host(set+SV_POINT_SET_FIELD_TYPE,&type,sizeof(type))||!read_host(set+SV_POINT_SET_FIELD_SUFFIX,&suffix,sizeof(suffix))||!suffix||!read_host(set+SV_POINT_SET_FIELD_KEYS,&keys,sizeof(keys))||keys.count<0||keys.count>512||keys.capacity<keys.count)return false;
        for(;n<sizeof(text_value);n++){if(!read_host(suffix+n,&text_value[n],1))return false;if(!text_value[n])break;}if(n==sizeof(text_value))return false;
        yyjson_mut_val* item=yyjson_mut_obj(d),*values=yyjson_mut_arr(d);yyjson_mut_arr_add_val(sets,item);yyjson_mut_obj_add_uint(d,item,"type",type);text(d,item,"suffix",text_value);yyjson_mut_obj_add_uint(d,item,"raw",set);yyjson_mut_obj_add_val(d,item,"keys",values);
        for(int j=0;j<keys.count;j++){int64_t value;if(!read_host((uintptr_t)keys.data+(size_t)j*sizeof(value),&value,sizeof(value)))return false;yyjson_mut_arr_add_sint(d,values,value);}
    }
    return true;
}
static bool selection_phase(SelectionRead* s,uintptr_t curve,yyjson_mut_val* phases,const char* name) {
    Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;yyjson_mut_val* phase=yyjson_mut_obj(d);yyjson_mut_arr_add_val(phases,phase);text(d,phase,"phase",name);yyjson_mut_obj_add_uint(d,phase,"gui",GetCurrentThreadId());
    uintptr_t handle=0,token=0,cell=0,bound=0;int32_t alive=0;
    if(!read_host(s->raw+SV_SELECTION_FIELD_REF_HANDLE,&handle,sizeof(handle))||!handle||!read_host(handle+SV_THUNK_HANDLE_FIELD_TOKEN,&token,sizeof(token))||!token||!read_host(token+SV_THUNK_TOKEN_FIELD_ALIVE,&alive,sizeof(alive))||!alive||!read_host(handle+SV_THUNK_HANDLE_FIELD_CELL,&cell,sizeof(cell))||!cell||!read_host(cell,&bound,sizeof(bound))||bound!=(uintptr_t)s->ref)return false;
    yyjson_mut_obj_add_uint(d,phase,"boundRef",bound);yyjson_mut_obj_add_uint(d,phase,"weakTokenAlive",alive);
    const char* bools[]={"hasSelectedNotes","hasSelectedContent","hasUnfinishedEdits"};for(int i=0;i<3;i++){bool value=false;if(selection_bool(s,bools[i],&value)!=SV_OK)return false;yyjson_mut_obj_add_bool(d,phase,bools[i],value);}
    if(!selection_sets(s,phase,"setsBeforeGetter"))return false;
    for(int kind=0;kind<2;kind++) {
        const char* type=yyjson_get_str(yyjson_obj_get(c->automation_query,"type"));SvThunkVar argument={SV_THUNK_TAG_STRING,(uintptr_t)type},owner={0};yyjson_mut_val* record;
        int status=selection_invoke(s,kind?"getSelectedPoints":"getSelectedNotes",kind?&argument:NULL,kind?1:0,&owner,&record);
        SvThunkBorrowedArray array={0};if(status==SV_OK&&(owner.tag!=SV_THUNK_TAG_ARRAY||!read_host(owner.value,&array,sizeof(array))||array.vt!=SV_VA_VAR_ARRAY_VTABLE||array.count<0||array.count>512||array.capacity<array.count))status=SV_ERR_INTERNAL;
        yyjson_mut_val* values=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,phase,kind?"points":"notes",values);
        uintptr_t note_data=0;int32_t note_count=0;
        if(!kind&&(!read_host(s->raw+SV_SELECTION_FIELD_NOTES+SV_NOTE_SELECTION_FIELD_DATA,&note_data,sizeof(note_data))||!read_host(s->raw+SV_SELECTION_FIELD_NOTES+SV_NOTE_SELECTION_FIELD_COUNT,&note_count,sizeof(note_count))||note_count!=array.count))status=SV_ERR_INTERNAL;
        for(int i=0;status==SV_OK&&i<array.count;i++) {
            SvThunkVar child={0};if(!read_host(array.elements+(size_t)i*sizeof(child),&child,sizeof(child))){status=SV_ERR_INTERNAL;break;}
            if(kind){if(child.tag!=SV_THUNK_TAG_INT64){status=SV_ERR_INTERNAL;break;}yyjson_mut_arr_add_sint(d,values,(int64_t)child.value);}
            else {
                uintptr_t actual=child.tag==SV_THUNK_TAG_OBJECT?(uintptr_t)sv_thunk_probe_wrapper((void*)child.value):0,canonical=0;
                if(!actual||!read_host(note_data+(size_t)i*sizeof(uintptr_t),&canonical,sizeof(canonical))||actual!=canonical){status=SV_ERR_INTERNAL;break;}
                int index=-1;for(int j=0;j<api_sv_note_group_get_num_notes(s->group);j++)if((uintptr_t)api_sv_note_group_get_note(s->group,j)==actual){index=j;break;}
                if(index<0){status=SV_ERR_INTERNAL;break;}sv_note_t* note=(sv_note_t*)actual;yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_arr_add_val(values,item);
                yyjson_mut_obj_add_int(d,item,"index",index);yyjson_mut_obj_add_uint(d,item,"raw",actual);yyjson_mut_obj_add_uint(d,item,"canonical",canonical);yyjson_mut_obj_add_int(d,item,"pitch",api_sv_note_get_pitch(note));yyjson_mut_obj_add_sint(d,item,"onset",api_sv_note_get_onset(note));yyjson_mut_obj_add_sint(d,item,"duration",api_sv_note_get_duration(note));text(d,item,"lyrics",api_sv_note_get_lyrics(note));
            }
        }
        if(selection_release(s,&owner,record,status)!=SV_OK)return false;
    }
    yyjson_mut_val* trees=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,phase,"trees",trees);
    return selection_sets(s,phase,"setsAfterGetter")&&transient_tree(c,curve,SV_AUTO_FIELD_BASE_TREE,trees,"base")&&transient_tree(c,curve,SV_AUTO_FIELD_OVERLAY_TREE,trees,"selected")&&transient_tree(c,curve,SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE,trees,"original")&&transient_tree(c,curve,SV_AUTO_FIELD_WORKING_TREE,trees,"working")&&history_read(c,phase);
}
static void selection_reads_main(void* parameter) {
    SelectionRead* s=parameter;Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;int status=SV_OK;
    bool owned=!api_sv_session_is_active(),staged=false,applied=false,have_selection=false;sv_editor_t* editor=api_sv_get_main_editor();sv_group_ref_t* previous=editor?api_sv_editor_get_current_group(editor):NULL;
    yyjson_mut_val* phases=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"phases",phases);s->calls=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"calls",s->calls);
    yyjson_mut_obj_add_uint(d,s->out,"previousRef",(uintptr_t)previous);yyjson_mut_obj_add_uint(d,s->out,"gui",GetCurrentThreadId());
    if(!editor||!previous||!owned){s->status=SV_ERR_NOT_READY;return;}
    status=api_sv_session_begin();if(status==SV_OK)status=api_sv_session_wire();g_sessionEnv=api_sv_session_env();
    CurveHandle curve={.project=c->project,.query=c->automation_query};if(status==SV_OK){curve_open_main(&curve);status=curve.status;}
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"ref"));
    sv_track_t* track=status==SV_OK?api_sv_project_get_track(c->project,ti):NULL;s->ref=track?api_sv_track_get_group_ref(track,ri):NULL;s->group=s->ref?api_sv_group_ref_get_target(s->ref):NULL;
    int64_t keys[4]={0};if(status==SV_OK&&(!s->group||api_sv_note_group_get_num_notes(s->group)<3||api_sv_automation_get_points_count(curve.curve)!=4))status=SV_ERR_NOT_READY;
    for(int i=0;status==SV_OK&&i<4;i++){sv_auto_point_t p={0};status=api_sv_automation_get_point(curve.curve,i,&p);if(status==SV_OK)keys[i]=p.blick;}
    if(status==SV_OK)status=api_sv_editor_set_current_group(editor,s->ref);
    g_sessionEnv=api_sv_session_env();
    if(status==SV_OK&&api_sv_editor_get_current_group(editor)!=s->ref)status=SV_ERR_INTERNAL;
    if(status==SV_OK) {
        const SvThunkTableEntry* entry=curve_eval_entry("MainEditorView.getSelection",0);SvThunkVar self={0};status=entry?sv_thunk_wrap_object(&self,editor):SV_ERR_UNSUPPORTED;
        if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&s->selection);
        s->raw=s->selection.tag==SV_THUNK_TAG_OBJECT?(uintptr_t)sv_thunk_probe_wrapper((void*)s->selection.value):0;
        uintptr_t vt=0;have_selection=s->raw==(uintptr_t)editor+SV_EDITOR_FIELD_SELECTION&&read_host(s->raw,&vt,sizeof(vt))&&vt==SV_VT_TRACK_SELECTION;
        yyjson_mut_obj_add_uint(d,s->out,"selectionTag",s->selection.tag);yyjson_mut_obj_add_uint(d,s->out,"selectionRaw",s->raw);yyjson_mut_obj_add_uint(d,s->out,"editor",(uintptr_t)editor);yyjson_mut_obj_add_uint(d,s->out,"selectionVtable",vt);yyjson_mut_obj_add_uint(d,s->out,"targetRef",(uintptr_t)s->ref);
        if(!have_selection)status=SV_ERR_INTERNAL;
    }
#define SEL_PHASE(name) do {if(status==SV_OK&&!selection_phase(s,(uintptr_t)curve.curve,phases,name))status=SV_ERR_INTERNAL;} while(0)
    bool value=false;if(status==SV_OK){status=selection_bool(s,"hasSelectedContent",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    if(status==SV_OK){status=selection_bool(s,"hasUnfinishedEdits",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    SEL_PHASE("empty");
    if(status==SV_OK)status=selection_note(s,"selectNote",0,false);
    SEL_PHASE("note0");
    if(status==SV_OK)status=selection_note(s,"selectNote",2,false);
    SEL_PHASE("notes02");
    if(status==SV_OK)status=selection_note(s,"selectNote",0,false);
    SEL_PHASE("notesDuplicate");
    if(status==SV_OK)status=selection_note(s,"unselectNote",0,true);
    SEL_PHASE("note2");
    if(status==SV_OK)status=selection_bool(s,"clearNotes",&value);
    SEL_PHASE("notesCleared");
    int64_t two[2]={keys[0],keys[3]},rest[2]={keys[1],keys[2]};
    if(status==SV_OK)status=selection_points(s,"selectPoints",two,2);
    SEL_PHASE("points2");
    if(status==SV_OK)status=selection_points(s,"selectPoints",two,2);
    SEL_PHASE("pointsDuplicate");
    SvHostBlickKeyArray header={two,2,2},saved=header;int64_t original[2]={two[0],two[1]};
    if(status==SV_OK)status=api_sv_project_new_undo_record(c->project);
    if(status==SV_OK){((SvHostAutomationStageFn)SV_VA_AUTO_STAGE_SELECTED)(curve.curve,&header);staged=true;}
    SEL_PHASE("pointsPending");
    if(staged){((SvHostAutomationCommitFn)SV_VA_AUTO_COMMIT_SELECTED)(curve.curve);staged=false;applied=true;}
    SEL_PHASE("pointsCommitted");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"noShiftUndo",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    SEL_PHASE("pointsUndo");
    if(status==SV_OK)status=selection_points(s,"selectPoints",rest,2);
    SEL_PHASE("points4");
    if(status==SV_OK)status=selection_points(s,"unselectPoints",keys,1);
    SEL_PHASE("points3");
    if(status==SV_OK)status=selection_note(s,"selectNote",0,false);
    SEL_PHASE("mixed");
    if(have_selection){int safe=selection_bool(s,"hasUnfinishedEdits",&value);if(safe==SV_OK&&!value)safe=selection_bool(s,"clearAll",&value);else if(safe==SV_OK)safe=SV_ERR_NOT_READY;if(status==SV_OK)status=safe;}
    SEL_PHASE("cleared");
    yyjson_mut_obj_add_bool(d,s->out,"borrowedStageStable",!memcmp(&header,&saved,sizeof(header))&&!memcmp(two,original,sizeof(two)));yyjson_mut_obj_add_bool(d,s->out,"appliedAfterCleanup",applied);
    if(have_selection){int restore=api_sv_editor_set_current_group(editor,previous);yyjson_mut_obj_add_int(d,s->out,"restoreNavigationStatus",restore);yyjson_mut_obj_add_bool(d,s->out,"navigationRestored",api_sv_editor_get_current_group(editor)==previous);if(status==SV_OK)status=restore;}
    int cleanup=sv_thunk_native_release(&s->selection);yyjson_mut_obj_add_int(d,s->out,"selectionReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    curve_close_main(&curve);if(status==SV_OK)status=curve.status;
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}s->status=status;
#undef SEL_PHASE
}
static int selection_reads(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query)return SV_ERR_INVALID_ARG;
    SelectionRead s={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"selection",s.out);
    return api_sv_run_on_main_thread(selection_reads_main,&s)?s.status:SV_ERR_NOT_READY;
}
