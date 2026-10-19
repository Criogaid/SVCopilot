/* Own-process fixture frame, not the host function prologue. The copied
 * arithmetic snippets expect RBP=RSP+100h at snippet entry. Save all touched
 * nonvolatile state and supply synthetic register/stack constants. */
.text
.globl fx_call_fragment
.def fx_call_fragment; .scl 2; .type 32; .endef
fx_call_fragment:
    pushq %rbp
    pushq %rsi
    pushq %rdi
    pushq %r12
    subq $0x288, %rsp
    movdqu %xmm6, 0x200(%rsp)
    movdqu %xmm7, 0x210(%rsp)
    movdqu %xmm8, 0x220(%rsp)
    movdqu %xmm9, 0x230(%rsp)
    movdqu %xmm10, 0x240(%rsp)
    movdqu %xmm11, 0x250(%rsp)
    movq %rcx, 0x260(%rsp)
    movq %rdx, %rsi
    leaq 72(%rsi), %r8
    movq %rsp, %r9
    movl $63, %ecx
1:
    movq (%r8), %rax
    movq %rax, (%r9)
    addq $8, %r8
    addq $8, %r9
    decl %ecx
    jne 1b
    leaq 0xf8(%rsp), %rbp
    movq 8(%rsi), %r12
    movsd 0(%rsi), %xmm0
    movsd 16(%rsi), %xmm6
    movsd 24(%rsi), %xmm7
    movsd 32(%rsi), %xmm8
    movsd 40(%rsi), %xmm9
    movsd 48(%rsi), %xmm10
    movsd 56(%rsi), %xmm11
    call *0x260(%rsp)
    movdqu 0x200(%rsp), %xmm6
    movdqu 0x210(%rsp), %xmm7
    movdqu 0x220(%rsp), %xmm8
    movdqu 0x230(%rsp), %xmm9
    movdqu 0x240(%rsp), %xmm10
    movdqu 0x250(%rsp), %xmm11
    addq $0x288, %rsp
    popq %r12
    popq %rdi
    popq %rsi
    popq %rbp
    ret
