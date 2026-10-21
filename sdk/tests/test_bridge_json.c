/* Offline bridge boundary tests. No host process or live addresses are called. */
#include "sv_internal.h"
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../third_party/yyjson/yyjson.h"
#define sv_thunk_invoke unused_live_invoke
#define sv_thunk_native_copy unused_native_copy
#define sv_thunk_native_release unused_native_release
#define sv_thunk_probe_wrapper unused_live_probe_wrapper
#define sv_thunk_value_container unused_value_container
#define sv_thunk_value_insert unused_value_insert
#define sv_thunk_value_string unused_value_string
#include "../backend/live/sv_thunk.c"
#undef sv_thunk_invoke
#undef sv_thunk_native_copy
#undef sv_thunk_native_release
#undef sv_thunk_probe_wrapper
#undef sv_thunk_value_container
#undef sv_thunk_value_insert
#undef sv_thunk_value_string
static void* pitch_cast_stub(void*, int, const void*, const void*, int);
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)pitch_cast_stub)
#include "../backend/live/bridge.c"

void* g_sessionEnv;
static int invoked;
static SvThunkVar captured[8];
static SvThunkVar returned;
static bool echo_argument;
static int failed;
static int native_copies, native_releases, gui_depth;
static bool dispatch_available = true;
static uintptr_t probe_object, probe_array, probe_dictionary;
static int probe_refs, probe_array_released;
static int pitch_kind, pitch_casts;
static uintptr_t pitch_model;
typedef struct {SvThunkVar value;int refs;} TestOwner;
static TestOwner argument_owners[2048];
static int argument_allocations;
static bool callback_test_active, callback_ack_failure, callback_has_model;
static bool callback_lifecycle, callback_env_exists, callback_wire_failure, callback_eval_failure;
static int callback_begins,callback_finishes,callback_ends,callback_evaluations;
static unsigned char callback_env[SV_LUA_ENV_SIZE];
static unsigned char callback_wrapper[SV_LUA_VALUE_ACCESS_BYTES];
typedef struct {void* value;unsigned sequence;int refs;bool global;} CallbackOwner;
static CallbackOwner callback_owners[BRIDGE_MAX_HANDLES+8];
static int callback_count, callback_first, callback_dropped, callback_acks;
static sv_error_t callback_eval_stub(const char* source,SvThunkVar* out);
#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); failed++; \
} } while (0)

void* sv_thunk_probe_wrapper(void* wrapper) {
    return wrapper == (void*)&pitch_model && pitch_kind != -1 ? &pitch_model : NULL;
}
static void* pitch_cast_stub(void* model, int ignored, const void* source, const void* target, int flags) {
    (void)ignored; (void)flags;
    CHECK(gui_depth > 0 && model == &pitch_model && source == (void*)SV_TD_NESTED_OBJECT);
    pitch_casts++;
    return ((target == (void*)SV_TD_PITCH_CONTROL_POINT && (pitch_kind & 1)) ||
            (target == (void*)SV_TD_PITCH_CONTROL_CURVE && (pitch_kind & 2))) ? model : NULL;
}

static void test_pitch_control_types(void) {
    /* Encode the real product branch with a fake RTTI boundary: both valid
     * siblings, no model, neither type and ambiguous type. No host calls. */
    for (pitch_kind = -1; pitch_kind <= 3; pitch_kind++) {
        SvThunkVar value = {SV_THUNK_TAG_OBJECT, (uintptr_t)&pitch_model};
        char encoded[256]; pitch_casts = 0;
        gui_depth++;
        size_t result = bridge_encode_result(encoded, sizeof(encoded), &value, "PitchControl");
        gui_depth--;
        if (pitch_kind == 1 || pitch_kind == 2) {
            CHECK(result != BRIDGE_ENCODING_ERROR && result != BRIDGE_OVERFLOW);
            yyjson_doc* doc = yyjson_read(encoded, strlen(encoded), 0);
            yyjson_val* root = yyjson_doc_get_root(doc);
            CHECK(yyjson_equals_str(yyjson_obj_get(root, "__type__"), pitch_kind == 1 ? "PitchControlPoint" : "PitchControlCurve"));
            int h = yyjson_get_int(yyjson_obj_get(root, "__handle__"));
            gui_depth++; bridge_handle_free(h); gui_depth--;
            yyjson_doc_free(doc);
        } else CHECK(result == BRIDGE_ENCODING_ERROR);
        CHECK(pitch_casts == (pitch_kind == -1 ? 0 : 2));
    }
}

void* sv_session_env(void) { return (callback_lifecycle?callback_env_exists:callback_test_active)?callback_env:NULL; }
bool sv_session_is_active(void) { return callback_test_active; }
int sv_session_commit_count(void) { return 0; }
uint64_t sv_session_callback_epoch(void) { return 0; }
const char* host_session_script_error(void) { return NULL; }
sv_error_t host_eval_value_gui(const char* source,SvThunkVar* out) {
    *out=(SvThunkVar){0};
    if(callback_lifecycle) {
        callback_evaluations++;
        if(!callback_test_active)sv_session_begin();
    }
    return callback_test_active?callback_eval_stub(source,out):SV_ERR_UNSUPPORTED;
}
sv_error_t sv_session_begin(void) {
    if(!callback_lifecycle)return SV_ERR_NOT_READY;
    callback_begins++;callback_env_exists=true;callback_test_active=true;return SV_OK;
}
sv_error_t sv_session_wire(void) {
    if(!callback_lifecycle||callback_wire_failure)return SV_ERR_NOT_READY;
    void* doc=callback_env;memcpy(callback_env+SV_ENV_FIELD_DOCUMENT,&doc,sizeof(doc));return SV_OK;
}
sv_error_t sv_session_finish(void) {
    CHECK(callback_lifecycle&&gui_depth>0);callback_finishes++;callback_test_active=false;return SV_OK;
}
sv_error_t sv_session_end(void) {
    CHECK(callback_lifecycle&&gui_depth>0);callback_ends++;callback_env_exists=false;callback_test_active=false;return SV_OK;
}
bool sv_run_on_main_thread(void (*cb)(void*), void* param) {
    if (!dispatch_available) return false;
    gui_depth++; cb(param); gui_depth--; return true;
}
sv_error_t sv_thunk_native_copy(SvThunkVar* out, const SvThunkVar* source) {
    CHECK(gui_depth > 0);
    native_copies++; *out = *source;
    if (source->tag == SV_THUNK_TAG_OBJECT && source->value == probe_object) probe_refs++;
    for(size_t i=0;i<sizeof(callback_owners)/sizeof(*callback_owners);i++)
        if(callback_owners[i].value&&callback_owners[i].value==(void*)source->value&&source->tag==SV_THUNK_TAG_OBJECT)callback_owners[i].refs++;
    for(size_t i=0;i<2048;i++)if(argument_owners[i].refs&&argument_owners[i].value.value==source->value&&argument_owners[i].value.tag==source->tag) {argument_owners[i].refs++;break;}
    return SV_OK;
}
sv_error_t sv_thunk_native_release(SvThunkVar* owned) {
    CHECK(gui_depth > 0);
    native_releases++;
    if (owned->value == probe_object && owned->tag == SV_THUNK_TAG_OBJECT) probe_refs--;
    if (owned->value == probe_array && owned->tag == SV_THUNK_TAG_ARRAY) {
        probe_array_released++; probe_refs--; /* sole child owned by array */
    }
    if (owned->value == probe_dictionary && owned->tag == SV_THUNK_TAG_OBJECT)
        probe_refs--; /* sole model-wrapper child owned by dictionary */
    for(size_t i=0;i<sizeof(callback_owners)/sizeof(*callback_owners);i++)
        if(callback_owners[i].value&&callback_owners[i].value==(void*)owned->value&&owned->tag==SV_THUNK_TAG_OBJECT) {
            CHECK(callback_owners[i].refs>0);
            if(!--callback_owners[i].refs){free(callback_owners[i].value);callback_owners[i].value=NULL;}
        }
    for(size_t i=0;i<2048;i++)if(argument_owners[i].refs&&argument_owners[i].value.value==owned->value&&argument_owners[i].value.tag==owned->tag) {
        if(--argument_owners[i].refs==0) {
            if(owned->tag==SV_THUNK_TAG_ARRAY) {
                SvThunkBorrowedArray* a=(void*)owned->value;
                for(int j=0;j<a->count;j++)sv_thunk_native_release((SvThunkVar*)a->elements+j);
                free((void*)a->elements);
            } else if(owned->tag==SV_THUNK_TAG_OBJECT) {
                SvThunkRawWrapper* o=(void*)owned->value;
                for(int j=0;j<o->count;j++) {SvThunkEntry* e=(SvThunkEntry*)o->entries+j;sv_thunk_native_release((SvThunkVar*)&e->tag);free((void*)e->id);}
                free((void*)o->entries);
            }
            free((void*)owned->value);argument_allocations--;
        }
        break;
    }
    *owned = (SvThunkVar){0};
    return SV_OK;
}
static sv_error_t register_argument(SvThunkVar* out,uintptr_t tag,void* value) {
    for(size_t i=0;i<2048;i++)if(!argument_owners[i].refs) {
        *out=(SvThunkVar){tag,(uintptr_t)value};argument_owners[i]=(TestOwner){*out,1};argument_allocations++;return SV_OK;
    }
    free(value);return SV_ERR_INTERNAL;
}
sv_error_t sv_thunk_value_container(SvThunkVar* out,bool array) {
    CHECK(gui_depth>0);SvThunkRawWrapper* value=calloc(1,sizeof(*value));
    value->vt=array?SV_VA_VAR_ARRAY_VTABLE:SV_VA_WRAPPER_VT;
    return register_argument(out,array?SV_THUNK_TAG_ARRAY:SV_THUNK_TAG_OBJECT,value);
}
sv_error_t sv_thunk_value_string(SvThunkVar* out,const char* text) {
    CHECK(gui_depth>0);return register_argument(out,SV_THUNK_TAG_STRING,strdup(text));
}
sv_error_t sv_thunk_value_insert(SvThunkVar* container,const char* key,const SvThunkVar* child) {
    CHECK(gui_depth>0);SvThunkVar copy={0};sv_thunk_native_copy(&copy,child);
    if(container->tag==SV_THUNK_TAG_ARRAY) {
        SvThunkBorrowedArray* a=(void*)container->value;
        a->elements=(uintptr_t)realloc((void*)a->elements,sizeof(copy)*(size_t)(a->count+1));
        ((SvThunkVar*)a->elements)[a->count++]=copy;a->capacity=a->count;
    } else {
        SvThunkRawWrapper* o=(void*)container->value;
        o->entries=(uintptr_t)realloc((void*)o->entries,sizeof(SvThunkEntry)*(size_t)(o->count+1));
        ((SvThunkEntry*)o->entries)[o->count++]=(SvThunkEntry){(uintptr_t)strdup(key),copy.tag,copy.value};o->capacity=o->count;
    }
    return SV_OK;
}

/* Model only the Lua collector at the native evaluation boundary. Poll still
 * runs the real bridge encoder, response writer, handle owner and ack order. */
static sv_error_t callback_eval_stub(const char* source,SvThunkVar* out) {
    CHECK(gui_depth>0);
    unsigned sequence=0;int count=0;
    if(callback_lifecycle&&sscanf(source,"return (function() local q={events={},dropped=0};_G.__sv2_bridge_callback_%u=q;",&sequence)==1) {
        if(callback_eval_failure){callback_env_exists=false;callback_test_active=false;return SV_ERR_INTERNAL;}
        for(size_t i=0;i<sizeof(callback_owners)/sizeof(*callback_owners);i++)if(!callback_owners[i].value&&!callback_owners[i].global) {
            unsigned char* value=calloc(1,SV_LUA_VALUE_ACCESS_BYTES);
            uintptr_t table=SV_VA_LUA_VALUE_WRAPPER_TABLE,state=(uintptr_t)callback_env;
            memcpy(value,&table,sizeof(table));memcpy(value+SV_LUA_VALUE_FIELD_STATE,&state,sizeof(state));
            memcpy(callback_env+SV_ENV_FIELD_LUA_STATE,&state,sizeof(state));
            callback_owners[i]=(CallbackOwner){value,sequence,1,true};
            *out=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)value};return SV_OK;
        }
        return SV_ERR_INTERNAL;
    }
    if(sscanf(source,"local q=_G.__sv2_bridge_callback_%u;assert(q);local a={};for i=1,math.min(%d,",&sequence,&count)==2) {
        CHECK(sequence==1&&count>=1&&count<=8);
        if(count>callback_count)count=callback_count;
        char json[2048];size_t used=(size_t)snprintf(json,sizeof(json),"{\"events\":[");
        for(int i=0;i<count;i++)used+=(size_t)snprintf(json+used,sizeof(json)-used,
            "%s{\"argc\":1,\"arg1\":%d}",i?",":"",callback_first+i);
        snprintf(json+used,sizeof(json)-used,"],\"dropped\":%d}",callback_dropped);
        yyjson_doc* doc=yyjson_read(json,strlen(json),0);
        sv_error_t status=bridge_owned_value(yyjson_doc_get_root(doc),out);yyjson_doc_free(doc);
        if(status==SV_OK&&callback_has_model&&count) {
            SvThunkRawWrapper* root=(void*)out->value;
            SvThunkEntry* entries=(void*)root->entries;
            SvThunkBorrowedArray* events=(void*)entries[0].value;
            SvThunkVar* first=(void*)events->elements;
            SvThunkVar model={SV_THUNK_TAG_OBJECT,probe_object};
            status=sv_thunk_value_insert(first,"arg2",&model);
        }
        return status;
    }
    if(sscanf(source,"local q=_G.__sv2_bridge_callback_%u;for i=1,%d do table.remove",&sequence,&count)==2) {
        CHECK(sequence==1&&count>=0&&count<=callback_count);
        callback_acks++;
        if(callback_ack_failure)return SV_ERR_INTERNAL;
        callback_count-=count;callback_first+=count;callback_dropped=0;
        *out=(SvThunkVar){SV_THUNK_TAG_VOID,0};return SV_OK;
    }
    CHECK(strstr(source,"q.closed=true")!=NULL||strstr(source,"=nil")!=NULL);
    if(callback_lifecycle) {
        if(sscanf(source,"local q=_G.__sv2_bridge_callback_%u;",&sequence)!=1)
            sscanf(source,"_G.__sv2_bridge_callback_%u=nil",&sequence);
        for(size_t i=0;i<sizeof(callback_owners)/sizeof(*callback_owners);i++)
            if(callback_owners[i].sequence==sequence)callback_owners[i].global=false;
    }
    *out=(SvThunkVar){SV_THUNK_TAG_VOID,0};return SV_OK;
}

static yyjson_doc* callback_poll(int token,const char* id,size_t capacity) {
    char request[4096];unsigned char output[4096];
    snprintf(request,sizeof(request),"{\"id\":%s,\"params\":{\"handle\":%d,\"limit\":8}}",id,token);
    memset(output,0x5a,sizeof(output));
    bridge_dispatch("callback.poll",request,(char*)output,capacity);
    for(size_t i=capacity;i<sizeof(output);i++)CHECK(output[i]==0x5a);
    CHECK(memchr(output,0,capacity)!=NULL);
    yyjson_doc* doc=yyjson_read((char*)output,strlen((char*)output),0);
    CHECK(doc!=NULL);return doc;
}

static void callback_queue_reset(void) {
    callback_count=32;callback_first=1;callback_dropped=8;callback_acks=0;
}

static void test_callback_delivery(void) {
    callback_test_active=true;
    uintptr_t state=(uintptr_t)&callback_test_active;
    memcpy(callback_env+SV_ENV_FIELD_LUA_STATE,&state,sizeof(state));
    uintptr_t table=SV_VA_LUA_VALUE_WRAPPER_TABLE;
    memcpy(callback_wrapper,&table,sizeof(table));
    memcpy(callback_wrapper+SV_LUA_VALUE_FIELD_STATE,&state,sizeof(state));
    gui_depth++;
    int token=bridge_handle_new((uintptr_t)callback_wrapper,"ScriptCallback");
    gui_depth--;
    BridgeHandle* handle=bridge_handle_lookup(token);CHECK(handle!=NULL);
    if(!handle){callback_test_active=false;return;}
    handle->callback_id=1;handle->callback_env=callback_env;handle->callback_epoch=0;
    callback_queue_reset();

    yyjson_doc* doc=callback_poll(token,"1",128);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32006);
    CHECK(callback_count==32&&callback_first==1&&callback_dropped==8&&callback_acks==0);
    yyjson_doc_free(doc);

    char long_id[303];long_id[0]='"';memset(long_id+1,'x',300);long_id[301]='"';long_id[302]=0;
    doc=callback_poll(token,long_id,512);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32006);
    CHECK(yyjson_get_len(yyjson_obj_get(yyjson_doc_get_root(doc),"id"))==300);
    CHECK(callback_count==32&&callback_first==1&&callback_dropped==8&&callback_acks==0);
    yyjson_doc_free(doc);

    /* Retained model wrappers must be rolled back with an unpublished result. */
    SvThunkHandle weak={.vt=SV_VA_HANDLE_VTABLE};
    SvThunkEntry ptr={(uintptr_t)"__ptr__",SV_THUNK_TAG_OBJECT,(uintptr_t)&weak};
    SvThunkRawWrapper model={SV_VA_WRAPPER_VT,1,(uintptr_t)&ptr,1,1};
    probe_object=(uintptr_t)&model;probe_refs=1;callback_has_model=true;
    doc=callback_poll(token,"1",128);
    CHECK(yyjson_obj_get(yyjson_doc_get_root(doc),"error")!=NULL);
    CHECK(probe_refs==1&&callback_count==32&&callback_dropped==8&&callback_acks==0);
    yyjson_doc_free(doc);
    callback_ack_failure=true;
    doc=callback_poll(token,"1",sizeof(long_id)+2048);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32005);
    CHECK(probe_refs==1&&callback_count==32&&callback_dropped==8&&callback_acks==1);
    yyjson_doc_free(doc);
    callback_ack_failure=false;callback_has_model=false;probe_object=0;probe_refs=0;

    for(int batch=0;batch<4;batch++) {
        doc=callback_poll(token,"1",4096);
        yyjson_val* result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
        yyjson_val* events=yyjson_obj_get(result,"events");
        CHECK(yyjson_arr_size(events)==8);
        CHECK(yyjson_get_int(yyjson_obj_get(result,"dropped"))==(batch?0:8));
        for(int i=0;i<8;i++)CHECK(yyjson_get_int(yyjson_obj_get(yyjson_arr_get(events,(size_t)i),"arg1"))==batch*8+i+1);
        yyjson_doc_free(doc);
    }
    doc=callback_poll(token,"1",4096);
    yyjson_val* result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    CHECK(yyjson_arr_size(yyjson_obj_get(result,"events"))==0);
    CHECK(yyjson_get_int(yyjson_obj_get(result,"dropped"))==0&&callback_count==0);
    yyjson_doc_free(doc);
    gui_depth++;bridge_handle_free(token);gui_depth--;
    CHECK(argument_allocations==0);callback_test_active=false;
}

static int bounded_bridge(const char* op,const char* params,const char* id,size_t capacity,char* response) {
    char request[4096];unsigned char output[4096];
    snprintf(request,sizeof(request),"{\"jsonrpc\":\"2.0\",\"method\":\"bridge.%s\",\"id\":%s,\"params\":%s}",op,id,params);
    memset(output,0x5a,sizeof(output));
    SvRpcEnvelope envelope;
    if(sv_rpc_request_begin(&envelope,request,(char*)output,capacity))
        bridge_dispatch_parsed(op,yyjson_obj_get(yyjson_doc_get_root(envelope.document),"params"),
                               (char*)output,capacity,envelope.encoded_id?envelope.encoded_id:"null");
    int status=sv_rpc_response_end(&envelope,(char*)output,capacity);
    for(size_t i=capacity;i<sizeof(output);i++)CHECK(output[i]==0x5a);
    CHECK(memchr(output,0,capacity)!=NULL);
    strcpy(response,(char*)output);return status;
}

static int registered_handles(void) {
    int count=0;for(int i=1;i<=BRIDGE_MAX_HANDLES;i++)count+=s_handles[i].used;return count;
}

static int callback_owner_count(bool globals) {
    int count=0;
    for(size_t i=0;i<sizeof(callback_owners)/sizeof(*callback_owners);i++)
        count+=globals?callback_owners[i].global:callback_owners[i].value!=NULL;
    return count;
}

static void test_unpublished_callbacks(void) {
    callback_lifecycle=true;
    int initial=registered_handles();char response[4096];
    char long_id[103];long_id[0]='"';memset(long_id+1,'i',100);long_id[101]='"';long_id[102]=0;
    for(int scenario=0;scenario<3;scenario++) {
        memset(callback_env,0,sizeof(callback_env));
        callback_env_exists=scenario!=0;callback_test_active=scenario==2;
        callback_begins=callback_finishes=callback_ends=0;
        CHECK(bounded_bridge("callback.create","{}",scenario==1?long_id:"1",scenario==1?128:64,response)==-1);
        CHECK(response[0]==0&&registered_handles()==initial);
        CHECK(callback_owner_count(false)==0&&callback_owner_count(true)==0);
        CHECK(callback_env_exists==(scenario!=0)&&callback_test_active==(scenario==2));
        CHECK(callback_ends==(scenario==0)&&callback_finishes==(scenario==1));
    }
    /* A failed create cannot finish or release an already-published sibling. */
    callback_env_exists=true;callback_test_active=true;
    CHECK(bounded_bridge("callback.create","{}","1",sizeof(response),response)==0);
    yyjson_doc* doc=yyjson_read(response,strlen(response),0);
    int sibling=yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"__handle__"));
    yyjson_doc_free(doc);CHECK(bridge_handle_lookup(sibling)!=NULL);
    callback_begins=callback_finishes=callback_ends=0;
    bool restored=true;
    for(int i=0;i<BRIDGE_MAX_HANDLES+8;i++) {
        int status=bounded_bridge("callback.create","{}",i%2?long_id:"1",i%2?128:64,response);
        restored=restored&&status==-1&&!response[0]&&registered_handles()==initial+1&&
                 callback_owner_count(false)==1&&callback_owner_count(true)==1&&bridge_handle_lookup(sibling);
    }
    CHECK(restored&&callback_finishes==0&&callback_ends==0&&callback_test_active);
    /* Cleanup on both passing and intentionally old failing implementations. */
    gui_depth++;
    for(int h=1;h<=BRIDGE_MAX_HANDLES;h++)if(s_handles[h].callback_id)bridge_handle_free_slot(h);
    gui_depth--;
    CHECK(callback_owner_count(false)==0&&callback_owner_count(true)==0);

    /* Readiness failure owns its newly begun environment; an evaluation error
     * already disposed it and must not create another just for cleanup. */
    memset(callback_env,0,sizeof(callback_env));callback_env_exists=false;callback_test_active=false;
    callback_wire_failure=true;callback_ends=0;
    CHECK(bounded_bridge("callback.create","{}","1",sizeof(response),response)==0);
    doc=yyjson_read(response,strlen(response),0);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32003);
    CHECK(!callback_env_exists&&!callback_test_active&&callback_ends==1);yyjson_doc_free(doc);
    callback_wire_failure=false;callback_eval_failure=true;callback_evaluations=0;
    CHECK(bounded_bridge("callback.create","{}","1",sizeof(response),response)==0);
    doc=yyjson_read(response,strlen(response),0);
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"error"),"code"))==-32005);
    CHECK(!callback_env_exists&&!callback_test_active&&callback_evaluations==1);yyjson_doc_free(doc);
    callback_eval_failure=false;callback_lifecycle=false;callback_env_exists=false;callback_test_active=false;
    CHECK(registered_handles()==initial);
}

static void test_unpublished_results(void) {
    const char* params="{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}";
    char response[4096],long_id[103];long_id[0]='"';memset(long_id+1,'i',100);long_id[101]='"';long_id[102]=0;
    int initial=registered_handles();bool existing[BRIDGE_MAX_HANDLES+1];
    for(int h=1;h<=BRIDGE_MAX_HANDLES;h++)existing[h]=s_handles[h].used;
    uintptr_t objects[BRIDGE_MAX_HANDLES+8][4]={{0}};bool restored=true;
    for(int i=0;i<BRIDGE_MAX_HANDLES+8;i++) {
        probe_object=(uintptr_t)objects[i];probe_refs=1;
        returned=(SvThunkVar){SV_THUNK_TAG_OBJECT,probe_object};
        int status=bounded_bridge("call",params,i%2?long_id:"1",i%2?128:64,response);
        restored=restored&&status==-1&&!response[0]&&probe_refs==0&&registered_handles()==initial;
    }
    CHECK(restored);
    gui_depth++;
    for(int h=1;h<=BRIDGE_MAX_HANDLES;h++)if(!existing[h]&&s_handles[h].used)bridge_handle_free_slot(h);
    gui_depth--;

    probe_object=(uintptr_t)objects[0];probe_refs=1;
    returned=(SvThunkVar){SV_THUNK_TAG_OBJECT,probe_object};
    CHECK(bounded_bridge("call",params,"1",sizeof(response),response)==0);
    yyjson_doc* doc=yyjson_read(response,strlen(response),0);
    int published=yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"__handle__"));
    yyjson_doc_free(doc);CHECK(probe_refs==1&&bridge_handle_lookup(published));
    probe_refs++; /* the next getter result supplies its own native reference */
    CHECK(bounded_bridge("call",params,"1",64,response)==-1);
    CHECK(probe_refs==1&&registered_handles()==initial+1&&bridge_handle_lookup(published));
    gui_depth++;bridge_handle_free(published);gui_depth--;
    CHECK(probe_refs==0);

    /* An array inside a dictionary contains both an existing handle and a
     * duplicated new model. Keep the old handle and release the new owner once. */
    gui_depth++;
    SvThunkVar dictionary={0},array={0},fresh={SV_THUNK_TAG_OBJECT,(uintptr_t)objects[1]};
    SvThunkVar borrowed={SV_THUNK_TAG_OBJECT,s_handles[1].value};
    probe_object=fresh.value;probe_refs=1;
    sv_thunk_value_container(&dictionary,false);sv_thunk_value_container(&array,true);
    sv_thunk_value_insert(&array,NULL,&fresh);sv_thunk_value_insert(&array,NULL,&borrowed);sv_thunk_value_insert(&array,NULL,&fresh);
    sv_thunk_value_insert(&dictionary,"values",&array);sv_thunk_native_release(&array);sv_thunk_native_release(&fresh);
    gui_depth--;
    returned=dictionary;
    CHECK(bounded_bridge("call",params,long_id,128,response)==-1);
    CHECK(probe_refs==0&&argument_allocations==0&&registered_handles()==initial&&bridge_handle_lookup(1));
    CHECK(!strcmp(s_handles[1].type,"Note"));
    probe_object=0;probe_refs=0;returned=(SvThunkVar){SV_THUNK_TAG_VOID,0};
}
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self,
                           const SvThunkVar* args, int argc, SvThunkVar* result) {
    (void)table; (void)self;
    invoked++;
    memcpy(captured, args, (size_t)argc * sizeof(*args));
    if(echo_argument&&argc)sv_thunk_native_copy(result,&args[0]);else *result=returned;
    return SV_OK;
}

static yyjson_doc* call(const char* params) {
    char request[8192];
    char response[65536];
    snprintf(request, sizeof(request),
             "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"bridge.call\",\"params\":%s}", params);
    invoked = 0;
    bridge_dispatch("call", request, response, sizeof(response));
    yyjson_doc* doc = yyjson_read(response, strlen(response), 0);
    CHECK(doc != NULL);
    return doc;
}

static void reject(const char* params) {
    yyjson_doc* doc = call(params);
    CHECK(invoked == 0);
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    yyjson_doc_free(doc);
}

static void test_catalogue_arities(void) {
    /* Exercise the actual bridge gate with a stub native boundary. Qualified
     * factory + existing receiver avoids needing a real root environment here;
     * live global SV receiver and ownership are checked separately. */
    const SvThunkTableEntry* factory = NULL;
    int unknown = 0;
    for (int i = 0; i < sv_thunk_table_count; i++) {
        const SvThunkTableEntry* e = &sv_thunk_tables[i];
        if (!strcmp(e->name, "SV.create")) factory = e;
        if (e->arity_min == -1) {
            unknown++;
            CHECK(e->arity_max == -1 && sv_thunk_arity_accepts(e, 0));
            CHECK(!sv_thunk_arity_known_accepts(e, 0) && !sv_thunk_arity_is_exact(e, 0));
        } else {
            CHECK(e->arity_min <= e->arity_max);
            CHECK(sv_thunk_arity_known_accepts(e, e->arity_min));
            CHECK(sv_thunk_arity_known_accepts(e, e->arity_max));
            CHECK(!sv_thunk_arity_accepts(e, e->arity_min - 1));
            CHECK(!sv_thunk_arity_accepts(e, e->arity_max + 1));
        }
        CHECK(!sv_thunk_arity_accepts(e, -1));
    }
    /* Resolving another registration reduces this count; retain coverage of
     * the unknown-arity policy without freezing catalogue incompleteness. */
    CHECK(factory && factory->arity_min == 1 && factory->arity_max == 2 && unknown > 0);
    CHECK(!sv_thunk_arity_is_exact(factory, 2) && sv_thunk_arity_known_accepts(factory, 2));
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
    for (int count = 0; count <= 8; count++) {
        char params[512];
        size_t n = (size_t)snprintf(params, sizeof(params), "{\"handle\":1,\"method\":\"SV.create\",\"args\":[");
        for (int i = 0; i < count; i++)
            n += (size_t)snprintf(params + n, sizeof(params) - n, "%s%s", i ? "," : "", i ? "false" : "\"PitchControlPoint\"");
        snprintf(params + n, sizeof(params) - n, "]}");
        yyjson_doc* doc = call(params);
        yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
        if (count == 1 || count == 2) CHECK(invoked == 1 && !error);
        else {
            CHECK(!invoked && yyjson_get_int(yyjson_obj_get(error, "code")) == -32002);
            CHECK(strstr(yyjson_get_str(yyjson_obj_get(error, "message")), "wants 1..2 args") != NULL);
        }
        yyjson_doc_free(doc);
    }
    reject("{\"handle\":1,\"method\":\"getPitch\",\"args\":[0]}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[]}");
    returned = (SvThunkVar){SV_THUNK_TAG_BOOL, 1};
    for (int count = 0; count <= 3; count++) {
        const char* cases[] = {"[]", "[100]", "[100,200]", "[100,200,300]"};
        char params[256];
        snprintf(params, sizeof(params), "{\"handle\":1,\"method\":\"Automation.remove\",\"args\":%s}", cases[count]);
        yyjson_doc* doc = call(params);
        CHECK(invoked == (count == 1 || count == 2));
        CHECK(!!yyjson_obj_get(yyjson_doc_get_root(doc), "error") == (count == 0 || count == 3));
        yyjson_doc_free(doc);
    }
}

static void roundtrip(const char* json_string, const char* expected) {
    char params[4096];
    snprintf(params, sizeof(params),
             "{\"handle\":1,\"method\":\"setLyrics\",\"args\":[%s]}", json_string);
    echo_argument = true;
    yyjson_doc* doc = call(params);
    yyjson_val* value = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(invoked == 1);
    CHECK(yyjson_equals_str(value, expected));
    yyjson_doc_free(doc);
    echo_argument = false;
}

static void test_strings(void) {
    char text[301];
    char params[1024];
    memset(text, 'x', sizeof(text) - 1); text[300] = 0;
    snprintf(params, sizeof(params),
             "{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"%s\"]}", text);
    reject(params);
    reject("{\"handle\":1,\"method\":\"getLyrics\\u0000ignored\",\"args\":[]}");
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"a\\u0000b\"]}");
    roundtrip("\"He said \\\"hi\\\" \\\\ ok\\n\\r\\t\\b\\f\"", "He said \"hi\" \\ ok\n\r\t\b\f");
    roundtrip("\"\\u4f60\\u597d\"", "\xe4\xbd\xa0\xe5\xa5\xbd");
    roundtrip("\"\\ud83c\\udfb5\"", "\xf0\x9f\x8e\xb5");
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"\\ud83c\"]}");
    text[255] = 0;
    char quoted[258]; snprintf(quoted, sizeof(quoted), "\"%s\"", text);
    roundtrip(quoted, text);
    for (int i = 0; i < 85; i++) memcpy(text + i * 3, "\xe4\xbd\xa0", 3);
    text[255] = 0;
    snprintf(quoted, sizeof(quoted), "\"%s\"", text);
    roundtrip(quoted, text);
}

static void test_argument_scope(void) {
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"setTimeRange\",\"args\":[{\"__handle__\":1},{\"__handle__\":2}]}");
    CHECK(invoked == 1);
    CHECK(captured[0].value == s_handles[1].value);
    CHECK(captured[1].value == s_handles[2].value);
    yyjson_doc_free(doc);
    reject("{\"handle\":1,\"method\":\"setTimeRange\",\"args\":[{\"__ptr__\":1},{\"__handle__\":2}]}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{\"a\":1,\"a\":2},60]}");
    reject("{\"handle\":1,\"method\":\"getPitch\",\"args\":{}}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{\"__handle__\":1.5}]}");
    reject("{\"handle\":1,\"method\":\"setPitch\",\"args\":[{\"__handle__\":\"1\"}]}");
}

static void test_exact_integer_arguments(void) {
    /* Execute both production converters through the real bridge dispatcher.
     * Native invocation is stubbed: extreme times are never sent to a host. */
    const struct { const char* literal; int64_t value; uintptr_t tag; } integers[] = {
        {"0", 0, SV_THUNK_TAG_NUMBER},
        {"-2147483648", INT32_MIN, SV_THUNK_TAG_NUMBER},
        {"2147483647", INT32_MAX, SV_THUNK_TAG_NUMBER},
        {"2147483648", INT64_C(2147483648), SV_THUNK_TAG_INT64},
        {"-2147483649", -INT64_C(2147483649), SV_THUNK_TAG_INT64},
        {"9007199254740993", INT64_C(9007199254740993), SV_THUNK_TAG_INT64},
        {"-9007199254740993", -INT64_C(9007199254740993), SV_THUNK_TAG_INT64},
        {"9223372036854775807", INT64_MAX, SV_THUNK_TAG_INT64},
        {"-9223372036854775808", INT64_MIN, SV_THUNK_TAG_INT64}
    };
    echo_argument = true;
    for (size_t i = 0; i < sizeof(integers) / sizeof(*integers); i++) {
        char params[512];
        snprintf(params, sizeof(params), "{\"handle\":1,\"method\":\"setOnset\",\"args\":[%s]}", integers[i].literal);
        yyjson_doc* doc = call(params);
        yyjson_val* value = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
        CHECK(invoked == 1 && captured[0].tag == integers[i].tag);
        CHECK((captured[0].tag == SV_THUNK_TAG_INT64 ? (int64_t)captured[0].value
               : (int64_t)(int32_t)captured[0].value) == integers[i].value);
        CHECK(yyjson_is_int(value) && yyjson_get_sint(value) == integers[i].value);
        yyjson_doc_free(doc);
        snprintf(params, sizeof(params),
                 "{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[{\"nested\":[%s]}]}", integers[i].literal);
        doc = call(params);
        value = yyjson_arr_get(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "nested"), 0);
        CHECK(invoked == 1 && yyjson_is_int(value) && yyjson_get_sint(value) == integers[i].value);
        CHECK(argument_allocations == 0);
        yyjson_doc_free(doc);
    }
    const struct { const char* literal; double value; uintptr_t tag; } reals[] = {
        {"1.0", 1.0, SV_THUNK_TAG_NUMBER},
        {"0.5", 0.5, SV_THUNK_TAG_DOUBLE},
        {"2147483648.0", 2147483648.0, SV_THUNK_TAG_DOUBLE},
        {"9007199254740993.0", 9007199254740992.0, SV_THUNK_TAG_DOUBLE}
    };
    for (size_t i = 0; i < sizeof(reals) / sizeof(*reals); i++) {
        char params[512];
        snprintf(params, sizeof(params), "{\"handle\":1,\"method\":\"setOnset\",\"args\":[%s]}", reals[i].literal);
        yyjson_doc* doc = call(params);
        CHECK(invoked == 1 && captured[0].tag == reals[i].tag);
        CHECK(yyjson_get_num(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == reals[i].value);
        yyjson_doc_free(doc);
        snprintf(params, sizeof(params),
                 "{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[{\"nested\":[%s]}]}", reals[i].literal);
        doc = call(params);
        yyjson_val* value = yyjson_arr_get(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "nested"), 0);
        CHECK(invoked == 1 && yyjson_get_num(value) == reals[i].value && argument_allocations == 0);
        yyjson_doc_free(doc);
    }
    const char* outside[] = {"9223372036854775808", "18446744073709551615"};
    for (size_t i = 0; i < sizeof(outside) / sizeof(*outside); i++) {
        char params[512];
        snprintf(params, sizeof(params), "{\"handle\":1,\"method\":\"setOnset\",\"args\":[%s]}", outside[i]);
        reject(params);
        snprintf(params, sizeof(params),
                 "{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[{\"nested\":[%s]}]}", outside[i]);
        reject(params);
        CHECK(argument_allocations == 0);
    }
    echo_argument = false;
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
}

static void test_owned_arguments(void) {
    echo_argument=true;
    const char* values[]={"true","false","null","{}","[]","[1,null,true,{\"text\":\"音乐\",\"empty\":{}},[]]",
                          "{\"nested\":[null,{\"flag\":false}],\"number\":0.5}"};
    for(size_t i=0;i<sizeof(values)/sizeof(*values);i++) {
        char params[1024];snprintf(params,sizeof(params),"{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[%s]}",values[i]);
        yyjson_doc* doc=call(params),*expected=yyjson_read(values[i],strlen(values[i]),0);
        CHECK(invoked==1&&yyjson_equals(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),yyjson_doc_get_root(expected)));
        CHECK(argument_allocations==0);yyjson_doc_free(doc);yyjson_doc_free(expected);
    }
    /* A stale nested handle after two allocations must release the entire
     * partially built tree and must never invoke a host method. */
    reject("{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[{\"a\":[\"first\",{\"__handle__\":2147483647}]}]}");
    CHECK(argument_allocations==0);
    reject("{\"handle\":1,\"method\":\"Note.setAttributes\",\"args\":[[[[[[[[[[1]]]]]]]]]]}");
    CHECK(argument_allocations==0);
    echo_argument=false;returned=(SvThunkVar){SV_THUNK_TAG_VOID,0};
}

static void test_invalid_json(void) {
    const char* tokens[] = {"60oops", "trueX", "1 2", "1,", "NaN", "Infinity", "1e999", "0x10"};
    char params[256];
    for (size_t i = 0; i < sizeof(tokens) / sizeof(tokens[0]); i++) {
        snprintf(params, sizeof(params),
                 "{\"handle\":1,\"method\":\"setPitch\",\"args\":[%s]}", tokens[i]);
        reject(params);
    }
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"missing\\nmethod\",\"args\":[]}");
    CHECK(invoked == 0);
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32601);
    yyjson_doc_free(doc);
}

static void test_arrays(void) {
    SvThunkVar values[513];
    for (int i = 0; i < 513; i++) sv_thunk_var_number(&values[i], 0);
    struct ArrayFixture {
        uintptr_t header[2];
        SvThunkVar* elements;
        int32_t capacity, count;
    } fixture = {{0}, values, 513, 512};
    _Static_assert(offsetof(struct ArrayFixture, elements) == 0x10, "array elements layout");
    _Static_assert(offsetof(struct ArrayFixture, count) == 0x1c, "array count layout");
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&fixture};
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_arr_size(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 512);
    yyjson_doc_free(doc);

    /* Official getAllPoints returns nested [int64 blick, double value] pairs. */
    SvThunkVar pair_values[2][2] = {
        {{SV_THUNK_TAG_INT64, 2822400000ULL}, {0}},
        {{SV_THUNK_TAG_INT64, 5644800000ULL}, {0}}
    };
    sv_thunk_var_double(&pair_values[0][1], -0.25, 0);
    sv_thunk_var_double(&pair_values[1][1], 0.5, 0);
    struct ArrayFixture pairs[2] = {
        {{0}, pair_values[0], 2, 2}, {{0}, pair_values[1], 2, 2}
    };
    SvThunkVar point_values[2] = {
        {SV_THUNK_TAG_ARRAY, (uintptr_t)&pairs[0]},
        {SV_THUNK_TAG_ARRAY, (uintptr_t)&pairs[1]}
    };
    struct ArrayFixture points = {{0}, point_values, 2, 2};
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&points};
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(yyjson_arr_size(result) == 2);
    CHECK(yyjson_get_sint(yyjson_arr_get(yyjson_arr_get(result, 0), 0)) == 2822400000LL);
    CHECK(yyjson_get_real(yyjson_arr_get(yyjson_arr_get(result, 0), 1)) == -0.25);
    CHECK(yyjson_get_sint(yyjson_arr_get(yyjson_arr_get(result, 1), 0)) == 5644800000LL);
    CHECK(yyjson_get_real(yyjson_arr_get(yyjson_arr_get(result, 1), 1)) == 0.5);
    yyjson_doc_free(doc);

    /* A cycle must stop without unbounded recursion or a partial JSON reply. */
    points.count = 1;
    point_values[0].value = (uintptr_t)&points;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);

    /* The 512-element budget covers the result tree, not each nested array. */
    fixture.count = 511;
    point_values[0].value = (uintptr_t)&fixture;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_arr_size(yyjson_arr_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), 0)) == 511);
    yyjson_doc_free(doc);
    fixture.count = 512;
    point_values[0].value = (uintptr_t)&fixture;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);

    struct ArrayFixture chain[9];
    SvThunkVar chain_values[9];
    for (int i = 0; i < 9; i++) {
        chain[i] = (struct ArrayFixture){{0}, &chain_values[i], 1, 1};
        chain_values[i] = i < 8 ? (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&chain[i+1]}
                                : (SvThunkVar){SV_THUNK_TAG_NUMBER, 7};
    }
    chain_values[7] = (SvThunkVar){SV_THUNK_TAG_NUMBER, 7};
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&chain[0]};
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    for (int i = 0; i < 8; i++) {
        CHECK(yyjson_arr_size(result) == 1);
        result = yyjson_arr_get(result, 0);
    }
    CHECK(yyjson_get_int(result) == 7);
    yyjson_doc_free(doc);
    chain_values[7] = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&chain[8]};
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);

    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, (uintptr_t)&fixture};
    fixture.count = 513;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    yyjson_val* error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    char large[16341]; memset(large, 'x', sizeof(large) - 1); large[16340] = 0;
    values[0] = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)large};
    fixture.count = 2;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    /* Expansion, not source length, decides the byte limit. */
    char escaped[BRIDGE_RESULT_MAX_BYTES / 2 + 1];
    memset(escaped, '"', sizeof(escaped) - 1); escaped[sizeof(escaped) - 1] = 0;
    returned = (SvThunkVar){SV_THUNK_TAG_STRING, (uintptr_t)escaped};
    doc = call("{\"handle\":1,\"method\":\"getLyrics\",\"args\":[]}");
    error = yyjson_obj_get(yyjson_doc_get_root(doc), "error");
    CHECK(yyjson_get_int(yyjson_obj_get(error, "code")) == -32006);
    yyjson_doc_free(doc);
    escaped[sizeof(escaped) - 2] = 0;
    doc = call("{\"handle\":1,\"method\":\"getLyrics\",\"args\":[]}");
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), escaped));
    yyjson_doc_free(doc);
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
}

static void test_envelope(void) {
    char response[4096];
    bridge_dispatch("index", "{\"id\":\"a\\\"b\\n\",\"params\":{\"field\":\"QUARTER\"}}", response, sizeof(response));
    yyjson_doc* doc = yyjson_read(response, strlen(response), 0);
    CHECK(doc != NULL);
    CHECK(yyjson_equals_str(yyjson_obj_get(yyjson_doc_get_root(doc), "id"), "a\"b\n"));
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 705600000);
    yyjson_doc_free(doc);
    bridge_dispatch("index", "{\"params\":{\"extra\":\"QUARTER\",\"field\":\"bad\"}}", response, sizeof(response));
    doc = yyjson_read(response, strlen(response), 0);
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    yyjson_doc_free(doc);
    reject("{\"handle\":1,\"method\":\"setLyrics\",\"args\":[\"\xc0\xaf\"]}");
    echo_argument = true;
    doc = call("{\"handle\":1,\"method\":\"setOnset\",\"args\":[2822400000]}");
    CHECK(invoked == 1);
    CHECK(yyjson_get_num(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 2822400000.0);
    yyjson_doc_free(doc);
    echo_argument = false;
}

static void test_dictionaries(void) {
    SvThunkEntry entries[] = {
        {(uintptr_t)"number", SV_THUNK_TAG_NUMBER, 17},
        {(uintptr_t)"quoted\"\n", SV_THUNK_TAG_STRING, (uintptr_t)"\xe4\xbd\xa0\xe5\xa5\xbd"}
    };
    SvThunkRawWrapper dictionary = {SV_VA_WRAPPER_VT, 1, (uintptr_t)entries, 2, 2};
    returned = (SvThunkVar){SV_THUNK_TAG_OBJECT, (uintptr_t)&dictionary};
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    yyjson_val* result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(yyjson_is_obj(result) && yyjson_obj_size(result) == 2);
    CHECK(yyjson_get_int(yyjson_obj_get(result, "number")) == 17);
    CHECK(yyjson_equals_str(yyjson_obj_get(result, "quoted\"\n"), "\xe4\xbd\xa0\xe5\xa5\xbd"));
    CHECK(!yyjson_obj_get(result, "__handle__"));
    yyjson_doc_free(doc);

    /* A plain __ptr__ string is dictionary data, not a weak model handle. */
    entries[1].id = (uintptr_t)"__ptr__";
    doc = call("{\"handle\":1,\"method\":\"TrackMixer.getFxParams\",\"args\":[]}");
    result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(yyjson_equals_str(yyjson_obj_get(result, "__ptr__"), "\xe4\xbd\xa0\xe5\xa5\xbd"));
    yyjson_doc_free(doc);

    dictionary.count = 0;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_obj_size(yyjson_obj_get(yyjson_doc_get_root(doc), "result")) == 0);
    yyjson_doc_free(doc);
    dictionary.count = 2;
    entries[1].id = entries[0].id;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    yyjson_doc_free(doc);

    entries[1].id = (uintptr_t)"other"; /* valid keys isolate the bad capacity */
    dictionary.capacity = 1;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32603);
    yyjson_doc_free(doc);
    dictionary.capacity = 2;

    /* Dictionary properties and array elements share one tree budget. */
    SvThunkVar zeros[512];
    for (int i = 0; i < 512; i++) zeros[i] = (SvThunkVar){SV_THUNK_TAG_NUMBER, 0};
    struct { uintptr_t header[2]; SvThunkVar* elements; int32_t capacity, count; }
        array = {{0}, zeros, 512, 511};
    entries[0] = (SvThunkEntry){(uintptr_t)"values", SV_THUNK_TAG_ARRAY, (uintptr_t)&array};
    dictionary.count = 1;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    CHECK(yyjson_arr_size(yyjson_obj_get(result, "values")) == 511);
    yyjson_doc_free(doc);
    array.count = 512;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);

    SvThunkRawWrapper chain[9];
    SvThunkEntry fields[9];
    for (int i = 0; i < 9; i++) {
        chain[i] = (SvThunkRawWrapper){SV_VA_WRAPPER_VT, 1, (uintptr_t)&fields[i], 1, 1};
        fields[i] = (SvThunkEntry){(uintptr_t)"x", SV_THUNK_TAG_OBJECT, (uintptr_t)&chain[(i+1)%9]};
    }
    fields[7].tag = SV_THUNK_TAG_NUMBER; fields[7].value = 3;
    returned.value = (uintptr_t)&chain[0];
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    result = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
    for (int i = 0; i < 8; i++) result = yyjson_obj_get(result, "x");
    CHECK(yyjson_get_int(result) == 3);
    yyjson_doc_free(doc);
    fields[7].tag = SV_THUNK_TAG_OBJECT; fields[7].value = (uintptr_t)&chain[8];
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);
    fields[0].value = (uintptr_t)&chain[0]; /* direct dictionary cycle */
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "error"), "code")) == -32006);
    yyjson_doc_free(doc);
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
}

static void free_handle(int handle) {
    char request[128], response[1024];
    snprintf(request, sizeof(request), "{\"id\":1,\"params\":{\"handle\":%d}}", handle);
    bridge_dispatch("free", request, response, sizeof(response));
    yyjson_doc* doc = yyjson_read(response, strlen(response), 0);
    CHECK(yyjson_get_bool(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "freed")));
    yyjson_doc_free(doc);
}

static void test_result_lifetime(void) {
    int object = 0;
    probe_object = (uintptr_t)&object;
    SvThunkVar elements[] = {{SV_THUNK_TAG_OBJECT, probe_object}, {SV_THUNK_TAG_VOID, 0}};
    struct { uintptr_t header[2]; SvThunkVar* elements; int32_t capacity, count; }
        array = {{0}, elements, 2, 1};
    probe_array = (uintptr_t)&array;
    probe_refs = 1; probe_array_released = 0;
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, probe_array};
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    int h = yyjson_get_int(yyjson_obj_get(yyjson_arr_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), 0), "__handle__"));
    CHECK(h > 2 && probe_refs == 1 && probe_array_released == 1);
    int slot = bridge_handle_slot(h);
    CHECK(bridge_handle_lookup(h) && s_handles[slot].value == probe_object);
    yyjson_doc_free(doc);

    /* A second owned result of the same wrapper reuses the handle without
     * retaining again; its own result reference must still be released. */
    probe_refs++;
    returned = (SvThunkVar){SV_THUNK_TAG_OBJECT, probe_object};
    int copies_before = native_copies;
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "__handle__")) == h);
    CHECK(native_copies == copies_before && probe_refs == 1);
    yyjson_doc_free(doc);
    free_handle(h);
    CHECK(!s_handles[slot].used && probe_refs == 0);
    int releases_before = native_releases;
    free_handle(h);
    CHECK(native_releases == releases_before); /* repeated free is harmless */

    /* Failed encoding must release newly retained registry references too. */
    probe_refs = 1;
    elements[1].tag = 0; array.count = 2;
    returned = (SvThunkVar){SV_THUNK_TAG_ARRAY, probe_array};
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    CHECK(probe_refs == 0 && probe_array_released == 2 && !s_handles[slot].used);
    yyjson_doc_free(doc);

    /* Registry reset must dispatch, and keep state if GUI dispatch fails. */
    probe_refs = 1;
    returned = (SvThunkVar){SV_THUNK_TAG_OBJECT, probe_object};
    doc = call("{\"handle\":1,\"method\":\"getScriptDataKeys\",\"args\":[]}");
    h = yyjson_get_int(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "__handle__"));
    yyjson_doc_free(doc);
    CHECK(bridge_handle_lookup(h) && probe_refs == 1);
    dispatch_available = false;
    bridge_handles_reset();
    CHECK(bridge_handle_lookup(h) && probe_refs == 1);
    dispatch_available = true;
    bridge_handles_reset();
    CHECK(!bridge_handle_lookup(h) && probe_refs == 0);
    probe_object = probe_array = 0;
}

static void test_dictionary_lifetime(void) {
    SvThunkHandle weak = {.vt = SV_VA_HANDLE_VTABLE};
    SvThunkEntry ptr = {(uintptr_t)"__ptr__", SV_THUNK_TAG_OBJECT, (uintptr_t)&weak};
    SvThunkRawWrapper model = {SV_VA_WRAPPER_VT, 1, (uintptr_t)&ptr, 1, 1};
    SvThunkEntry fields[] = {{(uintptr_t)"child", SV_THUNK_TAG_OBJECT, (uintptr_t)&model},
                            {(uintptr_t)"bad", 0, 0}};
    SvThunkRawWrapper dictionary = {SV_VA_WRAPPER_VT, 1, (uintptr_t)fields, 2, 1};
    probe_object = (uintptr_t)&model; probe_dictionary = (uintptr_t)&dictionary;
    probe_refs = 1;
    returned = (SvThunkVar){SV_THUNK_TAG_OBJECT, probe_dictionary};
    yyjson_doc* doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(invoked == 1);
    yyjson_val* child = yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc), "result"), "child");
    int handle = yyjson_get_int(yyjson_obj_get(child, "__handle__"));
    int slot = bridge_handle_slot(handle);
    CHECK(handle > 2 && probe_refs == 1 && s_handles[slot].value == probe_object);
    yyjson_doc_free(doc);
    free_handle(handle);
    CHECK(probe_refs == 0 && !s_handles[slot].used);
    probe_refs = 1; dictionary.count = 2;
    doc = call("{\"handle\":1,\"method\":\"getAttributes\",\"args\":[]}");
    CHECK(yyjson_is_obj(yyjson_obj_get(yyjson_doc_get_root(doc), "error")));
    CHECK(probe_refs == 0 && !s_handles[slot].used);
    yyjson_doc_free(doc);
    probe_object = probe_dictionary = 0;
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
}

static void receiver_check(int token, const char* method, int expected_error) {
    char params[256];
    snprintf(params, sizeof(params), "{\"handle\":%d,\"method\":\"%s\",\"args\":[]}", token, method);
    yyjson_doc* doc = call(params);
    yyjson_val* root = yyjson_doc_get_root(doc);
    if (expected_error) {
        CHECK(invoked == 0);
        CHECK(yyjson_get_int(yyjson_obj_get(yyjson_obj_get(root, "error"), "code")) == expected_error);
    } else {
        CHECK(invoked == 1);
        CHECK(!yyjson_obj_get(root, "error"));
    }
    yyjson_doc_free(doc);
}

static void test_handle_identity(void) {
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
    gui_depth++;
    int old = bridge_handle_new(0x123450, "Note");
    gui_depth--;
    free_handle(old);
    gui_depth++;
    int fresh = bridge_handle_new(0x234560, "Note");
    gui_depth--;
    CHECK(old != fresh && bridge_handle_slot(old) == bridge_handle_slot(fresh));
    receiver_check(old, "getPitch", -32004);
    receiver_check(old, "Note.getPitch", -32004);
    free_handle(old);
    receiver_check(fresh, "getPitch", 0);
    receiver_check(fresh, "Note.getPitch", 0);
    char params[256];
    snprintf(params, sizeof(params), "{\"handle\":%d,\"method\":\"setTimeRange\",\"args\":[{\"__handle__\":%d},{\"__handle__\":%d}]}", fresh, old, fresh);
    reject(params); /* stale object arguments cannot reach the host */
    snprintf(params, sizeof(params), "{\"handle\":%d,\"method\":\"setTimeRange\",\"args\":[{\"__handle__\":%d},{\"__handle__\":%d}]}", fresh, fresh, fresh);
    yyjson_doc* doc = call(params);
    CHECK(invoked == 1 && captured[0].value == 0x234560 && captured[1].value == 0x234560);
    yyjson_doc_free(doc);

    bridge_handles_reset();
    gui_depth++;
    int reloaded = bridge_handle_new(0x234560, "Note"); /* same address still gets a new ID */
    gui_depth--;
    CHECK(reloaded != fresh);
    receiver_check(fresh, "getPitch", -32004);
    free_handle(fresh);
    receiver_check(reloaded, "getPitch", 0);
    free_handle(reloaded);

    /* Lifetime allocation count is not the simultaneous-slot limit. */
    int previous = reloaded;
    for (int i = 0; i < BRIDGE_MAX_HANDLES + 8; i++) {
        gui_depth++;
        int token = bridge_handle_new(0x123450, "Note");
        CHECK(token > previous);
        CHECK(bridge_handle_new(0x123450, "Note") == token); /* active dedup */
        gui_depth--;
        free_handle(previous);
        receiver_check(previous, "Note.getPitch", -32004);
        receiver_check(token, "getPitch", 0);
        free_handle(token);
        previous = token;
    }

    /* All 512 slots remain simultaneously usable after extensive reuse. */
    int tokens[BRIDGE_MAX_HANDLES];
    gui_depth++;
    for (int i = 0; i < BRIDGE_MAX_HANDLES; i++) {
        tokens[i] = bridge_handle_new(0x100000 + (uintptr_t)i * 16, "Note");
        CHECK(tokens[i] > 0 && bridge_handle_lookup(tokens[i]));
    }
    CHECK(bridge_handle_new(0x800000, "Note") == -1);
    gui_depth--;
    bridge_handles_reset();
    for (int i = 0; i < BRIDGE_MAX_HANDLES; i++) CHECK(!bridge_handle_lookup(tokens[i]));

    /* Simulate the last generation without billions of allocations. Every
     * slot must issue its largest congruent int32 token once, then retire. */
    for (int slot = 1; slot <= BRIDGE_MAX_HANDLES; slot++) {
        int last = BRIDGE_MAX_HANDLE_ID -
            (BRIDGE_MAX_HANDLE_ID - slot) % BRIDGE_MAX_HANDLES;
        s_handles[slot].token = last - BRIDGE_MAX_HANDLES;
    }
    gui_depth++;
    for (int slot = 1; slot <= BRIDGE_MAX_HANDLES; slot++) {
        int token = bridge_handle_new(0x800000 + (uintptr_t)slot * 16, "Note");
        CHECK(token > BRIDGE_MAX_HANDLE_ID - BRIDGE_MAX_HANDLES);
        CHECK(bridge_handle_slot(token) == slot);
        bridge_handle_free(token);
        CHECK(bridge_handle_next_token(slot, token) == -1);
    }
    CHECK(bridge_handle_new(0x900000, "Note") == -1);
    gui_depth--;
    bridge_handles_reset();
    gui_depth++;
    CHECK(bridge_handle_new(0x900000, "Note") == -1); /* reset must not revive retired slots */
    gui_depth--;
}

static void test_handle_numbers(void) {
    const char* invalid[] = {"0", "-1", "1.5", "2147483648", "9007199254740992", "\"1\"", "true", "null"};
    for (size_t i = 0; i < sizeof(invalid) / sizeof(*invalid); i++) {
        yyjson_doc* doc = yyjson_read(invalid[i], strlen(invalid[i]), 0);
        CHECK(bridge_json_get_handle(yyjson_doc_get_root(doc)) == -1);
        yyjson_doc_free(doc);
    }
    const char* valid[] = {"1", "513", "2147483647", "2147483647.0"};
    const int expected[] = {1, 513, INT32_MAX, INT32_MAX};
    for (size_t i = 0; i < sizeof(valid) / sizeof(*valid); i++) {
        yyjson_doc* doc = yyjson_read(valid[i], strlen(valid[i]), 0);
        CHECK(bridge_json_get_handle(yyjson_doc_get_root(doc)) == expected[i]);
        yyjson_doc_free(doc);
    }
    /* Nonfinite numbers are forbidden even in an already-parsed document. */
    yyjson_doc* doc = yyjson_read("1.0", 3, 0);
    yyjson_set_real(yyjson_doc_get_root(doc), NAN);
    CHECK(bridge_json_get_handle(yyjson_doc_get_root(doc)) == -1);
    yyjson_set_real(yyjson_doc_get_root(doc), INFINITY);
    CHECK(bridge_json_get_handle(yyjson_doc_get_root(doc)) == -1);
    yyjson_doc_free(doc);
}

int main(void) {
    /* Null producers may leave the value slot untouched. Encoding must not
     * inspect it or create a model handle, even with a declared return class. */
    char null_json[32];
    SvThunkVar null_result = {SV_THUNK_TAG_NULL, UINT64_MAX};
    CHECK(bridge_encode_result(null_json, sizeof(null_json), &null_result, "NoteGroup") == 4);
    CHECK(strcmp(null_json, "null") == 0);
    gui_depth++;
    CHECK(bridge_handle_new(0x123450, "Note") == 1);
    CHECK(bridge_handle_new(0x234560, "NoteGroupReference") == 2);
    gui_depth--;
    returned = (SvThunkVar){SV_THUNK_TAG_VOID, 0};
    test_catalogue_arities();
    test_strings();
    test_argument_scope();
    test_exact_integer_arguments();
    test_owned_arguments();
    test_invalid_json();
    test_arrays();
    test_dictionaries();
    test_envelope();
    test_pitch_control_types();
    for (int truth = 0; truth <= 1; truth++) {
        returned = (SvThunkVar){SV_THUNK_TAG_BOOL, (uintptr_t)(0x100 | truth)};
        yyjson_doc* doc = call("{\"handle\":2,\"method\":\"isMain\",\"args\":[]}");
        yyjson_val* value = yyjson_obj_get(yyjson_doc_get_root(doc), "result");
        CHECK(yyjson_is_bool(value));
        CHECK(yyjson_get_bool(value) == (truth != 0));
        yyjson_doc_free(doc);
    }
    test_dictionary_lifetime();
    test_callback_delivery();
    test_unpublished_callbacks();
    test_unpublished_results();
    test_result_lifetime(); /* registry-reset cases invalidate the base handles */
    test_handle_numbers();
    test_handle_identity();
    printf("Bridge JSON: %d failures\n", failed);
    return failed ? 1 : 0;
}
