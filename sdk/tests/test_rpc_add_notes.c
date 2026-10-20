/* Production batch parser/callback with controlled SDK ownership/failures. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { double pitch; int64_t onset,duration; char lyrics[2048],phonemes[2048]; bool owned,member; } FakeNote;
static FakeNote pool[128];
static int creates, model_count, dispatches, releases, release_lookups, attaches, finishes, boundaries;
static int create_fail_after=-1, attach_fail_after=-1;
static bool active, dispatch_enabled=true, unrelated_owner=true;
static bool lazy_root, project_available=true, group_available=true;
static int allocations, fail_allocation=-1;
static sv_error_t setter_error, attach_error, finish_error, cleanup_error;
sv_project_t* sv_get_current_project(void){if(lazy_root)active=true;return project_available?(sv_project_t*)(uintptr_t)1:NULL;}
sv_track_t* sv_project_get_track(sv_project_t* p,int i){assert(p);return i==0?(sv_track_t*)(uintptr_t)2:NULL;}
sv_note_group_t* sv_track_get_main_group(sv_track_t* t){assert(t);return group_available?(sv_note_group_t*)(uintptr_t)3:NULL;}
sv_note_t* sv_note_create(void){
    if(creates==create_fail_after)return NULL;
    assert(creates<128);FakeNote* n=&pool[creates++];n->owned=true;return (sv_note_t*)n;
}
sv_error_t sv_note_set_pitch(sv_note_t* n,double v){if(setter_error)return setter_error;((FakeNote*)n)->pitch=v;return SV_OK;}
sv_error_t sv_note_set_onset(sv_note_t* n,int64_t v){((FakeNote*)n)->onset=v;return SV_OK;}
sv_error_t sv_note_set_duration(sv_note_t* n,int64_t v){((FakeNote*)n)->duration=v;return SV_OK;}
sv_error_t sv_note_set_lyrics(sv_note_t* n,const char* v){assert(strlen(v)<2048);strcpy(((FakeNote*)n)->lyrics,v);return SV_OK;}
sv_error_t sv_note_set_phonemes(sv_note_t* n,const char* v){assert(strlen(v)<2048);strcpy(((FakeNote*)n)->phonemes,v);return SV_OK;}
sv_error_t sv_note_group_add_note(sv_note_group_t* g,sv_note_t* n){assert(g);((FakeNote*)n)->member=true;((FakeNote*)n)->owned=false;model_count++;return SV_OK;}
sv_error_t sv_project_new_undo_record(sv_project_t* p){assert(p);boundaries++;return SV_OK;}
sv_error_t host_add_notes(sv_note_group_t* g,sv_note_t* const* notes,int count,int* added){
    assert(active && g);attaches++;assert(creates>=count);*added=0;
    for(int i=0;i<count;i++){
        if(i==attach_fail_after)return attach_error;
        assert(((FakeNote*)notes[i])->duration>0);sv_note_group_add_note(g,notes[i]);++*added;
    }
    return SV_OK;
}
sv_error_t host_created_note_discard_if_owned(sv_note_t* n){
    release_lookups++;assert((FakeNote*)n>=pool && (FakeNote*)n<pool+creates);
    if(cleanup_error)return cleanup_error;
    if(((FakeNote*)n)->owned){((FakeNote*)n)->owned=false;releases++;}return SV_OK;
}
bool sv_session_is_active(void){return active;}
sv_error_t sv_session_begin(void){active=true;return SV_OK;}
sv_error_t sv_session_finish(void){finishes++;if(finish_error)return finish_error;active=false;return SV_OK;}
bool sv_run_on_main_thread(void(*cb)(void*),void* arg){dispatches++;if(!dispatch_enabled)return false;cb(arg);return true;}
void bridge_dispatch_parsed(const char* op,yyjson_val* p,char* out,size_t n,const char* id){(void)op;(void)p;(void)out;(void)n;(void)id;assert(false);}
static void* batch_calloc(size_t count,size_t size){return allocations++==fail_allocation?NULL:calloc(count,size);}
#define calloc batch_calloc
#include "add_notes_under_test.c"
#undef calloc
static void reset(void){
    memset(pool,0,sizeof(pool));creates=model_count=dispatches=releases=release_lookups=attaches=finishes=boundaries=0;
    active=false;dispatch_enabled=unrelated_owner=true;create_fail_after=attach_fail_after=-1;
    lazy_root=false;project_available=group_available=true;allocations=0;fail_allocation=-1;
    setter_error=attach_error=finish_error=cleanup_error=SV_OK;
}
static yyjson_doc* request(const char* params,int code,int added){
    char input[16384];unsigned char out[4097];memset(out,0x5a,sizeof(out));
    snprintf(input,sizeof(input),"{\"method\":\"sv_add_notes\",\"params\":%s,\"id\":\"ID\\\"\"}",params);
    assert(add_notes_rpc(input,(char*)out,4096,"\"ID\\\"\"")==0);
    assert(out[4096]==0x5a && memchr(out,0,4096));
    yyjson_doc* doc=yyjson_read((char*)out,strlen((char*)out),0);assert(doc);
    yyjson_val* root=yyjson_doc_get_root(doc),*error=yyjson_obj_get(root,"error");
    assert(yyjson_equals_str(yyjson_obj_get(root,"id"),"ID\""));
    if(code){
        if(!error || yyjson_get_int(yyjson_obj_get(error,"code"))!=code)fprintf(stderr,"Unexpected response: %s\n",out);
        assert(error && yyjson_get_int(yyjson_obj_get(error,"code"))==code);
        assert(yyjson_get_int(yyjson_obj_get(error,"added"))==added);
    }else{
        yyjson_val* value=yyjson_obj_get(root,"result");assert(!error && yyjson_equals_str(yyjson_obj_get(value,"status"),"ok"));
        assert(yyjson_get_int(yyjson_obj_get(value,"added"))==added && yyjson_get_int(yyjson_obj_get(value,"notesCount"))==added);
    }
    assert(unrelated_owner);return doc;
}
static void error(const char* params,int code,int added){yyjson_doc_free(request(params,code,added));}
int main(void){
    reset();error("{\"notes\":[{\"pitch\":127.5}]}",-32602,0);assert(!dispatches && !creates);
    reset();yyjson_doc* doc=request("{\"timeUnit\":\"blick\",\"notes\":[{\"pitch\":60.25,\"onset\":10,\"duration\":3,\"lyrics\":\"\\u6b4c\\\"\\\\\\n🎵 {x}\",\"phonemes\":\"t a\"},{\"duration\":2}]}",0,2);
    assert(yyjson_get_sint(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"durationBlick"))==15);
    assert(pool[0].pitch==60.25 && pool[0].onset==10 && pool[0].duration==3 && !strcmp(pool[0].lyrics,"歌\"\\\n🎵 {x}") && !strcmp(pool[0].phonemes,"t a"));
    assert(pool[1].pitch==60 && pool[1].onset==13 && pool[1].duration==2 && !strcmp(pool[1].lyrics,"la"));
    assert(!active && attaches==1 && finishes==1 && release_lookups==2 && !releases);yyjson_doc_free(doc);
    reset();doc=request("{\"notes\":[{\"onset\":0.5,\"duration\":1},{\"onset\":100,\"duration\":100}]}",0,2);yyjson_doc_free(doc);
    assert(pool[0].onset==SV_BLICK_PER_QUARTER/2 && pool[0].duration==SV_BLICK_PER_QUARTER && pool[1].onset==100000 && pool[1].duration==100000);
    reset();doc=request("{\"notes\":[{\"onset\":9007199254740993,\"duration\":10000000}]}",0,1);yyjson_doc_free(doc);assert(pool[0].onset==INT64_C(9007199254740993));
    char many[1024]="{\"timeUnit\":\"blick\",\"notes\":[";
    for(int i=0;i<65;i++)strcat(many,i?",{}":"{}");
    strcat(many,"]}");
    reset();doc=request(many,0,65);yyjson_doc_free(doc);assert(creates==65 && model_count==65 && release_lookups==65);
    const char* bad[]={"null","{}","{\"notes\":[]}","{\"notes\":[false]}","{\"notes\":[{}, {\"duration\":0}]}",
        "{\"notes\":[{\"pitch\":\"60\"}]}","{\"notes\":[{\"pitch\":60,\"pitch\":61}]}","{\"notes\":[{\"onset\":-1}]}",
        "{\"notes\":[{\"onset\":9223372036854775807,\"duration\":1}]}","{\"notes\":[{\"duration\":18446744073709551615}]}",
        "{\"notes\":[{\"duration\":1e100}]}","{\"notes\":[{\"lyrics\":\"a\\u0000b\"}]}","{\"notes\":[{\"phonemes\":false}]}",
        "{\"notes\":[{}],\"trackIndex\":0.5}","{\"notes\":[{}],\"trackIndex\":4294967296}","{\"notes\":[{}],\"notes\":[{}]}",
        "{\"notes\":[{}],\"timeUnit\":\"seconds\"}","{\"timeUnit\":\"blick\",\"notes\":[{\"duration\":1.5}]}"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++){reset();error(bad[i],-32602,0);assert(!dispatches && !creates && !model_count);}
    reset();create_fail_after=1;error("{\"notes\":[{},{}]}",-32000,0);assert(creates==1 && !model_count && releases==1 && !attaches && !active);
    reset();setter_error=SV_ERR_INTERNAL;error("{\"notes\":[{},{}]}",-32000,0);assert(creates==1 && releases==1 && !attaches && !active);
    reset();attach_fail_after=1;attach_error=SV_ERR_INTERNAL;error("{\"notes\":[{},{},{}]}",-32000,1);assert(creates==3 && model_count==1 && releases==2 && !active);
    reset();finish_error=SV_ERR_INTERNAL;error("{\"notes\":[{}]}",-32000,1);assert(model_count==1 && active);
    reset();active=true;doc=request("{\"notes\":[{}]}",0,1);assert(!yyjson_get_bool(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"refreshed")));yyjson_doc_free(doc);assert(active && !finishes);
    reset();lazy_root=true;doc=request("{\"notes\":[{}]}",0,1);assert(yyjson_get_bool(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"refreshed")));yyjson_doc_free(doc);assert(!active && finishes==1 && model_count==1);
    reset();lazy_root=true;error("{\"trackIndex\":1,\"notes\":[{}]}",-32602,0);assert(!active && finishes==1 && !creates && !attaches);
    reset();lazy_root=true;project_available=false;error("{\"notes\":[{}]}",-32602,0);assert(!active && finishes==1 && !creates);
    reset();lazy_root=true;group_available=false;error("{\"notes\":[{}]}",-32602,0);assert(!active && finishes==1 && !creates);
    reset();lazy_root=true;fail_allocation=1;error("{\"notes\":[{}]}",-32000,0);assert(!active && finishes==1 && !creates);
    reset();lazy_root=true;active=true;error("{\"trackIndex\":1,\"notes\":[{}]}",-32602,0);assert(active && !finishes && !creates);
    reset();lazy_root=true;finish_error=SV_ERR_INTERNAL;doc=request("{\"trackIndex\":1,\"notes\":[{}]}",-32602,0);
    yyjson_val* failure=yyjson_obj_get(yyjson_doc_get_root(doc),"error");assert(yyjson_get_int(yyjson_obj_get(failure,"sdkCode"))==SV_ERR_OUT_OF_PROJECT && yyjson_get_int(yyjson_obj_get(failure,"cleanupCode"))==SV_ERR_INTERNAL);yyjson_doc_free(doc);assert(active && finishes==1);
    puts("Batch notes JSON/preparation/cleanup/error contract: passed");return 0;
}
