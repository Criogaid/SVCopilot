/* Exercise the borrowed context and exact inline copy/move/destroy lifetime.
 * Uses synthetic allocations only; never starts a host or network request. */
#define SV_PROBE_DLL
#define SV_PROBE_CATALOGUE
#include "probe_track_removal_native.c"
#include <assert.h>

int main(void) {
    CatalogueCall call={.gui=GetCurrentThreadId(),.references=1,.records=-1};
    call.completed=CreateEventW(NULL,TRUE,FALSE,NULL);assert(call.completed);
    CatalogueTarget source={&s_catalogue_vtable,&call};
    SvHostCatalogueCallable copied={0},moved={0};
    copied.target=source.vtable->copy(&source,copied.storage);assert(copied.target);
    source.vtable->destroy(&source,false);memset(&source,0xA5,sizeof(source));
    CatalogueTarget* first=copied.target;
    moved.target=first->vtable->move(first,moved.storage);assert(moved.target);
    first->vtable->destroy(first,false);memset(&copied,0xA5,sizeof(copied));
    assert(call.references==1&&WaitForSingleObject(call.completed,0)==WAIT_TIMEOUT);
    unsigned char job[16]={0};int32_t count=3;memcpy(job+12,&count,sizeof(count));
    CatalogueTarget* final=moved.target;final->vtable->invoke(final,job);
    assert(call.invokes==1&&call.records==3&&call.invoked_thread==call.gui);
    assert(WaitForSingleObject(call.completed,0)==WAIT_TIMEOUT);
    final->vtable->destroy(final,false);
    assert(call.references==0&&call.destroys==3&&call.copies==1&&call.moves==1&&!call.fault);
    assert(WaitForSingleObject(call.completed,0)==WAIT_OBJECT_0);
    catalogue_barrier_main(&call);assert(call.barrier);CloseHandle(call.completed);
    puts("Catalogue completion: inline context survives source destruction, final destroy signals completion");
    return 0;
}
