/* STATIC build131585 note-selection-transient-v1/static-replay-v2.
 * Official selection, then verified native non-resize prepare/move/commit.
 * All model changes are host-owned on GUI; no hooks or raw field writes.
 * Read canonical/clone/original storage while the real model owners live. */
static bool ns_values(Capture* c,uintptr_t note,yyjson_mut_val* parent,const char* key) {
    int32_t pitch=0;int64_t onset=0,duration=0;
    if(!read_host(note+SV_NOTE_FIELD_PITCH,&pitch,sizeof(pitch))||!read_host(note+SV_NOTE_FIELD_ONSET,&onset,sizeof(onset))||!read_host(note+SV_NOTE_FIELD_DURATION,&duration,sizeof(duration)))return false;
    yyjson_mut_val* v=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,parent,key,v);yyjson_mut_obj_add_int(c->doc,v,"pitch",pitch);yyjson_mut_obj_add_sint(c->doc,v,"onset",onset);yyjson_mut_obj_add_sint(c->doc,v,"duration",duration);return true;
}
static bool ns_phase(SelectionRead* s,uintptr_t curve,yyjson_mut_val* phases,const char* name) {
    if(!selection_phase(s,curve,phases,name))return false;
    Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;yyjson_mut_val* phase=yyjson_mut_arr_get(phases,yyjson_mut_arr_size(phases)-1),*notes=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,phase,"allNotes",notes);
    int32_t pending=-1,children=-1,track_pending=-1;uintptr_t ns=s->raw+SV_SELECTION_FIELD_NOTES,originals=0,left=0,right=0;int32_t count=-1;
    sv_track_t* track=api_sv_project_get_track(c->project,(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")));
    if(!track||!read_host((uintptr_t)s->group+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending))||!read_host((uintptr_t)s->group+SV_GROUP_FIELD_CHILD_SNAPSHOTS,&children,sizeof(children))||!read_host((uintptr_t)track+SV_TRACK_FIELD_UNFINISHED_EDITS,&track_pending,sizeof(track_pending))||!read_host(ns+SV_NOTE_SELECTION_FIELD_ORIGINALS,&originals,sizeof(originals))||!read_host(ns+SV_NOTE_SELECTION_FIELD_ORIGINAL_COUNT,&count,sizeof(count))||count<0||count>128||!read_host(ns+SV_NOTE_SELECTION_FIELD_ADJACENT_LEFT,&left,sizeof(left))||!read_host(ns+SV_NOTE_SELECTION_FIELD_ADJACENT_RIGHT,&right,sizeof(right)))return false;
    yyjson_mut_obj_add_int(d,phase,"notesPending",pending);yyjson_mut_obj_add_int(d,phase,"controlsPending",children);yyjson_mut_obj_add_int(d,phase,"trackPending",track_pending);yyjson_mut_obj_add_uint(d,phase,"adjacentLeft",left);yyjson_mut_obj_add_uint(d,phase,"adjacentRight",right);yyjson_mut_obj_add_uint(d,phase,"originalStorage",originals);
    yyjson_mut_val* copies=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,phase,"originalNotes",copies);
    for(int i=0;i<count;i++){uintptr_t at=originals+(size_t)i*SV_NOTE_SELECTION_ORIGINAL_BYTES;yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_arr_add_val(copies,item);yyjson_mut_obj_add_uint(d,item,"raw",at);if(!ns_values(c,at,item,"canonical"))return false;}
    for(int i=0;i<api_sv_note_group_get_num_notes(s->group);i++) {
        sv_note_t* note=api_sv_note_group_get_note(s->group,i);if(!note)return false;uintptr_t raw=(uintptr_t)note,clone=0;uint8_t active=255;int64_t saved_onset=0,saved_duration=0;
        if(!read_host(raw+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||!read_host(raw+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active))||!read_host(raw+SV_NOTE_FIELD_SNAPSHOT_ONSET,&saved_onset,sizeof(saved_onset))||!read_host(raw+SV_NOTE_FIELD_SNAPSHOT_DURATION,&saved_duration,sizeof(saved_duration)))return false;
        yyjson_mut_val* item=yyjson_mut_obj(d),*sdk=yyjson_mut_obj(d),*official=yyjson_mut_obj(d);yyjson_mut_arr_add_val(notes,item);yyjson_mut_obj_add_int(d,item,"index",i);yyjson_mut_obj_add_uint(d,item,"raw",raw);yyjson_mut_obj_add_uint(d,item,"clone",clone);yyjson_mut_obj_add_uint(d,item,"timeActive",active);yyjson_mut_obj_add_sint(d,item,"savedOnset",saved_onset);yyjson_mut_obj_add_sint(d,item,"savedDuration",saved_duration);
        if(!ns_values(c,raw,item,"canonical"))return false;
        if(clone){void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)((void*)clone,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE,0);yyjson_mut_obj_add_uint(d,item,"cloneTyped",(uintptr_t)typed);if(typed!=(void*)clone||!ns_values(c,clone,item,"cloneCanonical"))return false;}
        yyjson_mut_obj_add_val(d,item,"sdk",sdk);yyjson_mut_obj_add_real(d,sdk,"pitch",api_sv_note_get_pitch(note));yyjson_mut_obj_add_sint(d,sdk,"onset",api_sv_note_get_onset(note));yyjson_mut_obj_add_sint(d,sdk,"duration",api_sv_note_get_duration(note));yyjson_mut_obj_add_val(d,item,"official",official);
        SvThunkVar self={0};if(sv_thunk_wrap_object(&self,note)!=SV_OK)return false;
        const char* names[]={"Note.getPitch","Note.getOnset","Note.getDuration"},*keys[]={"pitch","onset","duration"};
        for(int j=0;j<3;j++) {
            const SvThunkTableEntry* entry=curve_eval_entry(names[j],0);if(!entry)return false;SvThunkVar result={0};int status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&result);
            yyjson_mut_val* record=yyjson_mut_obj(d);yyjson_mut_arr_add_val(s->calls,record);text(d,record,"method",names[j]);yyjson_mut_obj_add_int(d,record,"noteIndex",i);yyjson_mut_obj_add_uint(d,record,"gui",GetCurrentThreadId());yyjson_mut_obj_add_int(d,record,"invokeStatus",status);yyjson_mut_obj_add_uint(d,record,"tag",result.tag);
            if(status==SV_OK){if(result.tag!=(j?SV_THUNK_TAG_INT64:SV_THUNK_TAG_NUMBER))status=SV_ERR_INTERNAL;else yyjson_mut_obj_add_sint(d,official,keys[j],j?(int64_t)result.value:sv_thunk_number_value(&result));}
            if(selection_release(s,&result,record,status)!=SV_OK)return false;
        }
    }
    return true;
}
static void note_selection_transient_main(void* parameter) {
    SelectionRead* s=parameter;Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;yyjson_val* indices=yyjson_obj_get(c->automation_query,"noteIndices");size_t selected=yyjson_arr_size(indices);
    int status=SV_ERR_INVALID_ARG,chosen[2]={0};if(!yyjson_is_arr(indices)||selected<1||selected>2){s->status=status;return;}
    for(size_t i=0;i<selected;i++){yyjson_val* value=yyjson_arr_get(indices,i);if(!yyjson_is_int(value)||yyjson_get_sint(value)<0||yyjson_get_sint(value)>127||(i&&yyjson_get_sint(value)<=chosen[i-1])){s->status=status;return;}chosen[i]=(int)yyjson_get_sint(value);}
    bool owned=!api_sv_session_is_active(),prepared=false,applied=false,have_selection=false;sv_editor_t* editor=api_sv_get_main_editor();sv_group_ref_t* previous=editor?api_sv_editor_get_current_group(editor):NULL;
    s->calls=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"calls",s->calls);yyjson_mut_val* phases=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"phases",phases);yyjson_mut_obj_add_uint(d,s->out,"gui",GetCurrentThreadId());yyjson_mut_obj_add_uint(d,s->out,"previousRef",(uintptr_t)previous);
    if(!owned||!editor||!previous){s->status=SV_ERR_NOT_READY;return;}status=api_sv_session_begin();if(status==SV_OK)status=api_sv_session_wire();g_sessionEnv=api_sv_session_env();
    CurveHandle curve={.project=c->project,.query=c->automation_query};if(status==SV_OK){curve_open_main(&curve);status=curve.status;}
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"ref"));sv_track_t* track=status==SV_OK?api_sv_project_get_track(c->project,ti):NULL;s->ref=track?api_sv_track_get_group_ref(track,ri):NULL;s->group=s->ref?api_sv_group_ref_get_target(s->ref):NULL;
    if(status==SV_OK&&(!s->group||api_sv_note_group_get_num_notes(s->group)!=12))status=SV_ERR_NOT_READY;
    for(size_t i=0;status==SV_OK&&i<selected;i++) {
        sv_note_t* note=api_sv_note_group_get_note(s->group,chosen[i]);if(!note){status=SV_ERR_INVALID_ARG;break;}
        int64_t onset=api_sv_note_get_onset(note),duration=api_sv_note_get_duration(note);double pitch=api_sv_note_get_pitch(note);sv_note_t* next=api_sv_note_group_get_note(s->group,chosen[i]+1);
        if(onset<0||duration<=0||duration>INT64_MAX-64||onset>INT64_MAX-duration-64||pitch<0||pitch>125||(next&&onset+duration+32>=api_sv_note_get_onset(next)))status=SV_ERR_INVALID_ARG;
    }
    if(status==SV_OK)status=api_sv_editor_set_current_group(editor,s->ref);
    g_sessionEnv=api_sv_session_env();
    if(status==SV_OK&&api_sv_editor_get_current_group(editor)!=s->ref)status=SV_ERR_INTERNAL;
    if(status==SV_OK){const SvThunkTableEntry* entry=curve_eval_entry("MainEditorView.getSelection",0);SvThunkVar self={0};status=entry?sv_thunk_wrap_object(&self,editor):SV_ERR_UNSUPPORTED;if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&s->selection);s->raw=s->selection.tag==SV_THUNK_TAG_OBJECT?(uintptr_t)sv_thunk_probe_wrapper((void*)s->selection.value):0;uintptr_t vt=0;have_selection=s->raw==(uintptr_t)editor+SV_EDITOR_FIELD_SELECTION&&read_host(s->raw,&vt,sizeof(vt))&&vt==SV_VT_TRACK_SELECTION;if(!have_selection)status=SV_ERR_INTERNAL;yyjson_mut_obj_add_uint(d,s->out,"selectionRaw",s->raw);yyjson_mut_obj_add_uint(d,s->out,"editor",(uintptr_t)editor);yyjson_mut_obj_add_uint(d,s->out,"selectionTag",s->selection.tag);yyjson_mut_obj_add_uint(d,s->out,"selectionVtable",vt);yyjson_mut_obj_add_uint(d,s->out,"targetRef",(uintptr_t)s->ref);}
    bool value=false;if(status==SV_OK){status=selection_bool(s,"hasSelectedContent",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    if(status==SV_OK){status=selection_bool(s,"hasUnfinishedEdits",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    for(size_t i=0;status==SV_OK&&i<selected;i++)status=selection_note(s,"selectNote",chosen[i],false);
#define NS_PHASE(name) do {if(status==SV_OK&&!ns_phase(s,(uintptr_t)curve.curve,phases,name))status=SV_ERR_INTERNAL;} while(0)
    NS_PHASE("selected");
    if(status==SV_OK) {
        yyjson_mut_val* phase=yyjson_mut_arr_get(phases,yyjson_mut_arr_size(phases)-1),*all=yyjson_mut_obj_get(phase,"allNotes");
        /* Original-copy storage is owned cache; prepare clears/rebuilds it.
         * Its retained count alone does not mean an active model snapshot. */
        if(yyjson_mut_get_int(yyjson_mut_obj_get(phase,"notesPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"controlsPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"trackPending"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentLeft"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentRight")))status=SV_ERR_NOT_READY;
        for(size_t i=0;status==SV_OK&&i<yyjson_mut_arr_size(all);i++){yyjson_mut_val* n=yyjson_mut_arr_get(all,i);if(yyjson_mut_get_uint(yyjson_mut_obj_get(n,"clone"))||yyjson_mut_get_uint(yyjson_mut_obj_get(n,"timeActive")))status=SV_ERR_NOT_READY;}
    }
    if(status==SV_OK)status=api_sv_project_new_undo_record(c->project);
    uintptr_t ns=s->raw+SV_SELECTION_FIELD_NOTES;
    if(status==SV_OK){((SvHostNoteSelectionPrepareFn)SV_VA_NOTE_SELECTION_PREPARE)((void*)ns,0);prepared=true;}
    NS_PHASE("prepared");
    for(int step=1;status==SV_OK&&step<=2;step++){((SvHostNoteSelectionMoveFn)SV_VA_NOTE_SELECTION_MOVE)((void*)ns,16*step,step,0,s->ref);if(!ns_phase(s,(uintptr_t)curve.curve,phases,step==1?"moved1":"moved2"))status=SV_ERR_INTERNAL;}
    if(prepared){((SvHostNoteSelectionCommitFn)SV_VA_NOTE_SELECTION_COMMIT)((void*)ns);prepared=false;applied=true;}
    NS_PHASE("committed");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo1",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NS_PHASE("undo");
    if(status==SV_OK){bool redo=api_sv_project_redo(c->project);yyjson_mut_obj_add_bool(d,s->out,"redo",redo);if(redo)applied=true;else status=SV_ERR_INTERNAL;}
    NS_PHASE("redo");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo2",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NS_PHASE("restored");
    if(have_selection){int safe=selection_bool(s,"hasUnfinishedEdits",&value);if(safe==SV_OK&&!value)safe=selection_bool(s,"clearAll",&value);else if(safe==SV_OK)safe=SV_ERR_NOT_READY;if(status==SV_OK)status=safe;}
    yyjson_mut_obj_add_bool(d,s->out,"appliedAfterCleanup",applied);
    if(have_selection){int restore=api_sv_editor_set_current_group(editor,previous);yyjson_mut_obj_add_int(d,s->out,"restoreNavigationStatus",restore);yyjson_mut_obj_add_bool(d,s->out,"navigationRestored",api_sv_editor_get_current_group(editor)==previous);if(status==SV_OK)status=restore;}
    int cleanup=sv_thunk_native_release(&s->selection);yyjson_mut_obj_add_int(d,s->out,"selectionReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;curve_close_main(&curve);if(status==SV_OK)status=curve.status;
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}s->status=status;
#undef NS_PHASE
}
static int note_selection_transient(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query)return SV_ERR_INVALID_ARG;
    SelectionRead s={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"noteSelection",s.out);return api_sv_run_on_main_thread(note_selection_transient_main,&s)?s.status:SV_ERR_NOT_READY;
}
