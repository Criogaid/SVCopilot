/* Execute only the captured leaf SSE capsules in this own test process.
 * Appended RET is test scaffolding; no host model, process or function call. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <xmmintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "attribute_clamp_bytes.h"
static float run(void* code,float input,float lower,float upper) {
    float result;
    __asm__ volatile("movss %1, %%xmm1\n\t"
                     "movss %2, %%xmm6\n\t"
                     "movss %2, %%xmm8\n\t"
                     "movss %3, %%xmm7\n\t"
                     "call *%4\n\t"
                     "movss %%xmm0, %0"
                     : "=m"(result):"m"(input),"m"(lower),"m"(upper),"r"(code)
                     : "xmm0","xmm1","xmm6","xmm7","xmm8","memory","cc");
    return result;
}
int main(void) {
    const struct {const unsigned char* bytes;size_t size;const char* name;float lower;} cases[]={
        {position_bytes,sizeof(position_bytes),"position",0},
        {activity_bytes,sizeof(activity_bytes),"activity",0},
        {strength_bytes,sizeof(strength_bytes),"strength",-1}};
    const uint32_t inputs[]={0xc0000000,0xbf800000,0x80000000,0,0x3f000000,0x3f800000,0x40000000,0x7fc00000,0x7f800000,0xff800000};
    unsigned csr=_mm_getcsr();_mm_setcsr(csr|_MM_MASK_INVALID);
    printf("{\"mxcsrBefore\":%u,\"mxcsrMasked\":%u,\"rows\":[",csr,_mm_getcsr());
    int written=0;
    for(size_t c=0;c<sizeof(cases)/sizeof(cases[0]);c++) {
        unsigned char* code=VirtualAlloc(NULL,cases[c].size+1,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);
        if(!code)return 2;
        memcpy(code,cases[c].bytes,cases[c].size);code[cases[c].size]=0xc3;DWORD old;
        if(!VirtualProtect(code,cases[c].size+1,PAGE_EXECUTE_READ,&old)||!FlushInstructionCache(GetCurrentProcess(),code,cases[c].size+1))return 3;
        for(size_t i=0;i<sizeof(inputs)/sizeof(inputs[0]);i++) {
            float input;memcpy(&input,&inputs[i],sizeof(input));float result=run(code,input,cases[c].lower,1);uint32_t output;memcpy(&output,&result,sizeof(output));
            printf("%s{\"field\":\"%s\",\"inputBits\":%u,\"outputBits\":%u}",written++?",":"",cases[c].name,inputs[i],output);
        }
        if(!VirtualFree(code,0,MEM_RELEASE))return 4;
    }
    _mm_setcsr(csr);printf("],\"mxcsrRestored\":%u}\n",_mm_getcsr());return 0;
}
