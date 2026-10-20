/* Fixed official Lua assertions and callback emissions. Caller supplies only
 * a boolean presence expectation or a bounded emission mode, never source. */
typedef struct {Capture* capture;yyjson_mut_val* root;int status;} CallbackEndProbe;
static void callback_end_main(void* parameter) {
    CallbackEndProbe* p=parameter;
    const char* source="local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%d+$') and not q.closed then n=n+1;SV:setTimeout(150,q.callback) end end;assert(n==1)";
    text(p->capture->doc,p->root,"callbackEndSource",source);
    yyjson_mut_obj_add_uint(p->capture->doc,p->root,"callbackEndThread",GetCurrentThreadId());
    p->status=api_sv_session_eval(source);
    if(p->status==SV_OK)p->status=api_sv_session_end();
    yyjson_mut_obj_add_bool(p->capture->doc,p->root,"callbackEnvironmentEnded",!api_sv_session_env());
}
static int structured_bridge_oracle(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    if(yyjson_get_bool(yyjson_obj_get(request,"callbackEnd"))) {
        CallbackEndProbe p={c,root,SV_ERR_NOT_READY};
        if(!api_sv_run_on_main_thread(callback_end_main,&p))return SV_ERR_NOT_READY;
        return p.status;
    }
    if(yyjson_get_bool(yyjson_obj_get(request,"callbackUndoBoundary"))) {
        yyjson_mut_obj_add_int(c->doc,root,"commitsBefore",api_sv_session_commit_count());
        int status=api_sv_project_new_undo_record(c->project);
        yyjson_mut_obj_add_int(c->doc,root,"commitsAfter",api_sv_session_commit_count());
        return status;
    }
    int mode=yyjson_get_int(yyjson_obj_get(request,"callbackEmit"));
    const char* source=NULL;
    if(mode==1)source=
        "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%d+$') and not q.closed then n=n+1;q.callback(42,true,'回调',nil) end end;assert(n==1)";
    else if(mode==40)source=
        "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%d+$') and not q.closed then n=n+1;for i=1,40 do q.callback(i) end end end;assert(n==1)";
    else if(mode)return SV_ERR_INVALID_ARG;
    else if(yyjson_get_bool(yyjson_obj_get(request,"metadataPresent")))source=
        "local g=SV:getProject():getTrack(7):getGroupReference(2):getTarget();local v=g:getScriptData('sv2.revalidation.structured');"
        "assert(type(v)=='table' and v.title=='结构验证' and v.ok==true and v.none==nil);"
        "assert(v.items[1]==1 and v.items[2]==nil and v.items[3].voice=='日本語' and v.items[3].enabled==false);"
        "assert(type(v.emptyDict)=='table' and next(v.emptyDict)==nil and type(v.emptyArray)=='table' and next(v.emptyArray)==nil)";
    else source="assert(not SV:getProject():getTrack(7):getGroupReference(2):getTarget():hasScriptData('sv2.revalidation.structured'))";
    text(c->doc,root,"structuredLuaSource",source);
    return api_sv_session_eval(source);
}
