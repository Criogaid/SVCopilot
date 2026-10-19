/* Compile the actual history production slice with GUI/native boundaries. */
#include "sv_internal.h"
#include <stdio.h>
#include <string.h>
static int failures, native_boundaries, native_steps, casts, dispatches, finishes;
static bool gui, dispatch_enabled=true, cast_enabled=true, redirect, step_success=true, active;
static uintptr_t project[64], adjusted[64], wrong[64], table[16];
static unsigned char manager[0x100];
int g_sessionCommitCount;
#define CHECK(c) do { if(!(c)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failures++;} } while(0)
bool sv_run_on_main_thread(void(*callback)(void*),void* argument){
    if(!dispatch_enabled)return false;
    bool previous=gui;gui=true;dispatches++;callback(argument);gui=previous;return true;
}
bool sv_session_is_active(void){CHECK(gui);return active;}
sv_error_t sv_session_finish(void){CHECK(gui&&active);finishes++;active=false;return SV_OK;}
static void* cast_project(void* object,int delta,const void* from,const void* to,int flags){
    CHECK(gui&&!delta&&!flags&&(uintptr_t)from==SV_TD_NESTED_OBJECT&&(uintptr_t)to==SV_TD_PROJECT);casts++;
    return cast_enabled&&object==project?(redirect?adjusted:project):NULL;
}
static void boundary(void* object){CHECK(gui&&object==(redirect?adjusted:project));native_boundaries++;}
static bool native_history_step(void* object){CHECK(gui&&object==manager);native_steps++;return step_success;}
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast_project)
#undef SV_VA_UNDO_MANAGER_UNDO
#define SV_VA_UNDO_MANAGER_UNDO ((uintptr_t)native_history_step)
#undef SV_VA_UNDO_MANAGER_REDO
#define SV_VA_UNDO_MANAGER_REDO ((uintptr_t)native_history_step)
#include "history_under_test.c"

int main(void){
    project[0]=adjusted[0]=wrong[0]=(uintptr_t)table;
    table[SV_PROJECT_SLOT_NEW_UNDO_RECORD]=(uintptr_t)boundary;
    *(void**)((char*)project+SV_PROJECT_FIELD_UNDO_MANAGER)=manager;
    *(void**)((char*)adjusted+SV_PROJECT_FIELD_UNDO_MANAGER)=manager;
    sv_project_t* p=(sv_project_t*)project;
    CHECK(sv_project_new_undo_record(NULL)==SV_ERR_NULL_PTR&&!sv_project_undo(NULL)&&!sv_project_redo(NULL));
    CHECK(!dispatches&&!casts&&!native_steps&&!native_boundaries);
    CHECK(sv_project_new_undo_record(p)==SV_OK&&native_boundaries==1&&g_sessionCommitCount==1);
    CHECK(sv_project_new_undo_record((sv_project_t*)wrong)==SV_ERR_INVALID_ARG);
    CHECK(!sv_project_undo((sv_project_t*)wrong)&&!sv_project_redo((sv_project_t*)wrong));
    CHECK(native_boundaries==1&&!native_steps&&g_sessionCommitCount==1);
    cast_enabled=false;CHECK(sv_project_new_undo_record(p)==SV_ERR_INVALID_ARG);CHECK(!sv_project_undo(p));cast_enabled=true;
    int before=casts;dispatch_enabled=false;
    CHECK(sv_project_new_undo_record(p)==SV_ERR_NOT_READY&&!sv_project_undo(p)&&!sv_project_redo(p));
    CHECK(casts==before&&native_boundaries==1&&!native_steps);dispatch_enabled=true;
    table[SV_PROJECT_SLOT_NEW_UNDO_RECORD]=0;
    CHECK(sv_project_new_undo_record(p)==SV_ERR_NOT_READY&&g_sessionCommitCount==1);
    table[SV_PROJECT_SLOT_NEW_UNDO_RECORD]=(uintptr_t)boundary;
    *(void**)((char*)project+SV_PROJECT_FIELD_UNDO_MANAGER)=NULL;
    CHECK(sv_project_new_undo_record(p)==SV_ERR_NOT_READY&&!sv_project_undo(p));
    redirect=true;CHECK(sv_project_new_undo_record(p)==SV_OK&&g_sessionCommitCount==2);
    active=true;CHECK(sv_project_undo(p)&&native_steps==1&&finishes==1&&!active);
    CHECK(sv_project_redo(p)&&native_steps==2&&finishes==1);
    active=true;step_success=false;CHECK(!sv_project_undo(p)&&native_steps==3&&finishes==1&&active);step_success=true;
    redirect=false;
    SYSTEM_INFO si;GetSystemInfo(&si);
    unsigned char* pages=VirtualAlloc(NULL,2*si.dwPageSize,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    CHECK(pages!=NULL);
    if(pages){
        DWORD previous;CHECK(VirtualProtect(pages+si.dwPageSize,si.dwPageSize,PAGE_NOACCESS,&previous));
        *(void**)((char*)project+SV_PROJECT_FIELD_UNDO_MANAGER)=pages+si.dwPageSize-SV_UNDO_MANAGER_ACCESS_BYTES+1;
        CHECK(sv_project_new_undo_record(p)==SV_ERR_NOT_READY&&!sv_project_redo(p));
        CHECK(native_boundaries==2&&native_steps==3&&g_sessionCommitCount==2);
        CHECK(sv_project_new_undo_record((sv_project_t*)(pages+si.dwPageSize-8))==SV_ERR_INVALID_ARG);
        CHECK(!sv_project_undo((sv_project_t*)(pages+si.dwPageSize-8)));
        VirtualFree(pages,0,MEM_RELEASE);
    }
    *(void**)((char*)project+SV_PROJECT_FIELD_UNDO_MANAGER)=manager;
    CHECK(sv_project_redo(p)&&native_steps==4&&finishes==2&&!active);
    printf("History GUI/type/ownership boundaries: %d failures; %d native boundaries, %d steps\n",failures,native_boundaries,native_steps);
    return failures?1:0;
}
