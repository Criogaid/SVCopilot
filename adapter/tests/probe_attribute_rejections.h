/* Fixed official Lua pcall tests through the independently verified C eval ABI.
 * No direct invalid thunk invocation and no model-memory writes. */
typedef struct { Capture* capture; yyjson_mut_val* out; const char* source; DWORD gui; int status, finish; } AttrReject;
static void attr_reject_main(void* parameter) {
    AttrReject* c=parameter;c->gui=GetCurrentThreadId();
    c->status=api_sv_session_eval(c->source);c->finish=SV_OK;
    if(api_sv_session_is_active())c->finish=api_sv_session_finish();
}
static int attr_reject(yyjson_val* request,Capture* capture,yyjson_mut_val* root) {
    yyjson_mut_doc* d=capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d);
    yyjson_mut_obj_add_val(d,root,"attributeRejection",out);
    const char* path=yyjson_get_str(yyjson_obj_get(request,"luaOutput"));
    const char* mode=yyjson_get_str(yyjson_obj_get(request,"rejectionMode"));
    /* Fixed captures directory; ASCII long-string path, no delimiter injection. */
    const char* prefix="E:/Github/SV2/captures/revalidation-20261018/note-attributes-v1/";
    if(!path||strncmp(path,prefix,strlen(prefix))||strstr(path,"..")||strlen(path)>1024||!mode||
       (strcmp(mode,"capability")&&strcmp(mode,"reject")))return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)path;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')return SV_ERR_INVALID_ARG;
    static const char body[]=
      "assert(type(pcall)=='function' and type(io)=='table' and type(io.open)=='function')\n"
      "local f=assert(io.open(CAPTURE,'wb'))\n"
      "local function hex(v) return (tostring(v):gsub('.',function(c) return string.format('%02x',string.byte(c)) end)) end\n"
      "local function field(e,k) if type(e)=='table' then return e[k] end return nil end\n"
      "local function record(label,ok,e) f:write(label,'\\t',tostring(ok),'\\t',hex(type(e)),'\\t',hex(field(e,'name')),'\\t',hex(field(e,'methodName')),'\\t',hex(field(e,'message')),'\\t',hex(tostring(e)),'\\n');f:flush() end\n"
      "local pr=SV:getProject();local gr=pr:getTrack(1):getGroupReference(2):getTarget()\n"
      "assert(gr:getUUID()=='56a3c470-ed6b-4797-aa5c-ae21aa352877')\n"
      "local n=gr:getNote(1)\n"
      "record('capability',true,'pcall/io/open/target')\n"
      "if REJECT then\n"
      " local cases={\n"
      " {'arity0',function() n:setAttributes() end},\n"
      " {'arity2',function() n:setAttributes({},{}) end},\n"
      " {'nil',function() n:setAttributes(nil) end},\n"
      " {'false',function() n:setAttributes(false) end},\n"
      " {'true',function() n:setAttributes(true) end},\n"
      " {'number',function() n:setAttributes(42) end},\n"
      " {'string',function() n:setAttributes('invalid-root') end}}\n"
      " for _,c in ipairs(cases) do local ok,e=pcall(c[2]);record(c[1],ok,e);assert(not ok) end\n"
      " record('continued',true,'all seven caught')\n"
      "end\n"
      "assert(f:close())\n";
    char source[8192];int length=snprintf(source,sizeof(source),"local CAPTURE=[[%s]]\nlocal REJECT=%s\n%s",path,!strcmp(mode,"reject")?"true":"false",body);
    if(length<0||(size_t)length>=sizeof(source))return SV_ERR_INVALID_ARG;
    text(d,out,"source",source);text(d,out,"mode",mode);text(d,out,"luaOutput",path);
    yyjson_mut_obj_add_int(d,out,"commitsBefore",api_sv_session_commit_count());
    AttrReject c={.capture=capture,.out=out,.source=source,.status=SV_ERR_NOT_READY};
    if(!api_sv_run_on_main_thread(attr_reject_main,&c))c.status=SV_ERR_NOT_READY;
    yyjson_mut_obj_add_uint(d,out,"gui",c.gui);yyjson_mut_obj_add_int(d,out,"status",c.status);
    yyjson_mut_obj_add_int(d,out,"finishStatus",c.finish);yyjson_mut_obj_add_bool(d,out,"activeAfter",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,out,"commitsAfter",api_sv_session_commit_count());
    return c.status==SV_OK?c.finish:c.status;
}
