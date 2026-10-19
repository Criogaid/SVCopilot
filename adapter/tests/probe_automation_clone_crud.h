/* build131585 automation-clone-crud-v1/static-v2/static-replay-v3(84).
 * Only official closures on two held, typed, detached clone owners. All
 * state changes are GUI calls; source/sibling/four trees/history observed
 * after every call. No raw writes, attached transfer or invented undo. */
static bool clone_crud_phase(Capture* c,sv_automation_t* source,sv_automation_t* clones[2],yyjson_mut_val* rows,const char* label) {
    yyjson_mut_val* phase=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(rows,phase);text(c->doc,phase,"phase",label);yyjson_mut_obj_add_uint(c->doc,phase,"gui",GetCurrentThreadId());
    const char* names[]={"source","first","second"};sv_automation_t* curves[]={source,clones[0],clones[1]};
    for(int i=0;i<3;i++){yyjson_mut_val* state=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,phase,names[i],state);if(!clone_curve_state(c,curves[i],state))return false;}
    return history_read(c,phase);
}
static int clone_crud(Capture* c,sv_automation_t* source,SvThunkVar owners[2],yyjson_mut_val* parent) {
    yyjson_val* operations=yyjson_obj_get(c->automation_query,"cloneMutations");if(!operations)return SV_OK;
    size_t count=yyjson_arr_size(operations);if(!yyjson_is_arr(operations)||!count||count>24)return SV_ERR_INVALID_ARG;
    sv_automation_t* clones[2]={sv_thunk_probe_wrapper((void*)owners[0].value),sv_thunk_probe_wrapper((void*)owners[1].value)};
    if(!clones[0]||!clones[1]||clones[0]==clones[1]||clones[0]==source||clones[1]==source)return SV_ERR_INTERNAL;
    for(int i=0;i<2;i++){uintptr_t provider=1;if(!read_host((uintptr_t)clones[i]+SV_NESTED_FIELD_INDEX_PROVIDER,&provider,sizeof(provider))||provider)return SV_ERR_NOT_READY;}
    yyjson_mut_val* out=yyjson_mut_obj(c->doc),*phases=yyjson_mut_arr(c->doc),*calls=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,parent,"mutations",out);yyjson_mut_obj_add_val(c->doc,out,"phases",phases);yyjson_mut_obj_add_val(c->doc,out,"calls",calls);
    if(!clone_crud_phase(c,source,clones,phases,"before"))return SV_ERR_INTERNAL;
    for(size_t i=0;i<count;i++) {
        yyjson_val* op=yyjson_arr_get(operations,i),*args=yyjson_obj_get(op,"args"),*target=yyjson_obj_get(op,"clone");const char* method=yyjson_get_str(yyjson_obj_get(op,"method")),*label=yyjson_get_str(yyjson_obj_get(op,"label"));
        size_t n=yyjson_arr_size(args);if(!method||!label||strlen(label)>80||!yyjson_is_arr(args)||n>2||!yyjson_is_int(target)||yyjson_get_sint(target)<0||yyjson_get_sint(target)>1)return SV_ERR_INVALID_ARG;
        bool add=!strcmp(method,"Automation.add"),remove=!strcmp(method,"Automation.remove"),clear=!strcmp(method,"Automation.removeAll");
        if((!add&&!remove&&!clear)||(add&&n!=2)||(remove&&(n<1||n>2))||(clear&&n))return SV_ERR_INVALID_ARG;
        SvThunkVar argv[2]={{0},{0}},result={0};
        for(size_t j=0;j<n;j++) {
            yyjson_val* v=yyjson_arr_get(args,j);
            if(add&&j==1){if(!yyjson_is_num(v)||!isfinite(yyjson_get_num(v))||fabs(yyjson_get_num(v))>1000000)return SV_ERR_INVALID_ARG;double value=yyjson_get_num(v);argv[j].tag=SV_THUNK_TAG_DOUBLE;memcpy(&argv[j].value,&value,sizeof(value));}
            else {if(!yyjson_is_int(v)||yyjson_get_sint(v)<0||yyjson_get_sint(v)>INT64_C(1000000000000000))return SV_ERR_INVALID_ARG;argv[j]=(SvThunkVar){SV_THUNK_TAG_INT64,(uint64_t)yyjson_get_sint(v)};}
        }
        SvThunkVar borrowed[2];memcpy(borrowed,argv,sizeof(argv));const SvThunkTableEntry* entry=NULL;
        for(int e=0;e<sv_thunk_table_count;e++)if(!strcmp(sv_thunk_tables[e].name,method)){entry=&sv_thunk_tables[e];break;}
        if(!entry||!sv_thunk_arity_accepts(entry,(int)n))return SV_ERR_UNSUPPORTED;
        yyjson_mut_val* record=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(calls,record);text(c->doc,record,"label",label);text(c->doc,record,"method",method);yyjson_mut_obj_add_uint(c->doc,record,"table",entry->table);yyjson_mut_obj_add_uint(c->doc,record,"gui",GetCurrentThreadId());yyjson_mut_obj_add_int(c->doc,record,"clone",yyjson_get_sint(target));yyjson_mut_obj_add_uint(c->doc,record,"arity",n);
        int status=sv_thunk_invoke((void*)entry->table,&owners[yyjson_get_sint(target)],argv,(int)n,&result);yyjson_mut_obj_add_int(c->doc,record,"invokeStatus",status);yyjson_mut_obj_add_uint(c->doc,record,"tag",result.tag);yyjson_mut_obj_add_uint(c->doc,record,"value",result.value);
        if(status==SV_OK&&result.tag!=(clear?SV_THUNK_TAG_VOID:SV_THUNK_TAG_BOOL))status=SV_ERR_INTERNAL;
        int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(c->doc,record,"releaseStatus",cleanup);yyjson_mut_obj_add_bool(c->doc,record,"argumentsStable",!memcmp(borrowed,argv,sizeof(argv)));if(status==SV_OK)status=cleanup;
        if(status!=SV_OK)return status;
        if(!clone_crud_phase(c,source,clones,phases,label))return SV_ERR_INTERNAL;
    }
    yyjson_mut_obj_add_int(c->doc,out,"status",SV_OK);return SV_OK;
}
