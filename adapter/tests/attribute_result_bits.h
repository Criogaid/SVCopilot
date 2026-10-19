/* Read an OWNED official attribute result before cleanup. Nonfinite values
 * are recorded as IEEE bits, avoiding a change to the product JSON contract. */
static yyjson_mut_val* attr_result_bits(yyjson_mut_doc* d,const SvThunkVar* v,unsigned depth) {
    if(depth>4)return NULL;
    yyjson_mut_val* out=yyjson_mut_obj(d);if(!out)return NULL;
    yyjson_mut_obj_add_uint(d,out,"tag",v->tag);
    if(v->tag==SV_THUNK_TAG_DOUBLE)yyjson_mut_obj_add_uint(d,out,"bits",v->value);
    else if(v->tag==SV_THUNK_TAG_BOOL)yyjson_mut_obj_add_uint(d,out,"boolean",(uint8_t)v->value);
    else if(v->tag==SV_THUNK_TAG_STRING)text(d,out,"text",(const char*)v->value);
    else if(v->tag==SV_THUNK_TAG_OBJECT) {
        if(!sv_memory_readable((void*)v->value,sizeof(SvThunkRawWrapper)))return NULL;
        const SvThunkRawWrapper* object=(const SvThunkRawWrapper*)v->value;
        if(object->vt!=SV_VA_WRAPPER_VT||object->count<0||object->count>13||object->capacity<object->count||
           (object->count&&!sv_memory_readable((void*)object->entries,(size_t)object->count*sizeof(SvThunkEntry))))return NULL;
        yyjson_mut_val* entries=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"entries",entries);
        const SvThunkEntry* source=(const SvThunkEntry*)object->entries;
        for(int i=0;i<object->count;i++) {
            SvThunkVar field={source[i].tag,source[i].value};yyjson_mut_val* value=attr_result_bits(d,&field,depth+1);
            if(!value)return NULL;
            yyjson_mut_val* entry=yyjson_mut_obj(d);text(d,entry,"key",(const char*)source[i].id);yyjson_mut_obj_add_val(d,entry,"value",value);yyjson_mut_arr_add_val(entries,entry);
        }
    } else if(v->tag==SV_THUNK_TAG_ARRAY) {
        if(!sv_memory_readable((void*)v->value,sizeof(SvThunkBorrowedArray)))return NULL;
        const SvThunkBorrowedArray* array=(const SvThunkBorrowedArray*)v->value;
        if(array->vt!=SV_VA_VAR_ARRAY_VTABLE||array->count<0||array->count>2||array->capacity<array->count||
           (array->count&&!sv_memory_readable((void*)array->elements,(size_t)array->count*sizeof(SvThunkVar))))return NULL;
        yyjson_mut_val* elements=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,"elements",elements);
        for(int i=0;i<array->count;i++) {
            yyjson_mut_val* element=attr_result_bits(d,&((const SvThunkVar*)array->elements)[i],depth+1);
            if(!element)return NULL;
            yyjson_mut_arr_add_val(elements,element);
        }
    } else return NULL;
    return out;
}
static int attr_official_result(Capture* capture,sv_note_t* note,yyjson_mut_val* out) {
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"Note.getAttributes")){entry=&sv_thunk_tables[i];break;}
    if(!sv_thunk_arity_is_exact(entry,0))return SV_ERR_UNSUPPORTED;
    g_sessionEnv=api_sv_session_env();if(!g_sessionEnv)return SV_ERR_NOT_READY;
    SvThunkVar self={0},result={0};int status=sv_thunk_wrap_object(&self,note);
    if(status==SV_OK)status=sv_thunk_invoke((void*)entry->table,&self,NULL,0,&result);
    if(status==SV_OK) {
        yyjson_mut_val* value=attr_result_bits(capture->doc,&result,0);
        if(value)yyjson_mut_obj_add_val(capture->doc,out,"officialNativeResult",value);else status=SV_ERR_INTERNAL;
    }
    int cleanup=sv_thunk_native_release(&result);yyjson_mut_obj_add_int(capture->doc,out,"getterCleanupStatus",cleanup);
    return status==SV_OK?cleanup:status;
}
