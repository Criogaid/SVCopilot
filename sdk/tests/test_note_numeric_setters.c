/* Production numeric entrypoints + scalar-call owner; no DAW attachment. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include "../core/sv_note_contract.h"
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures, invocations, begins, finishes, wires, boundaries, releases;
static bool on_main, dispatch_enabled=true, detached;
static uintptr_t table[16], note[64], note2[64], group[128], other_group[128], wrong[128], alias[64], group_alias[128], env[24];
static bool batch_insert;
static int batch_calls, batch_fail_after=-1;
static uintptr_t axis[16], axis_alias[16];
static uintptr_t curve[32],curve_alias[4];
static uintptr_t playback[32],playback_alias[4],seek_stream[8],seek_sample[3],seek_methods[6],seek_stream_methods[6];
static void* short_playback;
static int curve_preflights,curve_reads,curve_index=2;
static sv_error_t curve_error=SV_OK;
static int64_t curve_blick=INT64_C(9007199254740993);
static uintptr_t reference[80],track[256],ref_alias[4],track_alias[4];
static uintptr_t mixer[32],mixer_alias[4];
static void* short_mixer;
static void* short_track;
static void* short_group;
static bool embedded_mixer_wrong;
static int dispatches,mixer_getters;
static uintptr_t* pending_on_dispatch;
static sv_voice_info_t expected_voice;
static uint32_t expected_voice_mask;
static int voice_calls;
static sv_database_desc_t expected_database;
static int binding_calls,string_ctors,string_owners;
static sv_database_desc_t* clear_database_on_dispatch;
static bool no_project;
static sv_error_t begin_error=SV_OK,wire_error=SV_OK,boundary_error=SV_OK;
static void* short_axis;
static void* expected_object=note;
static int expected_argc=1;
static SvThunkVar extra_args[2];
static const char* expected_method;
static const char* expected_text;
static uintptr_t expected_tag, expected_value, result_tag=SV_THUNK_TAG_VOID;
static sv_error_t invoke_error=SV_OK, finish_error=SV_OK, wrap_error=SV_OK, cleanup_error=SV_OK;
static int note_transfers, object_calls;
static int legacy_name_calls;
static int32_t object_index=3;
static sv_error_t transfer_error=SV_OK;
void* g_sessionEnv=env;
bool g_sessionActive;
int g_sessionCommitCount;
#define CHECK(c) do { if(!(c)){fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#c);failures++;} }while(0)

bool sv_run_on_main_thread(void(*fn)(void*),void* arg){
    if(!dispatch_enabled)return false;
    dispatches++;
    if(pending_on_dispatch){*pending_on_dispatch=1;pending_on_dispatch=NULL;}
    if(clear_database_on_dispatch){memset(clear_database_on_dispatch,0xdd,sizeof(*clear_database_on_dispatch));clear_database_on_dispatch=NULL;}
    bool old=on_main;on_main=true;fn(arg);on_main=old;return true;
}
bool sv_session_is_active(void){CHECK(on_main);return g_sessionActive;}
sv_error_t sv_session_begin(void){CHECK(on_main);begins++;if(begin_error==SV_OK)g_sessionActive=true;return begin_error;}
sv_error_t sv_session_finish(void){CHECK(on_main);finishes++;g_sessionActive=false;return finish_error;}
sv_error_t sv_session_wire(void){CHECK(on_main);wires++;if(wire_error==SV_OK)env[SV_ENV_FIELD_DOCUMENT/8]=(uintptr_t)group;return wire_error;}
sv_project_t* sv_get_current_project(void){CHECK(on_main);return no_project?NULL:(sv_project_t*)wrong;}
sv_error_t sv_project_new_undo_record(sv_project_t* p){CHECK(on_main&&p==(sv_project_t*)wrong);boundaries++;return boundary_error;}
sv_note_group_t* sv_group_ref_get_target(sv_group_ref_t* ref){(void)ref;return NULL;}
sv_error_t sv_group_ref_get_database(sv_group_ref_t* ref,sv_database_desc_t* out){
    CHECK(on_main&&(ref==(void*)reference||ref==(void*)((char*)track+SV_TRACK_FIELD_MAIN_REF)));
    memset(out,0,sizeof(*out));strcpy(out->name,"Expected Voice");return SV_OK;
}
sv_error_t sv_thunk_invoke_voice_fields(const void* table,const SvThunkVar* self,const sv_voice_info_t* voice,uint32_t mask,SvThunkVar* out){
    CHECK(on_main&&self->value==(uintptr_t)expected_object&&mask==expected_voice_mask&&!memcmp(voice,&expected_voice,sizeof(*voice)));
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"NoteGroupReference.setVoice"))entry=&sv_thunk_tables[i];
    CHECK(entry&&(uintptr_t)table==entry->table);voice_calls++;
    out->tag=result_tag;out->value=0;return invoke_error;
}
static void* parent(void* p){
    CHECK(on_main);if(p==reference||p==(char*)track+SV_TRACK_FIELD_MAIN_REF)return track;
    CHECK(p==note||p==curve);return detached?NULL:group;
}
static void* cast(void* p,int delta,const void* source,const void* target,int flags){
    CHECK(on_main&&!delta&&!flags);
    CHECK((uintptr_t)source==SV_TD_NESTED_OBJECT||(uintptr_t)source==SV_TD_PARENT_OBJECT);
    if((uintptr_t)target==SV_TD_NOTE)return p==note||p==alias?note:p==note2?note2:NULL;
    if((uintptr_t)target==SV_TD_NOTE_GROUP)return p==group?group:p==group_alias?(short_group?short_group:group):p==other_group?other_group:NULL;
    if((uintptr_t)target==SV_TD_TIMEAXIS)return p==axis||p==axis_alias?axis:p==short_axis?short_axis:NULL;
    if((uintptr_t)target==SV_TD_GROUP_REF)return p==reference||p==ref_alias?reference:p==(char*)track+SV_TRACK_FIELD_MAIN_REF?p:NULL;
    if((uintptr_t)target==SV_TD_TRACK)return p==track?track:p==track_alias?(short_track?short_track:track):p==short_track?short_track:NULL;
    if((uintptr_t)target==SV_TD_MIXER){
        if(p==mixer||p==mixer_alias)return short_mixer?short_mixer:mixer;
        if(p==(char*)track+SV_TRACK_FIELD_MIXER)return embedded_mixer_wrong?NULL:p;
        return NULL;
    }
    if((uintptr_t)target==SV_TD_AUTOMATION)return p==curve||p==curve_alias?curve:NULL;
    if((uintptr_t)target==SV_TD_PLAYBACK)return p==playback?playback:p==playback_alias?(short_playback?short_playback:playback):NULL;
    return NULL;
}
sv_error_t host_automation_validate_value(sv_automation_t* p,double value){
    CHECK(on_main&&p==(void*)curve&&isfinite(value));curve_preflights++;return curve_error;
}
sv_error_t sv_automation_get_point(sv_automation_t* p,int index,sv_auto_point_t* point){
    CHECK(on_main&&p==(void*)curve&&index==curve_index);curve_reads++;
    if(curve_error==SV_OK)*point=(sv_auto_point_t){curve_blick,0.5};
    return curve_error;
}
sv_error_t sv_thunk_wrap_object(SvThunkVar* out,void* raw){
    CHECK(on_main&&raw==expected_object);if(wrap_error!=SV_OK)return wrap_error;
    out->tag=SV_THUNK_TAG_OBJECT;out->value=(uintptr_t)raw;return SV_OK;
}
sv_error_t sv_thunk_native_release(SvThunkVar* value){CHECK(on_main);releases++;value->tag=value->value=0;return cleanup_error;}
int32_t sv_thunk_number_value(const SvThunkVar* value){return (int32_t)value->value;}
sv_error_t host_created_note_discard(sv_note_t* p){
    CHECK(on_main&&(p==(void*)note||p==(void*)note2));note_transfers++;return transfer_error;
}
int sv_note_group_get_num_notes_direct(sv_note_group_t* p){
    CHECK(on_main&&p==(void*)group);return *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT);
}
sv_error_t sv_thunk_invoke_object_method(const void* method,void* self,void* argument,SvThunkVar* out){
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"NoteGroup.addNote"))entry=&sv_thunk_tables[i];
    CHECK(on_main&&self==group&&(argument==note||argument==note2)&&entry&&(uintptr_t)method==entry->table);
    if(batch_insert && batch_calls++==batch_fail_after)return SV_ERR_INTERNAL;
    object_calls++;out->tag=result_tag;out->value=(uint32_t)object_index;
    if(invoke_error==SV_OK){
        *(void**)((char*)argument+SV_NESTED_FIELD_INDEX_PROVIDER)=group;
        if(batch_insert)out->value=(uint32_t)++*(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT);
    }
    return invoke_error;
}
sv_error_t sv_thunk_invoke(const void* method,const SvThunkVar* self,const SvThunkVar* args,int argc,SvThunkVar* out){
    const SvThunkTableEntry* entry=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,expected_method))entry=&sv_thunk_tables[i];
    CHECK(on_main&&entry&&(uintptr_t)method==entry->table&&argc==expected_argc&&self->value==(uintptr_t)expected_object);
    CHECK(args[0].tag==expected_tag);
    if(expected_tag==SV_THUNK_TAG_STRING)CHECK(args[0].value&&strcmp((const char*)args[0].value,expected_text)==0);
    else CHECK(args[0].value==expected_value);
    for(int i=1;i<argc;i++)CHECK(args[i].tag==extra_args[i-1].tag&&args[i].value==extra_args[i-1].value);
    invocations++;out->tag=result_tag;out->value=result_tag==SV_THUNK_TAG_ARRAY?123:0;
    return invoke_error;
}
static void map_native(uintptr_t address,uintptr_t target){
    void* page=(void*)(address&~(uintptr_t)65535);
    MEMORY_BASIC_INFORMATION region;CHECK(VirtualQuery(page,&region,sizeof(region))!=0);
    if(region.State==MEM_FREE)CHECK(VirtualAlloc(page,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE)==page);
    DWORD writable;CHECK(VirtualProtect(page,65536,PAGE_READWRITE,&writable));
    unsigned char jump[]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};memcpy(jump+2,&target,sizeof(target));memcpy((void*)address,jump,sizeof(jump));
    DWORD old;CHECK(VirtualProtect(page,65536,PAGE_EXECUTE_READ,&old));CHECK(FlushInstructionCache(GetCurrentProcess(),(void*)address,sizeof(jump)));
}
static uintptr_t* string_ctor(uintptr_t* out,const char* utf8){
    CHECK(on_main);char* value=malloc(strlen(utf8)+1);CHECK(value!=NULL);strcpy(value,utf8);
    *out=(uintptr_t)value;string_ctors++;string_owners++;return out;
}
static void database_setter(void* ref,uintptr_t* owners,uint8_t record){
    CHECK(on_main&&ref==expected_object&&record==1&&string_owners==7);
    const char* expected[]={expected_database.name,expected_database.language,expected_database.phoneset,
        expected_database.language_override,expected_database.phoneset_override,expected_database.backend,expected_database.version};
    for(int i=0;i<7;i++){CHECK(!strcmp((const char*)owners[i],expected[i]));free((void*)owners[i]);string_owners--;}
    binding_calls++;
}
static void legacy_name_core(void* object,uintptr_t* owner,uint8_t history){
    (void)object;CHECK(on_main&&history==1);legacy_name_calls++;
    free((void*)*owner);string_owners--;*owner=0;
}
/* Legacy two-dispatch callers link here during the before-repair run. The
 * corrected production wrappers must resolve the child in their GUI owner. */
static void get_mixer_main(void* p){
    void** pair=p;
    if(pair[0]==track||pair[0]==track_alias)pair[1]=(char*)track+SV_TRACK_FIELD_MIXER;
}
sv_mixer_t* sv_track_get_mixer(sv_track_t* p){
    mixer_getters++;void* pair[]={p,NULL};
    return sv_run_on_main_thread(get_mixer_main,pair)?pair[1]:NULL;
}
/* This file includes exact source slices, not a parallel setter implementation. */
#include "note_numeric_under_test.c"

static sv_error_t run(int kind,sv_note_t* n,sv_note_group_t* g,int64_t t,double p){
    switch(kind){
    case 0:return sv_note_set_pitch(n,p);case 1:return sv_note_set_pitch_in_group(n,g,p);
    case 2:return sv_note_set_onset(n,t);case 3:return sv_note_set_onset_in_group(n,g,t);
    case 4:return sv_note_set_duration(n,t);case 5:return sv_note_set_duration_in_group(n,g,t);
    default:return sv_note_set_pitch_direct(n,(int)p);
    }
}
static sv_error_t text_run(int kind,sv_note_t* n,sv_note_group_t* g,const char* text){
    switch(kind){
    case 0:return sv_note_set_lyrics(n,text);case 1:return sv_note_set_lyrics_in_group(n,g,text);
    case 2:return sv_note_set_phonemes(n,text);default:return sv_note_set_phonemes_in_group(n,g,text);
    }
}
static sv_error_t mixer_run(int kind,void* p,double value){
    switch(kind){
    case 0:return sv_mixer_set_gain_db(p,value);
    case 1:return sv_mixer_set_pan(p,value);
    case 2:return sv_track_set_muted(p,value!=0);
    case 3:return sv_track_set_solo(p,value!=0);
    default:return sv_track_set_bounced(p,value!=0);
    }
}
static void playback_seek_cases(void){
    int started=invocations;
    playback[0]=playback_alias[0]=(uintptr_t)table;
    seek_stream[0]=seek_sample[0]=(uintptr_t)seek_methods;seek_sample[1]=(uintptr_t)seek_stream;
    seek_methods[4]=(uintptr_t)parent;
    *(int32_t*)((char*)seek_stream+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE)=48000;
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=seek_stream;
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_SAMPLE_INTERFACE)=seek_sample;
    expected_object=playback;expected_method="PlaybackControl.seek";
    expected_tag=SV_THUNK_TAG_DOUBLE;expected_argc=1;result_tag=SV_THUNK_TAG_VOID;
    double seconds=4.25;memcpy(&expected_value,&seconds,sizeof(seconds));
    g_sessionActive=false;env[SV_ENV_FIELD_DOCUMENT/8]=(uintptr_t)group;
    int b=boundaries,f=finishes;
    boundary_error=SV_ERR_INTERNAL;
    CHECK(sv_playback_seek((void*)playback_alias,seconds)==SV_OK);
    CHECK(boundaries==b&&finishes==f+1&&!g_sessionActive);boundary_error=SV_OK;
    g_sessionActive=true;f=finishes;b=boundaries;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_OK);
    CHECK(g_sessionActive&&finishes==f&&boundaries==b);g_sessionActive=false;
    env[SV_ENV_FIELD_DOCUMENT/8]=0;int w=wires;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_OK);
    CHECK(wires==w+1&&!g_sessionActive&&boundaries==b);
    const double bad[]={-1,NAN,INFINITY,-INFINITY,1e300};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++){
        int n=invocations,begin=begins;memcpy(&expected_value,&bad[i],sizeof(double));
        CHECK(sv_playback_seek((void*)playback,bad[i])==SV_ERR_INVALID_ARG);
        CHECK(invocations==n&&begins==begin);
    }
    memcpy(&expected_value,&seconds,sizeof(seconds));
    CHECK(sv_playback_seek(NULL,seconds)==SV_ERR_NULL_PTR);
    int n=invocations,begin=begins;
    CHECK(sv_playback_seek((void*)wrong,seconds)==SV_ERR_INVALID_ARG);
    CHECK(invocations==n&&begins==begin);
    dispatch_enabled=false;
    CHECK(sv_playback_seek((void*)1,seconds)==SV_ERR_NOT_READY);dispatch_enabled=true;
    int dispatch_before=dispatches;
    CHECK(sv_playback_seek((void*)1,seconds)==SV_ERR_NULL_PTR);
    CHECK(dispatches==dispatch_before+1&&invocations==n&&begins==begin);
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=NULL;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=seek_stream;
    *(int32_t*)((char*)seek_stream+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE)=0;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)seek_stream+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE)=48000;
    seek_methods[4]=0;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    seek_methods[4]=(uintptr_t)seek_methods;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    seek_methods[4]=(uintptr_t)parent;
    CHECK(invocations==n&&begins==begin);
    unsigned char* pages=VirtualAlloc(NULL,8192,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    CHECK(pages!=NULL);
    if(pages){DWORD old;CHECK(VirtualProtect(pages+4096,4096,PAGE_NOACCESS,&old));
        short_playback=pages+4096-SV_PLAYBACK_HEAD_ACCESS_BYTES+8;
        memcpy(short_playback,playback,sizeof(uintptr_t));expected_object=short_playback;
        CHECK(sv_playback_seek((void*)playback_alias,seconds)==SV_ERR_INVALID_ARG);
        CHECK(invocations==n&&begins==begin);expected_object=playback;
        short_playback=NULL;CHECK(VirtualFree(pages,0,MEM_RELEASE));}
    // Admit the actual known wrapper/stream method identities, but keep all
    // calls intercepted by the production thunk stub in this child process.
    map_native(SV_VA_PLAYBACK_SAMPLE_SET_POSITION,(uintptr_t)parent);
    map_native(SV_VA_PLAYBACK_STREAM_SET_POSITION,(uintptr_t)parent);
    seek_methods[4]=SV_VA_PLAYBACK_SAMPLE_SET_POSITION;
    seek_sample[1]=0;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    seek_sample[1]=(uintptr_t)seek_stream;
    seek_stream_methods[4]=SV_VA_PLAYBACK_STREAM_SET_POSITION;seek_stream[0]=(uintptr_t)seek_stream_methods;
    CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
    unsigned char* large=VirtualAlloc(NULL,SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    CHECK(large!=NULL);
    if(large){
        *(uintptr_t*)large=(uintptr_t)seek_stream_methods;
        *(int32_t*)(large+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE)=48000;
        *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=large;seek_sample[1]=(uintptr_t)large;
        CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
        *(int32_t*)(large+SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE)=24000;
        CHECK(sv_playback_seek((void*)playback,seconds)==SV_ERR_NOT_READY);
        *(uintptr_t*)(large+SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET)=(uintptr_t)seek_methods;
        *(uintptr_t*)(large+SV_PLAYBACK_STREAM_FIELD_POSITION_RESET)=(uintptr_t)seek_methods;
        seek_methods[4]=(uintptr_t)parent;seek_sample[0]=(uintptr_t)seek_stream_methods;
        // Use a separate wrapper table so its verified identity remains exact.
        uintptr_t wrapper_methods[5]={0,0,0,0,SV_VA_PLAYBACK_SAMPLE_SET_POSITION};seek_sample[0]=(uintptr_t)wrapper_methods;
        CHECK(sv_playback_seek((void*)playback,seconds)==SV_OK);
        CHECK(boundaries==b&&!g_sessionActive);
        double limit=nextafter(0x1p63/48000.0,INFINITY);memcpy(&expected_value,&limit,sizeof(limit));
        CHECK(sv_playback_seek((void*)playback,limit)==SV_ERR_INVALID_ARG);
        double below=nextafter(0x1p63/48000.0,0.0);memcpy(&expected_value,&below,sizeof(below));
        CHECK(sv_playback_seek((void*)playback,below)==SV_OK);
        CHECK(boundaries==b);CHECK(VirtualFree(large,0,MEM_RELEASE));
    }
    printf("Playback seek production GUI boundaries: %d failures; %d invocations\n",failures,invocations-started);
}
int main(void){
    map_native(SV_VA_DYNAMIC_CAST,(uintptr_t)cast);
    map_native(SV_VA_JUCE_STRING_FROM_UTF8,(uintptr_t)string_ctor);
    map_native(SV_VA_REF_SET_DB_DESC,(uintptr_t)database_setter);
    map_native(SV_VA_TRACK_SET_NAME_CORE,(uintptr_t)legacy_name_core);
    map_native(SV_VA_NG_SET_NAME_CORE,(uintptr_t)legacy_name_core);
    table[SV_NESTED_SLOT_GET_PARENT]=(uintptr_t)parent;
    note[0]=group[0]=other_group[0]=wrong[0]=alias[0]=group_alias[0]=(uintptr_t)table;
    env[SV_ENV_FIELD_DOCUMENT/8]=(uintptr_t)group;
    sv_note_t* n=(sv_note_t*)note;sv_note_group_t* g=(sv_note_group_t*)group;
    for(int kind=0;kind<7;kind++){
        expected_method=kind<2||kind==6?"Note.setPitch":kind<4?"Note.setOnset":"Note.setDuration";
        expected_tag=kind<2||kind==6?SV_THUNK_TAG_NUMBER:SV_THUNK_TAG_INT64;
        expected_value=kind<2||kind==6?63:(uintptr_t)INT64_C(9007199254740993);
        CHECK(run(kind,n,g,INT64_C(9007199254740993),63.75)==SV_OK);
        CHECK(!g_sessionActive&&begins==finishes&&boundaries==invocations&&releases==invocations);
    }
    const double fractional_pitches[]={-0.5,nextafter(-1.0,0.0),127.5,nextafter(128.0,0.0)};
    expected_method="Note.setPitch";expected_tag=SV_THUNK_TAG_NUMBER;
    for(int kind=0;kind<2;kind++)for(size_t i=0;i<sizeof(fractional_pitches)/sizeof(*fractional_pitches);i++){
        expected_value=i<2?0:127;
        CHECK(run(kind,n,g,0,fractional_pitches[i])==SV_OK);
    }
    const int64_t signed_onsets[]={-1,-INT64_C(9007199254740993),INT64_MIN,INT64_MAX,0};
    expected_method="Note.setOnset";expected_tag=SV_THUNK_TAG_INT64;
    for(int kind=2;kind<4;kind++)for(size_t i=0;i<sizeof(signed_onsets)/sizeof(*signed_onsets);i++){
        expected_value=(uintptr_t)signed_onsets[i];
        CHECK(run(kind,n,g,signed_onsets[i],60)==SV_OK);
        CHECK(!g_sessionActive&&begins==finishes&&boundaries==invocations&&releases==invocations);
    }
    int calls=invocations,started=begins;
    for(int kind=0;kind<6;kind++){
        CHECK(run(kind,NULL,g,1,60)==SV_ERR_NULL_PTR);
        CHECK(run(kind,(sv_note_t*)wrong,g,1,60)==SV_ERR_INVALID_ARG);
        if(kind&1){CHECK(run(kind,n,NULL,1,60)==SV_ERR_NULL_PTR);CHECK(run(kind,n,(sv_note_group_t*)wrong,1,60)==SV_ERR_INVALID_ARG);CHECK(run(kind,n,(sv_note_group_t*)other_group,1,60)==SV_ERR_INVALID_ARG);}
        if(kind<2){CHECK(run(kind,n,g,1,NAN)==SV_ERR_INVALID_ARG);CHECK(run(kind,n,g,1,INFINITY)==SV_ERR_INVALID_ARG);CHECK(run(kind,n,g,1,-1.0)==SV_ERR_INVALID_ARG);CHECK(run(kind,n,g,1,128.0)==SV_ERR_INVALID_ARG);}
        else if(kind>=4)CHECK(run(kind,n,g,0,60)==SV_ERR_INVALID_ARG);
        *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=2;
        CHECK(run(kind,n,g,1,60)==SV_ERR_NOT_READY);
        *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=0;
    }
    CHECK(invocations==calls&&begins==started);
    expected_method="Note.setPitch";expected_tag=SV_THUNK_TAG_NUMBER;expected_value=63;
    dispatch_enabled=false;CHECK(sv_note_set_pitch(n,63)==SV_ERR_NOT_READY);dispatch_enabled=true;
    CHECK(invocations==calls);
    CHECK(sv_note_set_pitch_in_group((sv_note_t*)alias,(sv_note_group_t*)group_alias,63)==SV_OK);
    detached=true;CHECK(sv_note_set_pitch_in_group(n,g,63)==SV_ERR_INVALID_ARG);CHECK(sv_note_set_pitch(n,63)==SV_OK);detached=false;
    env[SV_ENV_FIELD_DOCUMENT/8]=0;CHECK(sv_note_set_pitch(n,63)==SV_OK&&wires==1);
    int finished=finishes;g_sessionActive=true;CHECK(sv_note_set_pitch(n,63)==SV_OK&&g_sessionActive&&finishes==finished);g_sessionActive=false;
    invoke_error=SV_ERR_UNSUPPORTED;finish_error=SV_ERR_NOT_READY;
    CHECK(sv_note_set_pitch(n,63)==SV_ERR_UNSUPPORTED);invoke_error=SV_OK;
    CHECK(sv_note_set_pitch(n,63)==SV_ERR_NOT_READY);finish_error=SV_OK;
    result_tag=SV_THUNK_TAG_ARRAY;CHECK(sv_note_set_pitch(n,63)==SV_ERR_INTERNAL);result_tag=SV_THUNK_TAG_VOID;
    cleanup_error=SV_ERR_INTERNAL;CHECK(sv_note_set_pitch(n,63)==SV_ERR_INTERNAL);cleanup_error=SV_OK;
    wrap_error=SV_ERR_UNSUPPORTED;calls=invocations;CHECK(sv_note_set_pitch(n,63)==SV_ERR_UNSUPPORTED&&invocations==calls);wrap_error=SV_OK;
    printf("Note numeric production boundaries: %d failures; %d invocations/%d cleanups\n",failures,invocations,releases);
    int text_started=invocations, text_session_balance=begins-finishes;
    const char* unicode="\xE6\xAD\x8C\xE8\xAF\x8D \xF0\x9F\x8E\xB5";
    char long_text[8192];memset(long_text,'x',sizeof(long_text)-1);long_text[sizeof(long_text)-1]=0;
    const char* valid[]={unicode,long_text,""};
    expected_tag=SV_THUNK_TAG_STRING;
    for(int kind=0;kind<4;kind++){
        expected_method=kind<2?"Note.setLyrics":"Note.setPhonemes";
        for(size_t j=0;j<sizeof(valid)/sizeof(*valid);j++){
            expected_text=valid[j];CHECK(text_run(kind,n,g,valid[j])==SV_OK);
            CHECK(!g_sessionActive&&begins-finishes==text_session_balance&&releases==invocations);
        }
        if(!(kind&1)){expected_text="";CHECK(text_run(kind,n,g,NULL)==SV_OK);}
        calls=invocations;started=begins;
        CHECK(text_run(kind,NULL,g,unicode)==SV_ERR_NULL_PTR);
        CHECK(text_run(kind,(sv_note_t*)wrong,g,unicode)==SV_ERR_INVALID_ARG);
        const char invalid[]={ (char)0xc3,'(',0 };
        CHECK(text_run(kind,n,g,invalid)==SV_ERR_INVALID_ARG);
        if(kind&1){
            CHECK(text_run(kind,n,NULL,unicode)==SV_ERR_NULL_PTR);
            CHECK(text_run(kind,n,g,NULL)==SV_ERR_NULL_PTR);
            CHECK(text_run(kind,n,(sv_note_group_t*)wrong,unicode)==SV_ERR_INVALID_ARG);
            CHECK(text_run(kind,n,(sv_note_group_t*)other_group,unicode)==SV_ERR_INVALID_ARG);
        }
        *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=1;
        CHECK(text_run(kind,n,g,unicode)==SV_ERR_NOT_READY);
        *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=0;
        CHECK(invocations==calls&&begins==started);
        expected_text=unicode;CHECK(text_run(kind,(sv_note_t*)alias,(sv_note_group_t*)group_alias,unicode)==SV_OK);
    }
    expected_method="Note.setLyrics";expected_text=unicode;
    env[SV_ENV_FIELD_DOCUMENT/8]=0;CHECK(text_run(0,n,g,unicode)==SV_OK&&wires==2);
    finished=finishes;g_sessionActive=true;CHECK(text_run(1,n,g,unicode)==SV_OK&&g_sessionActive&&finishes==finished);g_sessionActive=false;
    printf("Note text production boundaries: %d failures; %d text invocations\n",failures,invocations-text_started);
    /* TimeAxis uses the actual four C wrappers + same production GUI owner.
     * Native host calls remain stubbed: this proves boundary behavior only. */
    axis[0]=axis_alias[0]=(uintptr_t)table;expected_object=axis;
    sv_timeaxis_t* a=(sv_timeaxis_t*)axis;
    const int axis_started=invocations;
    /* Sole existing marks are protected before session/history; missing keys
     * still invoke the official no-op. Use nonzero keys to test exact lookup. */
    SvHostTempoMark one_tempo={INT64_C(9007199254740993),120,0};
    SvHostMeterMark one_meter={7,4,4,0,0};
    void* tempo_array[]={&one_tempo};void* meter_array[]={&one_meter};
    *(int32_t*)((char*)axis+SV_TA_FIELD_TEMPO_COUNT)=1;
    *(int32_t*)((char*)axis+SV_TA_FIELD_METER_COUNT)=1;
    *(void**)((char*)axis+SV_TA_FIELD_TEMPO_ARRAY)=tempo_array;
    *(void**)((char*)axis+SV_TA_FIELD_METER_ARRAY)=meter_array;
    const int protected_begins=begins,protected_boundaries=boundaries,protected_calls=invocations,protected_finishes=finishes;
    CHECK(sv_timeaxis_remove_tempo_mark(a,one_tempo.blick)==SV_ERR_NOT_READY);
    CHECK(sv_timeaxis_remove_meter_mark(a,one_meter.measure)==SV_ERR_NOT_READY);
    g_sessionActive=true;
    CHECK(sv_timeaxis_remove_tempo_mark(a,one_tempo.blick)==SV_ERR_NOT_READY&&g_sessionActive);
    CHECK(sv_timeaxis_remove_meter_mark(a,one_meter.measure)==SV_ERR_NOT_READY&&g_sessionActive);
    g_sessionActive=false;
    CHECK(begins==protected_begins&&boundaries==protected_boundaries&&invocations==protected_calls&&finishes==protected_finishes);
    *(int32_t*)((char*)axis+SV_TA_FIELD_TEMPO_COUNT)=0;
    *(int32_t*)((char*)axis+SV_TA_FIELD_METER_COUNT)=0;
    for(int kind=0;kind<4;kind++){
        expected_method=kind==0?"TimeAxis.addTempoMark":kind==1?"TimeAxis.removeTempoMark":kind==2?"TimeAxis.addMeasureMark":"TimeAxis.removeMeasureMark";
        expected_argc=kind==0?2:kind==2?3:1;
        expected_tag=kind<2?SV_THUNK_TAG_INT64:SV_THUNK_TAG_NUMBER;
        expected_value=kind<2?(uintptr_t)INT64_C(9007199254740993):INT_MAX;
        result_tag=(kind&1)?SV_THUNK_TAG_BOOL:SV_THUNK_TAG_VOID;
        if(kind==0)sv_thunk_var_double(&extra_args[0],137.25,0);
        else {extra_args[0]=(SvThunkVar){SV_THUNK_TAG_NUMBER,7};extra_args[1]=(SvThunkVar){SV_THUNK_TAG_NUMBER,8};}
        sv_error_t status=kind==0?sv_timeaxis_add_tempo_mark(a,INT64_C(9007199254740993),137.25):kind==1?sv_timeaxis_remove_tempo_mark(a,INT64_C(9007199254740993)):kind==2?sv_timeaxis_add_meter_mark(a,INT_MAX,7,8):sv_timeaxis_remove_meter_mark(a,INT_MAX);
        CHECK(status==SV_OK&&!g_sessionActive);
    }
    calls=invocations;started=begins;
    CHECK(sv_timeaxis_add_tempo_mark(NULL,0,120)==SV_ERR_NULL_PTR);
    CHECK(sv_timeaxis_remove_tempo_mark(NULL,0)==SV_ERR_NULL_PTR);
    CHECK(sv_timeaxis_add_meter_mark(NULL,0,4,4)==SV_ERR_NULL_PTR);
    CHECK(sv_timeaxis_remove_meter_mark(NULL,0)==SV_ERR_NULL_PTR);
    CHECK(sv_timeaxis_add_tempo_mark(a,0,NAN)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_tempo_mark(a,0,INFINITY)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_tempo_mark(a,0,0)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_tempo_mark(a,0,-1)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_meter_mark(a,-1,4,4)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_meter_mark(a,0,0,4)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_meter_mark(a,0,4,0)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_remove_meter_mark(a,-1)==SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_remove_tempo_mark((sv_timeaxis_t*)wrong,0)==SV_ERR_INVALID_ARG);
    CHECK(invocations==calls&&begins==started);
    dispatch_enabled=false;
    CHECK(sv_timeaxis_add_tempo_mark((sv_timeaxis_t*)1,0,120)==SV_ERR_NOT_READY);
    CHECK(sv_timeaxis_remove_tempo_mark((sv_timeaxis_t*)1,0)==SV_ERR_NOT_READY);
    CHECK(sv_timeaxis_add_meter_mark((sv_timeaxis_t*)1,0,4,4)==SV_ERR_NOT_READY);
    CHECK(sv_timeaxis_remove_meter_mark((sv_timeaxis_t*)1,0)==SV_ERR_NOT_READY);
    dispatch_enabled=true;
    unsigned char* pages=VirtualAlloc(NULL,8192,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);CHECK(pages!=NULL);
    if(pages){
        DWORD old;CHECK(VirtualProtect(pages+4096,4096,PAGE_NOACCESS,&old));
        short_axis=pages+4096-SV_TIMEAXIS_ACCESS_BYTES;memcpy(short_axis,&axis[0],sizeof(uintptr_t));
        CHECK(sv_timeaxis_remove_tempo_mark((sv_timeaxis_t*)short_axis,0)==SV_ERR_INVALID_ARG);
        CHECK(invocations==calls&&begins==started);CHECK(VirtualFree(pages,0,MEM_RELEASE));short_axis=NULL;
    }
    expected_method="TimeAxis.removeTempoMark";expected_argc=1;expected_tag=SV_THUNK_TAG_INT64;expected_value=(uintptr_t)-1;result_tag=SV_THUNK_TAG_BOOL;
    *(int32_t*)((char*)axis+SV_TA_FIELD_TEMPO_COUNT)=1;
    finished=finishes;g_sessionActive=true;env[SV_ENV_FIELD_DOCUMENT/8]=0;
    CHECK(sv_timeaxis_remove_tempo_mark((sv_timeaxis_t*)axis_alias,-1)==SV_OK&&g_sessionActive&&finishes==finished&&wires==3);
    *(int32_t*)((char*)axis+SV_TA_FIELD_TEMPO_COUNT)=0;
    g_sessionActive=false;result_tag=SV_THUNK_TAG_VOID;
    CHECK(sv_timeaxis_remove_tempo_mark(a,-1)==SV_ERR_INTERNAL);result_tag=SV_THUNK_TAG_BOOL;
    invoke_error=SV_ERR_UNSUPPORTED;cleanup_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
    CHECK(sv_timeaxis_remove_tempo_mark(a,-1)==SV_ERR_UNSUPPORTED);
    invoke_error=SV_OK;CHECK(sv_timeaxis_remove_tempo_mark(a,-1)==SV_ERR_INTERNAL);
    cleanup_error=SV_OK;CHECK(sv_timeaxis_remove_tempo_mark(a,-1)==SV_ERR_NOT_READY);finish_error=SV_OK;
    printf("TimeAxis production boundaries: %d failures; %d invocations\n",failures,invocations-axis_started);
    reference[0]=track[0]=ref_alias[0]=track_alias[0]=(uintptr_t)table;
    *(uintptr_t*)((char*)track+SV_TRACK_FIELD_MAIN_REF)=(uintptr_t)table;
    result_tag=SV_THUNK_TAG_VOID;expected_argc=1;
    expected_voice=(sv_voice_info_t){.tension=2.5f,.breathiness=-4,.gender=NAN,.consonantStrength=2,.numSingers=16,.stereoSpacing=2};
    strcpy(expected_voice.vdbUri,"Expected Voice");
    for(int is_track=0;is_track<2;is_track++){
        expected_object=is_track?(void*)((char*)track+SV_TRACK_FIELD_MAIN_REF):(void*)reference;
        for(uint32_t mask=1;mask<=SV_VOICE_F_ALL;mask++){
            expected_voice_mask=mask;
            sv_error_t status=is_track?host_set_track_voice_params((void*)track_alias,&expected_voice,mask):host_set_voice_params((void*)ref_alias,&expected_voice,mask);
            CHECK(status==SV_OK&&!g_sessionActive);
        }
    }
    expected_object=reference;expected_voice_mask=SV_VOICE_F_TENSION;
    calls=voice_calls;started=begins;
    CHECK(host_set_voice_params(NULL,&expected_voice,1)==SV_ERR_NULL_PTR);
    CHECK(host_set_voice_params((void*)reference,NULL,1)==SV_ERR_NULL_PTR);
    CHECK(host_set_voice_params((void*)wrong,&expected_voice,1)==SV_ERR_INVALID_ARG);
    CHECK(host_set_track_voice_params((void*)wrong,&expected_voice,1)==SV_ERR_INVALID_ARG);
    CHECK(host_set_voice_params((void*)reference,&expected_voice,0)==SV_ERR_INVALID_ARG);
    CHECK(host_set_voice_params((void*)reference,&expected_voice,SV_VOICE_F_ALL+1)==SV_ERR_INVALID_ARG);
    sv_voice_info_t rejected=expected_voice;rejected.stereoSpacing=0.4f;
    CHECK(host_set_voice_params((void*)reference,&rejected,SV_VOICE_F_SPACING)==SV_ERR_INVALID_ARG);
    rejected=expected_voice;rejected.consonantStrength=2.1f;CHECK(host_set_voice_params((void*)reference,&rejected,SV_VOICE_F_CONSONANT)==SV_ERR_INVALID_ARG);
    rejected=expected_voice;rejected.numSingers=17;CHECK(host_set_voice_params((void*)reference,&rejected,SV_VOICE_F_SINGERS)==SV_ERR_INVALID_ARG);
    rejected=expected_voice;memset(rejected.vdbUri,'x',sizeof(rejected.vdbUri));CHECK(host_set_voice_params((void*)reference,&rejected,1)==SV_ERR_INVALID_ARG);
    rejected=expected_voice;strcpy(rejected.vdbUri,"Other Voice");CHECK(host_set_voice_params((void*)reference,&rejected,1)==SV_ERR_INVALID_ARG);
    *(int32_t*)((char*)track+SV_TRACK_FIELD_UNFINISHED_EDITS)=1;
    CHECK(host_set_voice_params((void*)reference,&expected_voice,1)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)track+SV_TRACK_FIELD_UNFINISHED_EDITS)=0;
    dispatch_enabled=false;CHECK(host_set_voice_params((void*)1,&expected_voice,1)==SV_ERR_NOT_READY);dispatch_enabled=true;
    CHECK(voice_calls==calls&&begins==started);
    finished=finishes;g_sessionActive=true;
    CHECK(host_set_voice_params((void*)reference,&expected_voice,expected_voice_mask)==SV_OK&&g_sessionActive&&finishes==finished);
    g_sessionActive=false;invoke_error=SV_ERR_UNSUPPORTED;finish_error=SV_ERR_INTERNAL;
    CHECK(host_set_voice_params((void*)reference,&expected_voice,expected_voice_mask)==SV_ERR_UNSUPPORTED);
    invoke_error=SV_OK;finish_error=SV_OK;
    printf("Voice production GUI boundaries: %d failures, %d invocations\n",failures,voice_calls);
    expected_database=(sv_database_desc_t){.name="Voice",.language="ja-JP",.phoneset="jp",
        .language_override="en-US",.phoneset_override="en",.backend="SVR3",.version="-1"};
    expected_object=reference;
    CHECK(sv_group_ref_set_database((void*)ref_alias,&expected_database)==SV_OK&&!g_sessionActive&&string_owners==0);
    expected_object=(char*)track+SV_TRACK_FIELD_MAIN_REF;
    CHECK(sv_track_set_database((void*)track_alias,&expected_database)==SV_OK&&!g_sessionActive&&string_owners==0);
    int bind_started=begins,bind_calls=binding_calls,ctor_started=string_ctors;
    CHECK(sv_group_ref_set_database(NULL,&expected_database)==SV_ERR_NULL_PTR);
    CHECK(sv_track_set_database((void*)track,NULL)==SV_ERR_NULL_PTR);
    CHECK(sv_group_ref_set_database((void*)wrong,&expected_database)==SV_ERR_INVALID_ARG);
    CHECK(sv_track_set_database((void*)wrong,&expected_database)==SV_ERR_INVALID_ARG);
    sv_database_desc_t malformed=expected_database;malformed.name[0]=0;
    CHECK(sv_group_ref_set_database((void*)reference,&malformed)==SV_ERR_INVALID_ARG);
    char* malformed_fields[]={malformed.name,malformed.language,malformed.phoneset,malformed.language_override,
        malformed.phoneset_override,malformed.backend,malformed.version};
    const size_t field_sizes[]={sizeof(malformed.name),sizeof(malformed.language),sizeof(malformed.phoneset),sizeof(malformed.language_override),
        sizeof(malformed.phoneset_override),sizeof(malformed.backend),sizeof(malformed.version)};
    for(int i=0;i<7;i++){
        malformed=expected_database;memset(malformed_fields[i],'x',field_sizes[i]);
        CHECK(sv_group_ref_set_database((void*)reference,&malformed)==SV_ERR_INVALID_ARG);
        malformed=expected_database;malformed_fields[i][0]=(char)0xff;malformed_fields[i][1]=0;
        CHECK(sv_track_set_database((void*)track,&malformed)==SV_ERR_INVALID_ARG);
    }
    *(int32_t*)((char*)track+SV_TRACK_FIELD_UNFINISHED_EDITS)=1;
    CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_NOT_READY);
    CHECK(sv_track_set_database((void*)track,&expected_database)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)track+SV_TRACK_FIELD_UNFINISHED_EDITS)=0;
    dispatch_enabled=false;CHECK(sv_group_ref_set_database((void*)1,&expected_database)==SV_ERR_NOT_READY);dispatch_enabled=true;
    CHECK(begins==bind_started&&binding_calls==bind_calls&&string_ctors==ctor_started);
    expected_object=reference;
    for(int i=0;i<7;i++){
        malformed=expected_database;memset(malformed_fields[i],'x',field_sizes[i]-1);malformed_fields[i][field_sizes[i]-1]=0;
        sv_database_desc_t previous=expected_database;expected_database=malformed;
        CHECK(sv_group_ref_set_database((void*)reference,&malformed)==SV_OK&&string_owners==0);
        expected_database=previous;
    }
    malformed=expected_database;strcpy(malformed.name,"\xe6\xad\x8c\xf0\x9f\x8e\xb5");
    sv_database_desc_t saved_database=expected_database;expected_database=malformed;clear_database_on_dispatch=&malformed;
    CHECK(sv_group_ref_set_database((void*)reference,&malformed)==SV_OK&&string_owners==0);
    CHECK((unsigned char)malformed.name[0]==0xdd);expected_database=saved_database;
    finished=finishes;g_sessionActive=true;env[SV_ENV_FIELD_DOCUMENT/8]=0;
    CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_OK&&g_sessionActive&&finishes==finished&&string_owners==0);
    g_sessionActive=false;bind_calls=binding_calls;ctor_started=string_ctors;
    begin_error=SV_ERR_UNSUPPORTED;CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_UNSUPPORTED);begin_error=SV_OK;
    env[SV_ENV_FIELD_DOCUMENT/8]=0;wire_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
    CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_INTERNAL&&!g_sessionActive);wire_error=SV_OK;
    boundary_error=SV_ERR_UNSUPPORTED;CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_UNSUPPORTED);boundary_error=SV_OK;
    no_project=true;CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_NOT_READY);no_project=false;
    CHECK(binding_calls==bind_calls&&string_ctors==ctor_started&&string_owners==0);
    finish_error=SV_ERR_INTERNAL;CHECK(sv_group_ref_set_database((void*)reference,&expected_database)==SV_ERR_INTERNAL);
    finish_error=SV_OK;
    printf("Database production GUI boundaries: %d failures, %d consumed descriptors\n",failures,binding_calls);
    curve[0]=curve_alias[0]=(uintptr_t)table;
    expected_object=curve;expected_method="Automation.add";expected_argc=2;result_tag=SV_THUNK_TAG_BOOL;
    expected_tag=SV_THUNK_TAG_INT64;expected_value=(uintptr_t)-123;
    sv_thunk_var_double(&extra_args[0],0.25,0);
    CHECK(sv_automation_add_point((void*)curve_alias,-123,0.25)==SV_OK&&!g_sessionActive);
    int before_calls=invocations,before_bounds=boundaries,before_preflights=curve_preflights;
    CHECK(sv_automation_add_point(NULL,0,0)==SV_ERR_NULL_PTR);
    CHECK(sv_automation_add_point((void*)curve,0,NAN)==SV_ERR_INVALID_ARG);
    CHECK(sv_automation_add_point((void*)curve,0,INFINITY)==SV_ERR_INVALID_ARG);
    CHECK(sv_automation_add_point((void*)wrong,0,0)==SV_ERR_INVALID_ARG);
    for(int i=0;i<3;i++){
        const size_t offsets[]={SV_AUTO_FIELD_OVERLAY_COUNT,SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT,SV_AUTO_FIELD_WORKING_COUNT};
        *(uint64_t*)((char*)curve+offsets[i])=1;
        CHECK(sv_automation_add_point((void*)curve,0,0)==SV_ERR_NOT_READY);
        CHECK(sv_automation_remove_point((void*)curve,2)==SV_ERR_NOT_READY);
        *(uint64_t*)((char*)curve+offsets[i])=0;
    }
    *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=1;
    CHECK(sv_automation_add_point((void*)curve,0,0)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=0;
    CHECK(curve_preflights==before_preflights&&invocations==before_calls&&boundaries==before_bounds);
    curve_error=SV_ERR_INVALID_ARG;finish_error=SV_ERR_INTERNAL;
    CHECK(sv_automation_add_point((void*)curve,-123,0.25)==SV_ERR_INVALID_ARG);
    CHECK(boundaries==before_bounds&&invocations==before_calls&&!g_sessionActive);
    curve_error=SV_OK;finish_error=SV_OK;
    expected_method="Automation.remove";expected_argc=1;expected_value=(uintptr_t)curve_blick;
    CHECK(sv_automation_remove_point((void*)curve_alias,2)==SV_OK&&curve_reads==1&&!g_sessionActive);
    CHECK(sv_automation_remove_point(NULL,0)==SV_ERR_NULL_PTR);
    CHECK(sv_automation_remove_point((void*)curve,-1)==SV_ERR_INVALID_ARG);
    before_bounds=boundaries;before_calls=invocations;curve_index=INT_MAX;curve_error=SV_ERR_OUT_OF_RANGE;
    CHECK(sv_automation_remove_point((void*)curve,INT_MAX)==SV_ERR_OUT_OF_RANGE);
    CHECK(boundaries==before_bounds&&invocations==before_calls);
    curve_index=2;curve_error=SV_OK;g_sessionActive=true;finished=finishes;
    CHECK(sv_automation_remove_point((void*)curve,2)==SV_OK&&g_sessionActive&&finishes==finished);
    g_sessionActive=false;result_tag=SV_THUNK_TAG_VOID;
    CHECK(sv_automation_remove_point((void*)curve,2)==SV_ERR_INTERNAL);
    result_tag=SV_THUNK_TAG_BOOL;dispatch_enabled=false;
    CHECK(sv_automation_remove_point((void*)1,2)==SV_ERR_NOT_READY);dispatch_enabled=true;
    printf("Automation production GUI boundaries: %d failures; %d preflights/%d index reads\n",failures,curve_preflights,curve_reads);
    /* Actual exported Note collection entrypoints, using adjusted receivers,
     * same-callback guards, official result classes and first-error ownership. */
    expected_object=group;expected_argc=1;
    *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT)=4;
    *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
    int old_objects=object_calls,old_begins=begins,old_boundaries=boundaries;
    CHECK(sv_note_group_add_note(NULL,(void*)note)==SV_ERR_NULL_PTR);
    CHECK(sv_note_group_add_note((void*)group,NULL)==SV_ERR_NULL_PTR);
    CHECK(sv_note_group_add_note((void*)wrong,(void*)note)==SV_ERR_INVALID_ARG);
    CHECK(sv_note_group_add_note((void*)group,(void*)wrong)==SV_ERR_INVALID_ARG);
    *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=group;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_INVALID_ARG);
    *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
    CHECK(sv_note_group_remove_note(NULL,0)==SV_ERR_NULL_PTR);
    CHECK(sv_note_group_remove_note((void*)group,-1)==SV_ERR_INVALID_ARG);
    CHECK(sv_note_group_remove_note((void*)group,4)==SV_ERR_OUT_OF_RANGE);
    CHECK(sv_note_group_remove_note((void*)group,INT_MAX)==SV_ERR_OUT_OF_RANGE);
    *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=1;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_NOT_READY);
    CHECK(sv_note_group_remove_note((void*)group,0)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)group+SV_GROUP_FIELD_UNFINISHED_EDITS)=0;
    *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT)=-1;
    CHECK(sv_note_group_remove_note((void*)group,0)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT)=INT_MAX;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_NOT_READY);
    *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT)=4;
    dispatch_enabled=false;
    CHECK(sv_note_group_add_note((void*)1,(void*)1)==SV_ERR_NOT_READY);
    CHECK(sv_note_group_remove_note((void*)1,0)==SV_ERR_NOT_READY);dispatch_enabled=true;
    CHECK(object_calls==old_objects&&begins==old_begins&&boundaries==old_boundaries);
    env[SV_ENV_FIELD_DOCUMENT/8]=0;int old_wires=wires;
    result_tag=SV_THUNK_TAG_NUMBER;
    CHECK(sv_note_group_add_note((void*)group_alias,(void*)alias)==SV_OK&&!g_sessionActive&&wires==old_wires+1&&note_transfers==1);
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_INVALID_ARG);
    *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
    g_sessionActive=true;finished=finishes;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_OK&&g_sessionActive&&finishes==finished&&note_transfers==2);
    g_sessionActive=false;
    expected_method="NoteGroup.removeNote";expected_tag=SV_THUNK_TAG_INT64;expected_value=4;
    result_tag=SV_THUNK_TAG_VOID;
    CHECK(sv_note_group_remove_note((void*)group_alias,3)==SV_OK&&!g_sessionActive);
    g_sessionActive=true;finished=finishes;expected_value=1;
    CHECK(sv_note_group_remove_note((void*)group,0)==SV_OK&&g_sessionActive&&finishes==finished);g_sessionActive=false;
    result_tag=SV_THUNK_TAG_NUMBER;
    CHECK(sv_note_group_remove_note((void*)group,0)==SV_ERR_INTERNAL);
    int old_transfers=note_transfers;
    *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
    result_tag=SV_THUNK_TAG_VOID;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_INTERNAL&&note_transfers==old_transfers);
    for(int invalid=0;invalid<2;invalid++){
        *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
        result_tag=SV_THUNK_TAG_NUMBER;object_index=invalid?6:0;
        CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_INTERNAL&&note_transfers==old_transfers);
    }
    object_index=3;*(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
    invoke_error=SV_ERR_UNSUPPORTED;cleanup_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_UNSUPPORTED&&note_transfers==old_transfers);
    invoke_error=SV_OK;cleanup_error=SV_OK;finish_error=SV_OK;transfer_error=SV_ERR_UNSUPPORTED;
    CHECK(sv_note_group_add_note((void*)group,(void*)note)==SV_ERR_UNSUPPORTED&&note_transfers==old_transfers+1);
    transfer_error=SV_OK;
    printf("Note collection production GUI boundaries: %d failures; %d object calls/%d ownership transfers\n",failures,object_calls,note_transfers);
    /* Batch owner uses the same production setter and only suppresses the
     * second boundary. Native failure and post-insert cleanup differ. */
    memcpy(note2,note,sizeof(note2));batch_insert=true;
    sv_note_t* batch_notes[]={(void*)note,(void*)note2};int added=-1;
    CHECK(host_add_notes((void*)group,batch_notes,2,&added)==SV_ERR_NOT_READY&&added==0);
    for(int scenario=0;scenario<3;scenario++){
        *(void**)((char*)note+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
        *(void**)((char*)note2+SV_NESTED_FIELD_INDEX_PROVIDER)=NULL;
        *(int32_t*)((char*)group+SV_GROUP_FIELD_NOTE_COUNT)=4;
        batch_calls=0;batch_fail_after=scenario==1?1:-1;
        cleanup_error=scenario==2?SV_ERR_INTERNAL:SV_OK;
        g_sessionActive=true;int b=boundaries,f=finishes;
        CHECK(host_add_notes((void*)group,batch_notes,2,&added)==(scenario?SV_ERR_INTERNAL:SV_OK));
        CHECK(added==(scenario?1:2)&&boundaries==b+1&&finishes==f&&g_sessionActive);
    }
    batch_insert=false;cleanup_error=SV_OK;g_sessionActive=false;
    /* Five actual C wrappers + shared production C++ owner. Guard pages and
     * adjusted aliases exercise rejected access; native effects are stubbed. */
    mixer[0]=mixer_alias[0]=(uintptr_t)table;
    *(uintptr_t*)((char*)track+SV_TRACK_FIELD_MIXER)=(uintptr_t)table;
    const int mixer_started=invocations;
    const char* methods[]={"TrackMixer.setGainDecibel","TrackMixer.setPan","TrackMixer.setMuted","TrackMixer.setSolo","Track.setBounced"};
    for(int kind=0;kind<5;kind++){
        void* receiver=kind<2?(void*)mixer_alias:(void*)track_alias;
        expected_object=kind<2?(void*)mixer:kind<4?(void*)((char*)track+SV_TRACK_FIELD_MIXER):(void*)track;
        expected_method=methods[kind];expected_argc=1;result_tag=SV_THUNK_TAG_VOID;
        SvThunkVar argument;
        if(kind<2)sv_thunk_var_double(&argument,0.25,0);
        else argument=(SvThunkVar){SV_THUNK_TAG_BOOL,1};
        expected_tag=argument.tag;expected_value=argument.value;
        int d=dispatches,b=boundaries,f=finishes,r=releases;
        CHECK(mixer_run(kind,receiver,0.25)==SV_OK&&!g_sessionActive);
        CHECK(dispatches==d+1&&boundaries==b+(kind<4)&&finishes==f+1&&releases==r+1&&mixer_getters==0);
        calls=invocations;started=begins;b=boundaries;
        CHECK(mixer_run(kind,NULL,0.25)==SV_ERR_NULL_PTR);
        CHECK(mixer_run(kind,(void*)wrong,0.25)==SV_ERR_INVALID_ARG);
        CHECK(mixer_run(kind,(void*)1,0.25)==SV_ERR_NULL_PTR);
        dispatch_enabled=false;
        CHECK(mixer_run(kind,(void*)1,0.25)==SV_ERR_NOT_READY);dispatch_enabled=true;
        if(kind<4){
            uintptr_t* snapshot=(uintptr_t*)((char*)expected_object+SV_MIXER_FIELD_UNDO_STATE);
            pending_on_dispatch=snapshot;
            CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_NOT_READY&&*snapshot==1);
            *snapshot=0;
        }
        if(kind==2||kind==3){
            embedded_mixer_wrong=true;
            CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_INVALID_ARG);embedded_mixer_wrong=false;
        }
        CHECK(invocations==calls&&begins==started&&boundaries==b);
        env[SV_ENV_FIELD_DOCUMENT/8]=0;old_wires=wires;
        g_sessionActive=true;f=finishes;d=dispatches;
        CHECK(mixer_run(kind,receiver,0.25)==SV_OK&&g_sessionActive&&finishes==f&&wires==old_wires+1&&dispatches==d+1);
        g_sessionActive=false;
        /* Preserve first invoke/cleanup error and always finish only our
         * implicit session. VOID is required even for nonundoable bounced. */
        invoke_error=SV_ERR_UNSUPPORTED;cleanup_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
        CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_UNSUPPORTED&&!g_sessionActive);
        invoke_error=SV_OK;CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_INTERNAL);
        cleanup_error=SV_OK;CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_NOT_READY);
        finish_error=SV_OK;result_tag=SV_THUNK_TAG_BOOL;
        CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_INTERNAL);result_tag=SV_THUNK_TAG_VOID;
        calls=invocations;f=finishes;
        begin_error=SV_ERR_UNSUPPORTED;
        CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_UNSUPPORTED&&finishes==f);begin_error=SV_OK;
        env[SV_ENV_FIELD_DOCUMENT/8]=0;wire_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
        CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_INTERNAL&&!g_sessionActive);
        wire_error=finish_error=SV_OK;
        wrap_error=SV_ERR_UNSUPPORTED;
        CHECK(mixer_run(kind,receiver,0.25)==SV_ERR_UNSUPPORTED);wrap_error=SV_OK;
        CHECK(invocations==calls);
        boundary_error=SV_ERR_UNSUPPORTED;b=boundaries;
        CHECK(mixer_run(kind,receiver,0.25)==(kind<4?SV_ERR_UNSUPPORTED:SV_OK));
        CHECK(boundaries==b+(kind<4));boundary_error=SV_OK;
    }
    expected_object=mixer;
    for(int kind=0;kind<2;kind++){
        expected_method=methods[kind];expected_tag=SV_THUNK_TAG_DOUBLE;
        const double bound=kind?1:24;
        calls=invocations;started=begins;
        const double invalid[]={NAN,INFINITY,-INFINITY,-bound-0.01,bound+0.01};
        for(size_t i=0;i<sizeof(invalid)/sizeof(*invalid);i++)
            CHECK(mixer_run(kind,mixer,invalid[i])==SV_ERR_INVALID_ARG);
        CHECK(invocations==calls&&begins==started);
        const double valid[]={-bound,bound,0,-0.25};
        for(size_t i=0;i<sizeof(valid)/sizeof(*valid);i++){
            SvThunkVar arg;sv_thunk_var_double(&arg,valid[i],0);expected_value=arg.value;
            CHECK(mixer_run(kind,mixer_alias,valid[i])==SV_OK);
        }
    }
    pages=VirtualAlloc(NULL,8192,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);CHECK(pages!=NULL);
    if(pages){
        DWORD old;CHECK(VirtualProtect(pages+4096,4096,PAGE_NOACCESS,&old));
        short_mixer=pages+4096-SV_MIXER_FIELD_UNDO_STATE;
        memcpy(short_mixer,&mixer[0],sizeof(uintptr_t));
        started=begins;calls=invocations;
        CHECK(sv_mixer_set_gain_db((void*)mixer_alias,0.25)==SV_ERR_INVALID_ARG);
        CHECK(sv_mixer_set_pan((void*)mixer_alias,0.25)==SV_ERR_INVALID_ARG);
        short_mixer=NULL;
        short_track=pages+4096-SV_TRACK_FIELD_MIXER;
        memcpy(short_track,&track[0],sizeof(uintptr_t));
        CHECK(sv_track_set_muted(short_track,true)==SV_ERR_INVALID_ARG);
        CHECK(sv_track_set_solo(short_track,true)==SV_ERR_INVALID_ARG);
        CHECK(sv_track_set_bounced(short_track,true)==SV_ERR_INVALID_ARG);
        CHECK(begins==started&&invocations==calls);
        short_track=NULL;CHECK(VirtualFree(pages,0,MEM_RELEASE));
    }
    printf("Mixer/bounced production GUI boundaries: %d failures; %d invocations\n",failures,invocations-mixer_started);
    /* Actual public name wrappers + production owner. This is a boundary
     * test; the official closure's String/history semantics need live proof. */
    const int name_started=invocations;
    expected_tag=SV_THUNK_TAG_STRING;expected_argc=1;result_tag=SV_THUNK_TAG_VOID;
    for(int is_track=0;is_track<2;is_track++){
        void* receiver=is_track?(void*)track_alias:(void*)group_alias;
        expected_object=is_track?(void*)track:(void*)group;
        expected_method=is_track?"Track.setName":"NoteGroup.setName";
        const char* names[]={unicode,long_text,"",NULL};
        for(size_t i=0;i<sizeof(names)/sizeof(*names);i++){
            expected_text=names[i]?names[i]:"";
            int b=boundaries,f=finishes,r=releases,d=dispatches;
            sv_error_t code=is_track?sv_track_set_name(receiver,names[i]):sv_note_group_set_name(receiver,names[i]);
            CHECK(code==SV_OK&&!g_sessionActive&&dispatches==d+1&&boundaries==b+1&&finishes==f+1&&releases==r+1);
        }
        expected_text=unicode;calls=invocations;started=begins;
        CHECK((is_track?sv_track_set_name(NULL,unicode):sv_note_group_set_name(NULL,unicode))==SV_ERR_NULL_PTR);
        CHECK((is_track?sv_track_set_name((void*)wrong,unicode):sv_note_group_set_name((void*)wrong,unicode))==SV_ERR_INVALID_ARG);
        CHECK((is_track?sv_track_set_name(receiver,"\xff"):sv_note_group_set_name(receiver,"\xc0\x80"))==SV_ERR_INVALID_ARG);
        dispatch_enabled=false;
        CHECK((is_track?sv_track_set_name((void*)1,unicode):sv_note_group_set_name((void*)1,unicode))==SV_ERR_NOT_READY);
        dispatch_enabled=true;CHECK(calls==invocations&&started==begins);
        int f=finishes;
        begin_error=SV_ERR_UNSUPPORTED;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_UNSUPPORTED);
        CHECK(finishes==f&&invocations==calls&&!g_sessionActive);begin_error=SV_OK;
        env[SV_ENV_FIELD_DOCUMENT/8]=0;wire_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_INTERNAL);
        CHECK(invocations==calls&&!g_sessionActive&&finishes==f+1);wire_error=finish_error=SV_OK;
        boundary_error=SV_ERR_UNSUPPORTED;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_UNSUPPORTED);
        CHECK(invocations==calls&&!g_sessionActive);boundary_error=SV_OK;
        wrap_error=SV_ERR_UNSUPPORTED;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_UNSUPPORTED);
        CHECK(invocations==calls&&!g_sessionActive);wrap_error=SV_OK;
        /* The alias header is readable while its adjusted typed result ends
         * in a guard page. Reject before any session/history/native call. */
        unsigned char* pages=VirtualAlloc(NULL,8192,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
        CHECK(pages!=NULL);
        if(pages){
            DWORD previous=0;CHECK(VirtualProtect(pages+4096,4096,PAGE_NOACCESS,&previous));
            void* adjusted=pages+4096-(is_track?SV_TRACK_ACCESS_BYTES:SV_GROUP_ACCESS_BYTES)+8;
            memcpy(adjusted,is_track?(void*)track:(void*)group,sizeof(uintptr_t));
            if(is_track)short_track=adjusted;else short_group=adjusted;
            int b=begins,h=boundaries;
            CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_INVALID_ARG);
            CHECK(begins==b&&boundaries==h&&invocations==calls);
            short_track=short_group=NULL;CHECK(VirtualFree(pages,0,MEM_RELEASE));
        }
        env[SV_ENV_FIELD_DOCUMENT/8]=0;old_wires=wires;
        g_sessionActive=true;finished=finishes;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_OK);
        CHECK(g_sessionActive&&finishes==finished&&wires==old_wires+1);g_sessionActive=false;
        invoke_error=SV_ERR_UNSUPPORTED;cleanup_error=SV_ERR_INTERNAL;finish_error=SV_ERR_NOT_READY;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_UNSUPPORTED);
        invoke_error=SV_OK;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_INTERNAL);
        cleanup_error=SV_OK;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_NOT_READY);
        finish_error=SV_OK;result_tag=SV_THUNK_TAG_STRING;
        CHECK((is_track?sv_track_set_name(receiver,unicode):sv_note_group_set_name(receiver,unicode))==SV_ERR_INTERNAL);
        result_tag=SV_THUNK_TAG_VOID;
    }
    CHECK(legacy_name_calls==0&&string_owners==0);
    printf("Track/Group name production GUI boundaries: %d failures; %d invocations\n",failures,invocations-name_started);
    playback_seek_cases();
    return failures?1:0;
}
