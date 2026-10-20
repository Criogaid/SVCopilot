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
static uintptr_t installed_manager;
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
#undef SV_VA_VOICE_DB_MANAGER_SLOT
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast)
#define SV_VA_REF_RESOLVE_DB_DESC ((uintptr_t)resolve)
#define SV_VA_JUCE_STRING_RELEASE ((uintptr_t)release)
#define SV_VA_VOICE_DB_MANAGER_SLOT ((uintptr_t)&installed_manager)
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
static void installed_inventory(void) {
    uintptr_t manager[32]={0},entries[3][(SV_DB_ENTRY_ACCESS_BYTES+7)/8]={{0}},
              versions[2][(SV_DB_VERSION_COMMON_BYTES+7)/8]={{0}};
    SvVoiceSharedPair pairs[3],local[2];
    SvVoiceArrayHeader header={(uintptr_t)pairs,3,3};
    SvVoiceVersionKey keys[2]={{201,'.',{0},0},{201,'b',{0},3}};
    const char* names[]={"Installed A","已安装声库"};
    uintptr_t language_texts[]={(uintptr_t)"japanese",(uintptr_t)"english"};
    SvVoiceArrayHeader languages={(uintptr_t)language_texts,2,2};
    LPCRITICAL_SECTION lock=(LPCRITICAL_SECTION)((char*)manager+SV_DB_MANAGER_FIELD_LOCK);
    InitializeCriticalSection(lock);
    manager[0]=SV_TAG_VOICE_DB_MANAGER;
    memcpy((char*)manager+SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header));
    for(int i=0;i<3;i++) {
        pairs[i]=(SvVoiceSharedPair){(uintptr_t)entries[i],(uintptr_t)&pairs[i]};
        if(i==2)continue; /* A catalogue record has no local version vector. */
        versions[i][0]=SV_TAG_DB_VERSION_NATIVE;
        *(uintptr_t*)((char*)versions[i]+SV_DB_VERSION_FIELD_NAME)=(uintptr_t)names[i];
        memcpy((char*)versions[i]+SV_DB_VERSION_FIELD_VERSION,&keys[i],sizeof(keys[i]));
        *((char*)versions[i]+SV_DB_VERSION_FIELD_INITIALIZED)=1;
        local[i]=(SvVoiceSharedPair){(uintptr_t)versions[i],(uintptr_t)&local[i]};
        SvVoiceVersionVector vector={(uintptr_t)&local[i],(uintptr_t)(&local[i]+1),(uintptr_t)(&local[i]+1)};
        memcpy((char*)entries[i]+SV_DB_ENTRY_FIELD_VERSIONS,&vector,sizeof(vector));
        memcpy((char*)entries[i]+SV_DB_ENTRY_FIELD_PREFERRED,&keys[i],sizeof(keys[i]));
        *(uintptr_t*)((char*)entries[i]+SV_DB_ENTRY_FIELD_VENDOR)=(uintptr_t)"Vendor";
        *(uintptr_t*)((char*)entries[i]+SV_DB_ENTRY_FIELD_PITCH_RANGE)=(uintptr_t)(i?"":"B3 - B4");
        if(!i)memcpy((char*)entries[i]+SV_DB_ENTRY_FIELD_LANGUAGES,&languages,sizeof(languages));
    }
    installed_manager=(uintptr_t)manager;
    sv_singer_info_t out[4],saved[4];memset(out,0xA5,sizeof(out));memcpy(saved,out,sizeof(out));
    CHECK(sv_singers_get_installed_count()==2);
    CHECK(sv_singers_scan_installed(NULL,1)==SV_ERR_NULL_PTR);
    CHECK(sv_singers_scan_installed(out,0)==SV_ERR_INVALID_ARG);
    CHECK(sv_singers_scan_installed(out,1)==SV_ERR_OUT_OF_RANGE&&!memcmp(out,saved,sizeof(out)));
    CHECK(sv_singers_scan_installed(out,4)==2);
    CHECK(!strcmp(out[0].name,names[0])&&!strcmp(out[1].name,names[1]));
    CHECK(!strcmp(out[0].version,"201")&&!strcmp(out[1].version,"201b3"));
    CHECK(!strcmp(out[0].vendor,"Vendor")&&!strcmp(out[0].vdbUri,names[0]));
    CHECK(!strcmp(out[0].language,"japanese,english")&&!strcmp(out[0].pitchRange,"B3 - B4"));
    CHECK(!out[1].language[0]&&!out[1].pitchRange[0]&&!memcmp(out+2,saved+2,2*sizeof(*out)));
    memset(out,0xA5,sizeof(out));
    language_texts[1]=(uintptr_t)"a-language-name-that-does-not-fit";
    CHECK(sv_singers_scan_installed(out,4)==SV_ERR_UNSUPPORTED&&!memcmp(out,saved,sizeof(out)));
    language_texts[1]=(uintptr_t)"english";
    SvVoiceArrayHeader malformed=languages;malformed.count=3;
    memcpy((char*)entries[0]+SV_DB_ENTRY_FIELD_LANGUAGES,&malformed,sizeof(malformed));
    CHECK(sv_singers_scan_installed(out,4)==SV_ERR_NOT_READY&&!memcmp(out,saved,sizeof(out)));
    memcpy((char*)entries[0]+SV_DB_ENTRY_FIELD_LANGUAGES,&languages,sizeof(languages));
    *((char*)versions[1]+SV_DB_VERSION_FIELD_INITIALIZED)=0;
    CHECK(sv_singers_scan_installed(out,4)==SV_ERR_NOT_READY&&!memcmp(out,saved,sizeof(out)));
    *((char*)versions[1]+SV_DB_VERSION_FIELD_INITIALIZED)=1;
    SvVoiceVersionVector bad={(uintptr_t)&local[1],(uintptr_t)&local[1]+1,(uintptr_t)(&local[1]+1)};
    memcpy((char*)entries[1]+SV_DB_ENTRY_FIELD_VERSIONS,&bad,sizeof(bad));
    CHECK(sv_singers_scan_installed(out,4)==SV_ERR_NOT_READY&&!memcmp(out,saved,sizeof(out)));
    header.count=1;memcpy((char*)manager+SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header));
    memset(fields[0],'x',sizeof(fields[0]));
    *(uintptr_t*)((char*)versions[0]+SV_DB_VERSION_FIELD_NAME)=(uintptr_t)fields[0];
    CHECK(sv_singers_scan_installed(out,4)==SV_ERR_UNSUPPORTED&&!memcmp(out,saved,sizeof(out)));
    header.count=0;memcpy((char*)manager+SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header));
    CHECK(sv_singers_get_installed_count()==SV_ERR_NOT_READY);
    header.count=3;memcpy((char*)manager+SV_DB_MANAGER_FIELD_ENTRIES,&header,sizeof(header));
    for(int i=0;i<2;i++)memset((char*)entries[i]+SV_DB_ENTRY_FIELD_VERSIONS,0,sizeof(SvVoiceVersionVector));
    CHECK(sv_singers_get_installed_count()==0&&sv_singers_scan_installed(out,4)==0&&!memcmp(out,saved,sizeof(out)));
    CHECK(lock->RecursionCount==0);DeleteCriticalSection(lock);
    installed_manager=0;CHECK(sv_singers_get_installed_count()==SV_ERR_NOT_READY);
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
    installed_inventory();
    CHECK(!on_main);printf("Canonical voice/database boundary: %d failures\n",failures);return failures?1:0;
}
