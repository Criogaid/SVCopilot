/* Private live bridge callbacks. The native Lua function owns its collector
 * upvalue; host async methods retain the native wrapper through their ordinary
 * Var owners. No caller code, injected function table or borrowed stack target. */
static unsigned s_callback_sequence;

static bool bridge_callback_live(BridgeHandle* handle) {
    if(!handle||!handle->callback_id||handle->callback_env!=sv_session_env()||
       !sv_memory_readable((void*)handle->value,SV_LUA_VALUE_ACCESS_BYTES)||
       *(uintptr_t*)handle->value!=SV_VA_LUA_VALUE_WRAPPER_TABLE)return false;
    uintptr_t state=*(uintptr_t*)(handle->value+SV_LUA_VALUE_FIELD_STATE);
    return state&&state==*(uintptr_t*)((uintptr_t)handle->callback_env+SV_ENV_FIELD_LUA_STATE)&&
           *(int32_t*)(handle->value+SV_LUA_VALUE_FIELD_KIND)==0;
}

static bool bridge_callback_usable(BridgeHandle* handle) {
    return bridge_callback_live(handle)&&sv_session_is_active()&&handle->callback_epoch==sv_session_callback_epoch();
}

static void bridge_callback_close(unsigned sequence,void* env) {
    if(!env||env!=sv_session_env())return;
    char source[160];snprintf(source,sizeof(source),"local q=_G.__sv2_bridge_callback_%u;if q then q.closed=true end;_G.__sv2_bridge_callback_%u=nil",sequence,sequence);
    SvThunkVar ignored={0};host_eval_value_gui(source,&ignored);sv_thunk_native_release(&ignored);
}
static void bridge_callback_cleanup(BridgeHandle* handle) {
    if(bridge_callback_live(handle))bridge_callback_close(handle->callback_id,handle->callback_env);
}

static void bridge_callback_failed_session(bool was_active,void* previous_env,
                                           char* out,size_t capacity,const char* id) {
    if(was_active)return;
    /* An existing inactive environment may own detached C factories. Finish
     * only the bracket opened here; dispose only a newly created environment. */
    sv_error_t status=SV_OK;
    if(!previous_env&&sv_session_env())status=sv_session_end();
    else if(sv_session_is_active())status=sv_session_finish();
    if(status!=SV_OK)bridge_err(out,capacity,id,-32005,"callback session cleanup failed");
}

static void bridge_callback_dispatch(const char* op,yyjson_val* params,char* out,size_t capacity,const char* id) {
    if(!strcmp(op,"callback.create")) {
        if(yyjson_obj_size(params)||s_callback_sequence==UINT_MAX) {
            bridge_err(out,capacity,id,-32602,"callback.create takes no parameters or callback IDs exhausted");return;
        }
        bool was_active=sv_session_is_active();void* previous_env=sv_session_env();
        if(!bridge_ensure_session_ready()||sv_session_begin()!=SV_OK) {
            bridge_err(out,capacity,id,-32003,"callback session not ready");
            bridge_callback_failed_session(was_active,previous_env,out,capacity,id);return;
        }
        void* creation_env=sv_session_env();
        BridgeHandleCheckpoint checkpoint;bridge_handles_checkpoint(&checkpoint);
        unsigned sequence=++s_callback_sequence;
        char source[1024];snprintf(source,sizeof(source),
            "return (function() local q={events={},dropped=0};_G.__sv2_bridge_callback_%u=q;"
            "q.callback=function(...) if q.closed then return end;if #q.events>=32 then q.dropped=q.dropped+1;return end;"
            "local e={argc=select('#',...)};for i=1,e.argc do local v=select(i,...);"
            "if v~=nil then e['arg'..i]=v end end;q.events[#q.events+1]=e end;return q.callback end)()",sequence);
        SvThunkVar value={0};sv_error_t status=host_eval_value_gui(source,&value);
        int token=status==SV_OK&&value.tag==SV_THUNK_TAG_OBJECT?bridge_handle_new(value.value,"ScriptCallback"):-1;
        sv_thunk_native_release(&value);
        BridgeHandle* handle=bridge_handle_lookup(token);
        if(!handle) {
            /* Failed evaluation already discards its environment. Do not
             * create a replacement merely to remove the old collector. */
            bridge_callback_close(sequence,creation_env);
            bridge_err(out,capacity,id,-32005,"native callback construction failed");
            bridge_callback_failed_session(was_active,previous_env,out,capacity,id);return;
        }
        handle->callback_id=sequence;handle->callback_env=sv_session_env();
        handle->callback_epoch=sv_session_callback_epoch();
        if(!bridge_callback_live(handle)) {
            bridge_callback_close(sequence,creation_env);
            bridge_handles_rollback(&checkpoint);bridge_err(out,capacity,id,-32005,"native callback identity mismatch");
            bridge_callback_failed_session(was_active,previous_env,out,capacity,id);return;
        }
        char result[128];snprintf(result,sizeof(result),"{\"__handle__\":%d,\"__type__\":\"ScriptCallback\"}",token);
        if(!bridge_ok(out,capacity,id,result)) {
            bridge_handles_rollback(&checkpoint);
            bridge_callback_failed_session(was_active,previous_env,out,capacity,id);
        }
        return;
    }
    unsigned fields=0;size_t i,n;yyjson_val *key,*member;
    yyjson_obj_foreach(params,i,n,key,member) {
        (void)member;
        unsigned bit=yyjson_equals_str(key,"handle")?1u:yyjson_equals_str(key,"limit")?2u:0u;
        if(!bit||(fields&bit)){bridge_err(out,capacity,id,-32602,"invalid or duplicate callback poll parameter");return;}
        fields|=bit;
    }
    BridgeHandle* handle=bridge_handle_lookup(bridge_json_get_handle(yyjson_obj_get(params,"handle")));
    if(!bridge_callback_usable(handle)) {
        bridge_err(out,capacity,id,-32004,"callback is stale, invalid or its session has finished");return;
    }
    yyjson_val* requested=yyjson_obj_get(params,"limit");
    int64_t limit_value=requested&&yyjson_is_int(requested)?yyjson_get_sint(requested):8;
    if((requested&&!yyjson_is_int(requested))||limit_value<1||limit_value>8) {
        bridge_err(out,capacity,id,-32602,"callback poll limit must be an integer in1..8");return;
    }
    int limit=(int)limit_value;
    const char* prior_error=host_session_script_error();
    if(prior_error) {
        char message[320];snprintf(message,sizeof(message),"native callback error: %s",prior_error);
        bridge_err(out,capacity,id,-32005,message);return;
    }
    char source[512];snprintf(source,sizeof(source),
        "local q=_G.__sv2_bridge_callback_%u;assert(q);local a={};for i=1,math.min(%d,#q.events) do a[i]=q.events[i] end;return {events=a,dropped=q.dropped}",handle->callback_id,limit);
    SvThunkVar value={0};sv_error_t status=host_eval_value_gui(source,&value);
    char result[BRIDGE_RESULT_MAX_BYTES+1];size_t length=BRIDGE_ENCODING_ERROR;
    BridgeHandleCheckpoint checkpoint;bridge_handles_checkpoint(&checkpoint);
    if(status==SV_OK)length=bridge_encode_result(result,sizeof(result),&value,NULL);
    /* Count the returned events while the original native owner is alive. */
    int delivered=0;
    if(length!=BRIDGE_ENCODING_ERROR&&length!=BRIDGE_OVERFLOW) {
        yyjson_doc* parsed=yyjson_read(result,length,0);
        delivered=(int)yyjson_arr_size(yyjson_obj_get(yyjson_doc_get_root(parsed),"events"));yyjson_doc_free(parsed);
    }
    sv_thunk_native_release(&value);
    if(length==BRIDGE_ENCODING_ERROR||length==BRIDGE_OVERFLOW) {
        char message[320];const char* error=host_session_script_error();
        snprintf(message,sizeof(message),"callback poll failed (sdkCode %d): %s",status,error?error:"result encoding failed; queue retained");
        bridge_err(out,capacity,id,length==BRIDGE_OVERFLOW?-32006:-32005,message);return;
    }
    /* The caller's capacity includes the envelope and escaped request ID.
     * Successful result-tree encoding alone must not acknowledge delivery. */
    if(!bridge_ok(out,capacity,id,result))goto unpublished;
    /* No GUI callback can interleave with this synchronous poll. */
    snprintf(source,sizeof(source),"local q=_G.__sv2_bridge_callback_%u;for i=1,%d do table.remove(q.events,1) end;q.dropped=0",handle->callback_id,delivered);
    status=host_eval_value_gui(source,&value);sv_thunk_native_release(&value);
    if(status==SV_OK)return;
    bridge_err(out,capacity,id,-32005,"callback acknowledgement failed");
unpublished:
    /* A failed response exposes none of the newly retained argument handles. */
    bridge_handles_rollback(&checkpoint);
}
