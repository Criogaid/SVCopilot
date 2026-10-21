/* Exported C sampler from the worker; resolve the live reference on GUI. */
typedef struct { Capture* capture; yyjson_mut_val* value; bool valid; } F0Readiness;
static bool f0_array(uintptr_t address,uintptr_t* data,int32_t* count) {
    return read_host(address+SV_COMPUTED_ARRAY_FIELD_DATA,data,sizeof(*data))&&
           read_host(address+SV_COMPUTED_ARRAY_FIELD_COUNT,count,sizeof(*count))&&
           *count>=0&&*count<=4096&&(!*count||*data);
}
static void f0_readiness_main(void* raw) {
    F0Readiness* q=raw;Capture* c=q->capture;
    uintptr_t document=(uintptr_t)api_sv_session_document(),tracks=0;int32_t count=0;
    if(!document||!f0_array(document+SV_DOC_FIELD_COMPUTED_PITCH_CACHE,&tracks,&count))return;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* rows=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,q->value,"references",rows);yyjson_mut_obj_add_int(d,q->value,"cachedTrackCount",count);
    int nt=api_sv_project_get_track_count(c->project);if(nt<0||nt>4096)return;
    for(int i=0;i<nt;i++) {
        sv_track_t* track=api_sv_project_get_track(c->project,i);if(!track||api_sv_track_get_index(track)!=i)return;
        int nr=api_sv_track_get_num_groups(track);if(nr<1||nr>4096)return;
        uintptr_t nested=0,refs=0;int32_t ref_count=0;
        if(i<count&&!read_host(tracks+(size_t)i*sizeof(uintptr_t),&nested,sizeof(nested)))return;
        if(nested&&!f0_array(nested,&refs,&ref_count))return;
        for(int j=0;j<nr;j++) {
            uintptr_t entry=0,phrases=0;int32_t phrase_count=0;
            if(j<ref_count&&!read_host(refs+(size_t)j*sizeof(uintptr_t),&entry,sizeof(entry)))return;
            yyjson_mut_val* row=yyjson_mut_obj(d),*states=yyjson_mut_arr(d),*prerequisites=yyjson_mut_arr(d);yyjson_mut_arr_add_val(rows,row);
            yyjson_mut_obj_add_int(d,row,"track",i);yyjson_mut_obj_add_int(d,row,"ref",j);
            yyjson_mut_obj_add_bool(d,row,"cachePresent",entry!=0);yyjson_mut_obj_add_val(d,row,"phraseStates",states);
            yyjson_mut_obj_add_val(d,row,"prerequisiteStates",prerequisites);
            if(entry) {
                if(!read_host(entry+SV_COMPUTED_REF_FIELD_PHRASES,&phrases,sizeof(phrases))||
                   !read_host(entry+SV_COMPUTED_REF_FIELD_PHRASE_COUNT,&phrase_count,sizeof(phrase_count))||
                   phrase_count<0||phrase_count>4096||(!phrases&&phrase_count))return;
                for(int k=0;k<phrase_count;k++) {
                    uintptr_t phrase=0;int32_t state=0,prerequisite=0;
                    if(!read_host(phrases+(size_t)k*sizeof(uintptr_t),&phrase,sizeof(phrase))||!phrase||
                       !read_host(phrase+SV_COMPUTED_PHRASE_FIELD_STATE,&state,sizeof(state))||
                       !read_host(phrase+SV_COMPUTED_PHRASE_FIELD_PREREQUISITE,&prerequisite,sizeof(prerequisite)))return;
                    yyjson_mut_arr_add_int(d,states,state);
                    yyjson_mut_arr_add_int(d,prerequisites,prerequisite);
                }
            }
        }
    }
    q->valid=true;
}
/* This optional raw diagnostic calls no host function beyond the established
 * GUI/session document access. Two complete traversals must serialize equally.
 * No output is treated as a ready business oracle merely because readable. */
typedef struct { Capture* capture; yyjson_mut_val* value; int track,ref; bool valid; } ComputedCacheRead;
_Static_assert(offsetof(SvProbeComputedCacheNote,prerequisite_state)==SV_COMPUTED_PHRASE_FIELD_PREREQUISITE,"computed prerequisite");
_Static_assert(offsetof(SvProbeComputedCacheNote,pitch_state)==SV_COMPUTED_PHRASE_FIELD_STATE,"computed pitch state");
static bool computed_same(uintptr_t address,const void* first,size_t size) {
    void* again=malloc(size?size:1);if(!again)return false;
    bool ok=read_host(address,again,size)&&!memcmp(first,again,size);free(again);return ok;
}
static bool computed_string(uintptr_t address,char* out) {
    if(!address)return false;
    for(size_t i=0;i<SV_COMPUTED_CACHE_MAX_STRING;i++) {
        if(!read_host(address+i,out+i,1))return false;
        if(!out[i])return (!i||MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,out,(int)i,NULL,0)>0)&&computed_same(address,out,i+1);
    }
    return false;
}
static bool computed_header(uintptr_t address,int limit,SvProbeComputedCacheArray* a) {
    return address&&read_host(address,a,sizeof(*a))&&a->count>=0&&a->count<=limit&&
        a->capacity>=a->count&&a->capacity<=SV_COMPUTED_CACHE_MAX_ARRAY&&(!a->count||a->data);
}
static bool computed_pointer(const SvProbeComputedCacheArray* a,int index,uintptr_t* p) {
    return index>=0&&index<a->count&&read_host(a->data+(size_t)index*sizeof(*p),p,sizeof(*p))&&*p;
}
static void computed_header_json(yyjson_mut_doc* d,yyjson_mut_val* row,const char* key,const SvProbeComputedCacheArray* a) {
    yyjson_mut_val* v=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,row,key,v);
    yyjson_mut_obj_add_uint(d,v,"data",a->data);yyjson_mut_obj_add_int(d,v,"capacity",a->capacity);yyjson_mut_obj_add_int(d,v,"count",a->count);
    hex_value(d,v,"rawHex",a,sizeof(*a));hex_value(d,v,"readbackHex",a,sizeof(*a));
}
static yyjson_mut_val* computed_cache_capture(ComputedCacheRead* q) {
    yyjson_mut_doc* d=q->capture->doc;yyjson_mut_val* out=yyjson_mut_obj(d),*records=yyjson_mut_arr(d);
    uintptr_t document=(uintptr_t)api_sv_session_document(),track=0,entry=0;
    SvProbeComputedCacheArray tracks,refs,notes;
    yyjson_mut_obj_add_int(d,out,"track",q->track);yyjson_mut_obj_add_int(d,out,"ref",q->ref);
    yyjson_mut_obj_add_uint(d,out,"document",document);yyjson_mut_obj_add_val(d,out,"records",records);
    if(!document||!computed_header(document+SV_DOC_FIELD_COMPUTED_PITCH_CACHE,SV_COMPUTED_CACHE_MAX_ARRAY,&tracks))return NULL;
    computed_header_json(d,out,"tracksHeader",&tracks);
    if(q->track>=tracks.count)goto absent;
    if(!read_host(tracks.data+(size_t)q->track*sizeof(track),&track,sizeof(track)))return NULL;
    if(!track)goto absent;
    if(!computed_header(track,SV_COMPUTED_CACHE_MAX_ARRAY,&refs))return NULL;
    computed_header_json(d,out,"referencesHeader",&refs);
    if(q->ref>=refs.count)goto absent;
    if(!read_host(refs.data+(size_t)q->ref*sizeof(entry),&entry,sizeof(entry)))return NULL;
    if(!entry)goto absent;
    if(!computed_header(entry+SV_COMPUTED_REF_FIELD_PHRASES,SV_COMPUTED_CACHE_MAX_NOTES,&notes))return NULL;
    yyjson_mut_obj_add_uint(d,out,"cacheEntry",entry);computed_header_json(d,out,"notesHeader",&notes);
    for(int i=0;i<notes.count;i++) {
        uintptr_t note=0;SvProbeComputedCacheNote n;
        if(!computed_pointer(&notes,i,&note)||!read_host(note,&n,sizeof(n)))return NULL;
        SvProbeComputedCacheArray variants;
        if(!computed_header(note+offsetof(SvProbeComputedCacheNote,variants),SV_COMPUTED_CACHE_MAX_VARIANTS,&variants)||memcmp(&n.variants,&variants,sizeof(variants)))return NULL;
        yyjson_mut_val* row=yyjson_mut_obj(d),*vv=yyjson_mut_arr(d);yyjson_mut_arr_add_val(records,row);
        yyjson_mut_obj_add_uint(d,row,"object",note);hex_value(d,row,"rawHex",&n,sizeof(n));
        yyjson_mut_obj_add_int(d,row,"prerequisiteState",n.prerequisite_state);yyjson_mut_obj_add_int(d,row,"pitchState",n.pitch_state);
        yyjson_mut_obj_add_uint(d,row,"rapToneBits",n.rap_tone_bits);yyjson_mut_obj_add_uint(d,row,"rapIntonationBits",n.rap_intonation_bits);
        computed_header_json(d,row,"variantsHeader",&variants);yyjson_mut_obj_add_val(d,row,"variants",vv);
        for(int j=0;j<variants.count;j++) {
            uintptr_t variant=0;SvProbeComputedCacheVariant v;char accent[SV_COMPUTED_CACHE_MAX_STRING];
            if(!computed_pointer(&variants,j,&variant)||!read_host(variant,&v,sizeof(v))||!computed_string(v.accent,accent))return NULL;
            SvProbeComputedCacheArray phones;
            if(!computed_header(variant+offsetof(SvProbeComputedCacheVariant,phonemes),SV_COMPUTED_CACHE_MAX_PHONEMES,&phones)||memcmp(&v.phonemes,&phones,sizeof(phones)))return NULL;
            yyjson_mut_val* vr=yyjson_mut_obj(d),*pp=yyjson_mut_arr(d);yyjson_mut_arr_add_val(vv,vr);
            yyjson_mut_obj_add_uint(d,vr,"object",variant);hex_value(d,vr,"rawHex",&v,sizeof(v));text(d,vr,"accent",accent);hex_value(d,vr,"accentUtf8Hex",accent,strlen(accent)+1);
            computed_header_json(d,vr,"phonemesHeader",&phones);yyjson_mut_obj_add_val(d,vr,"phonemes",pp);
            for(int k=0;k<phones.count;k++) {
                uintptr_t phone=0;SvProbeComputedCachePhoneme p;char symbol[SV_COMPUTED_CACHE_MAX_STRING],language[SV_COMPUTED_CACHE_MAX_STRING];
                if(!computed_pointer(&phones,k,&phone)||!read_host(phone,&p,sizeof(p))||!computed_string(p.symbol,symbol)||!computed_string(p.language,language)||!computed_same(phone,&p,sizeof(p)))return NULL;
                yyjson_mut_val* pr=yyjson_mut_obj(d);yyjson_mut_arr_add_val(pp,pr);yyjson_mut_obj_add_uint(d,pr,"object",phone);
                hex_value(d,pr,"rawHex",&p,sizeof(p));hex_value(d,pr,"readbackHex",&p,sizeof(p));
                text(d,pr,"symbol",symbol);text(d,pr,"language",language);hex_value(d,pr,"symbolUtf8Hex",symbol,strlen(symbol)+1);hex_value(d,pr,"languageUtf8Hex",language,strlen(language)+1);yyjson_mut_obj_add_uint(d,pr,"activityBits",p.activity_bits);yyjson_mut_obj_add_uint(d,pr,"positionBits",p.position_bits);
            }
            if(!computed_same(variant,&v,sizeof(v)))return NULL;
            hex_value(d,vr,"readbackHex",&v,sizeof(v));
        }
        if(!computed_same(note,&n,sizeof(n)))return NULL;
        hex_value(d,row,"readbackHex",&n,sizeof(n));
    }
    if(!computed_same(entry+SV_COMPUTED_REF_FIELD_PHRASES,&notes,sizeof(notes))||!computed_same(track,&refs,sizeof(refs)))return NULL;
    yyjson_mut_obj_add_bool(d,out,"present",true);
    if(!computed_same(document+SV_DOC_FIELD_COMPUTED_PITCH_CACHE,&tracks,sizeof(tracks)))return NULL;
    return out;
absent:
    if(!computed_same(document+SV_DOC_FIELD_COMPUTED_PITCH_CACHE,&tracks,sizeof(tracks)))return NULL;
    yyjson_mut_obj_add_uint(d,out,"cacheEntry",0);yyjson_mut_obj_add_bool(d,out,"present",false);return out;
}
static void computed_cache_main(void* raw) {
    ComputedCacheRead* q=raw;yyjson_mut_val* first=computed_cache_capture(q),*second=computed_cache_capture(q);
    if(!first||!second)return;
    size_t na=0,nb=0;char* a=yyjson_mut_val_write(first,0,&na),*b=yyjson_mut_val_write(second,0,&nb);
    bool same=a&&b&&na==nb&&!memcmp(a,b,na);free(a);free(b);if(!same)return;
    q->value=first;yyjson_mut_obj_add_bool(q->capture->doc,first,"stable",true);q->valid=true;
}
static int f0_readiness_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* business=yyjson_obj_get(request,"businessCache");
    if(business) {
        yyjson_val* track=yyjson_obj_get(business,"track"),*ref=yyjson_obj_get(business,"ref");
        if(!yyjson_is_obj(business)||!yyjson_is_int(track)||!yyjson_is_int(ref)||yyjson_get_sint(track)<0||yyjson_get_sint(track)>INT32_MAX||yyjson_get_sint(ref)<0||yyjson_get_sint(ref)>INT32_MAX)return SV_ERR_INVALID_ARG;
        ComputedCacheRead raw={before,NULL,(int)yyjson_get_sint(track),(int)yyjson_get_sint(ref),false};
        if(!api_sv_run_on_main_thread(computed_cache_main,&raw)||!raw.valid)return SV_ERR_NOT_READY;
        yyjson_mut_obj_add_val(before->doc,root,"computedCache",raw.value);return SV_OK;
    }
    F0Readiness q={before,yyjson_mut_obj(before->doc),false};
    yyjson_mut_obj_add_val(before->doc,root,"f0Readiness",q.value);
    return api_sv_run_on_main_thread(f0_readiness_main,&q)&&q.valid?SV_OK:SV_ERR_NOT_READY;
}
typedef struct { Capture* capture; int track, ref; sv_group_ref_t* reference; } F0Target;
static void f0_target_main(void* raw) {
    F0Target* target=(F0Target*)raw;
    sv_track_t* track=api_sv_project_get_track(target->capture->project,target->track);
    if(track)target->reference=api_sv_track_get_group_ref(track,target->ref);
}
static int f0_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"f0");
    const char* keys[]={"track","ref","begin","end","step","capacity"};
    int64_t values[6];
    for(int i=0;i<6;i++){yyjson_val* v=yyjson_obj_get(query,keys[i]);if(!yyjson_is_int(v))return SV_ERR_INVALID_ARG;values[i]=yyjson_get_sint(v);}
    if(values[0]<0||values[0]>INT32_MAX||values[1]<0||values[1]>INT32_MAX||values[4]<INT32_MIN||values[4]>INT32_MAX||values[5]<0||values[5]>32)return SV_ERR_INVALID_ARG;
    F0Target target={before,(int)values[0],(int)values[1],NULL};
    if(!api_sv_run_on_main_thread(f0_target_main,&target)||!target.reference)return SV_ERR_NOT_READY;
    sv_project_t* project=before->project;sv_group_ref_t* reference=target.reference;
    const char* special=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(special&&!strcmp(special,"nullref"))reference=NULL;
    if(special&&!strcmp(special,"wrongref"))reference=(sv_group_ref_t*)project;
    sv_f0_sample_t samples[32],saved[32];memset(samples,0x5a,sizeof(samples));memcpy(saved,samples,sizeof(saved));size_t count=123456;
    int status=api_sv_acoustics_sample_f0(project,reference,values[2],values[3],(int32_t)values[4],samples,(size_t)values[5],&count);
    yyjson_mut_val* out=yyjson_mut_obj(before->doc),*points=yyjson_mut_arr(before->doc);yyjson_mut_obj_add_val(before->doc,root,"f0",out);yyjson_mut_obj_add_int(before->doc,out,"status",status);yyjson_mut_obj_add_uint(before->doc,out,"count",count);yyjson_mut_obj_add_bool(before->doc,out,"outputsUnchanged",count==123456&&!memcmp(samples,saved,sizeof(samples)));yyjson_mut_obj_add_val(before->doc,out,"samples",points);
    if(status==SV_OK){if(count>32)return SV_ERR_INTERNAL;for(size_t i=0;i<count;i++){yyjson_mut_val* row=yyjson_mut_obj(before->doc);yyjson_mut_arr_add_val(points,row);yyjson_mut_obj_add_sint(before->doc,row,"blick",samples[i].blick);yyjson_mut_obj_add_real(before->doc,row,"pitch",samples[i].pitch);yyjson_mut_obj_add_bool(before->doc,row,"hasVoice",samples[i].hasVoice);}}
    return SV_OK; /* the diagnostic completed; the C API status is recorded */
}
