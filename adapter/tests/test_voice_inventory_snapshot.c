/* Isolated diagnostics, using synthetic process-owned allocations only.
 * This exercises positive/malformed entry serialization, not installed voices. */
#define SV_PROBE_DLL
#include "probe_track_removal_native.c"
#include <assert.h>

_Static_assert(sizeof(SvVoiceArrayHeader)==16,"Array header ABI");
_Static_assert(sizeof(SvVoiceSharedPair)==16,"shared pair ABI");
_Static_assert(sizeof(SvVoiceVersionVector)==24,"vector ABI");
_Static_assert(sizeof(SvVoiceVersionKey)==12,"version key ABI");

static void pointer_at(unsigned char* block,size_t offset,const void* pointer) {
    uintptr_t raw=(uintptr_t)pointer;memcpy(block+offset,&raw,sizeof(raw));
}
static void integer_at(unsigned char* block,size_t offset,int32_t value) {
    memcpy(block+offset,&value,sizeof(value));
}
static bool capture_entry(unsigned char* block,yyjson_mut_doc** document,yyjson_mut_val** list) {
    *document=yyjson_mut_doc_new(NULL);*list=yyjson_mut_arr(*document);
    return inventory_entry(*document,*list,(SvVoiceSharedPair){(uintptr_t)block,1});
}

int main(void) {
    /* Deliberately independent literal fixture offsets from the static native
     * ctor/getter evidence. No host global pages, vtable calls or model writes. */
    unsigned char entry[0x148]={0},native[0xA8]={0},legacy[0x98]={0};
    SvVoiceSharedPair versions[2]={{(uintptr_t)native,1},{(uintptr_t)legacy,2}};
    SvVoiceVersionVector vector={(uintptr_t)versions,(uintptr_t)(versions+2),(uintptr_t)(versions+2)};
    const char* names[]={"Voice \"A\"","Vendor","key","uuid","Q:/synthetic"};
    for(size_t i=0;i<5;i++)pointer_at(entry,0x10+i*8,names[i]);
    integer_at(entry,0x44,201);entry[0x48]='.';integer_at(entry,0x4C,1);
    entry[0x129]=1;entry[0x12A]=1;memcpy(entry+0x130,&vector,sizeof(vector));
    pointer_at(native,0,(void*)(uintptr_t)0x14158F210ULL);
    pointer_at(legacy,0,(void*)(uintptr_t)0x14158F420ULL);
    unsigned char* blocks[]={native,legacy};
    for(size_t i=0;i<2;i++) {
        pointer_at(blocks[i],0x10,"Q:/synthetic/201");pointer_at(blocks[i],0x18,"Voice \"A\"");
        integer_at(blocks[i],0x28,201);blocks[i][0x2C]='.';integer_at(blocks[i],0x30,1);
        blocks[i][0x34]=1;
    }
    legacy[0x90]=1;pointer_at(native,0x98,"Q:/synthetic/201/a.dnni");pointer_at(native,0xA0,"");
    yyjson_mut_doc* d;yyjson_mut_val* list;
    assert(capture_entry(entry,&d,&list));
    yyjson_mut_val* value=yyjson_mut_arr_get(list,0),*items=yyjson_mut_obj_get(value,"versions");
    assert(yyjson_mut_arr_size(list)==1&&yyjson_mut_arr_size(items)==2);
    assert(yyjson_mut_get_bool(yyjson_mut_obj_get(yyjson_mut_arr_get(items,0),"ready")));
    assert(!yyjson_mut_get_bool(yyjson_mut_obj_get(yyjson_mut_arr_get(items,1),"ready")));
    assert(!strcmp(yyjson_mut_get_str(yyjson_mut_obj_get(yyjson_mut_obj_get(value,"name"),"value")),names[0]));
    size_t length=0;char* json=yyjson_mut_val_write(list,0,&length);assert(json&&strstr(json,"\\\"A\\\""));free(json);yyjson_mut_doc_free(d);

    /* Reproduce the live report's two successive temporary header keys. */
    unsigned char registry[0xC8]={0};d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(inventory_records(d,value,"products",(uintptr_t)registry,0xA8));
    assert(inventory_records(d,value,"catalogue",(uintptr_t)registry,0xB8));
    json=yyjson_mut_val_write(value,0,&length);assert(json);
    yyjson_doc* parsed=yyjson_read(json,length,0);assert(parsed);
    yyjson_val* root=yyjson_doc_get_root(parsed);
    assert(!strcmp(yyjson_get_str(yyjson_obj_get(root,"productsHeaderHex")),"00000000000000000000000000000000"));
    assert(!strcmp(yyjson_get_str(yyjson_obj_get(root,"catalogueHeaderHex")),"00000000000000000000000000000000"));
    yyjson_doc_free(parsed);free(json);yyjson_mut_doc_free(d);

    /* Raw phases have no independently proved enum range; preserve signed
     * bits rather than inventing validity/activation meaning. */
    integer_at(registry,0x60,-17);registry[0x90]=1;
    d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(inventory_registry_state(d,value,(uintptr_t)registry));
    yyjson_mut_val* state=yyjson_mut_obj_get(value,"registryState");
    assert(yyjson_mut_get_sint(yyjson_mut_obj_get(state,"phase"))==-17);
    assert(!strcmp(yyjson_mut_get_str(yyjson_mut_obj_get(state,"phaseHex")),"efffffff"));
    assert(yyjson_mut_get_bool(yyjson_mut_obj_get(state,"timerGate")));
    registry[0x90]=2;assert(!inventory_registry_state(d,value,(uintptr_t)registry));
    yyjson_mut_doc_free(d);

    /* Presence must not serialize credential contents or its borrowed pointer. */
    registry[0x90]=0;pointer_at(registry,0x30,"private-fixture-never-serialize");
    d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(inventory_session_presence(d,value,(uintptr_t)registry));
    assert(yyjson_mut_get_bool(yyjson_mut_obj_get(value,"hasSessionCredential")));
    assert(yyjson_mut_obj_size(value)==2);
    json=yyjson_mut_val_write(value,0,&length);assert(json&&!strstr(json,"private-fixture-never-serialize"));
    free(json);yyjson_mut_doc_free(d);
    pointer_at(registry,0x30,"");d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(inventory_session_presence(d,value,(uintptr_t)registry));
    assert(!yyjson_mut_get_bool(yyjson_mut_obj_get(value,"hasSessionCredential")));yyjson_mut_doc_free(d);
    pointer_at(registry,0x30,(void*)1);d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(!inventory_session_presence(d,value,(uintptr_t)registry));yyjson_mut_doc_free(d);

    vector.end=vector.begin+1;memcpy(entry+0x130,&vector,sizeof(vector));
    assert(!capture_entry(entry,&d,&list));yyjson_mut_doc_free(d);
    vector.end=vector.begin+sizeof(versions);vector.capacity=vector.end;memcpy(entry+0x130,&vector,sizeof(vector));
    pointer_at(entry,0x10,"\xC0\xAF");assert(!capture_entry(entry,&d,&list));yyjson_mut_doc_free(d);
    pointer_at(entry,0x10,names[0]);pointer_at(native,0,(void*)1);
    assert(!capture_entry(entry,&d,&list));yyjson_mut_doc_free(d);
    pointer_at(native,0,(void*)(uintptr_t)0x14158F210ULL);native[0x34]=2;
    assert(!capture_entry(entry,&d,&list));yyjson_mut_doc_free(d);native[0x34]=1;
    SYSTEM_INFO system;GetSystemInfo(&system);
    void* protected=VirtualAlloc(NULL,system.dwPageSize,MEM_RESERVE|MEM_COMMIT,PAGE_NOACCESS);assert(protected);
    pointer_at(entry,0x10,protected);assert(!capture_entry(entry,&d,&list));yyjson_mut_doc_free(d);
    d=yyjson_mut_doc_new(NULL);value=yyjson_mut_obj(d);
    assert(!inventory_registry_state(d,value,(uintptr_t)protected));yyjson_mut_doc_free(d);
    assert(VirtualFree(protected,0,MEM_RELEASE));
    puts("Native inventory snapshot: positive and malformed synthetic cases passed");
    return 0;
}
