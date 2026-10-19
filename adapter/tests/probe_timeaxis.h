/* Exported C TimeAxis calls only; model pointers remain borrowed on the
 * ownership-proven host. Snapshot runs on GUI; writes run from the worker. */
static bool timeaxis_snapshot(Capture* capture,yyjson_mut_val* parent) {
    sv_timeaxis_t* axis=api_sv_project_get_time_axis(capture->project);
    if(!axis)return false;
    const int tempos=api_sv_timeaxis_get_tempo_count(axis),meters=api_sv_timeaxis_get_meter_count(axis);
    if(tempos<0||meters<0||tempos>4096||meters>4096)return false;
    yyjson_mut_doc* d=capture->doc;
    yyjson_mut_val* out=yyjson_mut_obj(d),*t=yyjson_mut_arr(d),*m=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,parent,"timeaxis",out);
    yyjson_mut_obj_add_val(d,out,"tempo",t);yyjson_mut_obj_add_val(d,out,"meter",m);
    for(int i=0;i<tempos;i++) {
        sv_tempo_mark_t value;
        if(api_sv_timeaxis_get_tempo(axis,i,&value)!=SV_OK)return false;
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(t,row);
        yyjson_mut_obj_add_sint(d,row,"position",value.blick);yyjson_mut_obj_add_real(d,row,"bpm",value.bpm);
    }
    for(int i=0;i<meters;i++) {
        sv_meter_mark_t value;
        if(api_sv_timeaxis_get_meter(axis,i,&value)!=SV_OK)return false;
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(m,row);
        yyjson_mut_obj_add_sint(d,row,"index",value.measure);yyjson_mut_obj_add_sint(d,row,"positionBlick",value.blick);
        yyjson_mut_obj_add_int(d,row,"numerator",value.numerator);yyjson_mut_obj_add_int(d,row,"denominator",value.denominator);
    }
    return true;
}
static int timeaxis_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* q=yyjson_obj_get(request,"timeaxis"),*key=yyjson_obj_get(q,"key");
    const char* operation=yyjson_get_str(yyjson_obj_get(q,"operation"));
    if(!operation||!yyjson_is_int(key))return SV_ERR_INVALID_ARG;
    sv_timeaxis_t* axis=api_sv_project_get_time_axis(before->project);
    if(!axis)return SV_ERR_NOT_READY;
    const bool active=api_sv_session_is_active();const int commits=api_sv_session_commit_count();
    int status=SV_ERR_INVALID_ARG;const int64_t position=yyjson_get_sint(key);
    if(!strcmp(operation,"removeTempo"))status=api_sv_timeaxis_remove_tempo_mark(axis,position);
    else if(!strcmp(operation,"removeMeter")&&position>=0&&position<=INT32_MAX)status=api_sv_timeaxis_remove_meter_mark(axis,(int)position);
    else if(!strcmp(operation,"addTempo")) {
        yyjson_val* bpm=yyjson_obj_get(q,"bpm");if(!yyjson_is_num(bpm))return SV_ERR_INVALID_ARG;
        status=api_sv_timeaxis_add_tempo_mark(axis,position,yyjson_get_num(bpm));
    } else if(!strcmp(operation,"addMeter")&&position>=0&&position<=INT32_MAX) {
        yyjson_val* n=yyjson_obj_get(q,"numerator"),*d=yyjson_obj_get(q,"denominator");
        if(!yyjson_is_int(n)||!yyjson_is_int(d)||yyjson_get_sint(n)<1||yyjson_get_sint(n)>INT32_MAX||yyjson_get_sint(d)<1||yyjson_get_sint(d)>INT32_MAX)return SV_ERR_INVALID_ARG;
        status=api_sv_timeaxis_add_meter_mark(axis,(int)position,(int)yyjson_get_sint(n),(int)yyjson_get_sint(d));
    }
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"timeaxisCall",out);
    yyjson_mut_obj_add_int(d,out,"status",status);yyjson_mut_obj_add_bool(d,out,"activeBefore",active);yyjson_mut_obj_add_bool(d,out,"activeAfter",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,out,"commitsBefore",commits);yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());
    return SV_OK;
}
