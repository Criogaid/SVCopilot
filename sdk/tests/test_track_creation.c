/* Actual C factory/attachment owner with native/session stubs, NOT host proof.
 * Verify public lifetime, failure rollback and preflight before mutation. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
typedef struct { uint64_t words[0x620/8]; unsigned char main_group[0x2d0]; bool alive; bool track; bool note; char name[128]; } Model;
typedef struct Wrapper { void* raw; int references; struct Wrapper* next; } Wrapper;
static Wrapper* wrappers;
static Model models[24];
static int used, failed, creates, deletes, attaches, additions, releases, begins, finishes, dispatches, lookups;
static bool gui, dispatch_ok=true, allocation_fail, wire_fail, cleanup_fail, invalid_factory;
static unsigned char project[0x400], foreign[0x400], library[0x2d0], environment[SV_LUA_ENV_SIZE];
static const char* library_uuid="library-uuid";
static uintptr_t model_table[4];
static int project_count=3, removal_calls, removal_index, boundaries;
static bool selected_available=true;
static void* removal_tracks[3];
static bool instrumental[3], editor_available=true;
static int current_track=0, missing_track=-1, instrumental_reads;
static sv_error_t instrumental_error=SV_OK;
static uintptr_t instrumental_result=SV_THUNK_TAG_BOOL;
static sv_error_t removal_error=SV_OK, finish_error=SV_OK, boundary_error=SV_OK;
static uintptr_t removal_result=SV_THUNK_TAG_VOID;
void* g_sessionEnv;
bool g_sessionActive;
int g_sessionCommitCount;
#define CHECK(c) do { if (!(c)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#c); failed++; } } while (0)
static Model* model(void* raw) { for(int i=0;i<used;i++) if(models[i].words==raw) return &models[i]; return NULL; }
static void* cast(void* raw,int delta,const void* from,const void* to,int flags) {
    CHECK(gui&&!delta&&!flags&&(uintptr_t)from==SV_TD_NESTED_OBJECT);
    if((uintptr_t)to==SV_TD_PROJECT) return raw==project||raw==foreign?raw:NULL;
    if((uintptr_t)to==SV_TD_NOTE_GROUP) return raw==library?raw:NULL;
    Model* m=model(raw);
    return m&&m->alive&&((uintptr_t)to==(m->note?SV_TD_NOTE:m->track?SV_TD_TRACK:SV_TD_GROUP_REF))?raw:NULL;
}
static void* allocate(size_t n,size_t size) { return allocation_fail?NULL:calloc(n,size); }
#undef SV_VA_DYNAMIC_CAST
#define SV_VA_DYNAMIC_CAST ((uintptr_t)cast)
#define calloc allocate
#include "../backend/live/sv_track.c"
#undef calloc

static Wrapper* wrapper(uintptr_t p) { for(Wrapper* w=wrappers;w;w=w->next)if((uintptr_t)w==p)return w;return NULL; }
static void make_var(SvThunkVar* out,void* raw) { Wrapper* w=malloc(sizeof(*w));w->raw=raw;w->references=1;w->next=wrappers;wrappers=w;*out=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)w}; }
static Model* make_model(bool track) {
    CHECK(used<24);Model* m=&models[used++];memset(m,0,sizeof(*m));m->alive=true;m->track=track;m->words[0]=(uintptr_t)model_table;creates++;
    if(track) *(const char**)(m->main_group+SV_GROUP_FIELD_UUID)="main-uuid";
    return m;
}
bool sv_run_on_main_thread(void(*callback)(void*),void* arg) { dispatches++;if(!dispatch_ok)return false;bool prior=gui;gui=true;callback(arg);gui=prior;return true; }
sv_error_t sv_session_begin(void) { CHECK(gui);begins++;g_sessionEnv=environment;g_sessionActive=true;return SV_OK; }
bool sv_session_is_active(void) { return g_sessionActive; }
sv_error_t sv_session_wire(void) { CHECK(gui);if(wire_fail)return SV_ERR_NOT_READY;*(void**)(environment+SV_ENV_FIELD_DOCUMENT)=project;return SV_OK; }
sv_error_t sv_session_finish(void) { CHECK(gui&&g_sessionActive);finishes++;g_sessionActive=false;return finish_error; }
sv_error_t sv_session_end(void) { bool prior=gui;gui=true;sv_error_t rc=host_created_models_clear();if(rc==SV_OK){g_sessionEnv=NULL;g_sessionActive=false;}gui=prior;return rc; }
sv_project_t* sv_get_current_project(void) { CHECK(gui);return (void*)project; }
sv_error_t sv_project_new_undo_record(sv_project_t* p) { CHECK(gui&&p==(void*)project);boundaries++;return boundary_error; }
int sv_project_get_track_count(sv_project_t* p) { CHECK(gui&&(p==(void*)project||p==(void*)foreign));return project_count; }
sv_track_t* sv_project_get_track(sv_project_t* p,int index) { CHECK(gui&&(p==(void*)project||p==(void*)foreign)&&index>=0&&index<project_count);return selected_available&&index!=missing_track?removal_tracks[index]:NULL; }
sv_editor_t* sv_get_main_editor(void) { CHECK(gui);return editor_available?(void*)environment:NULL; }
sv_track_t* sv_editor_get_current_track(sv_editor_t* editor) { CHECK(gui&&editor==(void*)environment);return current_track<0?NULL:removal_tracks[current_track]; }
void* sv_thunk_env_sv_wrapper(void) { CHECK(gui);return project; }
void* sv_thunk_probe_wrapper(void* wrapper) { CHECK(gui);return wrapper?((Wrapper*)wrapper)->raw:NULL; }
sv_error_t sv_thunk_wrap_object(SvThunkVar* out,void* raw) { CHECK(gui);*out=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)raw};return SV_OK; }
void sv_thunk_var_number(SvThunkVar* out,int32_t n) { *out=(SvThunkVar){SV_THUNK_TAG_NUMBER,(uint32_t)n}; }
int32_t sv_thunk_number_value(const SvThunkVar* value) { return (int32_t)value->value; }
int sv_track_get_num_groups(sv_track_t* t) { CHECK(gui);return 1+*(int32_t*)((char*)t+SV_TRACK_FIELD_REF_COUNT); }
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* t,int i) { CHECK(gui&&i>=0);if(!i)return (void*)model(t)->main_group;return ((void**)*(uintptr_t*)((char*)t+SV_TRACK_FIELD_REF_ARRAY))[i-1]; }
sv_note_group_t* sv_track_get_main_group(sv_track_t* t) { CHECK(gui);return (void*)model(t)->main_group; }
static void destroy_model(Model* m) {
    CHECK(m->alive);m->alive=false;deletes++;
    if(m->track) { int n=*(int32_t*)((char*)m->words+SV_TRACK_FIELD_REF_COUNT);void** refs=*(void***)((char*)m->words+SV_TRACK_FIELD_REF_ARRAY);for(int i=0;i<n;i++)destroy_model(model(refs[i]));free(refs); }
}
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    CHECK(gui);if(!value->tag&&!value->value)return SV_OK;
    if(cleanup_fail&&value->tag==SV_THUNK_TAG_OBJECT){cleanup_fail=false;return SV_ERR_INTERNAL;}
    releases++;
    if(value->tag==SV_THUNK_TAG_OBJECT) {
        Wrapper* w=wrapper(value->value);CHECK(w);if(!w)return SV_ERR_INVALID_ARG;
        if(--w->references==0){
            Wrapper** slot=&wrappers;while(*slot!=w)slot=&(*slot)->next;*slot=w->next;
            Model* m=model(w->raw);if(m&&m->alive&&!*(void**)((char*)m->words+SV_NESTED_FIELD_INDEX_PROVIDER))destroy_model(m);free(w);
        }
    }
    *value=(SvThunkVar){0};return SV_OK;
}
sv_error_t sv_thunk_invoke(const void* table,const SvThunkVar* self,const SvThunkVar* args,int count,SvThunkVar* result) {
    CHECK(gui&&g_sessionActive);const char* name=NULL;
    for(int i=0;i<sv_thunk_table_count;i++)if(sv_thunk_tables[i].table==(uintptr_t)table)name=sv_thunk_tables[i].name;
    CHECK(name);if(!name)return SV_ERR_INTERNAL;
    *result=(SvThunkVar){SV_THUNK_TAG_VOID,0};
    if(!strcmp(name,"SV.create")) {
        CHECK(count==2&&self->value==(uintptr_t)project);
        if(invalid_factory){*result=(SvThunkVar){SV_THUNK_TAG_BOOL,0};return SV_OK;}
        bool track=!strcmp((const char*)args[0].value,"Track");Model* m=make_model(track);
        m->note=!strcmp((const char*)args[0].value,"Note");
        if(m->note) CHECK(args[1].tag==SV_THUNK_TAG_VOID);
        if(!track&&!m->note) {
            Wrapper* w=wrapper(args[1].value);CHECK(w);if(!w)return SV_ERR_INVALID_ARG;
            /* Model the BODY's two owning copies, including their cleanup. */
            w->references+=2;SvThunkVar copy=args[1];CHECK(sv_thunk_native_release(&copy)==SV_OK);copy=args[1];CHECK(sv_thunk_native_release(&copy)==SV_OK);
            CHECK(w->references==1);
            *(const char**)((char*)m->words+SV_REF_FIELD_TARGET_UUID)=*(const char**)((char*)w->raw+SV_GROUP_FIELD_UUID);
        }
        make_var(result,m->words);
    } else if(!strcmp(name,"Track.setName")) {
        CHECK(count==1);Model* m=model(((Wrapper*)self->value)->raw);CHECK(m&&m->track);snprintf(m->name,sizeof(m->name),"%s",(char*)args[0].value);
    } else if(!strcmp(name,"Track.getGroupReference")) { CHECK(count==1&&args[0].value==1);make_var(result,model((void*)self->value)->main_group); }
    else if(!strcmp(name,"NoteGroupReference.getTarget")) { CHECK(count==0&&wrapper(self->value));make_var(result,wrapper(self->value)->raw); }
    else if(!strcmp(name,"Project.getNumNoteGroupsInLibrary")) { CHECK(count==0);sv_thunk_var_number(result,1); }
    else if(!strcmp(name,"Project.getNoteGroup")) { CHECK(count==1&&args[0].value==1);lookups++;make_var(result,library); }
    else if(!strcmp(name,"Project.removeTrack")) { CHECK(count==1&&self->value==(uintptr_t)project&&args[0].tag==SV_THUNK_TAG_INT64&&args[0].value==(uintptr_t)(removal_index+1));removal_calls++;result->tag=removal_result;return removal_error; }
    else if(!strcmp(name,"NoteGroupReference.isInstrumental")) {
        CHECK(!count&&!args);instrumental_reads++;bool found=false;
        for(int i=0;i<3;i++) if(self->value==(uintptr_t)model(removal_tracks[i])->main_group) {
            *result=(SvThunkVar){instrumental_result,instrumental[i]};found=true;
        }
        CHECK(found);return instrumental_error;
    }
    else CHECK(false);
    return SV_OK;
}
static void append_ref(void* track,void* ref) {
    int* n=(int*)((char*)track+SV_TRACK_FIELD_REF_COUNT);void*** refs=(void***)((char*)track+SV_TRACK_FIELD_REF_ARRAY);
    *refs=realloc(*refs,(size_t)(*n+1)*sizeof(void*));(*refs)[(*n)++]=ref;*(void**)((char*)ref+SV_NESTED_FIELD_INDEX_PROVIDER)=track;
}
sv_error_t sv_thunk_invoke_object_method(const void* table,void* self,void* argument,SvThunkVar* result) {
    CHECK(gui&&g_sessionActive);
    const SvThunkTableEntry* add=track_method("Project.addTrack",1);
    if((uintptr_t)table==add->table) { CHECK(self==project&&!*(void**)((char*)argument+SV_NESTED_FIELD_INDEX_PROVIDER));*(void**)((char*)argument+SV_NESTED_FIELD_INDEX_PROVIDER)=project;attaches++;sv_thunk_var_number(result,attaches); }
    else { CHECK(self!=project);append_ref(self,argument);additions++;sv_thunk_var_number(result,sv_track_get_num_groups(self)); }
    return SV_OK;
}
static sv_error_t direct_clear(void) { bool prior=gui;gui=true;sv_error_t rc=host_created_models_clear();gui=prior;return rc; }
int main(void) {
    *(uintptr_t*)project=*(uintptr_t*)foreign=*(uintptr_t*)library=(uintptr_t)model_table;*(const char**)(library+SV_GROUP_FIELD_UUID)=library_uuid;
    int prior_dispatch=dispatches;CHECK(!sv_track_create("\xc0\xaf")&&dispatches==prior_dispatch);
    allocation_fail=true;CHECK(!sv_track_create("x")&&!creates&&!begins);allocation_fail=false;
    dispatch_ok=false;CHECK(!sv_track_create("x"));CHECK(sv_project_add_track((void*)project,(void*)project)==SV_ERR_NOT_READY);dispatch_ok=true;
    sv_track_t* t=sv_track_create(NULL);CHECK(t&&model(t)->alive&&!strcmp(model(t)->name,"")&&!g_sessionActive&&finishes==1&&!deletes);
    CHECK(sv_track_add_main_group_ref(NULL)==SV_ERR_NULL_PTR);
    CHECK(sv_track_add_main_group_ref((void*)project)==SV_ERR_INVALID_ARG);
    CHECK(sv_project_add_track(NULL,t)==SV_ERR_NULL_PTR);
    CHECK(sv_project_add_track((void*)project,(void*)project)==SV_ERR_INVALID_ARG);
    CHECK(sv_project_add_track((void*)foreign,t)==SV_ERR_OUT_OF_PROJECT&&!attaches&&model(t)->alive);
    CHECK(sv_project_add_track((void*)project,t)==SV_OK&&attaches==1&&model(t)->alive&&!s_created_models);
    int before_create=creates;CHECK(sv_track_add_main_group_ref(t)==SV_ERR_INVALID_ARG&&creates==before_create);
    CHECK(sv_project_add_track((void*)project,t)==SV_ERR_INVALID_ARG&&attaches==1);
    CHECK(sv_session_end()==SV_OK&&model(t)->alive);
    gui=true;CHECK(sv_session_begin()==SV_OK);gui=false;
    sv_track_t* a=sv_track_create("中文 🎵"), *b=sv_track_create("other");
    Model* am=model(a), *bm=model(b);
    CHECK(a&&b&&a!=b&&am&&bm&&g_sessionActive);
    if(am&&bm) CHECK(!strcmp(am->name,"中文 🎵")&&!strcmp(bm->name,"other"));
    gui=true;CHECK(sv_session_finish()==SV_OK);gui=false;CHECK(model(a)->alive&&model(b)->alive);
    CHECK(sv_track_add_main_group_ref(a)==1&&additions==1&&*(int32_t*)((char*)a+SV_TRACK_FIELD_REF_COUNT)==1);
    CHECK(sv_project_add_track((void*)project,a)==SV_ERR_OUT_OF_PROJECT&&attaches==1&&lookups==1&&model(a)->alive);
    CHECK(sv_session_end()==SV_OK&&!model(a)->alive&&!model(b)->alive);
    t=sv_track_create("valid library");Model* ref=make_model(false);*(const char**)((char*)ref->words+SV_REF_FIELD_TARGET_UUID)=library_uuid;append_ref(t,ref->words);
    CHECK(sv_project_add_track((void*)project,t)==SV_OK&&attaches==2&&lookups==2&&model(t)->alive);
    CHECK(sv_session_end()==SV_OK&&model(t)->alive);
    t=sv_track_create("cleanup retry");cleanup_fail=true;CHECK(direct_clear()==SV_ERR_INTERNAL&&model(t)->alive&&s_created_models);
    CHECK(direct_clear()==SV_OK&&!model(t)->alive&&!s_created_models);
    CHECK(sv_session_end()==SV_OK);
    invalid_factory=true;CHECK(!sv_track_create("bad result")&&!s_created_models);invalid_factory=false;
    memset(environment,0,sizeof(environment));wire_fail=true;CHECK(!sv_track_create("wire fail")&&!s_created_models&&!g_sessionActive);wire_fail=false;
    CHECK(sv_session_end()==SV_OK);
    for(int i=0;i<3;i++)removal_tracks[i]=make_model(true)->words;
    int start_begins=begins,start_boundaries=boundaries,start_removals=removal_calls;
    CHECK(sv_project_remove_track(NULL,0)==SV_ERR_INVALID_ARG);
    CHECK(sv_project_remove_track((void*)project,-1)==SV_ERR_INVALID_ARG);
    CHECK(sv_project_remove_track((void*)library,0)==SV_ERR_INVALID_ARG);
    CHECK(sv_project_remove_track((void*)project,3)==SV_ERR_OUT_OF_RANGE);
    CHECK(sv_project_remove_track((void*)project,INT_MAX)==SV_ERR_OUT_OF_RANGE);
    selected_available=false;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY);selected_available=true;
    dispatch_ok=false;CHECK(sv_project_remove_track((void*)1,0)==SV_ERR_NOT_READY);dispatch_ok=true;
    CHECK(begins==start_begins&&boundaries==start_boundaries&&removal_calls==start_removals);
    /* Rejected notification states must not enter the mutator or create undo.
     * A count-only guard would miss the two instrumental survivors case. */
    project_count=1;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY&&!g_sessionActive);
    project_count=3;instrumental[1]=instrumental[2]=true;
    CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY&&!g_sessionActive);
    gui=true;CHECK(sv_session_begin()==SV_OK);gui=false;int guard_finishes=finishes;
    CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY&&g_sessionActive&&finishes==guard_finishes);
    CHECK(sv_session_end()==SV_OK);
    instrumental[1]=instrumental[2]=false;
    editor_available=false;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY);editor_available=true;
    current_track=-1;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY);current_track=0;
    missing_track=1;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_NOT_READY);missing_track=-1;
    instrumental_error=SV_ERR_UNSUPPORTED;
    CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_UNSUPPORTED);instrumental_error=SV_OK;
    instrumental_result=SV_THUNK_TAG_NUMBER;
    CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_INTERNAL);instrumental_result=SV_THUNK_TAG_BOOL;
    CHECK(boundaries==start_boundaries&&removal_calls==start_removals&&instrumental_reads>0);
    for(removal_index=0;removal_index<3;removal_index++) CHECK(sv_project_remove_track((void*)project,removal_index)==SV_OK&&!g_sessionActive);
    CHECK(removal_calls==start_removals+3);
    CHECK(sv_project_remove_track((void*)foreign,0)==SV_ERR_OUT_OF_PROJECT&&!g_sessionActive&&removal_calls==start_removals+3);
    gui=true;CHECK(sv_session_begin()==SV_OK);gui=false;int start_finishes=finishes;removal_index=1;
    CHECK(sv_project_remove_track((void*)project,removal_index)==SV_OK&&g_sessionActive&&finishes==start_finishes);
    CHECK(sv_session_end()==SV_OK);
    removal_result=SV_THUNK_TAG_BOOL;CHECK(sv_project_remove_track((void*)project,removal_index)==SV_ERR_INTERNAL);removal_result=SV_THUNK_TAG_VOID;
    finish_error=SV_ERR_NOT_READY;removal_error=SV_ERR_UNSUPPORTED;
    CHECK(sv_project_remove_track((void*)project,removal_index)==SV_ERR_UNSUPPORTED);
    removal_error=SV_OK;CHECK(sv_project_remove_track((void*)project,removal_index)==SV_ERR_NOT_READY);finish_error=SV_OK;
    int before_removals=removal_calls;boundary_error=SV_ERR_INTERNAL;
    CHECK(sv_project_remove_track((void*)project,removal_index)==SV_ERR_INTERNAL&&removal_calls==before_removals);boundary_error=SV_OK;
    project_count=0;CHECK(sv_project_remove_track((void*)project,0)==SV_ERR_OUT_OF_RANGE);project_count=3;
    CHECK(sv_session_end()==SV_OK);
    /* Note factory uses the actual shared owner, across implicit/explicit
     * finish, host attachment, failure cleanup and retryable discard. */
    int note_creates=creates;
    dispatch_ok=false;CHECK(!sv_note_create()&&creates==note_creates);dispatch_ok=true;
    allocation_fail=true;CHECK(!sv_note_create()&&creates==note_creates);allocation_fail=false;
    sv_note_t* first=sv_note_create();
    CHECK(first&&model(first)->note&&model(first)->alive&&!g_sessionActive&&s_created_models);
    CHECK(sv_session_end()==SV_OK&&!model(first)->alive&&!s_created_models);
    /* Selective batch cleanup must preserve another caller's detached owner
     * and skip an already transferred wrapper. */
    first=sv_note_create();sv_note_t* second=sv_note_create();
    gui=true;
    CHECK(host_created_note_discard_if_owned(first)==SV_OK&&!model(first)->alive);
    CHECK(host_created_note_discard_if_owned(first)==SV_OK&&model(second)->alive);
    gui=false;
    CHECK(sv_session_end()==SV_OK&&!model(second)->alive&&!s_created_models);
    gui=true;CHECK(sv_session_begin()==SV_OK);gui=false;
    first=sv_note_create();second=sv_note_create();
    CHECK(first&&second&&first!=second&&g_sessionActive&&model(first)->alive&&model(second)->alive);
    gui=true;CHECK(sv_session_finish()==SV_OK);gui=false;
    CHECK(model(first)->alive&&model(second)->alive);
    *(void**)((char*)first+SV_NESTED_FIELD_INDEX_PROVIDER)=library;
    gui=true;CHECK(host_created_note_discard(first)==SV_OK);
    CHECK(host_created_note_discard_if_owned(first)==SV_OK);gui=false;
    CHECK(model(first)->alive&&sv_session_end()==SV_OK&&!model(second)->alive&&model(first)->alive);
    first=sv_note_create();cleanup_fail=true;
    CHECK(sv_session_end()==SV_ERR_INTERNAL&&model(first)->alive&&s_created_models);
    CHECK(sv_session_end()==SV_OK&&!model(first)->alive&&!s_created_models);
    invalid_factory=true;CHECK(!sv_note_create()&&!s_created_models);invalid_factory=false;
    CHECK(sv_session_end()==SV_OK);
    memset(environment,0,sizeof(environment));wire_fail=true;
    CHECK(!sv_note_create()&&!s_created_models&&!g_sessionActive);wire_fail=false;
    finish_error=SV_ERR_NOT_READY;note_creates=deletes;
    CHECK(!sv_note_create()&&!s_created_models&&deletes==note_creates+1);finish_error=SV_OK;
    CHECK(sv_session_end()==SV_OK);
    for(int i=0;i<used;i++)if(models[i].alive)destroy_model(&models[i]);
    CHECK(creates==deletes&&!s_created_models&&!wrappers);
    printf("Track/Note C ownership: %d failures; %d models/%d deletions, %d attachments/%d library lookups\n",failed,creates,deletes,attaches,lookups);
    return failed?1:0;
}
