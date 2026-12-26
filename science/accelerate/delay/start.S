# Linux x86-64 glibc entry for cross-builds without the host's v3 startup files
.global _start
_start:
    xor %ebp,%ebp
    mov %rdx,%r9
    pop %rsi
    mov %rsp,%rdx
    and $-16,%rsp
    push %rax
    push %rsp
    xor %r8d,%r8d
    xor %ecx,%ecx
    lea main(%rip),%rdi
    call __libc_start_main@PLT
    hlt
.section .note.GNU-stack,"",@progbits
