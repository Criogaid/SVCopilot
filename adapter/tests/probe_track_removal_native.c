/* Disposable live C probe. No hooks or model memory writes. Optional history
 * diagnostics use the SDK layout owner, not local host offset literals.
 * DLL: worker calls exported C ABI; snapshots/session setup dispatch to GUI.
 * EXE: exact PID/path/creation-time gate, bounded remote LoadLibrary/run/unload.
 * Only invoke under an ownership/hash-checking controller on a test host. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <math.h>

#ifdef SV_PROBE_DLL
#include <shlobj.h>
#include "sv_sdk.h"
#ifdef SV_PROBE_F0
#define SV_PROBE_COMPUTED_CACHE
#endif
#ifdef SV_PROBE_BUSINESS_STATE_READ
#define SV_PROBE_BUSINESS_STATE
#endif
#include "sv_layout.h"
#include "yyjson.h"
#if defined(SV_PROBE_AUTOMATION) || defined(SV_PROBE_FX) || defined(SV_PROBE_ATTRIBUTES) || defined(SV_PROBE_ATTRIBUTE_WRITE) || defined(SV_PROBE_PITCH_READS) || defined(SV_PROBE_LIBRARY_READS) || defined(SV_PROBE_MATH)
#include <limits.h>
#include "sv_internal.h"
#include "sv_thunk_tables.h"
void* g_sessionEnv;
/* Compile the frozen production getter machinery into this diagnostic DLL.
 * A separate synthetic wrapper/cache avoids touching adapter internals. */
#ifdef SV_PROBE_MATH
#include "sv_thunk.c"
#include "sv_thunk_tables.c"
#else
#include "../../sdk/backend/live/sv_thunk.c"
#include "../../sdk/backend/live/sv_thunk_tables.c"
#endif
#endif
#if defined(SV_PROBE_AUTOMATION) || defined(SV_PROBE_FX) || defined(SV_PROBE_ATTRIBUTE_WRITE) || defined(SV_PROBE_PITCH_READS) || defined(SV_PROBE_LIBRARY_READS)
#include "probe_thunk_cache.h"
#endif
#define APIS(X) \
 X(sv_run_on_main_thread) X(sv_get_current_project) X(sv_get_main_editor) \
 X(sv_editor_get_current_track) X(sv_project_get_file_name) X(sv_project_get_track_count) \
 X(sv_project_get_track) X(sv_project_remove_track) X(sv_project_undo) X(sv_project_redo) \
 X(sv_track_get_name) X(sv_track_get_index) X(sv_track_get_num_groups) X(sv_track_get_group_ref) \
 X(sv_group_ref_get_target) X(sv_group_ref_get_time_offset) X(sv_group_ref_get_pitch_offset) \
 X(sv_note_group_get_name) X(sv_note_group_get_uuid) X(sv_note_group_get_num_notes) X(sv_note_group_get_note) \
 X(sv_note_get_pitch) X(sv_note_get_onset) X(sv_note_get_duration) X(sv_note_get_lyrics) \
 X(sv_note_get_phonemes) X(sv_note_get_detune) X(sv_note_get_language_override) \
 X(sv_session_begin) X(sv_session_wire) X(sv_session_finish) X(sv_session_is_active) \
 X(sv_session_document) X(sv_track_get_mixer) X(sv_mixer_get_fx_params_v2) \
 X(sv_mixer_get_gain_db) X(sv_mixer_get_pan) X(sv_track_is_muted) X(sv_track_is_solo) \
 X(sv_track_is_bounced) X(sv_group_ref_get_database) X(sv_track_get_database) \
 X(sv_group_ref_get_voice) X(sv_track_get_voice) \
 X(sv_group_ref_set_database) X(sv_track_set_database) \
 X(sv_group_ref_set_voice_fields) X(sv_track_set_voice_fields) X(sv_group_ref_set_voice) X(sv_track_set_voice) \
 X(sv_singers_get_project_count) X(sv_singers_scan_project) X(sv_is_voice_valid) \
 X(sv_session_env) X(sv_automation_get_type) X(sv_automation_get_points_count) X(sv_automation_get_point) \
 X(sv_automation_add_point) X(sv_automation_remove_point) \
 X(sv_note_create) X(sv_note_group_add_note) X(sv_note_group_remove_note) X(sv_note_is_detached) \
 X(sv_note_set_pitch) X(sv_note_set_onset) X(sv_note_set_duration) X(sv_note_set_lyrics) X(sv_note_set_phonemes) X(sv_session_end) X(sv_acoustics_sample_f0)
#ifdef SV_PROBE_MIXER
#define MIXER_APIS(X) X(sv_mixer_set_gain_db) X(sv_mixer_set_pan) X(sv_track_set_muted) X(sv_track_set_solo) X(sv_track_set_bounced)
#else
#define MIXER_APIS(X)
#endif
#ifdef SV_PROBE_NAMES
#define NAME_APIS(X) X(sv_track_set_name) X(sv_note_group_set_name)
#else
#define NAME_APIS(X)
#endif
#ifdef SV_PROBE_NOTES
#define NOTE_GROUP_APIS(X) X(sv_note_set_pitch_in_group) X(sv_note_set_onset_in_group) X(sv_note_set_duration_in_group) X(sv_note_set_lyrics_in_group) X(sv_note_set_phonemes_in_group)
#else
#define NOTE_GROUP_APIS(X)
#endif
#ifdef SV_PROBE_FX
#define FX_APIS(X) X(sv_project_new_undo_record) X(sv_session_commit_count) X(sv_mixer_set_fx_params) X(sv_mixer_set_fx_params_v2)
#else
#define FX_APIS(X)
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
#define ATTRIBUTE_APIS(X) X(sv_project_new_undo_record) X(sv_session_commit_count) X(sv_session_eval)
#else
#define ATTRIBUTE_APIS(X)
#endif
#ifdef SV_PROBE_PITCH_WRITES
#define PITCH_APIS(X) X(sv_project_new_undo_record)
#else
#define PITCH_APIS(X)
#endif
#ifdef SV_PROBE_PITCH_PENDING
#define PITCH_PENDING_APIS(X) X(sv_session_eval) X(sv_session_commit_count)
#else
#define PITCH_PENDING_APIS(X)
#endif
#ifdef SV_PROBE_AUTOMATION
#define AUTOMATION_APIS(X) X(sv_session_eval) X(sv_project_new_undo_record) X(sv_session_commit_count)
#else
#define AUTOMATION_APIS(X)
#endif
#ifdef SV_PROBE_SELECTION_READS
#define SELECTION_APIS(X) X(sv_editor_set_current_group) X(sv_editor_get_current_group)
#else
#define SELECTION_APIS(X)
#endif
#ifdef SV_PROBE_PLAYBACK
#define PLAYBACK_APIS(X) X(sv_get_playback_control) X(sv_playback_get_status) X(sv_playback_get_playhead) X(sv_playback_seek) X(sv_playback_play) X(sv_playback_pause) X(sv_session_commit_count)
#else
#define PLAYBACK_APIS(X)
#endif
#ifdef SV_PROBE_TIMEAXIS
#define TIMEAXIS_APIS(X) X(sv_project_get_time_axis) X(sv_timeaxis_get_tempo_count) X(sv_timeaxis_get_tempo) X(sv_timeaxis_get_meter_count) X(sv_timeaxis_get_meter) X(sv_timeaxis_add_tempo_mark) X(sv_timeaxis_remove_tempo_mark) X(sv_timeaxis_add_meter_mark) X(sv_timeaxis_remove_meter_mark) X(sv_session_commit_count)
#else
#define TIMEAXIS_APIS(X)
#endif
#define DECLARE(name) static __typeof__(&name) api_##name;
#ifdef SV_PROBE_INSTALLED_SINGERS
#define INSTALLED_APIS(X) X(sv_singers_get_installed_count) X(sv_singers_scan_installed)
#else
#define INSTALLED_APIS(X)
#endif
INSTALLED_APIS(DECLARE)
#ifdef SV_PROBE_INITIALIZATION
#define INITIALIZATION_APIS(X) X(sv_init) X(sv_is_ready)
#else
#define INITIALIZATION_APIS(X)
#endif
INITIALIZATION_APIS(DECLARE)
#ifdef SV_PROBE_MATH
#define MATH_APIS(X) X(sv_pitch_to_freq) X(sv_freq_to_pitch) X(sv_quarter_to_blick) X(sv_blick_to_quarter) X(sv_seconds_to_blick) X(sv_blick_to_seconds) X(sv_blick_round_div)
#else
#define MATH_APIS(X)
#endif
MATH_APIS(DECLARE)
APIS(DECLARE)
FX_APIS(DECLARE)
ATTRIBUTE_APIS(DECLARE)
PITCH_APIS(DECLARE)
PITCH_PENDING_APIS(DECLARE)
AUTOMATION_APIS(DECLARE)
SELECTION_APIS(DECLARE)
MIXER_APIS(DECLARE)
NAME_APIS(DECLARE)
NOTE_GROUP_APIS(DECLARE)
PLAYBACK_APIS(DECLARE)
TIMEAXIS_APIS(DECLARE)
#undef DECLARE
static bool load_api(void) {
    HMODULE adapter = GetModuleHandleW(L"dwmapi.dll");
    if (!adapter) return false;
#define RESOLVE(name) api_##name = (__typeof__(&name))(uintptr_t)GetProcAddress(adapter, #name); if (!api_##name) return false;
    APIS(RESOLVE)
    INSTALLED_APIS(RESOLVE)
    INITIALIZATION_APIS(RESOLVE)
    MATH_APIS(RESOLVE)
    FX_APIS(RESOLVE)
    ATTRIBUTE_APIS(RESOLVE)
    PITCH_APIS(RESOLVE)
    PITCH_PENDING_APIS(RESOLVE)
    AUTOMATION_APIS(RESOLVE)
    SELECTION_APIS(RESOLVE)
    MIXER_APIS(RESOLVE)
    NAME_APIS(RESOLVE)
    NOTE_GROUP_APIS(RESOLVE)
    PLAYBACK_APIS(RESOLVE)
    TIMEAXIS_APIS(RESOLVE)
#undef RESOLVE
    return true;
}
typedef struct {
    yyjson_mut_doc* doc;
    yyjson_mut_val* snapshot;
    sv_project_t* project;
    sv_track_t* argument;
    DWORD gui;
#ifdef SV_PROBE_CONSOLE_READ
    uintptr_t console_handle;
#endif
    bool valid, active, extended, voice_state, inventory, inventory_header_only, inventory_versions_only, registry_state, registry_session_presence_only, registry_headers_only, project_singers, local_database, playback_read, playback_observation, playback_transport, playback_init, group_scale, pitch_controls;
#ifdef SV_PROBE_BUSINESS_STATE
    bool business_state_read;
#endif
#ifdef SV_PROBE_RETAKES
    bool retakes_read;
#endif
#ifdef SV_PROBE_REF_RANGES
    bool ref_ranges_read;
#endif
#ifdef SV_PROBE_LIBRARY_READS
    bool library_read;
#endif
    sv_playback_t* playback;
    bool installed_singers;
    yyjson_val* singer_queries;
    yyjson_val* automation_query;
    bool automation_working_read;
#ifdef SV_PROBE_ATTRIBUTE_WRITE
    yyjson_val* attribute_query;
#endif
    int status;
} Capture;
static void text(yyjson_mut_doc* d, yyjson_mut_val* o, const char* key, const char* value) {
    if (value) yyjson_mut_obj_add_strcpy(d,o,key,value);
    else yyjson_mut_obj_add_null(d,o,key);
}
typedef struct { DWORD pid; unsigned count; wchar_t title[4096]; } TitleRead;
static BOOL CALLBACK title_window(HWND window,LPARAM parameter) {
    TitleRead* read=(TitleRead*)parameter;DWORD pid=0;wchar_t title[4096],class_name[128];
    GetWindowThreadProcessId(window,&pid);
    if(pid!=read->pid||!GetClassNameW(window,class_name,128)||wcsncmp(class_name,L"JUCE_",5))return TRUE;
    if(GetWindowTextW(window,title,4096)>0&&!wcsncmp(title,L"Synthesizer V Studio 2 Pro",25)) {
        read->count++;wcscpy(read->title,title);
    }
    return TRUE;
}
static bool read_host(uintptr_t address,void* output,size_t size) {
    SIZE_T got=0;return ReadProcessMemory(GetCurrentProcess(),(void*)address,output,size,&got)&&got==size;
}
static bool history_read(Capture* c,yyjson_mut_val* snapshot) {
    uintptr_t document=(uintptr_t)api_sv_session_document(),manager=0,array=0,transaction=0;
    int32_t count=0,cursor=0;uint64_t saved=0,current=0;
    if(!document||!read_host((uintptr_t)c->project+SV_PROJECT_FIELD_UNDO_MANAGER,&manager,sizeof(manager))||
       manager!=document+SV_DOC_FIELD_UNDO_STORAGE||
       !read_host(manager+SV_UNDO_FIELD_TRANSACTIONS,&array,sizeof(array))||
       !read_host(manager+SV_UNDO_FIELD_TRANSACTION_COUNT,&count,sizeof(count))||
       !read_host(manager+SV_UNDO_FIELD_CURSOR,&cursor,sizeof(cursor))||
       !read_host(document+SV_DOC_FIELD_SAVED_TRANSACTION_STAMP,&saved,sizeof(saved))||
       count<0||count>4096||cursor<0||cursor>count)return false;
    if(cursor>0) {
        if(!array||!read_host(array+(size_t)(cursor-1)*sizeof(uintptr_t),&transaction,sizeof(transaction)))return false;
        if(transaction&&!read_host(transaction+SV_UNDO_TRANSACTION_FIELD_STAMP,&current,sizeof(current)))return false;
    }
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* history=yyjson_mut_obj(d);
    yyjson_mut_obj_add_uint(d,history,"document",document);yyjson_mut_obj_add_uint(d,history,"manager",manager);
    yyjson_mut_obj_add_int(d,history,"count",count);yyjson_mut_obj_add_int(d,history,"cursor",cursor);
    yyjson_mut_obj_add_uint(d,history,"savedStamp",saved);yyjson_mut_obj_add_uint(d,history,"currentStamp",current);
    yyjson_mut_obj_add_bool(d,history,"stampMismatch",saved!=current);
#ifdef SV_PROBE_PLAYBACK
    if(c->playback_read){uint8_t boundary=0;
        if(!read_host(manager+SV_UNDO_FIELD_NEXT_TRANSACTION,&boundary,sizeof(boundary)))return false;
        yyjson_mut_obj_add_uint(d,history,"nextTransaction",boundary);}
#endif
    TitleRead title={.pid=GetCurrentProcessId()};EnumWindows(title_window,(LPARAM)&title);
    char utf8[16384];if(title.count!=1||!WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,title.title,-1,utf8,sizeof(utf8),NULL,NULL))return false;
    text(d,history,"windowTitle",utf8);yyjson_mut_obj_add_val(d,snapshot,"history",history);return true;
}
static bool mixer_read(Capture* c,sv_track_t* track,yyjson_mut_val* output) {
    sv_mixer_t* mixer=api_sv_track_get_mixer(track);sv_fx_params_v2_t fx={0};
    sv_error_t status=mixer?api_sv_mixer_get_fx_params_v2(mixer,&fx):SV_ERR_NOT_READY;
    if(!mixer||status!=SV_OK) {
#ifdef SV_PROBE_RETAKES
        yyjson_mut_val* failure=yyjson_mut_obj(c->doc);
        yyjson_mut_obj_add_uint(c->doc,failure,"receiver",(uintptr_t)mixer);
        yyjson_mut_obj_add_bool(c->doc,failure,"getterCalled",mixer!=NULL);
        yyjson_mut_obj_add_int(c->doc,failure,"status",status);
        yyjson_mut_obj_add_val(c->doc,output,"mixerReadFailure",failure);
#endif
        return false;
    }
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* m=yyjson_mut_obj(d),*values=yyjson_mut_arr(d);
    yyjson_mut_obj_add_real(d,m,"gainDecibel",api_sv_mixer_get_gain_db(mixer));
    yyjson_mut_obj_add_real(d,m,"pan",api_sv_mixer_get_pan(mixer));
    yyjson_mut_obj_add_bool(d,m,"mute",api_sv_track_is_muted(track));
    yyjson_mut_obj_add_bool(d,m,"solo",api_sv_track_is_solo(track));
    yyjson_mut_obj_add_bool(d,m,"bounced",api_sv_track_is_bounced(track));
    yyjson_mut_arr_add_bool(d,values,fx.room.enabled);
    yyjson_mut_arr_add_real(d,values,fx.room.positionX);yyjson_mut_arr_add_real(d,values,fx.room.positionY);
    yyjson_mut_arr_add_real(d,values,fx.room.size);yyjson_mut_arr_add_real(d,values,fx.room.reflectionGain);
    yyjson_mut_arr_add_bool(d,values,fx.postRoomEq.enabled);
    for(int i=0;i<SV_FX_EQ_FILTER_COUNT;i++) {
        yyjson_mut_arr_add_real(d,values,fx.postRoomEq.filters[i].freq);
        yyjson_mut_arr_add_real(d,values,fx.postRoomEq.filters[i].gain);yyjson_mut_arr_add_real(d,values,fx.postRoomEq.filters[i].q);
    }
    yyjson_mut_arr_add_real(d,values,fx.postRoomEq.lowShelf.freq);yyjson_mut_arr_add_real(d,values,fx.postRoomEq.lowShelf.gain);
    yyjson_mut_arr_add_bool(d,values,fx.compressor.enabled);yyjson_mut_arr_add_real(d,values,fx.compressor.attack);
    yyjson_mut_arr_add_real(d,values,fx.compressor.ratio);yyjson_mut_arr_add_real(d,values,fx.compressor.threshold);
    yyjson_mut_arr_add_bool(d,values,fx.reverb.enabled);yyjson_mut_arr_add_int(d,values,fx.reverb.type);
    yyjson_mut_arr_add_real(d,values,fx.reverb.preDelay);yyjson_mut_arr_add_real(d,values,fx.reverb.decay);
    yyjson_mut_arr_add_real(d,values,fx.reverb.dryWetRatio);
    yyjson_mut_obj_add_val(d,m,"fxValues",values);yyjson_mut_obj_add_val(d,output,"mixer",m);return true;
}
static bool database_read(Capture* c,sv_group_ref_t* ref,yyjson_mut_val* output) {
    sv_database_desc_t db={0};if(api_sv_group_ref_get_database(ref,&db)!=SV_OK)return false;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d);
    text(d,value,"name",db.name);text(d,value,"language",db.language);text(d,value,"phoneset",db.phoneset);
    text(d,value,"languageOverride",db.language_override);text(d,value,"phonesetOverride",db.phoneset_override);
    text(d,value,"backendType",db.backend);text(d,value,"version",db.version);
    yyjson_mut_obj_add_val(d,output,"database",value);return true;
}
static bool local_database_read(Capture* c,sv_group_ref_t* ref,yyjson_mut_val* output) {
    sv_database_desc_t desc={0};
    char* fields[]={desc.name,desc.language,desc.phoneset,desc.language_override,desc.phoneset_override,desc.backend,desc.version};
    const char* keys[]={"name","language","phoneset","languageOverride","phonesetOverride","backendType","version"};
    const size_t sizes[]={sizeof(desc.name),sizeof(desc.language),sizeof(desc.phoneset),sizeof(desc.language_override),
        sizeof(desc.phoneset_override),sizeof(desc.backend),sizeof(desc.version)};
    yyjson_mut_val* result=yyjson_mut_obj(c->doc);
    for(size_t i=0;i<SV_DB_FIELDS;i++) {
        uintptr_t ptr=0;if(!read_host((uintptr_t)ref+SV_REF_FIELD_DATABASE+i*sizeof(uintptr_t),&ptr,sizeof(ptr))||!ptr)return false;
        size_t j=0;for(;j<sizes[i];j++)if(!read_host(ptr+j,&fields[i][j],1))return false;else if(!fields[i][j])break;
        if(j==sizes[i]||!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,fields[i],-1,NULL,0))return false;
        text(c->doc,result,keys[i],fields[i]);
    }
    yyjson_mut_obj_add_val(c->doc,output,"localDatabase",result);return true;
}
/* Canonical raw voice diagnostics, never call the unresolved C voice getter.
 * UTF-8 is copied while the typed parent Ref stays on the GUI callback.
 * Preserve float bits in JSON: NaN means unset, not zero or an effective value. */
static bool voice_state_read(Capture* c,sv_group_ref_t* ref,yyjson_mut_val* output) {
    static const size_t offsets[]={SV_REF_VOICE_LOUDNESS,SV_REF_VOICE_TENSION,
        SV_REF_VOICE_BREATHINESS,SV_REF_VOICE_GENDER,SV_REF_VOICE_TONE_SHIFT,
        SV_REF_VOICE_CONSONANT,SV_REF_VOICE_SPACING};
    uintptr_t base=(uintptr_t)ref,preset=0;uint8_t inherited=0;int32_t singers=0;
    if(!read_host(base+SV_REF_VOICE_INHERITED,&inherited,sizeof(inherited))||inherited>1||
       !read_host(base+SV_REF_VOICE_PRESET,&preset,sizeof(preset))||!preset||
       !read_host(base+SV_REF_VOICE_SINGERS,&singers,sizeof(singers)))return false;
    char utf8[4096];size_t length=0;
    for(;length<sizeof(utf8);length++)if(!read_host(preset+length,&utf8[length],1))return false;else if(!utf8[length])break;
    if(length==sizeof(utf8)||!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,utf8,-1,NULL,0))return false;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* voice=yyjson_mut_obj(d),*bits=yyjson_mut_arr(d);
    for(size_t i=0;i<sizeof(offsets)/sizeof(offsets[0]);i++) {
        uint32_t value=0;if(!read_host(base+offsets[i],&value,sizeof(value)))return false;
        yyjson_mut_arr_add_uint(d,bits,value);
    }
    yyjson_mut_obj_add_val(d,voice,"floatBits",bits);yyjson_mut_obj_add_int(d,voice,"singers",singers);
    yyjson_mut_obj_add_bool(d,voice,"inherited",inherited!=0);text(d,voice,"preset",utf8);
    yyjson_mut_obj_add_val(d,output,"voiceState",voice);return true;
}
static yyjson_mut_val* sdk_voice_value(yyjson_mut_doc* d,const sv_voice_info_t* value) {
    yyjson_mut_val* v=yyjson_mut_obj(d),*bits=yyjson_mut_arr(d);
    const float* fields[]={&value->loudnessDb,&value->tension,&value->breathiness,&value->gender,
        &value->toneShift,&value->consonantStrength,&value->stereoSpacing};
    for(size_t i=0;i<7;i++){uint32_t raw;memcpy(&raw,fields[i],4);yyjson_mut_arr_add_uint(d,bits,raw);}
    yyjson_mut_obj_add_val(d,v,"floatBits",bits);yyjson_mut_obj_add_int(d,v,"singers",value->numSingers);
    text(d,v,"preset",value->vocalMode);text(d,v,"vdbUri",value->vdbUri);return v;
}
static yyjson_mut_val* sdk_database_value(yyjson_mut_doc* d,const sv_database_desc_t* value) {
    yyjson_mut_val* v=yyjson_mut_obj(d);
    text(d,v,"name",value->name);text(d,v,"language",value->language);text(d,v,"phoneset",value->phoneset);
    text(d,v,"languageOverride",value->language_override);text(d,v,"phonesetOverride",value->phoneset_override);
    text(d,v,"backendType",value->backend);text(d,v,"version",value->version);return v;
}
static void hex_value(yyjson_mut_doc* d,yyjson_mut_val* v,const char* key,const void* raw,size_t size) {
    static const char digits[]="0123456789abcdef";char* hex=malloc(2*size+1);
    if(!hex)return;
    for(size_t i=0;i<size;i++){unsigned char b=((const unsigned char*)raw)[i];hex[2*i]=digits[b>>4];hex[2*i+1]=digits[b&15];}
    hex[2*size]=0;
    /* Inventory header keys may come from a stack buffer: own both strings. */
    yyjson_mut_obj_add(v,yyjson_mut_strcpy(d,key),yyjson_mut_strcpy(d,hex));free(hex);
}
/* Execute public read APIs on the native worker, outside the GUI snapshots.
 * Enable only after the corrected product build is deployed and identified. */
static bool sdk_voice_reads(yyjson_mut_doc* d,sv_project_t* project,yyjson_mut_val* root) {
    yyjson_mut_val* result=yyjson_mut_obj(d),*tracks=yyjson_mut_arr(d),*rejects=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,root,"sdkVoices",result);yyjson_mut_obj_add_uint(d,result,"worker",GetCurrentThreadId());
    yyjson_mut_obj_add_val(d,result,"tracks",tracks);yyjson_mut_obj_add_val(d,result,"rejections",rejects);
    int count=api_sv_project_get_track_count(project);if(count<1||count>128)return false;
    sv_track_t* first=NULL;sv_group_ref_t* main_ref=NULL;
    for(int i=0;i<count;i++) {
        sv_track_t* track=api_sv_project_get_track(project,i);if(!track)return false;
        if(i==0){first=track;main_ref=api_sv_track_get_group_ref(track,0);}
        yyjson_mut_val* t=yyjson_mut_obj(d),*refs=yyjson_mut_arr(d);yyjson_mut_arr_add_val(tracks,t);
        yyjson_mut_obj_add_int(d,t,"index",i);yyjson_mut_obj_add_val(d,t,"refs",refs);
        sv_voice_info_t voice;sv_database_desc_t db;
        sv_error_t vs=api_sv_track_get_voice(track,&voice),ds=api_sv_track_get_database(track,&db);
        yyjson_mut_obj_add_int(d,t,"voiceStatus",vs);yyjson_mut_obj_add_int(d,t,"databaseStatus",ds);
        if(vs!=SV_OK||ds!=SV_OK)return false;
        yyjson_mut_obj_add_val(d,t,"voice",sdk_voice_value(d,&voice));yyjson_mut_obj_add_val(d,t,"database",sdk_database_value(d,&db));
        int nr=api_sv_track_get_num_groups(track);if(nr<1||nr>1024)return false;
        for(int j=0;j<nr;j++) {
            sv_group_ref_t* ref=api_sv_track_get_group_ref(track,j);if(!ref)return false;
            yyjson_mut_val* r=yyjson_mut_obj(d);yyjson_mut_arr_add_val(refs,r);yyjson_mut_obj_add_int(d,r,"index",j);
            vs=api_sv_group_ref_get_voice(ref,&voice);ds=api_sv_group_ref_get_database(ref,&db);
            yyjson_mut_obj_add_int(d,r,"voiceStatus",vs);yyjson_mut_obj_add_int(d,r,"databaseStatus",ds);
            if(vs!=SV_OK||ds!=SV_OK)return false;
            yyjson_mut_obj_add_val(d,r,"voice",sdk_voice_value(d,&voice));yyjson_mut_obj_add_val(d,r,"database",sdk_database_value(d,&db));
        }
    }
    if(!first||!main_ref)return false;
    const char* names[]={"sv_group_ref_get_voice","sv_track_get_voice","sv_group_ref_get_database","sv_track_get_database"};
    for(int op=0;op<4;op++)for(int kind=0;kind<3;kind++) {
        bool track=(op&1)!=0;void* object=kind==0?NULL:kind==1?(track?(void*)main_ref:(void*)first):(track?(void*)first:(void*)main_ref);
        sv_voice_info_t voice;sv_database_desc_t db;memset(&voice,0xA5,sizeof(voice));memset(&db,0xA5,sizeof(db));
        const void* output=op<2?(const void*)&voice:(const void*)&db;size_t size=op<2?sizeof(voice):sizeof(db);
        yyjson_mut_val* r=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rejects,r);text(d,r,"api",names[op]);yyjson_mut_obj_add_int(d,r,"kind",kind);
        if(kind!=2){yyjson_mut_obj_add_uint(d,r,"outputBytes",size);hex_value(d,r,"beforeHex",output,size);}
        sv_error_t status=op==0?api_sv_group_ref_get_voice(object,kind==2?NULL:&voice):op==1?api_sv_track_get_voice(object,kind==2?NULL:&voice):
            op==2?api_sv_group_ref_get_database(object,kind==2?NULL:&db):api_sv_track_get_database(object,kind==2?NULL:&db);
        yyjson_mut_obj_add_int(d,r,"status",status);if(kind!=2)hex_value(d,r,"afterHex",output,size);
    }
    return true;
}
/* Read only initialized manager state. Never invoke the lazy accessor,
 * refresh, version initialization, license operations or unknown vtables. */
static bool inventory_string(yyjson_mut_doc* d,yyjson_mut_val* out,const char* key,uintptr_t base,size_t offset) {
    uintptr_t pointer=0;char utf8[4096];size_t length=0;
    if(!read_host(base+offset,&pointer,sizeof(pointer))||!pointer)return false;
    for(;length<sizeof(utf8);length++) {
        if(!read_host(pointer+length,&utf8[length],1))return false;
        if(!utf8[length])break;
    }
    if(length==sizeof(utf8)||!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,utf8,-1,NULL,0))return false;
    yyjson_mut_val* value=yyjson_mut_obj(d);
    yyjson_mut_obj_add_uint(d,value,"pointer",pointer);text(d,value,"value",utf8);
    hex_value(d,value,"bytesHex",utf8,length+1);yyjson_mut_obj_add_val(d,out,key,value);return true;
}
static bool inventory_version(yyjson_mut_doc* d,yyjson_mut_val* list,SvVoiceSharedPair pair,bool database_fields) {
    unsigned char raw[SV_DB_VERSION_COMMON_BYTES];uintptr_t table=0;SvVoiceVersionKey key;
    if(!pair.object||!pair.control||!read_host(pair.object,raw,sizeof(raw)))return false;
    memcpy(&table,raw,sizeof(table));memcpy(&key,raw+SV_DB_VERSION_FIELD_VERSION,sizeof(key));
    if(table!=SV_TAG_DB_VERSION_NATIVE&&table!=SV_TAG_DB_VERSION_LEGACY)return false;
    yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_arr_add_val(list,value);
    yyjson_mut_obj_add_uint(d,value,"object",pair.object);yyjson_mut_obj_add_uint(d,value,"control",pair.control);
    yyjson_mut_obj_add_uint(d,value,"vtable",table);hex_value(d,value,"rawHex",raw,sizeof(raw));
    yyjson_mut_obj_add_int(d,value,"major",key.major);yyjson_mut_obj_add_uint(d,value,"tag",(unsigned char)key.tag);
    yyjson_mut_obj_add_int(d,value,"minor",key.minor);
    unsigned init=raw[SV_DB_VERSION_FIELD_INITIALIZED],failed=raw[SV_DB_VERSION_FIELD_LOAD_FAILED];
    yyjson_mut_obj_add_uint(d,value,"initialized",init);yyjson_mut_obj_add_uint(d,value,"loadFailed",failed);
    yyjson_mut_obj_add_bool(d,value,"ready",init!=0&&failed==0);
    if(!inventory_string(d,value,"path",pair.object,SV_DB_VERSION_FIELD_PATH)||
       !inventory_string(d,value,"name",pair.object,SV_DB_VERSION_FIELD_NAME))return false;
#ifdef SV_PROBE_INSTALLED_SINGERS
    if(database_fields&&(!inventory_string(d,value,"language",pair.object,SV_DB_VERSION_PROBE_FIELD_LANGUAGE)||
       !inventory_string(d,value,"phoneset",pair.object,SV_DB_VERSION_PROBE_FIELD_PHONESET)))return false;
#else
    (void)database_fields;
#endif
    if(table==SV_TAG_DB_VERSION_NATIVE&&(!inventory_string(d,value,"dnniA",pair.object,SV_DB_VERSION_FIELD_DNNI_A)||
       !inventory_string(d,value,"dnniB",pair.object,SV_DB_VERSION_FIELD_DNNI_B)))return false;
    return init<=1&&failed<=1;
}
static bool inventory_entry(yyjson_mut_doc* d,yyjson_mut_val* list,SvVoiceSharedPair pair,bool database_fields) {
    unsigned char raw[SV_DB_ENTRY_ACCESS_BYTES];SvVoiceVersionVector versions;SvVoiceVersionKey preferred;
    if(!pair.object||!pair.control||!read_host(pair.object,raw,sizeof(raw)))return false;
    memcpy(&versions,raw+SV_DB_ENTRY_FIELD_VERSIONS,sizeof(versions));
    memcpy(&preferred,raw+SV_DB_ENTRY_FIELD_PREFERRED,sizeof(preferred));
    if(versions.begin>versions.end||versions.end>versions.capacity||
       (versions.end-versions.begin)%sizeof(SvVoiceSharedPair)||
       (versions.end-versions.begin)/sizeof(SvVoiceSharedPair)>128)return false;
    yyjson_mut_val* value=yyjson_mut_obj(d),*items=yyjson_mut_arr(d);yyjson_mut_arr_add_val(list,value);
    yyjson_mut_obj_add_uint(d,value,"object",pair.object);yyjson_mut_obj_add_uint(d,value,"control",pair.control);
    hex_value(d,value,"rawHex",raw,sizeof(raw));
    yyjson_mut_obj_add_int(d,value,"preferredMajor",preferred.major);
    yyjson_mut_obj_add_uint(d,value,"preferredTag",(unsigned char)preferred.tag);
    yyjson_mut_obj_add_int(d,value,"preferredMinor",preferred.minor);
    yyjson_mut_obj_add_uint(d,value,"fallback",raw[SV_DB_ENTRY_FIELD_FALLBACK]);
    yyjson_mut_obj_add_uint(d,value,"trialable",raw[SV_DB_ENTRY_FIELD_TRIALABLE]);
    yyjson_mut_obj_add_uint(d,value,"downloadAvailable",raw[SV_DB_ENTRY_FIELD_DOWNLOAD]);
    if(!inventory_string(d,value,"name",pair.object,SV_DB_ENTRY_FIELD_NAME)||
       !inventory_string(d,value,"vendor",pair.object,SV_DB_ENTRY_FIELD_VENDOR)||
       !inventory_string(d,value,"key",pair.object,SV_DB_ENTRY_FIELD_KEY)||
       !inventory_string(d,value,"productId",pair.object,SV_DB_ENTRY_FIELD_PRODUCT_ID)||
       !inventory_string(d,value,"path",pair.object,SV_DB_ENTRY_FIELD_PATH))return false;
    yyjson_mut_obj_add_val(d,value,"versions",items);
    for(uintptr_t cursor=versions.begin;cursor<versions.end;cursor+=sizeof(SvVoiceSharedPair)) {
        SvVoiceSharedPair version;
        if(!read_host(cursor,&version,sizeof(version))||!inventory_version(d,items,version,database_fields))return false;
    }
    SvVoiceVersionVector after;
    return read_host(pair.object+SV_DB_ENTRY_FIELD_VERSIONS,&after,sizeof(after))&&
           !memcmp(&versions,&after,sizeof(versions));
}
static bool inventory_records(yyjson_mut_doc* d,yyjson_mut_val* out,const char* key,uintptr_t app,size_t offset) {
    SvVoiceArrayHeader header,after;
    if(!read_host(app+offset,&header,sizeof(header))||header.count<0||header.capacity<header.count||
       header.count>1024||(header.count&&!header.data))return false;
    yyjson_mut_val* records=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,out,key,records);
    char header_key[64];snprintf(header_key,sizeof(header_key),"%sHeaderHex",key);
    hex_value(d,out,header_key,&header,sizeof(header));
    for(int i=0;i<header.count;i++) {
        uintptr_t record=header.data+(size_t)i*SV_PRODUCT_RECORD_BYTES;
        unsigned char raw[SV_PRODUCT_FIELD_TRIAL_EXPIRED+1];int32_t state;
        if(!read_host(record,raw,sizeof(raw)))return false;
        memcpy(&state,raw+SV_PRODUCT_FIELD_STATE,sizeof(state));
        yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_arr_add_val(records,value);
        yyjson_mut_obj_add_uint(d,value,"object",record);hex_value(d,value,"rawHex",raw,sizeof(raw));
        /* Historical raw key; this is license_type, not an activation enum. */
        yyjson_mut_obj_add_int(d,value,"state",state);yyjson_mut_obj_add_uint(d,value,"trialExpired",raw[SV_PRODUCT_FIELD_TRIAL_EXPIRED]);
        const char* fields[]={"path","productId","name","vendor","kind","version"};
        for(size_t j=0;j<sizeof(fields)/sizeof(fields[0]);j++)
            if(!inventory_string(d,value,fields[j],record,j*sizeof(uintptr_t)))return false;
    }
    return read_host(app+offset,&after,sizeof(after))&&!memcmp(&header,&after,sizeof(header));
}
static bool project_singers_read(Capture* c,yyjson_mut_val* snapshot,const char* key) {
    __typeof__(&sv_singers_get_project_count) get_count=api_sv_singers_get_project_count;
    __typeof__(&sv_singers_scan_project) scan=api_sv_singers_scan_project;
#ifdef SV_PROBE_INSTALLED_SINGERS
    if(c->installed_singers){get_count=api_sv_singers_get_installed_count;scan=api_sv_singers_scan_installed;}
#endif
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* result=yyjson_mut_obj(d),*scans=yyjson_mut_arr(d),*queries=yyjson_mut_arr(d),*refs=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,snapshot,key,result);
    yyjson_mut_obj_add_int(d,result,"count",get_count());
    yyjson_mut_obj_add_val(d,result,"scans",scans);yyjson_mut_obj_add_val(d,result,"queries",queries);yyjson_mut_obj_add_val(d,result,"refs",refs);
    sv_singer_info_t canary;memset(&canary,0xA5,sizeof(canary));
    yyjson_mut_obj_add_int(d,result,"nullStatus",scan(NULL,1));
    yyjson_mut_obj_add_int(d,result,"zeroStatus",scan(&canary,0));
    yyjson_mut_obj_add_int(d,result,"negativeStatus",scan(&canary,-1));
    hex_value(d,result,"invalidBufferHex",&canary,sizeof(canary));
    const int capacities[]={1,8,16,64};
    for(size_t k=0;k<sizeof(capacities)/sizeof(capacities[0]);k++) {
        sv_singer_info_t singers[64];memset(singers,0xA5,sizeof(singers));
        int count=scan(singers,capacities[k]);
        if(count>capacities[k])return false;
        yyjson_mut_val* row=yyjson_mut_obj(d),*items=yyjson_mut_arr(d);yyjson_mut_arr_add_val(scans,row);
        yyjson_mut_obj_add_int(d,row,"capacity",capacities[k]);yyjson_mut_obj_add_int(d,row,"status",count);
        yyjson_mut_obj_add_val(d,row,"items",items);hex_value(d,row,"bufferHex",singers,(size_t)capacities[k]*sizeof(*singers));
        for(int i=0;i<count;i++) {
            const char* fields[]={singers[i].name,singers[i].vendor,singers[i].version,singers[i].language,singers[i].pitchRange,singers[i].vdbUri};
            const size_t sizes[]={sizeof(singers[i].name),sizeof(singers[i].vendor),sizeof(singers[i].version),sizeof(singers[i].language),sizeof(singers[i].pitchRange),sizeof(singers[i].vdbUri)};
            const char* keys[]={"name","vendor","version","language","pitchRange","vdbUri"};
            yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_arr_add_val(items,item);
            for(size_t j=0;j<6;j++){if(!memchr(fields[j],0,sizes[j]))return false;text(d,item,keys[j],fields[j]);}
        }
    }
    if(c->installed_singers)return true;
    if(!yyjson_is_arr(c->singer_queries)||yyjson_arr_size(c->singer_queries)>128)return false;
    size_t i,n;yyjson_val* query;
    yyjson_arr_foreach(c->singer_queries,i,n,query) {
        if(!yyjson_is_str(query)&&!yyjson_is_null(query))return false;
        yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(queries,row);
        const char* value=yyjson_get_str(query);text(d,row,"query",value);
        yyjson_mut_obj_add_bool(d,row,"valid",api_sv_is_voice_valid(value));
    }
    int tracks=api_sv_project_get_track_count(c->project);
    for(int t=0;t<tracks;t++) {
        sv_track_t* track=api_sv_project_get_track(c->project,t);
        int groups=api_sv_track_get_num_groups(track);
        for(int r=0;r<groups;r++) {
            sv_database_desc_t db;memset(&db,0xA5,sizeof(db));
            int status=api_sv_group_ref_get_database(api_sv_track_get_group_ref(track,r),&db);
            yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(refs,row);
            yyjson_mut_obj_add_int(d,row,"track",t);yyjson_mut_obj_add_int(d,row,"ref",r);yyjson_mut_obj_add_int(d,row,"status",status);
            hex_value(d,row,"rawHex",&db,sizeof(db));
            if(status==SV_OK){text(d,row,"name",db.name);text(d,row,"language",db.language);text(d,row,"version",db.version);}
        }
    }
    return true;
}
static bool inventory_registry_state(yyjson_mut_doc* d,yyjson_mut_val* out,uintptr_t app) {
    int32_t phase;unsigned char gate;
    if(!read_host(app+SV_APP_FIELD_REGISTRY_PHASE,&phase,sizeof(phase))||
       !read_host(app+SV_APP_FIELD_TIMER_GATE,&gate,sizeof(gate))||gate>1)return false;
    yyjson_mut_val* state=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,out,"registryState",state);
    yyjson_mut_obj_add_int(d,state,"phase",phase);hex_value(d,state,"phaseHex",&phase,sizeof(phase));
    yyjson_mut_obj_add_bool(d,state,"timerGate",gate!=0);hex_value(d,state,"timerGateHex",&gate,sizeof(gate));
    return true;
}
static bool inventory_session_presence(yyjson_mut_doc* d,yyjson_mut_val* out,uintptr_t app) {
    uintptr_t value=0;unsigned char first=0;
    if(!read_host(app+SV_APP_FIELD_SESSION_CREDENTIAL,&value,sizeof(value))||!value||
       !read_host(value,&first,sizeof(first)))return false;
    yyjson_mut_obj_add_bool(d,out,"hasSessionCredential",first!=0);
    return inventory_registry_state(d,out,app);
}
static bool inventory_read(Capture* c,yyjson_mut_val* snapshot) {
    uintptr_t manager=0,table=0,app=0,init=0,enter=0,leave=0;SvVoiceArrayHeader header,after;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* result=yyjson_mut_obj(d),*entries=yyjson_mut_arr(d);
    yyjson_mut_obj_add_val(d,snapshot,"voiceInventory",result);
    if(c->registry_headers_only) {
        SvVoiceArrayHeader headers[2],readbacks[2];
        const size_t offsets[]={SV_APP_FIELD_PRODUCTS,SV_APP_FIELD_CATALOGUE};
        const char* keys[]={"productsHeader","catalogueHeader"};
        uintptr_t registry_after=0,table_after=0;
        if(!read_host(SV_VA_APPLICATION,&app,sizeof(app))||!app||
           !read_host(app,&table,sizeof(table))||table!=SV_TAG_PRODUCT_REGISTRY)return false;
        yyjson_mut_obj_add_bool(d,result,"registryHeadersOnly",true);
        yyjson_mut_obj_add_uint(d,result,"registry",app);
        yyjson_mut_obj_add_uint(d,result,"registryVtable",table);
        for(size_t i=0;i<2;i++) {
            if(!read_host(app+offsets[i],&headers[i],sizeof(headers[i]))||
               headers[i].capacity<0||headers[i].count<0||headers[i].count>headers[i].capacity||
               (!headers[i].data&&(headers[i].capacity||headers[i].count)))return false;
        }
        for(size_t i=0;i<2;i++) {
            if(!read_host(app+offsets[i],&readbacks[i],sizeof(readbacks[i]))||
               memcmp(&headers[i],&readbacks[i],sizeof(headers[i])))return false;
            yyjson_mut_val* item=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,result,keys[i],item);
            hex_value(d,item,"rawHex",&headers[i],sizeof(headers[i]));
            hex_value(d,item,"readbackHex",&readbacks[i],sizeof(readbacks[i]));
            yyjson_mut_obj_add_uint(d,item,"data",headers[i].data);
            yyjson_mut_obj_add_int(d,item,"capacity",headers[i].capacity);
            yyjson_mut_obj_add_int(d,item,"count",headers[i].count);
        }
        if(!read_host(SV_VA_APPLICATION,&registry_after,sizeof(registry_after))||registry_after!=app||
           !read_host(app,&table_after,sizeof(table_after))||table_after!=table)return false;
        yyjson_mut_obj_add_uint(d,result,"registryReadback",registry_after);
        yyjson_mut_obj_add_uint(d,result,"registryVtableReadback",table_after);
        yyjson_mut_obj_add_bool(d,result,"stable",true);
        return true;
    }
    if(c->registry_session_presence_only) {
        return read_host(SV_VA_APPLICATION,&app,sizeof(app))&&app&&
               read_host(app,&table,sizeof(table))&&table==SV_TAG_PRODUCT_REGISTRY&&
               inventory_session_presence(d,result,app);
    }
    if(!read_host(SV_VA_VOICE_DB_MANAGER_SLOT,&manager,sizeof(manager))||!manager||
       !read_host(manager,&table,sizeof(table))||table!=SV_TAG_VOICE_DB_MANAGER||
       !read_host(SV_VA_DB_LOCK_INIT_SLOT,&init,sizeof(init))||
       !read_host(SV_VA_DB_LOCK_ENTER_SLOT,&enter,sizeof(enter))||
       !read_host(SV_VA_DB_LOCK_LEAVE_SLOT,&leave,sizeof(leave)))return false;
    HMODULE kernel=GetModuleHandleW(L"kernel32.dll");
    yyjson_mut_obj_add_uint(d,result,"importInitialize",init);
    yyjson_mut_obj_add_uint(d,result,"importEnter",enter);yyjson_mut_obj_add_uint(d,result,"importLeave",leave);
    yyjson_mut_obj_add_uint(d,result,"expectedInitialize",kernel?(uintptr_t)GetProcAddress(kernel,"InitializeCriticalSection"):0);
    yyjson_mut_obj_add_uint(d,result,"expectedEnter",kernel?(uintptr_t)GetProcAddress(kernel,"EnterCriticalSection"):0);
    yyjson_mut_obj_add_uint(d,result,"expectedLeave",kernel?(uintptr_t)GetProcAddress(kernel,"LeaveCriticalSection"):0);
    bool lock_api=kernel&&init==(uintptr_t)GetProcAddress(kernel,"InitializeCriticalSection")&&
        enter==(uintptr_t)GetProcAddress(kernel,"EnterCriticalSection")&&leave==(uintptr_t)GetProcAddress(kernel,"LeaveCriticalSection");
    yyjson_mut_obj_add_bool(d,result,"lockApiMatches",lock_api);
    yyjson_mut_obj_add_uint(d,result,"manager",manager);yyjson_mut_obj_add_uint(d,result,"vtable",table);
    if(!lock_api||!sv_memory_readable((void*)(manager+SV_DB_MANAGER_FIELD_LOCK),sizeof(CRITICAL_SECTION)))return false;
    LPCRITICAL_SECTION lock=(LPCRITICAL_SECTION)(manager+SV_DB_MANAGER_FIELD_LOCK);
    bool acquired=TryEnterCriticalSection(lock)!=0,valid=false;
    yyjson_mut_obj_add_bool(d,result,"lockAcquired",acquired);
    if(!acquired)return false;
    if(!read_host(manager+SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header))||header.count<0||
       header.capacity<header.count||header.count>512||(header.count&&!header.data))goto done;
    hex_value(d,result,"arrayHeaderHex",&header,sizeof(header));
    yyjson_mut_obj_add_int(d,result,"count",header.count);
    yyjson_mut_obj_add_bool(d,result,"headerOnly",c->inventory_header_only);
    yyjson_mut_obj_add_val(d,result,"entries",entries);
    for(int i=0;(!c->inventory_header_only||c->inventory_versions_only)&&i<header.count;i++) {
        SvVoiceSharedPair pair;
        if(!read_host(header.data+(size_t)i*sizeof(pair),&pair,sizeof(pair))||!inventory_entry(d,entries,pair,c->inventory_versions_only))goto done;
    }
    valid=read_host(manager+SV_DB_MANAGER_FIELD_ENTRIES,&after,sizeof(after))&&!memcmp(&header,&after,sizeof(header));
done:
    LeaveCriticalSection(lock);yyjson_mut_obj_add_bool(d,result,"lockReleased",true);
    if(c->inventory_versions_only){yyjson_mut_obj_add_bool(d,result,"versionsOnly",true);return valid;}
    if(c->inventory_header_only)return valid;
    if(!valid||!read_host(SV_VA_APPLICATION,&app,sizeof(app))||!app||
       !read_host(app,&table,sizeof(table))||table!=SV_TAG_PRODUCT_REGISTRY)return false;
    yyjson_mut_obj_add_uint(d,result,"application",app);
    yyjson_mut_obj_add_uint(d,result,"applicationVtable",table);
    if(c->registry_state&&!inventory_registry_state(d,result,app))return false;
    /* Resolve the same OS folder in this host's user context, without invoking
     * native A8E0A0/A8DCF0, which can create directories. */
    HMODULE shell=GetModuleHandleW(L"shell32.dll");uintptr_t folder_import=0;
    __typeof__(&SHGetSpecialFolderPathW) folder=shell?(__typeof__(&SHGetSpecialFolderPathW))(uintptr_t)GetProcAddress(shell,"SHGetSpecialFolderPathW"):NULL;
    wchar_t wide[MAX_PATH];char utf8[4*MAX_PATH];
    if(!folder||!read_host(SV_VA_DB_ROAMING_FOLDER_SLOT,&folder_import,sizeof(folder_import))||folder_import!=(uintptr_t)folder||
       !folder(NULL,wide,CSIDL_APPDATA,FALSE)||!WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,wide,-1,utf8,sizeof(utf8),NULL,NULL))return false;
    text(d,result,"roamingAppData",utf8);hex_value(d,result,"roamingAppDataWideHex",wide,(wcslen(wide)+1)*sizeof(wchar_t));
    yyjson_mut_obj_add_uint(d,result,"folderImport",folder_import);yyjson_mut_obj_add_uint(d,result,"folderExpected",(uintptr_t)folder);
    return inventory_records(d,result,"products",app,SV_APP_FIELD_PRODUCTS)&&
           inventory_records(d,result,"catalogue",app,SV_APP_FIELD_CATALOGUE);
}
#ifdef SV_PROBE_CATALOGUE
#include "probe_catalogue.h"
#endif
#ifdef SV_PROBE_AUTOMATION
typedef struct { sv_project_t* project; yyjson_val* query; SvThunkVar owned; sv_automation_t* curve; int status; } CurveHandle;
static void curve_open_main(void* parameter) {
    CurveHandle* c=parameter; c->status=SV_ERR_NOT_READY;
    yyjson_val* ti=yyjson_obj_get(c->query,"track"),*ri=yyjson_obj_get(c->query,"ref");
    const char* type=yyjson_get_str(yyjson_obj_get(c->query,"type"));
    if(!yyjson_is_int(ti)||!yyjson_is_int(ri)||!type||strlen(type)>127)return;
    int64_t t=yyjson_get_sint(ti),r=yyjson_get_sint(ri);
    if(t<0||t>=api_sv_project_get_track_count(c->project)||r<0||r>INT_MAX)return;
    sv_track_t* track=api_sv_project_get_track(c->project,(int)t);
    if(!track||r>=api_sv_track_get_num_groups(track))return;
    sv_group_ref_t* ref=api_sv_track_get_group_ref(track,(int)r);
    sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;
    if(!group)return;
    bool created=api_sv_session_env()==NULL;
    if(created) {
        c->status=api_sv_session_begin();if(c->status!=SV_OK)return;
        c->status=api_sv_session_wire();
    } else c->status=SV_OK;
    g_sessionEnv=api_sv_session_env();
    if(c->status==SV_OK) {
        const SvThunkTableEntry* entry=NULL;
        for(int i=0;i<sv_thunk_table_count;i++)if(!strcmp(sv_thunk_tables[i].name,"NoteGroup.getParameter")){entry=&sv_thunk_tables[i];break;}
        SvThunkVar self={0},argument={SV_THUNK_TAG_STRING,(uintptr_t)type};
        c->status=entry?sv_thunk_wrap_object(&self,group):SV_ERR_UNSUPPORTED;
        if(c->status==SV_OK)c->status=sv_thunk_invoke((void*)entry->table,&self,&argument,1,&c->owned);
        if(c->status==SV_OK) {
            c->curve=c->owned.tag==SV_THUNK_TAG_OBJECT?sv_thunk_probe_wrapper((void*)c->owned.value):NULL;
            if(!c->curve)c->status=SV_ERR_INTERNAL;
        }
    }
    if(created) {int finish=api_sv_session_finish();if(c->status==SV_OK)c->status=finish;}
}
static void curve_close_main(void* parameter) {
    CurveHandle* c=parameter;int cleanup=sv_thunk_native_release(&c->owned);
    if(c->status==SV_OK)c->status=cleanup;
}
#include "probe_automation_ranges.h"
#include "probe_automation_interpolation.h"
#ifdef SV_PROBE_AUTOMATION_CLONE
static bool curve_clone_snapshot(Capture* c,sv_automation_t* source,yyjson_mut_val* parent);
#endif
static bool curve_snapshot(Capture* c,yyjson_mut_val* snapshot) {
    CurveHandle curve={.project=c->project,.query=c->automation_query};curve_open_main(&curve);
    bool valid=curve.status==SV_OK;
    yyjson_mut_val* result=yyjson_mut_obj(c->doc),*points=yyjson_mut_arr(c->doc);
    yyjson_mut_obj_add_val(c->doc,snapshot,"automation",result);
    if(valid) {
        const char* expected=yyjson_get_str(yyjson_obj_get(c->automation_query,"type"));
        const char* actual=api_sv_automation_get_type(curve.curve);
        valid=actual&&expected&&!strcmp(actual,expected);text(c->doc,result,"type",actual);
        yyjson_mut_obj_add_uint(c->doc,result,"raw",(uintptr_t)curve.curve);
        int count=api_sv_automation_get_points_count(curve.curve);
        valid=valid&&count>=0&&count<=100000;
        for(int i=0;valid&&i<count;i++) {
            sv_auto_point_t point;int status=api_sv_automation_get_point(curve.curve,i,&point);
            if(status!=SV_OK){valid=false;break;}
            yyjson_mut_val* pair=yyjson_mut_arr(c->doc);yyjson_mut_arr_add_sint(c->doc,pair,point.blick);
            yyjson_mut_arr_add_real(c->doc,pair,point.value);yyjson_mut_arr_add_val(points,pair);
        }
    }
    if(valid)valid=curve_ranges_snapshot(c,curve.curve,result);
    if(valid)valid=curve_evaluation_snapshot(c,curve.curve,result);
#ifdef SV_PROBE_AUTOMATION_CLONE
    if(valid)valid=curve_clone_snapshot(c,curve.curve,result);
#endif
    yyjson_mut_obj_add_val(c->doc,result,"points",points);curve_close_main(&curve);
    return valid&&curve.status==SV_OK;
}
static int automation_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    CurveHandle curve={.project=before->project,.query=before->automation_query};
    if(!api_sv_run_on_main_thread(curve_open_main,&curve))return SV_ERR_NOT_READY;
    int status=curve.status;
    yyjson_mut_val* result=yyjson_mut_obj(before->doc);yyjson_mut_obj_add_val(before->doc,root,"automationWrite",result);
    if(status==SV_OK) {
        const char* target=yyjson_get_str(yyjson_obj_get(curve.query,"target"));
        sv_automation_t* argument=target&&!strcmp(target,"null")?NULL:target&&!strcmp(target,"wrong")?(sv_automation_t*)before->project:curve.curve;
        const char* op=yyjson_get_str(yyjson_obj_get(curve.query,"operation"));
        if(op&&!strcmp(op,"add")) {
            int64_t blick=yyjson_get_sint(yyjson_obj_get(curve.query,"blick"));
            double value=yyjson_get_num(yyjson_obj_get(curve.query,"value"));
            const char* special=yyjson_get_str(yyjson_obj_get(curve.query,"special"));
            if(special) {uint64_t bits=!strcmp(special,"nan")?UINT64_C(0x7ff8000000000000):UINT64_C(0x7ff0000000000000);memcpy(&value,&bits,sizeof(value));}
            status=api_sv_automation_add_point(argument,blick,value);
            hex_value(before->doc,result,"callerValueHex",&value,sizeof(value));
        } else if(op&&!strcmp(op,"remove")) status=api_sv_automation_remove_point(argument,(int)yyjson_get_sint(yyjson_obj_get(curve.query,"index")));
        else status=SV_ERR_INVALID_ARG;
        yyjson_mut_obj_add_bool(before->doc,result,"activeAfterCall",api_sv_session_is_active());
    }
    if(!api_sv_run_on_main_thread(curve_close_main,&curve))return SV_ERR_NOT_READY;
    (void)request;
    return status==SV_OK?curve.status:status;
}
#include "probe_automation_transient.h"
#ifdef SV_PROBE_AUTOMATION_CLONE
#include "probe_automation_clone.h"
#endif
#ifdef SV_PROBE_SELECTION_READS
#include "probe_selection_reads.h"
#ifdef SV_PROBE_NOTE_SELECTION
#include "probe_note_selection_transient.h"
#ifdef SV_PROBE_NOTE_RESIZE
#include "probe_note_resize.h"
#include "probe_note_resize_write.h"
#endif
#endif
#endif
#endif
#ifdef SV_PROBE_NOTES
typedef struct { uintptr_t env,document; DWORD gui; bool active,valid; } NoteEnvironment;
static void note_environment_main(void* parameter) {
    NoteEnvironment* state=parameter;
    state->gui=GetCurrentThreadId();
    state->env=(uintptr_t)api_sv_session_env();
    state->active=api_sv_session_is_active();
    state->valid=!state->env||read_host(state->env+SV_ENV_FIELD_DOCUMENT,&state->document,sizeof(state->document));
}
static bool note_environment(Capture* before,yyjson_mut_val* result,const char* key,NoteEnvironment* state) {
    if(!api_sv_run_on_main_thread(note_environment_main,state)||!state->valid||state->gui!=before->gui)return false;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);
    yyjson_mut_obj_add_uint(d,value,"gui",state->gui);
    yyjson_mut_obj_add_uint(d,value,"env",state->env);
    yyjson_mut_obj_add_uint(d,value,"document",state->document);
    yyjson_mut_obj_add_bool(d,value,"active",state->active);
    yyjson_mut_obj_add_val(d,result,key,value);
    return true;
}
#endif
#if defined(SV_PROBE_NOTES) || defined(SV_PROBE_ATTRIBUTE_WRITE)
typedef struct { sv_project_t* project; yyjson_val* query; sv_note_group_t* group; sv_note_t* attached; } NoteTarget;
static void note_target_main(void* parameter) {
    NoteTarget* target=parameter;
    yyjson_val* ti=yyjson_obj_get(target->query,"track"),*ri=yyjson_obj_get(target->query,"ref");
    if(!yyjson_is_int(ti)||!yyjson_is_int(ri)||yyjson_get_sint(ti)<0||yyjson_get_sint(ti)>INT32_MAX||
       yyjson_get_sint(ri)<0||yyjson_get_sint(ri)>INT32_MAX)return;
    sv_track_t* track=api_sv_project_get_track(target->project,(int)yyjson_get_sint(ti));
    sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,(int)yyjson_get_sint(ri)):NULL;
    target->group=ref?api_sv_group_ref_get_target(ref):NULL;
    if(target->group)target->attached=api_sv_note_group_get_note(target->group,0);
}
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
#include "probe_attribute_state.h"
#endif
#if defined(SV_PROBE_NOTES) || defined(SV_PROBE_ATTRIBUTE_WRITE)
static void note_values(yyjson_mut_doc* d,yyjson_mut_val* output,sv_note_t* note) {
    yyjson_mut_obj_add_real(d,output,"pitch",api_sv_note_get_pitch(note));
    yyjson_mut_obj_add_sint(d,output,"onset",api_sv_note_get_onset(note));
    yyjson_mut_obj_add_sint(d,output,"duration",api_sv_note_get_duration(note));
    text(d,output,"lyrics",api_sv_note_get_lyrics(note));text(d,output,"phonemes",api_sv_note_get_phonemes(note));
    yyjson_mut_obj_add_int(d,output,"detune",api_sv_note_get_detune(note));
    text(d,output,"language",api_sv_note_get_language_override(note));
    yyjson_mut_obj_add_bool(d,output,"detached",api_sv_note_is_detached(note));
}
#endif
#ifdef SV_PROBE_NOTES
static int note_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"noteWrite");
    const char* operation=yyjson_get_str(yyjson_obj_get(query,"operation"));
    if(!operation)return SV_ERR_INVALID_ARG;
    NoteTarget target={.project=before->project,.query=query};
    if(!api_sv_run_on_main_thread(note_target_main,&target)||!target.group)return SV_ERR_NOT_READY;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* result=yyjson_mut_obj(d);
    yyjson_mut_obj_add_val(d,root,"noteWrite",result);
    const char* receiver=yyjson_get_str(yyjson_obj_get(query,"target"));
    const char* input=yyjson_get_str(yyjson_obj_get(query,"noteTarget"));
    bool cold=yyjson_get_bool(yyjson_obj_get(query,"coldFactory"));
    if(cold) {
        if(strcmp(operation,"discard")||input||receiver||yyjson_obj_get(query,"values")||
           yyjson_get_bool(yyjson_obj_get(request,"explicit")))return SV_ERR_INVALID_ARG;
        int reset=api_sv_session_end();
        yyjson_mut_obj_add_int(d,result,"coldResetStatus",reset);
        if(reset!=SV_OK)return reset;
        NoteEnvironment state={0};
        if(!note_environment(before,result,"coldBeforeFactory",&state)||state.env||state.active)return SV_ERR_NOT_READY;
    }
    sv_note_group_t* group=receiver&&!strcmp(receiver,"null")?NULL:
        receiver&&!strcmp(receiver,"wrong")?(sv_note_group_t*)before->project:target.group;
    sv_note_t* note=NULL;bool attempted_factory=false;int status=SV_OK,cleanup=SV_OK;
    if(!strcmp(operation,"add")||!strcmp(operation,"discard")) {
        if(input&&!strcmp(input,"null"))note=NULL;
        else if(input&&!strcmp(input,"wrong"))note=(sv_note_t*)before->project;
        else if(input&&!strcmp(input,"attached"))note=target.attached;
        else {
            attempted_factory=true;note=api_sv_note_create();
            if(!note)status=SV_ERR_INTERNAL;
            if(cold) {
                NoteEnvironment state={0};
                if(!note_environment(before,result,"coldAfterFactory",&state)||!state.env||!state.document||state.active)status=SV_ERR_INTERNAL;
            }
            if(status==SV_OK) {
                yyjson_mut_val* initial=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,result,"created",initial);
                note_values(d,initial,note);
                yyjson_val* values=yyjson_obj_get(query,"values");
                if(values) {
                    if(status==SV_OK)status=api_sv_note_set_pitch(note,yyjson_get_num(yyjson_obj_get(values,"pitch")));
                    if(status==SV_OK)status=api_sv_note_set_onset(note,yyjson_get_sint(yyjson_obj_get(values,"onset")));
                    if(status==SV_OK)status=api_sv_note_set_duration(note,yyjson_get_sint(yyjson_obj_get(values,"duration")));
                    if(status==SV_OK)status=api_sv_note_set_lyrics(note,yyjson_get_str(yyjson_obj_get(values,"lyrics")));
                    if(status==SV_OK)status=api_sv_note_set_phonemes(note,yyjson_get_str(yyjson_obj_get(values,"phonemes")));
                }
                if(status==SV_OK) {
                    yyjson_mut_val* configured=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,result,"configured",configured);
                    note_values(d,configured,note);
                }
            }
        }
        yyjson_mut_obj_add_int(d,result,"configurationStatus",status);
        if(status==SV_OK&&!strcmp(operation,"add"))status=api_sv_note_group_add_note(group,note);
    } else if(!strcmp(operation,"remove")) {
        yyjson_val* index=yyjson_obj_get(query,"index");
        if(!yyjson_is_int(index)||yyjson_get_sint(index)<INT32_MIN||yyjson_get_sint(index)>INT32_MAX)status=SV_ERR_INVALID_ARG;
        else status=api_sv_note_group_remove_note(group,(int)yyjson_get_sint(index));
    } else if(!strcmp(operation,"set")) {
        yyjson_val* index=yyjson_obj_get(query,"index"),*value=yyjson_obj_get(query,"value");
        const char* field=yyjson_get_str(yyjson_obj_get(query,"field"));
        bool in_group=yyjson_get_bool(yyjson_obj_get(query,"inGroup"));
        if(!field||!yyjson_is_int(index)||yyjson_get_sint(index)<0||yyjson_get_sint(index)>INT32_MAX)return SV_ERR_INVALID_ARG;
        int i=(int)yyjson_get_sint(index);
        if(i>=api_sv_note_group_get_num_notes(target.group))return SV_ERR_OUT_OF_RANGE;
        note=api_sv_note_group_get_note(target.group,i);
        if(!note)return SV_ERR_NOT_READY;
        if(!strcmp(field,"pitch")) {
            if(!yyjson_is_num(value))return SV_ERR_INVALID_ARG;
            status=in_group?api_sv_note_set_pitch_in_group(note,group,yyjson_get_num(value)):api_sv_note_set_pitch(note,yyjson_get_num(value));
        } else if(!strcmp(field,"onset")||!strcmp(field,"duration")) {
            if(!yyjson_is_int(value))return SV_ERR_INVALID_ARG;
            bool onset=!strcmp(field,"onset");int64_t scalar=yyjson_get_sint(value);
            status=onset?(in_group?api_sv_note_set_onset_in_group(note,group,scalar):api_sv_note_set_onset(note,scalar)):
                         (in_group?api_sv_note_set_duration_in_group(note,group,scalar):api_sv_note_set_duration(note,scalar));
        } else if(!strcmp(field,"lyrics")||!strcmp(field,"phonemes")) {
            if(!yyjson_is_str(value)&&!yyjson_is_null(value))return SV_ERR_INVALID_ARG;
            bool lyrics=!strcmp(field,"lyrics");const char* string=yyjson_get_str(value);
            status=lyrics?(in_group?api_sv_note_set_lyrics_in_group(note,group,string):api_sv_note_set_lyrics(note,string)):
                          (in_group?api_sv_note_set_phonemes_in_group(note,group,string):api_sv_note_set_phonemes(note,string));
        } else return SV_ERR_INVALID_ARG;
    } else return SV_ERR_INVALID_ARG;
    yyjson_mut_obj_add_bool(d,result,"activeAfterCall",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,result,"callStatus",status);
    // A detached factory result from a refusal/discard must not outlive the
    // request. This is a dedicated probe-owned session; record call state
    // before ending it, so cleanup cannot masquerade as caller retention.
    if(attempted_factory&&(status!=SV_OK||!strcmp(operation,"discard")))cleanup=api_sv_session_end();
    if(cold&&cleanup==SV_OK) {
        NoteEnvironment state={0};
        if(!note_environment(before,result,"coldAfterDiscard",&state)||state.env||state.active)cleanup=SV_ERR_INTERNAL;
    }
    yyjson_mut_obj_add_int(d,result,"ownerCleanupStatus",cleanup);
    return status==SV_OK?cleanup:status;
}
#endif
#ifdef SV_PROBE_PLAYBACK
static uint64_t double_bits(double value){uint64_t raw;memcpy(&raw,&value,sizeof(raw));return raw;}
/* STATIC-derived control dependencies; GUI ReadProcessMemory only. This
 * diagnostic never starts/stops audio or invokes root/wrapper/stream methods. */
static bool playback_transport_read(Capture* c,yyjson_mut_val* parent) {
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d),*chain=yyjson_mut_arr(d);
    uintptr_t object=(uintptr_t)c->playback,document=(uintptr_t)api_sv_session_document();
    int32_t block=0,rate=0,channels=0,selector=0;uint8_t loop=0,pause=0;
    int64_t loop_start=0;uintptr_t wrapper=0;
    yyjson_mut_obj_add_val(d,parent,"playbackTransport",value);
    if(!read_host(object+SV_PLAYBACK_FIELD_LOOP_ENABLED,&loop,sizeof(loop))||
       !read_host(object+SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR,&pause,sizeof(pause))||
       !read_host(object+SV_PLAYBACK_FIELD_LOOP_START,&loop_start,sizeof(loop_start))||
       !read_host(object+SV_PLAYBACK_FIELD_AUDIO_WRAPPER,&wrapper,sizeof(wrapper))||
       !read_host(object+SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE,&block,sizeof(block))||
       !read_host(object+SV_PLAYBACK_FIELD_OUTPUT_RATE,&rate,sizeof(rate))||
       !read_host(object+SV_PLAYBACK_FIELD_OUTPUT_CHANNELS,&channels,sizeof(channels))||
       !read_host(document+SV_DOC_FIELD_AUDIO_LAYOUT,&selector,sizeof(selector)))return false;
    yyjson_mut_obj_add_uint(d,value,"loop",loop);yyjson_mut_obj_add_uint(d,value,"pauseBehavior",pause);
    yyjson_mut_obj_add_sint(d,value,"loopStart",loop_start);yyjson_mut_obj_add_uint(d,value,"wrapper",wrapper);
    yyjson_mut_obj_add_int(d,value,"outputBlock",block);yyjson_mut_obj_add_int(d,value,"outputRate",rate);
    yyjson_mut_obj_add_int(d,value,"outputChannels",channels);yyjson_mut_obj_add_int(d,value,"layoutSelector",selector);
    yyjson_mut_obj_add_val(d,value,"rootChain",chain);
    uintptr_t current=object,seen[32];size_t count=0;
    for(;;) {
        if(count>=sizeof(seen)/sizeof(seen[0]))return false;
        for(size_t i=0;i<count;i++)if(seen[i]==current)return false;
        seen[count++]=current;yyjson_mut_arr_add_uint(d,chain,current);
        uintptr_t next=0;
        if(!read_host(current+SV_NESTED_FIELD_INDEX_PROVIDER,&next,sizeof(next)))return false;
        if(!next)break;
        current=next;
    }
    yyjson_mut_obj_add_uint(d,value,"root",current);yyjson_mut_obj_add_uint(d,value,"document",document);
    if(wrapper) {
        uintptr_t table=0,source=0,init=0;uint64_t ratio=0;int32_t channels=0;
        if(!read_host(wrapper,&table,sizeof(table))||
           !read_host(wrapper+SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE,&source,sizeof(source))||
           !read_host(table+SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT*sizeof(uintptr_t),&init,sizeof(init))||
           !read_host(wrapper+SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO,&ratio,sizeof(ratio))||
           !read_host(wrapper+SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS,&channels,sizeof(channels)))return false;
        yyjson_mut_obj_add_uint(d,value,"wrapperVtable",table);yyjson_mut_obj_add_uint(d,value,"wrapperSource",source);
        yyjson_mut_obj_add_uint(d,value,"wrapperInit",init);
        yyjson_mut_obj_add_uint(d,value,"wrapperRatioBits",ratio);yyjson_mut_obj_add_int(d,value,"wrapperChannels",channels);
    }
    uintptr_t stream=0,table=0;
    if(!read_host(object+SV_PLAYBACK_FIELD_STREAM,&stream,sizeof(stream)))return false;
    if(stream) {
        if(!read_host(stream,&table,sizeof(table)))return false;
        const size_t slots[]={SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL,SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL,SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL};
        yyjson_mut_val* methods=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,value,"streamMethods",methods);
        for(size_t i=0;i<sizeof(slots)/sizeof(slots[0]);i++) {
            uintptr_t method=0;if(!read_host(table+slots[i]*sizeof(uintptr_t),&method,sizeof(method)))return false;
            yyjson_mut_arr_add_uint(d,methods,method);
        }
    }
    if(c->playback_init) {
        yyjson_mut_val* init=yyjson_mut_obj(d),*embedded=yyjson_mut_arr(d);
        yyjson_mut_obj_add_val(d,value,"init",init);yyjson_mut_obj_add_val(d,init,"embedded",embedded);
        uintptr_t sample=0,sample_table=0,sample_init=0,sample_source=0,stream_init=0,context=0,context_source=0;
        int32_t track_count=0;
        if(!stream||!read_host((uintptr_t)c->project+SV_PROJECT_FIELD_TRACK_COUNT,&track_count,sizeof(track_count))||
           !read_host(object+SV_PLAYBACK_FIELD_SAMPLE_INTERFACE,&sample,sizeof(sample))||
           !read_host(sample,&sample_table,sizeof(sample_table))||
           !read_host(sample+SV_PLAYBACK_SAMPLE_FIELD_SOURCE,&sample_source,sizeof(sample_source))||
           !read_host(sample_table+SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT*sizeof(uintptr_t),&sample_init,sizeof(sample_init))||
           !read_host(table+SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT*sizeof(uintptr_t),&stream_init,sizeof(stream_init))||
           !read_host(stream+SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT,&context,sizeof(context))||
           !read_host(context+SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE,&context_source,sizeof(context_source)))return false;
        yyjson_mut_obj_add_int(d,init,"projectTrackCount",track_count);hex_value(d,init,"projectTrackCountHex",&track_count,sizeof(track_count));
        yyjson_mut_obj_add_uint(d,init,"sample",sample);yyjson_mut_obj_add_uint(d,init,"sampleTable",sample_table);
        yyjson_mut_obj_add_uint(d,init,"sampleSource",sample_source);yyjson_mut_obj_add_uint(d,init,"sampleInit",sample_init);
        yyjson_mut_obj_add_uint(d,init,"stream",stream);yyjson_mut_obj_add_uint(d,init,"streamInit",stream_init);
        yyjson_mut_obj_add_uint(d,init,"context",context);yyjson_mut_obj_add_uint(d,init,"contextSource",context_source);
        uint64_t source_rate=0;
        if(!read_host(stream+SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET+SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE,&source_rate,sizeof(source_rate)))return false;
        yyjson_mut_obj_add_uint(d,init,"sourceInitRateBits",source_rate);
        yyjson_mut_obj_add_bool(d,init,"sampleSpanReadable",sv_memory_readable((void*)sample,SV_PLAYBACK_SAMPLE_FIELD_POSITION+sizeof(int64_t)));
        yyjson_mut_obj_add_bool(d,init,"streamSpanReadable",sv_memory_readable((void*)stream,SV_PLAYBACK_STREAM_SEEK_ACCESS_BYTES));
        yyjson_mut_obj_add_bool(d,init,"contextSpanReadable",sv_memory_readable((void*)context,SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE+sizeof(void*)));
        const size_t offsets[]={SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET,SV_PLAYBACK_STREAM_FIELD_POSITION_RESET};
        for(size_t i=0;i<sizeof(offsets)/sizeof(offsets[0]);i++) {
            uintptr_t receiver=stream+offsets[i],embedded_table=0,method=0;
            if(!read_host(receiver,&embedded_table,sizeof(embedded_table))||
               !read_host(embedded_table+SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT*sizeof(uintptr_t),&method,sizeof(method)))return false;
            yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(embedded,row);
            yyjson_mut_obj_add_uint(d,row,"offset",offsets[i]);yyjson_mut_obj_add_uint(d,row,"receiver",receiver);
            yyjson_mut_obj_add_uint(d,row,"table",embedded_table);yyjson_mut_obj_add_uint(d,row,"init",method);
        }
    }
    return true;
}
/* GUI-only diagnostics from byte-verified dispatch/COL/consumer evidence.
 * ReadProcessMemory only; no callbacks, registry edits or component methods. */
static bool playback_observation(Capture* c,yyjson_mut_val* parent) {
    typedef struct {uintptr_t begin,end,capacity;} ListenerVector;
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d),*lists=yyjson_mut_arr(d);
    uintptr_t document=(uintptr_t)api_sv_session_document(),project=0;
    int64_t blick=0;
    yyjson_mut_obj_add_val(d,parent,"playbackObservation",value);
    if(!document||!read_host(document+SV_DOC_FIELD_PROJECT,&project,sizeof(project))||
       project!=(uintptr_t)c->project||
       !read_host(document+SV_DOC_FIELD_LAST_SEEK_BLICK,&blick,sizeof(blick)))return false;
    yyjson_mut_obj_add_uint(d,value,"document",document);
    yyjson_mut_obj_add_uint(d,value,"project",project);
    yyjson_mut_obj_add_uint(d,value,"playback",(uintptr_t)c->playback);
    yyjson_mut_obj_add_sint(d,value,"lastSeekBlick",blick);
    yyjson_mut_obj_add_val(d,value,"lists",lists);
    const uintptr_t addresses[]={SV_VA_NOTIFY_LIST_EARLY,SV_VA_NOTIFY_LIST_NORMAL,SV_VA_NOTIFY_LIST_LATE};
    size_t main_count=0,ui_count=0;
    for(size_t n=0;n<sizeof(addresses)/sizeof(addresses[0]);n++) {
        ListenerVector before,after;
        if(!read_host(addresses[n],&before,sizeof(before))||before.end<before.begin||before.capacity<before.end||
           (before.end-before.begin)%sizeof(uintptr_t)||before.end-before.begin>128*sizeof(uintptr_t))return false;
        size_t count=(before.end-before.begin)/sizeof(uintptr_t);
        uintptr_t pointers[128];
        if(count&&!read_host(before.begin,pointers,count*sizeof(uintptr_t)))return false;
        yyjson_mut_val* list=yyjson_mut_obj(d),*rows=yyjson_mut_arr(d);
        yyjson_mut_arr_add_val(lists,list);yyjson_mut_obj_add_uint(d,list,"address",addresses[n]);
        yyjson_mut_obj_add_uint(d,list,"begin",before.begin);yyjson_mut_obj_add_uint(d,list,"end",before.end);
        yyjson_mut_obj_add_uint(d,list,"capacity",before.capacity);yyjson_mut_obj_add_val(d,list,"rows",rows);
        for(size_t i=0;i<count;i++) {
            uintptr_t receiver=pointers[i],table=0,callback=0,locator=0;
            if(!receiver||!read_host(receiver,&table,sizeof(table))||table<sizeof(uintptr_t)||
               !read_host(table+SV_NOTIFY_LISTENER_SLOT_CALLBACK*sizeof(uintptr_t),&callback,sizeof(callback))||
               !read_host(table-sizeof(uintptr_t),&locator,sizeof(locator)))return false;
            yyjson_mut_val* row=yyjson_mut_obj(d);yyjson_mut_arr_add_val(rows,row);
            yyjson_mut_obj_add_uint(d,row,"receiver",receiver);yyjson_mut_obj_add_uint(d,row,"vtable",table);
            yyjson_mut_obj_add_uint(d,row,"callback",callback);yyjson_mut_obj_add_uint(d,row,"locator",locator);
            if(table==SV_VA_NOTIFY_MAIN_LISTENER_TABLE||table==SV_VA_NOTIFY_UI_LISTENER_TABLE) {
                SvHostRttiLocator col;
                if(!read_host(locator,&col,sizeof(col))||col.signature!=1||
                   SV_HOST_IMAGE_BASE+col.self_rva!=locator||receiver<col.offset)return false;
                yyjson_mut_obj_add_uint(d,row,"completeOffset",col.offset);
                yyjson_mut_obj_add_uint(d,row,"completeObject",receiver-col.offset);
                yyjson_mut_obj_add_uint(d,row,"typeDescriptor",SV_HOST_IMAGE_BASE+col.type_descriptor_rva);
                hex_value(d,row,"locatorHex",(unsigned char*)&col,sizeof(col));
                if(table==SV_VA_NOTIFY_MAIN_LISTENER_TABLE) {
                    if(callback!=SV_VA_NOTIFY_MAIN_CALLBACK||receiver-col.offset!=document)return false;
                    main_count++;
                } else {
                    uintptr_t display=0,playback=0;
                    if(callback!=SV_VA_NOTIFY_UI_CALLBACK||!read_host(receiver+SV_NOTIFY_UI_FIELD_TIME_DISPLAY,&display,sizeof(display)))return false;
                    yyjson_mut_val* panel=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,row,"timeDisplay",panel);
                    yyjson_mut_obj_add_uint(d,panel,"object",display);
                    bool readable=false;
                    if(display&&read_host(display+SV_TIME_DISPLAY_FIELD_PLAYBACK,&playback,sizeof(playback))) {
                        unsigned char cache[SV_TIME_DISPLAY_CACHE_BYTES];int64_t clock=0;
                        readable=read_host(display+SV_TIME_DISPLAY_FIELD_CACHE,cache,sizeof(cache));
                        if(readable) {
                            memcpy(&clock,cache,sizeof(clock));
                            hex_value(d,panel,"cacheHex",cache,sizeof(cache));
                            yyjson_mut_obj_add_sint(d,panel,"clock",clock);
                        }
                    }
                    yyjson_mut_obj_add_uint(d,panel,"playback",playback);
                    yyjson_mut_obj_add_bool(d,panel,"readable",readable);
                    ui_count++;
                }
            }
        }
        if(!read_host(addresses[n],&after,sizeof(after))||memcmp(&before,&after,sizeof(before)))return false;
        yyjson_mut_obj_add_bool(d,list,"stable",true);
    }
    yyjson_mut_obj_add_uint(d,value,"mainListenerCount",main_count);
    yyjson_mut_obj_add_uint(d,value,"uiListenerCount",ui_count);
    return true;
}
static bool playback_read(Capture* c,yyjson_mut_val* parent) {
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d);
    yyjson_mut_obj_add_val(d,parent,"playbackRead",value);
    c->playback=api_sv_get_playback_control();uintptr_t object=(uintptr_t)c->playback;
    if(!object||!sv_memory_readable(c->playback,SV_PLAYBACK_HEAD_ACCESS_BYTES))return false;
    int32_t status;uint8_t override;uint64_t cached,paused,start;uintptr_t stream=0,sample=0;
    if(!read_host(object+SV_PLAYBACK_FIELD_STATUS,&status,sizeof(status))||
       !read_host(object+SV_PLAYBACK_FIELD_HEAD_OVERRIDE,&override,sizeof(override))||
       !read_host(object+SV_PLAYBACK_FIELD_OVERRIDE_HEAD,&cached,sizeof(cached))||
       !read_host(object+SV_PLAYBACK_FIELD_PAUSED_HEAD,&paused,sizeof(paused))||
       !read_host(object+SV_PLAYBACK_FIELD_START_HEAD,&start,sizeof(start))||
       !read_host(object+SV_PLAYBACK_FIELD_STREAM,&stream,sizeof(stream))||
       !read_host(object+SV_PLAYBACK_FIELD_SAMPLE_INTERFACE,&sample,sizeof(sample)))return false;
    yyjson_mut_obj_add_uint(d,value,"object",object);yyjson_mut_obj_add_int(d,value,"rawStatus",status);
    yyjson_mut_obj_add_uint(d,value,"override",override);yyjson_mut_obj_add_uint(d,value,"overrideBits",cached);
    yyjson_mut_obj_add_uint(d,value,"pausedBits",paused);yyjson_mut_obj_add_uint(d,value,"stream",stream);
    yyjson_mut_obj_add_uint(d,value,"startBits",start);
    yyjson_mut_obj_add_uint(d,value,"sampleInterface",sample);
    if(stream){int32_t rate=0;bool readable=read_host(stream+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE,&rate,sizeof(rate));
        yyjson_mut_obj_add_bool(d,value,"rateReadable",readable);if(readable)yyjson_mut_obj_add_int(d,value,"rate",rate);
        uintptr_t table=0,method=0;
        if(read_host(stream,&table,sizeof(table))&&read_host(table+SV_PLAYBACK_STREAM_SLOT_SET_POSITION*sizeof(uintptr_t),&method,sizeof(method))){
            yyjson_mut_obj_add_uint(d,value,"streamVtable",table);yyjson_mut_obj_add_uint(d,value,"streamSetPositionMethod",method);
            unsigned char bytes[32];if(read_host(method,bytes,sizeof(bytes)))hex_value(d,value,"streamSetPositionMethodHex",bytes,sizeof(bytes));}
        int32_t block_size=0;int64_t position=0;
        if(read_host(stream+SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE,&block_size,sizeof(block_size)))yyjson_mut_obj_add_int(d,value,"streamBlockSize",block_size);
        if(read_host(stream+SV_PLAYBACK_STREAM_FIELD_POSITION,&position,sizeof(position)))yyjson_mut_obj_add_int(d,value,"streamPosition",position);
        const uintptr_t offsets[]={SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET,SV_PLAYBACK_STREAM_FIELD_POSITION_RESET};
        const char* table_keys[]={"sourceResetVtable","positionResetVtable"};
        const char* method_keys[]={"sourceResetMethod","positionResetMethod"};
        const char* hex_keys[]={"sourceResetMethodHex","positionResetMethodHex"};
        for(size_t i=0;i<2;i++)if(read_host(stream+offsets[i],&table,sizeof(table))&&read_host(table+SV_PLAYBACK_STREAM_SLOT_SET_POSITION*sizeof(uintptr_t),&method,sizeof(method))){
            yyjson_mut_obj_add_uint(d,value,table_keys[i],table);yyjson_mut_obj_add_uint(d,value,method_keys[i],method);
            unsigned char bytes[32];if(read_host(method,bytes,sizeof(bytes)))hex_value(d,value,hex_keys[i],bytes,sizeof(bytes));}}
    if(stream){int64_t position=0;
        if(read_host(stream+SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET+SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION,&position,sizeof(position)))yyjson_mut_obj_add_int(d,value,"sourceResetPosition",position);
        if(read_host(stream+SV_PLAYBACK_STREAM_FIELD_POSITION_RESET+SV_PLAYBACK_POSITION_RESET_FIELD_POSITION,&position,sizeof(position)))yyjson_mut_obj_add_int(d,value,"positionResetPosition",position);}
    if(sample){uintptr_t table=0,method=0;
        if(read_host(sample,&table,sizeof(table))&&read_host(table+SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION*sizeof(uintptr_t),&method,sizeof(method))){
            yyjson_mut_obj_add_uint(d,value,"sampleVtable",table);yyjson_mut_obj_add_uint(d,value,"sampleMethod",method);
            unsigned char bytes[16];if(read_host(method,bytes,sizeof(bytes)))hex_value(d,value,"sampleMethodHex",bytes,sizeof(bytes));}
        uintptr_t source=0;int64_t position=0;
        bool source_readable=read_host(sample+SV_PLAYBACK_SAMPLE_FIELD_SOURCE,&source,sizeof(source));
        bool position_readable=read_host(sample+SV_PLAYBACK_SAMPLE_FIELD_POSITION,&position,sizeof(position));
        yyjson_mut_obj_add_bool(d,value,"sampleSourceReadable",source_readable);
        yyjson_mut_obj_add_bool(d,value,"samplePositionReadable",position_readable);
        if(source_readable)yyjson_mut_obj_add_uint(d,value,"sampleSource",source);
        if(position_readable)yyjson_mut_obj_add_int(d,value,"samplePosition",position);}
    yyjson_mut_obj_add_int(d,value,"sdkStatus",api_sv_playback_get_status(c->playback));
    int64_t head_before=0,head_after=0;
    bool bracket_before=sample&&read_host(sample+SV_PLAYBACK_SAMPLE_FIELD_POSITION,&head_before,sizeof(head_before));
    uint64_t sdk_head=double_bits(api_sv_playback_get_playhead(c->playback));
    bool bracket_after=sample&&read_host(sample+SV_PLAYBACK_SAMPLE_FIELD_POSITION,&head_after,sizeof(head_after));
    yyjson_mut_obj_add_uint(d,value,"sdkHeadBits",sdk_head);
    yyjson_mut_obj_add_bool(d,value,"headSampleBracketReadable",bracket_before&&bracket_after);
    if(bracket_before)yyjson_mut_obj_add_sint(d,value,"headSamplesBefore",head_before);
    if(bracket_after)yyjson_mut_obj_add_sint(d,value,"headSamplesAfter",head_after);
    if(c->playback_observation&&!playback_observation(c,parent))return false;
    if(c->playback_transport&&!playback_transport_read(c,parent))return false;
    return true;
}
static bool playback_worker_read(Capture* c,yyjson_mut_val* root,bool cold) {
    yyjson_mut_doc* d=c->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"workerPlaybackRead",value);
    yyjson_mut_obj_add_uint(d,value,"thread",GetCurrentThreadId());
    if(cold){
        int reset=api_sv_session_is_active()?SV_ERR_NOT_READY:api_sv_session_end();
        yyjson_mut_obj_add_int(d,value,"coldResetStatus",reset);if(reset!=SV_OK)return false;
        yyjson_mut_obj_add_uint(d,value,"envBefore",(uintptr_t)api_sv_session_env());
    }
    yyjson_mut_obj_add_bool(d,value,"activeBefore",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,value,"status",api_sv_playback_get_status(c->playback));
    yyjson_mut_obj_add_uint(d,value,"headBits",double_bits(api_sv_playback_get_playhead(c->playback)));
    yyjson_mut_obj_add_int(d,value,"nullStatus",api_sv_playback_get_status(NULL));
    yyjson_mut_obj_add_uint(d,value,"nullHeadBits",double_bits(api_sv_playback_get_playhead(NULL)));
    yyjson_mut_obj_add_int(d,value,"wrongStatus",api_sv_playback_get_status((sv_playback_t*)c->project));
    yyjson_mut_obj_add_uint(d,value,"wrongHeadBits",double_bits(api_sv_playback_get_playhead((sv_playback_t*)c->project)));
    yyjson_mut_obj_add_bool(d,value,"activeAfter",api_sv_session_is_active());
    if(cold)yyjson_mut_obj_add_uint(d,value,"envAfter",(uintptr_t)api_sv_session_env());
    return true;
}
static int playback_seek_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"playbackSeek");
    yyjson_val* raw=yyjson_obj_get(query,"bits");const char* target=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(!yyjson_is_uint(raw)||!target)return SV_ERR_INVALID_ARG;
    sv_playback_t* receiver=before->playback;
    if(!strcmp(target,"null"))receiver=NULL;
    else if(!strcmp(target,"wrong"))receiver=(sv_playback_t*)before->project;
    else if(strcmp(target,"valid"))return SV_ERR_INVALID_ARG;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"playbackSeek",value);
    yyjson_mut_obj_add_uint(d,value,"thread",GetCurrentThreadId());
    bool cold=yyjson_get_bool(yyjson_obj_get(query,"cold"));
    if(cold){
        int reset=api_sv_session_is_active()?SV_ERR_NOT_READY:api_sv_session_end();
        yyjson_mut_obj_add_int(d,value,"coldResetStatus",reset);if(reset!=SV_OK)return reset;
    }
    uint64_t bits=yyjson_get_uint(raw);double seconds;memcpy(&seconds,&bits,sizeof(seconds));
    yyjson_mut_obj_add_uint(d,value,"inputBits",bits);
    yyjson_mut_obj_add_uint(d,value,"envBefore",(uintptr_t)api_sv_session_env());
    yyjson_mut_obj_add_bool(d,value,"activeBefore",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,value,"commitsBefore",api_sv_session_commit_count());
    int status=api_sv_playback_seek(receiver,seconds);
    yyjson_mut_obj_add_int(d,value,"status",status);
    yyjson_mut_obj_add_uint(d,value,"envAfter",(uintptr_t)api_sv_session_env());
    yyjson_mut_obj_add_bool(d,value,"activeAfter",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,value,"commitsAfter",api_sv_session_commit_count());
    yyjson_mut_obj_add_uint(d,value,"headAfterBits",double_bits(api_sv_playback_get_playhead(before->playback)));
    return status;
}
/* Worker invokes actual exported C transport. GUI snapshots are separate;
 * a completed call is not asynchronous audio-stop or rendering proof. */
static int playback_control_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"playbackControl");
    const char* operation=yyjson_get_str(yyjson_obj_get(query,"operation"));
    const char* target=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(!operation||!target||(strcmp(operation,"play")&&strcmp(operation,"pause")))return SV_ERR_INVALID_ARG;
    sv_playback_t* receiver=before->playback;
    if(!strcmp(target,"null"))receiver=NULL;
    else if(!strcmp(target,"wrong"))receiver=(sv_playback_t*)before->project;
    else if(strcmp(target,"valid"))return SV_ERR_INVALID_ARG;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"playbackControl",value);
    text(d,value,"operation",operation);text(d,value,"target",target);
    yyjson_mut_obj_add_uint(d,value,"thread",GetCurrentThreadId());
    if(yyjson_get_bool(yyjson_obj_get(query,"cold"))){
        int reset=api_sv_session_is_active()?SV_ERR_NOT_READY:api_sv_session_end();
        yyjson_mut_obj_add_int(d,value,"coldResetStatus",reset);if(reset!=SV_OK)return reset;
    }
    yyjson_mut_obj_add_uint(d,value,"envBefore",(uintptr_t)api_sv_session_env());
    yyjson_mut_obj_add_bool(d,value,"activeBefore",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,value,"commitsBefore",api_sv_session_commit_count());
    yyjson_mut_obj_add_uint(d,value,"tickBefore",GetTickCount64());
    yyjson_mut_obj_add_bool(d,value,"called",true);
    int status=!strcmp(operation,"play")?api_sv_playback_play(receiver):api_sv_playback_pause(receiver);
    yyjson_mut_obj_add_uint(d,value,"tickAfter",GetTickCount64());
    yyjson_mut_obj_add_bool(d,value,"completed",true);yyjson_mut_obj_add_int(d,value,"status",status);
    yyjson_mut_obj_add_uint(d,value,"envAfter",(uintptr_t)api_sv_session_env());
    yyjson_mut_obj_add_bool(d,value,"activeAfter",api_sv_session_is_active());
    yyjson_mut_obj_add_int(d,value,"commitsAfter",api_sv_session_commit_count());
    yyjson_mut_obj_add_int(d,value,"statusAfter",api_sv_playback_get_status(before->playback));
    yyjson_mut_obj_add_uint(d,value,"headAfterBits",double_bits(api_sv_playback_get_playhead(before->playback)));
    return status;
}
static int playback_seed_request(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"playbackSeed");
    const char* keys[]={"track","ref","note"};int indices[3];
    for(size_t i=0;i<3;i++){yyjson_val* value=yyjson_obj_get(query,keys[i]);
        if(!yyjson_is_int(value)||yyjson_get_sint(value)<0||yyjson_get_sint(value)>127)return SV_ERR_INVALID_ARG;
        indices[i]=(int)yyjson_get_sint(value);}
    yyjson_val* input=yyjson_obj_get(query,"pitch");if(!yyjson_is_num(input))return SV_ERR_INVALID_ARG;
    sv_track_t* track=api_sv_project_get_track(before->project,indices[0]);
    sv_group_ref_t* ref=track?api_sv_track_get_group_ref(track,indices[1]):NULL;
    sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;
    sv_note_t* note=group?api_sv_note_group_get_note(group,indices[2]):NULL;
    if(!note)return SV_ERR_NOT_READY;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"playbackSeed",value);
    yyjson_mut_obj_add_uint(d,value,"thread",GetCurrentThreadId());
    yyjson_mut_obj_add_real(d,value,"beforePitch",api_sv_note_get_pitch(note));
    int status=api_sv_note_set_pitch(note,yyjson_get_num(input));
    yyjson_mut_obj_add_int(d,value,"status",status);
    yyjson_mut_obj_add_real(d,value,"afterPitch",api_sv_note_get_pitch(note));return status;
}
#endif
#ifdef SV_PROBE_PITCH_READS
#include "probe_pitch_control_reads.h"
#endif
#ifdef SV_PROBE_RETAKES
#include "probe_retake_reads.h"
#endif
#ifdef SV_PROBE_TIMEAXIS
#include "probe_timeaxis.h"
#endif
#ifdef SV_PROBE_MATH
#include "probe_math.h"
#endif
#ifdef SV_PROBE_INITIALIZATION
#include "probe_initialization.h"
#endif
#ifdef SV_PROBE_RPC_DISPATCH
#include "probe_rpc_dispatch.h"
#endif
#ifdef SV_PROBE_CATALOGUE_READS
#include "probe_catalogue_reads.h"
#endif
#ifdef SV_PROBE_WRITE_SCENARIOS
#include "probe_write_scenarios.h"
#endif
#ifdef SV_PROBE_NATIVE_CORES
#include "probe_native_cores.h"
#endif
#ifdef SV_PROBE_STRUCTURED_BRIDGE
#include "probe_structured_bridge.h"
#endif
static bool snapshot_notes(Capture* c,sv_note_group_t* group,yyjson_mut_val* notes,bool include_model) {
    yyjson_mut_doc* d=c->doc;
    int nn=api_sv_note_group_get_num_notes(group);
    if(nn<0 || nn>8192)return false;
    for(int k=0;k<nn;k++) {
        sv_note_t* note=api_sv_note_group_get_note(group,k);
        if(!note)return false;
        yyjson_mut_val* v=yyjson_mut_obj(d);yyjson_mut_arr_add_val(notes,v);
        if(include_model)yyjson_mut_obj_add_uint(d,v,"model",(uintptr_t)note);
        yyjson_mut_obj_add_real(d,v,"pitch",api_sv_note_get_pitch(note));
        yyjson_mut_obj_add_sint(d,v,"onset",api_sv_note_get_onset(note));
        yyjson_mut_obj_add_sint(d,v,"duration",api_sv_note_get_duration(note));
        text(d,v,"lyrics",api_sv_note_get_lyrics(note));
        text(d,v,"phonemes",api_sv_note_get_phonemes(note));
        yyjson_mut_obj_add_int(d,v,"detune",api_sv_note_get_detune(note));
        text(d,v,"language",api_sv_note_get_language_override(note));
#ifdef SV_PROBE_RETAKES
        if(c->retakes_read&&!retakes_read(c,note,v))return false;
#endif
    }
    return true;
}
#ifdef SV_PROBE_LIBRARY_READS
#include "probe_library_reads.h"
#endif
#ifdef SV_PROBE_BUSINESS_STATE
#include "probe_business_state.h"
#endif
#ifdef SV_PROBE_CONSOLE_READ
#include "probe_console_read.h"
#endif
static void snapshot_main(void* parameter) {
    Capture* c = parameter;
    yyjson_mut_doc* d = c->doc;
    yyjson_mut_val* s = yyjson_mut_obj(d), *tracks = yyjson_mut_arr(d);
    c->gui = GetCurrentThreadId();c->snapshot = s;
#ifdef SV_PROBE_CONSOLE_READ
    if(c->console_handle)console_read_snapshot(c,s);
#endif
#ifdef SV_PROBE_BUSINESS_STATE
    if(c->business_state_read&&!business_state_read(c,s))return;
#endif
    c->project = api_sv_get_current_project();
    if (!c->project) return;
    text(d,s,"path",api_sv_project_get_file_name(c->project));
    c->active = api_sv_session_is_active();
#ifdef SV_PROBE_TIMEAXIS
    if(!timeaxis_snapshot(c,s))return;
#endif
    yyjson_mut_obj_add_bool(d,s,"sessionActive",c->active);
#ifdef SV_PROBE_ATTRIBUTE_WRITE
    if(c->attribute_query&&!attr_state(c,s))return;
#endif
#ifdef SV_PROBE_PLAYBACK
    if(c->playback_read&&!playback_read(c,s))return;
#endif
    if(c->inventory&&!inventory_read(c,s))return;
    if(c->project_singers&&!project_singers_read(c,s,"projectSingers"))return;
    sv_editor_t* editor = api_sv_get_main_editor();
    sv_track_t* current = editor ? api_sv_editor_get_current_track(editor) : NULL;
    yyjson_mut_obj_add_int(d,s,"current",current ? api_sv_track_get_index(current) : -1);
    int n = api_sv_project_get_track_count(c->project);
    if (n < 0 || n > 128) return;
    yyjson_mut_obj_add_val(d,s,"tracks",tracks);
    for (int i=0;i<n;i++) {
        sv_track_t* track=api_sv_project_get_track(c->project,i);
        if (!track) return;
        yyjson_mut_val* t=yyjson_mut_obj(d), *refs=yyjson_mut_arr(d);
        yyjson_mut_arr_add_val(tracks,t);
        text(d,t,"name",api_sv_track_get_name(track));
        yyjson_mut_obj_add_int(d,t,"index",api_sv_track_get_index(track));
        if(c->extended&&!mixer_read(c,track,t))return;
        yyjson_mut_obj_add_val(d,t,"refs",refs);
        int nr=api_sv_track_get_num_groups(track);
        if (nr<1 || nr>1024) return;
        for (int j=0;j<nr;j++) {
            sv_group_ref_t* ref=api_sv_track_get_group_ref(track,j);
            sv_note_group_t* group=ref?api_sv_group_ref_get_target(ref):NULL;
            if (!group) return;
            yyjson_mut_val* r=yyjson_mut_obj(d), *notes=yyjson_mut_arr(d);
            yyjson_mut_arr_add_val(refs,r);
#ifdef SV_PROBE_REF_RANGES
            if(c->ref_ranges_read) {
                if(!sv_is_host_object(ref,SV_REF_ACCESS_BYTES))return;
                int64_t begin=0,end=0;
                memcpy(&begin,(const char*)ref+SV_REF_PROBE_FIELD_RANGE_BEGIN,sizeof(begin));
                memcpy(&end,(const char*)ref+SV_REF_PROBE_FIELD_RANGE_END,sizeof(end));
                yyjson_mut_val* range=yyjson_mut_arr(d);
                yyjson_mut_arr_add_sint(d,range,begin);
                yyjson_mut_arr_add_sint(d,range,end);
                yyjson_mut_obj_add_val(d,r,"timeRangeRaw",range);
            }
#endif
            yyjson_mut_obj_add_sint(d,r,"offset",api_sv_group_ref_get_time_offset(ref));
            yyjson_mut_obj_add_real(d,r,"pitchOffset",api_sv_group_ref_get_pitch_offset(ref));
            text(d,r,"uuid",api_sv_note_group_get_uuid(group));
            text(d,r,"name",api_sv_note_group_get_name(group));
            /* RV LIVE-READ build131585 group-scale-v1/read-replay-v1:
             * diagnostic GUI-only typed Group int32 pair, file/official parity
             * for enums0..14/root C. group-roots-v1 extends to12 roots and
             * inline main groups; not all180 pairs or temporary edits.
             * No public typed getter or field writes. */
            if(c->group_scale) {
                if(!sv_is_host_object(group,SV_GROUP_ACCESS_BYTES))return;
                void* typed=((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(group,0,(void*)SV_TD_NESTED_OBJECT,(void*)SV_TD_NOTE_GROUP,0);
                if(!typed||!sv_memory_readable(typed,SV_GROUP_FIELD_SCALE_ROOT+sizeof(int32_t)))return;
                yyjson_mut_val* scale=yyjson_mut_obj(d);
                yyjson_mut_obj_add_sint(d,scale,"type",*(const int32_t*)((const char*)typed+SV_GROUP_FIELD_SCALE_TYPE));
                yyjson_mut_obj_add_sint(d,scale,"root",*(const int32_t*)((const char*)typed+SV_GROUP_FIELD_SCALE_ROOT));
                yyjson_mut_obj_add_uint(d,scale,"model",(uintptr_t)group);
                yyjson_mut_obj_add_uint(d,scale,"typed",(uintptr_t)typed);
                yyjson_mut_obj_add_val(d,r,"musicalScaleRaw",scale);
            }
#ifdef SV_PROBE_PITCH_READS
            if(c->pitch_controls&&!pitch_controls_read(c,group,r))return;
#endif
            if(c->extended&&!database_read(c,ref,r))return;
            if(c->local_database&&!local_database_read(c,ref,r))return;
            if(c->voice_state&&!voice_state_read(c,ref,r))return;
            yyjson_mut_obj_add_val(d,r,"notes",notes);
            if(!snapshot_notes(c,group,notes,false))return;
        }
    }
#ifdef SV_PROBE_LIBRARY_READS
    if(c->library_read&&!library_snapshot(c,s))return;
#endif
    if(c->extended&&!history_read(c,s))return;
#ifdef SV_PROBE_AUTOMATION
    if(c->automation_query&&!curve_snapshot(c,s))return;
#endif
    c->valid=true;
}
static void begin_main(void* parameter) {
    Capture* c=parameter; c->status=api_sv_session_begin();
    if(c->status==SV_OK)c->status=api_sv_session_wire();
}
static void finish_main(void* parameter) {
    Capture* c=parameter;c->status=api_sv_session_finish();
}
/* Measure the public C end before post-call model getters can lazily rebuild
 * the environment. This is a probe action, not a new product RPC. */
static int session_end_probe(Capture* capture,yyjson_mut_val* root) {
    void* environment=api_sv_session_env();
    bool active=api_sv_session_is_active();
    int status=api_sv_session_end();
    yyjson_mut_doc* document=capture->doc;
    yyjson_mut_val* result=yyjson_mut_obj(document);
    yyjson_mut_obj_add_val(document,root,"sessionEndC",result);
    yyjson_mut_obj_add_int(document,result,"status",status);
    yyjson_mut_obj_add_uint(document,result,"worker",GetCurrentThreadId());
    yyjson_mut_obj_add_bool(document,result,"environmentBefore",environment!=NULL);
    yyjson_mut_obj_add_bool(document,result,"environmentAfter",api_sv_session_env()!=NULL);
    yyjson_mut_obj_add_bool(document,result,"activeBefore",active);
    yyjson_mut_obj_add_bool(document,result,"activeAfter",api_sv_session_is_active());
    return status;
}
#ifdef SV_PROBE_SELECTION_CALLBACKS
#include "probe_selection_callbacks.h"
#endif
static void argument_main(void* parameter) {
    Capture* c=parameter;c->argument=api_sv_project_get_track(c->project,0);
}
typedef struct { sv_project_t* project;int track_index,ref_index;sv_track_t* track;sv_group_ref_t* ref; } VoiceTarget;
static void voice_target_main(void* parameter) {
    VoiceTarget* target=parameter;
    target->track=api_sv_project_get_track(target->project,target->track_index);
    if(target->track)target->ref=api_sv_track_get_group_ref(target->track,target->ref_index);
}
#if defined(SV_PROBE_NAMES) || defined(SV_PROBE_MIXER)
typedef struct { DWORD gui; void* env; void* document; bool active,valid; } SetterEnvironment;
static void setter_environment_main(void* parameter) {
    SetterEnvironment* state=parameter;state->gui=GetCurrentThreadId();state->env=api_sv_session_env();
    state->active=api_sv_session_is_active();
    if(!state->env){state->valid=!state->active;return;}
    state->valid=read_host((uintptr_t)state->env+SV_ENV_FIELD_DOCUMENT,&state->document,sizeof(state->document));
}
static bool setter_environment(Capture* before,yyjson_mut_val* result,const char* key) {
    SetterEnvironment state={0};
    if(!api_sv_run_on_main_thread(setter_environment_main,&state)||!state.valid||state.gui!=before->gui)return false;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);
    yyjson_mut_obj_add_uint(d,value,"gui",state.gui);yyjson_mut_obj_add_uint(d,value,"env",(uintptr_t)state.env);
    yyjson_mut_obj_add_uint(d,value,"document",(uintptr_t)state.document);yyjson_mut_obj_add_bool(d,value,"active",state.active);
    yyjson_mut_obj_add_val(d,result,key,value);return true;
}
#endif
#ifdef SV_PROBE_NAMES
static int name_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"nameWrite"),*ti=yyjson_obj_get(query,"track"),*ri=yyjson_obj_get(query,"ref");
    const char* kind=yyjson_get_str(yyjson_obj_get(query,"kind")),*receiver=yyjson_get_str(yyjson_obj_get(query,"receiver"));
    if(!kind||(!strcmp(kind,"track")?false:strcmp(kind,"group")!=0)||!yyjson_is_int(ti)||!yyjson_is_int(ri)||
       yyjson_get_sint(ti)<0||yyjson_get_sint(ti)>127||yyjson_get_sint(ri)<0||yyjson_get_sint(ri)>1023)return SV_ERR_INVALID_ARG;
    bool track=!strcmp(kind,"track");
    VoiceTarget target={.project=before->project,.track_index=(int)yyjson_get_sint(ti),.ref_index=(int)yyjson_get_sint(ri)};
    if(!api_sv_run_on_main_thread(voice_target_main,&target)||!target.track||!target.ref)return SV_ERR_NOT_READY;
    sv_note_group_t* group=api_sv_group_ref_get_target(target.ref);if(!group)return SV_ERR_NOT_READY;
    void* object=track?(void*)target.track:(void*)group;
    if(receiver&&!strcmp(receiver,"null"))object=NULL;
    else if(receiver&&!strcmp(receiver,"wrong"))object=before->project;
    else if(receiver&&strcmp(receiver,"valid"))return SV_ERR_INVALID_ARG;
    yyjson_val* input=yyjson_obj_get(query,"value");
    bool null_text=yyjson_is_null(input);const char* source=yyjson_get_str(input);
    if(!null_text&&!source)return SV_ERR_INVALID_ARG;
    size_t size=null_text?0:yyjson_get_len(input);
    if(size>32768||(!null_text&&strlen(source)!=size))return SV_ERR_INVALID_ARG;
    char* buffer=null_text?NULL:malloc(size+1);if(!null_text&&!buffer)return SV_ERR_INTERNAL;
    if(buffer){memcpy(buffer,source,size+1);if(yyjson_get_bool(yyjson_obj_get(query,"invalidUtf8"))&&size)buffer[0]=(char)0xff;}
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* result=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"nameWrite",result);
    yyjson_mut_obj_add_bool(d,result,"nullText",null_text);
    if(buffer)hex_value(d,result,"callerBeforeHex",buffer,size+1);
    if(yyjson_get_bool(yyjson_obj_get(query,"cold"))){
        int reset=api_sv_session_is_active()?SV_ERR_NOT_READY:api_sv_session_end();
        yyjson_mut_obj_add_int(d,result,"coldResetStatus",reset);
        if(reset!=SV_OK||!setter_environment(before,result,"coldBeforeCall")){free(buffer);return SV_ERR_NOT_READY;}
    }
    int status=track?api_sv_track_set_name(object,buffer):api_sv_note_group_set_name(object,buffer);
    yyjson_mut_obj_add_bool(d,result,"activeAfterCall",api_sv_session_is_active());
    if(buffer){memset(buffer,0xdd,size+1);hex_value(d,result,"callerAfterHex",buffer,size+1);free(buffer);}
    if(!setter_environment(before,result,"afterCall"))return SV_ERR_INTERNAL;
    text(d,result,"afterSdk",track?api_sv_track_get_name(target.track):api_sv_note_group_get_name(group));
    return status;
}
#endif
#ifdef SV_PROBE_MIXER
static int mixer_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* query=yyjson_obj_get(request,"mixerWrite"),*index=yyjson_obj_get(query,"track");
    const char* field=yyjson_get_str(yyjson_obj_get(query,"field"));
    const char* target=yyjson_get_str(yyjson_obj_get(query,"target"));
    if(!field||!yyjson_is_int(index)||yyjson_get_sint(index)<0||yyjson_get_sint(index)>127)return SV_ERR_INVALID_ARG;
    bool numeric=!strcmp(field,"gainDecibel")||!strcmp(field,"pan");
    if(!numeric&&strcmp(field,"mute")&&strcmp(field,"solo")&&strcmp(field,"bounced"))return SV_ERR_INVALID_ARG;
    VoiceTarget receiver={.project=before->project,.track_index=(int)yyjson_get_sint(index),.ref_index=0};
    if(!api_sv_run_on_main_thread(voice_target_main,&receiver)||!receiver.track)return SV_ERR_NOT_READY;
    sv_mixer_t* mixer=api_sv_track_get_mixer(receiver.track);if(!mixer)return SV_ERR_NOT_READY;
    void* object=numeric?(void*)mixer:(void*)receiver.track;
    if(target&&!strcmp(target,"null"))object=NULL;
    else if(target&&!strcmp(target,"wrong"))object=before->project;
    else if(target&&strcmp(target,"valid"))return SV_ERR_INVALID_ARG;
    double value=0;bool boolean=false;yyjson_val* input=yyjson_obj_get(query,"value");
    if(numeric){
        yyjson_val* bits=yyjson_obj_get(query,"bits");
        if(bits){if(!yyjson_is_uint(bits))return SV_ERR_INVALID_ARG;uint64_t raw=yyjson_get_uint(bits);memcpy(&value,&raw,sizeof(value));}
        else {if(!yyjson_is_num(input))return SV_ERR_INVALID_ARG;value=yyjson_get_num(input);}
    }else {if(!yyjson_is_bool(input))return SV_ERR_INVALID_ARG;boolean=yyjson_get_bool(input);}
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* result=yyjson_mut_obj(d);
    yyjson_mut_obj_add_val(d,root,"mixerWrite",result);
    if(yyjson_get_bool(yyjson_obj_get(query,"cold"))){
        if(api_sv_session_is_active())return SV_ERR_NOT_READY;
        int status=api_sv_session_end();yyjson_mut_obj_add_int(d,result,"coldResetStatus",status);
        if(status!=SV_OK||!setter_environment(before,result,"coldBeforeCall"))return SV_ERR_NOT_READY;
    }
    int status=!strcmp(field,"gainDecibel")?api_sv_mixer_set_gain_db(object,value):
        !strcmp(field,"pan")?api_sv_mixer_set_pan(object,value):
        !strcmp(field,"mute")?api_sv_track_set_muted(object,boolean):
        !strcmp(field,"solo")?api_sv_track_set_solo(object,boolean):api_sv_track_set_bounced(object,boolean);
    yyjson_mut_obj_add_bool(d,result,"activeAfterCall",api_sv_session_is_active());
    if(!setter_environment(before,result,"afterCall"))return SV_ERR_INTERNAL;
    return status;
}
#endif
static sv_error_t voice_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* write=yyjson_obj_get(request,"voiceWrite"),*bits=yyjson_obj_get(write,"floatBits");
    yyjson_val* ti=yyjson_obj_get(write,"track"),*ri=yyjson_obj_get(write,"ref"),*mask=yyjson_obj_get(write,"mask"),*singers=yyjson_obj_get(write,"singers");
    const char* kind=yyjson_get_str(yyjson_obj_get(write,"target"));
    if(!kind||!yyjson_is_int(ti)||!yyjson_is_int(ri)||!yyjson_is_uint(mask)||yyjson_get_uint(mask)>UINT32_MAX||
       !yyjson_is_int(singers)||yyjson_get_sint(singers)<INT32_MIN||yyjson_get_sint(singers)>INT32_MAX||
       !yyjson_is_arr(bits)||yyjson_arr_size(bits)!=7)return SV_ERR_INVALID_ARG;
    VoiceTarget target={.project=before->project,.track_index=(int)yyjson_get_int(ti),.ref_index=(int)yyjson_get_int(ri)};
    if(!api_sv_run_on_main_thread(voice_target_main,&target)||!target.track||!target.ref)return SV_ERR_NOT_READY;
    sv_voice_info_t voice={0};float* fields[]={&voice.loudnessDb,&voice.tension,&voice.breathiness,&voice.gender,&voice.toneShift,&voice.consonantStrength,&voice.stereoSpacing};
    for(size_t i=0;i<7;i++) {
        yyjson_val* field=yyjson_arr_get(bits,i);if(!yyjson_is_uint(field)||yyjson_get_uint(field)>UINT32_MAX)return SV_ERR_INVALID_ARG;
        uint32_t raw=(uint32_t)yyjson_get_uint(field);memcpy(fields[i],&raw,sizeof(raw));
    }
    voice.numSingers=(int)yyjson_get_int(singers);
    const char* uri=yyjson_get_str(yyjson_obj_get(write,"vdbUri"));
    if(uri){if(strlen(uri)>=sizeof(voice.vdbUri))return SV_ERR_INVALID_ARG;strcpy(voice.vdbUri,uri);}
    if(yyjson_get_bool(yyjson_obj_get(write,"unterminatedUri")))memset(voice.vdbUri,'x',sizeof(voice.vdbUri));
    if(yyjson_get_bool(yyjson_obj_get(write,"invalidUtf8Uri"))){voice.vdbUri[0]=(char)0xff;voice.vdbUri[1]=0;}
    bool track=!strcmp(kind,"track");void* object=track?(void*)target.track:(void*)target.ref;
    if(!strcmp(kind,"null"))object=NULL;
    else if(!strcmp(kind,"wrong"))object=target.track;
    else if(!track&&strcmp(kind,"ref"))return SV_ERR_INVALID_ARG;
    bool full=yyjson_get_bool(yyjson_obj_get(write,"full"));
    uint32_t fields_mask=(uint32_t)yyjson_get_uint(mask);
    sv_error_t status=track?(full?api_sv_track_set_voice(object,&voice):api_sv_track_set_voice_fields(object,&voice,fields_mask)):
                            (full?api_sv_group_ref_set_voice(object,&voice):api_sv_group_ref_set_voice_fields(object,&voice,fields_mask));
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"voiceWrite",value);
    yyjson_mut_obj_add_bool(d,value,"activeAfterCall",api_sv_session_is_active());
    sv_voice_info_t after;sv_error_t read_status=track?api_sv_track_get_voice(target.track,&after):api_sv_group_ref_get_voice(target.ref,&after);
    yyjson_mut_obj_add_int(d,value,"readStatus",read_status);
    if(read_status==SV_OK)yyjson_mut_obj_add_val(d,value,"afterSdk",sdk_voice_value(d,&after));
    return status;
}
static sv_error_t database_write(yyjson_val* request,Capture* before,yyjson_mut_val* root) {
    yyjson_val* write=yyjson_obj_get(request,"databaseWrite"),*values=yyjson_obj_get(write,"fields");
    yyjson_val* ti=yyjson_obj_get(write,"track"),*ri=yyjson_obj_get(write,"ref");
    const char* kind=yyjson_get_str(yyjson_obj_get(write,"target"));
    if(!kind||!yyjson_is_int(ti)||!yyjson_is_int(ri)||!yyjson_is_arr(values)||yyjson_arr_size(values)!=7)return SV_ERR_INVALID_ARG;
    VoiceTarget target={.project=before->project,.track_index=(int)yyjson_get_int(ti),.ref_index=(int)yyjson_get_int(ri)};
    if(!api_sv_run_on_main_thread(voice_target_main,&target)||!target.track||!target.ref)return SV_ERR_NOT_READY;
    sv_database_desc_t desc={0};char* fields[]={desc.name,desc.language,desc.phoneset,desc.language_override,desc.phoneset_override,desc.backend,desc.version};
    size_t sizes[]={sizeof(desc.name),sizeof(desc.language),sizeof(desc.phoneset),sizeof(desc.language_override),
        sizeof(desc.phoneset_override),sizeof(desc.backend),sizeof(desc.version)};
    for(size_t i=0;i<7;i++) {
        yyjson_val* field=yyjson_arr_get(values,i);const char* value=yyjson_get_str(field);
        if(!value||yyjson_get_len(field)>=sizes[i]||strlen(value)!=yyjson_get_len(field))return SV_ERR_INVALID_ARG;
        strcpy(fields[i],value);
    }
    yyjson_val* bad=yyjson_obj_get(write,"unterminatedField");
    if(bad){if(!yyjson_is_int(bad)||yyjson_get_int(bad)<0||yyjson_get_int(bad)>=7)return SV_ERR_INVALID_ARG;memset(fields[yyjson_get_int(bad)],'x',sizes[yyjson_get_int(bad)]);}
    bad=yyjson_obj_get(write,"invalidUtf8Field");
    if(bad){if(!yyjson_is_int(bad)||yyjson_get_int(bad)<0||yyjson_get_int(bad)>=7)return SV_ERR_INVALID_ARG;fields[yyjson_get_int(bad)][0]=(char)0xff;fields[yyjson_get_int(bad)][1]=0;}
    bool track=!strcmp(kind,"track")||!strcmp(kind,"null-track")||!strcmp(kind,"wrong-track");
    void* object=track?(void*)target.track:(void*)target.ref;
    if(!strcmp(kind,"null-track")||!strcmp(kind,"null-ref"))object=NULL;
    else if(!strcmp(kind,"wrong-track"))object=target.ref;
    else if(!strcmp(kind,"wrong-ref"))object=target.track;
    else if(strcmp(kind,"track")&&strcmp(kind,"ref"))return SV_ERR_INVALID_ARG;
    const sv_database_desc_t* input=yyjson_get_bool(yyjson_obj_get(write,"nullDescriptor"))?NULL:&desc;
    yyjson_mut_doc* d=before->doc;yyjson_mut_val* value=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"databaseWrite",value);
    hex_value(d,value,"callerBeforeHex",&desc,sizeof(desc));
    sv_error_t status=track?api_sv_track_set_database(object,input):api_sv_group_ref_set_database(object,input);
    yyjson_mut_obj_add_bool(d,value,"activeAfterCall",api_sv_session_is_active());
    memset(&desc,0xdd,sizeof(desc));hex_value(d,value,"callerAfterHex",&desc,sizeof(desc));
    sv_database_desc_t after;sv_error_t read_status=track?api_sv_track_get_database(target.track,&after):api_sv_group_ref_get_database(target.ref,&after);
    yyjson_mut_obj_add_int(d,value,"readStatus",read_status);
    if(read_status==SV_OK)yyjson_mut_obj_add_val(d,value,"afterSdk",sdk_database_value(d,&after));
    return status;
}
#ifdef SV_PROBE_FX
#include "probe_fx_write.h"
#endif
#ifdef SV_PROBE_F0
#include "probe_computed_pitch.h"
#endif
#ifdef SV_PROBE_ATTRIBUTES
#include "probe_attribute_input.h"
#endif
#ifdef SV_PROBE_PITCH_WRITES
#include "probe_pitch_control_mutations.h"
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
#include "probe_attribute_write.h"
#include "probe_attribute_rejections.h"
#include "probe_attribute_detached.h"
#include "probe_attribute_pending.h"
#ifdef SV_PROBE_SCALE
#include "probe_scale_setters.h"
#endif
#endif
static DWORD read_request(const wchar_t* path, char** data) {
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
    if(file==INVALID_HANDLE_VALUE)return 1;
    LARGE_INTEGER size;DWORD got=0;
    if(!GetFileSizeEx(file,&size)||size.QuadPart<2||size.QuadPart>131072){CloseHandle(file);return 2;}
    *data=calloc((size_t)size.QuadPart+1,1);
    bool ok=*data&&ReadFile(file,*data,(DWORD)size.QuadPart,&got,NULL)&&got==size.QuadPart;
    CloseHandle(file);return ok?0:3;
}
static bool write_report(const char* path, const char* payload, size_t length) {
    wchar_t wide[32768];
    if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,path,-1,wide,32768)||length>16*1024*1024)return false;
    HANDLE file=CreateFileW(wide,GENERIC_WRITE,FILE_SHARE_READ,NULL,CREATE_NEW,0,NULL);
    if(file==INVALID_HANDLE_VALUE)return false;
    DWORD written=0;bool ok=WriteFile(file,payload,(DWORD)length,&written,NULL)&&written==length;
    bool closed=CloseHandle(file);return ok&&closed;
}
__declspec(dllexport) DWORD WINAPI sv_probe_run(void* parameter) {
    char* data=NULL;DWORD rc=read_request(parameter,&data);
    if(rc){free(data);return 10+rc;}
    yyjson_doc* input=yyjson_read(data,strlen(data),0);
    yyjson_val* request=yyjson_doc_get_root(input);
    const char* action=yyjson_get_str(yyjson_obj_get(request,"action"));
    const char* output=yyjson_get_str(yyjson_obj_get(request,"output"));
    const char* argument=yyjson_get_str(yyjson_obj_get(request,"argument"));
    const char* expected_path=yyjson_get_str(yyjson_obj_get(request,"expectedPath"));
    yyjson_val* index=yyjson_obj_get(request,"index");
    if(!input||!action||!output||!argument||!expected_path||!yyjson_is_int(index)||
       yyjson_get_sint(index)<INT32_MIN||yyjson_get_sint(index)>INT32_MAX||
       (strcmp(action,"read")&&strcmp(action,"remove")&&strcmp(action,"undo")&&strcmp(action,"redo")&&strcmp(action,"finish")&&strcmp(action,"end")&&strcmp(action,"voice")&&strcmp(action,"database")
#ifdef SV_PROBE_SELECTION_CALLBACKS
       &&strcmp(action,"selection-callbacks")
#endif
#ifdef SV_PROBE_MATH
       &&strcmp(action,"math")
#endif
#ifdef SV_PROBE_INITIALIZATION
       &&strcmp(action,"initialization")
#endif
#ifdef SV_PROBE_RPC_DISPATCH
       &&strcmp(action,"rpc-dispatch")
#endif
#ifdef SV_PROBE_AUTOMATION
       &&strcmp(action,"automation")&&strcmp(action,"automation-transient")&&strcmp(action,"nested-oracle")
#ifdef SV_PROBE_STRUCTURED_BRIDGE
       &&strcmp(action,"structured-oracle")
#endif
#ifdef SV_PROBE_NATIVE_CORES
       &&strcmp(action,"native-cores")
#endif
#ifdef SV_PROBE_WRITE_SCENARIOS
       &&strcmp(action,"write-oracle")
#endif
#ifdef SV_PROBE_CATALOGUE_READS
       &&strcmp(action,"catalogue-oracle")
#endif
#endif
#ifdef SV_PROBE_SELECTION_READS
       &&strcmp(action,"selection-reads")
#endif
#ifdef SV_PROBE_NOTE_SELECTION
       &&strcmp(action,"note-selection-transient")
#endif
#ifdef SV_PROBE_NOTE_RESIZE
       &&strcmp(action,"note-resize-read")
       &&strcmp(action,"note-resize")
       &&strcmp(action,"note-move-boundaries")
#endif
#ifdef SV_PROBE_FX
       &&strcmp(action,"fx")&&strcmp(action,"fx-public")
#endif
#ifdef SV_PROBE_F0
       &&strcmp(action,"f0")
       &&strcmp(action,"f0-readiness")
#endif
#ifdef SV_PROBE_TIMEAXIS
       &&strcmp(action,"timeaxis")
#endif
#ifdef SV_PROBE_CATALOGUE
       &&strcmp(action,"catalogue-fetch")
#endif
#ifdef SV_PROBE_ATTRIBUTES
       &&strcmp(action,"attributes")
#endif
#ifdef SV_PROBE_PITCH_WRITES
       &&strcmp(action,"pitch-write")
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
       &&strcmp(action,"attribute-write")&&strcmp(action,"attribute-reject")&&strcmp(action,"attribute-detached")&&strcmp(action,"attribute-pending")
#ifdef SV_PROBE_SCALE
       &&strcmp(action,"scale")
#endif
#endif
#ifdef SV_PROBE_NOTES
       &&strcmp(action,"note")
#endif
#ifdef SV_PROBE_MIXER
       &&strcmp(action,"mixer")
#endif
#ifdef SV_PROBE_NAMES
       &&strcmp(action,"name")
#endif
#ifdef SV_PROBE_PLAYBACK
       &&strcmp(action,"seek")&&strcmp(action,"seed")&&strcmp(action,"control")
#endif
       )||
       (strcmp(argument,"project")&&strcmp(argument,"null")&&strcmp(argument,"track"))||!load_api()) {
        yyjson_doc_free(input);free(data);return 20;
    }
    yyjson_mut_doc* d=yyjson_mut_doc_new(NULL);yyjson_mut_val* root=yyjson_mut_obj(d);
    yyjson_mut_doc_set_root(d,root);
    yyjson_mut_obj_add_uint(d,root,"pid",GetCurrentProcessId());
    yyjson_mut_obj_add_uint(d,root,"worker",GetCurrentThreadId());
    text(d,root,"action",action);text(d,root,"argument",argument);
    yyjson_mut_obj_add_sint(d,root,"index",yyjson_get_sint(index));
    /* Caller supplies evidence ranges, not callable addresses. ReadProcessMemory
     * observes code bytes without dereferencing a guessed model pointer. */
    yyjson_val* ranges=yyjson_obj_get(request,"ranges");
    yyjson_mut_val* checks=yyjson_mut_arr(d);yyjson_mut_obj_add_val(d,root,"loadedByteChecks",checks);
    bool code_match=yyjson_is_arr(ranges)&&yyjson_arr_size(ranges)>0&&yyjson_arr_size(ranges)<=64;
    size_t ri,rn;yyjson_val* range;
    yyjson_arr_foreach(ranges,ri,rn,range) {
        const char* expected=yyjson_get_str(yyjson_obj_get(range,"hex"));
        const char* label=yyjson_get_str(yyjson_obj_get(range,"label"));
        yyjson_val* address=yyjson_obj_get(range,"address");
        size_t n=expected?strlen(expected)/2:0;SIZE_T got=0;
        bool match=expected&&label&&yyjson_is_uint(address)&&n&&n<65536&&strlen(expected)==2*n;
        unsigned char* bytes=match?malloc(n):NULL;
        char* actual=match?malloc(2*n+1):NULL;
        if(!bytes||!actual)match=false;
        if(match)match=ReadProcessMemory(GetCurrentProcess(),(void*)(uintptr_t)yyjson_get_uint(address),bytes,n,&got)&&got==n;
        bool captured=match;
        if(match) {
            static const char digits[]="0123456789abcdef";
            for(size_t k=0;k<n;k++){actual[2*k]=digits[bytes[k]>>4];actual[2*k+1]=digits[bytes[k]&15];}
            actual[2*n]=0;match=!strcmp(actual,expected);
        }
        yyjson_mut_val* check=yyjson_mut_obj(d);yyjson_mut_arr_add_val(checks,check);
        text(d,check,"label",label);yyjson_mut_obj_add_bool(d,check,"match",match);
        if(captured)text(d,check,"actualHex",actual);
        free(bytes);free(actual);if(!match)code_match=false;
    }
    bool extended=yyjson_get_bool(yyjson_obj_get(request,"extended"));
    bool voice_state=yyjson_get_bool(yyjson_obj_get(request,"voiceState"));
    bool inventory_header_only=yyjson_get_bool(yyjson_obj_get(request,"inventoryHeaderOnly"));
    bool registry_headers_only=yyjson_get_bool(yyjson_obj_get(request,"registryHeadersOnly"));
    bool inventory_versions_only=yyjson_get_bool(yyjson_obj_get(request,"inventoryVersionsOnly"));
    bool inventory=inventory_versions_only||registry_headers_only||inventory_header_only||yyjson_get_bool(yyjson_obj_get(request,"inventory"));
    bool registry_state=yyjson_get_bool(yyjson_obj_get(request,"registryState"));
    bool project_singers=yyjson_get_bool(yyjson_obj_get(request,"projectSingers"));
    bool local_database=yyjson_get_bool(yyjson_obj_get(request,"localDatabase"));
    yyjson_val* singer_queries=yyjson_obj_get(request,"singerQueries");
    bool playback=yyjson_get_bool(yyjson_obj_get(request,"playbackRead"));
    Capture before={.doc=d,.extended=extended,.voice_state=voice_state,.inventory=inventory,.inventory_header_only=inventory_header_only,.registry_state=registry_state,.project_singers=project_singers,.singer_queries=singer_queries,.local_database=local_database,.playback_read=playback}, after={.doc=d,.extended=extended,.voice_state=voice_state,.inventory=inventory,.inventory_header_only=inventory_header_only,.registry_state=registry_state,.project_singers=project_singers,.singer_queries=singer_queries,.local_database=local_database,.playback_read=playback};
#ifdef SV_PROBE_CONSOLE_READ
    yyjson_val* console_query=yyjson_obj_get(request,"consoleRead");
    if(console_query) {
        yyjson_val* handle=yyjson_obj_get(console_query,"handle");
        if(!yyjson_is_obj(console_query)||!yyjson_is_int(handle)||!yyjson_get_uint(handle)||yyjson_get_uint(handle)>UINT32_MAX)code_match=false;
        else before.console_handle=after.console_handle=(uintptr_t)yyjson_get_uint(handle);
    }
#endif
#ifdef SV_PROBE_BUSINESS_STATE
    before.business_state_read=after.business_state_read=yyjson_get_bool(yyjson_obj_get(request,"businessStateRead"));
#endif
    before.registry_session_presence_only=after.registry_session_presence_only=yyjson_get_bool(yyjson_obj_get(request,"registrySessionPresenceOnly"));
    before.registry_headers_only=after.registry_headers_only=registry_headers_only;
    before.inventory_versions_only=after.inventory_versions_only=inventory_versions_only;
    before.playback_observation=after.playback_observation=yyjson_get_bool(yyjson_obj_get(request,"playbackObservation"));
    before.playback_transport=after.playback_transport=yyjson_get_bool(yyjson_obj_get(request,"playbackTransportRead"));
    before.playback_init=after.playback_init=yyjson_get_bool(yyjson_obj_get(request,"playbackInitRead"));
    before.group_scale=after.group_scale=yyjson_get_bool(yyjson_obj_get(request,"groupScaleRead"));
    before.pitch_controls=after.pitch_controls=yyjson_get_bool(yyjson_obj_get(request,"pitchControlsRead"));
#ifdef SV_PROBE_RETAKES
    before.retakes_read=after.retakes_read=yyjson_get_bool(yyjson_obj_get(request,"retakesRead"));
#endif
#ifdef SV_PROBE_REF_RANGES
    before.ref_ranges_read=after.ref_ranges_read=yyjson_get_bool(yyjson_obj_get(request,"refRangesRead"));
#endif
#ifdef SV_PROBE_LIBRARY_READS
    before.library_read=after.library_read=yyjson_get_bool(yyjson_obj_get(request,"libraryRead"));
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
    before.attribute_query=after.attribute_query=yyjson_obj_get(request,"attributeTarget");
#endif
#ifdef SV_PROBE_AUTOMATION
    before.automation_query=after.automation_query=yyjson_obj_get(request,"automationWrite");
#endif
    bool ready=code_match&&api_sv_run_on_main_thread(snapshot_main,&before)&&before.valid;
#ifdef SV_PROBE_INSTALLED_SINGERS
    if(ready&&yyjson_get_bool(yyjson_obj_get(request,"installedSingers"))) {
        before.installed_singers=true;
        ready=project_singers_read(&before,root,"workerInstalledSingers");
        before.installed_singers=false;
    }
#endif
    if(ready) {
        const char* path=yyjson_mut_get_str(yyjson_mut_obj_get(before.snapshot,"path"));
        ready=path&&!strcmp(path,expected_path);
    }
    if(ready&&yyjson_get_bool(yyjson_obj_get(request,"workerSingers"))) {
        ready=project_singers_read(&before,root,"workerProjectSingers");
    }
    yyjson_mut_obj_add_uint(d,root,"guiBefore",before.gui);
    yyjson_mut_obj_add_val(d,root,"before",before.snapshot?before.snapshot:yyjson_mut_null(d));
    bool explicit_session=yyjson_get_bool(yyjson_obj_get(request,"explicit"));
    int setup=SV_OK, cleanup=SV_OK, status=SV_ERR_NOT_READY;
    if(ready&&yyjson_get_bool(yyjson_obj_get(request,"sdkVoice"))) {
        bool sdk_valid=sdk_voice_reads(d,before.project,root);
        yyjson_mut_obj_add_bool(d,root,"sdkValid",sdk_valid);ready=sdk_valid;
    }
    if(ready&&explicit_session) {
        if(before.active)setup=SV_ERR_NOT_READY;
        else if(!api_sv_run_on_main_thread(begin_main,&before))setup=SV_ERR_NOT_READY;
        else setup=before.status;
    }
    if(ready&&setup==SV_OK) {
#ifdef SV_PROBE_PLAYBACK
        if(playback)ready=playback_worker_read(&before,root,yyjson_get_bool(yyjson_obj_get(request,"coldRead")));
#endif
        sv_project_t* project=before.project;
        if(!strcmp(argument,"null"))project=NULL;
        if(!strcmp(argument,"track")) {
            if(!api_sv_run_on_main_thread(argument_main,&before)||!before.argument)ready=false;
            project=(sv_project_t*)before.argument;
        }
        if(ready) {
            if(!strcmp(action,"remove"))status=api_sv_project_remove_track(project,(int)yyjson_get_sint(index));
            else if(!strcmp(action,"undo"))status=api_sv_project_undo(project)?SV_OK:SV_ERR_INTERNAL;
            else if(!strcmp(action,"redo"))status=api_sv_project_redo(project)?SV_OK:SV_ERR_INTERNAL;
            else if(!strcmp(action,"finish"))status=api_sv_session_finish();
            else if(!strcmp(action,"end"))status=session_end_probe(&before,root);
#ifdef SV_PROBE_SELECTION_CALLBACKS
            else if(!strcmp(action,"selection-callbacks"))status=selection_callbacks_probe(request,&before,root);
#endif
#ifdef SV_PROBE_MATH
            else if(!strcmp(action,"math"))status=math_probe(&before,root);
#endif
#ifdef SV_PROBE_INITIALIZATION
            else if(!strcmp(action,"initialization"))status=initialization_probe(&before,root);
#endif
#ifdef SV_PROBE_RPC_DISPATCH
            else if(!strcmp(action,"rpc-dispatch"))status=rpc_dispatch_probe(request,&before,root);
#endif
#ifdef SV_PROBE_CATALOGUE
            else if(!strcmp(action,"catalogue-fetch"))status=catalogue_request(d,root,yyjson_get_bool(yyjson_obj_get(request,"catalogueObserveResponse")));
#endif
#ifdef SV_PROBE_F0
            else if(!strcmp(action,"f0"))status=f0_request(request,&before,root);
            else if(!strcmp(action,"f0-readiness"))status=f0_readiness_request(request,&before,root);
#endif
#ifdef SV_PROBE_TIMEAXIS
            else if(!strcmp(action,"timeaxis"))status=timeaxis_request(request,&before,root);
#endif
            else if(!strcmp(action,"voice"))status=voice_write(request,&before,root);
            else if(!strcmp(action,"database"))status=database_write(request,&before,root);
#ifdef SV_PROBE_AUTOMATION
            else if(!strcmp(action,"automation"))status=automation_write(request,&before,root);
            else if(!strcmp(action,"automation-transient"))status=automation_transient(&before,root);
#ifdef SV_PROBE_STRUCTURED_BRIDGE
            else if(!strcmp(action,"structured-oracle"))status=structured_bridge_oracle(request,&before,root);
#endif
#ifdef SV_PROBE_NATIVE_CORES
            else if(!strcmp(action,"native-cores"))status=native_cores_request(&before,root);
#endif
#ifdef SV_PROBE_WRITE_SCENARIOS
            else if(!strcmp(action,"write-oracle"))status=write_scenario_oracle(request,&before,root);
#endif
#ifdef SV_PROBE_CATALOGUE_READS
            else if(!strcmp(action,"catalogue-oracle"))status=catalogue_read_oracle(request,&before,root);
#endif
            else if(!strcmp(action,"nested-oracle")) {
                /* Read-only official Lua method lookup, independent of our C
                 * closure catalogue. No arbitrary caller-supplied source. */
                const char* prefix="local p=SV:getProject()\n"
                    "assert(p.getIndexInParent==nil)\n"
                    "assert(p:getTimeAxis().getIndexInParent==nil)\n"
                    "local e=SV:getMainEditor()\n"
                    "assert(e.getIndexInParent==nil)\n"
                    "assert(e:getNavigation().getIndexInParent==nil)\n"
                    "assert(e:getSelection().getIndexInParent==nil)\n"
                    "local a=SV:getArrangement()\n"
                    "assert(a.getIndexInParent==nil)\n"
                    "assert(a:getSelection().getIndexInParent==nil)\n"
                    "assert(SV:getPlayback().getIndexInParent==nil)\n"
                    "local m=p:getTrack(1):getMixer()\n"
                    "local r=p:getTrack(7):getGroupReference(2):getTarget():getNote(1):getRetakes()\n"
                    "assert(m.getIndexInParent~=nil)\n"
                    "assert(r.getIndexInParent~=nil)\n"
                    "assert(type(m:getIndexInParent())=='number')\n"
                    "assert(type(r:getIndexInParent())=='number')\n"
                    "f:write(string.format('m=%.0f\\nr=%.0f\\n',m:getIndexInParent(),r:getIndexInParent()))\n";
                const char* output_path=yyjson_get_str(yyjson_obj_get(request,"nestedOutput"));
                const char* allowed="E:/Github/SV2/captures/revalidation-20261020/nested-bindings/";
                bool path_valid=output_path&&!strncmp(output_path,allowed,strlen(allowed))&&!strstr(output_path,"..")&&strlen(output_path)<512;
                if(path_valid)for(const unsigned char* p=(const unsigned char*)output_path;*p;p++)if(*p<32||*p>126||*p==']'||*p=='\\')path_valid=false;
                char source[3072];int n=path_valid?snprintf(source,sizeof(source),"local f=assert(io.open([[%s]],'wb'))\nlocal ok,e=pcall(function()\n%s",output_path,prefix):-1;
                yyjson_val* expected=yyjson_obj_get(request,"nestedExpected");
                bool valid=path_valid&&(!expected||(yyjson_is_arr(expected)&&yyjson_arr_size(expected)==2&&yyjson_is_int(yyjson_arr_get(expected,0))&&yyjson_is_int(yyjson_arr_get(expected,1))));
                if(valid&&expected)n+=snprintf(source+n,sizeof(source)-(size_t)n,
                    "assert(m:getIndexInParent()==%lld)\nassert(r:getIndexInParent()==%lld)\n",
                    (long long)yyjson_get_sint(yyjson_arr_get(expected,0)),(long long)yyjson_get_sint(yyjson_arr_get(expected,1)));
                if(valid&&n>=0&&(size_t)n<sizeof(source))n+=snprintf(source+n,sizeof(source)-(size_t)n,"end)\nf:write(ok and 'ok' or tostring(e));assert(f:close());assert(ok,tostring(e))\n");
                if(!valid||n<0||(size_t)n>=sizeof(source))status=SV_ERR_INVALID_ARG;
                else {text(d,root,"nestedLuaSource",source);status=api_sv_session_eval(source);}
            }
#endif
#ifdef SV_PROBE_SELECTION_READS
            else if(!strcmp(action,"selection-reads"))status=selection_reads(&before,root);
#endif
#ifdef SV_PROBE_NOTE_SELECTION
            else if(!strcmp(action,"note-selection-transient"))status=note_selection_transient(&before,root);
#endif
#ifdef SV_PROBE_NOTE_RESIZE
            else if(!strcmp(action,"note-resize-read"))status=note_resize_read(&before,root);
            else if(!strcmp(action,"note-resize"))status=note_resize(&before,root);
            else if(!strcmp(action,"note-move-boundaries"))status=note_move_boundaries(&before,root);
#endif
#ifdef SV_PROBE_FX
            else if(!strcmp(action,"fx"))status=fx_write(request,&before,root);
            else if(!strcmp(action,"fx-public"))status=fx_public_request(request,&before,root);
#endif
#ifdef SV_PROBE_ATTRIBUTES
            else if(!strcmp(action,"attributes"))status=attr_admission(request,&before,root);
#endif
#ifdef SV_PROBE_PITCH_WRITES
            else if(!strcmp(action,"pitch-write"))status=pc_write_request(request,&before,root);
#endif
#ifdef SV_PROBE_ATTRIBUTE_WRITE
            else if(!strcmp(action,"attribute-write"))status=attr_write(request,&before,root);
            else if(!strcmp(action,"attribute-reject"))status=attr_reject(request,&before,root);
            else if(!strcmp(action,"attribute-detached"))status=attr_detached(request,&before,root);
            else if(!strcmp(action,"attribute-pending"))status=attr_pending(request,&before,root);
#ifdef SV_PROBE_SCALE
            else if(!strcmp(action,"scale"))status=scale_request(request,&before,root);
#endif
#endif
#ifdef SV_PROBE_NOTES
            else if(!strcmp(action,"note"))status=note_write(request,&before,root);
#endif
#ifdef SV_PROBE_MIXER
            else if(!strcmp(action,"mixer"))status=mixer_write(request,&before,root);
#endif
#ifdef SV_PROBE_NAMES
            else if(!strcmp(action,"name"))status=name_write(request,&before,root);
#endif
#ifdef SV_PROBE_PLAYBACK
            else if(!strcmp(action,"seek"))status=playback_seek_request(request,&before,root);
            else if(!strcmp(action,"seed"))status=playback_seed_request(request,&before,root);
            else if(!strcmp(action,"control"))status=playback_control_request(request,&before,root);
#endif
            else status=SV_OK;
        }
    }
    bool observed=ready&&api_sv_run_on_main_thread(snapshot_main,&after)&&after.valid;
    if(explicit_session&&!before.active&&observed&&after.active) {
        if(!api_sv_run_on_main_thread(finish_main,&after))cleanup=SV_ERR_NOT_READY;
        else cleanup=after.status;
    }
    yyjson_mut_obj_add_bool(d,root,"snapshotValid",ready&&observed);
    yyjson_mut_obj_add_int(d,root,"setupStatus",setup);
    yyjson_mut_obj_add_int(d,root,"status",status);
    yyjson_mut_obj_add_int(d,root,"cleanupStatus",cleanup);
    yyjson_mut_obj_add_uint(d,root,"guiAfter",after.gui);
    yyjson_mut_obj_add_val(d,root,"after",after.snapshot?after.snapshot:yyjson_mut_null(d));
#if defined(SV_PROBE_AUTOMATION) || defined(SV_PROBE_FX) || defined(SV_PROBE_ATTRIBUTE_WRITE) || defined(SV_PROBE_PITCH_READS) || defined(SV_PROBE_LIBRARY_READS)
    if(!api_sv_run_on_main_thread(probe_thunk_cache_clear_main,NULL))return 22;
#endif
    size_t length=0;char* payload=yyjson_mut_write(d,0,&length);
    bool saved=payload&&write_report(output,payload,length);
    free(payload);yyjson_mut_doc_free(d);yyjson_doc_free(input);free(data);
    return saved?0:21;
}
#else
#include <tlhelp32.h>
static uintptr_t module_base(DWORD pid,const wchar_t* name) {
    HANDLE modules=CreateToolhelp32Snapshot(TH32CS_SNAPMODULE|TH32CS_SNAPMODULE32,pid);
    if(modules==INVALID_HANDLE_VALUE)return 0;
    MODULEENTRY32W entry={.dwSize=sizeof(entry)};uintptr_t result=0;
    if(Module32FirstW(modules,&entry))do {
        if(!_wcsicmp(entry.szExePath,name)||!_wcsicmp(entry.szModule,name)){result=(uintptr_t)entry.modBaseAddr;break;}
    }while(Module32NextW(modules,&entry));
    CloseHandle(modules);return result;
}
static uintptr_t remote_kernel(DWORD pid,const char* name) {
    FARPROC proc=GetProcAddress(GetModuleHandleW(L"kernel32.dll"),name);HMODULE owner=NULL;
    if(!proc||!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,(LPCWSTR)(uintptr_t)proc,&owner))return 0;
    wchar_t path[32768];if(!GetModuleFileNameW(owner,path,32768))return 0;
    wchar_t* base=wcsrchr(path,L'\\');uintptr_t remote=module_base(pid,base?base+1:path);
    return remote?remote+(uintptr_t)proc-(uintptr_t)owner:0;
}
static bool invoke(HANDLE host,uintptr_t target,void* parameter,const char* stage,DWORD* code) {
    DWORD tid=0;HANDLE thread=CreateRemoteThread(host,NULL,0,(LPTHREAD_START_ROUTINE)target,parameter,0,&tid);
    if(!thread){printf("%s thread creation failed %lu\n",stage,GetLastError());return false;}
    printf("%s thread %lu\n",stage,tid);fflush(stdout);
    HANDLE handles[2]={host,thread};DWORD wait=WaitForMultipleObjects(2,handles,FALSE,30000);
    bool done=wait==WAIT_OBJECT_0+1&&GetExitCodeThread(thread,code);
    if(done)printf("%s terminal %lu\n",stage,*code);
    else {DWORD exit_code=STILL_ACTIVE;GetExitCodeProcess(host,&exit_code);printf("%s observation %lu host_exit %lu thread %lu\n",stage,wait,exit_code,tid);}
    CloseHandle(thread);fflush(stdout);return done;
}
static void* remote_text(HANDLE process,const wchar_t* text) {
    size_t size=(wcslen(text)+1)*sizeof(wchar_t);SIZE_T written=0;
    void* memory=VirtualAllocEx(process,NULL,size,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);
    if(memory&&(!WriteProcessMemory(process,memory,text,size,&written)||written!=size)){VirtualFreeEx(process,memory,0,MEM_RELEASE);return NULL;}
    return memory;
}
int wmain(int argc,wchar_t** argv) {
    if(argc!=6){fwprintf(stderr,L"usage: probe PID exact-exe creation-filetime DLL request-json\n");return 2;}
    DWORD pid=wcstoul(argv[1],NULL,10);uint64_t expected=_wcstoui64(argv[3],NULL,10);
    HANDLE host=OpenProcess(PROCESS_CREATE_THREAD|PROCESS_QUERY_INFORMATION|PROCESS_VM_OPERATION|PROCESS_VM_READ|PROCESS_VM_WRITE|SYNCHRONIZE,FALSE,pid);
    if(!host){printf("OpenProcess %lu\n",GetLastError());return 3;}
    wchar_t exe[32768];DWORD length=32768;FILETIME created,exited,kernel,user;
    bool identity=QueryFullProcessImageNameW(host,0,exe,&length)&&!_wcsicmp(exe,argv[2])&&GetProcessTimes(host,&created,&exited,&kernel,&user)&&
        (((uint64_t)created.dwHighDateTime<<32)|created.dwLowDateTime)==expected&&WaitForSingleObject(host,0)==WAIT_TIMEOUT;
    if(!identity){puts("exact process identity failed");CloseHandle(host);return 4;}
    if(module_base(pid,argv[4])){puts("probe already loaded; do not start another");CloseHandle(host);return 5;}
    uintptr_t loader=remote_kernel(pid,"LoadLibraryW"), unload=remote_kernel(pid,"FreeLibrary");
    HMODULE local=LoadLibraryExW(argv[4],NULL,DONT_RESOLVE_DLL_REFERENCES);
    FARPROC run=local?GetProcAddress(local,"sv_probe_run"):NULL;
    uintptr_t delta=run?(uintptr_t)run-(uintptr_t)local:0;
    if(local)FreeLibrary(local);
    if(!loader||!unload||!delta){puts("resolve loader/probe failed");CloseHandle(host);return 6;}
    void* dll=remote_text(host,argv[4]);DWORD code=0;
    bool loaded=dll&&invoke(host,loader,dll,"load",&code);
    if(loaded)VirtualFreeEx(host,dll,0,MEM_RELEASE);
    uintptr_t remote=loaded?module_base(pid,argv[4]):0;
    if(!remote){puts("remote probe missing; preserve thread evidence");CloseHandle(host);return 7;}
    void* request=remote_text(host,argv[5]);
    bool done=request&&invoke(host,remote+delta,request,"run",&code);
    if(done)VirtualFreeEx(host,request,0,MEM_RELEASE);
    if(!done){puts("run not terminal; retain module/argument and do not retry");CloseHandle(host);return 8;}
    DWORD unload_code=0;bool released=invoke(host,unload,(void*)remote,"unload",&unload_code)&&unload_code&&module_base(pid,argv[4])==0;
    CloseHandle(host);return code==0&&released?0:9;
}
#endif
