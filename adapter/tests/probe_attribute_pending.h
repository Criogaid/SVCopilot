/* Real host-owned pending bracket, closed once on GUI before session finish.
 * No canonical writes; official Lua pcall contains host error propagation. */
typedef struct {
    Capture* capture;yyjson_val* request;yyjson_mut_val* out;
    const char* mode;const char* source;DWORD gui;int status,finish;
} AttrPending;
static int attr_pending_record(AttrPending* c,NoteTarget* t,const char* key) {
    yyjson_mut_doc* d=c->capture->doc;yyjson_mut_val* v=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,c->out,key,v);
    int32_t pending=-1,children=-1;uintptr_t clone=0;uint8_t active=255,boundary=255;int64_t onset=0,duration=0;
    uintptr_t manager=0;
    if(!read_host((uintptr_t)t->group+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending))||
       !read_host((uintptr_t)t->group+SV_GROUP_FIELD_CHILD_SNAPSHOTS,&children,sizeof(children))||
       !read_host((uintptr_t)t->attached+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||
       !read_host((uintptr_t)t->attached+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active))||
       !read_host((uintptr_t)t->attached+SV_NOTE_FIELD_SNAPSHOT_ONSET,&onset,sizeof(onset))||
       !read_host((uintptr_t)t->attached+SV_NOTE_FIELD_SNAPSHOT_DURATION,&duration,sizeof(duration))||
       !read_host((uintptr_t)c->capture->project+SV_PROJECT_FIELD_UNDO_MANAGER,&manager,sizeof(manager))||
       !read_host(manager+SV_UNDO_FIELD_NEXT_TRANSACTION,&boundary,sizeof(boundary)))return SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,v,"group",(uintptr_t)t->group);yyjson_mut_obj_add_uint(d,v,"note",(uintptr_t)t->attached);
    yyjson_mut_obj_add_int(d,v,"pending",pending);yyjson_mut_obj_add_int(d,v,"children",children);
    yyjson_mut_obj_add_uint(d,v,"clone",clone);yyjson_mut_obj_add_uint(d,v,"timeActive",active);
    yyjson_mut_obj_add_sint(d,v,"savedOnset",onset);yyjson_mut_obj_add_sint(d,v,"savedDuration",duration);
    yyjson_mut_obj_add_uint(d,v,"nextTransaction",boundary);yyjson_mut_obj_add_bool(d,v,"sessionActive",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,v,"commits",api_sv_session_commit_count());note_values(d,v,t->attached);
    if(!attr_state_note(c->capture,v,t->attached,"raw")||!history_read(c->capture,v))return SV_ERR_NOT_READY;
    if(clone&&!attr_state_note(c->capture,v,(sv_note_t*)clone,"cloneRaw"))return SV_ERR_NOT_READY;
    int status=attr_official_result(c->capture,t->attached,v);yyjson_mut_obj_add_int(d,v,"getterStatus",status);return status;
}
static void attr_pending_main(void* parameter) {
    AttrPending* c=parameter;yyjson_mut_doc* d=c->capture->doc;c->gui=GetCurrentThreadId();c->finish=SV_OK;
    NoteTarget t={.project=c->capture->project,.query=yyjson_obj_get(c->request,"attributeTarget")};note_target_main(&t);
    c->status=SV_ERR_NOT_READY;if(!t.attached||!t.group)return;
    int32_t pending=-1;uintptr_t clone=1;uint8_t active=255;
    if(!read_host((uintptr_t)t.group+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending))||pending||
       !read_host((uintptr_t)t.attached+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||clone||
       !read_host((uintptr_t)t.attached+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active))||active)return;
    bool owned=!api_sv_session_is_active();c->status=owned?api_sv_session_begin():SV_OK;
    if(c->status==SV_OK)c->status=api_sv_session_wire();
    if(c->status==SV_OK)c->status=attr_pending_record(c,&t,"beforePrepare");
    bool prepared=false,committed=false;
    if(c->status==SV_OK) {
        ((SvHostNoteUndoPrepareFn)SV_VA_NOTE_UNDO_PREPARE)(t.group,0);prepared=true;
        c->status=attr_pending_record(c,&t,"prepared");
        if(c->status==SV_OK&&(!read_host((uintptr_t)t.group+SV_GROUP_FIELD_UNFINISHED_EDITS,&pending,sizeof(pending))||pending!=1||
           !read_host((uintptr_t)t.attached+SV_NOTE_FIELD_PITCH_SNAPSHOT,&clone,sizeof(clone))||!clone||
           !read_host((uintptr_t)t.attached+SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE,&active,sizeof(active))||active!=1))c->status=SV_ERR_INTERNAL;
        if(c->status==SV_OK&&!strcmp(c->mode,"reject")) {
            yyjson_mut_obj_add_int(d,c->out,"guardCommitsBefore",api_sv_session_commit_count());
            int guard=api_sv_note_set_pitch(t.attached,api_sv_note_get_pitch(t.attached)+1.);
            yyjson_mut_obj_add_int(d,c->out,"guardStatus",guard);
            yyjson_mut_obj_add_int(d,c->out,"guardCommitsAfter",api_sv_session_commit_count());
            if(guard!=SV_ERR_NOT_READY)c->status=SV_ERR_INTERNAL;
            if(c->status==SV_OK)c->status=api_sv_session_eval(c->source);
            yyjson_mut_obj_add_int(d,c->out,"evalStatus",c->status);
            if(c->status==SV_OK)c->status=attr_pending_record(c,&t,"afterRejection");
        }
        /* No return from within the acquired bracket. The snapshot belongs to
         * the Group, independent of an eval error discarding its environment. */
        ((SvHostNoteUndoCommitFn)SV_VA_NOTE_UNDO_COMMIT)(t.group,0,-1,1);committed=true;
        int cleanup=attr_pending_record(c,&t,"committed");if(c->status==SV_OK)c->status=cleanup;
    }
    yyjson_mut_obj_add_bool(d,c->out,"prepareCalled",prepared);yyjson_mut_obj_add_bool(d,c->out,"commitCalled",committed);
    yyjson_mut_obj_add_bool(d,c->out,"implicitSessionOwned",owned);
    if(owned&&api_sv_session_is_active())c->finish=api_sv_session_finish();
    yyjson_mut_obj_add_bool(d,c->out,"activeAfter",api_sv_session_is_active());
}
static int attr_pending(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    const char* mode=yyjson_get_str(yyjson_obj_get(request,"pendingMode"));
    if(!mode||(strcmp(mode,"read")&&strcmp(mode,"reject")))return SV_ERR_INVALID_ARG;
    const char* path=yyjson_get_str(yyjson_obj_get(request,"luaOutput"));
    const char* prefix="E:/Github/SV2/captures/revalidation-20261018/note-attributes-v1/";
    if(!path||strncmp(path,prefix,strlen(prefix))||strstr(path,"..")||strlen(path)>1024)return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)path;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')return SV_ERR_INVALID_ARG;
    static const char body[]=
      "local f=assert(io.open(CAPTURE,'wb'))\n"
      "local function hex(v) return (tostring(v):gsub('.',function(c) return string.format('%02x',string.byte(c)) end)) end\n"
      "local function field(e,k) if type(e)=='table' then return e[k] end return nil end\n"
      "local function record(label,ok,e) f:write(label,'\\t',tostring(ok),'\\t',hex(type(e)),'\\t',hex(field(e,'name')),'\\t',hex(field(e,'methodName')),'\\t',hex(field(e,'message')),'\\t',hex(tostring(e)),'\\n');f:flush() end\n"
      "local gr=SV:getProject():getTrack(1):getGroupReference(2):getTarget()\n"
      "assert(gr:getUUID()=='56a3c470-ed6b-4797-aa5c-ae21aa352877')\n"
      "local n=gr:getNote(1)\n"
      "local cases={{'sparse',function() n:setAttributes({rTone=.125}) end},\n"
      " {'empty-object',function() n:setAttributes({}) end},\n"
      " {'phonemes-array',function() n:setAttributes({phonemes={{strength=.25}}}) end}}\n"
      "for _,c in ipairs(cases) do local ok,e=pcall(c[2]);record(c[1],ok,e);assert(not ok) end\n"
      "record('continued',true,'all three caught');assert(f:close())\n";
    char source[8192];int n=snprintf(source,sizeof(source),"local CAPTURE=[[%s]]\n%s",path,body);
    if(n<0||(size_t)n>=sizeof(source))return SV_ERR_INVALID_ARG;
    yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"attributePending",out);
    text(d,out,"mode",mode);text(d,out,"source",source);text(d,out,"luaOutput",path);
    AttrPending c={.capture=capture,.request=request,.out=out,.mode=mode,.source=source,.status=SV_ERR_NOT_READY};
    yyjson_mut_obj_add_int(d,out,"commitsBefore",api_sv_session_commit_count());
    if(!api_sv_run_on_main_thread(attr_pending_main,&c))c.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_int(d,out,"status",c.status);yyjson_mut_obj_add_int(d,out,"finishStatus",c.finish);yyjson_mut_obj_add_uint(d,out,"gui",c.gui);
    yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());return c.status==SV_OK?c.finish:c.status;
}
