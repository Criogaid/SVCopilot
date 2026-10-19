/* Execute production model text getters with a real separate dispatch thread.
 * This proves SDK ownership/failure policy, not the real host ABI. */
#include "sv_internal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static LONG allocations, frees, failures, fail_malloc, fail_fls_alloc, fail_fls_set;
static DWORD gui_tid;
#define CHECK(c) do { if (!(c)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); InterlockedIncrement(&failures); } } while (0)
static void* allocate_text(size_t bytes) {
    if (InterlockedExchange(&fail_malloc, 0)) return NULL;
    void* p = malloc(bytes);
    if (p) InterlockedIncrement(&allocations);
    return p;
}
static void free_text(void* p) { if (p) InterlockedIncrement(&frees); free(p); }
static DWORD allocate_slot(PFLS_CALLBACK_FUNCTION callback) {
    if (InterlockedExchange(&fail_fls_alloc, 0)) return FLS_OUT_OF_INDEXES;
    return FlsAlloc(callback);
}
static BOOL set_slot(DWORD slot, PVOID value) {
    CHECK(GetCurrentThreadId() != gui_tid); /* adoption on caller, not GUI */
    if (InterlockedExchange(&fail_fls_set, 0)) return FALSE;
    return FlsSetValue(slot, value);
}
#define malloc allocate_text
#define free free_text
#define FlsAlloc allocate_slot
#define FlsSetValue set_slot
#include "../backend/live/sv_access.c"
#undef malloc
#undef free
#undef FlsAlloc
#undef FlsSetValue

/* Link-only boundaries for unrelated sv_access.c operations. These must never
 * execute in this read-only test; no simulated setter can make it pass. */
void* g_sessionEnv;
bool g_initialized;
sv_project_t* g_activeProject;
sv_editor_t* g_activeEditor;
sv_playback_t* g_activePlayback;
void* sv_session_document(void) { CHECK(false); return NULL; }
sv_error_t sv_session_begin(void) { CHECK(false); return SV_ERR_INTERNAL; }
sv_error_t sv_session_wire(void) { CHECK(false); return SV_ERR_INTERNAL; }
sv_error_t host_set_name(void* object, const char* name, uintptr_t core) {
    (void)object; (void)name; (void)core; CHECK(false); return SV_ERR_INTERNAL;
}
sv_error_t host_add_note(sv_note_group_t* group,sv_note_t* note) {
    (void)group;(void)note;CHECK(false);return SV_ERR_INTERNAL;
}
sv_error_t host_remove_note(sv_note_group_t* group,int index) {
    (void)group;(void)index;CHECK(false);return SV_ERR_INTERNAL;
}
sv_error_t host_set_note_value(sv_note_t* object, sv_note_group_t* group,
                              const char* method, const SvThunkVar* value) {
    (void)object; (void)group; (void)method; (void)value; CHECK(false); return SV_ERR_INTERNAL;
}
sv_error_t host_set_ref_offset(sv_group_ref_t* object, int64_t value, bool pitch) {
    (void)object; (void)value; (void)pitch; CHECK(false); return SV_ERR_INTERNAL;
}
sv_error_t host_set_track_mixer_value(sv_track_t* track, const char* method, const SvThunkVar* value) {
    (void)track; (void)method; (void)value;
    CHECK(false); return SV_ERR_UNSUPPORTED;
}
sv_error_t host_set_values(void* object, const char* method, uintptr_t type, const SvThunkVar* args, int count) {
    (void)object; (void)method; (void)type; (void)args; (void)count; CHECK(false); return SV_ERR_INTERNAL;
}

static HANDLE ready, done, gui_thread;
static CRITICAL_SECTION dispatch_lock;
static void (*job)(void*);
static void* job_arg;
static bool stopping, dispatch_enabled = true, poison_after;
enum { TEXT_COUNT = 7 };
static uintptr_t table[16], note[64], track[256], group[128], project[64], wrong[256];
static void* const receivers[TEXT_COUNT] = {note,note,note,track,group,group,project};
static char texts[TEXT_COUNT][12000];
static int casts;
static const char* const expected[TEXT_COUNT] = {"\xe4\xbd\xa0\xe5\xa5\xbd\xf0\x9f\x8e\xb5", "hh ah", "English", "track name", "group name", "123-uuid", "E:/\xe5\xb7\xa5\xe7\xa8\x8b.svp"};
static const char* lyrics(void* p) {return sv_note_get_lyrics(p);}
static const char* phonemes(void* p) {return sv_note_get_phonemes(p);}
static const char* language(void* p) {return sv_note_get_language_override(p);}
static const char* track_name(void* p) {return sv_track_get_name(p);}
static const char* group_name(void* p) {return sv_note_group_get_name(p);}
static const char* group_uuid(void* p) {return sv_note_group_get_uuid(p);}
static const char* file_name(void* p) {return sv_project_get_file_name(p);}
static const char* (*const getters[TEXT_COUNT])(void*) = {
    lyrics, phonemes, language, track_name, group_name, group_uuid, file_name
};
static const size_t fields[TEXT_COUNT] = {SV_NOTE_FIELD_LYRICS, SV_NOTE_FIELD_PHONEMES, SV_NOTE_FIELD_LANGUAGE, SV_TRACK_FIELD_NAME, SV_GROUP_FIELD_NAME, SV_GROUP_FIELD_UUID, SV_PROJECT_FIELD_FILE_NAME};

static DWORD WINAPI gui_loop(void* unused) {
    (void)unused; gui_tid = GetCurrentThreadId(); SetEvent(done);
    for (;;) {
        CHECK(WaitForSingleObject(ready, 5000) == WAIT_OBJECT_0);
        if (stopping) break;
        job(job_arg);
        if (poison_after) for (int i=0; i<TEXT_COUNT; i++) memset(texts[i], '#', strlen(texts[i]));
        SetEvent(done);
    }
    return 0;
}
bool sv_run_on_main_thread(void (*callback)(void*), void* parameter) {
    if (!dispatch_enabled) return false;
    if (GetCurrentThreadId() == gui_tid) { callback(parameter); return true; }
    EnterCriticalSection(&dispatch_lock);
    job=callback; job_arg=parameter; SetEvent(ready);
    CHECK(WaitForSingleObject(done, 5000) == WAIT_OBJECT_0);
    LeaveCriticalSection(&dispatch_lock);
    return true;
}
static void* cast(void* object, int delta, const void* source, const void* target, int flags) {
    CHECK(GetCurrentThreadId() == gui_tid && !delta && !flags);
    CHECK((uintptr_t)source == SV_TD_NESTED_OBJECT);
    CHECK((uintptr_t)target == SV_TD_NOTE || (uintptr_t)target == SV_TD_TRACK || (uintptr_t)target == SV_TD_NOTE_GROUP || (uintptr_t)target == SV_TD_PROJECT);
    casts++;
    return ((object==note && (uintptr_t)target==SV_TD_NOTE) ||
            (object==track && (uintptr_t)target==SV_TD_TRACK) ||
            (object==group && (uintptr_t)target==SV_TD_NOTE_GROUP) ||
            (object==project && (uintptr_t)target==SV_TD_PROJECT)) ? object : NULL;
}
static void map_cast(void) {
    uintptr_t address=SV_VA_DYNAMIC_CAST, target=(uintptr_t)cast;
    void* page=(void*)(address & ~(uintptr_t)65535);
    CHECK(VirtualAlloc(page, 65536, MEM_RESERVE|MEM_COMMIT, PAGE_READWRITE) == page);
    unsigned char jump[]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
    memcpy(jump+2,&target,sizeof(target)); memcpy((void*)address,jump,sizeof(jump));
    DWORD old;
    CHECK(VirtualProtect(page,65536,PAGE_EXECUTE_READ,&old));
    CHECK(FlushInstructionCache(GetCurrentProcess(),(void*)address,sizeof(jump)));
}
static void reset_text(void) {
    for (int i=0;i<TEXT_COUNT;i++) {
        strcpy(texts[i],expected[i]);
        *(char**)((char*)receivers[i]+fields[i])=texts[i];
    }
}
static void read_views(const char** values) {
    for (int i=0;i<TEXT_COUNT;i++) values[i]=getters[i](receivers[i]);
    for (int i=0;i<TEXT_COUNT;i++) {
        CHECK(values[i] != texts[i]);
        CHECK(!strcmp(values[i], expected[i]));
    }
}
static DWORD WINAPI worker(void* unused) {
    (void)unused;
    const char* values[TEXT_COUNT]; read_views(values);
    return 0;
}
static void* primary_fiber;
static VOID WINAPI fiber_worker(void* unused) {
    (void)unused;
    const char* values[TEXT_COUNT]; read_views(values);
    SwitchToFiber(primary_fiber);
    for (int i=0;i<TEXT_COUNT;i++) CHECK(!strcmp(values[i], expected[i]));
    SwitchToFiber(primary_fiber);
    CHECK(false);
}

int main(void) {
    InitializeCriticalSection(&dispatch_lock);
    ready=CreateEventW(NULL,FALSE,FALSE,NULL); done=CreateEventW(NULL,FALSE,FALSE,NULL);
    gui_thread=CreateThread(NULL,0,gui_loop,NULL,0,NULL);
    CHECK(ready && done && gui_thread);
    CHECK(WaitForSingleObject(done,5000)==WAIT_OBJECT_0);
    map_cast(); note[0]=track[0]=group[0]=project[0]=wrong[0]=(uintptr_t)table; reset_text();
    sv_note_t* object=(sv_note_t*)note;
    for (int i=0;i<TEXT_COUNT;i++) {
        CHECK(!strcmp(getters[i](NULL),""));
        CHECK(!strcmp(getters[i]((sv_note_t*)wrong),""));
        CHECK(!strcmp(getters[i](i<3 ? (void*)track : i==3 ? (void*)group : (void*)track),""));
    }
    fail_fls_alloc=1;
    CHECK(!strcmp(sv_note_get_lyrics(object),""));
    CHECK(s_note_lyrics_text.slot==FLS_OUT_OF_INDEXES && allocations==frees);
    const char* values[TEXT_COUNT]; read_views(values); /* init failure can retry */
    for (int i=0;i<TEXT_COUNT;i++) {
        const char* previous=values[i];
        fail_malloc=1; CHECK(!strcmp(getters[i](receivers[i]),""));
        CHECK(!strcmp(previous,expected[i]));
        fail_fls_set=1; CHECK(!strcmp(getters[i](receivers[i]),""));
        CHECK(!strcmp(previous,expected[i]));
        *(char**)((char*)receivers[i]+fields[i])=NULL;
        CHECK(!strcmp(getters[i](receivers[i]),""));
        CHECK(!strcmp(previous,expected[i]));
        reset_text();
    }
    int before_casts=casts;
    dispatch_enabled=false;
    for (int i=0;i<TEXT_COUNT;i++) CHECK(!strcmp(getters[i](receivers[i]),""));
    CHECK(casts==before_casts);
    dispatch_enabled=true;
    for (int i=0;i<TEXT_COUNT;i++) CHECK(!strcmp(values[i],expected[i]));

    /* Poison native bytes after GUI copy, before caller adoption/return. */
    for (int i=0;i<TEXT_COUNT;i++) {
        reset_text(); poison_after=true;
        values[i]=getters[i](receivers[i]); poison_after=false;
        CHECK(!strcmp(values[i],expected[i]) && texts[i][0]=='#');
    }
    reset_text(); read_views(values);
    LONG before=frees;
    HANDLE thread=CreateThread(NULL,0,worker,NULL,0,NULL);
    CHECK(thread && WaitForSingleObject(thread,5000)==WAIT_OBJECT_0); CloseHandle(thread);
    CHECK(frees==before+TEXT_COUNT);
    for (int i=0;i<TEXT_COUNT;i++) CHECK(!strcmp(values[i],expected[i]));

    primary_fiber=ConvertThreadToFiber(NULL); CHECK(primary_fiber);
    void* fiber=CreateFiber(0,fiber_worker,NULL); CHECK(fiber);
    SwitchToFiber(fiber);
    for (int i=0;i<TEXT_COUNT;i++) CHECK(!strcmp(values[i],expected[i]));
    SwitchToFiber(fiber);
    before=frees; DeleteFiber(fiber); CHECK(frees==before+TEXT_COUNT);
    CHECK(ConvertFiberToThread());

    for (int i=0;i<TEXT_COUNT;i++) {
        memset(texts[i],'x',11000); memcpy(texts[i]+11000,expected[0],strlen(expected[0])+1);
        const char* value=getters[i](receivers[i]);
        CHECK(strlen(value)==11000+strlen(expected[0]) && !strcmp(value,texts[i]));
        texts[i][0]=0; value=getters[i](receivers[i]); CHECK(!strcmp(value,""));
    }
    CHECK(FlsFree(s_note_lyrics_text.slot));
    CHECK(FlsFree(s_note_phonemes_text.slot));
    CHECK(FlsFree(s_note_language_text.slot));
    CHECK(FlsFree(s_track_name_text.slot));
    CHECK(FlsFree(s_group_name_text.slot));
    CHECK(FlsFree(s_group_uuid_text.slot));
    CHECK(FlsFree(s_project_file_text.slot));
    CHECK(allocations==frees);
    stopping=true; SetEvent(ready);
    CHECK(WaitForSingleObject(gui_thread,5000)==WAIT_OBJECT_0);
    CloseHandle(gui_thread); CloseHandle(ready); CloseHandle(done); DeleteCriticalSection(&dispatch_lock);
    printf("Model/Note text production reads: %ld failures, %ld/%ld copies freed; %d GUI casts\n",failures,frees,allocations,casts);
    return failures ? 1 : 0;
}
