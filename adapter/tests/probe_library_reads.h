/* Synchronous GUI-only library enumeration through maintained official
 * closures, matching sv_track.c track_validate_library. No Project container
 * offsets, raw model writes, ownership transfer or public API additions.
 * Complete c-getters-static-v1/v2 under object-creation-v1 proves count/index
 * closures; bindingUnwrap BC2FA0 returns a borrowed NestedObject. Project
 * retains library models; each owned result keeps its wrapper alive for the
 * actual C Note reads. Never release synthetic self or borrowed raw models. */
static bool library_snapshot(Capture* c,yyjson_mut_val* snapshot) {
    const SvThunkTableEntry *count_entry=NULL,*group_entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++) {
        if(!strcmp(sv_thunk_tables[i].name,"Project.getNumNoteGroupsInLibrary"))count_entry=&sv_thunk_tables[i];
        if(!strcmp(sv_thunk_tables[i].name,"Project.getNoteGroup"))group_entry=&sv_thunk_tables[i];
    }
    int status=SV_OK;
    bool created=false;
    yyjson_mut_doc* d=c->doc;
    yyjson_mut_val* library=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,snapshot,"library",library);
    if(!sv_thunk_arity_is_exact(count_entry,0)||!sv_thunk_arity_is_exact(group_entry,1))status=SV_ERR_UNSUPPORTED;
    if(status==SV_OK) {
        created=api_sv_session_env()==NULL;
        if(created)status=api_sv_session_begin();
        if(status==SV_OK)status=api_sv_session_wire();
        g_sessionEnv=api_sv_session_env();
    }
    SvThunkVar self={0},result={0};
    int count=0;
    if(status==SV_OK)status=sv_thunk_wrap_object(&self,c->project);
    if(status==SV_OK)status=sv_thunk_invoke((void*)count_entry->table,&self,NULL,0,&result);
    if(status==SV_OK) {
        if(result.tag!=SV_THUNK_TAG_NUMBER)status=SV_ERR_INTERNAL;
        else {
            count=sv_thunk_number_value(&result);
            if(count<0||count>4096)status=SV_ERR_NOT_READY;
        }
    }
    int cleanup=sv_thunk_native_release(&result);
    if(status==SV_OK)status=cleanup;
    for(int i=0;i<count&&status==SV_OK;i++) {
        SvThunkVar index={0};sv_thunk_var_number(&index,i+1);
        /* Rebuild immediately before EVERY invocation: other helper consumers
         * may reuse this translation unit's one synthetic wrapper shell. */
        status=sv_thunk_wrap_object(&self,c->project);
        if(status==SV_OK)status=sv_thunk_invoke((void*)group_entry->table,&self,&index,1,&result);
        void* raw=status==SV_OK&&result.tag==SV_THUNK_TAG_OBJECT
                  ?sv_thunk_probe_wrapper((void*)result.value):NULL;
        sv_note_group_t* group=NULL;
        if(raw&&sv_is_host_object(raw,SV_GROUP_ACCESS_BYTES)) {
            group=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(raw,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
            if(group&&!sv_memory_readable(group,SV_GROUP_ACCESS_BYTES))group=NULL;
        }
        if(status==SV_OK&&!group)status=SV_ERR_INTERNAL;
        if(status==SV_OK) {
            yyjson_mut_val* item=yyjson_mut_obj(d),*notes=yyjson_mut_arr(d);
            yyjson_mut_arr_add_val(library,item);
            yyjson_mut_obj_add_uint(d,item,"model",(uintptr_t)group);
            text(d,item,"uuid",api_sv_note_group_get_uuid(group));
            text(d,item,"name",api_sv_note_group_get_name(group));
            yyjson_mut_obj_add_val(d,item,"notes",notes);
            if(!snapshot_notes(c,group,notes,true))status=SV_ERR_NOT_READY;
        }
        cleanup=sv_thunk_native_release(&result);
        if(status==SV_OK)status=cleanup;
    }
    if(created) {
        int finish=api_sv_session_finish();
        if(status==SV_OK)status=finish;
        g_sessionEnv=NULL;
    }
    yyjson_mut_obj_add_int(d,snapshot,"libraryReadStatus",status);
    return status==SV_OK;
}
