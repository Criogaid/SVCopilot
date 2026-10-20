/* GUI-only diagnostic. Constants/types/evidence live in the single
 * SV_PROBE_RETAKES layout block; no mutation or additional host call. */
_Static_assert(sizeof(SvProbeRetakesCollection)==16,"retake collection layout");
_Static_assert(sizeof(SvProbeRetakeRecord)==24,"retake record layout");

static bool retakes_read(Capture* c,sv_note_t* note,yyjson_mut_val* output) {
    uintptr_t list=(uintptr_t)note+SV_NOTE_PROBE_FIELD_RETAKES;
    SvProbeRetakesCollection before={0},after={0};
    int32_t active=0,active_after=0;
    uintptr_t pointers[SV_RETAKES_PROBE_MAX_COUNT]={0};
    SvProbeRetakeRecord records[SV_RETAKES_PROBE_MAX_COUNT];
    if(!note||!read_host(list+SV_RETAKES_PROBE_FIELD_COLLECTION,&before,sizeof(before))||
       !read_host(list+SV_RETAKES_PROBE_FIELD_ACTIVE,&active,sizeof(active))||
       before.count<0||before.count>SV_RETAKES_PROBE_MAX_COUNT||before.capacity<before.count||
       (before.count&&(!before.data||!read_host(before.data,pointers,(size_t)before.count*sizeof(uintptr_t)))))return false;
    for(int32_t i=0;i<before.count;i++) {
        if(!pointers[i]||!read_host(pointers[i],&records[i],sizeof(records[i]))||records[i].liked>1)return false;
    }
    /* Recheck all inputs before publishing JSON. Padding is checked only for
     * stability, never exposed or treated as semantic/fixture state. */
    for(int32_t i=0;i<before.count;i++) {
        uintptr_t pointer=0;SvProbeRetakeRecord record;
        if(!read_host(before.data+(size_t)i*sizeof(uintptr_t),&pointer,sizeof(pointer))||pointer!=pointers[i]||
           !read_host(pointer,&record,sizeof(record))||memcmp(&record,&records[i],sizeof(record)))return false;
    }
    if(!read_host(list+SV_RETAKES_PROBE_FIELD_COLLECTION,&after,sizeof(after))||memcmp(&before,&after,sizeof(before))||
       !read_host(list+SV_RETAKES_PROBE_FIELD_ACTIVE,&active_after,sizeof(active_after))||active!=active_after)return false;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d),*takes=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,output,"retakesRaw",value);
    yyjson_mut_obj_add_int(d,value,"count",before.count);
    yyjson_mut_obj_add_int(d,value,"activeTakeId",active);
    yyjson_mut_obj_add_val(d,value,"takes",takes);
    for(int32_t i=0;i<before.count;i++) {
        const SvProbeRetakeRecord* record=&records[i];yyjson_mut_val* item=yyjson_mut_obj(d);
        yyjson_mut_arr_add_val(takes,item);
        yyjson_mut_obj_add_int(d,item,"id",record->id);
        yyjson_mut_obj_add_bool(d,item,"liked",record->liked!=0);
        yyjson_mut_obj_add_uint(d,item,"seedDuration",record->seed_duration);
        yyjson_mut_obj_add_uint(d,item,"seedPitch",record->seed_pitch);
        yyjson_mut_obj_add_uint(d,item,"seedTimbre",record->seed_timbre);
        yyjson_mut_obj_add_int(d,item,"aux",record->aux);
    }
    return true;
}
