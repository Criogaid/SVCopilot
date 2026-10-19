/* Complete production C++ owner + public C entrypoints, in a disposable
 * child with stub transport cores. No host attachment or audio proof. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "playback_control_native_fixture.h"
static int failures,checks,dispatches,casts,plays,pauses,caller_reads,begins,wires,finishes;
static bool on_main,dispatch_enabled=true,active;
static sv_error_t begin_error=SV_OK,wire_error=SV_OK,finish_error=SV_OK;
static uintptr_t table[16],object[64],alias[4],wrong[64],project[64],sample[3],sample_table[6],stream_table[12];
static unsigned char document[0x2800],stream[0xE8534],wrapper[0x1E8];
static unsigned char init_context[0x1E0];
static void* adjusted=object;
void* g_sessionEnv;
static uintptr_t environment[24];
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
/* MinGW PE keeps some unrelated exported sections even with section GC.
 * Fail-on-use link stubs make accidental generic setter/undo entry visible. */
sv_project_t* sv_get_current_project(void){CHECK(false);return NULL;}
sv_error_t sv_project_new_undo_record(sv_project_t* p){(void)p;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_group_ref_get_database(sv_group_ref_t* p,sv_database_desc_t* d){(void)p;(void)d;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_automation_get_point(sv_automation_t* p,int i,sv_auto_point_t* d){(void)p;(void)i;(void)d;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t host_created_note_discard(sv_note_t* p){(void)p;CHECK(false);return SV_ERR_INTERNAL;}
int sv_note_group_get_num_notes_direct(sv_note_group_t* p){(void)p;CHECK(false);return -1;}
sv_error_t host_automation_validate_value(sv_automation_t* p,double d){(void)p;(void)d;CHECK(false);return SV_ERR_INTERNAL;}
int32_t sv_thunk_number_value(const SvThunkVar* v){(void)v;CHECK(false);return 0;}
sv_error_t sv_thunk_wrap_object(SvThunkVar* v,void* p){(void)v;(void)p;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_thunk_native_release(SvThunkVar* v){(void)v;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_thunk_invoke(const void* t,const SvThunkVar* s,const SvThunkVar* a,int n,SvThunkVar* r){(void)t;(void)s;(void)a;(void)n;(void)r;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_thunk_invoke_object_method(const void* t,void* s,void* a,SvThunkVar* r){(void)t;(void)s;(void)a;(void)r;CHECK(false);return SV_ERR_INTERNAL;}
sv_error_t sv_thunk_invoke_voice_fields(const void* t,const SvThunkVar* s,const sv_voice_info_t* v,uint32_t m,SvThunkVar* r){(void)t;(void)s;(void)v;(void)m;(void)r;CHECK(false);return SV_ERR_INTERNAL;}
bool control_test_readable(const void* pointer,size_t bytes){if(!on_main)caller_reads++;return sv_memory_readable(pointer,bytes);}
bool control_test_host_object(const void* pointer,size_t bytes){if(!on_main)caller_reads++;return sv_is_host_object(pointer,bytes);}
bool sv_run_on_main_thread(void(*callback)(void*),void* argument){
    dispatches++;if(!dispatch_enabled)return false;
    bool previous=on_main;on_main=true;callback(argument);on_main=previous;return true;
}
bool sv_session_is_active(void){CHECK(on_main);return active;}
sv_error_t sv_session_begin(void){CHECK(on_main);begins++;if(begin_error!=SV_OK)return begin_error;active=true;g_sessionEnv=environment;return SV_OK;}
sv_error_t sv_session_wire(void){CHECK(on_main);wires++;if(wire_error==SV_OK)environment[1]=(uintptr_t)document;return wire_error;}
sv_error_t sv_session_finish(void){CHECK(on_main&&active);finishes++;active=false;return finish_error;}
static void* host_cast(void* pointer,int delta,const void* source,const void* target,int flags){
    CHECK(on_main&&!delta&&!flags);casts++;
    if((uintptr_t)target==SV_TD_PLAYBACK){CHECK((uintptr_t)source==SV_TD_NESTED_OBJECT);return pointer==object||pointer==alias?adjusted:NULL;}
    CHECK((uintptr_t)source==SV_TD_PARENT_OBJECT&&(uintptr_t)target==SV_TD_DOCUMENT_ROOT);
    return pointer==document?document:NULL;
}
static void host_play(void* pointer,uint8_t mode){CHECK(on_main&&mode==0&&pointer==adjusted);plays++;}
static void host_pause(void* pointer){CHECK(on_main&&pointer==adjusted);pauses++;}
static void unused_virtual(void){CHECK(false);}
static double loop_seconds(void* axis,int64_t blick){CHECK(on_main&&axis==(char*)project+0x48);return (double)blick/705600000.0*0.375;}
static void map_stub(uintptr_t address,uintptr_t function){
    void* page=(void*)(address&~(uintptr_t)65535);MEMORY_BASIC_INFORMATION info;
    CHECK(VirtualQuery(page,&info,sizeof(info))==sizeof(info));
    if(info.State==MEM_FREE)CHECK(VirtualAlloc(page,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE)==page);
    DWORD previous;CHECK(VirtualProtect(page,65536,PAGE_EXECUTE_READWRITE,&previous));
    unsigned char jump[12]={0x48,0xb8};memcpy(jump+2,&function,sizeof(function));jump[10]=0xff;jump[11]=0xe0;
    memcpy((void*)address,jump,sizeof(jump));CHECK(FlushInstructionCache(GetCurrentProcess(),(void*)address,sizeof(jump)));
}
#include "playback_controls_under_test.c"
static void state(int32_t value){memcpy((char*)object+0x90,&value,sizeof(value));}
static void reset(void){
    memset(object,0,sizeof(object));memset(project,0,sizeof(project));memset(document,0,sizeof(document));
    memset(stream,0,sizeof(stream));memset(sample,0,sizeof(sample));memset(environment,0,sizeof(environment));
    object[0]=alias[0]=wrong[0]=project[0]=(uintptr_t)table;*(uintptr_t*)document=(uintptr_t)table;
    object[0x28/8]=(uintptr_t)document;*(void**)(document+0x2718)=project;
    *(int32_t*)(document+0x22f8)=0x20000011;*(int32_t*)((char*)project+0xcc)=2;
    object[0x98/8]=(uintptr_t)stream;object[0xa0/8]=(uintptr_t)sample;state(4);
    *(int32_t*)((char*)object+0xb0)=441;*(int32_t*)((char*)object+0xb4)=44100;*(int32_t*)((char*)object+0xb8)=2;
    *(uintptr_t*)stream=(uintptr_t)stream_table;*(int32_t*)(stream+0x10)=480;*(int32_t*)(stream+0x14)=48000;
    sample[0]=(uintptr_t)sample_table;sample[1]=(uintptr_t)stream;
    for(size_t i=0;i<6;i++)sample_table[i]=(uintptr_t)unused_virtual;
    for(size_t i=0;i<12;i++)stream_table[i]=(uintptr_t)unused_virtual;
    sample_table[4]=SV_VA_PLAYBACK_SAMPLE_SET_POSITION;stream_table[4]=SV_VA_PLAYBACK_STREAM_SET_POSITION;
    sample_table[1]=SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT;sample_table[5]=SV_VA_PLAYBACK_SAMPLE_GET_POSITION;
    stream_table[1]=SV_VA_PLAYBACK_STREAM_AUDIO_INIT;stream_table[9]=SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL;
    stream_table[10]=SV_VA_PLAYBACK_STREAM_STOP_CONTROL;stream_table[11]=SV_VA_PLAYBACK_STREAM_RESUME_CONTROL;
    *(void**)(stream+8)=init_context;
    *(uintptr_t*)(stream+0x74190)=(uintptr_t)sample_table;
    *(uintptr_t*)(stream+0xe8490)=(uintptr_t)sample_table;
    adjusted=object;active=false;g_sessionEnv=NULL;begin_error=wire_error=finish_error=SV_OK;
}
static void expect_reject(bool play,sv_error_t error){
    int p=plays,q=pauses,b=begins,f=finishes;
    CHECK((play?sv_playback_play((void*)alias):sv_playback_pause((void*)alias))==error);
    CHECK(p==plays&&q==pauses&&b==begins&&f==finishes);
}
int main(void){
    map_stub(SV_VA_DYNAMIC_CAST,(uintptr_t)host_cast);
    map_stub(SV_VA_PLAYBACK_PLAY_NATIVE,(uintptr_t)host_play);map_stub(SV_VA_PLAYBACK_PAUSE_NATIVE,(uintptr_t)host_pause);
    map_stub(SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE,(uintptr_t)loop_seconds);
    map_stub(SV_VA_PLAYBACK_SAMPLE_SET_POSITION,(uintptr_t)unused_virtual);map_stub(SV_VA_PLAYBACK_STREAM_SET_POSITION,(uintptr_t)unused_virtual);
    map_stub(SV_VA_PLAYBACK_STREAM_PREPARE_CONTROL,(uintptr_t)unused_virtual);map_stub(SV_VA_PLAYBACK_STREAM_STOP_CONTROL,(uintptr_t)unused_virtual);
    map_stub(SV_VA_PLAYBACK_STREAM_RESUME_CONTROL,(uintptr_t)unused_virtual);
    map_stub(SV_VA_PLAYBACK_SAMPLE_AUDIO_INIT,(uintptr_t)unused_virtual);map_stub(SV_VA_PLAYBACK_STREAM_AUDIO_INIT,(uintptr_t)unused_virtual);
    map_stub(SV_VA_PLAYBACK_SAMPLE_GET_POSITION,(uintptr_t)unused_virtual);
    reset();CHECK(sv_playback_play(NULL)==SV_ERR_NULL_PTR&&sv_playback_pause(NULL)==SV_ERR_NULL_PTR);
    CHECK(dispatches==0&&plays==0&&pauses==0);
    CHECK(sv_playback_play((void*)wrong)==SV_ERR_INVALID_ARG&&sv_playback_pause((void*)wrong)==SV_ERR_INVALID_ARG);
    CHECK(plays==0&&pauses==0);
    object[0x98/8]=0;int c=casts;CHECK(sv_playback_play((void*)alias)==SV_OK&&casts==c+1&&plays==1);
    object[0x98/8]=1;object[0xa0/8]=1;object[0x28/8]=1;
    c=casts;CHECK(sv_playback_pause((void*)alias)==SV_OK&&casts==c+1&&pauses==1);CHECK(begins==0&&finishes==0);
    *((unsigned char*)object+0x95)=1;CHECK(sv_playback_pause((void*)alias)==SV_OK&&pauses==2&&begins==0);
    dispatch_enabled=false;c=casts;int p=plays,q=pauses;
    CHECK(sv_playback_play((void*)1)==SV_ERR_NOT_READY&&sv_playback_pause((void*)1)==SV_ERR_NOT_READY);
    CHECK(casts==c&&plays==p&&pauses==q);dispatch_enabled=true;
    reset();c=casts;p=plays;CHECK(sv_playback_play((void*)alias)==SV_OK&&plays==p+1&&casts==c+2);
    CHECK(begins==1&&wires==1&&finishes==1&&!active);
    unsigned char saved[sizeof(object)];memcpy(saved,object,sizeof(saved));
    CHECK(sv_playback_play((void*)alias)==SV_OK);CHECK(memcmp(saved,object,sizeof(saved))==0);
    reset();active=true;environment[1]=(uintptr_t)document;int f=finishes;
    CHECK(sv_playback_play((void*)alias)==SV_OK&&active&&finishes==f);
    reset();begin_error=SV_ERR_INTERNAL;p=plays;CHECK(sv_playback_play((void*)alias)==SV_ERR_INTERNAL&&plays==p);
    reset();wire_error=SV_ERR_INVALID_ARG;finish_error=SV_ERR_INTERNAL;f=finishes;p=plays;
    CHECK(sv_playback_play((void*)alias)==SV_ERR_INVALID_ARG&&plays==p&&finishes==f+1&&!active);
    reset();finish_error=SV_ERR_INTERNAL;p=plays;CHECK(sv_playback_play((void*)alias)==SV_ERR_INTERNAL&&plays==p+1);
    reset();active=true;wire_error=SV_ERR_INTERNAL;f=finishes;p=plays;
    CHECK(sv_playback_play((void*)alias)==SV_ERR_INTERNAL&&active&&finishes==f&&plays==p);
    reset();object[0x28/8]=(uintptr_t)object;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(void**)(document+0x28)=object;expect_reject(true,SV_ERR_NOT_READY);
    reset();object[0x28/8]=1;expect_reject(true,SV_ERR_NOT_READY);
    reset();object[0x28/8]=(uintptr_t)wrong;expect_reject(true,SV_ERR_NOT_READY);
    uintptr_t chain[80][6]={0};reset();for(int i=0;i<80;i++){chain[i][0]=(uintptr_t)table;chain[i][5]=(uintptr_t)(i==79?(void*)document:(void*)chain[i+1]);}
    object[5]=(uintptr_t)chain;CHECK(sv_playback_play((void*)alias)==SV_OK);
    reset();*(void**)(document+0x2718)=NULL;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(int32_t*)((char*)object+0xb4)=0;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(int32_t*)(stream+0x14)=0;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(int32_t*)((char*)object+0xb0)=0;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(int32_t*)((char*)object+0xb0)=INT32_MAX;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(int32_t*)(document+0x22f8)=0x20000022;*(int32_t*)((char*)project+0xcc)=INT32_MAX;expect_reject(true,SV_ERR_NOT_READY);
    const int32_t selectors[]={0x10000012,0x20000012,0x10000022,0x20000022,0x10000011,0x10000021,0x20000011,0x20000021,0};
    for(size_t i=0;i<sizeof(selectors)/sizeof(*selectors);i++){reset();*(int32_t*)(document+0x22f8)=selectors[i];CHECK(sv_playback_play((void*)alias)==SV_OK);}
    reset();*(int32_t*)((char*)object+0xb4)=48000;CHECK(sv_playback_play((void*)alias)==SV_OK);
    reset();*(double*)((char*)object+0x60)=INFINITY;expect_reject(true,SV_ERR_NOT_READY);
    reset();sample[1]=(uintptr_t)wrong;expect_reject(true,SV_ERR_NOT_READY);
    reset();sample_table[1]=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    reset();stream_table[1]=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    reset();*(void**)(stream+8)=(void*)1;expect_reject(true,SV_ERR_NOT_READY);
    reset();sample_table[1]=(uintptr_t)unused_virtual;CHECK(sv_playback_play((void*)alias)==SV_OK);
    reset();stream_table[9]=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    reset();object[0xa8/8]=1;expect_reject(true,SV_ERR_NOT_READY);
    reset();object[0xa8/8]=(uintptr_t)wrapper;*(uintptr_t*)wrapper=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    map_stub(SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE,(uintptr_t)unused_virtual);
    ((uintptr_t*)SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE)[0]=(uintptr_t)unused_virtual;
    ((uintptr_t*)SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE)[1]=(uintptr_t)unused_virtual;
    reset();object[0xa8/8]=(uintptr_t)wrapper;*(uintptr_t*)wrapper=SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE;*(void**)(wrapper+8)=sample;
    CHECK(sv_playback_play((void*)alias)==SV_OK);
    stream_table[11]=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    stream_table[11]=SV_VA_PLAYBACK_STREAM_RESUME_CONTROL;
    *(int32_t*)((char*)object+0xb8)=1;CHECK(sv_playback_play((void*)alias)==SV_OK); /* replacement */
    ((uintptr_t*)SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE)[0]=(uintptr_t)table;expect_reject(true,SV_ERR_NOT_READY);
    ((uintptr_t*)SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE)[0]=(uintptr_t)unused_virtual;
    reset();state(0);CHECK(sv_playback_pause((void*)alias)==SV_OK);
    reset();state(0);*((unsigned char*)object+0x95)=1;CHECK(sv_playback_pause((void*)alias)==SV_OK);
    reset();state(0);*((unsigned char*)object+0x95)=1;object[0x98/8]=0;CHECK(sv_playback_pause((void*)alias)==SV_OK);
    reset();state(0);object[0x98/8]=0;expect_reject(false,SV_ERR_NOT_READY);
    reset();state(0);stream_table[10]=(uintptr_t)table;expect_reject(false,SV_ERR_NOT_READY);
    reset();state(0);*((unsigned char*)object+0x95)=1;sample_table[5]=(uintptr_t)table;expect_reject(false,SV_ERR_NOT_READY);
    reset();state(0);CHECK(sv_playback_play((void*)alias)==SV_OK);
    reset();state(0);*((unsigned char*)object+0x78)=1;sample_table[5]=(uintptr_t)table;
    expect_reject(true,SV_ERR_NOT_READY); /* play clears override before getHead */
    reset();state(3);*((unsigned char*)object+0x94)=1;*(int64_t*)((char*)object+0x80)=705600000;
    CHECK(sv_playback_play((void*)alias)==SV_OK);
    unsigned char* memory=VirtualAlloc(NULL,8192,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);CHECK(memory!=NULL);
    if(memory){
        DWORD previous;CHECK(VirtualProtect(memory+4096,4096,PAGE_NOACCESS,&previous));
        reset();adjusted=memory+4096-0x94;*(uintptr_t*)adjusted=(uintptr_t)table;
        expect_reject(true,SV_ERR_INVALID_ARG);expect_reject(false,SV_ERR_INVALID_ARG);
        reset();sample[0]=(uintptr_t)(memory+4096-4*sizeof(uintptr_t));expect_reject(true,SV_ERR_NOT_READY);
        CHECK(VirtualFree(memory,0,MEM_RELEASE));
    }
    CHECK(caller_reads==0);
    int native_cases=0;
    if(!failures){
        /* Unmodified byte-checked cores only in this child. These branches
         * do not reach allocators, events, stream methods or audio code. */
        memcpy((void*)SV_VA_PLAYBACK_PLAY_NATIVE,native_play_bytes,sizeof(native_play_bytes));
        memcpy((void*)SV_VA_PLAYBACK_PAUSE_NATIVE,native_pause_bytes,sizeof(native_pause_bytes));
        memcpy((void*)native_fallback_address,native_fallback_bytes,sizeof(native_fallback_bytes));
        CHECK(FlushInstructionCache(GetCurrentProcess(),NULL,0));
        reset();object[0x98/8]=0;object[5]=1;p=plays;int b=begins;f=finishes;
        CHECK(sv_playback_play((void*)alias)==SV_OK);native_cases++;
        CHECK(plays==p&&begins==b&&finishes==f);
        object[0x98/8]=1;object[0xa0/8]=1;q=pauses;
        CHECK(sv_playback_pause((void*)alias)==SV_OK);native_cases++;
        *((unsigned char*)object+0x95)=1;
        CHECK(sv_playback_pause((void*)alias)==SV_OK);native_cases++;
        CHECK(pauses==q&&begins==b&&finishes==f);
    }
    printf("Playback control production admission: %d failures; %d checks; %d casts; %d play/%d pause stub calls; %d caller reads; sessions %d/%d/%d; %d original-byte no-op cases\n",failures,checks,casts,plays,pauses,caller_reads,begins,wires,finishes,native_cases);
    return failures?1:0;
}
