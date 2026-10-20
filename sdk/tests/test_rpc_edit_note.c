/* Production single-note parser/callback; controlled SDK failures and sessions. */
#include "sv_sdk.h"
#include "../third_party/yyjson/yyjson.h"
#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int dispatches, calls, finishes, count, fail_field, boundaries, selected;
static bool active, enabled, lazy_read, no_track;
static sv_error_t finish_error, begin_error;
static double pitch;
static int64_t onset, duration;
static char lyrics[4096], phonemes[4096];
sv_project_t* sv_get_current_project(void){if(lazy_read)active=true;return (void*)(uintptr_t)1;}
sv_track_t* sv_project_get_track(sv_project_t* p,int i){assert(p);return !no_track&&i==0?(void*)(uintptr_t)2:NULL;}
sv_note_group_t* sv_track_get_main_group(sv_track_t* t){assert(t);return (void*)(uintptr_t)4;}
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* t,int i){assert(t);return i==0?(void*)(uintptr_t)3:NULL;}
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* r){assert(r);return (void*)(uintptr_t)4;}
int sv_note_group_get_num_notes_direct(sv_note_group_t* g){assert(g);return count;}
sv_note_t* sv_note_group_get_note_direct(sv_note_group_t* g,int i){assert(g);selected=i;return i>=0&&i<count?(void*)(uintptr_t)5:NULL;}
int64_t sv_note_get_onset(sv_note_t* n){assert(n);return onset;}
int64_t sv_note_get_duration(sv_note_t* n){assert(n);return duration;}
double sv_note_get_pitch(sv_note_t* n){assert(n);return pitch;}
static sv_error_t field(void){return calls++==fail_field?SV_ERR_INTERNAL:SV_OK;}
sv_error_t sv_note_set_pitch_in_group(sv_note_t* n,sv_note_group_t* g,double v){assert(n&&g);sv_error_t e=field();if(!e)pitch=v;return e;}
sv_error_t sv_note_set_onset_in_group(sv_note_t* n,sv_note_group_t* g,int64_t v){assert(n&&g);sv_error_t e=field();if(!e)onset=v;return e;}
sv_error_t sv_note_set_duration_in_group(sv_note_t* n,sv_note_group_t* g,int64_t v){assert(n&&g);sv_error_t e=field();if(!e)duration=v;return e;}
sv_error_t sv_note_set_lyrics_in_group(sv_note_t* n,sv_note_group_t* g,const char* v){assert(n&&g&&strlen(v)<sizeof(lyrics));sv_error_t e=field();if(!e)strcpy(lyrics,v);return e;}
sv_error_t sv_note_set_phonemes_in_group(sv_note_t* n,sv_note_group_t* g,const char* v){assert(n&&g&&strlen(v)<sizeof(phonemes));sv_error_t e=field();if(!e)strcpy(phonemes,v);return e;}
sv_error_t sv_note_group_remove_note(sv_note_group_t* g,int i){assert(g&&i>=0&&i<count);sv_error_t e=field();if(!e)--count;return e;}
sv_error_t sv_project_new_undo_record(sv_project_t* p){assert(p);boundaries++;return SV_OK;}
bool sv_session_is_active(void){return active;}
sv_error_t sv_session_begin(void){if(!begin_error)active=true;return begin_error;}
sv_error_t sv_session_finish(void){finishes++;if(!finish_error)active=false;return finish_error;}
bool sv_run_on_main_thread(void(*cb)(void*),void* p){dispatches++;if(!enabled)return false;cb(p);return true;}
#include "edit_note_under_test.c"
static void reset(void){
    dispatches=calls=finishes=boundaries=selected=0;count=4;fail_field=-1;
    active=lazy_read=no_track=false;enabled=true;finish_error=begin_error=SV_OK;
    pitch=60;onset=10;duration=20;strcpy(lyrics,"before");strcpy(phonemes,"b");
}
static yyjson_doc* request(const char* params,bool remove,int error){
    char input[16384];unsigned char output[4097];memset(output,0x5a,sizeof(output));
    snprintf(input,sizeof(input),"{\"method\":\"%s\",\"params\":%s,\"id\":\"E\\\"\"}",remove?"sv_remove_note":"sv_edit_note",params);
    assert(!edit_note_rpc(input,(char*)output,4096,"\"E\\\"\"",remove));
    assert(output[4096]==0x5a && memchr(output,0,4096));
    yyjson_doc* doc=yyjson_read((char*)output,strlen((char*)output),0);assert(doc);
    yyjson_val* root=yyjson_doc_get_root(doc),*e=yyjson_obj_get(root,"error");
    assert(yyjson_equals_str(yyjson_obj_get(root,"id"),"E\""));
    if(error){
        if(!e||yyjson_get_int(yyjson_obj_get(e,"code"))!=error)fprintf(stderr,"Unexpected: %s\n",output);
        assert(e&&yyjson_get_int(yyjson_obj_get(e,"code"))==error);
    }else{
        yyjson_val* result=yyjson_obj_get(root,"result");assert(!e&&yyjson_equals_str(yyjson_obj_get(result,"status"),"ok"));
        assert(yyjson_get_int(yyjson_obj_get(result,"remaining"))==count);
    }
    return doc;
}
static void run(const char* params,bool remove,int error){yyjson_doc_free(request(params,remove,error));}
int main(void){
    reset();run("{\"lyrics\":\"must not apply\",\"duration\":0}",false,-32602);assert(!dispatches&&!calls&&!strcmp(lyrics,"before"));
    const char* bad[]={"null","{}","{\"lyrics\":false}","{\"pitch\":128,\"lyrics\":\"x\"}","{\"pitch\":\"60\"}",
        "{\"onset\":-1}","{\"duration\":1.5}","{\"duration\":18446744073709551615}","{\"onset\":9223372036854775807,\"duration\":1}",
        "{\"pitch\":60,\"pitch\":61}","{\"lyrics\":\"a\\u0000b\"}","{\"phonemes\":null}","{\"track\":0.5,\"pitch\":60}",
        "{\"track\":4294967296,\"pitch\":60}","{\"ref\":-2,\"pitch\":60}","{\"note\":false,\"pitch\":60}"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++){reset();run(bad[i],false,-32602);assert(!dispatches&&!calls);}
    reset();run("{\"note\":-1}",true,-32602);assert(!dispatches&&!calls);
    reset();run("{\"ref\":-1,\"note\":2,\"pitch\":60.25,\"onset\":9007199254740993,\"duration\":3,\"lyrics\":\"歌\\\"\\\\\\n🎵 {x}\",\"phonemes\":\"t a\"}",false,0);
    assert(calls==5&&selected==2&&pitch==60.25&&onset==INT64_C(9007199254740993)&&duration==3&&!strcmp(lyrics,"歌\"\\\n🎵 {x}")&&!strcmp(phonemes,"t a")&&!active&&finishes==1);
    reset();char params[2048]="{\"lyrics\":\"";memset(params+strlen(params),'x',1000);params[1011]='\"';params[1012]='}';params[1013]=0;
    run(params,false,0);assert(strlen(lyrics)==1000);
    reset();run("{\"shadow\":{\"note\":99},\"note\":1,\"lyrics\":\"x\"}",false,0);assert(selected==1);
    reset();onset=INT64_MAX-10;run("{\"duration\":20,\"lyrics\":\"x\"}",false,-32602);assert(!calls&&!active);
    reset();lazy_read=no_track=true;run("{\"pitch\":60}",false,-32602);assert(!calls&&!active&&finishes==1);
    reset();active=true;run("{\"pitch\":61}",false,0);assert(active&&!finishes);
    reset();active=true;run("{\"note\":0}",true,0);assert(count==3&&active&&!finishes);
    reset();run("{\"note\":4}",true,-32602);assert(!calls&&!active);
    reset();fail_field=1;yyjson_doc* doc=request("{\"pitch\":61,\"onset\":11,\"lyrics\":\"x\"}",false,-32000);
    yyjson_val* error=yyjson_obj_get(yyjson_doc_get_root(doc),"error");
    assert(calls==2&&pitch==61&&!strcmp(lyrics,"before")&&yyjson_get_int(yyjson_obj_get(error,"completedFields"))==1&&yyjson_get_bool(yyjson_obj_get(error,"mutationMayHaveOccurred"))&&!active);yyjson_doc_free(doc);
    reset();finish_error=SV_ERR_INTERNAL;run("{\"lyrics\":\"x\"}",false,-32000);assert(active&&!strcmp(lyrics,"x"));
    reset();begin_error=SV_ERR_INTERNAL;run("{\"pitch\":61}",false,-32000);assert(!calls&&!active);
    reset();enabled=false;run("{\"pitch\":61}",false,-32000);assert(!calls&&!active);
    puts("Single-note JSON/full validation/SDK errors/session contract: passed");return 0;
}
