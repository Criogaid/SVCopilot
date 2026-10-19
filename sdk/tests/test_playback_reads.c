/* Actual getters/GUI owner; all fixtures and mapped stubs live only here.
 * Diagnostic offsets below are snapshots of playback-v1/static-v1, not a
 * second runtime ABI owner. This verifies admission, not native head math. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <math.h>
#include "playback_native_fixture.h"
static int failures,dispatches,casts,heads;
static bool on_main,enabled=true;
static uintptr_t table[16],object[32],alias[4],wrong[32],stream[8],sample[3],methods[6];
static void* adjusted=object;
static int64_t sample_position;
#define CHECK(c) do{if(!(c)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failures++;}}while(0)
bool sv_run_on_main_thread(void(*callback)(void*),void* argument){
    dispatches++;if(!enabled)return false;
    bool old=on_main;on_main=true;callback(argument);on_main=old;return true;
}
static void* cast(void* value,int delta,const void* source,const void* target,int flags){
    CHECK(on_main&&!delta&&!flags&&(uintptr_t)source==SV_TD_NESTED_OBJECT&&(uintptr_t)target==SV_TD_PLAYBACK);casts++;
    return value==object||value==alias?adjusted:NULL;
}
static double head(void* value){CHECK(on_main&&value==adjusted);heads++;return 12.5;}
static int64_t samples(void* value){CHECK(on_main&&value==sample);return sample_position;}
static void map(uintptr_t address,uintptr_t function){
    void* page=(void*)(address&~(uintptr_t)65535);MEMORY_BASIC_INFORMATION info;
    CHECK(VirtualQuery(page,&info,sizeof(info))==sizeof(info));
    if(info.State==MEM_FREE)CHECK(VirtualAlloc(page,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE)==page);
    DWORD old;CHECK(VirtualProtect(page,65536,PAGE_EXECUTE_READWRITE,&old));
    unsigned char jump[12]={0x48,0xb8};memcpy(jump+2,&function,8);jump[10]=0xff;jump[11]=0xe0;
    memcpy((void*)address,jump,sizeof(jump));CHECK(FlushInstructionCache(GetCurrentProcess(),(void*)address,sizeof(jump)));
}
#include "playback_reads_under_test.c"
static void rejected_head(const char* label){
    int before=heads,d=dispatches;CHECK(sv_playback_get_playhead((void*)alias)==0.0);
    CHECK(heads==before&&dispatches==d+1);(void)label;
}
int main(void){
    map(SV_VA_DYNAMIC_CAST,(uintptr_t)cast);map(SV_VA_PLAYBACK_HEAD_NATIVE,(uintptr_t)head);
    object[0]=alias[0]=wrong[0]=(uintptr_t)table;
    const int32_t raw[]={INT32_MIN,-1,0,1,2,3,4,INT32_MAX};
    for(size_t i=0;i<sizeof(raw)/sizeof(*raw);i++){
        *(int32_t*)((char*)object+0x90)=raw[i];int d=dispatches,c=casts;
        sv_playback_status_t expected=raw[i]==0?SV_PLAYBACK_PLAYING:raw[i]==3?SV_PLAYBACK_LOOPING:SV_PLAYBACK_STOPPED;
        CHECK(sv_playback_get_status((void*)object)==expected&&dispatches==d+1&&casts==c+1);
        CHECK(sv_playback_get_status((void*)alias)==expected);
    }
    CHECK(sv_playback_get_status((void*)wrong)==SV_PLAYBACK_STOPPED);
    CHECK(sv_playback_get_playhead((void*)wrong)==0.0);
    CHECK(sv_playback_get_status(NULL)==SV_PLAYBACK_STOPPED&&sv_playback_get_playhead(NULL)==0.0);
    enabled=false;int d=dispatches,h=heads,c=casts;
    CHECK(sv_playback_get_status((void*)1)==SV_PLAYBACK_STOPPED&&sv_playback_get_playhead((void*)1)==0.0);
    CHECK(dispatches==d+2&&heads==h&&casts==c);enabled=true;
    *(int32_t*)((char*)object+0x90)=0;
    *(void**)((char*)object+0x98)=NULL;
    CHECK(sv_playback_get_playhead((void*)alias)==12.5);
    *(void**)((char*)object+0x98)=(void*)1;
    *(void**)((char*)object+0xa0)=(void*)1;
    rejected_head("unreadable stream");
    *(int32_t*)((char*)object+0x90)=4;
    rejected_head("paused still eagerly reads stream rate");
    *(void**)((char*)object+0x98)=stream;
    CHECK(sv_playback_get_playhead((void*)alias)==12.5); /* paused skips sample interface only */
    *(int32_t*)((char*)object+0x90)=0;*((unsigned char*)object+0x78)=1;
    CHECK(sv_playback_get_playhead((void*)alias)==12.5); /* override skips dependencies */
    *((unsigned char*)object+0x78)=0;
    *(void**)((char*)object+0x98)=stream;*(int32_t*)((char*)stream+0x14)=48000;
    rejected_head("unreadable interface");
    *(void**)((char*)object+0xa0)=sample;sample[0]=0;rejected_head("NULL sample vtable");
    sample[0]=(uintptr_t)methods;methods[5]=1;rejected_head("unreadable sample method");
    methods[5]=(uintptr_t)table;rejected_head("nonexecutable sample method");
    methods[5]=(uintptr_t)samples;
    CHECK(sv_playback_get_playhead((void*)alias)==12.5);
    *(int32_t*)((char*)stream+0x14)=0;
    CHECK(sv_playback_get_playhead((void*)alias)==12.5); /* no invented rate clamp */
    unsigned char* pages=VirtualAlloc(NULL,8192,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);CHECK(pages!=NULL);
    if(pages){
        DWORD previous;CHECK(VirtualProtect(pages+4096,4096,PAGE_NOACCESS,&previous));
        adjusted=pages+4096-0x90;memcpy(adjusted,object,sizeof(uintptr_t));
        CHECK(sv_playback_get_status((void*)alias)==SV_PLAYBACK_STOPPED);
        adjusted=pages+4096-0x94;memcpy(adjusted,object,sizeof(uintptr_t));
        *(int32_t*)((char*)adjusted+0x90)=3;
        CHECK(sv_playback_get_status((void*)alias)==SV_PLAYBACK_LOOPING);
        rejected_head("adjusted head span crosses page");adjusted=object;
        *(void**)((char*)object+0x98)=pages+4096-0x14;rejected_head("stream rate crosses page");
        *(void**)((char*)object+0x98)=stream;
        sample[0]=(uintptr_t)(pages+4096-5*sizeof(uintptr_t));rejected_head("method slot crosses page");
        sample[0]=(uintptr_t)methods;
        map(SV_VA_PLAYBACK_SAMPLE_GET_POSITION,(uintptr_t)samples);
        methods[5]=SV_VA_PLAYBACK_SAMPLE_GET_POSITION;
        *(void**)((char*)object+0xa0)=pages+4096-0x10;
        *(uintptr_t*)(pages+4096-0x10)=(uintptr_t)methods;
        rejected_head("known leaf's int64 position crosses page");
        *(void**)((char*)object+0xa0)=sample;methods[5]=(uintptr_t)samples;
        CHECK(VirtualFree(pages,0,MEM_RELEASE));
    }
    int native_cases=0;
    if(!failures){
        /* Execute the unmodified, byte-checked native leaf in THIS child.
         * Its only indirect target is our samples fixture; no host exists. */
        memcpy((void*)SV_VA_PLAYBACK_HEAD_NATIVE,native_head_bytes,sizeof(native_head_bytes));
        CHECK(FlushInstructionCache(GetCurrentProcess(),(void*)SV_VA_PLAYBACK_HEAD_NATIVE,sizeof(native_head_bytes)));
        adjusted=object;sample[0]=(uintptr_t)methods;methods[5]=(uintptr_t)samples;
        *(void**)((char*)object+0xa0)=sample;
        *((unsigned char*)object+0x78)=1;*(double*)((char*)object+0x70)=-12.75;
        CHECK(sv_playback_get_playhead((void*)alias)==-12.75);native_cases++;
        *(double*)((char*)object+0x70)=-0.0;
        CHECK(signbit(sv_playback_get_playhead((void*)alias)));native_cases++;
        *((unsigned char*)object+0x78)=0;*(void**)((char*)object+0x98)=NULL;
        CHECK(sv_playback_get_playhead((void*)alias)==0.0);native_cases++;
        *(void**)((char*)object+0x98)=stream;*(int32_t*)((char*)object+0x90)=4;
        *(double*)((char*)object+0x68)=3.625;
        CHECK(sv_playback_get_playhead((void*)alias)==3.625);native_cases++;
        *(void**)((char*)object+0x98)=stream;*(int32_t*)((char*)object+0x90)=0;
        *(int32_t*)((char*)stream+0x14)=48000;
        const int64_t positions[]={0,1,-48001,INT64_C(1234567890123),INT64_C(9007199254740993)};
        for(size_t i=0;i<sizeof(positions)/sizeof(*positions);i++){
            sample_position=positions[i];double expected=(double)sample_position/48000.0;
            CHECK(sv_playback_get_playhead((void*)alias)==expected);native_cases++;
        }
        *(int32_t*)((char*)stream+0x14)=0;sample_position=1;
        CHECK(isinf(sv_playback_get_playhead((void*)alias)));native_cases++;
        sample_position=0;CHECK(isnan(sv_playback_get_playhead((void*)alias)));native_cases++;
    }
    printf("Playback production reads: %d failures; %d GUI casts; %d native head calls; %d real-byte cases\n",failures,casts,heads,native_cases);
    return failures?1:0;
}
