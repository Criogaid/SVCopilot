/* Actual shared collector with synthetic SDK objects; no host or disk fixture. */
#include "sv_sdk.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures,allocations,allocation_calls,fail_allocation=-1,fail_ref=-1;
static int project,track,refs[24];
static sv_database_desc_t descriptors[24];
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);failures++;}}while(0)
static void* allocate(void* p,size_t n) {
    if(allocation_calls++==fail_allocation)return NULL;
    void* result=realloc(p,n);if(result&&!p)allocations++;return result;
}
static void release(void* p){if(p)allocations--;free(p);}
#define realloc allocate
#define free release
#include "../core/sv_project_singers.h"
#undef realloc
#undef free

int sv_project_get_track_count(sv_project_t* p){CHECK(p==(void*)&project);return 1;}
sv_track_t* sv_project_get_track(sv_project_t* p,int index){CHECK(p==(void*)&project&&!index);return (void*)&track;}
int sv_track_get_num_groups(sv_track_t* p){CHECK(p==(void*)&track);return 24;}
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* p,int index){CHECK(p==(void*)&track&&index>=0&&index<24);return (void*)&refs[index];}
sv_error_t sv_group_ref_get_database(sv_group_ref_t* p,sv_database_desc_t* out){
    int index=(int)((int*)p-refs);CHECK(index>=0&&index<24);
    if(index==fail_ref)return SV_ERR_UNSUPPORTED;
    *out=descriptors[index];return SV_OK;
}

int main(void){
    for(int i=1;i<=20;i++){
        snprintf(descriptors[i].name,sizeof(descriptors[i].name),"Singer %02d",i);
        strcpy(descriptors[i].language,"language");strcpy(descriptors[i].version,"201");
    }
    descriptors[21]=descriptors[1];strcpy(descriptors[21].language,"duplicate later");
    SvProjectSingers snapshot;CHECK(sv_project_singers_snapshot((void*)&project,&snapshot)==SV_OK);
    CHECK(snapshot.count==20&&allocations==1);
    CHECK(!strcmp(snapshot.items[0].language,"language")&&!strcmp(snapshot.items[19].name,"Singer 20"));
    CHECK(sv_project_singers_contains(&snapshot,"Singer 20"));
    CHECK(!sv_project_singers_contains(&snapshot,"__Singer 01__"));
    sv_singer_info_t out[20],old[20];memset(out,0xA5,sizeof(out));memcpy(old,out,sizeof(out));
    CHECK(sv_project_singers_copy(&snapshot,out,19)==SV_ERR_OUT_OF_RANGE&&!memcmp(out,old,sizeof(out)));
    CHECK(sv_project_singers_copy(&snapshot,out,20)==20&&!strcmp(out[19].vdbUri,"Singer 20"));
    release(snapshot.items);CHECK(!allocations);
    fail_ref=7;CHECK(sv_project_singers_snapshot((void*)&project,&snapshot)==SV_ERR_UNSUPPORTED&&!snapshot.items&&!snapshot.count&&!allocations);
    fail_ref=-1;allocation_calls=0;fail_allocation=1;
    CHECK(sv_project_singers_snapshot((void*)&project,&snapshot)==SV_ERR_INTERNAL&&!snapshot.items&&!snapshot.count&&!allocations);
    fail_allocation=-1;memset(descriptors[8].name,'x',sizeof(descriptors[8].name));
    CHECK(sv_project_singers_snapshot((void*)&project,&snapshot)==SV_ERR_UNSUPPORTED&&!allocations);
    CHECK(sv_project_singers_snapshot(NULL,&snapshot)==SV_ERR_NOT_READY&&!snapshot.items);
    printf("Project binding collection: %d failures\n",failures);return failures?1:0;
}
