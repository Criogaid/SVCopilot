/* Scoped AECA40 completion bridge. The host copies this inline target; the
 * worker keeps its context alive until the last destroy and a GUI barrier.
 * No C++ library objects, heap callable targets, credentials or raw model writes. */
typedef struct {
    HANDLE completed;
    DWORD gui, invoked_thread;
    LONG references, copies, moves, invokes, destroys, fault;
    int records, status;
    bool started, consumed, barrier;
} CatalogueCall;
typedef struct { const SvHostCatalogueCallableVtable* vtable; CatalogueCall* call; } CatalogueTarget;
_Static_assert(offsetof(SvHostCatalogueCallable,target)==0x38,"native callable target");
_Static_assert(sizeof(SvHostCatalogueCallable)==0x40,"native callable span");
_Static_assert(sizeof(CatalogueTarget)<=SV_HOST_CATALOGUE_CALLABLE_STORAGE,"inline target fits");

static void catalogue_affinity(CatalogueCall* c) {
    if(GetCurrentThreadId()!=c->gui)InterlockedExchange(&c->fault,1);
}
static void* catalogue_copy(void* self,void* storage) {
    CatalogueTarget* source=self;CatalogueCall* c=source->call;catalogue_affinity(c);
    if(!storage){InterlockedExchange(&c->fault,1);return NULL;}
    memcpy(storage,source,sizeof(*source));InterlockedIncrement(&c->copies);
    InterlockedIncrement(&c->references);return storage;
}
static void* catalogue_move(void* self,void* storage) {
    CatalogueTarget* source=self;CatalogueCall* c=source->call;catalogue_affinity(c);
    if(!storage){InterlockedExchange(&c->fault,1);return NULL;}
    /* Host destroys the moved-from inline target: retain until that destroy. */
    memcpy(storage,source,sizeof(*source));InterlockedIncrement(&c->moves);
    InterlockedIncrement(&c->references);return storage;
}
static void catalogue_invoke(void* self,void* job) {
    CatalogueCall* c=((CatalogueTarget*)self)->call;catalogue_affinity(c);
    int32_t count=-1;c->invoked_thread=GetCurrentThreadId();
    if(!read_host((uintptr_t)job+SV_CATALOGUE_JOB_FIELD_RECORD_COUNT,&count,sizeof(count))||count<0)
        InterlockedExchange(&c->fault,1);
    c->records=count;InterlockedIncrement(&c->invokes);
}
static void catalogue_destroy(void* self,bool heap) {
    CatalogueCall* c=((CatalogueTarget*)self)->call;catalogue_affinity(c);
    if(heap)InterlockedExchange(&c->fault,1); /* this path only creates inline targets */
    InterlockedIncrement(&c->destroys);
    LONG remaining=InterlockedDecrement(&c->references);
    if(remaining<0)InterlockedExchange(&c->fault,1);
    /* Unexpected affinity must preserve the pending worker/module rather than
     * claiming quiescence on a different thread. */
    if(!remaining&&GetCurrentThreadId()==c->gui)SetEvent(c->completed);
}
static const SvHostCatalogueCallableVtable s_catalogue_vtable={
    catalogue_copy,catalogue_move,catalogue_invoke,NULL,catalogue_destroy
};
static void catalogue_start_main(void* parameter) {
    CatalogueCall* c=parameter;uintptr_t app=0,table=0;int32_t phase=-1;
    unsigned char gate=1;SvVoiceArrayHeader catalogue={0};c->gui=GetCurrentThreadId();
    if(api_sv_session_is_active()||
       !read_host(SV_VA_APPLICATION,&app,sizeof(app))||!app||
       !read_host(app,&table,sizeof(table))||table!=SV_TAG_PRODUCT_REGISTRY||
       !read_host(app+SV_APP_FIELD_REGISTRY_PHASE,&phase,sizeof(phase))||phase!=0||
       !read_host(app+SV_APP_FIELD_TIMER_GATE,&gate,sizeof(gate))||gate!=0||
       !read_host(app+SV_APP_FIELD_CATALOGUE,&catalogue,sizeof(catalogue))||
       catalogue.count!=0||catalogue.capacity<0)return;
    SvHostCatalogueCallable completion={0};
    CatalogueTarget* target=(CatalogueTarget*)completion.storage;
    *target=(CatalogueTarget){&s_catalogue_vtable,c};completion.target=target;
    c->references=1;c->started=true;
    ((SvHostProductCatalogueLoadFn)SV_VA_PRODUCT_CATALOGUE_LOAD)((void*)app,&completion);
    c->consumed=completion.target==NULL;
    /* The verified entry consumes the source. Preserve unexpected evidence. */
    if(!c->consumed)InterlockedExchange(&c->fault,1);
}
static void catalogue_barrier_main(void* parameter) {
    CatalogueCall* c=parameter;
    c->barrier=GetCurrentThreadId()==c->gui&&c->references==0;
}
static int catalogue_request(yyjson_mut_doc* d,yyjson_mut_val* root) {
    CatalogueCall c={.records=-1,.status=SV_ERR_NOT_READY};
    c.completed=CreateEventW(NULL,TRUE,FALSE,NULL);if(!c.completed)return SV_ERR_NOT_READY;
    bool dispatched=api_sv_run_on_main_thread(catalogue_start_main,&c);
    if(c.started) {
        /* A running native request owns callback code/context. Observation
         * timeout must leave this worker and module alive, never free them. */
        WaitForSingleObject(c.completed,INFINITE);
        if(!api_sv_run_on_main_thread(catalogue_barrier_main,&c)||!c.barrier) {
            /* Retry only the quiescence observation, never the native request. */
            while(!c.barrier) {Sleep(10);api_sv_run_on_main_thread(catalogue_barrier_main,&c);}
        }
        c.status=!c.fault&&c.consumed&&c.invokes==1?SV_OK:SV_ERR_INTERNAL;
    }
    if(!dispatched)c.status=SV_ERR_NOT_READY;
    yyjson_mut_val* result=yyjson_mut_obj(d);yyjson_mut_obj_add_val(d,root,"catalogueFetch",result);
    yyjson_mut_obj_add_bool(d,result,"started",c.started);
    yyjson_mut_obj_add_bool(d,result,"sourceConsumed",c.consumed);
    yyjson_mut_obj_add_bool(d,result,"barrier",c.barrier);
    yyjson_mut_obj_add_uint(d,result,"gui",c.gui);
    yyjson_mut_obj_add_uint(d,result,"callbackThread",c.invoked_thread);
    yyjson_mut_obj_add_int(d,result,"copies",c.copies);yyjson_mut_obj_add_int(d,result,"moves",c.moves);
    yyjson_mut_obj_add_int(d,result,"invokes",c.invokes);yyjson_mut_obj_add_int(d,result,"destroys",c.destroys);
    yyjson_mut_obj_add_int(d,result,"remaining",c.references);yyjson_mut_obj_add_int(d,result,"fault",c.fault);
    yyjson_mut_obj_add_int(d,result,"records",c.records);
    CloseHandle(c.completed);return c.status;
}
