/* Fixed read-only official Lua oracle for attached metadata and Automation.
 * Mutations are exercised by bridge calls, never by generated Lua source. */
static int write_scenario_oracle(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    const char* path=yyjson_get_str(yyjson_obj_get(request,"writeOutput"));
    const char* prefix="E:/Github/SV2/captures/revalidation-20261020/expanded-capabilities/";
    if(!path||strncmp(path,prefix,strlen(prefix))||strstr(path,"..")||strlen(path)>512)return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)path;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')return SV_ERR_INVALID_ARG;
    const char* body=
        "local p=SV:getProject();local g=p:getTrack(7):getGroupReference(2):getTarget()\n"
        "for i,o in ipairs({p,g}) do local ks=o:getScriptDataKeys();table.sort(ks);for _,k in ipairs(ks) do "
        "local v=o:getScriptData(k);assert(type(v)=='string');assert(not k:find('[\\t\\r\\n]') and not v:find('[\\t\\r\\n]'));"
        "f:write('M\\t',i,'\\t',k,'\\t',v,'\\n') end end\n"
        "for _,v in ipairs(g:getParameter('mouthOpening'):getAllPoints()) do f:write(string.format('P\\t%.0f\\t%.17g\\n',v[1],v[2])) end\n";
    char source[4096];int n=snprintf(source,sizeof(source),
        "local f=assert(io.open([[%s]],'wb'))\nlocal ok,e=pcall(function()\n%send)\nf:write(ok and 'ok' or tostring(e));assert(f:close());assert(ok,tostring(e))\n",path,body);
    if(n<0||(size_t)n>=sizeof(source))return SV_ERR_INVALID_ARG;
    text(c->doc,root,"writeLuaSource",source);
    return api_sv_session_eval(source);
}
