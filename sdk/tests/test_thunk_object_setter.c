/* Separate self/argument storage and nested calls in the production invoker. */
#include "sv_internal.h"
#include <stdio.h>
static int failed, calls, cleanups, mode, depth;
static uintptr_t raw_self[4], raw_target[4], table_image[4];
#define CHECK(c) do{if(!(c)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failed++;}}while(0)
static void* fake_cast(void* raw,int delta,const void* from,const void* to,int flags){
    CHECK(!delta&&!flags&&(uintptr_t)from==SV_TD_JEFUHNTJ&&(uintptr_t)to==SV_TD_MIDUYS);return raw;
}
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)fake_cast)
#include "thunk_lua_stub.h"
#include "../backend/live/sv_thunk.c"
void* g_sessionEnv;
static void cleanup(uintptr_t* value){(void)value;cleanups++;}
static void* raw(const SvThunkVar* value){
    CHECK(value->tag==SV_THUNK_TAG_OBJECT);
    SvThunkRawWrapper* wrapper=(SvThunkRawWrapper*)value->value;
    CHECK(wrapper->vt==SV_VA_WRAPPER_VT&&wrapper->count==1&&wrapper->capacity==1&&wrapper->f8==0);
    SvThunkEntry* entry=(SvThunkEntry*)wrapper->entries;
    SvThunkHandle* handle=(SvThunkHandle*)entry->value;
    CHECK(entry->id==s_ptrId&&entry->tag==SV_THUNK_TAG_OBJECT&&handle->vt==SV_VA_HANDLE_VTABLE);
    CHECK(((uint64_t*)handle->token)[1]==1);
    return *(void**)handle->cell;
}
static void invoke(void* closure,SvThunkVar* result,SvThunkContext* context){
    CHECK(((SvThunkClosure*)closure)->env==g_sessionEnv&&context->argc==1);
    SvThunkVar* self=(SvThunkVar*)context->self_p;
    SvThunkVar* argument=(SvThunkVar*)context->args_p;
    CHECK(self->value!=argument->value&&raw(self)==raw_self&&raw(argument)==raw_target);calls++;
    SvThunkVar legacy={0};CHECK(sv_thunk_wrap_object(&legacy,raw_target)==SV_OK);
    if(!depth&&mode==0){depth++;CHECK(sv_thunk_invoke_object_setter((void*)0x141400000ULL,raw_self,raw_target)==SV_OK);depth--;}
    CHECK(raw(self)==raw_self&&raw(argument)==raw_target);
    *result=mode==1?*self:mode==2?(SvThunkVar){SV_THUNK_TAG_BOOL,1}:mode==3?(SvThunkVar){SV_THUNK_TAG_NUMBER,12}:(SvThunkVar){SV_THUNK_TAG_VOID,0};
}
int main(void){
    void* env=thunk_lua_stub_env();g_sessionEnv=env;
    raw_self[0]=raw_target[0]=(uintptr_t)table_image;s_ptrId=0x123456;
    uintptr_t* method=VirtualAlloc((void*)0x141400000ULL,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    void* tags=VirtualAlloc((void*)0x1415C0000ULL,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    CHECK(method&&tags);if(!method||!tags)return 2;
    method[2]=(uintptr_t)invoke;
    *(uintptr_t*)(SV_THUNK_TAG_VOID+SV_VAR_CLEANUP_OFFSET)=(uintptr_t)cleanup;
    *(uintptr_t*)(SV_THUNK_TAG_BOOL+SV_VAR_CLEANUP_OFFSET)=(uintptr_t)cleanup;
    *(uintptr_t*)(SV_THUNK_TAG_NUMBER+SV_VAR_CLEANUP_OFFSET)=(uintptr_t)cleanup;
    CHECK(sv_thunk_invoke_object_setter(method,raw_self,raw_target)==SV_OK&&calls==2&&cleanups==2);
    mode=1;CHECK(sv_thunk_invoke_object_setter(method,raw_self,raw_target)==SV_ERR_INTERNAL&&calls==3&&cleanups==2);
    mode=2;CHECK(sv_thunk_invoke_object_setter(method,raw_self,raw_target)==SV_ERR_INTERNAL&&calls==4&&cleanups==3);
    CHECK(sv_thunk_invoke_object_setter(method,NULL,raw_target)==SV_ERR_INVALID_ARG);
    CHECK(sv_thunk_invoke_object_setter(method,raw_self,(void*)1)==SV_ERR_INVALID_ARG&&calls==4);
    g_sessionEnv=NULL;CHECK(sv_thunk_invoke_object_setter(method,raw_self,raw_target)==SV_ERR_NOT_INITIALIZED&&calls==4);
    g_sessionEnv=env;mode=3;
    SvThunkVar output={0};
    CHECK(sv_thunk_invoke_object_method(method,raw_self,raw_target,&output)==SV_OK&&output.tag==SV_THUNK_TAG_NUMBER&&output.value==12);
    CHECK(sv_thunk_native_release(&output)==SV_OK&&calls==5&&cleanups==4);
    mode=1;CHECK(sv_thunk_invoke_object_method(method,raw_self,raw_target,&output)==SV_ERR_INTERNAL&&!output.tag&&!output.value);
    VirtualFree(method,0,MEM_RELEASE);VirtualFree(tags,0,MEM_RELEASE);
    printf("Object setter wrappers: %d failures; %d native calls/%d result cleanups\n",failed,calls,cleanups);
    return failed?1:0;
}
