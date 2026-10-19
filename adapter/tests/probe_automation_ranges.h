/* Read-only GUI diagnostic, build131585 automation-ranges-v1/static-v1.
 * Official closure from maintained catalogue; INT64 args, actual typed curve,
 * owned ARRAY outer only released. Child arrays are borrowed from that owner.
 * No model writes or native numeric/exception fuzzing.
 * SCOPED LIVE live-v1/replay-v1(1732):208 range results in16 snapshots,
 *104 bridge ranges,168 C full points vs84 source points.13 finite endpoint
 * scenarios percurve; no selected overlay/huge input/per-free proof. */
static int curve_range_pairs(Capture* c,const SvThunkVar* owner,yyjson_mut_val* record) {
    if(owner->tag!=SV_THUNK_TAG_ARRAY||!sv_memory_readable((void*)owner->value,sizeof(SvThunkBorrowedArray)))return SV_ERR_INTERNAL;
    const SvThunkBorrowedArray* outer=(const SvThunkBorrowedArray*)owner->value;
    if(outer->count<0||outer->count>100000||(outer->count&&!sv_memory_readable((void*)outer->elements,(size_t)outer->count*sizeof(SvThunkVar))))return SV_ERR_NOT_READY;
    yyjson_mut_val* points=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,record,"points",points);
    for(int i=0;i<outer->count;i++) {
        const SvThunkVar* v=(const SvThunkVar*)outer->elements+i;
        if(v->tag!=SV_THUNK_TAG_ARRAY||!sv_memory_readable((void*)v->value,sizeof(SvThunkBorrowedArray)))return SV_ERR_INTERNAL;
        const SvThunkBorrowedArray* pair=(const SvThunkBorrowedArray*)v->value;
        if(pair->count!=2||!sv_memory_readable((void*)pair->elements,2*sizeof(SvThunkVar)))return SV_ERR_INTERNAL;
        const SvThunkVar* values=(const SvThunkVar*)pair->elements;
        if(values[0].tag!=SV_THUNK_TAG_INT64||values[1].tag!=SV_THUNK_TAG_DOUBLE)return SV_ERR_INTERNAL;
        yyjson_mut_val* p=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_val(points,p);
        yyjson_mut_arr_add_sint(c->doc,p,(int64_t)values[0].value);yyjson_mut_arr_add_real(c->doc,p,sv_thunk_double_value(&values[1]));
    }
    return SV_OK;
}
static bool curve_ranges_snapshot(Capture* c,sv_automation_t* curve,yyjson_mut_val* parent) {
    yyjson_val* queries=yyjson_obj_get(c->automation_query,"rangeQueries");if(!queries)return true;
    if(!yyjson_is_arr(queries)||yyjson_arr_size(queries)>64)return false;
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"Automation.getPoints")){entry=&sv_thunk_tables[i];break;}
    if(!sv_thunk_arity_is_exact(entry,2)||!((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(curve,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_AUTOMATION,0))return false;
    bool created=api_sv_session_env()==NULL;int status=created?api_sv_session_begin():SV_OK;
    if(status==SV_OK)status=api_sv_session_wire();
    g_sessionEnv=api_sv_session_env();
    SvThunkVar self={0};if(status==SV_OK)status=sv_thunk_wrap_object(&self,curve);
    yyjson_mut_val* records=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,parent,"ranges",records);
    yyjson_mut_obj_add_uint(c->doc,parent,"rangeTable",entry->table);yyjson_mut_obj_add_uint(c->doc,parent,"rangeGui",GetCurrentThreadId());
    size_t i,max;yyjson_val* q;
    yyjson_arr_foreach(queries,i,max,q) {
        if(status!=SV_OK)break;
        yyjson_val* begin=yyjson_obj_get(q,"begin"),*end=yyjson_obj_get(q,"end");
        if(!yyjson_is_int(begin)||!yyjson_is_int(end)){status=SV_ERR_INVALID_ARG;break;}
        int64_t b=yyjson_get_sint(begin),e=yyjson_get_sint(end);SvThunkVar args[2]={{SV_THUNK_TAG_INT64,(uint64_t)b},{SV_THUNK_TAG_INT64,(uint64_t)e}},result={0};
        yyjson_mut_val* record=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(records,record);
        yyjson_mut_obj_add_sint(c->doc,record,"begin",b);yyjson_mut_obj_add_sint(c->doc,record,"end",e);
        status=sv_thunk_invoke((void*)entry->table,&self,args,2,&result);yyjson_mut_obj_add_int(c->doc,record,"invokeStatus",status);yyjson_mut_obj_add_uint(c->doc,record,"resultTag",result.tag);
        if(status==SV_OK)status=curve_range_pairs(c,&result,record);
        yyjson_mut_obj_add_int(c->doc,record,"decodeStatus",status);
        int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,record,"releaseStatus",cleanup);if(status==SV_OK)status=cleanup;
    }
    if(created){int finish=api_sv_session_finish();if(status==SV_OK)status=finish;g_sessionEnv=NULL;}
    yyjson_mut_obj_add_int(c->doc,parent,"rangeStatus",status);return status==SV_OK;
}
