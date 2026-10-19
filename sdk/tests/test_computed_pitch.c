/* Actual public C sampler and GUI callback, with an independent native result
 * fixture. No host attachment; real acoustic values still require live proof. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include "../core/sv_f0_contract.h"
#include <limits.h>
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures, invokes, releases, dispatches, begins;
static bool gui, allow_dispatch = true, member = true, bad_project, ready = true;
static int project, reference, ref_alias, track, environment;
static void* env;
static int64_t want_begin;
static int32_t want_step, want_count = 3;
static int result_count = 3;
static sv_error_t invoke_status = SV_OK, release_status = SV_OK;
static SvThunkVar values[3];
static SvThunkBorrowedArray array;
#define CHECK(v) do { if (!(v)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#v); failures++; } } while (0)
static void* editor_selection_typed(void* raw, uintptr_t type, size_t span) {
    (void)span; CHECK(gui);
    if (type == SV_TD_PROJECT) return raw == &project ? raw : NULL;
    if (type == SV_TD_GROUP_REF) return raw == &reference || raw == &ref_alias ? &reference : NULL;
    return NULL;
}
bool sv_run_on_main_thread(void (*fn)(void*), void* arg) {
    dispatches++;
    if (!allow_dispatch) return false;
    gui = true; fn(arg); gui = false; return true;
}
sv_project_t* sv_get_current_project(void) { CHECK(gui); return (void*)(bad_project ? &track : &project); }
int sv_project_get_track_count(sv_project_t* p) { CHECK(gui && p == (void*)&project); return 1; }
sv_track_t* sv_project_get_track(sv_project_t* p, int i) { CHECK(gui && p == (void*)&project && !i); return (void*)&track; }
int sv_track_get_num_groups(sv_track_t* t) { CHECK(gui && t == (void*)&track); return 1; }
sv_group_ref_t* sv_track_get_group_ref(sv_track_t* t, int i) { CHECK(gui && t == (void*)&track && !i); return member ? (void*)&reference : NULL; }
void* sv_session_env(void) { CHECK(gui); return env; }
sv_error_t sv_session_begin(void) { CHECK(gui); begins++; env = &environment; return SV_OK; }
sv_error_t sv_session_wire(void) { CHECK(gui); return ready ? SV_OK : SV_ERR_NOT_READY; }
void* sv_thunk_env_sv_wrapper(void) { CHECK(gui); return env; }
sv_error_t sv_thunk_wrap_object(SvThunkVar* value, void* raw) { CHECK(gui && raw == &reference); *value=(SvThunkVar){SV_THUNK_TAG_OBJECT,(uintptr_t)raw}; return SV_OK; }
sv_error_t sv_thunk_invoke(const void* table, const SvThunkVar* self, const SvThunkVar* args, int count, SvThunkVar* result) {
    CHECK(gui && count == 4 && self->value == (uintptr_t)env);
    const SvThunkTableEntry* entry = NULL;
    for (int i=0;i<sv_thunk_table_count;i++) if (!strcmp(sv_thunk_tables[i].name,"SV.getComputedPitchForGroup")) entry=&sv_thunk_tables[i];
    CHECK(entry && (uintptr_t)table == entry->table);
    CHECK(args[0].tag == SV_THUNK_TAG_OBJECT && args[0].value == (uintptr_t)&reference);
    CHECK(args[1].tag == SV_THUNK_TAG_INT64 && (int64_t)args[1].value == want_begin);
    CHECK(args[2].tag == SV_THUNK_TAG_INT64 && (int64_t)args[2].value == want_step);
    CHECK(args[3].tag == SV_THUNK_TAG_NUMBER && (int32_t)args[3].value == want_count);
    invokes++;
    array=(SvThunkBorrowedArray){0,1,0,(uintptr_t)values,3,result_count};
    *result=(SvThunkVar){SV_THUNK_TAG_ARRAY,(uintptr_t)&array};
    return invoke_status;
}
sv_error_t sv_thunk_native_release(SvThunkVar* value) {
    CHECK(gui && value->tag == SV_THUNK_TAG_ARRAY); releases++;
    memset(values,0xdd,sizeof(values)); *value=(SvThunkVar){0}; return release_status;
}
#include "computed_pitch_under_test.c"

static void seed(void) {
    const double first=59.125, third=60.75;
    values[0]=(SvThunkVar){SV_THUNK_TAG_DOUBLE,0}; memcpy(&values[0].value,&first,8);
    values[1]=(SvThunkVar){SV_THUNK_TAG_VOID,UINTPTR_MAX};
    values[2]=(SvThunkVar){SV_THUNK_TAG_DOUBLE,0}; memcpy(&values[2].value,&third,8);
}
int main(void) {
    sv_f0_sample_t out[3], before[3]; size_t count=99;
    memset(out,0x5a,sizeof(out)); memcpy(before,out,sizeof(out));
    want_begin=-5; want_step=7; seed();
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&ref_alias,-5,9,7,out,3,&count)==SV_OK);
    CHECK(count==3 && out[0].blick==-5 && out[1].blick==2 && out[2].blick==9);
    CHECK(out[0].pitch==59.125f && out[0].hasVoice && !out[1].hasVoice && out[1].pitch==0 && out[2].pitch==60.75f);
    CHECK(invokes==1 && releases==1 && begins==1);
    want_count=result_count=2; seed(); count=99;
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,-5,100,7,out,2,&count)==SV_OK && count==2 && begins==1);
    for (int which=0;which<2;which++) {
        want_begin=which ? INT64_MIN : INT64_MAX-1; want_step=1; seed();
        CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,want_begin,INT64_MAX,1,out,2,&count)==SV_OK);
        CHECK(count==2 && out[0].blick==want_begin && out[1].blick==want_begin+1);
    }
    want_begin=-5; want_step=7; want_count=3;
    for (int which=0;which<6;which++) {
        memcpy(out,before,sizeof(out)); count=99; seed();
        result_count=which==0 ? 0 : which==1 ? 2 : 3;
        if(which==2) values[1].tag=SV_THUNK_TAG_BOOL;
        if(which==3) { double bad=NAN; memcpy(&values[0].value,&bad,8); }
        invoke_status=which==4 ? SV_ERR_INVALID_ARG : SV_OK;
        release_status=which==5 ? SV_ERR_INTERNAL : SV_OK;
        sv_error_t expected=which==0 ? SV_ERR_NOT_READY : which==4 ? SV_ERR_INVALID_ARG : SV_ERR_INTERNAL;
        CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,-5,9,7,out,3,&count)==expected);
        CHECK(count==99 && !memcmp(out,before,sizeof(out)));
    }
    release_status=invoke_status=SV_OK;
    int old_calls=invokes, old_dispatches=dispatches;
    CHECK(sv_acoustics_sample_f0(NULL,(void*)&reference,0,0,1,out,3,&count)==SV_ERR_NULL_PTR);
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,1,0,1,out,3,&count)==SV_ERR_INVALID_ARG);
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,9,0,out,3,&count)==SV_ERR_INVALID_ARG);
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,INT64_MIN,INT64_MAX,1,out,SIZE_MAX,&count)==SV_ERR_OUT_OF_RANGE);
    CHECK(invokes==old_calls && dispatches==old_dispatches && count==99);
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,0,1,out,0,&count)==SV_OK && !count && dispatches==old_dispatches);
    member=false;
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,0,1,out,1,&count)==SV_ERR_OUT_OF_PROJECT);
    member=true; bad_project=true;
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,0,1,out,1,&count)==SV_ERR_OUT_OF_PROJECT);
    bad_project=false; allow_dispatch=false;
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,0,1,out,1,&count)==SV_ERR_NOT_READY);
    allow_dispatch=true; ready=false;
    CHECK(sv_acoustics_sample_f0((void*)&project,(void*)&reference,0,0,1,out,1,&count)==SV_ERR_NOT_READY && invokes==old_calls);
    printf("Computed pitch C boundary: %d failures; %d owned results/released\n",failures,releases);
    return failures ? 1 : 0;
}
