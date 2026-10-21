/* GUI ReadProcessMemory only, before model getters/evaluation. */
_Static_assert(sizeof(SvProbeBusinessArray)==16,"business Array header");
_Static_assert(sizeof(SvProbeBusinessTreeNode)==56,"business ValueTree header");
_Static_assert(sizeof(SvProbeBusinessProperty)==24,"business property record");

static bool business_read_at(uintptr_t address,size_t offset,void* destination,size_t size) {
    return address&&offset<=UINTPTR_MAX-address&&size<=UINTPTR_MAX-address-offset&&
           read_host(address+offset,destination,size);
}
static bool business_string(uintptr_t pointer,char output[SV_BUSINESS_MAX_STRING]) {
    if(!pointer)return false;
    for(size_t n=0;n<SV_BUSINESS_MAX_STRING;n++) {
        char again=0;
        if(!business_read_at(pointer,n,&output[n],1)||!business_read_at(pointer,n,&again,1)||output[n]!=again)return false;
        if(!output[n])return MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,output,-1,NULL,0)>0;
    }
    return false;
}
static bool business_array(const SvProbeBusinessArray* value,size_t stride) {
    return value->capacity>=0&&value->count>=0&&value->count<=value->capacity&&
           value->count<=SV_BUSINESS_MAX_ARRAY&&(!value->count||
           (value->data&&(size_t)value->count<=SIZE_MAX/stride&&
            value->data<=UINTPTR_MAX-(size_t)value->count*stride));
}
static bool business_node(uintptr_t address,SvProbeBusinessTreeNode* node) {
    return business_read_at(address,0,node,sizeof(*node))&&node->vtable==SV_BUSINESS_TREE_NODE_VTABLE&&
           node->refs>0&&business_array(&node->properties,sizeof(SvProbeBusinessProperty))&&
           business_array(&node->children,sizeof(uintptr_t));
}
static bool business_state_read(Capture* c,yyjson_mut_val* snapshot) {
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* result=yyjson_mut_obj(d);
    yyjson_mut_obj_add_val(d,snapshot,"businessState",result);
    /* Capture env before even the first model getter in snapshot_main. */
    uintptr_t environment=(uintptr_t)api_sv_session_env(),env_table=0;uint8_t finished=0;
    if(environment&&(!business_read_at(environment,0,&env_table,sizeof(env_table))||env_table!=SV_VA_LUA_ENV_VTABLE||
       !business_read_at(environment,SV_BUSINESS_ENV_FINISHED,&finished,sizeof(finished))||finished>1))return false;
    yyjson_mut_obj_add_uint(d,result,"environment",environment);
    yyjson_mut_obj_add_val(d,result,"finished",environment?yyjson_mut_bool(d,finished!=0):yyjson_mut_null(d));
    yyjson_mut_obj_add_bool(d,result,"sdkActive",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,result,"commitCount",api_sv_session_commit_count());

    uintptr_t preferences=0,root=0,category=0;
    SvProbeBusinessTreeNode root_before,root_after,category_before={0},category_after;
    if(!read_host(SV_VA_PREFERENCES_INSTANCE_SLOT,&preferences,sizeof(preferences))||!preferences||
       !business_read_at(preferences,SV_BUSINESS_PREF_TREE,&root,sizeof(root))||!business_node(root,&root_before))return false;
    char name[SV_BUSINESS_MAX_STRING];
    for(int32_t i=0;i<root_before.children.count;i++) {
        uintptr_t child=0,again=0;SvProbeBusinessTreeNode before,after;size_t offset=(size_t)i*sizeof(uintptr_t);
        if(!business_read_at(root_before.children.data,offset,&child,sizeof(child))||!business_node(child,&before)||
           !business_string(before.name,name)||!business_read_at(child,0,&after,sizeof(after))||memcmp(&before,&after,sizeof(before))||
           !business_read_at(root_before.children.data,offset,&again,sizeof(again))||again!=child)return false;
        if(!strcmp(name,"General")) {if(category)return false;category=child;category_before=before;}
    }
    SvProbeBusinessProperty property={0};bool found=false;
    if(category)for(int32_t i=0;i<category_before.properties.count;i++) {
        SvProbeBusinessProperty row,again;size_t offset=(size_t)i*sizeof(row);
        if(!business_read_at(category_before.properties.data,offset,&row,sizeof(row))||!business_string(row.identifier,name)||
           !business_read_at(category_before.properties.data,offset,&again,sizeof(again))||memcmp(&row,&again,sizeof(row)))return false;
        if(!strcmp(name,"interfaceLanguage")) {if(found)return false;found=true;property=row;}
    }
    uintptr_t descriptor[3],descriptor_after[3];
    if(!read_host(SV_BUSINESS_LANGUAGE_DESCRIPTOR,descriptor,sizeof(descriptor))||
       descriptor[0]!=SV_BUSINESS_LANGUAGE_CATEGORY_LITERAL||descriptor[1]!=SV_BUSINESS_LANGUAGE_KEY_LITERAL)return false;
    uintptr_t language=found?property.value:descriptor[2];
    if(found&&property.tag!=SV_THUNK_TAG_STRING)return false;
    char language_text[SV_BUSINESS_MAX_STRING],language_again[SV_BUSINESS_MAX_STRING];
    if(!business_string(language,language_text)||!business_string(language,language_again)||strcmp(language_text,language_again))return false;
    uintptr_t preferences_again=0,root_again=0;
    if(!read_host(SV_VA_PREFERENCES_INSTANCE_SLOT,&preferences_again,sizeof(preferences_again))||preferences_again!=preferences||
       !business_read_at(preferences,SV_BUSINESS_PREF_TREE,&root_again,sizeof(root_again))||root_again!=root||
       !business_read_at(root,0,&root_after,sizeof(root_after))||memcmp(&root_before,&root_after,sizeof(root_before)))return false;
    if(category&&(!business_read_at(category,0,&category_after,sizeof(category_after))||
       memcmp(&category_before,&category_after,sizeof(category_before))))return false;
    if(!read_host(SV_BUSINESS_LANGUAGE_DESCRIPTOR,descriptor_after,sizeof(descriptor_after))||memcmp(descriptor,descriptor_after,sizeof(descriptor)))return false;
    if(found) {
        bool matched=false;
        for(int32_t i=0;i<category_before.properties.count;i++) {
            SvProbeBusinessProperty again;
            if(!business_read_at(category_before.properties.data,(size_t)i*sizeof(again),&again,sizeof(again)))return false;
            if(again.identifier==property.identifier) {if(matched||memcmp(&property,&again,sizeof(property)))return false;matched=true;}
        }
        if(!matched)return false;
    }
    yyjson_mut_obj_add_uint(d,result,"preferences",preferences);yyjson_mut_obj_add_uint(d,result,"tree",root);
    yyjson_mut_obj_add_uint(d,result,"category",category);yyjson_mut_obj_add_bool(d,result,"languagePropertyPresent",found);
    yyjson_mut_obj_add_uint(d,result,"languageTag",found?property.tag:SV_THUNK_TAG_STRING);
    yyjson_mut_obj_add_uint(d,result,"languageValue",language);text(d,result,"languageCode",language_text);
    text(d,result,"languageSource",found?"General.interfaceLanguage":"runtime descriptor default");
    hex_value(d,result,"languageUtf8Hex",language_text,strlen(language_text)+1);
    uintptr_t document=(uintptr_t)api_sv_session_document();
    if(!document||document>UINTPTR_MAX-SV_DOC_FIELD_PLAYBACK)return false;
    uintptr_t playback=document+SV_DOC_FIELD_PLAYBACK;int64_t start=0,end=0;uint8_t loop=0;
    if(!business_read_at(playback,SV_PLAYBACK_FIELD_LOOP_START,&start,sizeof(start))||
       !business_read_at(playback,SV_BUSINESS_PLAYBACK_LOOP_END,&end,sizeof(end))||
       !business_read_at(playback,SV_PLAYBACK_FIELD_LOOP_ENABLED,&loop,sizeof(loop))||loop>1)return false;
    yyjson_mut_obj_add_uint(d,result,"playback",playback);yyjson_mut_obj_add_uint(d,result,"loopEnabled",loop);
    yyjson_mut_obj_add_sint(d,result,"loopBeginBlick",start);yyjson_mut_obj_add_sint(d,result,"loopEndBlick",end);
    uint8_t finished_again=0;
    if((uintptr_t)api_sv_session_env()!=environment||(environment&&
       (!business_read_at(environment,SV_BUSINESS_ENV_FINISHED,&finished_again,sizeof(finished_again))||finished_again!=finished)))return false;
    return true;
}
