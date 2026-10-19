/* Real host-owned brackets; no model writes, hooks or borrowed-owner cleanup.
 * Effective signatures/VAs live in layout. Protected error path uses actual
 * SDK session_eval; the older Lua skill's handwritten invocation is not used.
 * SCOPED LIVE pending-edit-v1 read359/reject270:4 read brackets +2 protected
 * rejection brackets,2 Control clones/5 Lua errors, full restore. Equal-valued
 * clones only; nested edits, divergent values, per-free/observer unproved. */
static int pc_pending_phase(PcWrite* c,sv_note_group_t* group,int index,const char* key) {
    yyjson_mut_doc* d=c->cap->doc;yyjson_mut_val* phase=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,c->out,key,phase);
    void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    int32_t notes=-1,children=-1,deferred=-1;uint8_t active=255;
    if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_UNFINISHED_EDITS,&notes,sizeof(notes))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOTS,&children,sizeof(children))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE,&active,sizeof(active))||!read_host((uintptr_t)typed+SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT,&deferred,sizeof(deferred)))return SV_ERR_NOT_READY;
    yyjson_mut_obj_add_int(d,phase,"notesPending",notes);yyjson_mut_obj_add_int(d,phase,"controlsPending",children);yyjson_mut_obj_add_int(d,phase,"childActive",active);yyjson_mut_obj_add_int(d,phase,"deferred",deferred);
    yyjson_mut_obj_add_bool(d,phase,"sessionActive",api_sv_session_is_active());yyjson_mut_obj_add_int(d,phase,"commits",api_sv_session_commit_count());
    sv_note_t* note=api_sv_note_group_get_note(group,0);uintptr_t clone=0;uint8_t time_active=255;
    if(!note||!read_host((uintptr_t)note+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||!read_host((uintptr_t)note+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&time_active,sizeof(time_active)))return SV_ERR_NOT_READY;
    yyjson_mut_val* n=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,phase,"note",n);note_values(d,n,note);yyjson_mut_obj_add_uint(d,n,"clone",clone);yyjson_mut_obj_add_uint(d,n,"timeActive",time_active);
    SvThunkVar owner={0};void* raw=NULL;const char* type=NULL;int status=pc_get_owned(group,index,&owner,&raw,&type);
    if(status==SV_OK)status=pc_record(c,raw,type,phase,"control");
    yyjson_mut_val* value=yyjson_mut_obj_get(phase,"control");uintptr_t child_clone=yyjson_mut_get_uint(yyjson_mut_obj_get(value,"clone"));
    if(status==SV_OK&&child_clone)status=pc_record(c,(void*)(child_clone+SV_PITCH_CONTROL_NESTED_OFFSET),type,phase,"controlClone");
    int released=sv_thunk_native_release(&owner);yyjson_mut_obj_add_int(d,phase,"ownerReleaseStatus",released);if(status==SV_OK)status=released;
    if(!history_read(c->cap,phase))status=SV_ERR_NOT_READY;
    return status;
}
static int pc_pending_lua(PcWrite* c) {
    const char* path=yyjson_get_str(yyjson_obj_get(c->query,"luaOutput"));
    const char* prefix="E:/Github/SV2/captures/revalidation-20261018/pending-edit-v1/";
    if(!path||strncmp(path,prefix,strlen(prefix))||strstr(path,"..")||strlen(path)>1024)return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)path;*p;p++)if(*p<32||*p>126||*p=='\\'||*p==']')return SV_ERR_INVALID_ARG;
    const char* uuid=yyjson_get_str(yyjson_obj_get(c->query,"uuid"));if(!uuid||strlen(uuid)!=36)return SV_ERR_INVALID_ARG;
    for(const char* p=uuid;*p;p++)if(!((*p>='0'&&*p<='9')||(*p>='a'&&*p<='f')||*p=='-'))return SV_ERR_INVALID_ARG;
    static const char body[]=
      "local f=assert(io.open(CAPTURE,'wb'))\n"
      "local function hex(v) return (tostring(v):gsub('.',function(c) return string.format('%%02x',string.byte(c)) end)) end\n"
      "local function field(e,k) if type(e)=='table' then return e[k] end return nil end\n"
      "local function record(label,ok,e) f:write(label,'\\t',tostring(ok),'\\t',hex(type(e)),'\\t',hex(field(e,'name')),'\\t',hex(field(e,'methodName')),'\\t',hex(field(e,'message')),'\\t',hex(tostring(e)),'\\n');f:flush() end\n"
      "local gr=SV:getProject():getTrack(%d):getGroupReference(%d):getTarget()\n"
      "assert(gr:getUUID()=='%s');local p=gr:getPitchControl(%d)\n"
      "local cases={{'position',function() p:setPosition(p:getPosition()+123) end},{'pitch',function() p:setPitch(63.125) end}}\n"
      "if %s then cases[#cases+1]={'points',function() p:setPoints({{0,.25},{100,.5}}) end} end\n"
      "for _,v in ipairs(cases) do local ok,e=pcall(v[2]);record(v[1],ok,e);assert(not ok) end\n"
      "record('continued',true,'all caught');assert(f:close())\n";
    int ti=(int)yyjson_get_sint(yyjson_obj_get(c->query,"track")),ri=(int)yyjson_get_sint(yyjson_obj_get(c->query,"ref")),index=(int)yyjson_get_sint(yyjson_obj_get(c->query,"controlIndex"));
    bool curve=yyjson_get_bool(yyjson_obj_get(c->query,"curve"));char source[8192],script[6000];
    int n=snprintf(script,sizeof(script),body,ti+1,ri+1,uuid,index+1,curve?"true":"false");if(n<0||(size_t)n>=sizeof(script))return SV_ERR_INVALID_ARG;
    n=snprintf(source,sizeof(source),"local CAPTURE=[[%s]]\n%s",path,script);if(n<0||(size_t)n>=sizeof(source))return SV_ERR_INVALID_ARG;
    text(c->cap->doc,c->out,"luaSource",source);text(c->cap->doc,c->out,"luaOutput",path);
    int status=api_sv_session_eval(source);yyjson_mut_obj_add_int(c->cap->doc,c->out,"evalStatus",status);return status;
}
/* Static gate control-transient-v1/static-replay-v2: borrowed call-local
 * six floats, actual complete RTTI receiver, known slot target, ignored return.
 * No native copy/release of the borrowed coefficients or raw model writes.
 * SCOPED LIVE control-transient-v1/live-v1/replay-v1(331): four transforms
 * across two brackets, divergent canonical/saved getters,4undo/2redo and
 * complete sample restoration. Arbitrary matrices/nested edits unproved. */
static int pc_pending_transform(PcWrite* c,sv_note_group_t* group,int index,int step) {
    SvThunkVar owner={0};void* nested=NULL;const char* type=NULL;int status=pc_get_owned(group,index,&owner,&nested,&type);
    if(status==SV_OK) {
        bool curve=!strcmp(type,"PitchControlCurve");
        void* complete=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(nested,0,(void*)SV_TD_NESTED_OBJECT,(void*)(curve?SV_TD_PITCH_CONTROL_CURVE:SV_TD_PITCH_CONTROL_POINT),0);
        uintptr_t vt=0,entry=0,clone=0;uintptr_t expected=curve?SV_VA_PITCH_CURVE_TRANSFORM:SV_VA_PITCH_POINT_TRANSFORM;
        if(!complete||!read_host((uintptr_t)complete,&vt,sizeof(vt))||!read_host(vt+SV_PITCH_CONTROL_TRANSFORM_SLOT_OFFSET,&entry,sizeof(entry))||entry!=expected||!read_host((uintptr_t)complete+SV_PITCH_CONTROL_FIELD_UNDO_CLONE,&clone,sizeof(clone))||!clone)status=SV_ERR_NOT_READY;
        else {
            const float matrix[6]={1,0,16.0f*step,0,1,(float)step};float before[6];memcpy(before,matrix,sizeof(matrix));
            ((SvHostPitchControlTransformFn)entry)(complete,matrix);
            if(memcmp(before,matrix,sizeof(matrix)))status=SV_ERR_INTERNAL;
            yyjson_mut_val* input=yyjson_mut_arr(c->cap->doc);yyjson_mut_obj_add_val(c->cap->doc,c->out,step==1?"matrix1":"matrix2",input);
            for(size_t i=0;i<6;i++)yyjson_mut_arr_add_real(c->cap->doc,input,matrix[i]);
            yyjson_mut_obj_add_uint(c->cap->doc,c->out,step==1?"transformEntry1":"transformEntry2",entry);
        }
    }
    int cleanup=sv_thunk_native_release(&owner);yyjson_mut_obj_add_int(c->cap->doc,c->out,step==1?"transformRelease1":"transformRelease2",cleanup);
    return status==SV_OK?cleanup:status;
}
static int pc_pending_run(PcWrite* c,const char* mode) {
    bool transform=!strcmp(mode,"pending-transform");
    bool child=!strcmp(mode,"pending-child")||transform,reject=!strcmp(mode,"pending-reject");
    if(!child&&!reject&&strcmp(mode,"pending-note"))return SV_ERR_INVALID_ARG;
    sv_note_group_t* group=pc_setter_group(c);yyjson_val* ci=yyjson_obj_get(c->query,"controlIndex");
    if(!group||!yyjson_is_int(ci)||yyjson_get_sint(ci)<0||yyjson_get_sint(ci)>=4096||api_sv_note_group_get_num_notes(group)<1)return SV_ERR_INVALID_ARG;
    int index=(int)yyjson_get_sint(ci);void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
    int32_t count=0,deferred=-1;if(!typed||!read_host((uintptr_t)typed+SV_GROUP_FIELD_PITCH_CONTROL_COUNT,&count,sizeof(count))||index>=count||!read_host((uintptr_t)typed+SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT,&deferred,sizeof(deferred))||deferred||!pc_group_pending(c,group,"initialCounters"))return SV_ERR_NOT_READY;
    int status=pc_pending_phase(c,group,index,"beforePrepare");bool prepared=false,committed=false;
    if(status==SV_OK&&transform){status=api_sv_project_new_undo_record(c->cap->project);yyjson_mut_obj_add_int(c->cap->doc,c->out,"boundaryStatus",status);}
    if(status==SV_OK) {
        if(child)((SvHostControlUndoPrepareFn)SV_VA_CONTROL_UNDO_PREPARE)(typed,index,1);
        else ((SvHostNoteUndoPrepareFn)SV_VA_NOTE_UNDO_PREPARE)(typed,0);
        prepared=true;status=pc_pending_phase(c,group,index,"prepared");
        yyjson_mut_val* phase=yyjson_mut_obj_get(c->out,"prepared");
        if(status==SV_OK&&(yyjson_mut_get_int(yyjson_mut_obj_get(phase,"notesPending"))!=(child?0:1)||yyjson_mut_get_int(yyjson_mut_obj_get(phase,"controlsPending"))!=(child?1:0)))status=SV_ERR_INTERNAL;
        if(status==SV_OK&&reject) {
            status=pc_pending_lua(c);g_sessionEnv=api_sv_session_env();
            if(status==SV_OK)status=pc_pending_phase(c,group,index,"afterRejection");
        }
        for(int step=1;status==SV_OK&&transform&&step<=2;step++) {
            status=pc_pending_transform(c,group,index,step);
            if(status==SV_OK)status=pc_pending_phase(c,group,index,step==1?"transformed1":"transformed2");
        }
        // Close the acquired bracket exactly once, even if a protected eval
        // fails/discards its environment. Group snapshot ownership is separate.
        if(child)index=((SvHostControlUndoCommitFn)SV_VA_CONTROL_UNDO_COMMIT)(typed,index,-1,1);
        else ((SvHostNoteUndoCommitFn)SV_VA_NOTE_UNDO_COMMIT)(typed,0,-1,1);
        committed=true;yyjson_mut_obj_add_int(c->cap->doc,c->out,"committedIndex",index);
        if(status==SV_OK)status=pc_pending_phase(c,group,index,"committed");
    }
    yyjson_mut_obj_add_bool(c->cap->doc,c->out,"prepareCalled",prepared);yyjson_mut_obj_add_bool(c->cap->doc,c->out,"commitCalled",committed);
    return status;
}
