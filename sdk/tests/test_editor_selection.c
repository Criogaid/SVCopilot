/* Production selection orchestration; isolated stubs, no host interaction. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <string.h>
static int failed, calls, dispatches, begins, wires;
static bool gui, dispatch_ok=true, root_ok=true, project_ok=true, have_env=true, adjusted;
static sv_error_t begin_status, wire_status, invoke_status;
static uintptr_t editor[SV_EDITOR_ACCESS_BYTES/8], other_editor[SV_EDITOR_ACCESS_BYTES/8];
static uintptr_t project[32], tracks[3][SV_TRACK_ACCESS_BYTES/8+1], refs[4][SV_REF_ACCESS_BYTES/8+1], vt[16];
static int expected_group;
static void* expected_target;
#define CHECK(c) do{if(!(c)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c);failed++;}}while(0)
static void* cast(void* raw,int delta,const void* from,const void* to,int flags){
    CHECK(gui&&!delta&&!flags&&(uintptr_t)from==SV_TD_NESTED_OBJECT);
    if((uintptr_t)to==SV_TD_MAIN_EDITOR&&raw==editor)return adjusted?other_editor:editor;
    if((uintptr_t)to==SV_TD_TRACK)for(int i=0;i<3;i++)if(raw==tracks[i])return raw;
    if((uintptr_t)to==SV_TD_GROUP_REF)for(int i=0;i<4;i++)if(raw==refs[i])return raw;
    return NULL;
}
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast)
#include "editor_selection_under_test.c"
bool sv_run_on_main_thread(void(*callback)(void*),void* arg){
    if(!dispatch_ok)return false;
    bool previous=gui;gui=true;dispatches++;callback(arg);gui=previous;return true;
}
sv_editor_t* sv_get_main_editor(void){CHECK(gui);return root_ok?(sv_editor_t*)editor:NULL;}
sv_project_t* sv_get_current_project(void){CHECK(gui);return project_ok?(sv_project_t*)project:NULL;}
int sv_project_get_track_count(sv_project_t* p){CHECK(gui&&p==(sv_project_t*)project);return 2;}
sv_track_t* sv_project_get_track(sv_project_t* p,int i){CHECK(gui&&p==(sv_project_t*)project&&i>=0&&i<2);return(sv_track_t*)tracks[i];}
int sv_track_get_num_groups(sv_track_t* p){CHECK(gui&&(p==(sv_track_t*)tracks[0]||p==(sv_track_t*)tracks[1]));return p==(sv_track_t*)tracks[0]?2:1;}
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* p,int i){CHECK(gui);return(sv_group_ref_t*)refs[(p==(sv_track_t*)tracks[0]?0:2)+i];}
void* sv_session_env(void){CHECK(gui);return have_env?project:NULL;}
sv_error_t sv_session_begin(void){CHECK(gui);begins++;if(begin_status==SV_OK)have_env=true;return begin_status;}
sv_error_t sv_session_wire(void){CHECK(gui);wires++;return wire_status;}
sv_error_t sv_thunk_invoke_object_setter(const void* table,void* self,void* target){
    CHECK(gui&&self==(adjusted?other_editor:editor)&&target==expected_target);
    CHECK((uintptr_t)table==(expected_group?0x14159A650ULL:0x14159BB60ULL));calls++;return invoke_status;
}
int main(void){
    editor[0]=other_editor[0]=project[0]=(uintptr_t)vt;
    for(int i=0;i<3;i++)tracks[i][0]=(uintptr_t)vt;
    for(int i=0;i<4;i++)refs[i][0]=(uintptr_t)vt;
    sv_editor_t* e=(sv_editor_t*)editor;
    CHECK(sv_editor_set_current_track(e,NULL)==SV_ERR_NULL_PTR&&sv_editor_set_current_group(e,NULL)==SV_ERR_NULL_PTR&&!dispatches);
    expected_target=tracks[0];CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[0])==SV_OK&&calls==1);
    adjusted=true;expected_group=1;expected_target=refs[2];CHECK(sv_editor_set_current_group(e,(sv_group_ref_t*)refs[2])==SV_OK&&calls==2);
    expected_target=refs[0];CHECK(sv_editor_set_current_group(NULL,(sv_group_ref_t*)refs[0])==SV_OK&&calls==3);
    expected_group=0;expected_target=tracks[1];CHECK(sv_editor_set_current_track(NULL,(sv_track_t*)tracks[1])==SV_OK&&calls==4);
    CHECK(sv_editor_set_current_track((sv_editor_t*)project,(sv_track_t*)tracks[0])==SV_ERR_INVALID_ARG);
    CHECK(sv_editor_set_current_group(e,(sv_group_ref_t*)tracks[0])==SV_ERR_INVALID_ARG);
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)refs[0])==SV_ERR_INVALID_ARG);
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[2])==SV_ERR_OUT_OF_PROJECT);
    CHECK(sv_editor_set_current_group(e,(sv_group_ref_t*)refs[3])==SV_ERR_OUT_OF_PROJECT&&calls==4);
    root_ok=false;CHECK(sv_editor_set_current_group(NULL,(sv_group_ref_t*)refs[0])==SV_ERR_NOT_READY);root_ok=true;
    project_ok=false;CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[0])==SV_ERR_NOT_READY);project_ok=true;
    have_env=false;begin_status=SV_ERR_INTERNAL;
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[1])==SV_ERR_INTERNAL&&calls==4);
    begin_status=SV_OK;wire_status=SV_ERR_NOT_READY;
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[1])==SV_ERR_NOT_READY&&calls==4);
    wire_status=SV_OK;invoke_status=SV_ERR_INTERNAL;
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[1])==SV_ERR_INTERNAL&&calls==5);
    dispatch_ok=false;
    CHECK(sv_editor_set_current_track(e,(sv_track_t*)tracks[0])==SV_ERR_NOT_READY&&calls==5);
    CHECK(begins==2&&wires==6);
    printf("Editor selection: %d failures; %d official invocations\n",failed,calls);
    return failed?1:0;
}
