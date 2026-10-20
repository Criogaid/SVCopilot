/* Fixed official Lua assertions and callback emissions. Caller supplies only
 * a boolean presence expectation or a bounded emission mode, never source. */
#include "sv_rpc_dispatcher.h"
/* Fixed exported-C calls. Modes are bounded probes, never caller Lua/RPC. */
static int publication_capacity(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    const char* kind=yyjson_get_str(yyjson_obj_get(request,"publicationKind"));
    yyjson_val* cap=yyjson_obj_get(request,"publicationCapacity");
    int setup=yyjson_get_int(yyjson_obj_get(request,"publicationSetup"));
    if(!kind||(strcmp(kind,"callback")&&strcmp(kind,"factory"))||
       !yyjson_is_int(cap)||yyjson_get_sint(cap)<64||yyjson_get_sint(cap)>4096||setup<0||setup>2)return SV_ERR_INVALID_ARG;
    HMODULE adapter=GetModuleHandleW(L"dwmapi.dll");
    __typeof__(&sv_rpc_dispatch) dispatch=adapter?(__typeof__(&sv_rpc_dispatch))(uintptr_t)GetProcAddress(adapter,"sv_rpc_dispatch"):NULL;
    if(!dispatch)return SV_ERR_UNSUPPORTED;
    int preparation=SV_OK;
    if(setup==2)preparation=api_sv_session_end();
    else if(setup==1&&api_sv_session_is_active())preparation=api_sv_session_finish();
    if(preparation!=SV_OK)return preparation;
    void* environment=api_sv_session_env();bool active=api_sv_session_is_active();
    char id[96]="55",wire[512];
    if(yyjson_get_bool(yyjson_obj_get(request,"publicationLongId"))) {
        id[0]='"';memset(id+1,'i',80);id[81]='"';id[82]=0;
    }
    snprintf(wire,sizeof(wire),"{\"jsonrpc\":\"2.0\",\"method\":\"%s\",\"params\":%s,\"id\":%s}",
        !strcmp(kind,"callback")?"bridge.callback.create":"bridge.call",
        !strcmp(kind,"callback")?"{}":"{\"method\":\"create\",\"args\":[\"Note\"]}",id);
    struct {uint64_t prefix;unsigned char data[4096];uint64_t suffix;} storage;
    memset(&storage,0x5a,sizeof(storage));size_t capacity=(size_t)yyjson_get_sint(cap);
    int status=dispatch(wire,(char*)storage.data,capacity);
    bool guards=storage.prefix==UINT64_C(0x5a5a5a5a5a5a5a5a)&&storage.suffix==storage.prefix;
    for(size_t i=capacity;i<sizeof(storage.data);i++)if(storage.data[i]!=0x5a)guards=false;
    bool terminated=memchr(storage.data,0,capacity)!=NULL;
    yyjson_mut_val* row=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,root,"publicationC",row);
    text(c->doc,row,"request",wire);text(c->doc,row,"response",terminated?(char*)storage.data:NULL);
    yyjson_mut_obj_add_int(c->doc,row,"status",status);yyjson_mut_obj_add_uint(c->doc,row,"capacity",capacity);
    yyjson_mut_obj_add_bool(c->doc,row,"guards",guards);
    yyjson_mut_obj_add_bool(c->doc,row,"environmentBefore",environment!=NULL);
    yyjson_mut_obj_add_bool(c->doc,row,"environmentAfter",api_sv_session_env()!=NULL);
    yyjson_mut_obj_add_bool(c->doc,row,"sameEnvironment",environment==api_sv_session_env());
    yyjson_mut_obj_add_bool(c->doc,row,"activeBefore",active);
    yyjson_mut_obj_add_bool(c->doc,row,"activeAfter",api_sv_session_is_active());
    return guards&&terminated?SV_OK:SV_ERR_INTERNAL;
}
static int callback_poll_capacity(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    yyjson_val* handle=yyjson_obj_get(request,"callbackPollHandle");
    yyjson_val* cap=yyjson_obj_get(request,"callbackPollCapacity");
    if(!yyjson_is_int(handle)||yyjson_get_sint(handle)<1||yyjson_get_sint(handle)>INT_MAX||
       !yyjson_is_int(cap)||yyjson_get_sint(cap)<64||yyjson_get_sint(cap)>4096)return SV_ERR_INVALID_ARG;
    HMODULE adapter=GetModuleHandleW(L"dwmapi.dll");
    __typeof__(&sv_rpc_dispatch) dispatch=adapter?(__typeof__(&sv_rpc_dispatch))(uintptr_t)GetProcAddress(adapter,"sv_rpc_dispatch"):NULL;
    if(!dispatch)return SV_ERR_UNSUPPORTED;
    char id[96]="55",wire[512];
    if(yyjson_get_bool(yyjson_obj_get(request,"callbackPollLongId"))) {
        id[0]='"';memset(id+1,'i',80);id[81]='"';id[82]=0;
    }
    snprintf(wire,sizeof(wire),"{\"jsonrpc\":\"2.0\",\"method\":\"bridge.callback.poll\",\"params\":{\"handle\":%d,\"limit\":8},\"id\":%s}",(int)yyjson_get_sint(handle),id);
    struct {uint64_t prefix;unsigned char data[4096];uint64_t suffix;} storage;
    memset(&storage,0x5a,sizeof(storage));size_t capacity=(size_t)yyjson_get_sint(cap);
    int status=dispatch(wire,(char*)storage.data,capacity);
    bool guards=storage.prefix==UINT64_C(0x5a5a5a5a5a5a5a5a)&&storage.suffix==storage.prefix;
    for(size_t i=capacity;i<sizeof(storage.data);i++)if(storage.data[i]!=0x5a)guards=false;
    bool terminated=memchr(storage.data,0,capacity)!=NULL;
    yyjson_mut_val* row=yyjson_mut_obj(c->doc);yyjson_mut_obj_add_val(c->doc,root,"callbackPollC",row);
    text(c->doc,row,"request",wire);text(c->doc,row,"response",terminated?(char*)storage.data:NULL);
    yyjson_mut_obj_add_int(c->doc,row,"status",status);yyjson_mut_obj_add_uint(c->doc,row,"capacity",capacity);
    yyjson_mut_obj_add_bool(c->doc,row,"guards",guards);
    return guards&&terminated?SV_OK:SV_ERR_INTERNAL;
}
typedef struct {Capture* capture;yyjson_mut_val* root;int status;} CallbackEndProbe;
/* Fixed lifecycle cases run on one GUI dispatch. Reload always uses the
 * already verified expectedPath and the deployed public dispatcher. */
typedef struct {Capture* capture;yyjson_mut_val* root;yyjson_val* request;int status;} CallbackLifetimeProbe;
static void callback_lifetime_main(void* parameter) {
    CallbackLifetimeProbe* p=parameter;
    yyjson_mut_doc* d=p->capture->doc;
    yyjson_val* input=yyjson_obj_get(p->request,"callbackLifetime");
    const char* mode=yyjson_get_str(yyjson_obj_get(input,"mode"));
    if(!mode){p->status=SV_ERR_INVALID_ARG;return;}
    if(!strcmp(mode,"observe")) {
        yyjson_mut_obj_add_uint(d,p->root,"callbackLifetimeTicks",GetTickCount64());
        p->status=SV_OK;return;
    }
    char source[1400];
    if(!strcmp(mode,"emit")) {
        yyjson_val *track=yyjson_obj_get(input,"track"),*ref=yyjson_obj_get(input,"ref");
        if(!yyjson_is_int(track)||!yyjson_is_int(ref)||yyjson_get_sint(track)<0||yyjson_get_sint(track)>127||
           yyjson_get_sint(ref)<1||yyjson_get_sint(ref)>1023){p->status=SV_ERR_INVALID_ARG;return;}
        snprintf(source,sizeof(source),
            "local t=SV:getProject():getTrack(%d);local g=t:getGroupReference(%d):getTarget();local note=g:getNote(1);"
            "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%%d+$') and not q.closed then "
            "n=n+1;q.callback({title='回调持有',items={false,{note=note}},track=t},note,nil) end end;assert(n==1)",
            (int)yyjson_get_sint(track)+1,(int)yyjson_get_sint(ref)+1);
    } else if(!strcmp(mode,"reload")) {
        snprintf(source,sizeof(source),
            "local n=0;for k,q in pairs(_G) do if k:match('^__sv2_bridge_callback_%%d+$') and not q.closed then "
            "n=n+1;assert(#q.events==0);q.callback('queued-before-reload');assert(#q.events==1);"
            "SV:setTimeout(2500,q.callback) end end;assert(n==1)");
    } else {p->status=SV_ERR_INVALID_ARG;return;}
    text(d,p->root,"callbackLifetimeSource",source);
    yyjson_mut_obj_add_uint(d,p->root,"callbackLifetimeThread",GetCurrentThreadId());
    ULONGLONG started=GetTickCount64();
    p->status=api_sv_session_eval(source);
    yyjson_mut_obj_add_int(d,p->root,"callbackLifetimeEvalStatus",p->status);
    yyjson_mut_obj_add_uint(d,p->root,"callbackLifetimeTicks",GetTickCount64());
    if(p->status!=SV_OK||strcmp(mode,"reload"))return;
    HMODULE adapter=GetModuleHandleW(L"dwmapi.dll");
    __typeof__(&sv_rpc_dispatch) dispatch=adapter?(__typeof__(&sv_rpc_dispatch))(uintptr_t)GetProcAddress(adapter,"sv_rpc_dispatch"):NULL;
    if(!dispatch){p->status=SV_ERR_UNSUPPORTED;return;}
    yyjson_mut_doc* request=yyjson_mut_doc_new(NULL);
    yyjson_mut_val *wire=yyjson_mut_obj(request),*params=yyjson_mut_obj(request);
    yyjson_mut_obj_add_str(request,wire,"jsonrpc","2.0");yyjson_mut_obj_add_int(request,wire,"id",77);
    yyjson_mut_obj_add_str(request,wire,"method","ui.open_project");yyjson_mut_obj_add_val(request,wire,"params",params);
    yyjson_mut_obj_add_str(request,params,"path",yyjson_get_str(yyjson_obj_get(p->request,"expectedPath")));
    char* encoded=yyjson_mut_val_write(wire,0,NULL);
    char response[4096]={0};
    int result=encoded?dispatch(encoded,response,sizeof(response)):-1;
    text(d,p->root,"callbackReloadRequest",encoded);text(d,p->root,"callbackReloadResponse",response);
    yyjson_mut_obj_add_int(d,p->root,"callbackReloadDispatchStatus",result);
    yyjson_mut_obj_add_uint(d,p->root,"callbackReloadElapsedMs",GetTickCount64()-started);
    free(encoded);yyjson_mut_doc_free(request);
    yyjson_doc* parsed=yyjson_read(response,strlen(response),0);
    yyjson_val* reply=yyjson_doc_get_root(parsed);
    p->status=result==0&&yyjson_obj_get(reply,"result")&&!yyjson_obj_get(reply,"error")?SV_OK:SV_ERR_INTERNAL;
    yyjson_doc_free(parsed);
}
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
    if(yyjson_obj_get(request,"callbackLifetime")) {
        CallbackLifetimeProbe p={c,root,request,SV_ERR_NOT_READY};
        return api_sv_run_on_main_thread(callback_lifetime_main,&p)?p.status:SV_ERR_NOT_READY;
    }
    if(yyjson_obj_get(request,"publicationKind"))return publication_capacity(request,c,root);
    if(yyjson_obj_get(request,"callbackPollHandle"))return callback_poll_capacity(request,c,root);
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
