/* Current native registration records, plus a genuine public C session end.
 * This probe never unregisters directly or dereferences callback/env values. */
_Static_assert(sizeof(SvProbeSelectionCallbackArray)==SV_SELECTION_CB_ARRAY_BYTES,"callback array layout");
_Static_assert(sizeof(SvProbeSelectionCallbackNode)==SV_SELECTION_CB_NODE_BYTES,"callback node layout");
_Static_assert(sizeof(SvProbeSelectionCallbackRecord)==SV_SELECTION_CB_RECORD_BYTES,"callback record layout");
typedef struct {
    Capture* capture;
    yyjson_mut_val* root;
    bool end;
    int status;
} SelectionCallbackProbe;

static bool selection_callback_registry_read(Capture* c,yyjson_mut_val* result,uintptr_t watched) {
    uintptr_t manager=0,window=0,arrangement=0,selection=0,vtable=0;
    if(!read_host(SV_SELECTION_CB_MANAGER_SLOT,&manager,sizeof(manager)))return false;
    window=(uintptr_t)((SvHostActiveWindowFn)SV_VA_GET_ACTIVE_WINDOW)();
    if(!read_host(window+SV_SELECTION_CB_WINDOW_ARRANGEMENT,&arrangement,sizeof(arrangement))||!arrangement)return false;
    selection=arrangement+SV_SELECTION_CB_ARRANGEMENT_SELECTION;
    if(!read_host(selection,&vtable,sizeof(vtable))||vtable!=SV_SELECTION_CB_SELECTION_VTABLE)return false;
    uintptr_t environment=(uintptr_t)api_sv_session_env();uint8_t finished=0;
    if(environment&&!read_host(environment+SV_SELECTION_CB_ENV_FINISHED,&finished,sizeof(finished)))return false;
    if(finished>1)return false;
    yyjson_mut_obj_add_uint(c->doc,result,"manager",manager);
    yyjson_mut_obj_add_uint(c->doc,result,"window",window);
    yyjson_mut_obj_add_uint(c->doc,result,"arrangement",arrangement);
    yyjson_mut_obj_add_uint(c->doc,result,"selection",selection);
    yyjson_mut_obj_add_uint(c->doc,result,"environment",environment);
    yyjson_mut_obj_add_val(c->doc,result,"finished",environment?yyjson_mut_bool(c->doc,finished!=0):yyjson_mut_null(c->doc));
    yyjson_mut_val* records=yyjson_mut_arr(c->doc);yyjson_mut_obj_add_val(c->doc,result,"records",records);
    uintptr_t buckets=0;int32_t bucket_count=0,entry_count=0;
    if(manager) {
        if(!sv_memory_readable((void*)manager,SV_SELECTION_CB_MANAGER_BYTES)||
           !read_host(manager,&vtable,sizeof(vtable))||vtable!=SV_SELECTION_CB_MANAGER_VTABLE||
           !read_host(manager+SV_SELECTION_CB_MANAGER_BUCKETS,&buckets,sizeof(buckets))||
           !read_host(manager+SV_SELECTION_CB_MANAGER_BUCKET_COUNT,&bucket_count,sizeof(bucket_count))||
           !read_host(manager+SV_SELECTION_CB_MANAGER_ENTRY_COUNT,&entry_count,sizeof(entry_count))||
           bucket_count<0||bucket_count>SV_SELECTION_CB_MAX_BUCKETS||
           entry_count<0||entry_count>SV_SELECTION_CB_MAX_NODES||
           (bucket_count&&!sv_memory_readable((void*)buckets,(size_t)bucket_count*sizeof(uintptr_t))))return false;
    }
    uintptr_t seen[SV_SELECTION_CB_MAX_NODES];size_t nodes=0,total=0,matched=0,selected_matched=0;
    for(int32_t bucket=0;bucket<bucket_count;bucket++) {
        uintptr_t node=0,first=0;
        if(!read_host(buckets+(size_t)bucket*sizeof(uintptr_t),&node,sizeof(node)))return false;
        first=node;
        while(node) {
            if(nodes>=SV_SELECTION_CB_MAX_NODES)return false;
            for(size_t i=0;i<nodes;i++)if(seen[i]==node)return false;
            seen[nodes++]=node;
            SvProbeSelectionCallbackNode before,after;
            if(!read_host(node,&before,sizeof(before)))return false;
            for(unsigned kind=0;kind<2;kind++) {
                const SvProbeSelectionCallbackArray* array=kind?&before.clear_callbacks:&before.selection_callbacks;
                if(array->capacity<0||array->count<0||array->count>array->capacity||
                   array->count>SV_SELECTION_CB_MAX_RECORDS||
                   (array->count&&!sv_memory_readable((void*)array->data,(size_t)array->count*sizeof(SvProbeSelectionCallbackRecord))))return false;
                for(int32_t i=0;i<array->count;i++) {
                    if(total++>=SV_SELECTION_CB_MAX_RECORDS)return false;
                    SvProbeSelectionCallbackRecord record,again;
                    uintptr_t address=array->data+(size_t)i*sizeof(record);
                    if(!read_host(address,&record,sizeof(record))||!read_host(address,&again,sizeof(again))||memcmp(&record,&again,sizeof(record)))return false;
                    yyjson_mut_val* item=yyjson_mut_obj(c->doc);yyjson_mut_arr_add_val(records,item);
                    yyjson_mut_obj_add_uint(c->doc,item,"selection",before.selection);
                    text(c->doc,item,"kind",kind?"clear":"selection");
                    yyjson_mut_obj_add_uint(c->doc,item,"tag",record.tag);
                    yyjson_mut_obj_add_uint(c->doc,item,"value",record.value);
                    yyjson_mut_obj_add_uint(c->doc,item,"environment",record.environment);
                    if(record.environment==watched) {matched++;if(before.selection==selection)selected_matched++;}
                }
            }
            if(!read_host(node,&after,sizeof(after))||memcmp(&before,&after,sizeof(before)))return false;
            node=before.next;
        }
        if(!read_host(buckets+(size_t)bucket*sizeof(uintptr_t),&node,sizeof(node))||node!=first)return false;
    }
    uintptr_t again_manager=0,again_buckets=0,again_arrangement=0;int32_t again_count=0,again_entries=0;
    if(nodes!=(size_t)entry_count||!read_host(SV_SELECTION_CB_MANAGER_SLOT,&again_manager,sizeof(again_manager))||again_manager!=manager||
       !read_host(window+SV_SELECTION_CB_WINDOW_ARRANGEMENT,&again_arrangement,sizeof(again_arrangement))||again_arrangement!=arrangement)return false;
    if(manager&&(!read_host(manager+SV_SELECTION_CB_MANAGER_BUCKETS,&again_buckets,sizeof(again_buckets))||again_buckets!=buckets||
       !read_host(manager+SV_SELECTION_CB_MANAGER_BUCKET_COUNT,&again_count,sizeof(again_count))||again_count!=bucket_count||
       !read_host(manager+SV_SELECTION_CB_MANAGER_ENTRY_COUNT,&again_entries,sizeof(again_entries))||again_entries!=entry_count))return false;
    yyjson_mut_obj_add_int(c->doc,result,"bucketCount",bucket_count);
    yyjson_mut_obj_add_int(c->doc,result,"entryCount",entry_count);
    yyjson_mut_obj_add_uint(c->doc,result,"matchingEnvironment",matched);
    yyjson_mut_obj_add_uint(c->doc,result,"matchingSelectionEnvironment",selected_matched);
    return true;
}

static void selection_callback_probe_main(void* parameter) {
    SelectionCallbackProbe* probe=parameter;Capture* c=probe->capture;
    uintptr_t watched=(uintptr_t)api_sv_session_env();
    yyjson_mut_val* result=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,probe->root,"selectionCallbacks",result);
    text(c->doc,result,"mode",probe->end?"end":"read");
    yyjson_mut_obj_add_uint(c->doc,result,"thread",GetCurrentThreadId());
    yyjson_mut_obj_add_uint(c->doc,result,"watchedEnvironment",watched);
    yyjson_mut_val* before=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,result,"before",before);
    probe->status=SV_ERR_NOT_READY;
    if(!selection_callback_registry_read(c,before,watched))return;
    if(probe->end) {
        int ended=api_sv_session_end();
        yyjson_mut_obj_add_int(c->doc,result,"endStatus",ended);
        yyjson_mut_obj_add_uint(c->doc,result,"environmentAfterEnd",(uintptr_t)api_sv_session_env());
        yyjson_mut_obj_add_bool(c->doc,result,"activeAfterEnd",api_sv_session_is_active());
        if(ended!=SV_OK){probe->status=ended;return;}
    }
    yyjson_mut_val* after=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,result,"after",after);
    if(selection_callback_registry_read(c,after,watched))probe->status=SV_OK;
}

static int selection_callbacks_probe(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    const char* mode=yyjson_get_str(yyjson_obj_get(yyjson_obj_get(request,"selectionCallbacks"),"mode"));
    if(!mode||(strcmp(mode,"read")&&strcmp(mode,"end")))return SV_ERR_INVALID_ARG;
    SelectionCallbackProbe probe={c,root,!strcmp(mode,"end"),SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(selection_callback_probe_main,&probe))return SV_ERR_NOT_READY;
    return probe.status;
}
