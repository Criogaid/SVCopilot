/* Actual live voice TU with controlled native boundaries. These tests prove
 * lock/owner/SDK publication rules, not the producer's real-host ABI. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if(!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++; } } while(0)
static int failures,dispatches,locks,unlocks,constructs,produces,releases,session_calls;
static bool on_main,locked,busy,dispatch_enabled,session_active;
static int ctor_failure,missing_field,oversized_field,invalid_field,unreadable_field;
static uintptr_t manager_slot,manager[32],entries[3][48],versions[3][32];
static SvVoiceSharedPair entry_pairs[3],version_pairs[3][2];
static SvVoiceArrayHeader inventory_header;
static uintptr_t native_slots;
static bool owner_live[SV_DB_FIELDS];
static char initial[SV_DB_FIELDS][8],produced[SV_DB_FIELDS][128];
static char names[3][64];
static int release_order[SV_DB_FIELDS];
static void* expected_version;
static const char* expected[SV_DB_FIELDS];
static const char* blocked;

static bool readable(const void* pointer,size_t size) {
    CHECK(on_main);
    uintptr_t p=(uintptr_t)pointer;
    if(!locked) {
        CHECK(pointer==&manager_slot||pointer==manager||
              pointer==(unsigned char*)manager+SV_DB_MANAGER_FIELD_LOCK);
    }
    if(blocked&&p>=(uintptr_t)blocked&&p<(uintptr_t)blocked+128)return false;
    return sv_memory_readable(pointer,size);
}
static BOOL enter_lock(LPCRITICAL_SECTION lock) {
    CHECK(on_main&&!locked&&lock==(LPCRITICAL_SECTION)((unsigned char*)manager+SV_DB_MANAGER_FIELD_LOCK));
    locks++;if(busy)return FALSE;locked=true;return TRUE;
}
static void leave_lock(LPCRITICAL_SECTION lock) {
    CHECK(on_main&&locked&&lock==(LPCRITICAL_SECTION)((unsigned char*)manager+SV_DB_MANAGER_FIELD_LOCK));
    for(int i=0;i<SV_DB_FIELDS;i++)CHECK(!owner_live[i]);
    locked=false;unlocks++;
}
static uintptr_t* construct(uintptr_t* slot,const char* text) {
    CHECK(on_main&&locked&&text&&!text[0]);
    const int i=constructs++;
    CHECK(i<SV_DB_FIELDS);
    if(!i)native_slots=(uintptr_t)slot;
    CHECK((uintptr_t)slot==native_slots+(size_t)i*sizeof(*slot));
    if(i==ctor_failure){*slot=0;return slot;}
    initial[i][0]=0;owner_live[i]=true;*slot=(uintptr_t)initial[i];
    return slot;
}
static void populate(void* version,uintptr_t* strings) {
    CHECK(on_main&&locked&&version==expected_version&&constructs==SV_DB_FIELDS);
    CHECK((uintptr_t)strings==native_slots);produces++;
    for(int i=0;i<SV_DB_FIELDS;i++) {
        CHECK(owner_live[i]&&strings[i]==(uintptr_t)initial[i]&&!initial[i][0]);
        strcpy(produced[i],expected[i]);
        if(i==oversized_field)memset(produced[i],'x',sizeof(produced[i]));
        if(i==invalid_field){produced[i][0]=(char)0xFF;produced[i][1]=0;}
        if(i==missing_field){strings[i]=0;owner_live[i]=false;}
        else strings[i]=(uintptr_t)produced[i];
        if(i==unreadable_field)blocked=produced[i];
    }
}
static void release(uintptr_t* slot) {
    CHECK(on_main&&locked&&(uintptr_t)slot>=native_slots&&
          (uintptr_t)slot<native_slots+SV_DB_FIELDS*sizeof(*slot));
    const int i=(int)(((uintptr_t)slot-native_slots)/sizeof(*slot));
    CHECK(owner_live[i]&&(*slot==(uintptr_t)initial[i]||*slot==(uintptr_t)produced[i]));
    release_order[releases++]=i;owner_live[i]=false;
    memset(initial[i],0xDD,sizeof(initial[i]));memset(produced[i],0xDD,sizeof(produced[i]));
}
#undef SV_VA_VOICE_DB_MANAGER_SLOT
#undef SV_VA_JUCE_STRING_FROM_UTF8
#undef SV_VA_JUCE_STRING_RELEASE
#undef SV_VA_DB_VERSION_POPULATE_DESC
#define SV_VA_VOICE_DB_MANAGER_SLOT ((uintptr_t)&manager_slot)
#define SV_VA_JUCE_STRING_FROM_UTF8 ((uintptr_t)construct)
#define SV_VA_JUCE_STRING_RELEASE ((uintptr_t)release)
#define SV_VA_DB_VERSION_POPULATE_DESC ((uintptr_t)populate)
#define TryEnterCriticalSection enter_lock
#define LeaveCriticalSection leave_lock
#define sv_memory_readable readable
#include "../backend/live/sv_voice.c"

bool sv_run_on_main_thread(void (*callback)(void*),void* parameter) {
    dispatches++;if(!dispatch_enabled)return false;
    CHECK(!on_main);on_main=true;callback(parameter);on_main=false;return true;
}
bool sv_session_is_active(void){session_calls++;return session_active;}
sv_error_t sv_session_begin(void){session_calls++;session_active=true;return SV_OK;}
sv_error_t sv_session_finish(void){session_calls++;session_active=false;return SV_OK;}
sv_error_t sv_session_end(void){session_calls++;session_active=false;return SV_OK;}

static void field(void* object,size_t offset,const void* value,size_t size) {
    memcpy((unsigned char*)object+offset,value,size);
}
static void text_field(void* object,size_t offset,const char* text) {
    uintptr_t value=(uintptr_t)text;field(object,offset,&value,sizeof(value));
}
static void local_versions(int entry,int count) {
    SvVoiceVersionVector vector={(uintptr_t)version_pairs[entry],
        (uintptr_t)(version_pairs[entry]+count),(uintptr_t)(version_pairs[entry]+2)};
    field(entries[entry],SV_DB_ENTRY_FIELD_VERSIONS,&vector,sizeof(vector));
}
static void reset(void) {
    CHECK(!locked&&!on_main);
    memset(manager,0,sizeof(manager));memset(entries,0,sizeof(entries));memset(versions,0,sizeof(versions));
    memset(owner_live,0,sizeof(owner_live));memset(version_pairs,0,sizeof(version_pairs));
    memset(release_order,0,sizeof(release_order));native_slots=0;blocked=NULL;
    dispatches=locks=unlocks=constructs=produces=releases=session_calls=0;
    ctor_failure=missing_field=oversized_field=invalid_field=unreadable_field=-1;
    busy=session_active=false;dispatch_enabled=true;
    manager_slot=(uintptr_t)manager;manager[0]=SV_TAG_VOICE_DB_MANAGER;
    inventory_header=(SvVoiceArrayHeader){(uintptr_t)entry_pairs,3,3};
    field(manager,SV_DB_MANAGER_FIELD_ENTRIES,&inventory_header,sizeof(inventory_header));
    strcpy(names[0],"Voice \"\n中🎵");strcpy(names[1],"Second");strcpy(names[2],"Catalogue only");
    const SvVoiceVersionKey keys[]={{201,'b',{0},3},{200,'.',{0},0},{201,'b',{0},3}};
    for(int i=0;i<3;i++) {
        entry_pairs[i]=(SvVoiceSharedPair){(uintptr_t)entries[i],(uintptr_t)&entry_pairs[i]};
        versions[i][0]=SV_TAG_DB_VERSION_NATIVE;
        text_field(versions[i],SV_DB_VERSION_FIELD_NAME,names[i]);
        field(versions[i],SV_DB_VERSION_FIELD_VERSION,&keys[i],sizeof(keys[i]));
        *((unsigned char*)versions[i]+SV_DB_VERSION_FIELD_INITIALIZED)=1;
        version_pairs[i][0]=(SvVoiceSharedPair){(uintptr_t)versions[i],(uintptr_t)&version_pairs[i][0]};
        local_versions(i,i==2?0:1);
        field(entries[i],SV_DB_ENTRY_FIELD_PREFERRED,&keys[i],sizeof(keys[i]));
        text_field(entries[i],SV_DB_ENTRY_FIELD_VENDOR,"Vendor");
        text_field(entries[i],SV_DB_ENTRY_FIELD_PITCH_RANGE,"");
    }
    expected_version=versions[0];
    expected[0]=names[0];expected[1]="mandarin";expected[2]="phoneset-X";
    expected[3]="";expected[4]="";expected[5]="SVR3";expected[6]="201b3";
}
static void reject(const char* name,const char* version,sv_error_t error) {
    struct {unsigned char before[16];sv_database_desc_t data;unsigned char after[16];} out,saved;
    memset(&out,0xA5,sizeof(out));saved=out;
    const bool active=session_active;
    CHECK(sv_singers_get_installed_database(name,version,&out.data)==error);
    CHECK(!memcmp(&out,&saved,sizeof(out))&&!locked&&!on_main);
    CHECK(session_active==active&&!session_calls);
}
static void successful(bool caller) {
    reset();session_active=caller;
    /* Query must not depend on descriptive language/vendor/pitch metadata. */
    text_field(entries[0],SV_DB_ENTRY_FIELD_VENDOR,NULL);
    SvVoiceArrayHeader bad_languages={0,0,2};
    field(entries[0],SV_DB_ENTRY_FIELD_LANGUAGES,&bad_languages,sizeof(bad_languages));
    sv_database_desc_t out;
    CHECK(sv_singers_get_installed_database(names[0],"201b3",&out)==SV_OK);
    const char* fields[]={out.name,out.language,out.phoneset,out.language_override,
        out.phoneset_override,out.backend,out.version};
    for(int i=0;i<SV_DB_FIELDS;i++) {
        CHECK(!strcmp(fields[i],expected[i]));CHECK(release_order[i]==SV_DB_FIELDS-1-i);
    }
    CHECK(constructs==7&&produces==1&&releases==7&&locks==1&&unlocks==1);
    CHECK(!locked&&!on_main&&session_active==caller&&!session_calls);
}
int main(void) {
    successful(false);successful(true);
    reset();reject(NULL,"201b3",SV_ERR_NULL_PTR);reject(names[0],NULL,SV_ERR_NULL_PTR);
    CHECK(sv_singers_get_installed_database(names[0],"201b3",NULL)==SV_ERR_NULL_PTR);
    reject("","201b3",SV_ERR_INVALID_ARG);reject(names[0],"",SV_ERR_INVALID_ARG);
    reject("\xC0\xAF","201b3",SV_ERR_INVALID_ARG);reject(names[0],"\xED\xA0\x80",SV_ERR_INVALID_ARG);
    reject("\x80","201b3",SV_ERR_INVALID_ARG);reject(names[0],"\xF4\x90\x80\x80",SV_ERR_INVALID_ARG);
    reject("\xE2\x82","201b3",SV_ERR_INVALID_ARG);reject(names[0],"\xF0\x80\x80\x80",SV_ERR_INVALID_ARG);
    char long_name[64],long_version[32];memset(long_name,'n',sizeof(long_name));memset(long_version,'v',sizeof(long_version));
    reject(long_name,"201b3",SV_ERR_INVALID_ARG);reject(names[0],long_version,SV_ERR_INVALID_ARG);
    CHECK(!dispatches&&!locks&&!constructs);
    char max_name[64],max_version[32];memset(max_name,'n',59);memcpy(max_name+59,"🎵",5);
    memset(max_version,'v',27);memcpy(max_version+27,"🎵",5);
    CHECK(sv_installed_database_key_validate(max_name,max_version)==SV_OK);
    CHECK(sv_installed_database_key_validate("\xC2\x80\xDF\xBF\xE0\xA0\x80\xED\x9F\xBF",
        "\xEE\x80\x80\xEF\xBF\xBF\xF0\x90\x80\x80\xF4\x8F\xBF\xBF")==SV_OK);
    reset();strcpy(names[0],max_name);
    sv_database_desc_t out;
    CHECK(sv_singers_get_installed_database(names[0],"201b3",&out)==SV_OK&&strlen(out.name)==63);

    reset();dispatch_enabled=false;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(!locks);
    reset();manager_slot=0;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(!locks);
    reset();manager[0]=0;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(!locks);
    reset();busy=true;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(locks==1&&!unlocks&&!constructs);
    reset();inventory_header.count=0;field(manager,SV_DB_MANAGER_FIELD_ENTRIES,&inventory_header,sizeof(inventory_header));
    reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(unlocks==1);
    reset();*((unsigned char*)versions[0]+SV_DB_VERSION_FIELD_INITIALIZED)=0;
    reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(!constructs&&unlocks==1);
    reset();*((unsigned char*)versions[0]+SV_DB_VERSION_FIELD_LOAD_FAILED)=1;
    reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(!constructs&&unlocks==1);

    reset();reject("Unknown","201b3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();reject(names[0],"201B3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();reject(names[1],"200.0",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();reject(names[2],"201b3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();local_versions(0,0);local_versions(1,0);
    CHECK(sv_singers_get_installed_count()==0);
    reject(names[0],"201b3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();local_versions(2,1);strcpy(names[2],names[0]);
    reject(names[0],"201b3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    reset();version_pairs[0][1]=version_pairs[0][0];local_versions(0,2);
    reject(names[0],"201b3",SV_ERR_INVALID_ARG);CHECK(!constructs);
    CHECK(sv_singers_get_installed_count()==SV_ERR_NOT_READY);

    reset();expected_version=versions[1];expected[0]=names[1];expected[6]="200";
    versions[1][0]=SV_TAG_DB_VERSION_LEGACY;
    CHECK(sv_singers_get_installed_database(names[1],"200",&out)==SV_OK);
    CHECK(!strcmp(out.name,names[1])&&!strcmp(out.version,"200")&&produces==1&&releases==7);

    reset();ctor_failure=3;reject(names[0],"201b3",SV_ERR_NOT_READY);
    CHECK(constructs==4&&!produces&&releases==3&&release_order[0]==2&&unlocks==1);
    reset();missing_field=4;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(produces==1&&releases==6&&unlocks==1);
    reset();oversized_field=6;reject(names[0],"201b3",SV_ERR_UNSUPPORTED);CHECK(releases==7&&unlocks==1);
    reset();invalid_field=5;reject(names[0],"201b3",SV_ERR_INTERNAL);CHECK(releases==7&&unlocks==1);
    reset();unreadable_field=2;reject(names[0],"201b3",SV_ERR_NOT_READY);CHECK(releases==7&&unlocks==1);
    reset();session_active=true;oversized_field=2;reject(names[0],"201b3",SV_ERR_UNSUPPORTED);CHECK(session_active&&releases==7);
    CHECK(!locked&&!on_main&&!session_calls);
    printf("Installed descriptor query/ownership boundary: %d failures\n",failures);
    return failures?1:0;
}
