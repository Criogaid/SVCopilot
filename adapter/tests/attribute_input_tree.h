/* Fixed borrowed attribute input; GUI call-local only, never a native owner.
 * Up to five String and21 Identifier references are independently owned. No model
 * pointer, arbitrary schema or host input destructor is used by this builder. */
#ifndef SV_ATTRIBUTE_INPUT_TREE_H
#define SV_ATTRIBUTE_INPUT_TREE_H
#include <string.h>
enum { ATTR_NODES=3, ATTR_CAPACITY=13, ATTR_KEYS=21, ATTR_STRINGS=5, ATTR_PHONEMES=2 };
typedef struct {
    SvThunkRawWrapper nodes[ATTR_NODES];
    SvThunkEntry entries[ATTR_NODES][ATTR_CAPACITY];
    SvThunkBorrowedArray array;
    SvThunkVar elements[ATTR_PHONEMES];
    uintptr_t keys[ATTR_KEYS], strings[ATTR_STRINGS];
    unsigned keys_created, keys_released, strings_created, strings_released;
} AttributeInput;
_Static_assert(sizeof(SvThunkBorrowedArray)==SV_ARRAY_ACCESS_BYTES,"array span");
_Static_assert(offsetof(SvThunkBorrowedArray,elements)==SV_ARRAY_FIELD_ELEMENTS,"array elements");
_Static_assert(offsetof(SvThunkBorrowedArray,count)==SV_ARRAY_FIELD_COUNT,"array count");

static void attr_input_clear(AttributeInput* t) {
    for(unsigned i=t->strings_created;i>0;i--) { ATTR_RELEASE(&t->strings[i-1]);t->strings_released++; }
    for(unsigned i=t->keys_created;i>0;i--) { ATTR_RELEASE(&t->keys[i-1]);t->keys_released++; }
}
static bool attr_entry(AttributeInput* t,int node,const char* key,SvThunkVar value) {
    if(node<0||node>=ATTR_NODES||t->nodes[node].count>=ATTR_CAPACITY||t->keys_created>=ATTR_KEYS)return false;
    uintptr_t id=ATTR_INTERN(key);if(!id)return false;
    t->keys[t->keys_created++]=id;
    t->entries[node][t->nodes[node].count++]=(SvThunkEntry){id,value.tag,value.value};return true;
}
static SvThunkVar attr_double(double value) {
    SvThunkVar v={SV_THUNK_TAG_DOUBLE,0};memcpy(&v.value,&value,sizeof(value));return v;
}
static SvThunkVar attr_number(int32_t value) {return (SvThunkVar){SV_THUNK_TAG_NUMBER,(uintptr_t)(uint32_t)value};}
static bool attr_text(AttributeInput* t,const char* text,SvThunkVar* out) {
    if(t->strings_created>=ATTR_STRINGS)return false;
    uintptr_t* slot=&t->strings[t->strings_created];
    if(!ATTR_STRING(slot,text)||!*slot)return false;
    t->strings_created++;*out=(SvThunkVar){SV_THUNK_TAG_STRING,*slot};return true;
}
static bool attr_input_build(AttributeInput* t,const char* mode) {
    static const char* numeric[]={"rTone","rIntonation","dF0VbrMod","expValueX","expValueY","cTimeDispersion","cPhraseTailDispersion","cPitchDispersion"};
    static const double values[]={.125,-.25,.375,-.5,.625,-.75,.875,1.25};
    static const char* phoneme[]={"leftOffset","position","activity","strength"};
    static const double pv[ATTR_PHONEMES][4]={{-.125,.25,.5,-.75},{.375,.625,.875,1.}};
    static const double bounds_values[]={-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5};
    static const double bounds_pv[ATTR_PHONEMES][4]={{-2.5,-2.,2.,-2.},{2.5,2.,-2.,2.}};
    static const char* string_keys[]={"languageOverride","phonesetOverride"};
    static const char* strings[]={"mandarin", "xsampa"};
    memset(t,0,sizeof(*t));
    for(int n=0;n<ATTR_NODES;n++)t->nodes[n]=(SvThunkRawWrapper){SV_VA_WRAPPER_VT,0,(uintptr_t)t->entries[n],ATTR_CAPACITY,0};
    t->array=(SvThunkBorrowedArray){SV_VA_VAR_ARRAY_VTABLE,0,0,(uintptr_t)t->elements,ATTR_PHONEMES,0};
    if(!strcmp(mode,"empty-object"))return true;
    if(!strcmp(mode,"empty-array"))return attr_entry(t,0,"phonemes",(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&t->array});
    if(!strcmp(mode,"nonarray-phonemes"))return attr_entry(t,0,"phonemes",(SvThunkVar){SV_THUNK_TAG_BOOL,1});
    if(!strcmp(mode,"mixed-phonemes")||!strcmp(mode,"filtered-phonemes")) {
        t->array.count=2;t->elements[0]=attr_number(42);
        t->elements[1]=(SvThunkVar){SV_THUNK_TAG_VOID,0};
        if(!strcmp(mode,"mixed-phonemes")) {
            if(!attr_entry(t,1,"strength",attr_number(2)))return false;
            t->elements[1]=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&t->nodes[1]};
        }
        return attr_entry(t,0,"phonemes",(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&t->array});
    }
    if(!strcmp(mode,"typed-coercions")) {
        SvThunkVar numeric_values[]={attr_number(-7),{SV_THUNK_TAG_BOOL,1},{0,0},{SV_THUNK_TAG_VOID,0},
                                    attr_number(9),{SV_THUNK_TAG_BOOL,0},{0,0},attr_double(.5)};
        if(!attr_text(t,"-0.625",&numeric_values[2])||!attr_text(t,"2.75",&numeric_values[6]))return false;
        for(int i=0;i<8;i++)if(!attr_entry(t,0,numeric[i],numeric_values[i]))return false;
        SvThunkVar yes;if(!attr_text(t,"yes",&yes)||!attr_entry(t,0,"muted",yes)||
           !attr_entry(t,0,"evenSyllableDuration",attr_number(0))||
           !attr_entry(t,0,"languageOverride",attr_number(42))||
           !attr_entry(t,0,"phonesetOverride",(SvThunkVar){SV_THUNK_TAG_VOID,0}))return false;
        SvThunkVar phoneme_values[2][4]={{attr_number(-2),{SV_THUNK_TAG_BOOL,1},{0,0},{SV_THUNK_TAG_VOID,0}},
                                       {{0,0},attr_number(2),{SV_THUNK_TAG_BOOL,0},attr_double(-2.)}};
        if(!attr_text(t,"0.25",&phoneme_values[0][2])||!attr_text(t,"0.375",&phoneme_values[1][0]))return false;
        for(int n=0;n<2;n++) {
            for(int i=0;i<4;i++)if(!attr_entry(t,n+1,phoneme[i],phoneme_values[n][i]))return false;
            t->elements[t->array.count++]=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&t->nodes[n+1]};
        }
        return attr_entry(t,0,"phonemes",(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&t->array});
    }
    bool bounds=!strcmp(mode,"finite-bounds"),nan=!strcmp(mode,"quiet-nan");
    if(strcmp(mode,"full")&&strcmp(mode,"unicode")&&strcmp(mode,"sparse")&&!bounds&&!nan)return false;
    if(!strcmp(mode,"sparse"))return attr_entry(t,0,numeric[0],attr_double(values[0]));
    const uint64_t nan_bits=UINT64_C(0x7ff8000000000000);double quiet_nan;memcpy(&quiet_nan,&nan_bits,sizeof(quiet_nan));
    for(int i=0;i<8;i++)if(!attr_entry(t,0,numeric[i],attr_double(nan?quiet_nan:bounds?bounds_values[i]:values[i])))return false;
    if(!attr_entry(t,0,"muted",(SvThunkVar){SV_THUNK_TAG_BOOL,1})||
       !attr_entry(t,0,"evenSyllableDuration",(SvThunkVar){SV_THUNK_TAG_BOOL,0}))return false;
    for(int i=0;i<2;i++) {
        const char* text=(!strcmp(mode,"unicode")&&i==0)?"\xe6\xb5\x8b\xe8\xaf\x95-\xf0\x9f\x8e\xb5":strings[i];
        if(!ATTR_STRING(&t->strings[i],text)||!t->strings[i])return false;
        t->strings_created++;
        if(!attr_entry(t,0,string_keys[i],(SvThunkVar){SV_THUNK_TAG_STRING,t->strings[i]}))return false;
    }
    for(int n=0;n<ATTR_PHONEMES;n++) {
        for(int i=0;i<4;i++)if(!attr_entry(t,n+1,phoneme[i],attr_double(nan?quiet_nan:bounds?bounds_pv[n][i]:pv[n][i])))return false;
        t->elements[t->array.count++]=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)&t->nodes[n+1]};
    }
    return attr_entry(t,0,"phonemes",(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&t->array});
}
#endif
