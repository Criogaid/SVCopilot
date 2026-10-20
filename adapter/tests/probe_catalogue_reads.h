/* Fixed native Lua oracle for catalogue repairs. No dialogs, callbacks,
 * clipboard access or attached-model writes. The Lua clone is collected. */
static int catalogue_read_oracle(yyjson_val* request,Capture* c,yyjson_mut_val* root) {
    const char* path=yyjson_get_str(yyjson_obj_get(request,"catalogueOutput"));
    const char* prefix="E:/Github/SV2/captures/revalidation-20261020/remaining-catalogue/";
    if(!path||strncmp(path,prefix,strlen(prefix))||strstr(path,"..")||strlen(path)>512)return SV_ERR_INVALID_ARG;
    for(const unsigned char* p=(const unsigned char*)path;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')return SV_ERR_INVALID_ARG;
    const char* body=
        "assert(SV.pitch2freq==nil)\n"
        "assert(math.abs(SV:pitch2Freq(69)-440)<1e-10)\n"
        "local function emit(k,a) assert(type(a)=='table' and #a>0);for _,s in ipairs(a) do assert(type(s)=='string' and not s:find('[\\t\\r\\n]'));f:write(k,'\\t',s,'\\n') end end\n"
        "emit('T',SV:scaleTypes());emit('N',SV:scaleNotes())\n"
        "local a=SV:getProject():getTrack(7):getGroupReference(2):getTarget():getParameter('mouthOpening'):clone()\n"
        "local b=a:simplify(0,70560000000000,0.01);assert(type(b)=='boolean');f:write('S\\t',tostring(b),'\\n')\n"
        "for _,p in ipairs(a:getAllPoints()) do assert(#p==2);f:write(string.format('P\\t%.0f\\t%.17g\\n',p[1],p[2])) end\n"
        "a=nil;collectgarbage('collect')\n";
    char source[4096];int n=snprintf(source,sizeof(source),
        "local f=assert(io.open([[%s]],'wb'))\nlocal ok,e=pcall(function()\n%send)\nf:write(ok and 'ok' or tostring(e));assert(f:close());assert(ok,tostring(e))\n",path,body);
    if(n<0||(size_t)n>=sizeof(source))return SV_ERR_INVALID_ARG;
    text(c->doc,root,"catalogueLuaSource",source);
    return api_sv_session_eval(source);
}
