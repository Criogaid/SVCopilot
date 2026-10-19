/* Own-process ownership/failure cleanup checks; not host ABI evidence. */
#include <stdio.h>
#include <stdlib.h>
#include "sv_layout.h"
static unsigned calls,live,fail_at,failures;
#define CHECK(v) do {if(!(v)){fprintf(stderr,"line%d: %s\n",__LINE__,#v);failures++;}}while(0)
static uintptr_t acquire(const char* text) {
    calls++;if(calls==fail_at)return 0;
    size_t n=strlen(text)+1;char* p=malloc(n);if(!p)return 0;memcpy(p,text,n);live++;return (uintptr_t)p;
}
static uintptr_t* string_acquire(uintptr_t* out,const char* text) {*out=acquire(text);return *out?out:NULL;}
static void release(uintptr_t* slot) {CHECK(*slot!=0);if(*slot){free((void*)*slot);*slot=0;live--;}}
#define ATTR_INTERN(key) acquire(key)
#define ATTR_STRING(slot,text) string_acquire(slot,text)
#define ATTR_RELEASE(slot) release(slot)
#include "attribute_input_tree.h"
int main(void) {
    const char* modes[]={"full","unicode","sparse","empty-array","empty-object","finite-bounds","quiet-nan", "typed-coercions","nonarray-phonemes","mixed-phonemes","filtered-phonemes"};
    unsigned partial=0;
    for(int m=0;m<11;m++) {
        AttributeInput t;calls=live=fail_at=0;CHECK(attr_input_build(&t,modes[m]));
        unsigned total=calls;CHECK(total==t.keys_created+t.strings_created);
        CHECK(t.array.elements==(uintptr_t)t.elements&&t.array.vt==SV_VA_VAR_ARRAY_VTABLE);
        if(m<2||m==5||m==6||m==7) {
            CHECK(t.keys_created==21&&t.strings_created==(m==7?5:2)&&t.nodes[0].count==13&&t.array.count==2);
            for(int k=0;k<2;k++)CHECK(t.elements[k].tag==SV_THUNK_TAG_OBJECT&&t.elements[k].value==(uintptr_t)&t.nodes[k+1]);
        }
        attr_input_clear(&t);CHECK(!live&&t.keys_created==t.keys_released&&t.strings_created==t.strings_released);
        for(unsigned fail=1;fail<=total;fail++) {
            partial++;
            calls=live=0;fail_at=fail;CHECK(!attr_input_build(&t,modes[m]));
            CHECK(live==fail-1);attr_input_clear(&t);CHECK(!live);
            CHECK(t.keys_created==t.keys_released&&t.strings_created==t.strings_released);
        }
    }
    printf("Attribute fixed tree:11 modes,%u acquisition failures; failures=%u\n",partial,failures);
    return failures?1:0;
}
