/* Production SDK semantics against isolated host-layout fixtures, never the DAW. */
#include "sv_internal.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
void* sv_thunk_env_sv_wrapper(void) { abort(); }
sv_error_t sv_thunk_invoke_voice_fields(const void* table,const SvThunkVar* self,const sv_voice_info_t* voice,uint32_t mask,SvThunkVar* out){
    (void)table;(void)self;(void)voice;(void)mask;(void)out;abort();
}

static int failures, tempo_calls, removes, meter_adds, meter_removes, seeks, play_calls, pause_calls, finishes;
static bool on_main, dispatch_enabled = true, cast_enabled = true;
static uintptr_t table[16], env_table[16], env[24];
static uintptr_t project[64], note[64], playback[64], axis[32];
static unsigned char history_manager[SV_UNDO_MANAGER_ACCESS_BYTES];
static uintptr_t nav_track[256], nav_group[128], indexed_track[128];
static uintptr_t nav_extra[96], adjusted_project[64];
static uintptr_t adjusted_ref[96];
static uintptr_t adjusted_axis[32];
static bool redirect_axis_cast;
static bool redirect_ref_cast, reject_mixer_cast;
static bool redirect_project_cast;
static int provider_calls;
static int note_collection_locks, note_collection_unlocks, note_collection_depth;
static bool reject_note_cast, adjusted_group_cast, shrink_note_collection;
static unsigned char document[0x3000];
static uintptr_t root_editor[128], root_window[64];
static void* active_window = root_window;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); failures++; } } while (0)

bool sv_run_on_main_thread(void (*callback)(void*), void* param) {
    if (!dispatch_enabled) return false;
    bool previous = on_main;
    on_main = true;
    callback(param);
    on_main = previous;
    return true;
}
static void finish(void* self) { CHECK(on_main && self == env); finishes++; }
static void bracket(void* self) { CHECK(on_main && self == project); }
static void* cast(void* object, int delta, const void* from, const void* to, int flags) {
    CHECK(on_main);
    if ((uintptr_t)to == SV_TD_MAIN_EDITOR || (uintptr_t)to == SV_TD_PLAYBACK) {
        CHECK(!delta && !flags && (uintptr_t)from == SV_TD_NESTED_OBJECT);
        if (!cast_enabled) return NULL;
        return ((uintptr_t)to == SV_TD_MAIN_EDITOR && object == root_editor) ||
               ((uintptr_t)to == SV_TD_PLAYBACK && (object == playback || object == document + SV_DOC_FIELD_PLAYBACK)) ? object : NULL;
    }
    if ((uintptr_t)to == SV_TD_PROJECT || (uintptr_t)to == SV_TD_TRACK ||
        (uintptr_t)to == SV_TD_NOTE_GROUP || (uintptr_t)to == SV_TD_PARENT_OBJECT) {
        CHECK(!delta && !flags && (uintptr_t)from == SV_TD_NESTED_OBJECT);
        if (!cast_enabled) return NULL;
        if ((uintptr_t)to == SV_TD_PROJECT && redirect_project_cast && object == project) return adjusted_project;
        if ((uintptr_t)to == SV_TD_NOTE_GROUP && adjusted_group_cast && object == nav_track) return nav_group;
        if ((uintptr_t)to == SV_TD_PARENT_OBJECT) return object == nav_track ? indexed_track : NULL;
        return ((uintptr_t)to == SV_TD_PROJECT && object == project) ||
               ((uintptr_t)to == SV_TD_TRACK && object == nav_track) ||
               ((uintptr_t)to == SV_TD_NOTE_GROUP && object == nav_group) ? object : NULL;
    }
    if ((uintptr_t)to == SV_TD_NOTE) {
        CHECK(!delta && !flags && (uintptr_t)from == SV_TD_NESTED_OBJECT);
        if (object != note || reject_note_cast) return NULL;
    }
    if ((uintptr_t)to == SV_TD_GROUP_REF || (uintptr_t)to == SV_TD_MIXER || (uintptr_t)to == SV_TD_TIMEAXIS) {
        CHECK(!delta && !flags && (uintptr_t)from == SV_TD_NESTED_OBJECT);
        if (!cast_enabled) return NULL;
        if ((uintptr_t)to == SV_TD_TIMEAXIS && redirect_axis_cast && object == axis) return adjusted_axis;
        if ((uintptr_t)to == SV_TD_GROUP_REF && redirect_ref_cast && object == nav_extra) return adjusted_ref;
        if ((uintptr_t)to == SV_TD_MIXER && reject_mixer_cast) return NULL;
        return ((uintptr_t)to == SV_TD_GROUP_REF && (object == nav_extra || object == (char*)nav_track + SV_TRACK_FIELD_MAIN_REF)) ||
               ((uintptr_t)to == SV_TD_MIXER && object == (char*)nav_track + SV_TRACK_FIELD_MIXER) ||
               ((uintptr_t)to == SV_TD_TIMEAXIS && (object == axis || object == (char*)project + SV_PROJECT_FIELD_TIMEAXIS)) ? object : NULL;
    }
    return cast_enabled ? object : NULL;
}
static int32_t provider_index(void* provider, void* indexed) {
    CHECK(on_main && provider == project && indexed == indexed_track);
    provider_calls++;
    return 7;
}
static void navigation_scalar_reads(void) {
    sv_project_t* p = (sv_project_t*)project;
    sv_track_t* t = (sv_track_t*)nav_track;
    sv_note_group_t* g = (sv_note_group_t*)nav_group;
    nav_track[0] = nav_group[0] = (uintptr_t)table;
    table[SV_INDEX_PROVIDER_SLOT_INDEX] = (uintptr_t)provider_index;
    /* All counts exceed old SDK cutoffs. Scalar checks do not require a fake
     * pointer array, and do not imply the real host supports such projects. */
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = 4097;
    CHECK(sv_project_get_track_count(p) == 4097);
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = 4095;
    CHECK(sv_track_get_num_groups(t) == 4096 && sv_track_get_num_group_refs(t) == 4096);
    *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = 100000;
    CHECK(sv_note_group_get_num_notes(g) == 100000 && sv_note_group_get_num_notes_direct(g) == 100000);
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = INT_MAX;
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = INT_MAX-1;
    *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = INT_MAX;
    CHECK(sv_project_get_track_count(p) == INT_MAX);
    CHECK(sv_track_get_num_groups(t) == INT_MAX);
    CHECK(sv_note_group_get_num_notes(g) == INT_MAX);
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = INT_MAX;
    CHECK(sv_track_get_num_groups(t) == 0); /* no signed overflow */
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_INDEX) = 123456;
    *(void**)((char*)indexed_track + SV_NESTED_FIELD_INDEX_PROVIDER) = project;
    CHECK(sv_track_get_index(t) == 7 && provider_calls == 1);
    *(void**)((char*)indexed_track + SV_NESTED_FIELD_INDEX_PROVIDER) = NULL;
    CHECK(sv_track_get_index(t) == -1 && provider_calls == 1);
    CHECK(sv_project_get_track_count(NULL) == 0 && sv_track_get_index(NULL) == 0);
    CHECK(sv_track_get_num_groups(NULL) == 0 && sv_note_group_get_num_notes(NULL) == 0);
    CHECK(sv_project_get_track_count((sv_project_t*)nav_track) == 0);
    CHECK(sv_track_get_num_groups((sv_track_t*)nav_group) == 0);
    CHECK(sv_note_group_get_num_notes((sv_note_group_t*)nav_track) == 0);
    CHECK(sv_track_get_index((sv_track_t*)nav_group) == 0 && provider_calls == 1);
    dispatch_enabled = false;
    CHECK(sv_project_get_track_count(p) == 0 && sv_track_get_index(t) == 0);
    CHECK(sv_track_get_num_group_refs(t) == 0 && sv_note_group_get_num_notes_direct(g) == 0);
    dispatch_enabled = true; cast_enabled = false;
    CHECK(sv_project_get_track_count(p) == 0 && sv_track_get_index(t) == 0);
    cast_enabled = true;
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = 0;
    printf("Navigation scalar boundaries: provider calls %d; %d failures so far\n", provider_calls, failures);
}
/* Editor navigation has its own production-slice boundary executable. */
sv_error_t host_created_models_clear(void) { return SV_OK; } /* Fixture creates no C factory owners. */
sv_error_t sv_thunk_env_sv_clear(void) { return SV_OK; }
sv_error_t host_created_note_discard(sv_note_t* note) { (void)note; CHECK(false); return SV_ERR_INTERNAL; }
int32_t sv_thunk_number_value(const SvThunkVar* value) { return (int32_t)value->value; }
sv_error_t sv_thunk_invoke_object_method(const void* table,void* self,void* target,SvThunkVar* out) {
    (void)table; (void)self; (void)target; (void)out; CHECK(false); return SV_ERR_INTERNAL;
}
sv_error_t sv_thunk_native_release(SvThunkVar* value) { value->tag=0; value->value=0; return SV_OK; }
sv_error_t sv_thunk_invoke_object_setter(const void* method, void* self, void* target) {
    (void)method; (void)self; (void)target; return SV_ERR_UNSUPPORTED;
}
sv_error_t sv_thunk_wrap_object(SvThunkVar* self, void* raw) {
    CHECK(on_main && (raw == axis || raw == playback));
    self->tag = SV_THUNK_TAG_OBJECT;
    self->value = (uintptr_t)raw;
    return SV_OK;
}
void sv_thunk_var_double(SvThunkVar* value, double number, int slot) {
    (void)slot;
    value->tag = SV_THUNK_TAG_DOUBLE;
    memcpy(&value->value, &number, sizeof(number));
}
sv_error_t sv_thunk_invoke(const void* method, const SvThunkVar* self,
                          const SvThunkVar* args, int argc, SvThunkVar* result) {
    CHECK(on_main && (self->value == (uintptr_t)axis || self->value == (uintptr_t)playback));
    if ((uintptr_t)method == 0x141599e20ULL) { /* PlaybackControl.seek: one double, void */
        double s = 0;
        memcpy(&s, &args[0].value, sizeof(s));
        CHECK(argc == 1 && args[0].tag == SV_THUNK_TAG_DOUBLE && s == 4.25);
        seeks++;
        result->tag = SV_THUNK_TAG_VOID;
        result->value = 0;
        return SV_OK;
    }
    if ((uintptr_t)method == 0x141599a88ULL) { /* removeTempoMark: one int64, bool result */
        CHECK(argc == 1 && args[0].tag == SV_THUNK_TAG_INT64 && args[0].value == 705600000);
        removes++;
        result->tag = SV_THUNK_TAG_BOOL;
        result->value = 1;
        return SV_OK;
    }
    if ((uintptr_t)method == 0x14159b850ULL) { /* removeMeasureMark: int32 measure, bool result */
        CHECK(argc == 1 && args[0].tag == SV_THUNK_TAG_NUMBER && args[0].value == 3);
        meter_removes++;
        result->tag = SV_THUNK_TAG_BOOL;
        result->value = 1;
        return SV_OK;
    }
    if ((uintptr_t)method == 0x14159bbd0ULL) { /* addMeasureMark: measure/num/den int32s */
        CHECK(argc == 3 && args[0].tag == SV_THUNK_TAG_NUMBER && args[0].value == 3
              && args[1].tag == SV_THUNK_TAG_NUMBER && args[1].value == 7
              && args[2].tag == SV_THUNK_TAG_NUMBER && args[2].value == 8);
        meter_adds++;
        result->tag = SV_THUNK_TAG_VOID;
        result->value = 0;
        return SV_OK;
    }
    CHECK((uintptr_t)method == 0x14159adf0ULL);
    CHECK(argc == 2 && args[0].tag == SV_THUNK_TAG_INT64 && args[0].value == 705600000);
    double bpm = 0;
    memcpy(&bpm, &args[1].value, sizeof(bpm));
    CHECK(args[1].tag == SV_THUNK_TAG_DOUBLE && bpm == 137.5);
    tempo_calls++;
    result->tag = SV_THUNK_TAG_VOID;
    result->value = 0;
    return SV_OK;
}
static int unexpected_tempo(void* self, const void* mark, int undo) {
    (void)self; (void)mark; (void)undo;
    CHECK(false); /* The SDK must delegate the complete operation to the official thunk. */
    return 0;
}
static int64_t duration(void* self) {
    CHECK(on_main && self == project);
    return INT64_C(9876543210);
}
static void* active_window_read(void) { CHECK(on_main); return active_window; }
static void play(void* self, uint8_t loop) {
    CHECK(on_main && self == playback && loop == 0);
    if (*(void**)((char*)self + SV_PLAYBACK_FIELD_STREAM))
        *(int32_t*)((char*)self + 0x90) = 0;
    play_calls++;
}
static void pause_transport(void* self) {
    CHECK(on_main && self == playback);
    *(int32_t*)((char*)self + 0x90) = 4;
    pause_calls++;
}
static double playhead(void* self) {
    CHECK(on_main && self == playback);
    return 12.5;
}
static void map_function(uintptr_t address, uintptr_t target) {
    const size_t region_bytes = 65536;
    void* base = (void*)(address & ~(uintptr_t)(region_bytes - 1));
    MEMORY_BASIC_INFORMATION info;
    VirtualQuery(base, &info, sizeof(info));
    if (info.State == MEM_FREE)
        CHECK(VirtualAlloc(base, region_bytes, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == base);
    DWORD previous;
    CHECK(VirtualProtect(base, region_bytes, PAGE_READWRITE, &previous));
    unsigned char jump[] = {0x48, 0xB8, 0,0,0,0,0,0,0,0, 0xFF, 0xE0};
    memcpy(jump + 2, &target, sizeof(target));
    memcpy((void*)address, jump, sizeof(jump));
    CHECK(VirtualProtect(base, region_bytes, PAGE_EXECUTE_READ, &previous));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)address, sizeof(jump)));
}
static void map_time_getters(void) {
    /* Actual22B getter instructions independently captured with IDA in
     * note-time-v1/static-v1. Exercise the native branch on offline fixtures,
     * not a reimplementation of the SDK's expected result. No DAW is loaded. */
    const unsigned char onset[] = {0x80,0xb9,0xe0,0,0,0,0,0x74,8,0x48,0x8b,0x81,0xe8,0,0,0,0xc3,0x48,0x8b,0x41,0x38,0xc3};
    unsigned char dur[sizeof(onset)];
    memcpy(dur, onset, sizeof(dur)); dur[12] = 0xf0; dur[20] = 0x40;
    map_function(SV_VA_NOTE_TIME_ONSET, 0);
    DWORD previous;
    CHECK(VirtualProtect((void*)SV_VA_NOTE_TIME_DURATION, 4096, PAGE_EXECUTE_READWRITE, &previous));
    memcpy((void*)SV_VA_NOTE_TIME_ONSET, onset, sizeof(onset));
    memcpy((void*)SV_VA_NOTE_TIME_DURATION, dur, sizeof(dur));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)SV_VA_NOTE_TIME_DURATION, 128));
    void* base = (void*)(SV_VA_NOTE_TIME_VTABLE & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(base, 65536, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == base);
    uintptr_t* vt = (uintptr_t*)SV_VA_NOTE_TIME_VTABLE;
    vt[SV_NOTE_TIME_SLOT_ONSET] = SV_VA_NOTE_TIME_ONSET;
    vt[SV_NOTE_TIME_SLOT_DURATION] = SV_VA_NOTE_TIME_DURATION;
}

static void note_collection_enter(void* collection) {
    CHECK(on_main && collection == (char*)nav_group + SV_GROUP_FIELD_NOTE_COLLECTION);
    EnterCriticalSection((CRITICAL_SECTION*)collection);
    CHECK(note_collection_depth++ == 0);
    note_collection_locks++;
    if (shrink_note_collection) *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = 0;
}

static void note_collection_leave(void* collection) {
    CHECK(on_main && collection == (char*)nav_group + SV_GROUP_FIELD_NOTE_COLLECTION);
    CHECK(--note_collection_depth == 0);
    note_collection_unlocks++;
    LeaveCriticalSection((CRITICAL_SECTION*)collection);
}

static void map_note_collection_helper(void) {
    /* Exact62B from navigation-pointers-v1/helper-static-v1; execute the real
     * lock/bounds/array/unlock instructions in this disposable test process.
     * Only imported lock calls are redirected to checked Win32 wrappers. */
    const unsigned char note_collection_code[] = {
        0x48,0x89,0x5c,0x24,0x08,0x57,0x48,0x83,0xec,0x20,0x48,0x63,0xfa,0x48,0x8b,0xd9,
        0xff,0x15,0x5a,0xc9,0xae,0x00,0x3b,0x7b,0x3c,0x73,0x0a,0x48,0x8b,0x43,0x30,0x48,
        0x8b,0x3c,0xf8,0xeb,0x02,0x33,0xff,0x48,0x8b,0xcb,0xff,0x15,0x88,0xc9,0xae,0x00,
        0x48,0x8b,0x5c,0x24,0x30,0x48,0x8b,0xc7,0x48,0x83,0xc4,0x20,0x5f,0xc3
    };
    CHECK(sizeof(note_collection_code) == 62);
    map_function(SV_VA_NOTE_COLLECTION_GET, 0);
    DWORD previous;
    CHECK(VirtualProtect((void*)SV_VA_NOTE_COLLECTION_GET, sizeof(note_collection_code), PAGE_EXECUTE_READWRITE, &previous));
    memcpy((void*)SV_VA_NOTE_COLLECTION_GET, note_collection_code, sizeof(note_collection_code));
    CHECK(VirtualProtect((void*)SV_VA_NOTE_COLLECTION_GET, sizeof(note_collection_code), previous, &previous));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)SV_VA_NOTE_COLLECTION_GET, sizeof(note_collection_code)));
    void* imports = (void*)(SV_IAT_POOL_LOCK & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(imports, 65536, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == imports);
    *(uintptr_t*)SV_IAT_POOL_LOCK = (uintptr_t)note_collection_enter;
    *(uintptr_t*)SV_IAT_POOL_UNLOCK = (uintptr_t)note_collection_leave;
}

static void note_navigation_reads(void) {
    sv_note_group_t* group = (sv_note_group_t*)nav_group;
    void* collection = (char*)nav_group + SV_GROUP_FIELD_NOTE_COLLECTION;
    InitializeCriticalSection((CRITICAL_SECTION*)collection);
    void* entries[] = {note, NULL, project};
    *(void**)((char*)nav_group + SV_GROUP_FIELD_NOTE_ARRAY) = entries;
    *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = 3;
    CHECK(sv_note_group_get_note(group, 0) == (sv_note_t*)note);
    CHECK(sv_note_group_get_note_direct(group, 0) == (sv_note_t*)note);
    CHECK(note_collection_locks == 2 && note_collection_unlocks == 2);
    CHECK(sv_note_group_get_note(group, 1) == NULL); /* native NULL child */
    CHECK(sv_note_group_get_note(group, 2) == NULL); /* readable wrong child type */
    reject_note_cast = true;
    CHECK(sv_note_group_get_note(group, 0) == NULL);
    reject_note_cast = false;
    int before = note_collection_locks;
    CHECK(sv_note_group_get_note(group, -1) == NULL);
    CHECK(sv_note_group_get_note_direct(group, 3) == NULL);
    CHECK(sv_note_group_get_note(group, INT_MAX) == NULL);
    CHECK(sv_note_group_get_note(NULL, 0) == NULL);
    CHECK(sv_note_group_get_note((sv_note_group_t*)nav_track, 0) == NULL);
    cast_enabled = false;
    CHECK(sv_note_group_get_note(group, 0) == NULL);
    cast_enabled = true; dispatch_enabled = false;
    CHECK(sv_note_group_get_note_direct(group, 0) == NULL);
    dispatch_enabled = true;
    CHECK(note_collection_locks == before);
    adjusted_group_cast = true;
    CHECK(sv_note_group_get_note((sv_note_group_t*)nav_track, 0) == (sv_note_t*)note);
    adjusted_group_cast = false;
    /* State changes after precheck: the native helper must recheck under lock. */
    shrink_note_collection = true;
    CHECK(sv_note_group_get_note(group, 0) == NULL);
    shrink_note_collection = false;
    CHECK(*(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) == 0);
    before = note_collection_locks;
    CHECK(sv_note_group_get_note(group, 0) == NULL && note_collection_locks == before);
    *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = -1;
    CHECK(sv_note_group_get_note(group, 0) == NULL && note_collection_locks == before);
    *(int32_t*)((char*)nav_group + SV_GROUP_FIELD_NOTE_COUNT) = 3;
    /* Direct isolated helper calls verify its own unsigned bounds/unlock,
     * independently of the SDK's early bounds rejection. */
    on_main = true;
    CHECK(((SvHostNoteCollectionAtFn)SV_VA_NOTE_COLLECTION_GET)(collection, -1) == NULL);
    CHECK(((SvHostNoteCollectionAtFn)SV_VA_NOTE_COLLECTION_GET)(collection, 3) == NULL);
    on_main = false;
    CHECK(note_collection_locks == note_collection_unlocks && note_collection_depth == 0);
    DeleteCriticalSection((CRITICAL_SECTION*)collection);
    printf("Note navigation: %d locked lookups; %d failures so far\n", note_collection_locks, failures);
}

static void parent_navigation_reads(void) {
    sv_project_t* p = (sv_project_t*)project;
    sv_track_t* t = (sv_track_t*)nav_track;
    sv_group_ref_t* main_ref = (sv_group_ref_t*)((char*)nav_track + SV_TRACK_FIELD_MAIN_REF);
    sv_group_ref_t* extra = (sv_group_ref_t*)nav_extra;
    void* tracks[] = {nav_track, nav_group};
    void* refs[] = {nav_extra, nav_group};
    nav_extra[0] = *(uintptr_t*)main_ref = (uintptr_t)table;
    *(uintptr_t*)((char*)nav_track + SV_TRACK_FIELD_MIXER) = (uintptr_t)table;
    *(uintptr_t*)((char*)project + SV_PROJECT_FIELD_TIMEAXIS) = (uintptr_t)table;
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = tracks;
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = 2;
    *(void**)((char*)nav_track + SV_TRACK_FIELD_REF_ARRAY) = refs;
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = 2;
    *(void**)((char*)main_ref + SV_REF_FIELD_GROUP) = nav_group;
    *(void**)((char*)nav_extra + SV_REF_FIELD_GROUP) = nav_group;
    CHECK(sv_project_get_track(p, 0) == t && sv_project_get_track(p, 1) == NULL);
    CHECK(sv_track_get_group_ref(t, 0) == main_ref && sv_track_get_main_ref(t) == main_ref);
    CHECK(sv_track_get_group_ref(t, 1) == extra && sv_track_get_group_ref(t, 2) == NULL);
    CHECK(sv_group_ref_get_target(extra) == (sv_note_group_t*)nav_group);
    CHECK(sv_track_get_main_group(t) == (sv_note_group_t*)nav_group);
    CHECK(sv_track_get_mixer(t) == (sv_mixer_t*)((char*)nav_track + SV_TRACK_FIELD_MIXER));
    CHECK(sv_project_get_time_axis(p) == (sv_timeaxis_t*)((char*)project + SV_PROJECT_FIELD_TIMEAXIS));
    CHECK(sv_project_get_track(p, -1) == NULL && sv_project_get_track(p, 2) == NULL && sv_project_get_track(p, INT_MAX) == NULL);
    CHECK(sv_track_get_group_ref(t, -1) == NULL && sv_track_get_group_ref(t, 3) == NULL && sv_track_get_group_ref(t, INT_MAX) == NULL);
    CHECK(sv_project_get_track((sv_project_t*)nav_track, 0) == NULL);
    CHECK(sv_project_get_time_axis((sv_project_t*)nav_track) == NULL);
    CHECK(sv_track_get_group_ref((sv_track_t*)project, 0) == NULL);
    CHECK(sv_track_get_main_group((sv_track_t*)project) == NULL);
    CHECK(sv_track_get_mixer((sv_track_t*)project) == NULL);
    CHECK(sv_group_ref_get_target((sv_group_ref_t*)nav_track) == NULL);
    CHECK(sv_project_get_track(NULL, 0) == NULL && sv_track_get_group_ref(NULL, 0) == NULL);
    CHECK(sv_track_get_mixer(NULL) == NULL && sv_project_get_time_axis(NULL) == NULL);
    CHECK(sv_track_get_main_group(NULL) == NULL && sv_group_ref_get_target(NULL) == NULL);
    *(void**)((char*)nav_extra + SV_REF_FIELD_GROUP) = nav_track;
    CHECK(sv_group_ref_get_target(extra) == NULL);
    *(void**)((char*)nav_extra + SV_REF_FIELD_GROUP) = NULL;
    CHECK(sv_group_ref_get_target(extra) == NULL);
    *(uintptr_t*)main_ref = 0;
    CHECK(sv_track_get_group_ref(t, 0) == NULL && sv_track_get_main_group(t) == NULL);
    *(uintptr_t*)main_ref = (uintptr_t)table;
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = -1;
    CHECK(sv_track_get_group_ref(t, 0) == NULL && sv_track_get_main_group(t) == NULL);
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = INT_MAX;
    CHECK(sv_track_get_group_ref(t, 0) == NULL); /* unrepresentable total */
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = 2;
    redirect_project_cast = true;
    adjusted_project[0] = (uintptr_t)table;
    *(void**)((char*)adjusted_project + SV_PROJECT_FIELD_TRACK_ARRAY) = tracks;
    *(int32_t*)((char*)adjusted_project + SV_PROJECT_FIELD_TRACK_COUNT) = 1;
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = NULL;
    CHECK(sv_project_get_track(p, 0) == t); /* reads adjusted Project */
    redirect_project_cast = false;
    unsigned char* guarded = VirtualAlloc(NULL, 8192, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    CHECK(guarded != NULL);
    DWORD previous;
    CHECK(VirtualProtect(guarded + 4096, 4096, PAGE_NOACCESS, &previous));
    void** last_slot = (void**)(guarded + 4096 - sizeof(void*));
    *last_slot = nav_track;
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = last_slot;
    CHECK(sv_project_get_track(p, 0) == t && sv_project_get_track(p, 1) == NULL);
    *last_slot = nav_extra;
    *(void**)((char*)nav_track + SV_TRACK_FIELD_REF_ARRAY) = last_slot;
    CHECK(sv_track_get_group_ref(t, 1) == extra && sv_track_get_group_ref(t, 2) == NULL);
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = (void*)(UINTPTR_MAX-3);
    CHECK(sv_project_get_track(p, 1) == NULL); /* pointer arithmetic overflow */
    CHECK(VirtualFree(guarded, 0, MEM_RELEASE));
    void** large = calloc(4097, sizeof(void*));
    CHECK(large != NULL);
    large[4096] = nav_track;
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = large;
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = 4097;
    CHECK(sv_project_get_track(p, 4096) == t);
    large[4095] = nav_extra;
    *(void**)((char*)nav_track + SV_TRACK_FIELD_REF_ARRAY) = large;
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = 4096;
    CHECK(sv_track_get_group_ref(t, 4096) == extra);
    free(large);
    dispatch_enabled = false;
    CHECK(sv_project_get_track(p, 0) == NULL && sv_project_get_time_axis(p) == NULL);
    CHECK(sv_track_get_group_ref(t, 0) == NULL && sv_track_get_main_group(t) == NULL);
    CHECK(sv_track_get_mixer(t) == NULL && sv_group_ref_get_target(extra) == NULL);
    dispatch_enabled = true; cast_enabled = false;
    CHECK(sv_project_get_track(p, 0) == NULL && sv_track_get_group_ref(t, 0) == NULL);
    CHECK(sv_track_get_main_group(t) == NULL && sv_project_get_time_axis(p) == NULL);
    cast_enabled = true;
    *(void**)((char*)project + SV_PROJECT_FIELD_TRACK_ARRAY) = NULL;
    *(int32_t*)((char*)project + SV_PROJECT_FIELD_TRACK_COUNT) = 0;
    *(void**)((char*)nav_track + SV_TRACK_FIELD_REF_ARRAY) = NULL;
    *(int32_t*)((char*)nav_track + SV_TRACK_FIELD_REF_COUNT) = 0;
    printf("Parent navigation pointer boundaries: %d failures so far\n", failures);
}

static void model_scalar_reads(void) {
    sv_track_t* track = (sv_track_t*)nav_track;
    sv_group_ref_t* ref = (sv_group_ref_t*)nav_extra;
    sv_mixer_t* mixer = (sv_mixer_t*)((char*)nav_track + SV_TRACK_FIELD_MIXER);
    nav_extra[0] = adjusted_ref[0] = (uintptr_t)table;
    *(uintptr_t*)mixer = (uintptr_t)table;
    const int64_t times[] = {INT64_MIN, -9007199254740995LL, 0, 9007199254740995LL, INT64_MAX};
    const int32_t pitches[] = {INT32_MIN, -24, 0, 24, INT32_MAX};
    for (size_t i = 0; i < sizeof(times)/sizeof(times[0]); i++) {
        *(int64_t*)((char*)ref + SV_REF_FIELD_TIME_OFFSET) = times[i];
        *(int32_t*)((char*)ref + SV_REF_FIELD_PITCH_OFFSET) = pitches[i];
        CHECK(sv_group_ref_get_time_offset(ref) == times[i]);
        CHECK(sv_group_ref_get_pitch_offset(ref) == (double)pitches[i]);
    }
    for (int value = 0; value < 2; value++) {
        *(uint8_t*)((char*)track + SV_TRACK_FIELD_BOUNCED) = value;
        CHECK(sv_track_is_bounced(track) == (value != 0));
        for (int solo = 0; solo < 2; solo++) {
            *(uint8_t*)((char*)mixer + SV_MIXER_FIELD_MUTED) = value;
            *(uint8_t*)((char*)mixer + SV_MIXER_FIELD_SOLO) = solo;
            CHECK(sv_track_is_muted(track) == (value != 0));
            CHECK(sv_track_is_solo(track) == (solo != 0));
        }
    }
    *(double*)((char*)mixer + SV_MIXER_FIELD_GAIN) = -12.125;
    *(double*)((char*)mixer + SV_MIXER_FIELD_PAN) = 0.875;
    CHECK(sv_mixer_get_gain_db(mixer) == -12.125 && sv_mixer_get_pan(mixer) == 0.875);
    CHECK(sv_group_ref_get_time_offset(NULL) == 0 && sv_group_ref_get_pitch_offset(NULL) == 0);
    CHECK(!sv_track_is_bounced(NULL) && !sv_track_is_muted(NULL) && !sv_track_is_solo(NULL));
    CHECK(sv_mixer_get_gain_db(NULL) == 0 && sv_mixer_get_pan(NULL) == 0);
    CHECK(sv_group_ref_get_time_offset((sv_group_ref_t*)track) == 0);
    CHECK(sv_group_ref_get_pitch_offset((sv_group_ref_t*)track) == 0);
    CHECK(!sv_track_is_bounced((sv_track_t*)ref));
    CHECK(!sv_track_is_muted((sv_track_t*)mixer) && !sv_track_is_solo((sv_track_t*)mixer));
    CHECK(sv_mixer_get_gain_db((sv_mixer_t*)track) == 0 && sv_mixer_get_pan((sv_mixer_t*)ref) == 0);
    reject_mixer_cast = true; /* Track succeeds; embedded child rejects. */
    CHECK(!sv_track_is_muted(track) && !sv_track_is_solo(track));
    reject_mixer_cast = false;
    redirect_ref_cast = true;
    *(int64_t*)((char*)adjusted_ref + SV_REF_FIELD_TIME_OFFSET) = -123456789012345LL;
    *(int32_t*)((char*)adjusted_ref + SV_REF_FIELD_PITCH_OFFSET) = -7;
    CHECK(sv_group_ref_get_time_offset(ref) == -123456789012345LL);
    CHECK(sv_group_ref_get_pitch_offset(ref) == -7);
    redirect_ref_cast = false;
    for (int kind = 0; kind < 2; kind++) {
        dispatch_enabled = kind != 0; cast_enabled = kind == 0;
        CHECK(sv_group_ref_get_time_offset(ref) == 0 && sv_group_ref_get_pitch_offset(ref) == 0);
        CHECK(!sv_track_is_bounced(track) && !sv_track_is_muted(track) && !sv_track_is_solo(track));
        CHECK(sv_mixer_get_gain_db(mixer) == 0 && sv_mixer_get_pan(mixer) == 0);
    }
    dispatch_enabled = cast_enabled = true;
    printf("Model scalar boundaries: %d failures so far\n", failures);
}

static void timeaxis_error(sv_timeaxis_t* ta, int index, sv_error_t error) {
    sv_tempo_mark_t tempo;
    sv_meter_mark_t meter;
    unsigned char tempo_before[sizeof(tempo)], meter_before[sizeof(meter)];
    memset(&tempo, 0xa5, sizeof(tempo)); memset(&meter, 0xa5, sizeof(meter));
    memcpy(tempo_before, &tempo, sizeof(tempo)); memcpy(meter_before, &meter, sizeof(meter));
    CHECK(sv_timeaxis_get_tempo(ta, index, &tempo) == error);
    CHECK(sv_timeaxis_get_meter(ta, index, &meter) == error);
    CHECK(memcmp(&tempo, tempo_before, sizeof(tempo)) == 0);
    CHECK(memcmp(&meter, meter_before, sizeof(meter)) == 0);
}

static void timeaxis_reads(void) {
    sv_timeaxis_t* ta = (sv_timeaxis_t*)axis;
    SvHostTempoMark tempo = {INT64_C(9007199254740995), 137.5, 123.25};
    SvHostMeterMark meter = {123, 7, 8, 0, INT64_C(9007199254740997)};
    void* tempos[] = {&tempo, NULL};
    void* meters[] = {&meter, NULL};
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = tempos;
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = meters;
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = 2;
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = 2;
    sv_tempo_mark_t t; sv_meter_mark_t m;
    CHECK(sv_timeaxis_get_tempo(ta, 0, &t) == SV_OK && t.blick == tempo.blick && t.bpm == tempo.bpm);
    CHECK(sv_timeaxis_get_meter(ta, 0, &m) == SV_OK && m.blick == meter.position_blick && m.measure == 123 && m.numerator == 7 && m.denominator == 8);
    timeaxis_error(ta, 1, SV_ERR_NOT_READY); /* NULL descriptor. */
    timeaxis_error(ta, 2, SV_ERR_OUT_OF_RANGE);
    timeaxis_error(ta, -1, SV_ERR_INVALID_ARG);
    timeaxis_error(NULL, 0, SV_ERR_INVALID_ARG);
    timeaxis_error((sv_timeaxis_t*)project, 0, SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_get_tempo(ta, 0, NULL) == SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_get_meter(ta, 0, NULL) == SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_get_tempo_count(NULL) == 0 && sv_timeaxis_get_meter_count((sv_timeaxis_t*)project) == 0);
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = NULL;
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = NULL;
    timeaxis_error(ta, 0, SV_ERR_NOT_READY);
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = 0;
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = 0;
    timeaxis_error(ta, 0, SV_ERR_OUT_OF_RANGE); /* Valid empty arrays need no pointer. */
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = -1;
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = -1;
    CHECK(sv_timeaxis_get_tempo_count(ta) == 0 && sv_timeaxis_get_meter_count(ta) == 0);
    timeaxis_error(ta, 0, SV_ERR_NOT_READY);
    const int counts[] = {100000, 100001, INT_MAX};
    for (size_t i = 0; i < sizeof(counts)/sizeof(counts[0]); i++) {
        *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = counts[i];
        *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = counts[i];
        CHECK(sv_timeaxis_get_tempo_count(ta) == counts[i] && sv_timeaxis_get_meter_count(ta) == counts[i]);
    }
    void** large = calloc(100001, sizeof(void*));
    CHECK(large != NULL);
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = large;
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = large;
    large[100000] = &tempo;
    CHECK(sv_timeaxis_get_tempo(ta, 100000, &t) == SV_OK && t.blick == tempo.blick);
    large[100000] = &meter;
    CHECK(sv_timeaxis_get_meter(ta, 100000, &m) == SV_OK && m.blick == meter.position_blick);
    free(large);
    unsigned char* guarded = VirtualAlloc(NULL, 8192, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    CHECK(guarded != NULL); DWORD previous;
    CHECK(VirtualProtect(guarded + 4096, 4096, PAGE_NOACCESS, &previous));
    void** slot = (void**)(guarded + 4096 - sizeof(void*));
    *slot = &tempo;
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = slot;
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = slot;
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = 2;
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = 2;
    timeaxis_error(ta, 1, SV_ERR_NOT_READY); /* Complete selected pointer slot. */
    *slot = guarded + 4096 - 16; /* First16B readable, full24B descriptor is not. */
    timeaxis_error(ta, 0, SV_ERR_NOT_READY);
    timeaxis_error((sv_timeaxis_t*)(guarded + 4096 - 16), 0, SV_ERR_INVALID_ARG);
    CHECK(VirtualFree(guarded, 0, MEM_RELEASE));
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = (void*)(UINTPTR_MAX-3);
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = (void*)(UINTPTR_MAX-3);
    timeaxis_error(ta, 1, SV_ERR_NOT_READY); /* Slot address arithmetic overflow. */
    adjusted_axis[0] = (uintptr_t)table;
    *(void**)((char*)adjusted_axis + SV_TA_FIELD_TEMPO_ARRAY) = tempos;
    *(void**)((char*)adjusted_axis + SV_TA_FIELD_METER_ARRAY) = meters;
    *(int32_t*)((char*)adjusted_axis + SV_TA_FIELD_TEMPO_COUNT) = 1;
    *(int32_t*)((char*)adjusted_axis + SV_TA_FIELD_METER_COUNT) = 1;
    redirect_axis_cast = true;
    CHECK(sv_timeaxis_get_tempo_count(ta) == 1 && sv_timeaxis_get_meter_count(ta) == 1);
    CHECK(sv_timeaxis_get_tempo(ta, 0, &t) == SV_OK && t.blick == tempo.blick);
    CHECK(sv_timeaxis_get_meter(ta, 0, &m) == SV_OK && m.measure == 123);
    redirect_axis_cast = false;
    cast_enabled = false;
    timeaxis_error(ta, 0, SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_get_tempo_count(ta) == 0 && sv_timeaxis_get_meter_count(ta) == 0);
    cast_enabled = true; dispatch_enabled = false;
    timeaxis_error(ta, 0, SV_ERR_NOT_READY);
    CHECK(sv_timeaxis_get_tempo_count(ta) == 0 && sv_timeaxis_get_meter_count(ta) == 0);
    dispatch_enabled = true;
    *(void**)((char*)axis + SV_TA_FIELD_TEMPO_ARRAY) = NULL;
    *(void**)((char*)axis + SV_TA_FIELD_METER_ARRAY) = NULL;
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = 0;
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = 0;
    printf("TimeAxis read boundaries: %d failures so far\n", failures);
}

static void root_reads(void) {
    void* root_page = (void*)(SV_VA_DOC_TREE_ROOT & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(root_page, 65536, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE) == root_page);
    *(uintptr_t*)SV_VA_DOC_TREE_ROOT = 0;
    root_editor[0] = (uintptr_t)table;
    *(uintptr_t*)(document + SV_DOC_FIELD_PLAYBACK) = (uintptr_t)table;
    *(void**)((char*)root_window + SV_WIN_FIELD_MAIN_EDITOR) = root_editor;
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_TRACK) = nav_track;
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_GROUP) = nav_extra;
    CHECK(sv_get_current_project() == (sv_project_t*)project);
    CHECK(sv_get_main_editor() == (sv_editor_t*)root_editor);
    CHECK(sv_get_playback_control() == (sv_playback_t*)(document + SV_DOC_FIELD_PLAYBACK));
    CHECK(sv_editor_get_current_track((sv_editor_t*)root_editor) == (sv_track_t*)nav_track);
    CHECK(sv_editor_get_current_group((sv_editor_t*)root_editor) == (sv_group_ref_t*)nav_extra);
    CHECK(sv_editor_get_current_track(NULL) == NULL && sv_editor_get_current_group(NULL) == NULL);
    CHECK(sv_editor_get_current_track((sv_editor_t*)project) == NULL);
    CHECK(sv_editor_get_current_group((sv_editor_t*)nav_track) == NULL);
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_TRACK) = nav_group;
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_GROUP) = nav_track;
    CHECK(sv_editor_get_current_track((sv_editor_t*)root_editor) == NULL);
    CHECK(sv_editor_get_current_group((sv_editor_t*)root_editor) == NULL);
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_TRACK) = NULL;
    *(void**)((char*)root_editor + SV_EDITOR_FIELD_CURRENT_GROUP) = NULL;
    CHECK(sv_editor_get_current_track((sv_editor_t*)root_editor) == NULL && sv_editor_get_current_group((sv_editor_t*)root_editor) == NULL);
    active_window = NULL;
    CHECK(sv_get_main_editor() == NULL && g_activeEditor == NULL); /* no cached fallback */
    active_window = root_window;
    *(void**)((char*)root_window + SV_WIN_FIELD_MAIN_EDITOR) = nav_track;
    CHECK(sv_get_main_editor() == NULL);
    *(void**)((char*)root_window + SV_WIN_FIELD_MAIN_EDITOR) = root_editor;
    CHECK(sv_project_get_duration((sv_project_t*)nav_track) == 0);
    CHECK(!strcmp(sv_project_get_file_name((sv_project_t*)nav_track), ""));
    *(void**)((char*)env + SV_ENV_FIELD_DOCUMENT) = NULL;
    CHECK(sv_get_current_project() == NULL && g_activeProject == NULL);
    CHECK(sv_get_playback_control() == NULL && g_activePlayback == NULL);
    *(void**)((char*)env + SV_ENV_FIELD_DOCUMENT) = document;
    cast_enabled = false;
    CHECK(sv_get_current_project() == NULL && sv_get_main_editor() == NULL && sv_get_playback_control() == NULL);
    CHECK(sv_project_get_duration((sv_project_t*)project) == 0);
    cast_enabled = true; dispatch_enabled = false;
    CHECK(sv_get_current_project() == NULL && sv_get_main_editor() == NULL && sv_get_playback_control() == NULL);
    CHECK(sv_project_get_duration((sv_project_t*)project) == 0);
    CHECK(sv_editor_get_current_track((sv_editor_t*)root_editor) == NULL);
    dispatch_enabled = true;
    printf("Root/project/editor read boundaries: %d failures so far\n", failures);
}

static void note_time_reads(sv_note_t* n) {
    const int64_t canonical_onset = INT64_C(9007199254740995), canonical_duration = INT64_C(705600001);
    const int64_t snapshot_onset = canonical_onset + 123, snapshot_duration = canonical_duration + 57;
    *(int64_t*)((char*)n + SV_NOTE_FIELD_ONSET) = canonical_onset;
    *(int64_t*)((char*)n + SV_NOTE_FIELD_DURATION) = canonical_duration;
    *(int64_t*)((char*)n + SV_NOTE_FIELD_SNAPSHOT_ONSET) = snapshot_onset;
    *(int64_t*)((char*)n + SV_NOTE_FIELD_SNAPSHOT_DURATION) = snapshot_duration;
    CHECK(sv_note_get_onset(n) == canonical_onset && sv_note_get_duration(n) == canonical_duration);
    *((unsigned char*)n + SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE) = 0x80;
    CHECK(sv_note_get_onset(n) == snapshot_onset && sv_note_get_duration(n) == snapshot_duration);
    CHECK(*(int64_t*)((char*)n + SV_NOTE_FIELD_ONSET) == canonical_onset);
    CHECK(*(int64_t*)((char*)n + SV_NOTE_FIELD_DURATION) == canonical_duration);
    *((unsigned char*)n + SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE) = 0;
    cast_enabled = false;
    CHECK(sv_note_get_onset(n) == 0 && sv_note_get_duration(n) == 0);
    cast_enabled = true;
    dispatch_enabled = false;
    CHECK(sv_note_get_onset(n) == 0 && sv_note_get_duration(n) == 0);
    dispatch_enabled = true;
    CHECK(sv_note_get_onset(NULL) == 0 && sv_note_get_duration(NULL) == 0);
}

static void note_scalar_reads(sv_note_t* n) {
    /* Complete20B BEA770 instructions from authoritative IDA/static-v2.
     * The branch runs against isolated memory, never writes the DAW. */
    const unsigned char getter[] = {0x48,0x8b,0x81,0x30,1,0,0,0x48,0x85,0xc0,
                                   0x74,4,0x8b,0x40,0x64,0xc3,0x8b,0x41,0x64,0xc3};
    map_function(SV_VA_NOTE_PITCH_NATIVE, 0);
    DWORD old;
    CHECK(VirtualProtect((void*)SV_VA_NOTE_PITCH_NATIVE, sizeof(getter), PAGE_EXECUTE_READWRITE, &old));
    memcpy((void*)SV_VA_NOTE_PITCH_NATIVE, getter, sizeof(getter));
    CHECK(VirtualProtect((void*)SV_VA_NOTE_PITCH_NATIVE, sizeof(getter), old, &old));
    CHECK(FlushInstructionCache(GetCurrentProcess(), (void*)SV_VA_NOTE_PITCH_NATIVE, sizeof(getter)));

    uintptr_t saved[64], snapshot[64] = {0};
    memcpy(saved, n, sizeof(saved));
    *(int32_t*)((char*)n + SV_NOTE_FIELD_PITCH) = 59;
    *(int32_t*)((char*)n + SV_NOTE_FIELD_DETUNE) = -25;
    *(int32_t*)((char*)snapshot + SV_NOTE_FIELD_PITCH) = 60;
    *(int32_t*)((char*)snapshot + SV_NOTE_FIELD_DETUNE) = 99;
    CHECK(sv_note_get_pitch(n) == 59 && sv_note_get_detune(n) == -25);
    *(uintptr_t*)((char*)n + SV_NOTE_FIELD_PITCH_SNAPSHOT) = (uintptr_t)snapshot;
    CHECK(sv_note_get_pitch(n) == 60); /* canonical59 is deliberately different */
    CHECK(sv_note_get_detune(n) == -25); /* official detune stays canonical */
    *((unsigned char*)n + SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE) = 0x80;
    CHECK(sv_note_get_pitch(n) == 60);
    *(uintptr_t*)((char*)n + SV_NOTE_FIELD_PITCH_SNAPSHOT) = 0;
    CHECK(sv_note_get_pitch(n) == 59); /* pitch snapshot uses pointer, not time flag */
    CHECK(sv_note_get_pitch_auto_mode(n) == SV_PITCH_MODE_AUTO);
    CHECK(sv_note_is_detached(n));
    *(uintptr_t*)((char*)n + SV_NESTED_FIELD_INDEX_PROVIDER) = (uintptr_t)table;
    CHECK(!sv_note_is_detached(n));

    sv_note_t* invalid[] = {NULL, (sv_note_t*)project};
    for (size_t i = 0; i < sizeof(invalid) / sizeof(*invalid); i++) {
        CHECK(sv_note_get_pitch(invalid[i]) == 0 && sv_note_get_detune(invalid[i]) == 0);
        CHECK(sv_note_get_pitch_auto_mode(invalid[i]) == SV_PITCH_MODE_MANUAL);
        CHECK(!sv_note_is_detached(invalid[i]));
    }
    cast_enabled = false;
    CHECK(sv_note_get_pitch(n) == 0 && sv_note_get_detune(n) == 0);
    CHECK(sv_note_get_pitch_auto_mode(n) == SV_PITCH_MODE_MANUAL && !sv_note_is_detached(n));
    cast_enabled = true;
    dispatch_enabled = false;
    CHECK(sv_note_get_pitch(n) == 0 && sv_note_get_detune(n) == 0);
    CHECK(sv_note_get_pitch_auto_mode(n) == SV_PITCH_MODE_MANUAL && !sv_note_is_detached(n));
    dispatch_enabled = true;
    memcpy(n, saved, sizeof(saved));
}
int main(void) {
    map_function(0x140A0B4F0ULL, (uintptr_t)cast);
    map_function(0x140C07610ULL, (uintptr_t)unexpected_tempo);
    map_function(0x140BF0690ULL, (uintptr_t)duration);
    map_function(SV_VA_GET_ACTIVE_WINDOW, (uintptr_t)active_window_read);
    map_function(0x140AB6D20ULL, (uintptr_t)play);
    map_function(0x140AB7370ULL, (uintptr_t)pause_transport);
    map_function(0x140AB7910ULL, (uintptr_t)playhead);
    map_time_getters();
    map_note_collection_helper();
    project[0] = note[0] = playback[0] = axis[0] = (uintptr_t)table;
    *(void**)((char*)project + SV_PROJECT_FIELD_UNDO_MANAGER) = history_manager;
    table[8] = (uintptr_t)bracket;
    env_table[15] = (uintptr_t)finish;
    env[0] = (uintptr_t)env_table;
    env[1] = (uintptr_t)document;
    *(uintptr_t*)(document + SV_DOC_FIELD_PROJECT) = (uintptr_t)project;
    g_sessionEnv = env;

    sv_note_t* n = (sv_note_t*)note;
    note[7] = UINT64_C(0x14159cca8); /* Note's secondary vptr, not two scalar fields. */
    note_time_reads(n);
    note_scalar_reads(n);
    navigation_scalar_reads();
    note_navigation_reads();
    parent_navigation_reads();
    model_scalar_reads();
    timeaxis_reads();
    root_reads();
    CHECK(sv_note_get_pitch_auto_mode(n) == SV_PITCH_MODE_AUTO);
    CHECK(sv_note_is_detached(n));
    note[5] = (uintptr_t)table;
    CHECK(!sv_note_is_detached(n));
    uintptr_t before[64];
    memcpy(before, note, sizeof(note));
    CHECK(sv_note_set_pitch_auto_mode(n, SV_PITCH_MODE_MANUAL) == SV_ERR_UNSUPPORTED);
    CHECK(sv_note_set_pitch_auto_mode(n, SV_PITCH_MODE_AUTO) == SV_ERR_UNSUPPORTED);
    CHECK(sv_note_set_pitch_auto_mode(n, (sv_pitch_mode_t)2) == SV_ERR_INVALID_ARG);
    CHECK(memcmp(before, note, sizeof(note)) == 0);
    CHECK(sv_note_set_pitch_auto_mode(NULL, SV_PITCH_MODE_AUTO) == SV_ERR_NULL_PTR);

    sv_project_t* p = (sv_project_t*)project;
    project[2] = (uintptr_t)axis; /* A readable decoy must not be treated as TimeAxis. */
    project[9] = (uintptr_t)table;
    CHECK(sv_project_get_time_axis(p) == (sv_timeaxis_t*)((char*)project + 0x48));
    CHECK(sv_project_get_duration(p) == INT64_C(9876543210));
    const char* name = "\xe5\xb7\xa5\xe7\xa8\x8b.svp";
    *(const char**)((char*)project + 0x178) = name;
    CHECK(strcmp(sv_project_get_file_name(p), name) == 0);

    struct { int64_t blick; double bpm, seconds; } tempo = {705600000, 137.5, 0.5};
    struct { int32_t measure, numerator, denominator, padding; int64_t blick; }
        meter = {3, 7, 8, 0, INT64_C(8467200000)};
    SvHostTempoMark origin_tempo = {0, 120.0, 0.0};
    SvHostMeterMark origin_meter = {0, 4, 4, 0, 0};
    void* tempos[] = {&tempo, &origin_tempo};
    void* meters[] = {&meter, &origin_meter};
    *(void**)((char*)axis + 0x48) = tempos;
    *(int32_t*)((char*)axis + 0x54) = 1;
    *(void**)((char*)axis + 0x38) = meters;
    *(int32_t*)((char*)axis + 0x44) = 1;
    sv_timeaxis_t* ta = (sv_timeaxis_t*)axis;
    CHECK(sv_timeaxis_get_tempo_count(ta) == 1);
    CHECK(sv_timeaxis_get_meter_count(ta) == 1);
    sv_tempo_mark_t t = {0};
    sv_meter_mark_t m = {0};
    CHECK(sv_timeaxis_get_tempo(ta, 0, &t) == SV_OK && t.blick == tempo.blick && t.bpm == tempo.bpm);
    CHECK(sv_timeaxis_get_meter(ta, 0, &m) == SV_OK && m.blick == meter.blick && m.measure == 3 && m.numerator == 7 && m.denominator == 8);
    CHECK(sv_timeaxis_get_tempo(ta, 1, &t) == SV_ERR_OUT_OF_RANGE);
    CHECK(sv_timeaxis_get_meter(ta, 1, &m) == SV_ERR_OUT_OF_RANGE);
    CHECK(sv_timeaxis_get_tempo(ta, -1, &t) == SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_tempo_mark(ta, 705600000, 137.5) == SV_OK);
    CHECK(tempo_calls == 1 && finishes == 1 && !g_sessionActive);
    /* This stub does not mutate arrays. Model two marks explicitly so the
     * normal remove path does not request the now-protected last mark. */
    *(int32_t*)((char*)axis + SV_TA_FIELD_TEMPO_COUNT) = 2;
    CHECK(sv_timeaxis_remove_tempo_mark(ta, 705600000) == SV_OK);
    CHECK(removes == 1 && tempo_calls == 1 && finishes == 2 && !g_sessionActive);
    CHECK(sv_timeaxis_add_tempo_mark(ta, 0, NAN) == SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_meter_mark(ta, 3, 7, 8) == SV_OK);
    *(int32_t*)((char*)axis + SV_TA_FIELD_METER_COUNT) = 2;
    CHECK(sv_timeaxis_remove_meter_mark(ta, 3) == SV_OK);
    CHECK(sv_timeaxis_add_meter_mark(ta, -1, 7, 8) == SV_ERR_INVALID_ARG);
    CHECK(sv_timeaxis_add_meter_mark(ta, 3, 0, 8) == SV_ERR_INVALID_ARG);
    CHECK(tempo_calls == 1 && removes == 1 && meter_adds == 1 && meter_removes == 1 && finishes == 4);

    sv_playback_t* pb = (sv_playback_t*)playback;
    /* The old fixture had no stream or position interface. Populate the
     * dependencies the official seek BODY unconditionally dereferences. */
    uintptr_t playback_stream[8]={0},playback_sample[3]={0},playback_methods[6]={0};
    playback_methods[4]=playback_methods[5]=(uintptr_t)playhead;
    playback_sample[0]=(uintptr_t)playback_methods;playback_sample[1]=(uintptr_t)playback_stream;
    *(int32_t*)((char*)playback_stream+SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE)=48000;
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=playback_stream;
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_SAMPLE_INTERFACE)=playback_sample;
    CHECK(sv_playback_seek(pb, 4.25) == SV_OK);
    CHECK(sv_playback_seek(pb, -1.0) == SV_ERR_INVALID_ARG);
    CHECK(sv_playback_seek(pb, NAN) == SV_ERR_INVALID_ARG);
    CHECK(seeks == 1 && finishes == 5);
    const sv_playback_status_t statuses[] = {SV_PLAYBACK_PLAYING, SV_PLAYBACK_STOPPED,
        SV_PLAYBACK_STOPPED, SV_PLAYBACK_LOOPING, SV_PLAYBACK_STOPPED};
    for (int i = 0; i < 5; i++) {
        *(int32_t*)((char*)playback + 0x90) = i;
        CHECK(sv_playback_get_status(pb) == statuses[i]);
    }
    CHECK(sv_playback_get_playhead(pb) == 12.5);
    /* This aggregate's small seek fixture has no audio/root graph. Exercise
     * native no-op dispatch here; full active admission is in the dedicated
     * production control suite, not a fake successful active core call. */
    *(void**)((char*)playback+SV_PLAYBACK_FIELD_STREAM)=NULL;
    CHECK(sv_playback_play(pb) == SV_OK && play_calls == 1);
    CHECK(sv_playback_pause(pb) == SV_OK && pause_calls == 1 && play_calls == 1);
    CHECK(sv_playback_get_status(pb) == SV_PLAYBACK_STOPPED);
    dispatch_enabled = false;
    CHECK(sv_playback_play(pb) == SV_ERR_NOT_READY && play_calls == 1);
    CHECK(sv_playback_pause(pb) == SV_ERR_NOT_READY && pause_calls == 1);
    CHECK(sv_timeaxis_add_tempo_mark(ta, 705600000, 137.5) == SV_ERR_NOT_READY && tempo_calls == 1);
    printf("Native layout semantics: %d failures\n", failures);
    return failures ? 1 : 0;
}
