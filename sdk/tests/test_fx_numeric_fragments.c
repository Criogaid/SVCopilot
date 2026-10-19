/* Execute admitted arithmetic bytes in this disposable test process only.
 * No target PID, process handles, host imports or complete setter calls. */
#include <windows.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <xmmintrin.h>

typedef struct {
    double input;
    uintptr_t receiver;
    double xmm[6];
    uint64_t stack[64];
} FxFragmentContext;
_Static_assert(offsetof(FxFragmentContext, stack)==64,"assembly frame input");
extern void fx_call_fragment(void* code, FxFragmentContext* context);
#include "fx_numeric_fixture.h"

int main(void) {
    unsigned bad=0;
    const unsigned original_mxcsr=_mm_getcsr();
    for(size_t i=0;i<sizeof(fx_cases)/sizeof(fx_cases[0]);i++) {
        const FxFixtureCase* test=&fx_cases[i];
        if(test->offset<0 || test->offset>252)return 4;
        const size_t offset=(size_t)test->offset;
        unsigned char model[256];memset(model,0xa5,sizeof(model));
        FxFragmentContext context={0};
        memcpy(&context.input,&test->input,sizeof(test->input));
        context.receiver=test->indexed ? 3u*test->index : (uintptr_t)model;
        for(int j=0;j<6;j++)context.xmm[j]=test->xmm[j];
        context.stack[0x180/8]=(uintptr_t)model;
        if(test->bounded) {
            memcpy(&context.stack[test->lower_slot/8],&test->lower,8);
            memcpy(&context.stack[test->upper_slot/8],&test->upper,8);
        }
        void* code=VirtualAlloc(NULL,test->length+1,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
        if(!code)return 2;
        memcpy(code,test->bytes,test->length);
        ((unsigned char*)code)[test->length]=0xc3; /* synthetic RET boundary */
        DWORD previous;
        if(!VirtualProtect(code,test->length+1,PAGE_EXECUTE_READ,&previous) ||
           !FlushInstructionCache(GetCurrentProcess(),code,test->length+1))return 3;
        _mm_setcsr(0x1f80); /* recorded: nearest, all exceptions masked */
        fx_call_fragment(code,&context);
        uint32_t result;memcpy(&result,model+offset,4);
        unsigned guard=1;
        for(size_t j=0;j<sizeof(model);j++)
            if((j<offset || j>=offset+4) && model[j]!=0xa5)guard=0;
        if(!guard)bad++;
        printf("{\"case\":%llu,\"output_bits\":%u,\"guard\":%s,\"mxcsr\":%u}\n",
               (unsigned long long)i,result,guard?"true":"false",_mm_getcsr());
        VirtualFree(code,0,MEM_RELEASE);
    }
    _mm_setcsr(original_mxcsr);
    return bad?1:0;
}
