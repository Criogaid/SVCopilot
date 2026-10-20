/* Actual sparse input owner with boundary substitutes; no host attachment. */
#include "sv_internal.h"
#include "../core/sv_voice_contract.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int failures,owned,intern_calls,fail_intern=-1,invocations;
static bool cast_ok=true,bad_result;
static uintptr_t pool[8];
static uint32_t expected_mask;
static sv_voice_info_t expected;
void* g_sessionEnv;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
static uintptr_t get_pool(void){return (uintptr_t)pool;}
static LONG NTAPI lock_pool(LPCRITICAL_SECTION p){CHECK((uintptr_t)p==(uintptr_t)pool+SV_POOL_FIELD_LOCK);return 0;}
static SvNativeCriticalSectionFn lock_address=lock_pool;
static void enter_pool(uintptr_t p){CHECK(p==(uintptr_t)pool);}
static uintptr_t* intern(uintptr_t* out,uintptr_t p,const char** text){
    CHECK(p==(uintptr_t)pool);if(intern_calls++==fail_intern){*out=0;return out;}
    char* copy=malloc(strlen(*text)+1);CHECK(copy!=NULL);strcpy(copy,*text);*out=(uintptr_t)copy;owned++;return out;
}
static void release(uintptr_t* key){CHECK(*key!=0&&owned>0);free((void*)*key);owned--;}
static void* fake_cast(void* p,int delta,const void* from,const void* to,int flags){
    CHECK(!delta&&!flags&&(uintptr_t)from==SV_TD_JEFUHNTJ&&(uintptr_t)to==SV_TD_MIDUYS);
    return cast_ok?p:NULL;
}
#undef SV_VA_POOL_GET
#undef SV_VA_POOL_ENTER
#undef SV_VA_POOL_INTERN
#undef SV_IAT_POOL_LOCK
#undef SV_IAT_POOL_UNLOCK
#undef SV_VA_JUCE_STRING_RELEASE
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_POOL_GET ((uintptr_t)get_pool)
#define SV_VA_POOL_ENTER ((uintptr_t)enter_pool)
#define SV_VA_POOL_INTERN ((uintptr_t)intern)
#define SV_IAT_POOL_LOCK ((uintptr_t)&lock_address)
#define SV_IAT_POOL_UNLOCK ((uintptr_t)&lock_address)
#define SV_VA_JUCE_STRING_RELEASE ((uintptr_t)release)
#define SV_VA_DYNAMIC_CAST ((uintptr_t)fake_cast)
#include "thunk_lua_stub.h"
#include "../backend/live/sv_thunk.c"
static SvThunkVar* invoke(SvThunkClosure* closure,SvThunkVar* out,SvThunkContext* ctx){
    CHECK(closure->env==g_sessionEnv&&ctx->argc==1);invocations++;
    const SvThunkVar* input=(void*)ctx->args_p;CHECK(input->tag==SV_THUNK_TAG_OBJECT);
    const SvThunkRawWrapper* dictionary=(void*)input->value;
    CHECK(dictionary->vt==SV_VA_WRAPPER_VT&&!dictionary->f8&&dictionary->count==dictionary->capacity&&owned==dictionary->count);
    const char* names[]={"paramLoudness","paramTension","paramBreathiness","paramGender","paramToneShift","consonantStrength","singers","spacing"};
    uint32_t flags[]={SV_VOICE_F_LOUDNESS,SV_VOICE_F_TENSION,SV_VOICE_F_BREATHINESS,SV_VOICE_F_GENDER,SV_VOICE_F_TONE_SHIFT,SV_VOICE_F_CONSONANT,SV_VOICE_F_SINGERS,SV_VOICE_F_SPACING};
    float numbers[]={expected.loudnessDb,expected.tension,expected.breathiness,expected.gender,expected.toneShift,expected.consonantStrength,0,expected.stereoSpacing};
    SvThunkEntry* entries=(void*)dictionary->entries;int at=0;
    for(int i=0;i<8;i++)if(expected_mask&flags[i]){
        CHECK(at<dictionary->count&&!strcmp((char*)entries[at].id,names[i]));
        if(i==6)CHECK(entries[at].tag==SV_THUNK_TAG_NUMBER&&entries[at].value==(uint32_t)expected.numSingers);
        else {SvThunkVar number={entries[at].tag,entries[at].value};double got=sv_thunk_double_value(&number);CHECK(number.tag==SV_THUNK_TAG_DOUBLE&&(isnan(numbers[i])?isnan(got):got==(double)numbers[i]));}
        at++;
    }
    CHECK(at==dictionary->count);*out=(SvThunkVar){bad_result?0:SV_THUNK_TAG_VOID,0};return out;
}
int main(void){
    const uintptr_t table=0x141400000ULL;
    CHECK(VirtualAlloc((void*)table,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE)==(void*)table);
    ((uintptr_t*)table)[2]=(uintptr_t)invoke;g_sessionEnv=thunk_lua_stub_env();
    expected=(sv_voice_info_t){.loudnessDb=-5,.tension=2,.breathiness=-3,.gender=NAN,.toneShift=INFINITY,.consonantStrength=1.75f,.numSingers=16,.stereoSpacing=2};
    SvThunkVar self={SV_THUNK_TAG_OBJECT,123},result={0};
    for(uint32_t mask=1;mask<=SV_VOICE_F_ALL;mask++){
        expected_mask=mask;CHECK(sv_voice_fields_validate(&expected,mask)==SV_OK);
        CHECK(sv_thunk_invoke_voice_fields((void*)table,&self,&expected,mask,&result)==SV_OK&&!owned&&result.tag==SV_THUNK_TAG_VOID);
    }
    int before=invocations;expected_mask=SV_VOICE_F_ALL;
    for(int i=0;i<8;i++){intern_calls=0;fail_intern=i;CHECK(sv_thunk_invoke_voice_fields((void*)table,&self,&expected,expected_mask,&result)==SV_ERR_NOT_READY&&!owned&&invocations==before);}
    fail_intern=-1;cast_ok=false;CHECK(sv_thunk_invoke_voice_fields((void*)table,&self,&expected,expected_mask,&result)==SV_ERR_INTERNAL&&!owned);cast_ok=true;
    bad_result=true;CHECK(sv_thunk_invoke_voice_fields((void*)table,&self,&expected,expected_mask,&result)==SV_ERR_INTERNAL&&!owned);bad_result=false;
    CHECK(sv_voice_fields_validate(NULL,1)==SV_ERR_NULL_PTR&&sv_voice_fields_validate(&expected,0)==SV_ERR_INVALID_ARG);
    expected.stereoSpacing=0.49f;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_SPACING)==SV_ERR_INVALID_ARG);
    expected.stereoSpacing=2.01f;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_SPACING)==SV_ERR_INVALID_ARG);
    expected.stereoSpacing=NAN;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_SPACING)==SV_OK);
    expected.consonantStrength=-0.01f;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_CONSONANT)==SV_ERR_INVALID_ARG);
    expected.consonantStrength=2.01f;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_CONSONANT)==SV_ERR_INVALID_ARG);
    expected.numSingers=17;CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_SINGERS)==SV_ERR_INVALID_ARG);
    memset(expected.vdbUri,'x',sizeof(expected.vdbUri));CHECK(sv_voice_fields_validate(&expected,SV_VOICE_F_TENSION)==SV_ERR_INVALID_ARG);
    CHECK(VirtualFree((void*)table,0,MEM_RELEASE));printf("Voice sparse arguments: %d failures, %d invocations\n",failures,invocations);return failures?1:0;
}
