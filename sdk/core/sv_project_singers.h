/* Shared project-binding aggregation. SDK calls only; no host ABI knowledge.
 * Included by each backend owner so static SDK libraries remain self-contained. */
#ifndef SV_PROJECT_SINGERS_H
#define SV_PROJECT_SINGERS_H
#include "sv_sdk.h"
#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { sv_singer_info_t* items; int count,capacity; } SvProjectSingers;

static sv_error_t sv_project_singers_snapshot(sv_project_t* project,SvProjectSingers* out) {
    *out=(SvProjectSingers){0};
    if(!project)return SV_ERR_NOT_READY;
    sv_error_t error=SV_ERR_NOT_READY;
    int tracks=sv_project_get_track_count(project);
    if(tracks<0)return SV_ERR_INTERNAL;
    for(int t=0;t<tracks;t++) {
        sv_track_t* track=sv_project_get_track(project,t);
        if(!track)goto fail;
        int refs=sv_track_get_num_groups(track);
        if(refs<0){error=SV_ERR_INTERNAL;goto fail;}
        for(int r=0;r<refs;r++) {
            sv_group_ref_t* ref=sv_track_get_group_ref(track,r);
            if(!ref)goto fail;
            sv_database_desc_t db;
            error=sv_group_ref_get_database(ref,&db);
            if(error!=SV_OK)goto fail;
            error=SV_ERR_NOT_READY;
            if(!memchr(db.name,0,sizeof(db.name))||!memchr(db.language,0,sizeof(db.language))||!memchr(db.version,0,sizeof(db.version))) {
                error=SV_ERR_UNSUPPORTED;goto fail;
            }
            if(!db.name[0])continue;
            bool duplicate=false;
            for(int i=0;i<out->count;i++)if(!strcmp(out->items[i].name,db.name)){duplicate=true;break;}
            if(duplicate)continue;
            if(out->count==out->capacity) {
                int next=out->capacity?(out->capacity>INT_MAX/2?INT_MAX:out->capacity*2):16;
                if(next<=out->capacity||(size_t)next>SIZE_MAX/sizeof(*out->items)){error=SV_ERR_OUT_OF_RANGE;goto fail;}
                void* memory=realloc(out->items,(size_t)next*sizeof(*out->items));
                if(!memory){error=SV_ERR_INTERNAL;goto fail;}
                out->items=memory;out->capacity=next;
            }
            sv_singer_info_t* item=&out->items[out->count++];memset(item,0,sizeof(*item));
            strcpy(item->name,db.name);strcpy(item->vdbUri,db.name);
            strcpy(item->language,db.language);strcpy(item->version,db.version);
        }
    }
    return SV_OK;
fail:
    free(out->items);*out=(SvProjectSingers){0};return error;
}

static int sv_project_singers_copy(const SvProjectSingers* snapshot,sv_singer_info_t* out,int capacity) {
    if(snapshot->count<0)return SV_ERR_INTERNAL;
    if(capacity<snapshot->count)return SV_ERR_OUT_OF_RANGE;
    if(snapshot->count)memcpy(out,snapshot->items,(size_t)snapshot->count*sizeof(*out));
    return snapshot->count;
}

static bool sv_project_singers_contains(const SvProjectSingers* snapshot,const char* name) {
    for(int i=0;i<snapshot->count;i++)if(!strcmp(name,snapshot->items[i].vdbUri))return true;
    return false;
}
#endif
