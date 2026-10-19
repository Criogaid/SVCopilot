/* build131585 note-selection-resize-v1 edge-static-replay-v2 plus independent
 * read-replay-v1; optional flag1 admitted by note-prepare-clear-v1 static/live.
 * Actual selection/grid/Ref on GUI. Host cores own
 * every write, snapshot and notification. Diagnostic owns no native model. */
/* Optional reference cases keep the original sample intact. Alias inputs are
 * source-defined track/ref pairs; resolve each actual C owner afresh on GUI. */
static sv_group_ref_t* nr_alias_ref(SelectionRead* s,yyjson_val* query) {
    yyjson_val* t=yyjson_obj_get(query,"track"),*r=yyjson_obj_get(query,"ref");
    if(!yyjson_is_int(t)||!yyjson_is_int(r)||yyjson_get_sint(t)<0||yyjson_get_sint(t)>=api_sv_project_get_track_count(s->capture.project)||yyjson_get_sint(r)<0||yyjson_get_sint(r)>INT_MAX)return NULL;
    sv_track_t* track=api_sv_project_get_track(s->capture.project,(int)yyjson_get_sint(t));return track?api_sv_track_get_group_ref(track,(int)yyjson_get_sint(r)):NULL;
}
static bool nr_reference_reads(SelectionRead* s) {
    yyjson_val* aliases=yyjson_obj_get(s->capture.automation_query,"referenceAliases");if(!aliases)return true;
    if(!yyjson_is_arr(aliases)||!yyjson_arr_size(aliases)||yyjson_arr_size(aliases)>8)return false;
    yyjson_mut_doc* d=s->capture.doc;yyjson_mut_val* records=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"references",records);
    for(size_t i=0;i<yyjson_arr_size(aliases);i++) {
        yyjson_val* q=yyjson_arr_get(aliases,i);sv_group_ref_t* ref=nr_alias_ref(s,q);sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;if(!group||group!=s->group)return false;
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(records,row);yyjson_mut_obj_add_int(d,row,"track",(int)yyjson_get_sint(yyjson_obj_get(q,"track")));yyjson_mut_obj_add_int(d,row,"ref",(int)yyjson_get_sint(yyjson_obj_get(q,"ref")));yyjson_mut_obj_add_uint(d,row,"raw",(uintptr_t)ref);yyjson_mut_obj_add_uint(d,row,"group",(uintptr_t)group);yyjson_mut_obj_add_sint(d,row,"offsetC",api_sv_group_ref_get_time_offset(ref));text(d,row,"uuid",api_sv_note_group_get_uuid(group));
        const SvThunkTableEntry* entry=curve_eval_entry("NoteGroupReference.getTimeOffset",0);SvThunkVar self={0},result={0};int status=entry?sv_thunk_wrap_object(&self,ref):SV_ERR_UNSUPPORTED;yyjson_mut_val* call=yyjson_mut_obj(d);yyjson_mut_arr_add_val(s->calls,call);text(d,call,"method","NoteGroupReference.getTimeOffset");yyjson_mut_obj_add_uint(d,call,"gui",GetCurrentThreadId());
        if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&result);
        yyjson_mut_obj_add_int(d,call,"invokeStatus",status);yyjson_mut_obj_add_uint(d,call,"tag",result.tag);if(status==SV_OK){if(result.tag!=SV_THUNK_TAG_INT64)status=SV_ERR_INTERNAL;else yyjson_mut_obj_add_sint(d,row,"offsetOfficial",(int64_t)result.value);}if(selection_release(s,&result,call,status)!=SV_OK)return false;
    }
    return true;
}
static bool nr_phase(SelectionRead* s,uintptr_t curve,yyjson_mut_val* phases,const char* name) {
    if(!ns_phase(s,curve,phases,name))return false;
    yyjson_val* aliases=yyjson_obj_get(s->capture.automation_query,"referenceAliases");if(!aliases)return true;
    yyjson_mut_doc* d=s->capture.doc;yyjson_mut_val* phase=yyjson_mut_arr_get(phases,yyjson_mut_arr_size(phases)-1),*records=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,phase,"aliases",records);
    for(size_t i=0;i<yyjson_arr_size(aliases);i++) {
        yyjson_val* q=yyjson_arr_get(aliases,i);sv_group_ref_t* ref=nr_alias_ref(s,q);sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;if(!group||group!=s->group)return false;
        yyjson_mut_val* row=yyjson_mut_obj(d),*notes=yyjson_mut_arr(d);yyjson_mut_arr_add_val(records,row);yyjson_mut_obj_add_uint(d,row,"reference",(uintptr_t)ref);yyjson_mut_obj_add_uint(d,row,"group",(uintptr_t)group);yyjson_mut_obj_add_sint(d,row,"offset",api_sv_group_ref_get_time_offset(ref));yyjson_mut_obj_add_val(d,row,"notes",notes);
        for(int j=0;j<api_sv_note_group_get_num_notes(group);j++){sv_note_t* note=api_sv_note_group_get_note(group,j);if(!note)return false;yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_arr_add_val(notes,item);yyjson_mut_obj_add_uint(d,item,"raw",(uintptr_t)note);yyjson_mut_obj_add_int(d,item,"pitch",api_sv_note_get_pitch(note));yyjson_mut_obj_add_sint(d,item,"onset",api_sv_note_get_onset(note));yyjson_mut_obj_add_sint(d,item,"duration",api_sv_note_get_duration(note));}
    }
    return true;
}
static void note_resize_main(void* parameter) {
    SelectionRead* s=parameter;Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;
    yyjson_val* indices=yyjson_obj_get(c->automation_query,"noteIndices"),*moves=yyjson_obj_get(c->automation_query,"pixels"),*edge=yyjson_obj_get(c->automation_query,"left");size_t selected=yyjson_arr_size(indices);
    /* note-move-boundaries-v1: reuse admitted real selection/alias/history
     * reader. Move has signed64 time and signed32 pitch inputs, no grid arg.
     * Only resulting MIDI0..127 is admitted, never infer a native clamp. */
    yyjson_val* move_deltas=yyjson_obj_get(c->automation_query,"moveDeltas"),*pitch_deltas=yyjson_obj_get(c->automation_query,"pitchDeltas");bool move_mode=move_deltas!=NULL;
    int64_t deltas[2]={0};int32_t pitches[2]={0};
    if(move_mode){if(!yyjson_is_arr(move_deltas)||yyjson_arr_size(move_deltas)!=2||!yyjson_is_arr(pitch_deltas)||yyjson_arr_size(pitch_deltas)!=2){s->status=SV_ERR_INVALID_ARG;return;}for(int i=0;i<2;i++){yyjson_val* dt=yyjson_arr_get(move_deltas,i),*dp=yyjson_arr_get(pitch_deltas,i);if(!yyjson_is_int(dt)||yyjson_get_sint(dt)<-1024*SV_BLICK_PER_QUARTER||yyjson_get_sint(dt)>1024*SV_BLICK_PER_QUARTER||!yyjson_is_int(dp)||yyjson_get_sint(dp)<-127||yyjson_get_sint(dp)>127){s->status=SV_ERR_INVALID_ARG;return;}deltas[i]=yyjson_get_sint(dt);pitches[i]=(int32_t)yyjson_get_sint(dp);}}
    yyjson_val* expected=yyjson_obj_get(c->automation_query,"expectedNotes"),*admission=yyjson_obj_get(c->automation_query,"admissionOnly");int count=12;
    if(expected){if(!yyjson_is_int(expected)||yyjson_get_sint(expected)<1||yyjson_get_sint(expected)>128){s->status=SV_ERR_INVALID_ARG;return;}count=(int)yyjson_get_sint(expected);}
    if(admission&&!yyjson_is_bool(admission)){s->status=SV_ERR_INVALID_ARG;return;}
    yyjson_val* flag=yyjson_obj_get(c->automation_query,"prepareFlag");int prepare_flag=0;
    if(flag){if(!yyjson_is_int(flag)||yyjson_get_sint(flag)<0||yyjson_get_sint(flag)>1){s->status=SV_ERR_INVALID_ARG;return;}prepare_flag=(int)yyjson_get_sint(flag);}
    if(move_mode&&prepare_flag){s->status=SV_ERR_INVALID_ARG;return;}
    bool admission_only=yyjson_get_bool(admission),did_resize=false;int chosen[2]={0},pixels[2]={0};int status=SV_ERR_INVALID_ARG;
    if(!yyjson_is_arr(indices)||selected<1||selected>2||(!move_mode&&(!yyjson_is_arr(moves)||yyjson_arr_size(moves)!=2||!yyjson_is_bool(edge)))){s->status=status;return;}
    for(size_t i=0;i<selected;i++){yyjson_val* v=yyjson_arr_get(indices,i);if(!yyjson_is_int(v)||yyjson_get_sint(v)<0||yyjson_get_sint(v)>=count||(i&&yyjson_get_sint(v)<=chosen[i-1])){s->status=status;return;}chosen[i]=(int)yyjson_get_sint(v);}
    for(int i=0;!move_mode&&i<2;i++){yyjson_val* v=yyjson_arr_get(moves,i);if(!yyjson_is_int(v)||yyjson_get_sint(v)<-4096||yyjson_get_sint(v)>4096){s->status=status;return;}pixels[i]=(int)yyjson_get_sint(v);}
    bool left=yyjson_get_bool(edge),owned=!api_sv_session_is_active(),prepared=false,applied=false,have_selection=false;void* grid=NULL;
    sv_editor_t* editor=api_sv_get_main_editor();sv_group_ref_t* previous=editor?api_sv_editor_get_current_group(editor):NULL;
    s->calls=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"calls",s->calls);yyjson_mut_val* phases=yyjson_mut_arr(d),*metadata=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,s->out,"phases",phases);yyjson_mut_obj_add_val(d,s->out,"gridBefore",metadata);yyjson_mut_obj_add_uint(d,s->out,"gui",GetCurrentThreadId());yyjson_mut_obj_add_uint(d,s->out,"previousRef",(uintptr_t)previous);yyjson_mut_obj_add_bool(d,s->out,"left",left);
    if(!owned||!editor||!previous||!nr_grid_read(c,editor,metadata,&grid)){s->status=SV_ERR_NOT_READY;return;}
    /* The fixed-mode input was independently read before admitting this call.
     * Other modes/settings remain outside this diagnostic's mutation scope. */
    if(yyjson_mut_get_sint(yyjson_mut_obj_get(metadata,"rawDivision"))!=8||yyjson_mut_get_uint(yyjson_mut_obj_get(metadata,"snapEnabled"))!=1||yyjson_mut_get_uint(yyjson_mut_obj_get(metadata,"overlaplessResizing"))!=1||yyjson_mut_get_sint(yyjson_mut_obj_get(metadata,"minimum"))!=SV_NOTE_SELECTION_ADJACENT_MIN_BLICK){s->status=SV_ERR_NOT_READY;return;}
    if(move_mode&&yyjson_mut_get_uint(yyjson_mut_obj_get(metadata,"overlaplessPlacement"))!=1){s->status=SV_ERR_NOT_READY;return;}
    status=api_sv_session_begin();if(status==SV_OK)status=api_sv_session_wire();g_sessionEnv=api_sv_session_env();
    CurveHandle curve={.project=c->project,.query=c->automation_query};if(status==SV_OK){curve_open_main(&curve);status=curve.status;}
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"ref"));sv_track_t* track=status==SV_OK?api_sv_project_get_track(c->project,ti):NULL;s->ref=track?api_sv_track_get_group_ref(track,ri):NULL;s->group=s->ref?api_sv_group_ref_get_target(s->ref):NULL;
    if(status==SV_OK&&(!s->group||api_sv_note_group_get_num_notes(s->group)!=count))status=SV_ERR_NOT_READY;
    for(size_t i=0;move_mode&&status==SV_OK&&i<selected;i++){sv_note_t* n=api_sv_note_group_get_note(s->group,chosen[i]);double pitch=n?api_sv_note_get_pitch(n):-1;for(int j=0;j<2;j++)if(pitch<0||pitch>127||pitch+pitches[j]<0||pitch+pitches[j]>127)status=SV_ERR_INVALID_ARG;}
    for(int i=0;status==SV_OK&&i<count;i++){sv_note_t* n=api_sv_note_group_get_note(s->group,i);if(!n||api_sv_note_get_onset(n)<-1024*SV_BLICK_PER_QUARTER||api_sv_note_get_onset(n)>1024*SV_BLICK_PER_QUARTER||api_sv_note_get_duration(n)<=0||api_sv_note_get_duration(n)>1024*SV_BLICK_PER_QUARTER)status=SV_ERR_NOT_READY;}
    if(status==SV_OK&&!nr_reference_reads(s))status=SV_ERR_NOT_READY;
    if(status==SV_OK){yyjson_mut_obj_add_sint(d,s->out,"referenceOffset",api_sv_group_ref_get_time_offset(s->ref));status=api_sv_editor_set_current_group(editor,s->ref);}
    g_sessionEnv=api_sv_session_env();if(status==SV_OK&&api_sv_editor_get_current_group(editor)!=s->ref)status=SV_ERR_INTERNAL;
    if(status==SV_OK){const SvThunkTableEntry* entry=curve_eval_entry("MainEditorView.getSelection",0);SvThunkVar self={0};status=entry?sv_thunk_wrap_object(&self,editor):SV_ERR_UNSUPPORTED;if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&s->selection);s->raw=s->selection.tag==SV_THUNK_TAG_OBJECT?(uintptr_t)sv_thunk_probe_wrapper((void*)s->selection.value):0;uintptr_t vt=0;have_selection=s->raw==(uintptr_t)editor+SV_EDITOR_FIELD_SELECTION&&read_host(s->raw,&vt,sizeof(vt))&&vt==SV_VT_TRACK_SELECTION;if(!have_selection)status=SV_ERR_INTERNAL;yyjson_mut_obj_add_uint(d,s->out,"selectionRaw",s->raw);yyjson_mut_obj_add_uint(d,s->out,"editor",(uintptr_t)editor);yyjson_mut_obj_add_uint(d,s->out,"selectionTag",s->selection.tag);yyjson_mut_obj_add_uint(d,s->out,"selectionVtable",vt);yyjson_mut_obj_add_uint(d,s->out,"targetRef",(uintptr_t)s->ref);}
    bool value=false;if(status==SV_OK){status=selection_bool(s,"hasSelectedContent",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    if(status==SV_OK){status=selection_bool(s,"hasUnfinishedEdits",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    for(size_t i=0;status==SV_OK&&i<selected;i++)status=selection_note(s,"selectNote",chosen[i],false);
#define NR_PHASE(name) do {if(status==SV_OK&&!nr_phase(s,(uintptr_t)curve.curve,phases,name))status=SV_ERR_INTERNAL;} while(0)
    NR_PHASE("selected");
    if(admission_only)goto selection_cleanup;
    if(status==SV_OK){yyjson_mut_val* phase=yyjson_mut_arr_get(phases,yyjson_mut_arr_size(phases)-1),*all=yyjson_mut_obj_get(phase,"allNotes");if(yyjson_mut_get_int(yyjson_mut_obj_get(phase,"notesPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"controlsPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"trackPending"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentLeft"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentRight")))status=SV_ERR_NOT_READY;for(size_t i=0;status==SV_OK&&i<yyjson_mut_arr_size(all);i++){yyjson_mut_val* n=yyjson_mut_arr_get(all,i);if(yyjson_mut_get_uint(yyjson_mut_obj_get(n,"clone"))||yyjson_mut_get_uint(yyjson_mut_obj_get(n,"timeActive")))status=SV_ERR_NOT_READY;}}
    if(status==SV_OK)status=api_sv_project_new_undo_record(c->project);
    uintptr_t ns=s->raw+SV_SELECTION_FIELD_NOTES;
    if(status==SV_OK){yyjson_mut_obj_add_int(d,s->out,"prepareFlagUsed",prepare_flag);((SvHostNoteSelectionPrepareFn)SV_VA_NOTE_SELECTION_PREPARE)((void*)ns,(uint8_t)prepare_flag);prepared=true;}
    NR_PHASE("prepared");
    yyjson_mut_val* operations=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,move_mode?"moveCalls":"resizeCalls",operations);
    for(int i=0;status==SV_OK&&i<2;i++){
        yyjson_mut_val* op=yyjson_mut_obj(d);yyjson_mut_arr_add_val(operations,op);yyjson_mut_obj_add_uint(d,op,"receiver",ns);yyjson_mut_obj_add_uint(d,op,"reference",(uintptr_t)s->ref);yyjson_mut_obj_add_uint(d,op,"gui",GetCurrentThreadId());
        if(move_mode){yyjson_mut_obj_add_sint(d,op,"delta",deltas[i]);yyjson_mut_obj_add_int(d,op,"pitchDelta",pitches[i]);yyjson_mut_obj_add_uint(d,op,"reserved",0);((SvHostNoteSelectionMoveFn)SV_VA_NOTE_SELECTION_MOVE)((void*)ns,deltas[i],pitches[i],0,s->ref);}
        else{yyjson_mut_obj_add_uint(d,op,"grid",(uintptr_t)grid);yyjson_mut_obj_add_bool(d,op,"left",left);yyjson_mut_obj_add_int(d,op,"pixels",pixels[i]);((SvHostNoteSelectionResizeFn)SV_VA_NOTE_SELECTION_RESIZE)((void*)ns,left,pixels[i],grid,s->ref);did_resize=true;}
        if(!nr_phase(s,(uintptr_t)curve.curve,phases,move_mode?(i?"moved2":"moved1"):(i?"resized2":"resized1")))status=SV_ERR_INTERNAL;
    }
    /* If a diagnostic read fails immediately after flag1 cleared duration,
     * complete the verified right-resize minimum before commit/undo. Never
     * expose a zero canonical duration by committing that intermediate state.
     * Actual failures remain failures; normal runs must report false here. */
    bool normalized=prepared&&prepare_flag&&!did_resize;yyjson_mut_obj_add_bool(d,s->out,"normalizedCleanup",normalized);
    if(normalized)((SvHostNoteSelectionResizeFn)SV_VA_NOTE_SELECTION_RESIZE)((void*)ns,0,0,grid,s->ref);
    if(prepared){((SvHostNoteSelectionCommitFn)SV_VA_NOTE_SELECTION_COMMIT)((void*)ns);prepared=false;applied=true;}
    NR_PHASE("committed");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo1",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NR_PHASE("undo");
    if(status==SV_OK){bool redo=api_sv_project_redo(c->project);yyjson_mut_obj_add_bool(d,s->out,"redo",redo);if(redo)applied=true;else status=SV_ERR_INTERNAL;}
    NR_PHASE("redo");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo2",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NR_PHASE("restored");
selection_cleanup:
    if(have_selection){int safe=selection_bool(s,"hasUnfinishedEdits",&value);if(safe==SV_OK&&!value)safe=selection_bool(s,"clearAll",&value);else if(safe==SV_OK)safe=SV_ERR_NOT_READY;if(status==SV_OK)status=safe;}
    yyjson_mut_obj_add_bool(d,s->out,"appliedAfterCleanup",applied);
    if(have_selection){int restore=api_sv_editor_set_current_group(editor,previous);yyjson_mut_obj_add_int(d,s->out,"restoreNavigationStatus",restore);yyjson_mut_obj_add_bool(d,s->out,"navigationRestored",api_sv_editor_get_current_group(editor)==previous);if(status==SV_OK)status=restore;}
    int cleanup=sv_thunk_native_release(&s->selection);yyjson_mut_obj_add_int(d,s->out,"selectionReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;curve_close_main(&curve);if(status==SV_OK)status=curve.status;
    yyjson_mut_val* after=yyjson_mut_obj(d);void* after_grid=NULL;yyjson_mut_obj_add_val(d,s->out,"gridAfter",after);if(!nr_grid_read(c,editor,after,&after_grid)||after_grid!=grid){if(status==SV_OK)status=SV_ERR_INTERNAL;}
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}s->status=status;
#undef NR_PHASE
}
static int note_resize(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query||yyjson_obj_get(before->automation_query,"moveDeltas"))return SV_ERR_INVALID_ARG;
    SelectionRead s={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"noteResize",s.out);return api_sv_run_on_main_thread(note_resize_main,&s)?s.status:SV_ERR_NOT_READY;
}
static int note_move_boundaries(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query||!yyjson_obj_get(before->automation_query,"moveDeltas"))return SV_ERR_INVALID_ARG;
    SelectionRead s={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"noteMove",s.out);return api_sv_run_on_main_thread(note_resize_main,&s)?s.status:SV_ERR_NOT_READY;
}
