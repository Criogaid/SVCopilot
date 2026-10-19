/* Compile the actual owner with host-boundary substitutes. No host process.
 * Exercise type adjustment, GUI-only access, bit-preserving defaults, bounded
 * protected text, descriptor ownership, errors and failure output stability. */
#include "sv_internal.h"
#include <stdio.h>
#include <string.h>

static int failures,dispatches,casts,resolves,releases,missing=-1;
static bool on_main,enabled=true,bad_return;
static uintptr_t track[256],reference[80],alias[4],wrong[4];
static void* last_ref;
static char fields[SV_DB_FIELDS][300],preset[300];
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); failures++; } } while (0)
static void* inline_ref(void) { return (char*)track+SV_TRACK_FIELD_MAIN_REF; }
static bool readable(const void* p,size_t n) { CHECK(on_main);return sv_memory_readable(p,n); }
static bool host(const void* p,size_t n) {
    CHECK(on_main && n==sizeof(uintptr_t));
    return p==track || p==reference || p==inline_ref() || p==alias || p==wrong;
}
static void* cast(void* p,int delta,const void* from,const void* to,int flags) {
    CHECK(on_main && !delta && !flags && (uintptr_t)from==SV_TD_NESTED_OBJECT);casts++;
    if ((uintptr_t)to==SV_TD_TRACK) return p==track || p==alias ? track : NULL;
    CHECK((uintptr_t)to==SV_TD_GROUP_REF);
    return p==reference || p==inline_ref() ? p : p==alias ? reference : NULL;
}
static uintptr_t* resolve(void* ref,uintptr_t* out) {
    CHECK(on_main && (ref==reference || ref==inline_ref()));resolves++;last_ref=ref;
    for(int i=0;i<SV_DB_FIELDS;i++)out[i]=i==missing?0:(uintptr_t)fields[i];
    return bad_return ? out+1 : out;
}
static void release(uintptr_t* slot) { CHECK(on_main && *slot);releases++; }
#undef SV_VA_DYNAMIC_CAST
#undef SV_VA_REF_RESOLVE_DB_DESC
#undef SV_VA_JUCE_STRING_RELEASE
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast)
#define SV_VA_REF_RESOLVE_DB_DESC ((uintptr_t)resolve)
#define SV_VA_JUCE_STRING_RELEASE ((uintptr_t)release)
#define sv_memory_readable readable
#define sv_is_host_object host
#include "../backend/live/sv_voice.c"

bool sv_run_on_main_thread(void (*callback)(void*),void* parameter) {
    dispatches++;if(!enabled)return false;
    CHECK(!on_main);on_main=true;callback(parameter);on_main=false;return true;
}
static void init_ref(void* raw) {
    const size_t offsets[]={SV_REF_VOICE_LOUDNESS,SV_REF_VOICE_TENSION,SV_REF_VOICE_BREATHINESS,
        SV_REF_VOICE_GENDER,SV_REF_VOICE_TONE_SHIFT,SV_REF_VOICE_CONSONANT,SV_REF_VOICE_SPACING};
    const uint32_t values[]={0x7FC00000,0x80000000,0x3F000000,0xBF000000,0x7FC00000,0x7FC00000,0x3F333333};
    for(size_t i=0;i<7;i++)memcpy((char*)raw+offsets[i],&values[i],4);
    *(int32_t*)((char*)raw+SV_REF_VOICE_SINGERS)=1;
    *(uintptr_t*)((char*)raw+SV_REF_VOICE_PRESET)=(uintptr_t)preset;
}
static void reset(void) {
    memset(track,0,sizeof(track));memset(reference,0,sizeof(reference));memset(fields,0,sizeof(fields));memset(preset,0,sizeof(preset));
    strcpy(preset,"Customized");for(int i=0;i<SV_DB_FIELDS;i++)strcpy(fields[i],i==0?"Singer":"value");
    init_ref(reference);init_ref(inline_ref());resolves=releases=casts=dispatches=0;missing=-1;bad_return=false;enabled=true;
}
static void voice_failure(sv_error_t expected) {
    sv_voice_info_t out,previous;memset(&out,0xA5,sizeof(out));previous=out;
    CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,&out)==expected);
    CHECK(!memcmp(&out,&previous,sizeof(out)));
}
int main(void) {
    reset();sv_voice_info_t v;sv_database_desc_t db;
    CHECK(sv_group_ref_get_voice(NULL,&v)==SV_ERR_NULL_PTR);
    CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,NULL)==SV_ERR_NULL_PTR && !dispatches);
    CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,&v)==SV_OK);
    uint32_t value;memcpy(&value,&v.loudnessDb,4);CHECK(value==0x7FC00000);
    memcpy(&value,&v.tension,4);CHECK(value==0x80000000);
    CHECK(!strcmp(v.vocalMode,"Customized") && !strcmp(v.vdbUri,"Singer") && v.numSingers==1 && resolves==1 && releases==7);
    CHECK(sv_track_get_voice((sv_track_t*)alias,&v)==SV_OK && last_ref==inline_ref());
    CHECK(sv_group_ref_get_voice((sv_group_ref_t*)alias,&v)==SV_OK && last_ref==reference);
    CHECK(sv_track_get_database((sv_track_t*)track,&db)==SV_OK && last_ref==inline_ref() && !strcmp(db.name,"Singer"));
    CHECK(sv_group_ref_get_voice((sv_group_ref_t*)wrong,&v)==SV_ERR_INVALID_ARG);
    CHECK(sv_track_get_voice((sv_track_t*)reference,&v)==SV_ERR_INVALID_ARG);
    reset();enabled=false;voice_failure(SV_ERR_NOT_READY);CHECK(!casts && !resolves && !releases);
    reset();strcpy(preset,"\xe4\xb8\xad\xe6\x96\x87");CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,&v)==SV_OK && !strcmp(v.vocalMode,preset));
    reset();memset(preset,'x',32);voice_failure(SV_ERR_UNSUPPORTED);CHECK(!resolves && !releases);
    reset();strcpy(preset,"\xc0\xaf");voice_failure(SV_ERR_INTERNAL);CHECK(!resolves);
    reset();memset(fields[0],'n',64);CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,&v)==SV_OK && strlen(v.vdbUri)==64);
    memset(&db,0xA5,sizeof(db));sv_database_desc_t previous=db;CHECK(sv_group_ref_get_database((sv_group_ref_t*)reference,&db)==SV_ERR_UNSUPPORTED && !memcmp(&db,&previous,sizeof(db)) && releases==14);
    reset();memset(fields[0],'n',256);voice_failure(SV_ERR_UNSUPPORTED);CHECK(releases==7);
    reset();missing=3;voice_failure(SV_ERR_NOT_READY);CHECK(releases==6);
    reset();bad_return=true;voice_failure(SV_ERR_INTERNAL);CHECK(releases==7);
    reset();fields[2][0]=(char)0xFF;CHECK(sv_group_ref_get_database((sv_group_ref_t*)reference,&db)==SV_ERR_INTERNAL && releases==7);
    SYSTEM_INFO info;GetSystemInfo(&info);unsigned char* memory=VirtualAlloc(NULL,2*info.dwPageSize,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);CHECK(memory!=NULL);
    if(memory) {
        DWORD old;CHECK(VirtualProtect(memory+info.dwPageSize,info.dwPageSize,PAGE_NOACCESS,&old));
        reset();memory[info.dwPageSize-1]='a';*(uintptr_t*)((char*)reference+SV_REF_VOICE_PRESET)=(uintptr_t)(memory+info.dwPageSize-1);
        voice_failure(SV_ERR_NOT_READY);CHECK(!resolves);VirtualFree(memory,0,MEM_RELEASE);
    }
    reset();preset[0]=0;CHECK(sv_group_ref_get_voice((sv_group_ref_t*)reference,&v)==SV_OK && !v.vocalMode[0]);
    CHECK(!on_main);printf("Canonical voice/database boundary: %d failures\n",failures);return failures?1:0;
}
