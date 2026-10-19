/* STATIC build131585 note-selection-resize-v1/static-replay-v2.
 * Read-only grid/preference admission. Only two original Editor descriptors;
 * never initialize a missing preferences singleton or fabricate grid state. */
static bool nr_grid_read(Capture* c,sv_editor_t* editor,yyjson_mut_val* out,void** result) {
    uintptr_t grid=0,vt=0,preferences=0;double scale=0;int32_t division=-1;uint8_t enabled=255;
    if(!editor||!read_host((uintptr_t)editor+SV_EDITOR_FIELD_TIME_GRID,&grid,sizeof(grid))||!grid||!read_host(grid,&vt,sizeof(vt))||vt!=SV_VT_TIME_GRID||!read_host(grid+SV_TIME_GRID_FIELD_SCALE,&scale,sizeof(scale))||!isfinite(scale)||scale<=0||scale>1||!read_host(grid+SV_TIME_GRID_FIELD_DIVISION,&division,sizeof(division))||!(division==0||division==SV_TIME_GRID_DIVISION_AUTOMATIC||(division>0&&division<=256))||!read_host(grid+SV_TIME_GRID_FIELD_SNAP_ENABLED,&enabled,sizeof(enabled))||enabled>1||!read_host(SV_VA_PREFERENCES_INSTANCE_SLOT,&preferences,sizeof(preferences))||!preferences)return false;
    void* actual=((SvHostPreferencesGetFn)SV_VA_PREFERENCES_GET)();if(actual!=(void*)preferences)return false;
    uint8_t placement=((SvHostPreferencesBoolFn)SV_VA_PREFERENCES_BOOL)(actual,(void*)SV_VA_PREF_OVERLAPLESS_PLACEMENT),resize=((SvHostPreferencesBoolFn)SV_VA_PREFERENCES_BOOL)(actual,(void*)SV_VA_PREF_OVERLAPLESS_RESIZING);if(placement>1||resize>1)return false;
    int32_t automatic=((SvHostTimeGridAutomaticFn)SV_VA_TIME_GRID_AUTOMATIC)((void*)grid);if(automatic<=0||automatic>256)return false;
    int32_t denominator=division==SV_TIME_GRID_DIVISION_AUTOMATIC?automatic:division?division:SV_TIME_GRID_RESIZE_FALLBACK_DIVISION;int64_t minimum=SV_BLICK_PER_QUARTER/denominator/2;
    yyjson_mut_doc* d=c->doc;yyjson_mut_obj_add_uint(d,out,"editor",(uintptr_t)editor);yyjson_mut_obj_add_uint(d,out,"grid",grid);yyjson_mut_obj_add_uint(d,out,"vtable",vt);yyjson_mut_obj_add_real(d,out,"scale",scale);yyjson_mut_obj_add_int(d,out,"rawDivision",division);yyjson_mut_obj_add_uint(d,out,"snapEnabled",enabled);yyjson_mut_obj_add_int(d,out,"automaticDivision",automatic);yyjson_mut_obj_add_sint(d,out,"minimum",minimum);yyjson_mut_obj_add_uint(d,out,"preferences",preferences);yyjson_mut_obj_add_uint(d,out,"overlaplessPlacement",placement);yyjson_mut_obj_add_uint(d,out,"overlaplessResizing",resize);*result=(void*)grid;return true;
}
typedef struct { Capture capture; yyjson_mut_val* out; int status; } NoteResizeRead;
static void note_resize_read_main(void* parameter) {
    NoteResizeRead* call=parameter;Capture* c=&call->capture;yyjson_mut_doc* d=c->doc;void* grid=NULL;call->status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,call->out,"gui",GetCurrentThreadId());
    if(!nr_grid_read(c,api_sv_get_main_editor(),call->out,&grid))return;
    yyjson_val* queries=yyjson_obj_get(c->automation_query,"snapQueries");yyjson_mut_val* records=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,call->out,"snaps",records);
    if(queries&&(!yyjson_is_arr(queries)||yyjson_arr_size(queries)>64)){call->status=SV_ERR_INVALID_ARG;return;}
    for(size_t i=0;i<yyjson_arr_size(queries);i++) {
        yyjson_val* q=yyjson_arr_get(queries,i),*v=yyjson_obj_get(q,"value"),*m=yyjson_obj_get(q,"minimum"),*b=yyjson_obj_get(q,"base"),*l=yyjson_obj_get(q,"left");
        if(!yyjson_is_int(v)||!yyjson_is_int(m)||!yyjson_is_int(b)||!yyjson_is_bool(l)||yyjson_get_sint(v)<-64*SV_BLICK_PER_QUARTER||yyjson_get_sint(v)>64*SV_BLICK_PER_QUARTER||yyjson_get_sint(b)<-64*SV_BLICK_PER_QUARTER||yyjson_get_sint(b)>64*SV_BLICK_PER_QUARTER||yyjson_get_sint(m)<0||yyjson_get_sint(m)>SV_BLICK_PER_QUARTER){call->status=SV_ERR_INVALID_ARG;return;}
        int64_t value=yyjson_get_sint(v),minimum=yyjson_get_sint(m),base=yyjson_get_sint(b);uint8_t left=yyjson_get_bool(l);int64_t actual=((SvHostTimeGridSnapFn)SV_VA_TIME_GRID_SNAP)(grid,value,minimum,base,left);
        yyjson_mut_val* record=yyjson_mut_obj(d);yyjson_mut_arr_add_val(records,record);yyjson_mut_obj_add_sint(d,record,"value",value);yyjson_mut_obj_add_sint(d,record,"minimum",minimum);yyjson_mut_obj_add_sint(d,record,"base",base);yyjson_mut_obj_add_bool(d,record,"left",left);yyjson_mut_obj_add_sint(d,record,"result",actual);
    }
    call->status=SV_OK;
}
static int note_resize_read(Capture* before,yyjson_mut_val* root) {
    if(!before->automation_query)return SV_ERR_INVALID_ARG;
    NoteResizeRead call={.capture=*before,.out=yyjson_mut_obj(before->doc),.status=SV_ERR_NOT_READY};yyjson_mut_obj_add_val(before->doc,root,"resizeRead",call.out);return api_sv_run_on_main_thread(note_resize_read_main,&call)?call.status:SV_ERR_NOT_READY;
}
