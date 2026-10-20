/* Production acoustic RPC code with controlled SDK results; not host ABI proof. */
#include "sv_sdk.h"
#include "../core/sv_bridge_json.h"
#include <assert.h>
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static sv_voice_info_t voice, patch;
static uint32_t written_mask;
static int reads, writes, dispatches, finishes, navigation;
static bool active, dispatch_enabled=true, setter_saw_active, cold_getter, project_ready=true, setter_starts_session;
static sv_error_t read_status, readback_status, write_status, finish_status;
sv_project_t* sv_get_current_project(void) {
    navigation++;if(cold_getter)active=true;
    return project_ready?(sv_project_t*)(uintptr_t)10:NULL;
}
sv_track_t* sv_project_get_track(sv_project_t* p,int i) { assert(p);return i==0?(sv_track_t*)(uintptr_t)1:NULL; }
sv_error_t sv_track_get_voice(sv_track_t* t,sv_voice_info_t* v) {
    assert(t);reads++;active=true;
    sv_error_t status=writes?readback_status:read_status;
    if(status)return status;
    *v=voice;return SV_OK;
}
sv_error_t sv_track_set_voice_fields(sv_track_t* t,const sv_voice_info_t* v,uint32_t mask) {
    assert(t);writes++;patch=*v;written_mask=mask;setter_saw_active=active;
    if(setter_starts_session)active=true;
    if(write_status)return write_status;
    if(v->vdbUri[0] && strcmp(v->vdbUri,voice.vdbUri))return SV_ERR_INVALID_ARG;
    if(mask&SV_VOICE_F_LOUDNESS)voice.loudnessDb=v->loudnessDb;
    if(mask&SV_VOICE_F_TENSION)voice.tension=v->tension;
    if(mask&SV_VOICE_F_BREATHINESS)voice.breathiness=v->breathiness;
    if(mask&SV_VOICE_F_GENDER)voice.gender=v->gender;
    if(mask&SV_VOICE_F_TONE_SHIFT)voice.toneShift=v->toneShift;
    if(mask&SV_VOICE_F_CONSONANT)voice.consonantStrength=v->consonantStrength;
    if(mask&SV_VOICE_F_SPACING)voice.stereoSpacing=v->stereoSpacing;
    if(mask&SV_VOICE_F_SINGERS)voice.numSingers=v->numSingers;
    return SV_OK;
}
bool sv_session_is_active(void) { return active; }
sv_error_t sv_session_finish(void) { finishes++;if(finish_status)return finish_status;active=false;return SV_OK; }
bool sv_run_on_main_thread(void (*cb)(void*),void* arg) { dispatches++;if(!dispatch_enabled)return false;cb(arg);return true; }
void bridge_dispatch_parsed(const char* op,yyjson_val* p,char* out,size_t n,const char* id) {
    (void)op;(void)p;(void)out;(void)n;(void)id;assert(false);
}
#include "set_voice_under_test.c"
static void reset(void) {
    memset(&voice,0,sizeof(voice));memset(&patch,0,sizeof(patch));
    strcpy(voice.vdbUri,"known");strcpy(voice.vocalMode,"Customized");
    voice.loudnessDb=voice.tension=voice.breathiness=voice.gender=voice.toneShift=voice.consonantStrength=NAN;
    voice.stereoSpacing=1;voice.numSingers=1;
    reads=writes=dispatches=finishes=navigation=0;active=setter_saw_active=cold_getter=setter_starts_session=false;
    dispatch_enabled=project_ready=true;
    read_status=readback_status=write_status=finish_status=SV_OK;written_mask=0;
}
static yyjson_doc* request_kind(const char* params,int code,sv_error_t sdk,bool tuning) {
    char input[4096];unsigned char out[4097];memset(out,0x5a,sizeof(out));
    snprintf(input,sizeof(input),"{\"method\":\"sv_set_voice\",\"id\":\"ID\\\"\",\"params\":%s}",params);
    assert(set_voice_rpc(input,(char*)out,4096,"\"ID\\\"\"",tuning)==0);
    assert(out[4096]==0x5a && memchr(out,0,4096));
    yyjson_doc* doc=yyjson_read((char*)out,strlen((char*)out),0);assert(doc);
    yyjson_val* root=yyjson_doc_get_root(doc),*error=yyjson_obj_get(root,"error");
    assert(yyjson_equals_str(yyjson_obj_get(root,"id"),"ID\""));
    if(code) {
        if(!error || yyjson_get_int(yyjson_obj_get(error,"code"))!=code)fprintf(stderr,"Unexpected response: %s\n",out);
        assert(error && yyjson_get_int(yyjson_obj_get(error,"code"))==code);
        assert(yyjson_get_int(yyjson_obj_get(error,"sdkCode"))==sdk);
    } else assert(!error && yyjson_obj_get(root,"result"));
    return doc;
}
static yyjson_doc* request(const char* params,int code,sv_error_t sdk) { return request_kind(params,code,sdk,false); }
static void error(const char* params,int code,sv_error_t sdk) { yyjson_doc_free(request(params,code,sdk)); }
static void tune_error(const char* params,int code,sv_error_t sdk) { yyjson_doc_free(request_kind(params,code,sdk,true)); }
int main(void) {
    reset();error("{\"tension\":1.25,\"singers\":2.75}",-32602,SV_ERR_INVALID_ARG);assert(!dispatches && !reads && !writes);
    reset();yyjson_doc* doc=request("{\"loudness\":-4.25,\"tension\":0,\"singers\":3,\"spacing\":1.25,\"consonantStrength\":1.5}",0,SV_OK);
    yyjson_doc_free(doc);assert(writes==1 && dispatches==1 && !active && !setter_saw_active && finishes==1);
    assert(written_mask==(SV_VOICE_F_LOUDNESS|SV_VOICE_F_TENSION|SV_VOICE_F_SINGERS|SV_VOICE_F_SPACING|SV_VOICE_F_CONSONANT));
    assert(voice.loudnessDb==-4.25f && voice.tension==0 && voice.numSingers==3 && isnan(voice.breathiness) && isnan(voice.gender));
    reset();doc=request("{\"loudness\":-3.25,\"tension\":1.75,\"breathiness\":-2.25,\"gender\":-2.5,\"toneShift\":2.5,\"consonantStrength\":2,\"spacing\":2,\"singers\":16}",0,SV_OK);
    yyjson_doc_free(doc);assert(written_mask==SV_VOICE_F_ALL && voice.breathiness==-2.25f && voice.gender==-2.5f && voice.toneShift==2.5f && voice.numSingers==16 && !active);
    reset();doc=request("{\"shadow\":{\"tension\":7},\"tension\":-1.25}",0,SV_OK);yyjson_doc_free(doc);assert(patch.tension==-1.25f);
    reset();strcpy(voice.vdbUri,"歌\"\\\n🎵");
    doc=request("{\"tension\":1.5,\"vdbUri\":\"\\u6b4c\\\"\\\\\\n\\ud83c\\udfb5\",\"vocalMode\":\"Customized\"}",0,SV_OK);
    assert(yyjson_equals_str(yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"vdbUri"),voice.vdbUri));
    yyjson_doc_free(doc);assert(!active && finishes==2 && !strcmp(patch.vdbUri,voice.vdbUri));
    const char* bad[]={"null","{}","{\"vdbUri\":\"known\"}","{\"singers\":2.0}","{\"singers\":0}","{\"singers\":17}",
        "{\"singers\":18446744073709551615}","{\"tension\":1e100}","{\"tension\":\"1\",\"singers\":2}",
        "{\"tension\":null}","{\"tension\":true}","{\"consonantStrength\":2.0000000001}","{\"spacing\":0.4999999999}",
        "{\"tension\":1,\"trackIndex\":0.5}","{\"tension\":1,\"trackIndex\":4294967296}","{\"tension\":1,\"trackIndex\":\"0\"}",
        "{\"tension\":1,\"trackIndex\":false}","{\"tension\":1,\"vdbUri\":\"known\\u0000x\"}",
        "{\"tension\":1,\"vocalMode\":false}","{\"tension\":1,\"tension\":2}","{\"tension\":1,\"trackIndex\":0,\"trackIndex\":1}"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++){reset();error(bad[i],-32602,SV_ERR_INVALID_ARG);assert(!dispatches && !reads && !writes);}
    reset();error("{\"tension\":1,\"vocalMode\":\"different\"}",-32602,SV_ERR_INVALID_ARG);assert(!writes && !active);
    reset();error("{\"tension\":1,\"vdbUri\":\"different\"}",-32602,SV_ERR_INVALID_ARG);assert(writes==1 && !active);
    reset();active=true;doc=request("{\"tension\":1}",0,SV_OK);yyjson_doc_free(doc);assert(active && setter_saw_active && !finishes);
    reset();dispatch_enabled=false;error("{\"tension\":1}",-32000,SV_ERR_NOT_READY);assert(!writes && !reads);
    reset();error("{\"tension\":1,\"trackIndex\":1}",-32602,SV_ERR_OUT_OF_PROJECT);assert(!writes && !reads);
    reset();write_status=SV_ERR_INTERNAL;error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && !reads);
    reset();write_status=SV_ERR_UNSUPPORTED;error("{\"tension\":1}",-32006,SV_ERR_UNSUPPORTED);
    reset();readback_status=SV_ERR_INTERNAL;error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && !active);
    reset();read_status=SV_ERR_INTERNAL;error("{\"tension\":1,\"vocalMode\":\"Customized\"}",-32000,SV_ERR_INTERNAL);assert(!writes && !active);
    reset();finish_status=SV_ERR_INTERNAL;error("{\"tension\":1,\"vocalMode\":\"Customized\"}",-32000,SV_ERR_INTERNAL);assert(!writes && finishes==1);
    reset();finish_status=SV_ERR_INTERNAL;error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && finishes==1 && active);
    /* The root getter itself may activate the session, even if navigation
     * fails. Such implicit reads must not become caller-owned sessions. */
    reset();cold_getter=true;doc=request("{\"tension\":1}",0,SV_OK);yyjson_doc_free(doc);
    assert(writes==1 && !setter_saw_active && finishes==2 && !active);
    reset();cold_getter=true;error("{\"tension\":1,\"trackIndex\":1}",-32602,SV_ERR_OUT_OF_PROJECT);
    assert(navigation==1 && !writes && !reads && finishes==1 && !active);
    reset();cold_getter=true;project_ready=false;error("{\"tension\":1}",-32000,SV_ERR_NOT_READY);
    assert(navigation==1 && !writes && !reads && finishes==1 && !active);
    reset();cold_getter=true;error("{\"tension\":1,\"vocalMode\":\"other\"}",-32602,SV_ERR_INVALID_ARG);
    assert(!writes && reads==1 && finishes==1 && !active);
    reset();cold_getter=true;read_status=SV_ERR_INTERNAL;finish_status=SV_ERR_NOT_READY;
    error("{\"tension\":1,\"vocalMode\":\"Customized\"}",-32000,SV_ERR_INTERNAL);
    assert(!writes && reads==1 && finishes==1 && active);
    reset();cold_getter=true;finish_status=SV_ERR_INTERNAL;
    error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(!writes && finishes==1 && active);
    reset();setter_starts_session=true;write_status=SV_ERR_INTERNAL;
    error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && !reads && finishes==1 && !active);
    reset();active=cold_getter=true;error("{\"tension\":1,\"trackIndex\":1}",-32602,SV_ERR_OUT_OF_PROJECT);
    assert(!writes && !reads && !finishes && active);
    reset();active=cold_getter=true;read_status=SV_ERR_INTERNAL;
    error("{\"tension\":1,\"vocalMode\":\"Customized\"}",-32000,SV_ERR_INTERNAL);
    assert(!writes && !finishes && active);

    /* Tune aliases apply only the supplied supported fields. The wire value
     * is the stored float32 readback, with no invented defaults. */
    reset();cold_getter=true;
    doc=request_kind("{\"tension\":1.23456789}",0,SV_OK,true);
    yyjson_val* result=yyjson_obj_get(yyjson_doc_get_root(doc),"result");
    yyjson_val* applied=yyjson_obj_get(result,"tuning");
    assert(yyjson_obj_size(result)==3 && yyjson_obj_size(applied)==1);
    assert(yyjson_equals_str(yyjson_obj_get(result,"status"),"ok"));
    assert(yyjson_get_int(yyjson_obj_get(result,"trackIndex"))==0);
    assert(yyjson_get_num(yyjson_obj_get(applied,"tension"))==(double)(float)1.23456789);
    assert(!yyjson_obj_get(applied,"breathiness") && !yyjson_obj_get(applied,"vibrato") && !yyjson_obj_get(applied,"pitchShift"));
    yyjson_doc_free(doc);
    assert(written_mask==SV_VOICE_F_TENSION && isnan(voice.breathiness) && isnan(voice.gender) && writes==1 && finishes==2 && !active);
    reset();doc=request_kind("{\"breathiness\":-2.25}",0,SV_OK,true);yyjson_doc_free(doc);
    assert(written_mask==SV_VOICE_F_BREATHINESS && isnan(voice.tension) && voice.breathiness==-2.25f && writes==1 && !active);
    reset();active=true;doc=request_kind("{\"trackIndex\":0,\"tension\":0,\"breathiness\":0.125}",0,SV_OK,true);
    applied=yyjson_obj_get(yyjson_obj_get(yyjson_doc_get_root(doc),"result"),"tuning");
    assert(yyjson_obj_size(applied)==2 && yyjson_get_num(yyjson_obj_get(applied,"tension"))==0 &&
           yyjson_get_num(yyjson_obj_get(applied,"breathiness"))==0.125);
    yyjson_doc_free(doc);assert(written_mask==(SV_VOICE_F_TENSION|SV_VOICE_F_BREATHINESS) && writes==1 && setter_saw_active && active && !finishes);
    const char* invalid_tunes[]={"null","{}","{\"trackIndex\":0}","{\"tension\":1e100}",
        "{\"tension\":true}","{\"breathiness\":null}","{\"tension\":\"1\"}",
        "{\"tension\":1,\"trackIndex\":0.5}","{\"tension\":1,\"trackIndex\":-1}",
        "{\"tension\":1,\"trackIndex\":2147483648}","{\"tension\":1,\"trackIndex\":\"0\"}",
        "{\"tension\":1,\"tension\":2}","{\"tension\":1,\"ten\\u0073ion\":2}",
        "{\"tension\":1,\"trackIndex\":0,\"trackIndex\":1}","{\"shadow\":{\"tension\":1}}",
        "{\"tension\":1,\"toneShift\":2}","{\"tension\":1,\"unexpected\":0}",
        "{\"tension\":1,\"vibrato\":0,\"vibrato\":1}"};
    for(size_t i=0;i<sizeof(invalid_tunes)/sizeof(*invalid_tunes);i++){
        reset();tune_error(invalid_tunes[i],-32602,SV_ERR_INVALID_ARG);
        assert(!dispatches && !navigation && !reads && !writes && !finishes && !active);
    }
    const char* unsupported_tunes[]={"{\"vibrato\":0.5}","{\"pitchShift\":0}",
        "{\"tension\":1,\"breathiness\":0.5,\"vibrato\":0}","{\"tension\":1,\"pitchShift\":2}",
        "{\"vibrato\":null}","{\"pitchShift\":\"unknown\"}"};
    for(size_t i=0;i<sizeof(unsupported_tunes)/sizeof(*unsupported_tunes);i++){
        reset();tune_error(unsupported_tunes[i],-32006,SV_ERR_UNSUPPORTED);
        assert(!dispatches && !navigation && !reads && !writes && !finishes && !active && isnan(voice.tension));
    }
    reset();dispatch_enabled=false;tune_error("{\"tension\":1}",-32000,SV_ERR_NOT_READY);assert(!navigation && !writes);
    reset();cold_getter=true;tune_error("{\"tension\":1,\"trackIndex\":1}",-32602,SV_ERR_OUT_OF_PROJECT);assert(!writes && !active && finishes==1);
    reset();setter_starts_session=true;write_status=SV_ERR_INTERNAL;tune_error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && !active);
    reset();readback_status=SV_ERR_INTERNAL;tune_error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && !active);
    reset();finish_status=SV_ERR_INTERNAL;tune_error("{\"tension\":1}",-32000,SV_ERR_INTERNAL);assert(writes==1 && active && finishes==1);
    puts("Acoustic voice JSON/GUI/mask/error contract: passed");return 0;
}
