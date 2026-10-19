/* build131585 note-selection-resize-v1 edge-static-replay-v2 plus independent
 * read-replay-v1. Actual selection/grid/Ref on GUI, flag0 only. Host cores own
 * every write, snapshot and notification. Diagnostic owns no native model. */
static void note_resize_main(void* parameter) {
    SelectionRead* s=parameter;Capture* c=&s->capture;yyjson_mut_doc* d=c->doc;
    yyjson_val* indices=yyjson_obj_get(c->automation_query,"noteIndices"),*moves=yyjson_obj_get(c->automation_query,"pixels"),*edge=yyjson_obj_get(c->automation_query,"left");size_t selected=yyjson_arr_size(indices);
    int chosen[2]={0},pixels[2]={0};int status=SV_ERR_INVALID_ARG;
    if(!yyjson_is_arr(indices)||selected<1||selected>2||!yyjson_is_arr(moves)||yyjson_arr_size(moves)!=2||!yyjson_is_bool(edge)){s->status=status;return;}
    for(size_t i=0;i<selected;i++){yyjson_val* v=yyjson_arr_get(indices,i);if(!yyjson_is_int(v)||yyjson_get_sint(v)<0||yyjson_get_sint(v)>11||(i&&yyjson_get_sint(v)<=chosen[i-1])){s->status=status;return;}chosen[i]=(int)yyjson_get_sint(v);}
    for(int i=0;i<2;i++){yyjson_val* v=yyjson_arr_get(moves,i);if(!yyjson_is_int(v)||yyjson_get_sint(v)<-4096||yyjson_get_sint(v)>4096){s->status=status;return;}pixels[i]=(int)yyjson_get_sint(v);}
    bool left=yyjson_get_bool(edge),owned=!api_sv_session_is_active(),prepared=false,applied=false,have_selection=false;void* grid=NULL;
    sv_editor_t* editor=api_sv_get_main_editor();sv_group_ref_t* previous=editor?api_sv_editor_get_current_group(editor):NULL;
    s->calls=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"calls",s->calls);yyjson_mut_val* phases=yyjson_mut_arr(d),*metadata=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,s->out,"phases",phases);yyjson_mut_obj_add_val(d,s->out,"gridBefore",metadata);yyjson_mut_obj_add_uint(d,s->out,"gui",GetCurrentThreadId());yyjson_mut_obj_add_uint(d,s->out,"previousRef",(uintptr_t)previous);yyjson_mut_obj_add_bool(d,s->out,"left",left);
    if(!owned||!editor||!previous||!nr_grid_read(c,editor,metadata,&grid)){s->status=SV_ERR_NOT_READY;return;}
    /* The fixed-mode input was independently read before admitting this call.
     * Other modes/settings remain outside this diagnostic's mutation scope. */
    if(yyjson_mut_get_sint(yyjson_mut_obj_get(metadata,"rawDivision"))!=8||yyjson_mut_get_uint(yyjson_mut_obj_get(metadata,"snapEnabled"))!=1||yyjson_mut_get_uint(yyjson_mut_obj_get(metadata,"overlaplessResizing"))!=1||yyjson_mut_get_sint(yyjson_mut_obj_get(metadata,"minimum"))!=SV_NOTE_SELECTION_ADJACENT_MIN_BLICK){s->status=SV_ERR_NOT_READY;return;}
    status=api_sv_session_begin();if(status==SV_OK)status=api_sv_session_wire();g_sessionEnv=api_sv_session_env();
    CurveHandle curve={.project=c->project,.query=c->automation_query};if(status==SV_OK){curve_open_main(&curve);status=curve.status;}
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->automation_query,"ref"));sv_track_t* track=status==SV_OK?api_sv_project_get_track(c->project,ti):NULL;s->ref=track?api_sv_track_get_group_ref(track,ri):NULL;s->group=s->ref?api_sv_group_ref_get_target(s->ref):NULL;
    if(status==SV_OK&&(!s->group||api_sv_note_group_get_num_notes(s->group)!=12))status=SV_ERR_NOT_READY;
    for(int i=0;status==SV_OK&&i<12;i++){sv_note_t* n=api_sv_note_group_get_note(s->group,i);if(!n||api_sv_note_get_onset(n)<0||api_sv_note_get_onset(n)>64*SV_BLICK_PER_QUARTER||api_sv_note_get_duration(n)<=0||api_sv_note_get_duration(n)>64*SV_BLICK_PER_QUARTER)status=SV_ERR_NOT_READY;}
    if(status==SV_OK){yyjson_mut_obj_add_sint(d,s->out,"referenceOffset",api_sv_group_ref_get_time_offset(s->ref));status=api_sv_editor_set_current_group(editor,s->ref);}
    g_sessionEnv=api_sv_session_env();if(status==SV_OK&&api_sv_editor_get_current_group(editor)!=s->ref)status=SV_ERR_INTERNAL;
    if(status==SV_OK){const SvThunkTableEntry* entry=curve_eval_entry("MainEditorView.getSelection",0);SvThunkVar self={0};status=entry?sv_thunk_wrap_object(&self,editor):SV_ERR_UNSUPPORTED;if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&s->selection);s->raw=s->selection.tag==SV_THUNK_TAG_OBJECT?(uintptr_t)sv_thunk_probe_wrapper((void*)s->selection.value):0;uintptr_t vt=0;have_selection=s->raw==(uintptr_t)editor+SV_EDITOR_FIELD_SELECTION&&read_host(s->raw,&vt,sizeof(vt))&&vt==SV_VT_TRACK_SELECTION;if(!have_selection)status=SV_ERR_INTERNAL;yyjson_mut_obj_add_uint(d,s->out,"selectionRaw",s->raw);yyjson_mut_obj_add_uint(d,s->out,"editor",(uintptr_t)editor);yyjson_mut_obj_add_uint(d,s->out,"selectionTag",s->selection.tag);yyjson_mut_obj_add_uint(d,s->out,"selectionVtable",vt);yyjson_mut_obj_add_uint(d,s->out,"targetRef",(uintptr_t)s->ref);}
    bool value=false;if(status==SV_OK){status=selection_bool(s,"hasSelectedContent",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    if(status==SV_OK){status=selection_bool(s,"hasUnfinishedEdits",&value);if(status==SV_OK&&value)status=SV_ERR_NOT_READY;}
    for(size_t i=0;status==SV_OK&&i<selected;i++)status=selection_note(s,"selectNote",chosen[i],false);
#define NR_PHASE(name) do {if(status==SV_OK&&!ns_phase(s,(uintptr_t)curve.curve,phases,name))status=SV_ERR_INTERNAL;} while(0)
    NR_PHASE("selected");
    if(status==SV_OK){yyjson_mut_val* phase=yyjson_mut_arr_get(phases,yyjson_mut_arr_size(phases)-1),*all=yyjson_mut_obj_get(phase,"allNotes");if(yyjson_mut_get_int(yyjson_mut_obj_get(phase,"notesPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"controlsPending"))||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"trackPending"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentLeft"))||yyjson_mut_get_uint(yyjson_mut_obj_get(phase,"adjacentRight")))status=SV_ERR_NOT_READY;for(size_t i=0;status==SV_OK&&i<yyjson_mut_arr_size(all);i++){yyjson_mut_val* n=yyjson_mut_arr_get(all,i);if(yyjson_mut_get_uint(yyjson_mut_obj_get(n,"clone"))||yyjson_mut_get_uint(yyjson_mut_obj_get(n,"timeActive")))status=SV_ERR_NOT_READY;}}
    if(status==SV_OK)status=api_sv_project_new_undo_record(c->project);
    uintptr_t ns=s->raw+SV_SELECTION_FIELD_NOTES;
    if(status==SV_OK){((SvHostNoteSelectionPrepareFn)SV_VA_NOTE_SELECTION_PREPARE)((void*)ns,0);prepared=true;}
    NR_PHASE("prepared");
    yyjson_mut_val* operations=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,s->out,"resizeCalls",operations);
    for(int i=0;status==SV_OK&&i<2;i++){yyjson_mut_val* op=yyjson_mut_obj(d);yyjson_mut_arr_add_val(operations,op);yyjson_mut_obj_add_uint(d,op,"receiver",ns);yyjson_mut_obj_add_uint(d,op,"grid",(uintptr_t)grid);yyjson_mut_obj_add_uint(d,op,"reference",(uintptr_t)s->ref);yyjson_mut_obj_add_bool(d,op,"left",left);yyjson_mut_obj_add_int(d,op,"pixels",pixels[i]);yyjson_mut_obj_add_uint(d,op,"gui",GetCurrentThreadId());((SvHostNoteSelectionResizeFn)SV_VA_NOTE_SELECTION_RESIZE)((void*)ns,left,pixels[i],grid,s->ref);if(!ns_phase(s,(uintptr_t)curve.curve,phases,i?"resized2":"resized1"))status=SV_ERR_INTERNAL;}
    if(prepared){((SvHostNoteSelectionCommitFn)SV_VA_NOTE_SELECTION_COMMIT)((void*)ns);prepared=false;applied=true;}
    NR_PHASE("committed");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo1",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NR_PHASE("undo");
    if(status==SV_OK){bool redo=api_sv_project_redo(c->project);yyjson_mut_obj_add_bool(d,s->out,"redo",redo);if(redo)applied=true;else status=SV_ERR_INTERNAL;}
    NR_PHASE("redo");
    if(applied){bool undo=api_sv_project_undo(c->project);yyjson_mut_obj_add_bool(d,s->out,"undo2",undo);if(undo)applied=false;else if(status==SV_OK)status=SV_ERR_INTERNAL;}
    NR_PHASE("restored");
    if(have_selection){int safe=selection_bool(s,"hasUnfinishedEdits",&value);if(safe==SV_OK&&!value)safe=selection_bool(s,"clearAll",&value);else if(safe==SV_OK)safe=SV_ERR_NOT_READY;if(status==SV_OK)status=safe;}
    yyjson_mut_obj_add_bool(d,s->out,"appliedAfterCleanup",applied);
    if(have_selection){int restore=api_sv_editor_set_current_group(editor,previous);yyjson_mut_obj_add_int(d,s->out,"restoreNavigationStatus",restore);yyjson_mut_obj_add_bool(d,s->out,"navigationRestored",api_sv_editor_get_current_group(editor)==previous);if(status==SV_OK)status=restore;}
    int cleanup=sv_thunk_native_release(&s->selection);yyjson_mut_obj_add_int(d,s->out,"selectionReleaseStatus",cleanup);if(status==SV_OK)status=cleanup;curve_close_main(&curve);if(status==SV_OK)status=curve.status;
    yyjson_mut_val* after=yyjson_mut_obj(d);void* after_grid=NULL;yyjson_mut_obj_add_val(d,s->out,"gridAfter",after);if(!nr_grid_read(c,editor,after,&after_grid)||after_grid!=grid){if(status==SV_OK)status=SV_ERR_INTERNAL;}
    if(owned&&api_sv_session_is_active()){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;}s->status=status;
#undef NR_PHASE
}
static int note_resize(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query)return SV_ERR_INVALID_ARG;
    SelectionRead s={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"noteResize",s.out);return api_sv_run_on_main_thread(note_resize_main,&s)?s.status:SV_ERR_NOT_READY;
}
